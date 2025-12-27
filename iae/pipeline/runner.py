from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from iae import config
from iae.contracts.context_schema import ContextPayload
from iae.contracts.coreops_schema import (
    CircleEntity,
    CoreOpsPayload,
    CreateSketchOperation,
    CutOperation,
    ExtrudeOperation,
    RectangleEntity,
)
from iae.contracts.dims_schema import DimsPayload
from iae.contracts.perception_schema import CirclePrimitive, Contour, PerceptionPayload
from iae.contracts.state_schema import ArtifactState, ErrorEntry, JobState, StepState
from iae.storage.artifacts import (
    append_event,
    build_project_zip,
    ensure_job,
    job_dir,
    write_json,
)

try:
    from PIL import Image, ImageDraw, ImageOps
except Exception:  # pragma: no cover
    Image = None  # type: ignore
    ImageDraw = None  # type: ignore
    ImageOps = None  # type: ignore

try:
    import trimesh
except Exception:  # pragma: no cover
    trimesh = None  # type: ignore


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _image_size(path: Path) -> Tuple[int, int]:
    if Image is not None:
        try:
            with Image.open(path) as img:
                return img.size
        except Exception:
            pass
    return (512, 512)


def _write_normalized(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if Image is None:
        shutil.copy2(src, dst)
        return
    with Image.open(src) as img:
        normalized = ImageOps.autocontrast(img.convert("RGB"))
        normalized.save(dst)


def _write_contours(image_size: Tuple[int, int], dst: Path, holes: List[Tuple[float, float, float]]) -> None:
    width, height = image_size
    if Image is None or ImageDraw is None:
        dst.write_bytes(b"")
        return
    canvas = Image.new("RGB", (width, height), color=(0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(0, 255, 0), width=2)
    for cx, cy, r in holes:
        bbox = [(cx - r, cy - r), (cx + r, cy + r)]
        draw.ellipse(bbox, outline=(255, 0, 0), width=2)
    canvas.save(dst)


def _build_box_stl(width: float, height: float, thickness: float, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if trimesh is not None:
        box = trimesh.creation.box(extents=(width, height, thickness))
        box.export(dst, file_type="stl")
        return

    sx, sy, sz = width / 2.0, height / 2.0, thickness / 2.0
    vertices = [
        (-sx, -sy, -sz),
        (sx, -sy, -sz),
        (sx, sy, -sz),
        (-sx, sy, -sz),
        (-sx, -sy, sz),
        (sx, -sy, sz),
        (sx, sy, sz),
        (-sx, sy, sz),
    ]
    faces = [
        (0, 1, 2),
        (0, 2, 3),
        (4, 5, 6),
        (4, 6, 7),
        (0, 1, 5),
        (0, 5, 4),
        (2, 3, 7),
        (2, 7, 6),
        (1, 2, 6),
        (1, 6, 5),
        (0, 3, 7),
        (0, 7, 4),
    ]

    def _facet(a, b, c) -> str:
        return (
            "facet normal 0 0 0\n"
            "outer loop\n"
            f"vertex {a[0]} {a[1]} {a[2]}\n"
            f"vertex {b[0]} {b[1]} {b[2]}\n"
            f"vertex {c[0]} {c[1]} {c[2]}\n"
            "endloop\n"
            "endfacet\n"
        )

    lines = ["solid box\n"]
    for i, j, k in faces:
        lines.append(_facet(vertices[i], vertices[j], vertices[k]))
    lines.append("endsolid box\n")
    dst.write_text("".join(lines), encoding="utf-8")


def _artifact_state(path: Path, job_id: str | None = None, name: str | None = None) -> ArtifactState:
    url = None
    if job_id and name:
        url = f"/admin/jobs/{job_id}/artifacts/{name}"
    return ArtifactState(exists=path.exists(), path=str(path), url=url, size=path.stat().st_size if path.exists() else None)


def _update_artifact(state: JobState, name: str, path: Path) -> None:
    state.artifacts[name] = _artifact_state(path, state.job_id, name)


def _start_step(state: JobState, step: str) -> None:
    state.current_step = step
    state.steps[step] = StepState(status="running", started_at=_now())


def _finish_step(state: JobState, step: str, status: str, notes: Optional[str] = None) -> None:
    entry = state.steps.get(step) or StepState(status=status)
    entry.status = status
    entry.ended_at = _now()
    if notes:
        entry.notes = notes
    state.steps[step] = entry


def _record_error(state: JobState, step: str, err: Exception, err_type: str = "runtime") -> None:
    state.errors.append(ErrorEntry(step=step, type=err_type, message=str(err)))


def _save_state(job_id: str, state: JobState) -> JobState:
    write_json(job_id, "state.json", state.model_dump())
    return state


def run(job_id: str, *, force: bool = False) -> JobState:
    base = ensure_job(job_id)
    lock_path = base / "job.lock"
    if lock_path.exists():
        raise RuntimeError(f"Job {job_id} is already running (lock present)")
    lock_path.write_text(f"locked at {_now()}", encoding="utf-8")

    state = JobState(job_id=job_id, status="running", current_step=None, steps={}, artifacts={}, errors=[])
    artifacts_to_steps = {
        "input_step": ["input.png"],
        "normalize_step": ["normalized.png"],
        "perception_step": ["perception.json", "contours.png"],
        "dims_step": ["dims.json"],
        "context_step": ["context.json"],
        "plan_step": ["coreops.json"],
        "cad_step": ["model.stl"],
        "export_step": ["project.zip"],
        "log_finalize_step": ["report.json", "assistant_response.json"],
    }

    stl_width_mm = 100.0
    stl_height_mm = 100.0
    stl_thickness_mm = config.DEFAULT_THICKNESS_MM
    mm_per_px = None
    perception = None
    dims = None
    context = None
    coreops = None
    input_path = base / "input.png"
    pipeline_failed = False

    try:
        # Step 1: input
        step = "input_step"
        _start_step(state, step)
        try:
            if not input_path.exists():
                raise FileNotFoundError(f"input.png not found in {base}")
            _update_artifact(state, "input.png", input_path)
            _finish_step(state, step, "ok", "input verified")
            append_event(job_id, {"step": step, "status": "ok", "detail": "input verified"})
        except Exception as exc:  # noqa: BLE001
            _finish_step(state, step, "failed", str(exc))
            _record_error(state, step, exc, "missing_input")
            state.status = "failed"
            pipeline_failed = True
        _save_state(job_id, state)

        # Step 2: normalize
        step = "normalize_step"
        _start_step(state, step)
        if pipeline_failed:
            _finish_step(state, step, "skipped", "previous failure")
        elif not force and (base / "normalized.png").exists():
            _finish_step(state, step, "skipped", "artifact exists")
        else:
            try:
                normalized_path = base / "normalized.png"
                _write_normalized(input_path, normalized_path)
                _update_artifact(state, "normalized.png", normalized_path)
                _finish_step(state, step, "ok", "normalized image saved")
                append_event(job_id, {"step": step, "status": "ok"})
            except Exception as exc:  # noqa: BLE001
                _finish_step(state, step, "failed", str(exc))
                _record_error(state, step, exc)
                state.status = "failed"
                pipeline_failed = True
        _save_state(job_id, state)

        # Step 3: perception
        step = "perception_step"
        _start_step(state, step)
        if pipeline_failed:
            _finish_step(state, step, "skipped", "previous failure")
        elif not force and all((base / name).exists() for name in artifacts_to_steps[step]):
            perception = PerceptionPayload.model_validate_json((base / "perception.json").read_text(encoding="utf-8"))
            _finish_step(state, step, "skipped", "artifacts exist")
        else:
            try:
                img_size = _image_size(input_path)
                width_px, height_px = img_size
                hole_center = (width_px * 0.5, height_px * 0.5, min(width_px, height_px) * 0.15)
                contours = [
                    Contour(
                        id="c_outer",
                        role="outer",
                        is_closed=True,
                        points_px=[(0, 0), (width_px, 0), (width_px, height_px), (0, height_px), (0, 0)],
                    )
                ]
                contours.append(
                    Contour(
                        id="c_h1",
                        role="inner",
                        parent_id="c_outer",
                        is_closed=True,
                        points_px=[
                            (hole_center[0] + hole_center[2], hole_center[1]),
                            (hole_center[0], hole_center[1] + hole_center[2]),
                            (hole_center[0] - hole_center[2], hole_center[1]),
                            (hole_center[0], hole_center[1] - hole_center[2]),
                        ],
                        primitive_hint=CirclePrimitive(
                            type="circle",
                            center_px=(hole_center[0], hole_center[1]),
                            radius_px=hole_center[2],
                        ),
                    )
                ]
                perception = PerceptionPayload(
                    image_size_px=(float(width_px), float(height_px)),
                    outer_contour_id="c_outer",
                    contours=contours,
                )
                perception_path = write_json(job_id, "perception.json", perception.model_dump())
                _update_artifact(state, "perception.json", perception_path)

                contours_path = base / "contours.png"
                _write_contours((int(width_px), int(height_px)), contours_path, [hole_center])
                _update_artifact(state, "contours.png", contours_path)

                _finish_step(state, step, "ok", "perception stub generated")
                append_event(job_id, {"step": step, "status": "ok"})
            except Exception as exc:  # noqa: BLE001
                _finish_step(state, step, "failed", str(exc))
                _record_error(state, step, exc)
                state.status = "failed"
                pipeline_failed = True
        _save_state(job_id, state)

        # Step 4: dims
        step = "dims_step"
        _start_step(state, step)
        if pipeline_failed:
            _finish_step(state, step, "skipped", "previous failure")
        elif not force and (base / "dims.json").exists():
            dims = DimsPayload.model_validate_json((base / "dims.json").read_text(encoding="utf-8"))
            _finish_step(state, step, "skipped", "artifact exists")
        else:
            try:
                dims = DimsPayload(mm_per_px=None, confidence=0.0, detected_texts=[], notes="stub dims; needs calibration")
                dims_path = write_json(job_id, "dims.json", dims.model_dump())
                _update_artifact(state, "dims.json", dims_path)
                _finish_step(state, step, "ok", "dims placeholder saved")
                append_event(job_id, {"step": step, "status": "ok"})
            except Exception as exc:  # noqa: BLE001
                _finish_step(state, step, "failed", str(exc))
                _record_error(state, step, exc)
                state.status = "failed"
                pipeline_failed = True
        _save_state(job_id, state)

        # Step 5: context
        step = "context_step"
        _start_step(state, step)
        if pipeline_failed:
            _finish_step(state, step, "skipped", "previous failure")
        elif not force and (base / "context.json").exists():
            context = ContextPayload.model_validate_json((base / "context.json").read_text(encoding="utf-8"))
            _finish_step(state, step, "skipped", "artifact exists")
        else:
            try:
                context = ContextPayload(default_thickness_mm=config.DEFAULT_THICKNESS_MM)
                context_path = write_json(job_id, "context.json", context.model_dump())
                _update_artifact(state, "context.json", context_path)
                _finish_step(state, step, "ok", "context saved")
                append_event(job_id, {"step": step, "status": "ok"})
            except Exception as exc:  # noqa: BLE001
                _finish_step(state, step, "failed", str(exc))
                _record_error(state, step, exc)
                state.status = "failed"
                pipeline_failed = True
        _save_state(job_id, state)

        # Step 6: plan/coreops
        step = "plan_step"
        _start_step(state, step)
        if pipeline_failed:
            _finish_step(state, step, "skipped", "previous failure")
        elif not force and (base / "coreops.json").exists():
            coreops = CoreOpsPayload.model_validate_json((base / "coreops.json").read_text(encoding="utf-8"))
            _finish_step(state, step, "skipped", "artifact exists")
        else:
            try:
                mm_per_px = dims.mm_per_px if dims else None
                width_px, height_px = perception.image_size_px if perception else (100.0, 100.0)
                width_mm = (mm_per_px * width_px) if mm_per_px else 100.0
                height_mm = (mm_per_px * height_px) if mm_per_px else 100.0
                thickness_mm = context.default_thickness_mm if context else config.DEFAULT_THICKNESS_MM
                stl_width_mm = width_mm
                stl_height_mm = height_mm
                stl_thickness_mm = thickness_mm

                plan_detail = "deterministic"
                llm_used = False

                if config.USE_LLM:
                    try:
                        from iae.llm.plan_agent import plan_coreops

                        coreops = plan_coreops(perception, dims, context)
                        llm_used = True
                        plan_detail = "llm_coreops"
                        try:
                            for op in coreops.operations:
                                if getattr(op, "type", "") == "create_sketch":
                                    for ent in getattr(op, "entities", []):
                                        if getattr(ent, "type", "") == "rectangle":
                                            stl_width_mm = getattr(ent, "width_mm", stl_width_mm)
                                            stl_height_mm = getattr(ent, "height_mm", stl_height_mm)
                                if getattr(op, "type", "") == "extrude":
                                    stl_thickness_mm = getattr(op, "distance", stl_thickness_mm)
                        except Exception:
                            pass
                    except Exception as exc:  # noqa: BLE001
                        _record_error(state, step, exc, "plan_agent_failed")
                        append_event(job_id, {"step": step, "status": "warn", "detail": f"LLM failed: {exc}"})

                if coreops is None:
                    base_sketch = CreateSketchOperation(
                        sketch_id="sk_base",
                        entities=[
                            RectangleEntity(
                                width_mm=width_mm,
                                height_mm=height_mm,
                                origin_mm=(0.0, 0.0),
                                rotation_deg=0.0,
                            )
                        ],
                    )
                    operations: List = [
                        base_sketch,
                        ExtrudeOperation(sketch_id="sk_base", distance=thickness_mm),
                    ]

                    hole_contours = [
                        c
                        for c in (perception.contours if perception else [])
                        if c.role == "inner" and c.primitive_hint and c.primitive_hint.type == "circle"
                    ]
                    hole_entities: List[CircleEntity] = []
                    for contour in hole_contours:
                        radius_mm = (
                            contour.primitive_hint.radius_px * mm_per_px
                            if mm_per_px
                            else min(width_mm, height_mm) * 0.05
                        )
                        center_mm = (
                            contour.primitive_hint.center_px[0] * mm_per_px if mm_per_px else width_mm * 0.5,
                            contour.primitive_hint.center_px[1] * mm_per_px if mm_per_px else height_mm * 0.5,
                        )
                        hole_entities.append(CircleEntity(center_mm=center_mm, radius_mm=radius_mm))

                    if hole_entities:
                        operations.append(
                            CreateSketchOperation(sketch_id="sk_holes", entities=hole_entities),
                        )
                        operations.append(
                            CutOperation(sketch_id="sk_holes", depth_mode="through_all"),
                        )

                    coreops = CoreOpsPayload(
                        job_id=job_id,
                        units="mm",
                        version="coreops.v0",
                        note="deterministic stub from perception",
                        operations=operations,
                    )

                coreops_path = write_json(job_id, "coreops.json", coreops.model_dump())
                _update_artifact(state, "coreops.json", coreops_path)
                _finish_step(state, step, "ok", f"coreops generated ({plan_detail})")
                append_event(job_id, {"step": step, "status": "ok", "detail": plan_detail})
            except Exception as exc:  # noqa: BLE001
                _finish_step(state, step, "failed", str(exc))
                _record_error(state, step, exc)
                state.status = "failed"
                pipeline_failed = True
        _save_state(job_id, state)

        # Step 7: cad (STL)
        step = "cad_step"
        _start_step(state, step)
        if pipeline_failed:
            _finish_step(state, step, "skipped", "previous failure")
        elif not force and (base / "model.stl").exists():
            _finish_step(state, step, "skipped", "artifact exists")
        else:
            try:
                stl_path = base / "model.stl"
                _build_box_stl(stl_width_mm, stl_height_mm, stl_thickness_mm, stl_path)
                _update_artifact(state, "model.stl", stl_path)
                _finish_step(state, step, "ok", "STL generated")
                append_event(job_id, {"step": step, "status": "ok"})
            except Exception as exc:  # noqa: BLE001
                _finish_step(state, step, "failed", str(exc))
                _record_error(state, step, exc)
                state.status = "failed"
                pipeline_failed = True
        _save_state(job_id, state)

        # Step 8: export zip
        step = "export_step"
        _start_step(state, step)
        try:
            zip_path = build_project_zip(job_id)
            _update_artifact(state, "project.zip", zip_path)
            _finish_step(state, step, "ok", "zip packaged")
            append_event(job_id, {"step": step, "status": "ok"})
        except Exception as exc:  # noqa: BLE001
            _finish_step(state, step, "failed", str(exc))
            _record_error(state, step, exc)
        _save_state(job_id, state)

        # Step 9: finalize
        step = "log_finalize_step"
        _start_step(state, step)
        try:
            report = {
                "job_id": job_id,
                "status": state.status,
                "artifacts": {k: v.model_dump() for k, v in state.artifacts.items()},
                "warnings": [e.model_dump() for e in state.errors],
            }
            report_path = write_json(job_id, "report.json", report)
            _update_artifact(state, "report.json", report_path)

            assistant_response = {
                "title": "Stage-1 job completed",
                "message": "Artifacts packaged; review STL and coreops before STEP export.",
                "suggested_actions": ["Inspect model.stl", "Verify coreops.json", "Proceed to STEP export when ready"],
            }
            if config.USE_LLM:
                try:
                    from iae.llm.response_agent import respond

                    ops_summary = f"{len(coreops.operations) if coreops else 0} operations"
                    missing_info = ["mm_per_px missing"] if (dims is not None and dims.mm_per_px is None) else []
                    assistant_response = respond(state, ops_summary, missing_info)
                except Exception as exc:  # noqa: BLE001
                    _record_error(state, step, exc, "response_agent_failed")
                    append_event(job_id, {"step": step, "status": "warn", "detail": f"LLM response failed: {exc}"})

            assistant_resp_path = write_json(job_id, "assistant_response.json", assistant_response)
            _update_artifact(state, "assistant_response.json", assistant_resp_path)

            state.status = "finished" if not state.errors else "failed"
            _finish_step(state, step, "ok", "report and assistant response generated")
            append_event(job_id, {"step": step, "status": "ok"})
            return _save_state(job_id, state)
        except Exception as exc:  # noqa: BLE001
            _finish_step(state, step, "failed", str(exc))
            _record_error(state, step, exc)
            state.status = "failed"
            return _save_state(job_id, state)
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except Exception:
            pass


def create_job_id() -> str:
    return f"job_{uuid.uuid4().hex[:12]}"
