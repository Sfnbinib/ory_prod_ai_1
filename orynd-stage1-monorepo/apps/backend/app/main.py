
import uuid, json, time, csv, hashlib, os
from pathlib import Path
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import requests

# ML
from stage1ml.src.data.make_dataset import make_synthetic
from stage1ml.src.models.train import run_training

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JOBS_FILE = DATA_DIR / "jobs.jsonl"
RUNS_CSV = DATA_DIR / "runs.csv"
DATA_DIR.mkdir(parents=True, exist_ok=True)
if not JOBS_FILE.exists():
    JOBS_FILE.write_text("", encoding="utf-8")

app = FastAPI(title="ORYND Stage1 API")
MODEL_STRUCTURE_URL = os.getenv("MODEL_STRUCTURE_URL", "http://localhost:8001")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TrainRequest(BaseModel):
    seed: Optional[int] = 42


class TrainExperimentRequest(TrainRequest):
    experiment_id: int


def _append_job(job: dict):
    with JOBS_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(job) + "\n")

def _rewrite_jobs(jobs: list):
    with JOBS_FILE.open("w", encoding="utf-8") as f:
        for j in jobs:
            f.write(json.dumps(j) + "\n")

def _read_jobs() -> list:
    if not JOBS_FILE.exists():
        return []
    txt = JOBS_FILE.read_text(encoding="utf-8")
    if not txt.strip():
        return []
    return [json.loads(line) for line in txt.splitlines() if line.strip()]

def _hash_file(path: Path) -> str:
    if not path.exists():
        return ""
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

@app.get("/api/health")
def health():
    return {"ok": True}

@app.get("/api/jobs")
def list_jobs():
    return {"jobs": _read_jobs()[::-1]}

@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    for j in _read_jobs():
        if j["id"] == job_id:
            return j
    return {"error": "not found"}

def _append_run_row(row: Dict[str, object]):
    write_header = not RUNS_CSV.exists()
    with RUNS_CSV.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "id","status","created_at","finished_at","duration_sec","seed","model","data_fingerprint","accuracy","f1"
        ])
        if write_header:
            w.writeheader()
        w.writerow(row)

@app.get("/api/analytics/runs")
def analytics_runs() -> Dict[str, List[Dict[str, object]]]:
    if not RUNS_CSV.exists():
        return {"runs": []}
    out = []
    with RUNS_CSV.open("r", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            # cast numeric
            for k in ["created_at","finished_at","duration_sec","accuracy","f1"]:
                if row.get(k):
                    try:
                        row[k] = float(row[k])
                    except:
                        pass
            out.append(row)
    return {"runs": out}

@app.get("/api/analytics/summary")
def analytics_summary():
    runs = analytics_runs()["runs"]
    if not runs:
        return {"count": 0, "best": None, "avg": None, "last": None}
    # sort by finished_at
    runs_sorted = sorted(runs, key=lambda x: x.get("finished_at") or 0)
    last = runs_sorted[-1]
    best_acc = max(runs, key=lambda x: x.get("accuracy") or 0)
    best_f1 = max(runs, key=lambda x: x.get("f1") or 0)
    avg_acc = sum([r.get("accuracy") or 0 for r in runs]) / len(runs)
    avg_f1 = sum([r.get("f1") or 0 for r in runs]) / len(runs)
    return {
        "count": len(runs),
        "best": {"accuracy": best_acc.get("accuracy"), "f1": best_f1.get("f1"), "id_acc": best_acc.get("id"), "id_f1": best_f1.get("id")},
        "avg": {"accuracy": round(avg_acc,4), "f1": round(avg_f1,4)},
        "last": last
    }

def _update_experiment(exp_id: int, payload: Dict[str, object]) -> None:
    try:
        resp = requests.post(f"{MODEL_STRUCTURE_URL}/experiments/{exp_id}/update", json=payload, timeout=10)
        resp.raise_for_status()
    except Exception as exc:
        # Avoid crashing background job if model service is unavailable.
        print(f"[warn] Failed to update experiment {exp_id}: {exc}")


def run_job(job_id: str, seed: int, experiment_id: Optional[int] = None):
    try:
        # set running
        job = None
        jobs = _read_jobs()
        for j in jobs:
            if j["id"] == job_id:
                job = j
                break
        if job is None:
            return
        job["status"] = "running"
        _rewrite_jobs(jobs)
        if experiment_id is not None:
            _update_experiment(experiment_id, {"status": "running"})

        # train
        data_path = Path("ml/data/processed/train.csv")
        make_synthetic(rows=2000, seed=seed, out_path=str(data_path))
        data_fingerprint = _hash_file(data_path)
        t0 = time.time()
        metrics = run_training("ml/configs/config.yaml")
        t1 = time.time()

        # update job
        jobs = _read_jobs()
        for j in jobs:
            if j["id"] == job_id:
                j["status"] = "succeeded"
                j["metrics"] = metrics
                j["finished_at"] = int(time.time())
                if experiment_id is not None:
                    j["experiment_id"] = experiment_id
        _rewrite_jobs(jobs)

        # append analytics row
        duration = round(t1 - t0, 4)
        _append_run_row({
            "id": job_id,
            "status": "succeeded",
            "created_at": job.get("created_at", int(t0)),
            "finished_at": int(t1),
            "duration_sec": duration,
            "seed": seed,
            "model": "logreg",
            "data_fingerprint": data_fingerprint,
            "accuracy": metrics.get("accuracy"),
            "f1": metrics.get("f1"),
        })
        if experiment_id is not None:
            payload = {
                "status": "succeeded",
                "metrics": metrics,
                "notes": f"Run {job_id} finished in {duration} seconds.",
            }
            _update_experiment(experiment_id, payload)
    except Exception as e:
        jobs = _read_jobs()
        for j in jobs:
            if j["id"] == job_id:
                j["status"] = "failed"
                j["error"] = str(e)
                j["finished_at"] = int(time.time())
                if experiment_id is not None:
                    j["experiment_id"] = experiment_id
        _rewrite_jobs(jobs)
        _append_run_row({
            "id": job_id,
            "status": "failed",
            "created_at": job.get("created_at", int(time.time())) if job else int(time.time()),
            "finished_at": int(time.time()),
            "duration_sec": 0,
            "seed": seed,
            "model": "logreg",
            "data_fingerprint": "",
            "accuracy": 0,
            "f1": 0,
        })
        if experiment_id is not None:
            _update_experiment(
                experiment_id,
                {"status": "failed", "notes": f"Job {job_id} failed: {e}"}
            )

@app.post("/api/jobs/train")
def launch_training(req: TrainRequest, bg: BackgroundTasks):
    job_id = str(uuid.uuid4())
    job = {
        "id": job_id,
        "type": "baseline_train",
        "status": "queued",
        "seed": req.seed,
        "created_at": int(time.time()),
    }
    _append_job(job)
    bg.add_task(run_job, job_id, req.seed or 42, None)
    return {"id": job_id, "status": "queued"}


@app.post("/api/jobs/train-experiment")
def launch_experiment_training(req: TrainExperimentRequest, bg: BackgroundTasks):
    if MODEL_STRUCTURE_URL is None:
        raise HTTPException(status_code=500, detail="MODEL_STRUCTURE_URL is not configured")

    # Ensure experiment exists / set status to queued
    try:
        resp = requests.post(
            f"{MODEL_STRUCTURE_URL}/experiments/{req.experiment_id}/update",
            json={"status": "queued"},
            timeout=10,
        )
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail="Experiment not found in model structure service")
        resp.raise_for_status()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to contact model structure service: {exc}") from exc

    job_id = str(uuid.uuid4())
    job = {
        "id": job_id,
        "type": "experiment_train",
        "status": "queued",
        "seed": req.seed,
        "created_at": int(time.time()),
        "experiment_id": req.experiment_id,
    }
    _append_job(job)
    bg.add_task(run_job, job_id, req.seed or 42, req.experiment_id)
    return {"id": job_id, "status": "queued", "experiment_id": req.experiment_id}
