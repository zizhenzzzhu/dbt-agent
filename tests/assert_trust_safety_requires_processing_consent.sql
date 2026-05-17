select
    user_id,
    trust_safety_status,
    has_processing_consent
from {{ ref('core_user_personal_data') }}
where is_trust_safety_approved = true
  and has_processing_consent = false

