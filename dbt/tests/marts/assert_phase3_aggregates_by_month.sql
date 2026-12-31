{# Nghiệm thu cuối kỳ. Lượt trả được đối chiếu theo tháng trả khách,
   kể cả khi ngày trả nằm ngoài kỳ nghiên cứu hoặc có khóa ngày -1. #}
{{ config(enabled=var('phase3_acceptance', false)) }}

with fact_months as (
    select pickup_date_key / 100 as pickup_month,
           dropoff_date_key / 100 as dropoff_month,
           count(*) as trips,
           sum(total_amount) as revenue
    from {{ ref('fact_yellow_taxi_trip') }}
    where is_in_study_period
    group by 1, 2
),
pickups as (
    select pickup_month as month_key, sum(trips) as trips, sum(revenue) as revenue
    from fact_months
    group by 1
),
expected as (
    select channel, month_key, trips, revenue
    from pickups
    cross join (values ('daily'), ('route'), ('hourly_pickup')) as channels(channel)
    union all
    select 'hourly_dropoff', dropoff_month, sum(trips), null::numeric
    from fact_months
    group by 2
),
hourly as (
    select date_key / 100 as month_key,
           sum(pickup_trips) as pickups, sum(dropoff_trips) as dropoffs,
           sum(pickup_revenue) as revenue
    from {{ ref('agg_mobility_hourly') }}
    group by 1
),
actual as (
    select 'daily' as channel, pickup_date_key / 100 as month_key,
           sum(trip_count) as trips, sum(total_amount_sum) as revenue
    from {{ ref('agg_trips_daily_core') }}
    group by 2
    union all
    select 'route', month_date_key / 100, sum(trip_count), sum(total_amount_sum)
    from {{ ref('agg_route_monthly') }}
    group by 2
    union all
    select 'hourly_pickup', month_key, pickups, revenue from hourly
    where pickups <> 0 or revenue <> 0
    union all
    select 'hourly_dropoff', month_key, dropoffs, null::numeric from hourly
    where dropoffs <> 0
)
select channel, month_key, e.trips as expected_trips, a.trips as actual_trips,
       e.revenue as expected_revenue, a.revenue as actual_revenue
from expected e
full join actual a using (channel, month_key)
where e.trips is distinct from a.trips
   or e.revenue is distinct from a.revenue
