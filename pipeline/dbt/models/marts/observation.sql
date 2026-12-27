-- Current values of the small series: yearly, monthly and policy decisions. Daily series stay in
-- the lake or have their own table. CPI groups are served for the country only.
{{ config(location=gold_file('observation')) }}
select o.series_id, o.period_start, o.period_end, o.value, o.known_from, o.known_from_estimated
from {{ ref('stg_observations') }} as o
inner join {{ ref('stg_series') }} as s using (series_id)
where
    o.known_until is null
    and s.frequency in ('annual', 'monthly', 'event')
    and (s.headline or not regexp_matches(o.series_id, '^bps\.cpi\.[a-z]+\.group'))
order by o.series_id, o.period_start
