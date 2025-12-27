from __future__ import annotations

import shutil
import uuid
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
from iae.contracts.state_schema import JobState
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


def _persist_state(job_id: str, status: str, step: str, artifacts: Dict[str, str], errors: List[str]) -> JobState:
    state = JobState(job_id=job_id, status=status, step=step, artifacts=dict(artifacts), errors=list(errors))
    write_json(job_id, "state.json", state.model_dump())
    return state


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


def run(job_id: str) -> JobState:
    base = ensure_job(job_id)
    artifacts: Dict[str, str] = {}
    errors: List[str] = []
    stl_width_mm = 100.0
    stl_height_mm = 100.0
    stl_thickness_mm = config.DEFAULT_THICKNESS_MM

    def add_artifact(name: str, path: Path) -> None:
        try:
            rel = path.relative_to(base)
        except ValueError:
            rel = path
        artifacts[name] = str(rel)

    def log(step: str, status: str, detail: Optional[str] = None) -> None:
        append_event(job_id, {"step": step, "status": status, "detail": detail})

    # Step 1: input
    step = "input_step"
    try:
        input_path = base / "input.png"
        if not input_path.exists():
            raise FileNotFoundError(f"input.png not found in {base}")
        add_artifact("input.png", input_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "input verified")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 2: normalize
    step = "normalize_step"
    try:
        normalized_path = base / "normalized.png"
        _write_normalized(input_path, normalized_path)
        add_artifact("normalized.png", normalized_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "normalized image saved")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 3: perception
    step = "perception_step"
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
        )
        perception = PerceptionPayload(
            image_size_px=(float(width_px), float(height_px)),
            outer_contour_id="c_outer",
            contours=contours,
        )
        perception_path = write_json(job_id, "perception.json", perception.model_dump())
        add_artifact("perception.json", perception_path)

        contours_path = base / "contours.png"
        _write_contours((int(width_px), int(height_px)), contours_path, [hole_center])
        add_artifact("contours.png", contours_path)

        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "perception stub generated")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 4: dims
    step = "dims_step"
    try:
        dims = DimsPayload(mm_per_px=None, confidence=0.0, detected_texts=[], notes="stub dims; needs calibration")
        dims_path = write_json(job_id, "dims.json", dims.model_dump())
        add_artifact("dims.json", dims_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "dims placeholder saved")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 5: context
    step = "context_step"
    try:
        context = ContextPayload(default_thickness_mm=config.DEFAULT_THICKNESS_MM)
        context_path = write_json(job_id, "context.json", context.model_dump())
        add_artifact("context.json", context_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "context saved")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 6: plan/coreops
    step = "plan_step"
    try:
        mm_per_px = dims.mm_per_px or None
        width_px, height_px = perception.image_size_px
        width_mm = (mm_per_px * width_px) if mm_per_px else 100.0
        height_mm = (mm_per_px * height_px) if mm_per_px else 100.0
        thickness_mm = context.default_thickness_mm
        stl_width_mm = width_mm
        stl_height_mm = height_mm
        stl_thickness_mm = thickness_mm

        coreops: CoreOpsPayload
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
                errors.append(f"plan_agent_failed: {exc}")
                log(step, "warn", f"LLM plan failed, falling back: {exc}")

        if not config.USE_LLM or not llm_used:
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
                c for c in perception.contours if c.role == "inner" and c.primitive_hint and c.primitive_hint.type == "circle"
            ]
            hole_entities: List[CircleEntity] = []
            for contour in hole_contours:
                radius_mm = (
                    contour.primitive_hint.radius_px * mm_per_px if mm_per_px else min(width_mm, height_mm) * 0.05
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
        add_artifact("coreops.json", coreops_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", f"coreops generated ({plan_detail})")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 7: cad (STL)
    step = "cad_step"
    try:
        stl_path = base / "model.stl"
        _build_box_stl(stl_width_mm, stl_height_mm, stl_thickness_mm, stl_path)
        add_artifact("model.stl", stl_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "STL generated")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 8: export zip
    step = "export_step"
    try:
        zip_path = build_project_zip(job_id)
        add_artifact("project.zip", zip_path)
        _persist_state(job_id, "running", step, artifacts, errors)
        log(step, "ok", "zip packaged")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)

    # Step 9: finalize
    step = "log_finalize_step"
    try:
        report = {
            "job_id": job_id,
            "status": "finished" if not errors else "failed",
            "artifacts": artifacts,
            "warnings": errors,
        }
        report_path = write_json(job_id, "report.json", report)
        add_artifact("report.json", report_path)

        assistant_response = {
            "title": "Stage-1 job completed",
            "message": "Artifacts packaged; review STL and coreops before STEP export.",
            "suggested_actions": ["Inspect model.stl", "Verify coreops.json", "Proceed to STEP export when ready"],
        }
        if config.USE_LLM:
            try:
                from iae.llm.response_agent import respond

                ops_summary = f"{len(coreops.operations)} operations"
                missing_info = ["mm_per_px missing"] if dims.mm_per_px is None else []
                assistant_response = respond(_persist_state(job_id, "running", step, artifacts, errors), ops_summary, missing_info)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"response_agent_failed: {exc}")
                log(step, "warn", f"LLM response failed, using fallback: {exc}")

        assistant_resp_path = write_json(job_id, "assistant_response.json", assistant_response)
        add_artifact("assistant_response.json", assistant_resp_path)

        state = _persist_state(job_id, "finished", step, artifacts, errors)
        log(step, "ok", "report and assistant response generated")
        return state
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
        log(step, "error", str(exc))
        return _persist_state(job_id, "failed", step, artifacts, errors)


def create_job_id() -> str:
    return f"job_{uuid.uuid4().hex[:12]}"

