-- National price per day.
{{ config(location=gold_file('food_price_daily')) }}
select commodity, day, price
from {{ ref('stg_food_prices') }}
where region = '0000'
order by commodity, day
