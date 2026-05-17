{{
    config(
        tags=['core', 'pii', 'restricted', 'trust_safety'],
        meta={
            'contains_pii': true,
            'access': 'restricted',
            'trust_safety_review_required': true,
            'raw_pii_exposed': false,
            'control': 'Raw personal data is hashed or redacted before exposure from the core layer.'
        }
    )
}}

with user_events as (

    select * from {{ ref('stg_raw_payments__user_personal_data_events') }}

),

latest_user_event as (

    select *
    from (
        select
            user_events.*,
            row_number() over (
                partition by user_id
                order by user_updated_at desc nulls last, loaded_at desc
            ) as row_number
        from user_events
    ) ranked
    where row_number = 1

),

protected as (

    select
        user_id,
        {{ hash_pii('email') }} as email_hash,
        {{ redact_email('email') }} as email_redacted,
        {{ hash_pii('phone_number') }} as phone_hash,
        {{ hash_pii('full_name') }} as full_name_hash,
        {{ hash_pii('date_of_birth') }} as date_of_birth_hash,
        {{ hash_pii("coalesce(address_line1, '') || coalesce(address_line2, '') || coalesce(postal_code, '')") }} as address_hash,
        city,
        region,
        country,
        kyc_status,
        trust_safety_status,
        trust_safety_status in ('approved', 'cleared') as is_trust_safety_approved,
        consent_to_process_at is not null as has_processing_consent,
        user_updated_at,
        loaded_at
    from latest_user_event

)

select * from protected

