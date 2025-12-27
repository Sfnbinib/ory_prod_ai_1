from __future__ import annotations

from typing import Dict, List

from iae.contracts.state_schema import JobState
from iae.llm.json_guard import call_json_with_validation
from iae import config  # noqa: F401


SYSTEM_PROMPT = (
    "You are a concise assistant summarizing a Stage-1 CAD job. "
    "Keep message under 3 sentences. Provide actionable next steps."
)


def _payload(state: JobState, ops_summary: str, missing_info: List[str]) -> Dict:
    return {
        "state": state.model_dump(),
        "operations_summary": ops_summary,
        "missing_info": missing_info,
    }


def respond(state: JobState, ops_summary: str, missing_info: List[str]) -> Dict:
    from pydantic import BaseModel, ConfigDict

    class AssistantResponse(BaseModel):
        model_config = ConfigDict(extra="forbid")
        title: str
        message: str
        suggested_actions: List[str]

    payload = _payload(state, ops_summary, missing_info)
    data = call_json_with_validation(
        model=config.MODEL_CHAT,
        system_prompt=SYSTEM_PROMPT,
        payload=payload,
        pydantic_model_cls=AssistantResponse,
    )
    return data

