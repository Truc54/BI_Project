{#
  agg_trips_daily_core.sql: Bảng Aggregate Fact tổng hợp hiệu suất chuyến đi theo Ngày (DDS / Marts).
  - Mục đích: Phục vụ tầng OLAP / Power BI Import cho C1, C3, C5, C6 (vế Đón), C8, E1, E2, E3, E4.
  - Mức hạt (Grain): pickup_date_key × pickup_zone_key × vendor_key × rate_code_key
                     × payment_type_key × passenger_group_key × distance_range_key
                     (chỉ gồm các bản ghi thuộc kỳ nghiên cứu is_in_study_period = TRUE).
  - Nguyên tắc toán học: Chỉ lưu các đại lượng cộng dồn (SUM / COUNT) và các cặp tử số - mẫu số
    đã lọc theo cờ hợp lệ để Power BI DAX chia lại chính xác 100% như truy vấn trên Atomic Fact.
#}

{{
    config(
        materialized='table',
        schema='dds'
    )
}}

with base_trips as (

    select *
    from {{ ref('fact_yellow_taxi_trip') }}
    where is_in_study_period = true

),

aggregated as (

    select
        md5(concat_ws(
            '||',
            cast(pickup_date_key as text),
            cast(pickup_zone_key as text),
            cast(vendor_key as text),
            cast(rate_code_key as text),
            cast(payment_type_key as text),
            cast(passenger_group_key as text),
            cast(distance_range_key as text)
        ))                                                                              as daily_core_key,

        -- 7 Khóa ngoại nối tới Conformed Dimensions
        pickup_date_key,
        pickup_zone_key,
        vendor_key,
        rate_code_key,
        payment_type_key,
        passenger_group_key,
        distance_range_key,

        -- Sản lượng & Hành khách (C1, C3, C5, C6, C8, E1..E4)
        cast(count(*) as bigint)                                                        as trip_count,
        cast(count(*) filter (where passenger_count > 0) as bigint)                     as reported_passenger_trips,
        cast(coalesce(sum(passenger_count), 0) as bigint)                               as passenger_sum,
        cast(coalesce(sum(trip_distance), 0) as numeric(18, 2))                         as trip_distance_sum,

        -- 9 Cấu phần Tiền tệ & Tổng Doanh thu (C8, E2, E3, E4)
        cast(coalesce(sum(fare_amount), 0) as numeric(18, 4))                           as fare_amount_sum,
        cast(coalesce(sum(extra), 0) as numeric(18, 4))                                 as extra_sum,
        cast(coalesce(sum(mta_tax), 0) as numeric(18, 4))                               as mta_tax_sum,
        cast(coalesce(sum(tip_amount), 0) as numeric(18, 4))                            as tip_amount_sum,
        cast(coalesce(sum(tolls_amount), 0) as numeric(18, 4))                          as tolls_amount_sum,
        cast(coalesce(sum(improvement_surcharge), 0) as numeric(18, 4))                 as improvement_surcharge_sum,
        cast(coalesce(sum(congestion_surcharge), 0) as numeric(18, 4))                  as congestion_surcharge_sum,
        cast(coalesce(sum(airport_fee), 0) as numeric(18, 4))                           as airport_fee_sum,
        cast(coalesce(sum(total_amount), 0) as numeric(18, 4))                          as total_amount_sum,

        -- Tử số & Mẫu số Thời lượng hợp lệ (M7: C6, E2, E3)
        cast(count(*) filter (where is_valid_duration) as bigint)                       as valid_duration_trips,
        cast(coalesce(sum(duration_minutes) filter (where is_valid_duration), 0) as numeric(18, 2)) as valid_duration_minutes_sum,

        -- Tử số & Mẫu số Tỷ lệ Tip thẻ tín dụng hợp lệ (M6: E1)
        cast(count(*) filter (where is_valid_for_tip_ratio) as bigint)                  as valid_tip_trips,
        cast(coalesce(sum(tip_amount) filter (where is_valid_for_tip_ratio), 0) as numeric(18, 4))  as valid_tip_amount_sum,
        cast(coalesce(sum(fare_amount) filter (where is_valid_for_tip_ratio), 0) as numeric(18, 4)) as valid_tip_fare_sum,

        -- Tử số & Mẫu số Vận tốc hợp lệ 1..80 mph (M9: E1)
        cast(count(*) filter (where is_valid_for_speed) as bigint)                      as valid_speed_trips,
        cast(coalesce(sum(trip_distance) filter (where is_valid_for_speed), 0) as numeric(18, 2))    as valid_speed_distance_sum,
        cast(coalesce(sum(duration_minutes) filter (where is_valid_for_speed), 0) as numeric(18, 2)) as valid_speed_minutes_sum

    from base_trips
    group by
        pickup_date_key,
        pickup_zone_key,
        vendor_key,
        rate_code_key,
        payment_type_key,
        passenger_group_key,
        distance_range_key

)

select * from aggregated
