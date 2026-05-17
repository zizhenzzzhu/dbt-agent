with source as (

    select
        event_id,
        payload::jsonb as payload,
        cast(loaded_at as timestamp) as loaded_at
    from {{ source('raw_payments', 'transaction_events') }}

),

cleaned as (

    select
        event_id,
        payload ->> 'transaction_id' as transaction_id,
        payload ->> 'card_id' as card_id,
        payload ->> 'user_id' as user_id,
        lower(payload ->> 'transaction_status') as transaction_status,
        lower(payload ->> 'authorization_result') as authorization_result,
        cast(payload ->> 'amount' as numeric) as amount,
        upper(payload ->> 'currency') as currency,
        payload ->> 'merchant_id' as merchant_id,
        payload ->> 'merchant_category_code' as merchant_category_code,
        payload ->> 'merchant_country' as merchant_country,
        cast(payload ->> 'is_card_present' as boolean) as is_card_present,
        cast(payload ->> 'transaction_at' as timestamp) as transaction_at,
        loaded_at
    from source

)

select * from cleaned

