-- Supplemental E5b: canonical pickup-time/zone grain, extracted from documented E5 part B.
SELECT
    pz.borough AS pickup_borough,
    d.year AS trip_year,
    d.month AS trip_month,
    t.hour_24 AS trip_hour,
    t.time_of_day_bucket AS daypart_bucket,
    COUNT(f.trip_record_key) AS hourly_trip_intensity,
    ROUND(SUM(f.total_amount), 2) AS hourly_revenue,
    ROUND(AVG(f.total_amount), 2) AS avg_hourly_fare
FROM dds.fact_yellow_taxi_trip f
JOIN dds.dim_taxi_zone pz ON f.pickup_zone_key = pz.zone_key
JOIN dds.dim_date d ON f.pickup_date_key = d.date_key
JOIN dds.dim_time t ON f.pickup_time_key = t.time_key
WHERE f.is_in_study_period = TRUE
GROUP BY pz.borough, d.year, d.month, t.hour_24, t.time_of_day_bucket
ORDER BY pz.borough, d.year, d.month, t.hour_24;
