select
    user_id,
    email_redacted
from {{ ref('core_user_personal_data') }}
where email_redacted is not null
  and email_redacted !~ '^[^@]\*\*\*@.+$'

