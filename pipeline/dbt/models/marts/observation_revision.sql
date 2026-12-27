-- Every version of the values that were revised at least once (the site's "Riwayat revisi").
{{ config(location=gold_file('observation_revision')) }}
with versions as (
    select o.*, count(*) over (partition by o.series_id, o.period_start) as version_count
    from {{ ref('stg_observations') }} as o
    inner join {{ ref('stg_series') }} as s using (series_id)
    where s.headline and s.frequency in ('annual', 'monthly', 'event')
)

select series_id, period_start, known_from, known_until, value, known_from_estimated, source
from versions
where version_count > 1
order by series_id, period_start, known_from
