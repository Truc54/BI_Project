-- Read-only ETL evidence. Compare same target month before and after each run.
-- Set target using psql -v target_month=2022-01.
SELECT pipeline_name, lset, cet, last_status, updated_at
FROM control.etl_watermark WHERE pipeline_name = 'yellow_taxi_ingestion';

SELECT batch_id, source_file_month, load_type, rows_read, rows_inserted,
       status, error_message, started_at, completed_at
FROM control.etl_batch_log
WHERE pipeline_name = 'yellow_taxi_ingestion' AND source_file_month = :'target_month'
ORDER BY batch_id DESC LIMIT 15;

SELECT source_file_month, COUNT(*) AS stage_rows
FROM stage.raw_yellow_tripdata
WHERE source_file_month = :'target_month'
GROUP BY source_file_month;

SELECT source_file_month, COUNT(*) AS fact_rows,
       COUNT(DISTINCT trip_record_key) AS distinct_keys,
       SUM(total_amount) AS total_revenue,
       COUNT(*) FILTER (WHERE is_in_study_period) AS study_trips
FROM dds.fact_yellow_taxi_trip
WHERE source_file_month = :'target_month'
GROUP BY source_file_month;
