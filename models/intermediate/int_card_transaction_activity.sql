with transactions as (

    select * from {{ ref('stg_raw_payments__transaction_events') }}

),

card_activity as (

    select
        card_id,
        count(*) as transaction_count,
        count(*) filter (where transaction_status = 'approved') as approved_transaction_count,
        count(*) filter (where transaction_status = 'declined') as declined_transaction_count,
        sum(amount) filter (where transaction_status = 'approved') as approved_amount,
        min(transaction_at) as first_transaction_at,
        max(transaction_at) as most_recent_transaction_at
    from transactions
    group by 1

)

select * from card_activity

