from __future__ import annotations

import json
import os
import zipfile
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_JOBS_SUBDIR = Path("data") / "jobs"


def _repo_root() -> Path:
    try:
        return Path(__file__).resolve().parents[2]
    except IndexError:
        return Path(__file__).resolve().parent


def _jobs_root() -> Path:
    env_root = os.getenv("IAE_JOBS_ROOT")
    if env_root:
        root = Path(env_root).expanduser()
    else:
        root = _repo_root() / DEFAULT_JOBS_SUBDIR
    root.mkdir(parents=True, exist_ok=True)
    return root


def job_dir(job_id: str) -> Path:
    return _jobs_root() / job_id


def ensure_job(job_id: str) -> Path:
    base = job_dir(job_id)
    base.mkdir(parents=True, exist_ok=True)
    return base


def _safe_target(base: Path, name: str, *, create_parents: bool = True) -> Path:
    target = base / Path(name)
    resolved_base = base.resolve()
    resolved_target = target.resolve()
    try:
        resolved_target.relative_to(resolved_base)
    except ValueError:
        raise ValueError(f"Invalid artifact path outside job dir: {name}")
    if create_parents:
        target.parent.mkdir(parents=True, exist_ok=True)
    return target


def write_json(job_id: str, name: str, obj: Any) -> Path:
    base = ensure_job(job_id)
    target = _safe_target(base, name)
    target.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def read_json(job_id: str, name: str) -> Any:
    base = job_dir(job_id)
    if not base.exists():
        raise FileNotFoundError(f"Job directory not found: {base}")
    target = _safe_target(base, name, create_parents=False)
    return json.loads(target.read_text(encoding="utf-8"))


def append_event(job_id: str, event_obj: Dict[str, Any]) -> Path:
    base = ensure_job(job_id)
    log_path = base / "events.log"
    line = json.dumps(event_obj, ensure_ascii=False)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return log_path


def list_artifacts(job_id: str) -> List[str]:
    base = job_dir(job_id)
    if not base.exists():
        return []
    return sorted(str(p.relative_to(base)) for p in base.rglob("*") if p.is_file())


def build_project_zip(job_id: str) -> Path:
    base = job_dir(job_id)
    if not base.exists():
        raise FileNotFoundError(f"Job directory not found: {base}")
    zip_path = base.parent / f"{job_id}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in base.rglob("*"):
            if path.is_file():
                archive.write(path, arcname=path.relative_to(base))
    return zip_path

