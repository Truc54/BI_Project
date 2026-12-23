{#
  agg_route_monthly.sql: Bảng Aggregate Fact tổng hợp Tuyến lộ trình có hướng theo Tháng (DDS / Marts).
  - Mục đích: Phục vụ tầng OLAP / Power BI Import cho C7 (Top N tuyến lộ trình phổ biến nhất A -> B != B -> A).
  - Mức hạt (Grain): month_date_key × pickup_zone_key × dropoff_zone_key
                     (chỉ gồm các bản ghi thuộc kỳ nghiên cứu is_in_study_period = TRUE).
  - Kèm sẵn nhãn hiển thị tuyến (pickup_borough, pickup_zone, dropoff_borough, dropoff_zone, route_label)
    để Power BI hiển thị trực tiếp bảng Top N tuyến mà không cần nhân bản bảng dim_taxi_zone.
#}

{{
    config(
        materialized='table',
        schema='dds'
    )
}}

with route_agg as (

    select
        (f.pickup_date_key / 100) * 100 + 1                                             as month_date_key,
        f.pickup_zone_key,
        f.dropoff_zone_key,
        cast(count(*) as bigint)                                                        as trip_count,
        cast(coalesce(sum(f.total_amount), 0) as numeric(18, 4))                        as total_amount_sum,
        cast(coalesce(sum(f.fare_amount), 0) as numeric(18, 4))                         as fare_amount_sum,
        cast(coalesce(sum(f.trip_distance), 0) as numeric(18, 2))                       as trip_distance_sum,
        cast(count(*) filter (where f.is_valid_duration) as bigint)                     as valid_duration_trips,
        cast(coalesce(sum(f.duration_minutes) filter (where f.is_valid_duration), 0) as numeric(18, 2)) as valid_duration_minutes_sum
    from {{ ref('fact_yellow_taxi_trip') }} f
    where f.is_in_study_period = true
    group by 1, 2, 3

)

select
    md5(concat_ws(
        '||',
        cast(r.month_date_key as text),
        cast(r.pickup_zone_key as text),
        cast(r.dropoff_zone_key as text)
    ))                                                                                  as route_monthly_key,
    r.month_date_key,
    r.pickup_zone_key,
    r.dropoff_zone_key,
    pz.borough                                                                          as pickup_borough,
    pz.zone_name                                                                        as pickup_zone,
    dz.borough                                                                          as dropoff_borough,
    dz.zone_name                                                                        as dropoff_zone,
    concat(pz.zone_name, ' -> ', dz.zone_name)                                          as route_label,
    (r.pickup_zone_key <> -1 and r.dropoff_zone_key <> -1)                              as is_valid_route_zones,
    r.trip_count,
    r.total_amount_sum,
    r.fare_amount_sum,
    r.trip_distance_sum,
    r.valid_duration_trips,
    r.valid_duration_minutes_sum
from route_agg r
join {{ ref('dim_taxi_zone') }} pz
    on r.pickup_zone_key = pz.zone_key
join {{ ref('dim_taxi_zone') }} dz
    on r.dropoff_zone_key = dz.zone_key
