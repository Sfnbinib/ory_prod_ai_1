from __future__ import annotations

from typing import Dict

from iae import config
from iae.contracts.context_schema import ContextPayload
from iae.contracts.coreops_schema import CoreOpsPayload
from iae.contracts.dims_schema import DimsPayload
from iae.contracts.perception_schema import PerceptionPayload
from iae.llm.json_guard import call_json_with_validation


SYSTEM_PROMPT = (
    "You are a Senior CAD Automation Engineer. "
    "Given perception/dims/context, produce CoreOps v0 JSON with operations-based flow. "
    "Use create_sketch + extrude + (optional) circle holes via create_sketch + cut. "
    "Never emit a 'hole' operation. Units are already mm if provided; do not rescale."
)


def build_payload(perception: PerceptionPayload, dims: DimsPayload, context: ContextPayload) -> Dict:
    return {
        "perception": perception.model_dump(),
        "dims": dims.model_dump(),
        "context": context.model_dump(),
    }


def plan_coreops(perception: PerceptionPayload, dims: DimsPayload, context: ContextPayload) -> CoreOpsPayload:
    payload = build_payload(perception, dims, context)
    data = call_json_with_validation(
        model=config.MODEL_PLANNER,
        system_prompt=SYSTEM_PROMPT,
        payload=payload,
        pydantic_model_cls=CoreOpsPayload,
    )
    return CoreOpsPayload.model_validate(data)

