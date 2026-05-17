# Payment dbt RAG Data Dictionary

Use this file as retrieval context before generating or modifying dbt models. It explains the domain, model layers, trusted dependencies, common grains, event-time fields, and incremental modeling guidance for the card payment project.

## Project Shape

The project is a layered dbt warehouse for card payment transactions.

Primary flow:

```text
models/sources/
  -> models/staging/
  -> models/intermediate/ + models/core/
  -> models/marts/
  -> semantic/
```

Raw payment source tables store event attributes inside a JSON/JSONB column named `payload`. Every raw event table should expose:

- `event_id`: unique raw event identifier.
- `payload`: raw JSON document from the upstream system.
- `loaded_at`: warehouse load timestamp.

## Layer Rules

### Sources

Folder: `models/sources/`

Use this layer for upstream raw table declarations, freshness checks, and source-level tests. Do not transform JSON here.

Known source: `raw_payments`

Known raw tables:

- `card_events`
- `transaction_events`
- `dispute_events`
- `user_personal_data_events`

### Staging

Folder: `models/staging/`

Use this layer to clean raw JSON payloads. Staging models should:

- Read from `source('raw_payments', '<raw_table>')`.
- Cast `payload` to `jsonb`.
- Extract fields with `payload ->> '<field_name>'`.
- Cast timestamps, numerics, booleans, and currency codes.
- Keep one row per raw event unless an explicit deduplication rule is requested.

Naming pattern: `stg_raw_payments__<raw_table>`

Known staging models:

- `stg_raw_payments__card_events`
- `stg_raw_payments__transaction_events`
- `stg_raw_payments__dispute_events`
- `stg_raw_payments__user_personal_data_events`

### Intermediate

Folder: `models/intermediate/`

Use this layer for reusable joins, flags, and aggregations. Intermediate models should usually be `ephemeral` unless they are very large or expensive to recompute.

Naming pattern: `int_<business_concept>`

Known intermediate models:

- `int_card_transaction_activity`: card-grain transaction activity.
- `int_transaction_dispute_flags`: transaction-grain dispute flags.

### Core

Folder: `models/core/`

Use this layer for shared business entities and cross-domain tables.

Naming pattern: `core_<entity>`

Known core models:

- `core_cards`: one row per `card_id`.
- `core_transactions`: one row per `transaction_id`.
- `core_disputes`: one row per `dispute_id`.
- `core_user_personal_data`: one row per `user_id`, restricted PII output.

### Marts

Folder: `models/marts/`

Use this layer for business-facing outputs. Marts should be queryable by analysts and downstream reporting.

Naming pattern: `mart_<business_output>`

Known mart:

- `mart_card_payment_risk`: one row per `user_id`, used for operations and risk reporting.

### Semantic

Folder: `semantic/`

Use this layer for semantic models and metrics over mart outputs.

Known semantic model:

- `payment_risk`

## Field Dictionary

### Card Fields

- `card_id`: stable card identifier.
- `user_id`: user that owns or used the card.
- `card_brand`: payment network or brand, such as `visa` or `mastercard`.
- `card_type`: funding type, such as `credit`, `debit`, or `prepaid`.
- `issuing_country`: country where the card was issued.
- `last4`: last four card digits. This is sensitive operational data; do not expose full PAN.
- `card_status`: lifecycle state such as `active`, `blocked`, `closed`, or `expired`.
- `card_created_at`: card creation timestamp.
- `card_updated_at`: card update timestamp.

### Transaction Fields

- `transaction_id`: stable payment transaction identifier.
- `card_id`: card used for the transaction.
- `user_id`: user associated with the transaction.
- `transaction_status`: normalized state such as `approved`, `declined`, `reversed`, or `pending`.
- `authorization_result`: processor or authorization decision.
- `amount`: transaction amount.
- `currency`: ISO currency code.
- `merchant_id`: merchant identifier.
- `merchant_category_code`: MCC.
- `merchant_country`: merchant country.
- `is_card_present`: whether the card was physically present.
- `transaction_at`: business event timestamp for transactions.

### Dispute Fields

- `dispute_id`: stable dispute identifier.
- `transaction_id`: disputed transaction.
- `user_id`: user associated with the dispute.
- `dispute_status`: state such as `open`, `won`, `lost`, or `closed`.
- `dispute_reason`: reason such as `fraud`, `duplicate`, `product_not_received`, or `credit_not_processed`.
- `dispute_amount`: amount under dispute.
- `currency`: ISO currency code.
- `opened_at`: dispute opened timestamp.
- `resolved_at`: dispute resolved timestamp.

### User Personal Data Fields

Raw user personal data is restricted. Do not expose raw PII outside restricted staging unless explicitly approved.

- `user_id`: stable user identifier.
- `email`: restricted PII. Use `email_hash` or `email_redacted` downstream.
- `phone_number`: restricted PII. Use `phone_hash` downstream.
- `full_name`: restricted PII. Use `full_name_hash` downstream.
- `date_of_birth`: restricted PII. Use `date_of_birth_hash` downstream.
- `address_line1`, `address_line2`, `postal_code`: restricted PII. Use `address_hash` downstream.
- `city`, `region`, `country`: allowed in restricted operational models when needed for trust and safety.
- `kyc_status`: KYC state.
- `trust_safety_status`: trust and safety review state.
- `consent_to_process_at`: timestamp used to confirm processing consent.

## Trust And Safety Rules

Models that touch user personal data must include:

- Tags: `pii`, `restricted`, `trust_safety`.
- Metadata: `contains_pii: true`, `access: restricted`, `trust_safety_review_required: true`.
- No raw email, phone, full name, date of birth, or full address in marts.
- Use macros from `macros/privacy.sql`:
  - `hash_pii(column_name)`
  - `redact_email(column_name)`

Approved downstream fields:

- `email_hash`
- `email_redacted`
- `phone_hash`
- `full_name_hash`
- `date_of_birth_hash`
- `address_hash`
- `country`
- `kyc_status`
- `trust_safety_status`
- `is_trust_safety_approved`
- `has_processing_consent`

## Incremental dbt Logic

Use incremental materialization when a model reads a huge, append-heavy, or frequently updated event table.

Suggest or apply incremental logic when any of these are true:

- User says the table is huge, large, high-volume, append-only, or event-scale.
- Estimated row count is greater than or equal to 100,000,000.
- The model depends on `stg_raw_payments__transaction_events`, `core_transactions`, `stg_raw_payments__dispute_events`, or another transaction/dispute event table.
- The spec includes `incremental: true`.

Preferred incremental config:

```sql
{{
    config(
        materialized='incremental',
        unique_key='<stable_primary_key>',
        incremental_strategy='merge',
        on_schema_change='sync_all_columns'
    )
}}
```

Use a stable `unique_key`:

- Transaction-grain models: `transaction_id`.
- Card-grain models: `card_id`.
- Dispute-grain models: `dispute_id`.
- User-grain models: `user_id`.
- Event-grain staging models: `event_id`.

Use the correct event-time filter inside `is_incremental()`:

- Card models: `card_updated_at` or `loaded_at`.
- Transaction models: `transaction_at` or `loaded_at`.
- Dispute models: `opened_at`, `resolved_at`, or `loaded_at`.
- User personal data models: `user_updated_at` or `loaded_at`.

Recommended pattern:

```sql
{% if is_incremental() %}
where <event_time_column> >= (
    select coalesce(max(<event_time_column>), '1900-01-01'::timestamp) from {{ this }}
) - interval '3 day'
{% endif %}
```

Use a lookback window, usually 3 days, to protect against late-arriving events. Increase the lookback for delayed disputes, backfills, or sources with known ingestion lag.

## SQL Generation Defaults

When generating a new mart from known dependencies:

- Prefer `core_transactions` for transaction facts.
- Prefer `core_cards` for card attributes.
- Prefer `core_disputes` for dispute attributes.
- Prefer `core_user_personal_data` for restricted user trust and safety fields.
- Use explicit selected columns instead of `select *` when the user provides required output columns.
- Add YAML docs and tests for identifiers and accepted value fields.
- Add `relationships` tests when a foreign key maps to a known core table.

