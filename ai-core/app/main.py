import os
from typing import List

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

DEFAULT_MODEL = "meta-llama/Meta-Llama-3.1-8B-Instruct"
DEFAULT_SYSTEM_PROMPT = (
    "You are ORYND assistant. Keep answers concise, structured, and actionable."
)

VLLM_HOST = os.getenv("VLLM_HOST", "vllm")
VLLM_PORT = int(os.getenv("VLLM_PORT", "8001"))
VLLM_BASE_URL = os.getenv("VLLM_BASE_URL", f"http://{VLLM_HOST}:{VLLM_PORT}")
MODEL_ID = os.getenv("MODEL_ID", DEFAULT_MODEL)
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", DEFAULT_SYSTEM_PROMPT)
REQUEST_TIMEOUT = float(os.getenv("VLLM_TIMEOUT_SECONDS", "60"))

app = FastAPI(title="ORYND AI Core")


class CompletionRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    max_tokens: int = Field(512, ge=1, le=2048)
    temperature: float = Field(0.7, ge=0.0, le=2.0)


class CompletionResponse(BaseModel):
    text: str


class EmbeddingRequest(BaseModel):
    texts: List[str]

    @field_validator("texts")
    @classmethod
    def validate_texts(cls, texts: List[str]):  # noqa: D417
        if not texts:
            raise ValueError("texts must not be empty")
        return texts


class EmbeddingResponse(BaseModel):
    embeddings: List[List[float]]


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "model": MODEL_ID}


async def _post_to_vllm(payload: dict) -> httpx.Response:
    url = f"{VLLM_BASE_URL}/v1/chat/completions"
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.post(url, json=payload)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Upstream error: {exc}") from exc

    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=response.text)

    return response


@app.post("/v1/complete", response_model=CompletionResponse)
async def complete(request: CompletionRequest) -> CompletionResponse:
    payload = {
        "model": MODEL_ID,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request.prompt},
        ],
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
    }

    response = await _post_to_vllm(payload)
    data = response.json()

    try:
        choice = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, AttributeError) as exc:
        raise HTTPException(status_code=502, detail="Malformed response from vLLM") from exc

    return CompletionResponse(text=choice)


@app.post("/v1/embed", response_model=EmbeddingResponse)
async def embed(request: EmbeddingRequest) -> EmbeddingResponse:
    # Placeholder implementation until embeddings are wired up downstream
    embeddings = [[0.0] * 3 for _ in request.texts]
    return EmbeddingResponse(embeddings=embeddings)
