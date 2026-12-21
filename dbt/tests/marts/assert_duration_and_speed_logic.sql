{#
  assert_duration_and_speed_logic.sql: Kiểm tra tính logic của cờ thời lượng và vận tốc trên Fact.
  Tác giả: Nguyễn Hồng Phúc (Phase 2 - QA & Data Quality)
  Mục tiêu:
    1. Cờ is_valid_duration phải khớp chính xác với điều kiện 0 < duration_seconds <= 86400.
    2. Cờ is_valid_for_speed chỉ được TRUE khi duration_seconds >= 60, trip_distance > 0.1
       và vận tốc quy đổi nằm trong [1, 80] mph (M9 / OD-07).
  Tiêu chuẩn Pass: 0 dòng trả về.
#}

with checked as (

    select
        trip_record_key,
        duration_minutes,
        trip_distance,
        is_valid_duration,
        is_valid_for_speed,
        extract(epoch from (dropoff_datetime - pickup_datetime)) as duration_seconds
    from {{ ref('fact_yellow_taxi_trip') }}

)

select
    trip_record_key,
    duration_minutes,
    trip_distance,
    'invalid_duration_flag_mismatch' as violation_reason
from checked
where is_valid_duration <> coalesce(duration_seconds > 0 and duration_seconds <= 86400, false)

union all

select
    trip_record_key,
    duration_minutes,
    trip_distance,
    'speed_flag_true_with_invalid_inputs' as violation_reason
from checked
where is_valid_for_speed = true
  and case
      when duration_seconds is null
        or duration_seconds < 60
        or trip_distance is null
        or trip_distance <= 0.1
      then true
      else (trip_distance / (duration_seconds / 3600.0)) not between 1 and 80
  end
