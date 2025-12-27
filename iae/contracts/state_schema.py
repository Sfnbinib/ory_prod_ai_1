from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class StepState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    notes: Optional[str] = None


class ArtifactState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exists: bool
    path: Optional[str] = None
    url: Optional[str] = None
    size: Optional[int] = None


class ErrorEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: str
    type: str
    message: str


class JobState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="created|running|finished|failed")
    current_step: Optional[str] = Field(default=None, description="Current pipeline step")
    steps: Dict[str, StepState] = Field(default_factory=dict, description="Per-step status")
    artifacts: Dict[str, ArtifactState] = Field(default_factory=dict, description="Artifacts info")
    errors: List[ErrorEntry] = Field(default_factory=list, description="Collected errors")
