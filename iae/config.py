from __future__ import annotations

import os
from pathlib import Path

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_OPENAI_BASE_URL = os.getenv("OLLAMA_OPENAI_BASE_URL", f"{OLLAMA_BASE_URL}/v1")

MODEL_PLANNER = os.getenv("MODEL_PLANNER", "qwen2.5-coder:7b-instruct")
MODEL_CHAT = os.getenv("MODEL_CHAT", "llama3.2:3b")

USE_LLM = os.getenv("USE_LLM", "false").lower() in {"1", "true", "yes", "on"}

DEFAULT_THICKNESS_MM = float(os.getenv("DEFAULT_THICKNESS_MM", "10.0"))

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.getenv("DATA_DIR", REPO_ROOT / "data"))
JOBS_DIR = Path(os.getenv("IAE_JOBS_ROOT", DATA_DIR / "jobs"))
EVAL_SET_DIR = Path(os.getenv("EVAL_SET_DIR", DATA_DIR / "eval_set"))

