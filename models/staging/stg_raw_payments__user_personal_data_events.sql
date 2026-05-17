{{
    config(
        tags=['staging', 'pii', 'restricted', 'trust_safety'],
        meta={
            'contains_pii': true,
            'access': 'restricted',
            'trust_safety_review_required': true,
            'description': 'Cleaned user PII from raw JSON payloads. Downstream models must not expose raw PII unless explicitly approved.'
        }
    )
}}

with source as (

    select
        event_id,
        payload::jsonb as payload,
        cast(loaded_at as timestamp) as loaded_at
    from {{ source('raw_payments', 'user_personal_data_events') }}

),

cleaned as (

    select
        event_id,
        payload ->> 'user_id' as user_id,
        lower(trim(payload ->> 'email')) as email,
        payload ->> 'phone_number' as phone_number,
        trim(payload ->> 'full_name') as full_name,
        payload ->> 'date_of_birth' as date_of_birth,
        payload ->> 'address_line1' as address_line1,
        payload ->> 'address_line2' as address_line2,
        payload ->> 'city' as city,
        payload ->> 'region' as region,
        payload ->> 'postal_code' as postal_code,
        upper(payload ->> 'country') as country,
        lower(coalesce(payload ->> 'kyc_status', 'unknown')) as kyc_status,
        lower(coalesce(payload ->> 'trust_safety_status', 'pending_review')) as trust_safety_status,
        cast(payload ->> 'consent_to_process_at' as timestamp) as consent_to_process_at,
        cast(payload ->> 'updated_at' as timestamp) as user_updated_at,
        loaded_at
    from source

)

select * from cleaned

