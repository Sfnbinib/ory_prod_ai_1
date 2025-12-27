from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ContextPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_plane: Literal["XY"] = "XY"
    z_strategy: Literal["single_extrude"] = "single_extrude"
    default_thickness_mm: float = Field(default=10.0, gt=0)
    part_type_guess: str = "plate"

