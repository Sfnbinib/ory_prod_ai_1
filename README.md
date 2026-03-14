I'll analyze the repository structure for you.Let me gather additional structural information about the key directories:Based on my analysis of the repository, here is the high-level mapping:

## Repository purpose

**AI/ML geometry production system** combining Stage 1 CAD automation engine with supporting services and legacy admin infrastructure. The system ingests images, processes them through a perception→planning→CAD execution pipeline, and generates 3D models (STL/CAD). Contains ML training infrastructure, legacy admin portals, and new MVP pipeline APIs.

---

## Top-level structure

```
ory_prod_ai_1/
├── ai-core/                           # LLM wrapper service (vLLM endpoints)
├── apps/                              # New MVP microservices
│   └── api/                           # Admin job API (FastAPI)
├── iae/                               # New generalized pipeline framework
│   ├── contracts/                     # Schema definitions (CoreOps v0, perception, dims, context)
│   ├── llm/                           # LLM agents (plan, response), model registry, providers
│   ├── pipeline/                      # Pipeline orchestration (runner.py)
│   ├── storage/                       # Job artifacts management
│   ├── eval/                          # [Experimental] Evaluation harness placeholder
│   └── config.py                      # Environment config
├── iae/                               # (duplicate reference path noted in legacy)
├── ikonaris-iae-stage1/               # PRIMARY Stage 1 geometry engine (legacy/main)
│   ├── engine/                        # Pipeline orchestrator, CAD client, perception stub
│   ├── gateway/                       # HTTP API gateway for Stage 1
│   ├── trainer/                       # Training code & Dockerfile
│   ├── perception/                    # Geometry2D perception service
│   ├── scripts/                       # Dataset generation, AWS packaging, automation
│   ├── tools/                         # CLI utilities for ops/debug/stats
│   ├── docs/                          # STRUCTURE_STAGE1.md, engine_stage1.md, etc.
│   └── {datasets, runs, weights}/     # Training/eval artifacts (data-heavy, often .gitignored)
├── orynd-stage1-monorepo/             # [Legacy/archived] Older monorepo
│   ├── apps/
│   │   ├── backend/                   # Legacy FastAPI backend
│   │   ├── frontend/                  # React/Next.js frontend (not wired to MVP)
│   │   └── model_structure/           # SQLModel service (dataset/experiment tracking)
│   ├── ml/                            # ML training configs & scripts
│   └── docker-compose.yml
├── orynd_stage1_admin_portal/         # [Legacy] Admin portal (keep unchanged)
│   ├── backend/
│   └── frontend/
├── orynd_stage1_admin_portал/         # [Legacy variant] Cyrillic directory name copy
│   ├── backend/
│   └── frontend/
├── docs/                              # Repository-level documentation
├── STRUCTURE.md                       # High-level structure guide
├── REPORT.md                          # Entrypoints & pipeline overview
└── {data, debug, scripts, tools}/     # Shared artifacts & utilities
```

---

## Likely entrypoints

| Entrypoint | Path | Purpose | Status |
|---|---|---|---|
| **MVP Admin API** | `apps/api/main.py` | Job creation, upload, run, state tracking (FastAPI) | **Active MVP** |
| **Stage 1 Gateway** | `ikonaris-iae-stage1/gateway/app.py` | HTTP wrapper for Stage 1 engine | **Legacy (active)** |
| **AI Core LLM** | `ai-core/app/main.py` | OpenAI-compatible endpoints (`/v1/complete`, `/v1/embed`) | **Active** |
| **Model Structure** | `orynd-stage1-monorepo/apps/model_structure/app/main.py` | Dataset/experiment/model version tracking (SQLModel) | **Legacy (optional)** |
| **Legacy Backend** | `orynd-stage1-monorepo/apps/backend/app/main.py` | Training job manager, analytics (deprecated in favor of MVP) | **Legacy** |
| **Pipeline Runner** | `iae/pipeline/runner.py` | Main orchestration: normalize→perception→dims→context→plan→cad→export | **MVP core** |
| **LLM Plan Agent** | `iae/llm/plan_agent.py` | Optional: LLM-based CoreOps generation from perception/dims/context | **Experimental (opt-in)** |

---

## Architecture-critical files

1. **`iae/contracts/*.py`** — Schema definitions (perception, dims, context, CoreOps v0, state, job state)
   - `coreops_schema.py` — Core operations (create_sketch, extrude, cut) for CAD generation
   - `perception_schema.py` — 2D contours & primitives from image analysis
   - `state_schema.py` — Job state tracking (steps, artifacts, errors)

2. **`iae/pipeline/runner.py`** — Full pipeline orchestration
   - Steps: normalize→perception→dims→context→plan→cad→export→finalize
   - Optional LLM planning (conditional on `USE_LLM` env var)
   - State management & artifact persistence

3. **`iae/llm/{plan_agent, response_agent, registry}.py`** — LLM orchestration
   - Model registry (Ollama/OpenAI)
   - Plan agent (perception→coreops)
   - Response agent (job summary & suggestions)

4. **`iae/config.py`** — Central environment configuration
   - LLM endpoints & model names
   - Job root directory
   - Thickness defaults

5. **`apps/api/main.py`** — MVP REST API
   - Job lifecycle endpoints: create, upload, run, get state, download

6. **`ikonaris-iae-stage1/engine/pipeline_orchestrator.py`** — Stage 1 legacy orchestrator
   - Older geometry pipeline (superseded by MVP but still available)

7. **`iae/storage/artifacts.py`** — Job artifact I/O
   - Read/write JSON state, images, CAD files
   - Job directory structure management

---

## Key subsystem candidates

| Subsystem | Files/Dirs | Type | Notes |
|---|---|---|---|
| **Image Perception** | `ikonaris-iae-stage1/perception/` (stub), LLM agents | Backend | Detects contours, primitives, dims from images; LLM-based planning optional |
| **CAD Generation** | `iae/contracts/coreops_schema.py`, `iae/pipeline/runner.py` (CAD steps) | Backend | CoreOps v0 (sketch + extrude/cut); STL/STEP output via CadQuery or trimesh |
| **LLM Integration** | `iae/llm/` | Backend | Ollama/OpenAI providers, plan/response agents, JSON validation guard |
| **Storage/Jobs** | `iae/storage/artifacts.py`, `data/jobs/<job_id>/` | Infrastructure | Canonical job structure, artifact zipping, state persistence |
| **Configuration** | `iae/config.py`, `.env`, model registry | Infrastructure | Centralized env-driven config; optional model registry JSON |
| **Training** | `orynd-stage1-monorepo/ml/` + `ikonaris-iae-stage1/trainer/` | Backend | Geometry2D model training; legacy analytics CSV tracking |
| **Frontend (Legacy)** | `orynd-stage1-monorepo/apps/frontend/`, `orynd_stage1_admin_portal*/frontend/` | Frontend | React/Next.js; **not wired to MVP API** |

---

## Possible legacy/experimental areas

| Area | Indicator | Status | Notes |
|---|---|---|---|
| **orynd-stage1-monorepo/** | Marked "keep paths unchanged" in STRUCTURE.md | Legacy/Stable | Older monorepo; keep for reference; backend/frontend decoupled from MVP |
| **orynd_stage1_admin_portal[*]/** | Multiple variants (ASCII & Cyrillic); "keep paths unchanged" | Legacy/Archived | Duplicate variants of same portal; do not modify |
| **orynd_stage1_monorepo_analytics.zip** | Zipped archive in root | Archive | Reference only; do not modify |
| **iae/eval/** | Directory exists but empty/placeholder | Experimental | Intended evaluation harness; not yet implemented |
| **ikonaris-iae-stage1/engine/** | Well-documented but Stage 1; MVP pipeline in `iae/` | Legacy (active) | Original orchestrator; superseded by `iae/pipeline/runner.py` for MVP |
| **LLM-based planning** | Conditional on `USE_LLM=true` env var, fallback prompts, optional imports | Experimental | Not required for MVP; planning agents (`plan_agent.py`, `response_agent.py`) are optional |
| **Frontend integrations** | Admin portals exist but REST API only (`apps/api/`) documented | Legacy | No integrated frontend in MVP; legacy portals disconnected |
| **ikonaris-iae-stage1/datasets/, runs/, weights/** | .gitignored; data-heavy | Excluded | Training artifacts; not tracked in repo |

---

## Summary

This is a **hybrid production + experimental ML system** with:
- **MVP core**: `iae/` (new pipeline framework) + `apps/api/` (admin REST API)
- **Legacy engine**: `ikonaris-iae-stage1/` (Stage 1 geometry; still active but superseded in MVP pipeline)
- **Archive**: `orynd-stage1-monorepo/`, `orynd_stage1_admin_portal/` (keep stable, no modifications)
- **Optional LLM layer**: Plan/response agents (opt-in via `USE_LLM`)
- **No active frontend**: Portals exist but disconnected; API-first architecture




## 1. Inspection boundaries
- Inspected archive: `/Users/savelijfilcagin/Cursor_Projects/COMPANY_ORYND_Code/archive/ai_model3_artifact.zip`
- Mode: read-only archive inspection only; no extraction into project tree, no edits, no patches, no refactors.
- Focused on execution-relevant code trees and real job artifacts inside archive:
  - `work/AI MODEL_3/apps/api`
  - `work/AI MODEL_3/iae/*`
  - `work/AI MODEL_3/tools/*`, `work/AI MODEL_3/scripts/*`
  - sampled `work/AI MODEL_3/data/jobs/*` states/artifacts
  - compared with parallel stacks (`ikonaris-iae-stage1`, `orynd_stage1_admin_portal`, `orynd-stage1-monorepo`, `ai-core`)
- Limitation: archive is very large (~492k paths, mostly datasets), so deep line-by-line inspection was prioritized for entrypoints/orchestrators/pipeline code over dataset content.

## 2. Main entrypoints
- Backend:
  - `work/AI MODEL_3/apps/api/main.py` (FastAPI, main operational API)
  - Endpoints: `/admin/jobs`, `/admin/jobs/{job_id}/upload`, `/admin/jobs/{job_id}/run`, `/admin/jobs/{job_id}/artifacts*`, `/admin/jobs/{job_id}/download`, `/admin/jobs/{job_id}/edit`, `/health`
- Frontend:
  - `work/AI MODEL_3/apps/web/lib/chat_orchestrator.ts` (API client module only; no app pages found in this subtree)
  - Expects `/v1/chat/*` endpoints (not present in `apps/api/main.py`)
- Runner/worker/job:
  - `work/AI MODEL_3/iae/pipeline/runner.py` (central pipeline executor)
  - `work/AI MODEL_3/tools/run_job_dry.py` (dry-run orchestrated invocation)
  - `work/AI MODEL_3/tools/jobctl.py` (CLI operator for API jobs)
- CLI:
  - `work/AI MODEL_3/scripts/job_cli.sh`, `scripts/e2e_demo.py`, `scripts/e2e_demo.sh`
  - Alternate stub CLI: `work/AI MODEL_3/iae/sketch_pipeline/run.py`

## 3. Orchestrators and control layer
- `apps/api/main.py` (`run_job`) — **active**
  - Inputs: `job_id`, uploaded `input.png`, query params `mode`, `force`, `case`
  - Calls: `runner.run(...)` and optionally `run_job_dry(...)`
  - Effects: state transitions, event logging, artifact indexing, macros generation, zip packaging
  - Returns: `JobState`-like JSON
- `iae/pipeline/runner.py` (`run`) — **active, centralized core orchestrator**
  - Inputs: `job_id`, `force`, `strict_paid`, env flags (`PIPELINE_MODE`, feature flags)
  - Calls downstream:
    - geometry: `iae.geom_runtime.run_geometry`
    - context: `iae.pipeline.context_agent.run`
    - planning:
      - strict-paid: `iae.agents.plan_agent.generate_coreops` (Gemini/OpenAI HTTP)
      - non-strict optional: `iae.llm.plan_agent.plan_coreops`
      - fallback deterministic plan in code
    - preview: `tools/preview_build.py` dynamic load
    - final response optional: `iae.llm.response_agent.respond`
  - Outputs/effects: writes all pipeline artifacts + `state.json`, `events.log/events.jsonl`, `metrics/*`, `summary/report/timeline`, `project.zip`
- `iae/pipeline/context_agent.py` (`run`) — **active analytics sub-orchestrator**
  - Inputs: perception + dims + view metadata
  - Calls: context routing/heuristics, optional LLM augmentation, Stage-B context outputs
  - Outputs: `context.json`, `context_state.json`, `planning_hints.json`, `context/*`
- `iae/sketch_pipeline/pipeline.py` (`SketchPipeline`) — **parallel/likely legacy stub**
  - Separate fixed order `PerceptionStage -> GeometryStage -> ContextStage`
- `iae/sketch_pipeline/orchestrator.py` — **parallel/likely legacy**
  - YAML-driven stage runner with schema validation and caching
- `iae/orchestrator/model_orchestrator.py` — **unclear/likely auxiliary**
  - HTTP client wrapper for `/admin/jobs/*`; not observed as API server entrypoint
- `ikonaris-iae-stage1/engine/pipeline_orchestrator.py` — **parallel older/full engine**
  - Full separate Stage1 pipeline implementation exists, but current `apps/api/main.py` run path does not call it directly.
- `iae/integrations/orchestrator_adapter.py` — **auxiliary/unclear**
  - Has `mode=real|mvp` adapter API but not observed as main API path.

## 4. Geometry block
- Overview:
  - Active geometry runtime is `iae/geom_runtime/*`, producing `03_geom/*` artifacts.
- Files/modules:
  - `iae/geom_runtime/runtime.py` (pipeline)
  - `iae/geom_runtime/yolo_infer.py` (Ultralytics YOLO inference)
  - `iae/geom_runtime/opencv_post.py` (contours/circles/lines)
  - `iae/geom_runtime/fusion.py` (normalization + dedupe + fallback outline)
  - `iae/geom_runtime/weights.py` (weight resolution)
  - `iae/geom_runtime/schemas.py` (output payload builders)
- Internal sequence (confirmed):
  1. Resolve YOLO weights.
  2. Run YOLO detections.
  3. Run OpenCV contour/circle/line detectors.
  4. Fuse/dedupe detections.
  5. Build `geometry2d_raw.json` + `sketch_2d.json`.
  6. Render overlays (`input_annotated.png`, `contours.png`, `circles.png`).
  7. Emit metrics/logs.
- Inputs:
  - `input.png` path, model weights, preset/env config
- Outputs:
  - `03_geom/geometry2d_raw.json`
  - `03_geom/geometry2d_fused.json`
  - `03_geom/sketch_2d.json`
  - `03_geom/geom.metrics.json`
  - `03_geom/weights_resolved.json`
  - overlays + `03_geom/geom.log`
  - plus runner-generated compatibility outputs: `03_geom/compat/perception.json`, `03_geom/compat/dims.json`
- Orchestration:
  - Called from `runner.py` step `geom_step`; then consumed by `perception_step`, `dims_step`, `context_step`, and `plan_step`.

## 5. Analytics block
- Overview:
  - Analytics/planning logic is split across context reasoning, planning agents, optional LLM routing, and final response generation.
- Files/modules/agents:
  - Context analytics: `iae/pipeline/context_agent.py`, `iae/pipeline/context_store.py`
  - LLM routing/registry: `iae/llm/registry.py`, `iae/llm/model_registry.json`, `iae/llm/json_guard.py`
  - Plan generation:
    - strict-paid planner: `iae/agents/plan_agent.py`
    - optional non-strict planner: `iae/llm/plan_agent.py`
  - Response summarization: `iae/llm/response_agent.py`
  - Stub side agents (present, weakly integrated): `iae/agents/promptformer/agent.py`, `iae/agents/search/agent.py`, `iae/agents/orchestrator/agent.py`
- Internal sequence (typical):
  1. Context facts extraction from perception/dims.
  2. Complexity score + route decision (`deterministic` vs `api_llm`).
  3. Optional context LLM augmentation.
  4. Stage-B outputs: `features/assumptions/hypotheses/ops_plan`, hard-fail gate + fixpack pass.
  5. Plan generation:
     - strict-paid via Gemini/OpenAI HTTP JSON plan output
     - or optional LLM plan
     - or deterministic fallback CoreOps
  6. Optional response LLM for final assistant message.
- Inputs/outputs:
  - Inputs: perception/dims/context/user request/geometry outputs
  - Outputs: `context.json`, `planning_hints.json`, `context/*`, planning artifacts, `assistant_response.json`, LLM traces (`context/llm_calls.json`, `llm/calls.jsonl`)
- Orchestration coupling:
  - Invoked directly by `runner.py`; API layer controls mode and strict-paid gating.

## 6. Backend integration
- Request flow (active API):
  1. `POST /admin/jobs` creates job folder + initial `state.json`.
  2. `POST /admin/jobs/{job_id}/upload` stores `input.png`.
  3. `POST /admin/jobs/{job_id}/run` selects mode and executes pipeline.
  4. `GET /admin/jobs/{job_id}` reads `state.json`.
  5. Artifact and zip endpoints serve filesystem outputs.
  6. Optional post-run edit/macros endpoints update artifacts.
- Handlers/services/adapters:
  - Handlers are in one file (`apps/api/main.py`); no separate service layer.
  - Core execution delegated to `iae.pipeline.runner`.
  - Edit endpoint bridges to:
    - `iae.edits.coreops_patch.apply_coreops_patch`
    - optional CAD bridge `iae.cad.coreops_to_cad_adapter.build_cad_exec_request`
    - optional import from `ikonaris-iae-stage1/engine/cad_plate_with_holes.py` for STEP regen.
- Validation/serialization:
  - Pydantic models: `JobState`, `StepState`, `ArtifactState`, `ErrorEntry`, and edit payload.
  - Contract schemas in `iae/contracts/*` enforce core payloads.
- Output handling:
  - Artifacts tracked in `state.artifacts`.
  - Events appended to `events.log` and `events.jsonl`.
  - Zip generated by `iae/storage/artifacts.py::build_project_zip`.

## 7. Frontend integration
- Structure:
  - `apps/web` contains only `lib/chat_orchestrator.ts` (client helper).
  - Additional full frontends exist in parallel projects:
    - `orynd-stage1-monorepo/apps/frontend` (training UI)
    - `orynd_stage1_admin_portal/frontend` (billing/account UI)
- Backend communication:
  - `apps/web/lib/chat_orchestrator.ts` expects:
    - `POST /v1/chat/submit`
    - `GET /v1/chat/status`
    - `GET /v1/chat/artifacts`
  - Active API (`apps/api/main.py`) exposes only `/admin/jobs/*` and `/health`.
- Job/result/status flow:
  - In active backend, status flow is `/admin/jobs/{job_id}` polling and artifact retrieval via `/admin/jobs/{job_id}/artifacts*`.
- Gaps/uncertainty:
  - Frontend integration for `apps/web` appears **partial/mismatched** with current API routes.
  - Separate portal/monorepo frontends target different backend domains (billing/training), not the active Stage1 job API.

## 8. End-to-end pipeline
1. Create job directory and initialize `state.json`.
2. Upload input image as `input.png`.
3. Run endpoint normalizes mode:
   - `dry` -> `run_job_dry`
   - `real/paid` -> `runner.run(strict_paid=True, PIPELINE_MODE=paid)`
   - `mvp/auto` -> `runner.run(...)`
4. `input_step`: verify input + write stage metadata (`00_input/*`).
5. `normalize_step`: produce `normalized.png`.
6. `search_step`: currently placeholder/skip behavior with `01_search/*`.
7. `geom_step`: execute geometry runtime and produce `03_geom/*`.
8. `perception_step`:
   - strict-paid: uses `03_geom/compat/perception.json` (skip-marked)
   - non-strict: expects root `perception.json` path.
9. `dims_step`:
   - strict-paid: uses `03_geom/compat/dims.json`
   - non-strict: derives `dims.json` from geometry
10. `sizegrid_pre_step`: writes `sizegrid_pre.json` (+ `02_sizegrid/sizegrid_pre.json`).
11. `context_step`: runs context agent and writes context artifacts.
12. `plan_step`:
   - strict-paid: external API plan generation (Gemini/OpenAI)
   - non-strict: optional LLM planner or deterministic fallback CoreOps
13. `sizegrid_final_step`: derive final sizegrid from plan+dims.
14. `cad_step`:
   - dry: skipped
   - strict-paid: stub usage guarded
   - non-strict: generates `model.stl` (box fallback)
15. `export_step`: create `project.zip`.
16. `preview_step`: generate `public/preview.glb` + manifest.
17. `log_finalize_step`: write `report.json`, `summary.json`, `timeline.md`, optional LLM `assistant_response.json`, metrics.
18. API returns final serialized state; artifacts downloadable.

## 9. Inputs, outputs, artifacts, and storage
- Inputs:
  - Primary: uploaded image (`input.png`)
  - Optional: `prompt.txt`, `meta.json`, edit params (`thickness_mm`, `hole_diameter_mm`)
  - Env/config inputs: model selection, API keys, mode flags
- Outputs:
  - State/status: `state.json`, `summary.json`, `report.json`, `timeline.md`
  - Geometry/context/plan/cad/export artifacts (root + staged subdirs)
  - `assistant_response.json`, `project.zip`
- Intermediate artifacts:
  - `00_input/*`, `01_search/*`, `02_sizegrid/*`, `03_geom/*`, `04_context/*`, `05_plan/*`, `06_cad/*`, `07_exports/*`
  - `context/*` Stage-B artifacts (`features`, `assumptions`, `ops_plan`, etc.)
- Logs/traces:
  - `events.log`, `events.jsonl`
  - `context_snapshots.jsonl`
  - `metrics/stage_timings.json`, `metrics/run_summary.json`
  - `llm/calls.jsonl`, `context/llm_calls.json`
- Exported/generated files:
  - `project.zip` (curated `public/` + `debug/` mapping)
  - preview files `public/preview.glb`, `public/preview_manifest.json`
  - optional patched macro/cad artifacts from `/edit`
- Storage locations/integrations:
  - Local filesystem job store: `IAE_JOBS_ROOT` or default `work/AI MODEL_3/data/jobs`
  - External integrations:
    - Gemini/OpenAI HTTP in strict-paid planner
    - Ollama/OpenAI-compatible endpoints in optional LLM providers
    - Optional CAD bridge import into `ikonaris-iae-stage1` engine module
  - Separate project trees include other storage models (DB/S3) in admin/training stacks.

## 10. File and directory responsibility map
- Major directories:
  - `work/AI MODEL_3/apps/api` — active job API
  - `work/AI MODEL_3/iae/pipeline` — active orchestration/control flow
  - `work/AI MODEL_3/iae/geom_runtime` — active geometry processing
  - `work/AI MODEL_3/iae/llm` — model providers/selection/guards
  - `work/AI MODEL_3/iae/storage` — artifact persistence/zip/event logs
  - `work/AI MODEL_3/data/jobs` — persisted run artifacts (multiple historical output shapes)
- Source-of-truth files (active architecture):
  - `apps/api/main.py`
  - `iae/pipeline/runner.py`
  - `iae/pipeline/context_agent.py`
  - `iae/geom_runtime/runtime.py`
  - `iae/storage/artifacts.py`
  - `iae/config.py`
- Likely support/legacy areas:
  - `iae/sketch_pipeline/*` (stub alternate pipeline)
  - `iae/geometry/*` (older geometry path)
  - `iae/orchestrator/*`, `iae/integrations/orchestrator_adapter.py` (auxiliary paths)
  - `ikonaris-iae-stage1/*` (separate full engine)
  - `orynd-stage1-monorepo/*` (older training+frontend stack)
  - `orynd_stage1_admin_portal/*` (billing/admin backend+frontend)
  - `ai-core/*` (separate AI proxy service)

## 11. Confirmed facts vs inferred points
### Confirmed by code
- Active API routes are `/admin/jobs/*` and `/health` in `apps/api/main.py`.
- Central execution is `iae/pipeline/runner.py::run`.
- Geometry runtime used by runner is `iae/geom_runtime/run_geometry`.
- Context stage uses `iae/pipeline/context_agent.run`.
- Strict-paid planner uses `iae/agents/plan_agent.py` direct HTTP calls (Gemini/OpenAI).
- Artifacts/events/zip are persisted through `iae/storage/artifacts.py`.
- `apps/web/lib/chat_orchestrator.ts` targets `/v1/chat/*`, which is not implemented in `apps/api/main.py`.
- Multiple historical job artifact layouts exist in `data/jobs/*` (both staged `00_..07_` and older flat layout).

### Strongly inferred
- Current active architecture is the `apps/api + iae pipeline + geom_runtime` stack.
- `ikonaris-iae-stage1` is present as a parallel/legacy engine for this archive snapshot (not primary `/run` path).
- `orynd_stage1_admin_portal` and `orynd-stage1-monorepo` are separate product lines, not direct dependencies of active Stage1 API run path.
- `apps/web` integration is incomplete against current backend contract.

### Unclear / needs confirmation
- Intended production frontend for current `/admin/jobs/*` API (no matching modern frontend found in same subtree).
- Which parallel stack is intended as canonical long-term path (`iae` runner vs `ikonaris-iae-stage1` engine), since both coexist.
- Whether non-strict run path expects pre-existing `perception.json` in some external flow (current code uses different paths across modes/history).

## 12. Most architecture-critical files
- `work/AI MODEL_3/apps/api/main.py`
- `work/AI MODEL_3/iae/pipeline/runner.py`
- `work/AI MODEL_3/iae/pipeline/context_agent.py`
- `work/AI MODEL_3/iae/geom_runtime/runtime.py`
- `work/AI MODEL_3/iae/geom_runtime/yolo_infer.py`
- `work/AI MODEL_3/iae/geom_runtime/fusion.py`
- `work/AI MODEL_3/iae/agents/plan_agent.py`
- `work/AI MODEL_3/iae/llm/registry.py`
- `work/AI MODEL_3/iae/llm/json_guard.py`
- `work/AI MODEL_3/iae/storage/artifacts.py`
- `work/AI MODEL_3/iae/config.py`
- `work/AI MODEL_3/apps/web/lib/chat_orchestrator.ts`

















----------
ORYND / AI MODEL 3 - Architecture Inspection Document

0. Document purpose

Этот документ фиксирует архитектурную картину репозитория по результатам read-only inspection.

Цель документа:
	•	показать, что реально находится в архиве;
	•	отделить активный стек от legacy / archived / auxiliary зон;
	•	восстановить основные точки входа;
	•	показать оркестрацию;
	•	объяснить, как связаны:
	•	backend,
	•	pipeline,
	•	geometry block,
	•	analytics block,
	•	storage/artifacts,
	•	frontend integration points;
	•	зафиксировать confirmed facts, strongly inferred points, unclear areas.

⸻

1. Inspection boundaries

Inspected archive

/Users/savelijfilcagin/Cursor_Projects/COMPANY_ORYND_Code/archive/ai_model3_artifact.zip

Inspection mode
	•	Read-only archive inspection only
	•	No extraction into project tree
	•	No edits
	•	No patches
	•	No refactors
	•	No file modifications

Focused inspection areas
	•	work/AI MODEL_3/apps/api
	•	work/AI MODEL_3/iae/*
	•	work/AI MODEL_3/tools/*
	•	work/AI MODEL_3/scripts/*
	•	sampled work/AI MODEL_3/data/jobs/*
	•	compared with parallel stacks:
	•	ikonaris-iae-stage1
	•	orynd_stage1_admin_portal
	•	orynd-stage1-monorepo
	•	ai-core

Important limitation

Архив очень большой, около 492k paths, и значительная часть - это datasets / training artifacts / heavy data trees.
Поэтому deep inspection был приоритизирован в сторону architecture-critical code, а не в сторону полного line-by-line обхода всех data-heavy зон.

⸻

2. Repository purpose

High-level purpose

Репозиторий выглядит как AI/ML geometry production system, который сочетает:
	•	новый MVP pipeline framework;
	•	Stage 1 CAD / geometry engine;
	•	supporting services;
	•	legacy admin / training / portal stacks.

Система в целом ориентирована на такой поток:

image input -> perception / geometry extraction -> context / planning -> CAD execution -> export / artifacts

Functional intent

С высокой вероятностью основная идея системы:
	•	принимать входное изображение,
	•	извлекать 2D / geometry-level representation,
	•	построить planning layer,
	•	преобразовать результат в CoreOps / CAD-compatible flow,
	•	сгенерировать CAD / STL / export artifacts,
	•	сохранить артефакты и стейт джоба,
	•	вернуть результат через API.

⸻

3. Top-level repository structure

ory_prod_ai_1/
├── ai-core/                           # LLM wrapper service (vLLM endpoints)
├── apps/                              # New MVP microservices
│   └── api/                           # Admin job API (FastAPI)
├── iae/                               # New generalized pipeline framework
│   ├── contracts/                     # Schema definitions
│   ├── llm/                           # LLM agents, registry, providers
│   ├── pipeline/                      # Main pipeline orchestration
│   ├── storage/                       # Job artifacts management
│   ├── eval/                          # Experimental evaluation placeholder
│   └── config.py                      # Central environment config
├── ikonaris-iae-stage1/               # Primary Stage 1 geometry engine (legacy/main parallel stack)
│   ├── engine/                        # Pipeline orchestrator, CAD client, perception stub
│   ├── gateway/                       # HTTP API gateway for Stage 1
│   ├── trainer/                       # Training code & Dockerfile
│   ├── perception/                    # Geometry2D perception service
│   ├── scripts/                       # Dataset generation, AWS packaging, automation
│   ├── tools/                         # CLI utilities
│   ├── docs/                          # Stage 1 docs
│   └── {datasets, runs, weights}/     # Data-heavy training/eval artifacts
├── orynd-stage1-monorepo/             # Legacy monorepo
│   ├── apps/
│   │   ├── backend/                   # Legacy FastAPI backend
│   │   ├── frontend/                  # Legacy React/Next frontend
│   │   └── model_structure/           # SQLModel service
│   ├── ml/                            # Training configs & scripts
│   └── docker-compose.yml
├── orynd_stage1_admin_portal/         # Legacy admin portal
│   ├── backend/
│   └── frontend/
├── orynd_stage1_admin_portал/         # Legacy portal variant with Cyrillic name
│   ├── backend/
│   └── frontend/
├── docs/                              # Repository-level documentation
├── STRUCTURE.md                       # High-level structure guide
├── REPORT.md                          # Entrypoints & pipeline overview
└── {data, debug, scripts, tools}/     # Shared artifacts & utilities


⸻

4. High-level architecture map

Ниже - не просто дерево, а карта того, как это выглядит как система.

flowchart TB
    User[User / Operator] --> API[apps/api/main.py<br/>FastAPI Admin API]

    API --> Runner[iae/pipeline/runner.py<br/>Central Pipeline Orchestrator]

    Runner --> Input[00_input / normalize]
    Runner --> Search[01_search / placeholder]
    Runner --> Geom[iae/geom_runtime<br/>Geometry Block]
    Runner --> Context[iae/pipeline/context_agent.py<br/>Analytics / Context Block]
    Runner --> Planner[Plan Layer<br/>strict-paid or LLM or fallback]
    Runner --> CAD[CAD / build / export]
    Runner --> Storage[iae/storage/artifacts.py<br/>State + Artifacts + Zip]

    Geom --> Planner
    Context --> Planner
    Planner --> CAD
    CAD --> Storage

    Storage --> Jobs[data/jobs/<job_id>]
    Storage --> Download[download / artifacts endpoints]

    Web[apps/web/lib/chat_orchestrator.ts<br/>Partial frontend client] -. mismatched .-> API

    Legacy1[ikonaris-iae-stage1] -. parallel / legacy-active .-> API
    Legacy2[orynd-stage1-monorepo] -. legacy / archived .-> API
    Legacy3[orynd_stage1_admin_portal] -. separate product line .-> API
    AICore[ai-core] -. optional LLM proxy .-> Runner


⸻

5. Active stack vs legacy stack

Likely active MVP stack

Это выглядит как основной современный рабочий стек:
	•	apps/api/main.py
	•	iae/pipeline/runner.py
	•	iae/pipeline/context_agent.py
	•	iae/geom_runtime/*
	•	iae/storage/artifacts.py
	•	iae/config.py

Parallel older/full engine

Это выглядит как parallel older engine, который не является прямым current /run path, но всё ещё присутствует и местами может использоваться:
	•	ikonaris-iae-stage1/*

Legacy / archived / disconnected stacks

С высокой вероятностью это уже не current canonical path, а старые или отдельные продуктовые зоны:
	•	orynd-stage1-monorepo/*
	•	orynd_stage1_admin_portal/*
	•	orynd_stage1_admin_portал/*

Auxiliary / optional layer

Отдельный supporting layer:
	•	ai-core/*

⸻

6. Likely entrypoints

Entrypoint	Path	Purpose	Status
MVP Admin API	apps/api/main.py	Job creation, upload, run, state tracking	Active MVP
Stage 1 Gateway	ikonaris-iae-stage1/gateway/app.py	HTTP wrapper for Stage 1 engine	Legacy-active
AI Core LLM	ai-core/app/main.py	OpenAI-compatible endpoints (/v1/complete, /v1/embed)	Active auxiliary
Model Structure	orynd-stage1-monorepo/apps/model_structure/app/main.py	Dataset / experiment / model version tracking	Legacy optional
Legacy Backend	orynd-stage1-monorepo/apps/backend/app/main.py	Training job manager / analytics	Legacy
Pipeline Runner	iae/pipeline/runner.py	Main orchestration: normalize -> perception -> dims -> context -> plan -> cad -> export	MVP core
LLM Plan Agent	iae/llm/plan_agent.py	LLM-based CoreOps generation	Experimental opt-in


⸻

7. Main entrypoints - inspected archive view

Backend entrypoints
	•	work/AI MODEL_3/apps/api/main.py
	•	FastAPI main operational API
	•	endpoints:
	•	/admin/jobs
	•	/admin/jobs/{job_id}/upload
	•	/admin/jobs/{job_id}/run
	•	/admin/jobs/{job_id}/artifacts*
	•	/admin/jobs/{job_id}/download
	•	/admin/jobs/{job_id}/edit
	•	/health

Frontend-related entrypoint
	•	work/AI MODEL_3/apps/web/lib/chat_orchestrator.ts
	•	client-side orchestration helper only
	•	not a full frontend app entrypoint in the inspected subtree
	•	targets /v1/chat/*, which does not match active /admin/jobs/* API

Runner / worker / job entrypoints
	•	work/AI MODEL_3/iae/pipeline/runner.py
	•	work/AI MODEL_3/tools/run_job_dry.py
	•	work/AI MODEL_3/tools/jobctl.py

CLI / scripts
	•	work/AI MODEL_3/scripts/job_cli.sh
	•	work/AI MODEL_3/scripts/e2e_demo.py
	•	work/AI MODEL_3/scripts/e2e_demo.sh
	•	alternate stub CLI:
	•	work/AI MODEL_3/iae/sketch_pipeline/run.py

⸻

8. Orchestrators and control layer

Это один из самых важных блоков.
Здесь ключевая задача - не просто назвать файлы, а понять, кто реально рулит потоком.

8.1 Active top-level orchestrator

iae/pipeline/runner.py - это выглядит как центральный active orchestrator.

Role
Главный pipeline executor.

Inputs
	•	job_id
	•	force
	•	strict_paid
	•	env flags:
	•	PIPELINE_MODE
	•	feature flags
	•	USE_LLM
	•	model / endpoint configs

Downstream calls
	•	geometry:
	•	iae.geom_runtime.run_geometry
	•	context / analytics:
	•	iae.pipeline.context_agent.run
	•	planning:
	•	strict-paid:
	•	iae.agents.plan_agent.generate_coreops
	•	optional non-strict:
	•	iae.llm.plan_agent.plan_coreops
	•	fallback deterministic plan
	•	preview:
	•	tools/preview_build.py
	•	response:
	•	iae.llm.response_agent.respond

Outputs / side effects
	•	pipeline artifacts
	•	state.json
	•	events.log
	•	events.jsonl
	•	metrics/*
	•	summary.json
	•	report.json
	•	timeline.md
	•	project.zip

8.2 API control orchestrator

apps/api/main.py - active API control layer around the pipeline.

Role
Принимает job lifecycle requests и дергает pipeline execution.

Receives
	•	job_id
	•	upload
	•	mode
	•	force
	•	case
	•	edit payloads

Calls
	•	runner.run(...)
	•	optionally run_job_dry(...)

Effects
	•	state transitions
	•	event logging
	•	artifact indexing
	•	zip packaging
	•	edit bridge calls

8.3 Analytics sub-orchestrator

iae/pipeline/context_agent.py

Role
Это не просто helper. По факту это analytics/context sub-orchestrator.

Receives
	•	perception data
	•	dims
	•	view metadata
	•	possibly geometry-derived facts

Produces
	•	context.json
	•	context_state.json
	•	planning_hints.json
	•	context/*

8.4 Parallel / likely legacy orchestrators

Есть несколько параллельных путей, которые не выглядят как main current path, но явно существуют:

iae/sketch_pipeline/pipeline.py
	•	fixed order stub pipeline:
	•	PerceptionStage -> GeometryStage -> ContextStage

iae/sketch_pipeline/orchestrator.py
	•	YAML-driven stage runner
	•	schema validation
	•	caching
	•	looks like alternate / older architecture path

iae/orchestrator/model_orchestrator.py
	•	auxiliary wrapper around /admin/jobs/*
	•	not confirmed as main API server entrypoint

ikonaris-iae-stage1/engine/pipeline_orchestrator.py
	•	older full engine orchestrator
	•	separate Stage 1 stack
	•	not directly called from current apps/api/main.py active run path

iae/integrations/orchestrator_adapter.py
	•	adapter layer with mode=real|mvp
	•	auxiliary / uncertain role in current active flow

⸻

9. Orchestrator connectivity diagram

flowchart LR
    API[apps/api/main.py] --> Runner[iae/pipeline/runner.py]

    Runner --> Geom[geom_runtime.run_geometry]
    Runner --> Context[context_agent.run]
    Runner --> Plan1[iae.agents.plan_agent.generate_coreops]
    Runner --> Plan2[iae.llm.plan_agent.plan_coreops]
    Runner --> PlanFallback[Deterministic fallback planner]
    Runner --> Response[iae.llm.response_agent.respond]
    Runner --> Storage[iae/storage/artifacts.py]

    SketchLegacy[iae/sketch_pipeline/*] -. alternate path .-> Runner
    Stage1Legacy[ikonaris-iae-stage1/engine/pipeline_orchestrator.py] -. parallel legacy path .-> Runner
    Adapter[iae/integrations/orchestrator_adapter.py] -. auxiliary .-> Runner


⸻

10. Geometry block

10.1 Geometry block overview

Активный geometry runtime расположен в:
	•	iae/geom_runtime/*

Он отвечает за:
	•	детекции,
	•	geometry extraction,
	•	post-processing,
	•	fusion / dedupe,
	•	формирование geometry artifacts,
	•	совместимость для дальнейших perception / dims / planning stages.

10.2 Geometry block files/modules
	•	iae/geom_runtime/runtime.py
	•	iae/geom_runtime/yolo_infer.py
	•	iae/geom_runtime/opencv_post.py
	•	iae/geom_runtime/fusion.py
	•	iae/geom_runtime/weights.py
	•	iae/geom_runtime/schemas.py

10.3 Internal geometry sequence

Подтвержденная последовательность выглядит так:
	1.	Resolve YOLO weights
	2.	Run YOLO detections
	3.	Run OpenCV contour / circle / line detectors
	4.	Fuse and dedupe detections
	5.	Build structured JSON outputs
	6.	Render overlays
	7.	Emit metrics and logs

10.4 Geometry inputs
	•	input.png
	•	model weights
	•	runtime config / env / presets

10.5 Geometry outputs
	•	03_geom/geometry2d_raw.json
	•	03_geom/geometry2d_fused.json
	•	03_geom/sketch_2d.json
	•	03_geom/geom.metrics.json
	•	03_geom/weights_resolved.json
	•	overlays:
	•	input_annotated.png
	•	contours.png
	•	circles.png
	•	03_geom/geom.log
	•	compatibility outputs:
	•	03_geom/compat/perception.json
	•	03_geom/compat/dims.json

10.6 Geometry orchestration

Geometry block вызывается из runner.py на этапе geom_step, а затем его outputs потребляются в:
	•	perception_step
	•	dims_step
	•	context_step
	•	plan_step

⸻

11. Geometry block diagram

flowchart TD
    Input[input.png] --> Resolve[weights.py<br/>resolve weights]
    Resolve --> YOLO[yolo_infer.py<br/>YOLO detections]
    YOLO --> OpenCV[opencv_post.py<br/>contours/circles/lines]
    OpenCV --> Fusion[fusion.py<br/>normalize + dedupe + fallback outline]
    Fusion --> Raw[geometry2d_raw.json]
    Fusion --> Fused[geometry2d_fused.json]
    Fusion --> Sketch[sketch_2d.json]
    Fusion --> Compat[compat perception.json / dims.json]
    Fusion --> Overlays[input_annotated / contours / circles]
    Fusion --> Metrics[geom.metrics.json / geom.log]


⸻

12. Analytics block

12.1 Analytics block overview

Analytics / planning logic не лежит в одном месте.
Он разделён между:
	•	context reasoning,
	•	planning agents,
	•	optional LLM routing,
	•	final response generation.

Это означает, что analytics block - многочастный, а не один isolated service.

12.2 Analytics-related files/modules

Context analytics
	•	iae/pipeline/context_agent.py
	•	iae/pipeline/context_store.py

LLM routing / registry / guards
	•	iae/llm/registry.py
	•	iae/llm/model_registry.json
	•	iae/llm/json_guard.py

Plan generation
	•	strict-paid planner:
	•	iae/agents/plan_agent.py
	•	optional non-strict planner:
	•	iae/llm/plan_agent.py

Response summarization
	•	iae/llm/response_agent.py

Side agents / weakly integrated
	•	iae/agents/promptformer/agent.py
	•	iae/agents/search/agent.py
	•	iae/agents/orchestrator/agent.py

12.3 Analytics internal sequence

Типовой flow выглядит так:
	1.	Context facts extraction from perception / dims / geometry outputs
	2.	Complexity scoring
	3.	Route decision:
	•	deterministic
	•	api_llm
	4.	Optional context LLM augmentation
	5.	Stage-B outputs:
	•	features
	•	assumptions
	•	hypotheses
	•	ops_plan
	•	fixpack / hard-fail gate
	6.	Plan generation:
	•	strict-paid planner via Gemini / OpenAI
	•	optional LLM plan
	•	deterministic fallback CoreOps
	7.	Optional final response LLM

12.4 Analytics inputs
	•	perception
	•	dims
	•	context
	•	user request
	•	geometry outputs

12.5 Analytics outputs
	•	context.json
	•	planning_hints.json
	•	context/*
	•	planning artifacts
	•	assistant_response.json
	•	LLM traces:
	•	context/llm_calls.json
	•	llm/calls.jsonl

12.6 Orchestration coupling

Analytics вызывается напрямую из runner.py, а API layer управляет:
	•	mode selection
	•	strict-paid gating
	•	external vs internal planning path

⸻

13. Analytics block diagram

flowchart TD
    Inputs[perception + dims + geometry + user request] --> ContextFacts[context_agent.py<br/>facts extraction]
    ContextFacts --> Route[complexity score / route decision]
    Route --> Deterministic[deterministic path]
    Route --> APILLM[api_llm path]
    Route --> OptionalLLM[optional context LLM augmentation]

    Deterministic --> PlanFallback[deterministic CoreOps fallback]
    APILLM --> PaidPlanner[iae/agents/plan_agent.py<br/>Gemini/OpenAI]
    OptionalLLM --> LLMPlanner[iae/llm/plan_agent.py]

    PlanFallback --> PlanOut[plan artifacts / CoreOps]
    PaidPlanner --> PlanOut
    LLMPlanner --> PlanOut

    PlanOut --> Response[iae/llm/response_agent.py<br/>optional assistant response]
    Response --> Final[assistant_response.json / llm traces]


⸻

14. Backend integration

14.1 Active request flow
	1.	POST /admin/jobs
	•	creates job folder
	•	writes initial state.json
	2.	POST /admin/jobs/{job_id}/upload
	•	stores input.png
	3.	POST /admin/jobs/{job_id}/run
	•	selects mode
	•	executes pipeline
	4.	GET /admin/jobs/{job_id}
	•	reads job state
	5.	artifact / download endpoints
	•	serve outputs from filesystem
	6.	optional edit endpoints
	•	patch / regen outputs

14.2 Backend handlers / services

apps/api/main.py выглядит как single-file control layer, то есть:
	•	handlers находятся в одном месте,
	•	отдельного выраженного service layer здесь не видно,
	•	core execution делегируется в iae.pipeline.runner.

14.3 Edit bridge path

Edit endpoint связывается с:
	•	iae.edits.coreops_patch.apply_coreops_patch
	•	optional CAD bridge:
	•	iae.cad.coreops_to_cad_adapter.build_cad_exec_request
	•	optional legacy import:
	•	ikonaris-iae-stage1/engine/cad_plate_with_holes.py

14.4 Validation / serialization

Используются:
	•	JobState
	•	StepState
	•	ArtifactState
	•	ErrorEntry
	•	edit payload models

Плюс contract schemas в:
	•	iae/contracts/*

14.5 Output handling

Артефакты индексируются в:
	•	state.artifacts

Логи:
	•	events.log
	•	events.jsonl

Архив проекта:
	•	iae/storage/artifacts.py::build_project_zip

⸻

15. Backend flow diagram

sequenceDiagram
    participant U as User / Operator
    participant API as apps/api/main.py
    participant FS as data/jobs/<job_id>
    participant RUN as iae/pipeline/runner.py
    participant GEO as iae/geom_runtime
    participant CTX as iae/pipeline/context_agent.py
    participant PLAN as planners
    participant CAD as cad/export
    participant STORE as iae/storage/artifacts.py

    U->>API: POST /admin/jobs
    API->>FS: create job folder + initial state.json
    U->>API: POST /admin/jobs/{job_id}/upload
    API->>FS: save input.png
    U->>API: POST /admin/jobs/{job_id}/run
    API->>RUN: runner.run(job_id, mode, flags)

    RUN->>GEO: geom_step
    GEO-->>RUN: geometry artifacts

    RUN->>CTX: context_step
    CTX-->>RUN: context / planning hints

    RUN->>PLAN: plan_step
    PLAN-->>RUN: CoreOps / plan outputs

    RUN->>CAD: cad_step / export_step
    CAD-->>RUN: model / preview / export outputs

    RUN->>STORE: persist artifacts + logs + zip
    STORE-->>API: updated state/artifacts

    API-->>U: final serialized state


⸻

16. Frontend integration

16.1 Inspected frontend-related structure

В inspected subtree найден:
	•	apps/web/lib/chat_orchestrator.ts

Но полноценного frontend application shell в этом subtree не видно.

16.2 Backend communication expected by frontend client

apps/web/lib/chat_orchestrator.ts ожидает:
	•	POST /v1/chat/submit
	•	GET /v1/chat/status
	•	GET /v1/chat/artifacts

16.3 Actual active backend routes

apps/api/main.py экспонирует:
	•	/admin/jobs/*
	•	/health

16.4 Main conclusion

Здесь есть route mismatch:
	•	frontend helper ожидает /v1/chat/*
	•	backend реально даёт /admin/jobs/*

16.5 Other frontend zones

Есть отдельные полноценные frontend trees в:
	•	orynd-stage1-monorepo/apps/frontend
	•	orynd_stage1_admin_portal/frontend

Но они выглядят как другие продуктовые линии, а не active frontend for current Stage1 MVP API.

16.6 Frontend integration status

Текущее состояние лучше описывать так:
	•	apps/web integration: partial / mismatched
	•	legacy monorepo frontend: legacy / separate
	•	admin portal frontend: separate product domain
	•	active MVP path: API-first, frontend not canonically wired

⸻

17. Frontend-backend integration diagram

flowchart LR
    WebHelper[apps/web/lib/chat_orchestrator.ts] --> ChatRoutes[/v1/chat/* expected/]
    API[apps/api/main.py] --> AdminRoutes[/admin/jobs/* actual/]

    ChatRoutes -. mismatch .-> AdminRoutes

    LegacyFE1[orynd-stage1-monorepo/apps/frontend] -. separate / legacy .-> API
    LegacyFE2[orynd_stage1_admin_portal/frontend] -. separate domain .-> API


⸻

18. End-to-end pipeline reconstruction

Ниже - step-by-step flow без сокращения логики.

18.1 Main flow
	1.	Create job directory and initialize state.json
	2.	Upload input image as input.png
	3.	Run endpoint normalizes mode:
	•	dry -> run_job_dry
	•	real/paid -> runner.run(strict_paid=True, PIPELINE_MODE=paid)
	•	mvp/auto -> runner.run(...)
	4.	input_step
	•	verify input
	•	write 00_input/*
	5.	normalize_step
	•	produce normalized.png
	6.	search_step
	•	currently placeholder / skip behavior
	•	writes 01_search/*
	7.	geom_step
	•	execute geometry runtime
	•	produce 03_geom/*
	8.	perception_step
	•	strict-paid: uses 03_geom/compat/perception.json
	•	non-strict: expects root perception.json
	9.	dims_step
	•	strict-paid: uses 03_geom/compat/dims.json
	•	non-strict: derives dims.json from geometry
	10.	sizegrid_pre_step

	•	writes sizegrid_pre.json
	•	writes 02_sizegrid/sizegrid_pre.json

	11.	context_step

	•	runs context agent
	•	writes context artifacts

	12.	plan_step

	•	strict-paid: external API plan generation
	•	non-strict: optional LLM planner or deterministic fallback

	13.	sizegrid_final_step

	•	derive final sizegrid from plan + dims

	14.	cad_step

	•	dry: skipped
	•	strict-paid: guarded / stub usage
	•	non-strict: generates model.stl fallback

	15.	export_step

	•	create project.zip

	16.	preview_step

	•	generate public/preview.glb
	•	generate public/preview_manifest.json

	17.	log_finalize_step

	•	write report.json
	•	write summary.json
	•	write timeline.md
	•	optional assistant_response.json
	•	metrics

	18.	API returns final serialized state
	19.	artifacts become downloadable

18.2 Branch behavior

Есть как минимум следующие branch points:
	•	mode branch:
	•	dry
	•	paid
	•	mvp/auto
	•	planning branch:
	•	strict-paid external planner
	•	optional local/non-strict LLM planner
	•	deterministic fallback
	•	cad branch:
	•	dry skip
	•	stub / guarded path
	•	actual non-strict artifact output path

⸻

19. End-to-end sequence diagram

flowchart TD
    A[Create job] --> B[Upload input.png]
    B --> C[Run job / select mode]
    C --> D[input_step]
    D --> E[normalize_step]
    E --> F[search_step]
    F --> G[geom_step]
    G --> H[perception_step]
    H --> I[dims_step]
    I --> J[sizegrid_pre_step]
    J --> K[context_step]
    K --> L[plan_step]
    L --> M[sizegrid_final_step]
    M --> N[cad_step]
    N --> O[export_step]
    O --> P[preview_step]
    P --> Q[log_finalize_step]
    Q --> R[state + artifacts + zip + response]


⸻

20. Inputs, outputs, artifacts, and storage

20.1 Inputs
	•	uploaded image:
	•	input.png
	•	optional:
	•	prompt.txt
	•	meta.json
	•	edit params such as:
	•	thickness_mm
	•	hole_diameter_mm
	•	env/config inputs:
	•	model selection
	•	API keys
	•	mode flags
	•	planner settings
	•	jobs root

20.2 Outputs
	•	state / status:
	•	state.json
	•	summary.json
	•	report.json
	•	timeline.md
	•	geometry / context / plan / cad / export artifacts
	•	assistant_response.json
	•	project.zip

20.3 Intermediate artifacts
	•	00_input/*
	•	01_search/*
	•	02_sizegrid/*
	•	03_geom/*
	•	04_context/*
	•	05_plan/*
	•	06_cad/*
	•	07_exports/*

Также:
	•	context/*
	•	features
	•	assumptions
	•	hypotheses
	•	ops_plan
	•	fixpack artifacts

20.4 Logs and traces
	•	events.log
	•	events.jsonl
	•	context_snapshots.jsonl
	•	metrics/stage_timings.json
	•	metrics/run_summary.json
	•	llm/calls.jsonl
	•	context/llm_calls.json

20.5 Exported/generated files
	•	project.zip
	•	public/preview.glb
	•	public/preview_manifest.json
	•	optional patched macro / CAD artifacts from /edit

20.6 Storage locations / integrations

Local storage
	•	local filesystem job store:
	•	IAE_JOBS_ROOT
	•	or default:
	•	work/AI MODEL_3/data/jobs

External integrations
	•	Gemini / OpenAI HTTP:
	•	strict-paid planner
	•	Ollama / OpenAI-compatible endpoints:
	•	optional LLM providers
	•	optional CAD bridge import into:
	•	ikonaris-iae-stage1 engine module

Separate storage models in parallel stacks
В других project trees встречаются DB / S3 / additional storage models, но они не выглядят как primary active storage path текущего inspected MVP run flow.

⸻

21. Artifact layout diagram

flowchart LR
    Job[data/jobs/<job_id>] --> Input[00_input]
    Job --> Search[01_search]
    Job --> SizeGrid[02_sizegrid]
    Job --> Geom[03_geom]
    Job --> Context[04_context]
    Job --> Plan[05_plan]
    Job --> CAD[06_cad]
    Job --> Exports[07_exports]
    Job --> RootFiles[state.json / summary.json / report.json / timeline.md]
    Job --> Logs[events.log / events.jsonl / metrics / llm traces]
    Job --> Public[public/preview.glb / preview_manifest.json]
    Job --> Zip[project.zip]


⸻

22. File and directory responsibility map

22.1 Major directories
	•	work/AI MODEL_3/apps/api
	•	active job API
	•	work/AI MODEL_3/iae/pipeline
	•	active orchestration / control flow
	•	work/AI MODEL_3/iae/geom_runtime
	•	active geometry processing
	•	work/AI MODEL_3/iae/llm
	•	providers / model selection / guards / response generation
	•	work/AI MODEL_3/iae/storage
	•	artifact persistence / zip / events
	•	work/AI MODEL_3/data/jobs
	•	persisted run artifacts
	•	parallel stacks:
	•	ikonaris-iae-stage1
	•	orynd-stage1-monorepo
	•	orynd_stage1_admin_portal
	•	ai-core

22.2 Source-of-truth files for active architecture
	•	apps/api/main.py
	•	iae/pipeline/runner.py
	•	iae/pipeline/context_agent.py
	•	iae/geom_runtime/runtime.py
	•	iae/storage/artifacts.py
	•	iae/config.py

22.3 Geometry-critical files
	•	iae/geom_runtime/yolo_infer.py
	•	iae/geom_runtime/opencv_post.py
	•	iae/geom_runtime/fusion.py
	•	iae/geom_runtime/weights.py
	•	iae/geom_runtime/schemas.py

22.4 Analytics / planning-critical files
	•	iae/agents/plan_agent.py
	•	iae/llm/plan_agent.py
	•	iae/llm/registry.py
	•	iae/llm/json_guard.py
	•	iae/llm/response_agent.py
	•	iae/pipeline/context_store.py

22.5 Likely support / legacy / alternate paths
	•	iae/sketch_pipeline/*
	•	iae/geometry/*
	•	iae/orchestrator/*
	•	iae/integrations/orchestrator_adapter.py
	•	ikonaris-iae-stage1/*
	•	orynd-stage1-monorepo/*
	•	orynd_stage1_admin_portal/*
	•	ai-core/*

⸻

23. File responsibility diagram

flowchart TB
    API[apps/api/main.py] --> RUNNER[iae/pipeline/runner.py]
    RUNNER --> CONTEXT[iae/pipeline/context_agent.py]
    RUNNER --> GEOM[iae/geom_runtime/runtime.py]
    RUNNER --> STORAGE[iae/storage/artifacts.py]
    RUNNER --> CONFIG[iae/config.py]

    GEOM --> YOLO[yolo_infer.py]
    GEOM --> OCV[opencv_post.py]
    GEOM --> FUSION[fusion.py]

    CONTEXT --> REGISTRY[iae/llm/registry.py]
    CONTEXT --> JSONGUARD[iae/llm/json_guard.py]
    RUNNER --> PLANAGENT[iae/agents/plan_agent.py]
    RUNNER --> LLMPLAN[iae/llm/plan_agent.py]
    RUNNER --> RESPONSE[iae/llm/response_agent.py]

    LEGACY1[ikonaris-iae-stage1] -. parallel .-> RUNNER
    LEGACY2[iae/sketch_pipeline] -. alternate .-> RUNNER


⸻

24. Confirmed facts vs inferred points

24.1 Confirmed by code
	•	Active API routes are /admin/jobs/* and /health in apps/api/main.py
	•	Central execution is iae/pipeline/runner.py::run
	•	Geometry runtime used by runner is iae/geom_runtime/run_geometry
	•	Context stage uses iae/pipeline/context_agent.run
	•	Strict-paid planner uses iae/agents/plan_agent.py direct HTTP calls
	•	Artifacts / events / zip are persisted through iae/storage/artifacts.py
	•	apps/web/lib/chat_orchestrator.ts targets /v1/chat/*
	•	/v1/chat/* is not implemented in apps/api/main.py
	•	Multiple historical artifact layouts exist in data/jobs/*

24.2 Strongly inferred
	•	Current active architecture is:
	•	apps/api + iae pipeline + geom_runtime
	•	ikonaris-iae-stage1 is a parallel older / legacy-active engine
	•	orynd_stage1_admin_portal and orynd-stage1-monorepo are separate product lines, not direct dependencies of current run path
	•	apps/web integration is incomplete or mismatched against the current backend contract

24.3 Unclear / needs confirmation
	•	Canonical production frontend for current /admin/jobs/* API
	•	Intended long-term canonical engine:
	•	iae runner path
	•	vs ikonaris-iae-stage1 engine path
	•	Whether non-strict path expects external / pre-existing perception.json in some broader historical flow
	•	Whether auxiliary orchestrator layers are still used in some non-primary execution environments

⸻

25. Most architecture-critical files

Если человек хочет быстро понять систему, то первым делом ему нужно смотреть:
	1.	work/AI MODEL_3/apps/api/main.py
	2.	work/AI MODEL_3/iae/pipeline/runner.py
	3.	work/AI MODEL_3/iae/pipeline/context_agent.py
	4.	work/AI MODEL_3/iae/geom_runtime/runtime.py
	5.	work/AI MODEL_3/iae/geom_runtime/yolo_infer.py
	6.	work/AI MODEL_3/iae/geom_runtime/fusion.py
	7.	work/AI MODEL_3/iae/agents/plan_agent.py
	8.	work/AI MODEL_3/iae/llm/registry.py
	9.	work/AI MODEL_3/iae/llm/json_guard.py
	10.	work/AI MODEL_3/iae/storage/artifacts.py
	11.	work/AI MODEL_3/iae/config.py
	12.	work/AI MODEL_3/apps/web/lib/chat_orchestrator.ts

⸻

26. Executive summary

What this repository most likely is

Это гибридная production + experimental ML/CAD system, где одновременно сосуществуют:
	•	current MVP pipeline stack,
	•	legacy Stage 1 engine,
	•	older monorepo,
	•	admin portal branches,
	•	optional LLM layer.

What currently looks active

Самый правдоподобный active path:
	•	apps/api/main.py
	•	iae/pipeline/runner.py
	•	iae/geom_runtime/*
	•	iae/pipeline/context_agent.py
	•	iae/storage/artifacts.py

What looks non-canonical or disconnected
	•	apps/web/lib/chat_orchestrator.ts - route mismatch with backend
	•	orynd-stage1-monorepo/* - legacy / archived path
	•	orynd_stage1_admin_portal/* - separate portal domain
	•	iae/sketch_pipeline/* - alternate / likely legacy pipeline
	•	ikonaris-iae-stage1/* - parallel older engine

Main architecture takeaway

Архитектура не монолитная и не полностью очищенная.
Она выглядит как transition-state system, где:
	•	новый pipeline уже есть,
	•	active orchestration уже выделена,
	•	geometry runtime оформлен отдельно,
	•	analytics / planning слой уже собран,
	•	но параллельно всё ещё живут legacy ветки, alternate orchestrators и несведённые frontend contracts.

