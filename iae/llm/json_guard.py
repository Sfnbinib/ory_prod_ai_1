from __future__ import annotations

import json
from typing import Callable, Type

from pydantic import BaseModel, ValidationError

from iae.llm import provider_ollama


def _format_prompt(system_prompt: str, payload: dict) -> str:
    return (
        f"{system_prompt}\n\n"
        "Return ONLY valid JSON for the following payload:\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def call_json_with_validation(
    model: str,
    system_prompt: str,
    payload: dict,
    pydantic_model_cls: Type[BaseModel],
    *,
    max_retries: int = 2,
    call_fn: Callable[[str, str, dict], str] | None = None,
) -> dict:
    user_prompt = _format_prompt(system_prompt, payload)
    last_error: str | None = None

    for _ in range(max_retries + 1):
        try:
            if call_fn:
                raw = call_fn(model, system_prompt, payload)
            else:
                raw = provider_ollama.chat(model=model, system="You are a JSON-only API.", user=user_prompt)
            data = json.loads(raw)
            validated = pydantic_model_cls.model_validate(data)
            return validated.model_dump()
        except (json.JSONDecodeError, ValidationError, Exception) as exc:  # noqa: BLE001
            last_error = str(exc)
            user_prompt = (
                f"{system_prompt}\n\n"
                "The previous output was invalid. Fix the JSON to satisfy the schema. "
                "Do not add commentary. Only output JSON.\n"
                f"Validation error:\n{last_error}\n\n"
                f"Original payload:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
            )
    raise RuntimeError(f"Failed to get valid JSON from model after retries: {last_error}")
