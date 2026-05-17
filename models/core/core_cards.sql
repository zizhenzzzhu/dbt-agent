with card_events as (

    select * from {{ ref('stg_raw_payments__card_events') }}

),

card_activity as (

    select * from {{ ref('int_card_transaction_activity') }}

),

latest_card_event as (

    select *
    from (
        select
            card_events.*,
            row_number() over (
                partition by card_id
                order by card_updated_at desc nulls last, loaded_at desc
            ) as row_number
        from card_events
    ) ranked
    where row_number = 1

),

cards as (

    select
        latest_card_event.card_id,
        latest_card_event.user_id,
        latest_card_event.card_brand,
        latest_card_event.card_type,
        latest_card_event.issuing_country,
        latest_card_event.last4,
        latest_card_event.card_status,
        latest_card_event.card_created_at,
        latest_card_event.card_updated_at,
        coalesce(card_activity.transaction_count, 0) as transaction_count,
        coalesce(card_activity.approved_transaction_count, 0) as approved_transaction_count,
        coalesce(card_activity.declined_transaction_count, 0) as declined_transaction_count,
        coalesce(card_activity.approved_amount, 0) as approved_amount,
        card_activity.first_transaction_at,
        card_activity.most_recent_transaction_at
    from latest_card_event
    left join card_activity
        on latest_card_event.card_id = card_activity.card_id

)

select * from cards

