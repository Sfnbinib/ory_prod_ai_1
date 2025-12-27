import json
from datetime import datetime
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import select

from .db import get_session, init_db
from .models import DatasetRef, Experiment, ModelVersion
from .schemas import (
    DatasetCreate,
    DatasetRead,
    ExperimentCreate,
    ExperimentRead,
    ExperimentUpdate,
    ModelVersionCreate,
    ModelVersionRead,
)

app = FastAPI(title="ORYND Model Structure Service", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/datasets", response_model=DatasetRead)
def create_dataset(payload: DatasetCreate) -> DatasetRead:
    with get_session() as session:
        ds = DatasetRef(name=payload.name, description=payload.description)
        session.add(ds)
        session.commit()
        session.refresh(ds)
        return DatasetRead(**ds.dict())


@app.get("/datasets", response_model=List[DatasetRead])
def list_datasets() -> List[DatasetRead]:
    with get_session() as session:
        datasets = session.exec(select(DatasetRef).order_by(DatasetRef.created_at.desc())).all()
        return [DatasetRead(**ds.dict()) for ds in datasets]


@app.post("/model-versions", response_model=ModelVersionRead)
def create_model_version(payload: ModelVersionCreate) -> ModelVersionRead:
    with get_session() as session:
        ds = session.get(DatasetRef, payload.dataset_id)
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")
        mv = ModelVersion(
            name=payload.name,
            dataset_id=payload.dataset_id,
            artifact_path=payload.artifact_path,
        )
        session.add(mv)
        session.commit()
        session.refresh(mv)
        return ModelVersionRead(**mv.dict())


@app.get("/model-versions", response_model=List[ModelVersionRead])
def list_model_versions() -> List[ModelVersionRead]:
    with get_session() as session:
        models = session.exec(select(ModelVersion).order_by(ModelVersion.created_at.desc())).all()
        return [ModelVersionRead(**mv.dict()) for mv in models]


def _experiment_to_read(exp: Experiment) -> ExperimentRead:
    metrics = json.loads(exp.metrics_json) if exp.metrics_json else None
    payload = exp.dict()
    payload["metrics"] = metrics
    payload.pop("metrics_json", None)
    return ExperimentRead(**payload)


@app.post("/experiments", response_model=ExperimentRead)
def create_experiment(payload: ExperimentCreate) -> ExperimentRead:
    with get_session() as session:
        mv = session.get(ModelVersion, payload.model_version_id)
        if not mv:
            raise HTTPException(status_code=404, detail="Model version not found")
        exp = Experiment(
            name=payload.name,
            model_version_id=payload.model_version_id,
            status=payload.status or "pending",
            notes=payload.notes,
        )
        session.add(exp)
        session.commit()
        session.refresh(exp)
        return _experiment_to_read(exp)


@app.get("/experiments", response_model=List[ExperimentRead])
def list_experiments() -> List[ExperimentRead]:
    with get_session() as session:
        experiments = session.exec(select(Experiment).order_by(Experiment.created_at.desc())).all()
        return [_experiment_to_read(exp) for exp in experiments]


@app.post("/experiments/{exp_id}/update", response_model=ExperimentRead)
def update_experiment(exp_id: int, payload: ExperimentUpdate) -> ExperimentRead:
    with get_session() as session:
        exp = session.get(Experiment, exp_id)
        if not exp:
            raise HTTPException(status_code=404, detail="Experiment not found")
        if payload.status is not None:
            exp.status = payload.status
        if payload.notes is not None:
            exp.notes = payload.notes
        if payload.metrics is not None:
            exp.metrics_json = json.dumps(payload.metrics)
        exp.updated_at = datetime.utcnow()
        session.add(exp)
        session.commit()
        session.refresh(exp)
        return _experiment_to_read(exp)
