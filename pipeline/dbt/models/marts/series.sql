-- What the site can show, with how fresh it is. Regional members of a family are left out unless
-- their values are served (gold `observation`).
{{ config(location=gold_file('series')) }}
with silver as (
    select series_id, period_end, known_from from {{ ref('stg_observations') }}
    union all
    select series_id, period_end, known_from
    from {{ silver_files(var('food_price_files')) }}
    where split_part(series_id, '.', 4) = '0000'
),

newest as (
    select series_id, max(period_end) as newest_period, max(known_from) as last_change
    from silver
    group by series_id
)

select
    s.series_id, s.name, s.unit, s.frequency, s.sources as source, s.license, s.description,
    s.headline, n.newest_period, n.last_change
from {{ ref('stg_series') }} as s
inner join newest as n using (series_id)
where s.headline or s.series_id in (select series_id from {{ ref('observation') }})
order by s.series_id
