{% macro hash_pii(column_name) -%}
    md5(coalesce(cast({{ column_name }} as text), ''))
{%- endmacro %}

{% macro redact_email(column_name) -%}
    case
        when {{ column_name }} is null then null
        when position('@' in {{ column_name }}) = 0 then '[redacted]'
        else left({{ column_name }}, 1) || '***@' || split_part({{ column_name }}, '@', 2)
    end
{%- endmacro %}

