with source as (

    select
        event_id,
        payload::jsonb as payload,
        cast(loaded_at as timestamp) as loaded_at
    from {{ source('raw_payments', 'card_events') }}

),

cleaned as (

    select
        event_id,
        payload ->> 'card_id' as card_id,
        payload ->> 'user_id' as user_id,
        payload ->> 'card_brand' as card_brand,
        payload ->> 'card_type' as card_type,
        payload ->> 'issuing_country' as issuing_country,
        payload ->> 'last4' as last4,
        payload ->> 'card_status' as card_status,
        cast(payload ->> 'created_at' as timestamp) as card_created_at,
        cast(payload ->> 'updated_at' as timestamp) as card_updated_at,
        loaded_at
    from source

)

select * from cleaned

