select
    dispute_id,
    dispute_amount
from {{ ref('stg_raw_payments__dispute_events') }}
where dispute_amount < 0

