# Stage-1 Layout and Artifacts (AI MODEL)

## Canonical directories
- `apps/api/` — FastAPI admin endpoints to create/upload/run/download jobs.
- `iae/pipeline/steps/` — pipeline step modules (normalize, perception stub, dims, context, plan, cad, export, finalize).
- `iae/contracts/` — shared Pydantic schemas (state, coreops, perception, dims, context).
- `iae/storage/` — filesystem helpers; `artifacts.py` manages job folders and packaging.
- `iae/llm/` — optional Ollama-backed Plan/Response agents (off by default via `USE_LLM`).
- `iae/eval/` — placeholder for evaluation harness.
- `data/jobs/` — canonical job root (one folder per `job_id`, override via `IAE_JOBS_ROOT`).
- `data/eval_set/` — curated evaluation samples (placeholder).

## Artifacts layout per job
```
data/jobs/<job_id>/
  input.png
  normalized.png
  perception.json
  contours.png
  dims.json
  context.json
  coreops.json
  model.stl
  project.zip
  report.json
  assistant_response.json
  state.json          # matches iae.contracts.state_schema.JobState
  events.log          # JSONL trace of pipeline events
```

Helpers:
- `job_dir` / `ensure_job` for path setup.
- `write_json` / `read_json` for JSON artifacts.
- `append_event` for JSONL audit.
- `list_artifacts` to enumerate files.
- `build_project_zip` to package a job.

## Pipeline steps (one-run MVP)
1) **input_step** — verify `input.png`, init state/event.
2) **normalize_step** — autocontrast to `normalized.png`.
3) **perception_step** — stub perception + `perception.json` + `contours.png`.
4) **dims_step** — stub `dims.json`.
5) **context_step** — `context.json` with defaults.
6) **plan_step** — deterministic CoreOps v0 (or Ollama PlanAgent if `USE_LLM=true`).
7) **cad_step** — stub STL via trimesh/ASCII fallback.
8) **export_step** — `project.zip`.
9) **log_finalize_step** — `report.json` + `assistant_response.json` (LLM optional).

## How to run (one-run MVP)
1) Start API: `uvicorn apps.api.main:app --reload --port 8000`.
2) Health: `curl http://127.0.0.1:8000/health`.
3) Create job: `curl -X POST http://127.0.0.1:8000/admin/jobs`.
4) Upload image: `curl -X POST -F "file=@/path/to/input.png" http://127.0.0.1:8000/admin/jobs/<job_id>/upload`.
5) Run: `curl -X POST 'http://127.0.0.1:8000/admin/jobs/<job_id>/run?force=true'`.
6) Fetch state: `curl http://127.0.0.1:8000/admin/jobs/<job_id>`.
7) List artifacts: `curl http://127.0.0.1:8000/admin/jobs/<job_id>/artifacts`.
8) Download artifacts: `curl -O http://127.0.0.1:8000/admin/jobs/<job_id>/download`.

## Optional local LLM (Ollama)
- Config: `iae/config.py` (`USE_LLM`, `MODEL_PLANNER`, `MODEL_CHAT`, `OLLAMA_OPENAI_BASE_URL`).
- Enable: `export USE_LLM=true` before running API.
- Pull models: `ollama pull qwen2.5-coder:7b-instruct`, `ollama pull llama3.2:3b`.
- Registry: `iae/llm/model_registry.json` (provider/model/base_url/api_key_env per purpose).
- Prompts: `iae/llm/prompts/plan_agent.txt`, `iae/llm/prompts/response_agent.txt`.
- If LLM fails or disabled, pipeline falls back to deterministic outputs.

## Eval harness
- Script: `python -m iae.eval.eval_harness`
- Reads cases in `data/eval_set/*`, checks required artifacts + coreops schema + non-empty STL, writes `data/eval_set/eval_report.json`.

## CORS / ports
- API default port: 8000 (adjust uvicorn).
- CORS allows http://localhost:* and http://127.0.0.1:* for local dev.
