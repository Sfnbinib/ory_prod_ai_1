from __future__ import annotations

from typing import List, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field

BBox = Tuple[float, float, float, float]


class DetectedText(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    bbox_px: BBox
    confidence: float = Field(ge=0.0, le=1.0)


class DimsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mm_per_px: Optional[float] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    detected_texts: List[DetectedText] = Field(default_factory=list)
    notes: str = ""

