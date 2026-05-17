with disputes as (

    select * from {{ ref('stg_raw_payments__dispute_events') }}

),

transactions as (

    select
        transaction_id,
        card_id,
        amount as transaction_amount,
        currency as transaction_currency,
        transaction_status,
        transaction_at
    from {{ ref('core_transactions') }}

),

final as (

    select
        disputes.dispute_id,
        disputes.transaction_id,
        disputes.user_id,
        transactions.card_id,
        disputes.dispute_status,
        disputes.dispute_reason,
        disputes.dispute_amount,
        disputes.currency,
        transactions.transaction_amount,
        transactions.transaction_currency,
        transactions.transaction_status,
        transactions.transaction_at,
        disputes.opened_at,
        disputes.resolved_at,
        disputes.loaded_at
    from disputes
    left join transactions
        on disputes.transaction_id = transactions.transaction_id

)

select * from final

