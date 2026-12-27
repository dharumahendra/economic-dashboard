-- A revised value has exactly one version that still holds, and it is the one `observation` serves.
select r.series_id, r.period_start
from {{ ref('observation_revision') }} as r
left join {{ ref('observation') }} as o using (series_id, period_start)
group by r.series_id, r.period_start
having count(*) filter (where r.known_until is null) <> 1
    or max(r.value) filter (where r.known_until is null) is distinct from max(o.value)
