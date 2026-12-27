{# Silver observation files as a relation; an empty one with the same columns when there are none. #}
{% macro silver_files(files) %}
{%- if files -%}
read_parquet([{% for f in files %}'{{ f | replace("'", "''") }}'{% if not loop.last %}, {% endif %}{% endfor %}], hive_partitioning = false)
{%- else -%}
(
    select
        null::varchar as series_id, null::date as period_start, null::date as period_end,
        null::double as value, null::timestamptz as known_from, null::timestamptz as known_until,
        null::boolean as known_from_estimated, null::varchar as source,
        null::varchar as ingest_run_id, null::varchar as raw_ref
    where false
)
{%- endif -%}
{% endmacro %}

{% macro gold_file(name) %}{{ var('gold_dir') }}/{{ name }}.parquet{% endmacro %}

{# Fails when the combination of columns is not unique. #}
{% test unique_key(model, columns) %}
select {{ columns | join(', ') }}, count(*) as n
from {{ model }}
group by {{ columns | join(', ') }}
having count(*) > 1
{% endtest %}
