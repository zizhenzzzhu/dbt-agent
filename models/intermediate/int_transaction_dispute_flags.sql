with transactions as (

    select * from {{ ref('stg_raw_payments__transaction_events') }}

),

disputes as (

    select * from {{ ref('stg_raw_payments__dispute_events') }}

),

dispute_flags as (

    select
        transactions.transaction_id,
        transactions.card_id,
        transactions.user_id,
        transactions.amount,
        transactions.currency,
        transactions.transaction_status,
        transactions.authorization_result,
        transactions.transaction_at,
        count(disputes.dispute_id) as dispute_count,
        max(case when disputes.dispute_id is not null then 1 else 0 end) = 1 as has_dispute,
        max(disputes.opened_at) as most_recent_dispute_opened_at
    from transactions
    left join disputes
        on transactions.transaction_id = disputes.transaction_id
    group by 1, 2, 3, 4, 5, 6, 7, 8

)

select * from dispute_flags
