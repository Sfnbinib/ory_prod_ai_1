from __future__ import annotations

from typing import Optional

from iae import config


def _get_client():
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("openai package is required for Ollama client") from exc
    return OpenAI(base_url=config.OLLAMA_OPENAI_BASE_URL, api_key="ollama")


def chat(model: str, system: str, user: str, *, temperature: float = 0.2, max_tokens: Optional[int] = None) -> str:
    client = _get_client()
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
        raise RuntimeError(f"Ollama response malformed: {exc}") from exc

