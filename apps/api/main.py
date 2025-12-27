from __future__ import annotations

from pathlib import Path
from typing import List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from iae import config
from iae.contracts.state_schema import ArtifactState, JobState
from iae.pipeline import runner
from iae.storage.artifacts import append_event, build_project_zip, ensure_job, job_dir, list_artifacts, write_json

app = FastAPI(title="ORYND Stage1 Admin API")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _safe_artifact_path(job_id: str, name: str) -> Path:
    base = job_dir(job_id)
    if not base.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    target = (base / name).resolve()
    try:
        target.relative_to(base.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid artifact path")
    if not target.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return target


@app.post("/admin/jobs")
async def create_job() -> dict:
    job_id = runner.create_job_id()
    ensure_job(job_id)
    state = JobState(job_id=job_id, status="created", step=None, artifacts={}, errors=[])
    write_json(job_id, "state.json", state.model_dump())
    append_event(job_id, {"step": "create_job", "status": "ok"})
    return {"job_id": job_id}


@app.post("/admin/jobs/{job_id}/upload")
async def upload_input(job_id: str, file: UploadFile = File(...)) -> dict:
    base = ensure_job(job_id)
    target = base / "input.png"
    contents = await file.read()
    target.write_bytes(contents)
    append_event(job_id, {"step": "upload", "status": "ok", "filename": file.filename})
    return {"job_id": job_id, "uploaded": str(target)}


@app.post("/admin/jobs/{job_id}/run")
async def run_job(job_id: str, force: bool = False) -> dict:
    try:
        state = runner.run(job_id, force=force)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return state.model_dump()


@app.get("/admin/jobs/{job_id}")
async def get_state(job_id: str) -> dict:
    path = _safe_artifact_path(job_id, "state.json")
    return JobState.model_validate_json(path.read_text(encoding="utf-8")).model_dump()


@app.get("/admin/jobs/{job_id}/artifacts/{name:path}")
async def get_artifact(job_id: str, name: str):
    path = _safe_artifact_path(job_id, name)
    return FileResponse(path)


@app.get("/admin/jobs/{job_id}/download")
async def download_project(job_id: str):
    base = job_dir(job_id)
    if not base.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    zip_path = base.parent / f"{job_id}.zip"
    if not zip_path.exists():
        zip_path = build_project_zip(job_id)
    return FileResponse(zip_path, media_type="application/zip", filename=f"{job_id}.zip")


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse(
        {
            "status": "ok",
            "version": "stage1-mvp",
            "use_llm": config.USE_LLM,
            "planner_model": config.MODEL_PLANNER,
            "chat_model": config.MODEL_CHAT,
            "jobs_dir": str(config.JOBS_DIR),
        }
    )


@app.get("/admin/jobs/{job_id}/artifacts")
async def list_artifacts_index(job_id: str) -> dict:
    base = job_dir(job_id)
    if not base.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    entries = []
    for rel in list_artifacts(job_id):
        path = base / rel
        entries.append(
            {
                "name": rel,
                "url": f"/admin/jobs/{job_id}/artifacts/{rel}",
                "size": path.stat().st_size if path.exists() else None,
            }
        )
    return {"job_id": job_id, "artifacts": entries}
