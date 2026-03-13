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
