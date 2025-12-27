from __future__ import annotations

from typing import List, Literal, Optional, Sequence, Tuple, Union

from pydantic import BaseModel, ConfigDict, Field

Vec2 = Tuple[float, float]


class CirclePrimitive(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["circle"]
    center_px: Vec2
    radius_px: float


PrimitiveHint = CirclePrimitive


class Contour(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    role: Literal["outer", "inner"]
    is_closed: bool = True
    points_px: Sequence[Vec2]
    parent_id: Optional[str] = None
    primitive_hint: Optional[PrimitiveHint] = None


class PerceptionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    image_size_px: Tuple[float, float]
    outer_contour_id: str
    contours: List[Contour]

