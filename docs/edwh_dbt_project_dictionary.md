# edwh-dbt Project Dictionary

## AI Model Generation Agent

Add a new AI agent layer on top of the dbt development workflow. The agent takes user input describing a data need, analyzes the intended business purpose, and generates the correct dbt model artifacts in the appropriate project layer.

The agent should retrieve project context from `ai_agent/rag/payment_data_dictionary.md` before generating SQL. That RAG file is the source of truth for payment table names, model grains, known event-time fields, trust and safety controls, and incremental materialization rules.

The agent should classify each request before creating files:

- Source onboarding requests update `models/sources/` with source metadata, freshness rules, and source-level tests.
- Light cleanup, renaming, casting, and deduplication requests create or update models in `models/staging/`.
- Reusable business logic requests create or update models in `models/intermediate/`.
- Cross-domain shared business logic creates or updates models in `models/core/`.
- Business-facing datasets, KPIs, and domain outputs create or update models in `models/marts/`.
- Consumer-facing, certified, reporting, or semantic outputs create or update models in the certified/reporting layer or `semantic/`, depending on the project convention.

The agent should generate both SQL and YAML files when needed. Each generated model should include `ref()` or `source()` lineage, folder-appropriate naming, model descriptions, column descriptions, tests, tags, and configuration that align with `dbt_project.yml` and CI governance rules.

The expected agent workflow is:

1. Accept user input describing the dataset, business logic, grain, columns, dependencies, and target consumers.
2. Determine the correct model layer and file location.
3. Generate or update SQL models with valid dbt lineage.
4. Generate or update YAML documentation and tests.
5. Run targeted validation commands such as `dbt parse`, `dbt run --select <model>+`, and `dbt test --select <model>+`.
6. Return a summary of created files, selected layer, assumptions, lineage, and any validation failures that need human review.

The agent should not bypass existing project standards. It should preserve folder-level configuration, follow naming conventions, and use existing macros before introducing new SQL patterns.

For huge or append-heavy models, the agent should suggest and apply dbt incremental materialization. The default trigger is either an explicit `incremental: true`, a row estimate of at least 100,000,000, high-volume wording in the request, or dependency on transaction/dispute event context. Incremental models should use a stable `unique_key`, an event-time `is_incremental()` filter, and a small lookback window for late-arriving records.

## Project Summary

`edwh-dbt` is a layered warehouse project where data moves from raw/source declarations to cleaned staging, reusable business logic layers, domain marts, and consumer-facing semantic views.

The demo domain is card payment transactions. Raw upstream events are represented as JSON payloads with an `event_id`, `payload`, and `loaded_at` timestamp. Staging models clean and type the raw JSON fields before downstream card, transaction, dispute, and protected user personal data tables are built.

The main transformation flow is:

```text
models/sources/
  -> models/staging/
  -> models/intermediate/ + models/core/
  -> models/marts/ (+ certified/reporting outputs)
  -> semantic/
```

Shared SQL patterns live in `macros/`. Lookup and static inputs live in `seeds/`. Historical change tracking lives in `snapshots/`.

Sample JSONL payloads live in `sample_payloads/`.

## What You Typically Modify

- Add or update source metadata in `models/sources/` when onboarding new upstream datasets.
- Build or adjust light transforms in `models/staging/`.
- Add reusable business logic in `models/intermediate/`.
- Add shared cross-domain logic in `models/core/`.
- Publish business-facing outputs in `models/marts/`.
- Add docs and tests in related YAML files so CI and lineage stay healthy.

## How New Models Are Integrated

A new model is wired into the project through `ref()` lineage and folder-level configuration in `dbt_project.yml`, including schema, materialization, tags, and hooks.

Validate new or changed models with targeted dbt commands:

```bash
dbt parse
dbt run --select <model_name>+
dbt test --select <model_name>+
```

Use `+` selection to include upstream or downstream scope when the change affects dependencies or consumers.

CI scripts in `scripts/ci_checks/` enforce project governance, including structure, naming, config keys, documentation, and quality rules.

## Orchestration Layer

Airflow DAGs in `airflow/dags/` schedule recurring runs with cron schedules or manual jobs with `schedule=None`.

DAGs use shared helpers from `airflow/dags/utilities/` for consistent defaults and runtime behavior.

Execution is containerized through `EdwhContainerOperator` in `airflow/dags/operators/edwh_container_operator.py`. The operator runs dbt commands and scripts in local Docker or production ECS mode depending on the environment.

## Docker and Airflow Runtime

- `Dockerfileairflow` builds the local MWAA/Airflow control-plane image.
- `Dockerfiledbt` builds the dbt execution image used by tasks.
- `docker-compose.yml` starts local services, including Airflow, Postgres, and the Docker proxy, and mounts repo folders for live development.
- `edwh-dbt.sh` is the local command wrapper for validation, build, start, reset, and shell workflows.
- `entrypoint.sh` at the repository root is the dbt container entrypoint.
