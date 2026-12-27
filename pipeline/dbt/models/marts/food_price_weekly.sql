-- Average price per week (starting Monday) for the country and each province, from the averages
-- Bank Indonesia publishes for them. `days` tells a full week from a holiday week.
{{ config(location=gold_file('food_price_weekly')) }}
select
    commodity,
    region,
    date_trunc('week', day)::date as week_start,
    round(avg(price), 2) as price,
    count(*)::integer as days
from {{ ref('stg_food_prices') }}
where region like '%00'
group by all
order by commodity, region, week_start
