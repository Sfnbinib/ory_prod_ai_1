from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

from iae.contracts.state_schema import JobState
from iae.llm import provider_ollama, provider_openai, registry
from iae.llm.json_guard import call_json_with_validation

PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "response_agent.txt"
FALLBACK_PROMPT = (
    "You are a concise assistant summarizing a Stage-1 CAD job. "
    "Keep message under 3 sentences. Provide actionable next steps. Output JSON only."
)


def _load_prompt() -> str:
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except Exception:
        return FALLBACK_PROMPT


def _payload(state: JobState, ops_summary: str, missing_info: List[str]) -> Dict:
    return {
        "state": state.model_dump(),
        "operations_summary": ops_summary,
        "missing_info": missing_info,
    }


def _dispatch_chat(model_entry: Dict[str, str], system_prompt: str, payload: dict) -> str:
    provider = model_entry.get("provider", "ollama")
    model = model_entry.get("model")
    base_url = model_entry.get("base_url")
    api_key = None
    api_key_env = model_entry.get("api_key_env")
    if api_key_env:
        api_key = os.getenv(api_key_env)
    user_prompt = json.dumps(payload, ensure_ascii=False, indent=2)
    if provider == "openai":
        return provider_openai.chat(model=model, system=system_prompt, user=user_prompt, base_url=base_url, api_key=api_key)
    return provider_ollama.chat(model=model, system=system_prompt, user=user_prompt, base_url=base_url, api_key=api_key)


def respond(state: JobState, ops_summary: str, missing_info: List[str]) -> Dict:
    from pydantic import BaseModel, ConfigDict

    class AssistantResponse(BaseModel):
        model_config = ConfigDict(extra="forbid")
        title: str
        message: str
        suggested_actions: List[str]

    payload = _payload(state, ops_summary, missing_info)
    prompt = _load_prompt()
    model_entry = registry.get_model_entry("response")
    data = call_json_with_validation(
        model=model_entry.get("model"),
        system_prompt=prompt,
        payload=payload,
        pydantic_model_cls=AssistantResponse,
        call_fn=lambda model, system_prompt, payload_json: _dispatch_chat(model_entry, system_prompt, payload_json),
    )
    return data
