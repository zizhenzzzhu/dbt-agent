with transactions as (

    select * from {{ ref('int_transaction_dispute_flags') }}

),

cards as (

    select
        card_id,
        card_brand,
        card_type,
        issuing_country
    from {{ ref('core_cards') }}

),

final as (

    select
        transactions.transaction_id,
        transactions.card_id,
        transactions.user_id,
        cards.card_brand,
        cards.card_type,
        cards.issuing_country,
        transactions.amount,
        transactions.currency,
        transactions.transaction_status,
        transactions.authorization_result,
        transactions.transaction_at,
        transactions.dispute_count,
        transactions.has_dispute,
        transactions.most_recent_dispute_opened_at
    from transactions
    left join cards
        on transactions.card_id = cards.card_id

)

select * from final

