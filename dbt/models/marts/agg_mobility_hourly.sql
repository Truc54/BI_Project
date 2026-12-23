{#
  agg_mobility_hourly.sql: Bảng Aggregate Fact cân đối luồng Đón & Trả theo Giờ (DDS / Marts).
  - Mục đích: Phục vụ tầng OLAP / Power BI Import cho C2 (doanh thu theo Quận × Vendor × Giờ),
    C4 (Đón vs. Trả theo khung giờ / thứ / tháng), C6 & E5a (bản đồ GIS & lưu lượng ròng Đón - Trả),
    và E5b (Heatmap doanh thu & lưu lượng Giờ × Tháng theo Quận).
  - Mức hạt (Grain): date_key × hour_time_key × zone_key × vendor_key.
  - Kỹ thuật kết nối DimTime: hour_time_key = (time_key / 60) * 60 (mốc đầu mỗi giờ: 0, 60, ..., 1380;
    hoặc -1), nối quan hệ chuẩn 1:* trực tiếp với dds.dim_time.time_key.
#}

{{
    config(
        materialized='table',
        schema='dds'
    )
}}

with study_trips as (

    select
        pickup_date_key,
        case
            when pickup_time_key >= 0 then (pickup_time_key / 60) * 60
            else -1
        end                                         as pickup_hour_time_key,
        pickup_zone_key,
        dropoff_date_key,
        case
            when dropoff_time_key >= 0 then (dropoff_time_key / 60) * 60
            else -1
        end                                         as dropoff_hour_time_key,
        dropoff_zone_key,
        vendor_key,
        total_amount,
        fare_amount
    from {{ ref('fact_yellow_taxi_trip') }}
    where is_in_study_period = true

),

pickups as (

    select
        pickup_date_key                             as date_key,
        pickup_hour_time_key                        as hour_time_key,
        pickup_zone_key                             as zone_key,
        vendor_key,
        count(*)                                    as pickup_trips,
        coalesce(sum(total_amount), 0)              as pickup_revenue,
        coalesce(sum(fare_amount), 0)               as pickup_base_fare
    from study_trips
    group by 1, 2, 3, 4

),

dropoffs as (

    select
        dropoff_date_key                            as date_key,
        dropoff_hour_time_key                       as hour_time_key,
        dropoff_zone_key                            as zone_key,
        vendor_key,
        count(*)                                    as dropoff_trips
    from study_trips
    group by 1, 2, 3, 4

),

combined as (

    select
        coalesce(p.date_key, d.date_key)            as date_key,
        coalesce(p.hour_time_key, d.hour_time_key)  as hour_time_key,
        coalesce(p.zone_key, d.zone_key)            as zone_key,
        coalesce(p.vendor_key, d.vendor_key)        as vendor_key,
        coalesce(p.pickup_trips, 0)                 as pickup_trips,
        coalesce(d.dropoff_trips, 0)                as dropoff_trips,
        coalesce(p.pickup_revenue, 0)               as pickup_revenue,
        coalesce(p.pickup_base_fare, 0)             as pickup_base_fare
    from pickups p
    full outer join dropoffs d
        on  p.date_key      = d.date_key
        and p.hour_time_key = d.hour_time_key
        and p.zone_key      = d.zone_key
        and p.vendor_key    = d.vendor_key

)

select
    md5(concat_ws(
        '||',
        cast(date_key as text),
        cast(hour_time_key as text),
        cast(zone_key as text),
        cast(vendor_key as text)
    ))                                              as mobility_hourly_key,
    date_key,
    hour_time_key,
    zone_key,
    vendor_key,
    cast(pickup_trips as bigint)                    as pickup_trips,
    cast(dropoff_trips as bigint)                   as dropoff_trips,
    cast(pickup_revenue as numeric(18, 4))          as pickup_revenue,
    cast(pickup_base_fare as numeric(18, 4))        as pickup_base_fare
from combined
