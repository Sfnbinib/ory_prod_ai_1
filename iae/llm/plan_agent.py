from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict

from iae.contracts.context_schema import ContextPayload
from iae.contracts.coreops_schema import CoreOpsPayload
from iae.contracts.dims_schema import DimsPayload
from iae.contracts.perception_schema import PerceptionPayload
from iae.llm.json_guard import call_json_with_validation
from iae.llm import provider_ollama, provider_openai, registry

PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "plan_agent.txt"
FALLBACK_PROMPT = (
    "You are a Senior CAD Automation Engineer. Given perception/dims/context, produce CoreOps v0 JSON. "
    "Use create_sketch + extrude; holes via create_sketch circle + cut through_all. "
    "No 'hole' operation. Units already mm; output JSON only."
)


def _load_prompt() -> str:
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except Exception:
        return FALLBACK_PROMPT


def build_payload(perception: PerceptionPayload, dims: DimsPayload, context: ContextPayload) -> Dict:
    return {
        "perception": perception.model_dump(),
        "dims": dims.model_dump(),
        "context": context.model_dump(),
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
    # default ollama
    return provider_ollama.chat(model=model, system=system_prompt, user=user_prompt, base_url=base_url, api_key=api_key)


def plan_coreops(perception: PerceptionPayload, dims: DimsPayload, context: ContextPayload) -> CoreOpsPayload:
    payload = build_payload(perception, dims, context)
    prompt = _load_prompt()
    model_entry = registry.get_model_entry("plan")
    data = call_json_with_validation(
        model=model_entry.get("model"),
        system_prompt=prompt,
        payload=payload,
        pydantic_model_cls=CoreOpsPayload,
        call_fn=lambda model, system_prompt, payload_json: _dispatch_chat(model_entry, system_prompt, payload_json),
    )
    return CoreOpsPayload.model_validate(data)
