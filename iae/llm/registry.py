from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

from iae import config

REGISTRY_PATH = Path(__file__).resolve().parent / "model_registry.json"


def _default_entry(purpose: str) -> Dict[str, Any]:
    return {
        "provider": "ollama",
        "model": config.MODEL_PLANNER if purpose == "plan" else config.MODEL_CHAT,
        "base_url": config.OLLAMA_OPENAI_BASE_URL,
        "api_key_env": "OLLAMA_API_KEY",  # usually not needed; placeholder
        "purpose": purpose,
    }


def load_registry() -> Dict[str, Dict[str, Any]]:
    if REGISTRY_PATH.exists():
        try:
            data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return {entry.get("purpose", "plan"): entry for entry in data}
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def get_model_entry(purpose: str) -> Dict[str, Any]:
    registry = load_registry()
    return registry.get(purpose) or _default_entry(purpose)

