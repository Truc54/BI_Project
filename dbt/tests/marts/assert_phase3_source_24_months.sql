{# Nghiệm thu cuối kỳ: dbt test --vars '{"phase3_acceptance": true}'
   Số dòng gốc từ deliverables/phase1/01_data_understanding/profile_results.json.
   Kiểm tra trước khi lọc is_in_study_period. Stage ↔ Fact đã có test riêng. #}
{{ config(enabled=var('phase3_acceptance', false)) }}

with expected(source_file_month, expected_rows) as (
    values
        ('2022-01', 2463931),
        ('2022-02', 2979431),
        ('2022-03', 3627882),
        ('2022-04', 3599920),
        ('2022-05', 3588295),
        ('2022-06', 3558124),
        ('2022-07', 3174394),
        ('2022-08', 3152677),
        ('2022-09', 3183767),
        ('2022-10', 3675411),
        ('2022-11', 3252717),
        ('2022-12', 3399549),
        ('2023-01', 3066766),
        ('2023-02', 2913955),
        ('2023-03', 3403766),
        ('2023-04', 3288250),
        ('2023-05', 3513649),
        ('2023-06', 3307234),
        ('2023-07', 2907108),
        ('2023-08', 2824209),
        ('2023-09', 2846722),
        ('2023-10', 3522285),
        ('2023-11', 3339715),
        ('2023-12', 3376567)
),
actual as (
    select source_file_month, count(*) as actual_rows
    from {{ ref('fact_yellow_taxi_trip') }}
    group by source_file_month
)
select coalesce(e.source_file_month, a.source_file_month) as source_file_month,
       e.expected_rows, a.actual_rows
from expected e
full join actual a using (source_file_month)
where e.expected_rows is distinct from a.actual_rows

union all

select 'TOTAL', 77966324, coalesce(sum(actual_rows), 0)
from actual
having coalesce(sum(actual_rows), 0) <> 77966324
