from __future__ import annotations

import os
from typing import Optional


def _get_client(base_url: Optional[str] = None, api_key: Optional[str] = None):
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("openai package is required for OpenAI provider") from exc
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAI(base_url=base_url, api_key=key)


def chat(
    model: str,
    system: str,
    user: str,
    *,
    temperature: float = 0.2,
    max_tokens: Optional[int] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> str:
    client = _get_client(base_url=base_url, api_key=api_key)
    resp = client.chat.completions.create(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    try:
        return resp.choices[0].message.content or ""
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"OpenAI response malformed: {exc}") from exc

