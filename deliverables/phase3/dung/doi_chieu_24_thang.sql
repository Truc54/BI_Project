-- Chạy trên 11 bảng trong dds_powerbi_11tables_24m.dump.
-- Dữ liệu đã lọc theo ngày đón trong kỳ nghiên cứu ở agg_trips_daily_core.
-- Phải tính LAG trước khi lọc năm 2023 để giữ các kỳ gốc năm 2022.
WITH monthly AS (
    SELECT d.year_month,
           sum(a.trip_count) AS trips,
           sum(a.reported_passenger_trips) AS reported,
           sum(a.passenger_sum) AS passengers,
           sum(a.total_amount_sum) AS revenue,
           sum(a.fare_amount_sum) AS fare,
           sum(a.extra_sum) AS extra,
           sum(a.mta_tax_sum) AS tax,
           sum(a.tip_amount_sum) AS tips,
           sum(a.tolls_amount_sum) AS tolls,
           sum(a.improvement_surcharge_sum) AS improvement,
           sum(a.congestion_surcharge_sum) AS congestion,
           sum(a.airport_fee_sum) AS airport
    FROM dds.agg_trips_daily_core a
    JOIN dds.dim_date d ON d.date_key = a.pickup_date_key
    GROUP BY d.year_month
), periods AS (
    SELECT *,
           lag(revenue, 1) OVER w AS rev_m,
           lag(revenue, 12) OVER w AS rev_y,
           lag(trips, 1) OVER w AS trips_m,
           lag(trips, 12) OVER w AS trips_y
    FROM monthly
    WINDOW w AS (ORDER BY year_month)
)
SELECT year_month,
       trips AS "Total Trips",
       passengers AS "Reported Passengers",
       round(passengers / nullif(reported, 0), 2) AS "Avg Passengers per Trip",
       round(revenue, 2) AS "Total Revenue",
       round(revenue / nullif(trips, 0), 2) AS "Revenue per Trip",
       round(fare, 2) AS "Base Fare",
       round(extra, 2) AS "Extra Surcharge",
       round(tax, 2) AS "MTA Tax",
       round(tips, 2) AS "Recorded Tips",
       round(tolls, 2) AS "Tolls Amount",
       round(improvement, 2) AS "Improvement Surcharge",
       round(congestion, 2) AS "Congestion Surcharge",
       round(airport, 2) AS "Airport Fee",
       round(100 * (revenue - rev_m) / nullif(rev_m, 0), 2) AS "Revenue MoM %",
       round(100 * (revenue - rev_y) / nullif(rev_y, 0), 2) AS "Revenue YoY %",
       round(100 * (trips - trips_m) / nullif(trips_m, 0), 2) AS "Trips MoM %",
       round(100 * (trips - trips_y) / nullif(trips_y, 0), 2) AS "Trips YoY %"
FROM periods
ORDER BY year_month;
