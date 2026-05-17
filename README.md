# edwh-dbt

Layered dbt warehouse project scaffold for card payment transactions with local Docker/Airflow runtime and an AI-assisted model generation helper.

## Project Layers

Data flows through the project in this order:

```text
models/sources/
  -> models/staging/
  -> models/intermediate/ + models/core/
  -> models/marts/
  -> semantic/
```

- `models/sources/`: Source declarations, freshness rules, and source tests for raw JSON payload tables.
- `models/staging/`: JSON payload extraction, casting, renaming, and deduplication.
- `models/intermediate/`: Reusable business logic at stable grains.
- `models/core/`: Shared payment entities, including cards, transactions, disputes, and protected user personal data.
- `models/marts/`: Business-facing outputs for analytics, operations, risk, and reporting.
- `semantic/`: Semantic models and metrics for consumer-facing definitions.
- `macros/`: Shared SQL/Jinja patterns.
- `seeds/`: Static lookup data.
- `snapshots/`: Historical change tracking.

## Local Commands

Use the wrapper for common workflows:

```bash
./edwh-dbt.sh validate
./edwh-dbt.sh build
./edwh-dbt.sh start
./edwh-dbt.sh reset
./edwh-dbt.sh shell
```

For direct dbt commands, set `DBT_PROFILES_DIR` to the project root or pass `--profiles-dir .`.

```bash
dbt parse --profiles-dir .
dbt run --select mart_card_payment_risk+ --profiles-dir .
dbt test --select mart_card_payment_risk+ --profiles-dir .
```

## AI Model Generation Agent

The AI helper takes a JSON model specification, reads the payment RAG data dictionary, classifies the correct layer, and writes dbt SQL/YAML files into the project.

```bash
python -m ai_agent.generate_model sample_specs/payment_authorization_summary.json --project-root .
```

The default RAG context is [ai_agent/rag/payment_data_dictionary.md](ai_agent/rag/payment_data_dictionary.md). It defines model layers, known payment tables, field meanings, trust and safety controls, and incremental dbt guidance.

For huge or append-heavy datasets, the helper recommends and applies incremental materialization:

```bash
python -m ai_agent.generate_model sample_specs/huge_transaction_risk_features.json --project-root .
```

Generated files should still be reviewed before merge. The helper is intentionally conservative: it uses existing folder conventions, adds docs/tests, keeps lineage explicit with `ref()` or `source()`, and adds incremental config when the spec indicates high volume.

## Human Review Promotion

After the AI helper generates a model, review the SQL and YAML manually. When the SQL is correct, use the promotion script to stage only the reviewed SQL file and its matching YAML file:

```bash
python scripts/promote_reviewed_model.py --sql models/marts/mart_transaction_risk_features.sql
```

The script does not commit or push. It refuses to stage agent code, specs, RAG files, CI files, or unrelated project changes. Use `--dry-run` to preview the exact files:

```bash
python scripts/promote_reviewed_model.py --sql models/marts/mart_transaction_risk_features.sql --dry-run
```

The pull-request CI guard in `.github/workflows/reviewed-model-ci.yml` runs `scripts/ci_checks/check_reviewed_model_change.py` and fails if the PR changes anything beyond one reviewed SQL model and its matching YAML file.

## Demo Domain

The example models use card payment transaction data where upstream tables store event attributes in a `payload` JSON document.

- `card_events` becomes `stg_raw_payments__card_events`, then `core_cards`.
- `transaction_events` becomes `stg_raw_payments__transaction_events`, then `core_transactions`.
- `dispute_events` becomes `stg_raw_payments__dispute_events`, then `core_disputes`.
- `user_personal_data_events` becomes a restricted staging model, then `core_user_personal_data`.

Example raw JSONL payloads live in `sample_payloads/`. Each event uses the warehouse shape expected by the source definitions: `event_id`, `payload`, and `loaded_at`.

`core_user_personal_data` is tagged as `pii`, `restricted`, and `trust_safety`. It hashes or redacts raw personal data before exposure from the core layer and includes trust and safety review fields such as `trust_safety_status`, `is_trust_safety_approved`, and `has_processing_consent`.

## Runtime

- `Dockerfileairflow` builds the local Airflow control-plane image.
- `Dockerfiledbt` builds the dbt execution image.
- `docker-compose.yml` starts Airflow, Postgres, and a Docker socket proxy for local task execution.
- `airflow/dags/` contains recurring and manual dbt orchestration examples.
