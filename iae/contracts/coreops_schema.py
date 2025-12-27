from __future__ import annotations

from typing import Annotated, List, Literal, Optional, Tuple, Union

from pydantic import BaseModel, ConfigDict, Field

Vec2 = Tuple[float, float]


class SketchEntityBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str


class RectangleEntity(SketchEntityBase):
    type: Literal["rectangle"] = "rectangle"
    width_mm: float
    height_mm: float
    origin_mm: Vec2 = (0.0, 0.0)
    rotation_deg: float = 0.0


class CircleEntity(SketchEntityBase):
    type: Literal["circle"] = "circle"
    center_mm: Vec2
    radius_mm: float


SketchEntity = Annotated[Union[RectangleEntity, CircleEntity], Field(discriminator="type")]


class OperationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str


class CreateSketchOperation(OperationBase):
    type: Literal["create_sketch"] = "create_sketch"
    plane: Literal["XY"] = "XY"
    sketch_id: str
    entities: List[SketchEntity] = Field(default_factory=list)
    tolerance: float = 0.001


class ExtrudeOperation(OperationBase):
    type: Literal["extrude"] = "extrude"
    sketch_id: str
    distance: float
    direction: Literal["normal", "reverse"] = "normal"
    operation: Literal["new_body"] = "new_body"


class CutOperation(OperationBase):
    type: Literal["cut"] = "cut"
    sketch_id: str
    depth_mode: Literal["through_all"] = "through_all"
    distance: Optional[float] = None


CoreOp = Annotated[Union[CreateSketchOperation, ExtrudeOperation, CutOperation], Field(discriminator="type")]


class CoreOpsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str
    units: Literal["mm"] = "mm"
    version: str = "coreops.v0"
    note: Optional[str] = None
    operations: List[CoreOp]

