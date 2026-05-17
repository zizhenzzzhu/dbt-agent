select
    transaction_id,
    amount
from {{ ref('stg_raw_payments__transaction_events') }}
where amount < 0

