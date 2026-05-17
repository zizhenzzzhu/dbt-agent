{{
    config(
        materialized='incremental',
        unique_key='transaction_id',
        incremental_strategy='merge',
        on_schema_change='sync_all_columns'
    )
}}

-- Incremental reason: spec sets incremental=true
-- Incremental reason: estimated_rows is 500,000,000, above 100,000,000
-- Incremental reason: spec describes the model as large, high-volume, append-only, or event-scale
-- Incremental reason: depends on high-volume payment event context: core_transactions

with core_transactions as (

    select * from {{ ref('core_transactions') }}
    {% if is_incremental() %}
    where transaction_at >= (
        select coalesce(max(transaction_at), '1900-01-01'::timestamp) from {{ this }}
    ) - interval '3 day'
    {% endif %}

),

final as (

    select
        core_transactions.transaction_id,
        core_transactions.card_id,
        core_transactions.user_id,
        core_transactions.amount,
        core_transactions.currency,
        core_transactions.transaction_status,
        core_transactions.authorization_result,
        core_transactions.has_dispute,
        core_transactions.transaction_at
    from core_transactions

)

select * from final
