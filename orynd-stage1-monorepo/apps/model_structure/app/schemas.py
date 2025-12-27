from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1)
    description: Optional[str] = None


class DatasetRead(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_at: datetime


class ModelVersionCreate(BaseModel):
    name: str = Field(..., min_length=1)
    dataset_id: int
    artifact_path: Optional[str] = None


class ModelVersionRead(BaseModel):
    id: int
    name: str
    dataset_id: int
    artifact_path: Optional[str]
    created_at: datetime


class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=1)
    model_version_id: int
    status: Optional[str] = "pending"
    notes: Optional[str] = None


class ExperimentUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None


class ExperimentRead(BaseModel):
    id: int
    name: str
    model_version_id: int
    status: str
    metrics: Optional[Dict[str, Any]]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
