# STRUCTURE — AI MODEL

## Purpose
- AI/ML workspace containing the Stage 1 geometry engine (`ikonaris-iae-stage1`), supporting services, and legacy portals.
- Hosts small APIs like `ai-core`, plus training data, scripts, and configs for geometry pipelines.
- Carries legacy/archived admin/ops stacks (`orynd_stage1_admin_portal*`, `orynd-stage1-monorepo`) that should remain stable.
- Includes datasets/debug/runs/weights artifacts used for experiments and deployment packaging.

## Key subprojects
- ai-core/ — Small API service (app/main.py, Dockerfile, requirements) for AI endpoints.
- ikonaris-iae-stage1/ — Main Stage 1 engine (engine, gateway, trainer, perception, tools, docs).
- orynd_stage1_admin_portal/ — Legacy admin portal + backend; keep paths unchanged.
- orynd_stage1_admin_portал/, orynd_stage1_admin_portال/ — Localized/variant copies of the legacy portal.
- orynd-stage1-monorepo/ — Older monorepo with apps/backend/frontend/model_structure plus ML configs.
- data/, debug/, runs/, weights/, scripts/, tools/ — Training/eval assets and utilities used around the engine.
- Archived zips (e.g., orynd_stage1_monorepo_analytics.zip) — Keep for reference; do not modify paths.

## Core engine (ikonaris-iae-stage1)
- Detailed layout: `AI MODEL/ikonaris-iae-stage1/docs/STRUCTURE_STAGE1.md` and `AI MODEL/ikonaris-iae-stage1/docs/engine_stage1.md` (plus other docs under `docs/`).
- engine/ — Pipeline orchestration (pipeline_orchestrator, perception_geometry2d, cad_client, smart_layer, context_store, revision_policy, etc.).
- gateway/ — HTTP API app exposing Stage 1 over the network.
- trainer/ — Training code and Dockerfile for model training jobs.
- perception/ — Perception service entrypoint for geometry2d.
- auto_labeler/, teacher_router/, scale_fit/, vectorizer/ — Supporting microservices for labeling, teaching, scaling/fit, and vectorization.
- scripts/ — Utilities for AWS packaging, dataset generation, previews, and automation.
- tools/ — CLI utilities for dataset creation, training, evaluation, debugging, and stats.
- docs/ — Documentation covering datasets, pipelines, structure, SageMaker notebooks, statuses, and plans.

## Common tasks and entrypoints (AI side)

| Task | Key files / dirs | Notes |
| --- | --- | --- |
| Change how the Stage 1 pipeline behaves (logic) | ikonaris-iae-stage1/engine/* | See docs/engine_stage1.md for orchestration details. |
| Change HTTP API interface for Stage 1 | ikonaris-iae-stage1/gateway/app.py | Update routes and handlers for the gateway. |
| Change training experiments/configs | ikonaris-iae-stage1/train_geometry2d_*.py + geometry2d_v*.yaml | Keep YAML configs aligned with training scripts. |
| Change synthetic data generation | ikonaris-iae-stage1/scripts/gen_synth_geometry2d_*.py + docs/geometry2d_v2_synthetic_plan.md | Adjust generation parameters and outputs. |
| Run local debug pipeline | ikonaris-iae-stage1/engine/cli.py + docs/PIPELINE_PLATE_AND_FLANGE.md | Use CLI to run local steps per pipeline doc. |
| Inspect stats/metrics for geometry2d | ikonaris-iae-stage1/tools/geometry2d_v2_stats.py + docs/geometry2d_v2_stats.md | Review/extend metrics and reporting. |
| Upload models/weights to S3/SageMaker | ikonaris-iae-stage1/scripts/archive_for_aws.py + aws/* | Keep paths/env consistent with deploy tooling. |
