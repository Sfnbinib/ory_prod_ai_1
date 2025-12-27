from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(..., description="Unique job identifier")
    status: str = Field(..., description="Overall job status (created/running/failed/finished)")
    step: Optional[str] = Field(default=None, description="Current pipeline step")
    artifacts: Dict[str, str] = Field(default_factory=dict, description="Named artifact paths (relative)")
    errors: List[str] = Field(default_factory=list, description="Collected error messages")

