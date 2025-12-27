# Repository Report (AI MODEL)

## Directory snapshot (depth 4, pruned)
- Roots: `ikonaris-iae-stage1/` (Stage1 engine), `ai-core/` (LLM proxy), `back/`, legacy admin/front monorepos (`orynd_stage1_admin_portal*`, `orynd-stage1-monorepo`).
- New Stage-1 scaffolding: `apps/api/`, `iae/` (contracts, pipeline, storage, LLM helpers), `docs/README_STAGE1.md`.
- Data-heavy areas (excluded from tree): `ikonaris-iae-stage1/datasets`, `runs`, `jobs`, `wandb`.

## FastAPI entrypoints
- `apps/api/main.py` — admin API (create/upload/run/download jobs for MVP pipeline).
- `ai-core/app/main.py` — LLM wrapper over vLLM (`/health`, `/v1/complete`, `/v1/embed`).
- Stage1 services inside `ikonaris-iae-stage1/`: `gateway/app.py`, `cad/app.py`, `auto_labeler/app.py`, `vectorizer/app.py`, `perception/app.py`, `teacher_router/app.py`, `scale_fit/app.py`, `trainer/app.py`, `ip_registry/app.py`.
- Legacy/archived: `orynd_stage1_admin_portal/backend/main.py`, `orynd_stage1_admin_portал/backend/main.py`.

## Pipeline runners / orchestrators
- New one-run pipeline: `iae/pipeline/runner.py` (input→normalize→perception stub→dims→context→plan→cad→export→finalize). Optional Ollama Plan/Response agents via `USE_LLM`.
- Stage1 orchestrator: `ikonaris-iae-stage1/engine/pipeline_orchestrator.py` (LLM/search/vision stubs → CAD export).
- CLI helpers: `ikonaris-iae-stage1/engine/cli.py`, `debug_runner.py`.

## Artifact & job storage
- Canonical jobs: `data/jobs/<job_id>/` (configurable via `IAE_JOBS_ROOT`), packaged by `iae/storage/artifacts.py`.
- Stage1 engine jobs: `ikonaris-iae-stage1/jobs/iae_stage1/job_*` (existing).
- Training/eval assets: `ikonaris-iae-stage1/{datasets,runs,weights,previews,logs,debug}`.

## CoreOps / schema formats
- New CoreOps v0 (operations-based) in `iae/contracts/coreops_schema.py`.
- ORYND Part v0 spec for Stage1 engine: `ikonaris-iae-stage1/docs/orynd_format_v0.md`, implemented in `engine/orynd_format.py`.

## CAD / executor code
- CadQuery service: `ikonaris-iae-stage1/cad/app.py`.
- Stage1 CAD helpers: `ikonaris-iae-stage1/engine/cad_client.py`, `cad_plate_with_holes.py`.
- MVP STL stub uses `trimesh` (fallback ASCII STL) in `iae/pipeline/runner.py`.

## Eval harness / tests
- Stage1 scripts: `ikonaris-iae-stage1/scripts/*`, `tools/*`, `debug_runner.py`, `engine/cli.py inspect/export`.
- New eval placeholder: `iae/eval/`.

## Frontend touchpoints
- None in this repo for MVP; admin interaction via REST (apps/api). Legacy frontends exist in `orynd_stage1_admin_portal/frontend` and `orynd-stage1-monorepo/apps/frontend` but not wired to the new pipeline API.

## How to run backend now
- MVP pipeline API: `uvicorn apps.api.main:app --reload --port 8000`.
- Use curl:
  - Create job: `curl -X POST http://127.0.0.1:8000/admin/jobs`
  - Upload: `curl -X POST -F "file=@/path/to/input.png" http://127.0.0.1:8000/admin/jobs/<job_id>/upload`
  - Run: `curl -X POST http://127.0.0.1:8000/admin/jobs/<job_id>/run`
  - State: `curl http://127.0.0.1:8000/admin/jobs/<job_id>`
  - Download: `curl -O http://127.0.0.1:8000/admin/jobs/<job_id>/download`
- ai-core (LLM proxy): `uvicorn ai-core.app.main:app --reload --port 8080` (requires vLLM upstream).

## How to run frontend now
- Not applicable for the new MVP pipeline; existing legacy frontends are not wired to `apps/api`.

## Current artifacts paths
- New pipeline: `data/jobs/<job_id>/` (+ `project.zip`).
- Stage1 engine: `ikonaris-iae-stage1/jobs/iae_stage1/job_*`.
- Logs: `data/jobs/<job_id>/events.log`; Stage1 logs under `ikonaris-iae-stage1/logs/`.

## Gaps vs Stage-1 MVP
- LLM optional: Ollama not bundled; set `USE_LLM=true` and pull models (`qwen2.5-coder:7b-instruct`, `llama3.2:3b`) to enable.
- CAD/export is STL stub only; STEP not wired yet.
- No frontend UI for the new pipeline; interaction via REST only.
- Stage1 heavy datasets/runs not normalized into git; keep storage settings consistent before production use.
