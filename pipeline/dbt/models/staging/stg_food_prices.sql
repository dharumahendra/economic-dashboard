-- pihps.trad.{commodity}.{region} -> columns; only the current version of each price.
select
    split_part(series_id, '.', 3) as commodity,
    split_part(series_id, '.', 4) as region,
    period_start as day,
    value as price
from {{ silver_files(var('food_price_files')) }}
where known_until is null
