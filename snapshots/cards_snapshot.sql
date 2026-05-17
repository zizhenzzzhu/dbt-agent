{% snapshot cards_snapshot %}

{{
    config(
      target_schema='snapshots',
      unique_key='card_id',
      strategy='timestamp',
      updated_at='card_updated_at'
    )
}}

select * from {{ ref('stg_raw_payments__card_events') }}

{% endsnapshot %}

