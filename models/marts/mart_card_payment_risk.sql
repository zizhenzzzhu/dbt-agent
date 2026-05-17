with transactions as (

    select * from {{ ref('core_transactions') }}

),

cards as (

    select * from {{ ref('core_cards') }}

),

users as (

    select * from {{ ref('core_user_personal_data') }}

),

disputes as (

    select
        user_id,
        count(*) as dispute_count,
        sum(dispute_amount) as disputed_amount
    from {{ ref('core_disputes') }}
    group by 1

),

user_payment_risk as (

    select
        transactions.user_id,
        users.email_hash,
        users.email_redacted,
        users.country,
        users.kyc_status,
        users.trust_safety_status,
        users.is_trust_safety_approved,
        count(distinct cards.card_id) as card_count,
        count(transactions.transaction_id) as transaction_count,
        count(transactions.transaction_id) filter (where transactions.transaction_status = 'approved') as approved_transaction_count,
        count(transactions.transaction_id) filter (where transactions.transaction_status = 'declined') as declined_transaction_count,
        sum(transactions.amount) filter (where transactions.transaction_status = 'approved') as approved_amount,
        coalesce(max(disputes.dispute_count), 0) as dispute_count,
        coalesce(max(disputes.disputed_amount), 0) as disputed_amount,
        max(transactions.transaction_at) as most_recent_transaction_at,
        case
            when users.is_trust_safety_approved = false then 'restricted'
            when coalesce(max(disputes.dispute_count), 0) >= 3 then 'high_dispute_activity'
            when count(transactions.transaction_id) filter (where transactions.transaction_status = 'declined') >= 5 then 'high_decline_activity'
            else 'standard'
        end as payment_risk_segment
    from transactions
    left join cards
        on transactions.card_id = cards.card_id
    left join users
        on transactions.user_id = users.user_id
    left join disputes
        on transactions.user_id = disputes.user_id
    group by 1, 2, 3, 4, 5, 6, 7

)

select * from user_payment_risk

