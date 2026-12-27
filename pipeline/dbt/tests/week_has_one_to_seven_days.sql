select * from {{ ref('food_price_weekly') }}
where days not between 1 and 7 or dayofweek(week_start) <> 1
