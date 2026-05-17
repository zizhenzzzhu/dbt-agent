with source as (

    select
        event_id,
        payload::jsonb as payload,
        cast(loaded_at as timestamp) as loaded_at
    from {{ source('raw_payments', 'dispute_events') }}

),

cleaned as (

    select
        event_id,
        payload ->> 'dispute_id' as dispute_id,
        payload ->> 'transaction_id' as transaction_id,
        payload ->> 'user_id' as user_id,
        lower(payload ->> 'dispute_status') as dispute_status,
        lower(payload ->> 'dispute_reason') as dispute_reason,
        cast(payload ->> 'dispute_amount' as numeric) as dispute_amount,
        upper(payload ->> 'currency') as currency,
        cast(payload ->> 'opened_at' as timestamp) as opened_at,
        cast(payload ->> 'resolved_at' as timestamp) as resolved_at,
        loaded_at
    from source

)

select * from cleaned

