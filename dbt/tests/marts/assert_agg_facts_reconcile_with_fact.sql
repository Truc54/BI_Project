{#
  assert_agg_facts_reconcile_with_fact.sql: Đối soát toàn vẹn số liệu giữa 3 bảng Aggregate Fact
  (agg_trips_daily_core, agg_mobility_hourly, agg_route_monthly) và bảng Atomic Fact
  (fact_yellow_taxi_trip, lọc is_in_study_period = TRUE).
  Tiêu chuẩn Pass: 0 dòng trả về (sai lệch 0 dòng và <= 0.01 USD).
#}

with atomic_totals as (

    select
        count(*)                            as expected_trips,
        coalesce(sum(total_amount), 0)      as expected_revenue
    from {{ ref('fact_yellow_taxi_trip') }}
    where is_in_study_period = true

),

daily_core_totals as (

    select
        coalesce(sum(trip_count), 0)        as trips,
        coalesce(sum(total_amount_sum), 0)  as revenue
    from {{ ref('agg_trips_daily_core') }}

),

mobility_totals as (

    select
        coalesce(sum(pickup_trips), 0)      as pickup_trips,
        coalesce(sum(dropoff_trips), 0)     as dropoff_trips,
        coalesce(sum(pickup_revenue), 0)    as pickup_revenue
    from {{ ref('agg_mobility_hourly') }}

),

route_totals as (

    select
        coalesce(sum(trip_count), 0)        as trips,
        coalesce(sum(total_amount_sum), 0)  as revenue
    from {{ ref('agg_route_monthly') }}

)

select
    'agg_trips_daily_core_mismatch' as violation_reason,
    a.expected_trips,
    d.trips                         as actual_trips,
    a.expected_revenue,
    d.revenue                       as actual_revenue
from atomic_totals a
cross join daily_core_totals d
where a.expected_trips <> d.trips
   or abs(a.expected_revenue - d.revenue) > 0.01

union all

select
    'agg_mobility_hourly_pickup_mismatch' as violation_reason,
    a.expected_trips,
    m.pickup_trips                  as actual_trips,
    a.expected_revenue,
    m.pickup_revenue                as actual_revenue
from atomic_totals a
cross join mobility_totals m
where a.expected_trips <> m.pickup_trips
   or abs(a.expected_revenue - m.pickup_revenue) > 0.01

union all

select
    'agg_mobility_hourly_dropoff_mismatch' as violation_reason,
    a.expected_trips,
    m.dropoff_trips                 as actual_trips,
    a.expected_revenue,
    m.pickup_revenue                as actual_revenue
from atomic_totals a
cross join mobility_totals m
where a.expected_trips <> m.dropoff_trips

union all

select
    'agg_route_monthly_mismatch'    as violation_reason,
    a.expected_trips,
    r.trips                         as actual_trips,
    a.expected_revenue,
    r.revenue                       as actual_revenue
from atomic_totals a
cross join route_totals r
where a.expected_trips <> r.trips
   or abs(a.expected_revenue - r.revenue) > 0.01
