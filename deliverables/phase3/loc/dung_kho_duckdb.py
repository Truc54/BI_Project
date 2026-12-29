"""Dựng lại Fact, Dimension và 3 bảng agg từ 24 tệp Parquet gốc bằng DuckDB, dùng chính SQL của dbt."""
import argparse,pathlib
ap=argparse.ArgumentParser()
ap.add_argument('--db',required=True,help='tệp DuckDB tạm, đặt ngoài repo')
ap.add_argument('--parquet',required=True,help='thư mục chứa 24 tệp yellow_tripdata_YYYY-MM.parquet')
a=ap.parse_args()
R=pathlib.Path(__file__).resolve().parents[3]
import duckdb,re,sys,time
t0=time.time(); log=lambda *a:print(f'{time.time()-t0:6.1f}s',*a,flush=True)
c=duckdb.connect(a.db); c.execute("set memory_limit='8GB'; set preserve_insertion_order=false; set integer_division=true")
c.execute('create schema if not exists dds')
def q(s): return c.execute(s)
def dbt(name):
    s=open(f'{R}/dbt/models/marts/{name}.sql',encoding='utf8').read()
    s=re.sub(r'\{#.*?#\}','',s,flags=re.S); s=re.sub(r"\{\{\s*config\(.*?\)\s*\}\}",'',s,flags=re.S)
    return re.sub(r"\{\{\s*ref\('(\w+)'\)\s*\}\}",r'dds.\1',s)
for d in ['dim_vendor','dim_rate_code','dim_payment_type','dim_passenger_group','dim_distance_range']:
    q(f'create or replace table dds.{d} as '+dbt(d))
q("""create or replace table dds.dim_date as select cast(strftime(d,'%Y%m%d') as int) date_key,d full_date,year(d) as year,quarter(d) as quarter,month(d) as month,
 monthname(d) month_name,strftime(d,'%Y-%m') year_month,day(d) as day,isodow(d) day_of_week,dayname(d) day_name,isodow(d)>5 is_weekend
 from (select cast(unnest(generate_series(date '2021-01-01',date '2024-12-31',interval 1 day)) as date) d)
 union all select -1,date '1900-01-01',1900,1,1,'Unknown','Unknown',1,-1,'Unknown',false""")
q("""create or replace table dds.dim_time as select m time_key,m/60 hour_24,m%60 as minute,
 case when m/60<=5 then 'NIGHT' when m/60<=10 then 'MORN' when m/60<=13 then 'MID' when m/60<=17 then 'AFT' else 'EVE' end time_of_day_bucket
 from (select cast(unnest(range(1440)) as int) m) union all select -1,-1,-1,'UNKNOWN'""")
q(f"""create or replace table dds.dim_taxi_zone as select LocationID zone_key,LocationID location_id,Borough borough,Zone zone_name,service_zone,LocationID<=263 has_geometry
 from read_csv('{R}/data/reference/taxi_zone_lookup.csv',nullstr='',all_varchar=false) union all select -1,-1,'Unknown','Unknown Zone','N/A',false""")
print(q("select borough,count(*) from dds.dim_taxi_zone group by 1 order by 2 desc").fetchall())
log('dims')
q('drop table if exists dds.fact_yellow_taxi_trip')
first=True
for y in (2022,2023):
  for m in range(1,13):
    f=f'{a.parquet}/yellow_tripdata_{y}-{m:02d}.parquet'
    dk=lambda x:f"case when {x} is null or {x}::date<date '2021-01-01' or {x}::date>date '2024-12-31' then -1 else year({x})*10000+month({x})*100+day({x}) end::int"
    tk=lambda x:f"coalesce(hour({x})*60+minute({x}),-1)::int"
    A,B='tpep_pickup_datetime','tpep_dropoff_datetime'
    sel=f"""select 1::tinyint trip_record_key,'{y}-{m:02d}' source_file_month,{dk(A)} pickup_date_key,{dk(B)} dropoff_date_key,{tk(A)} pickup_time_key,{tk(B)} dropoff_time_key,
     case when PULocationID between 1 and 265 then PULocationID else -1 end::int pickup_zone_key, case when DOLocationID between 1 and 265 then DOLocationID else -1 end::int dropoff_zone_key,
     case when VendorID in (1,2,5,6) then VendorID else -1 end::int vendor_key, case when RatecodeID in (1,2,3,4,5,6,99) then RatecodeID else -1 end::int rate_code_key,
     case when payment_type between 0 and 6 then payment_type else -1 end::int payment_type_key,
     case when passenger_count is null or passenger_count<=0 then -1 when passenger_count=1 then 1 when passenger_count<=4 then 2 else 3 end::int passenger_group_key,
     case when trip_distance is null or trip_distance<0 then -1 when trip_distance<=1 then 1 when trip_distance<=3 then 2 when trip_distance<=5 then 3 when trip_distance<=10 then 4 else 5 end::int distance_range_key,
     passenger_count::int passenger_count, trip_distance::decimal(12,2) trip_distance, round((epoch({B})-epoch({A}))/60.0,2)::decimal(12,2) duration_minutes,
     fare_amount::decimal(18,4) fare_amount,extra::decimal(18,4) extra,mta_tax::decimal(18,4) mta_tax,tip_amount::decimal(18,4) tip_amount,tolls_amount::decimal(18,4) tolls_amount,
     improvement_surcharge::decimal(18,4) improvement_surcharge,congestion_surcharge::decimal(18,4) congestion_surcharge,airport_fee::decimal(18,4) airport_fee,total_amount::decimal(18,4) total_amount,
     coalesce({A}>=timestamp '2022-01-01' and {A}<timestamp '2024-01-01',false) is_in_study_period,
     (epoch({B})-epoch({A}))>0 and (epoch({B})-epoch({A}))<=86400 is_valid_duration,
     coalesce(payment_type=1 and fare_amount>0,false) is_valid_for_tip_ratio,
     coalesce((epoch({B})-epoch({A}))>=60 and trip_distance>0.1 and trip_distance/nullif((epoch({B})-epoch({A}))/3600.0,0) between 1 and 80,false) is_valid_for_speed
     from read_parquet('{f}')"""
    q(('create table dds.fact_yellow_taxi_trip as ' if first else 'insert into dds.fact_yellow_taxi_trip ')+sel); first=False
  log(y)
print(q("select count(*),count(*) filter(where is_in_study_period) from dds.fact_yellow_taxi_trip").fetchall())
for g in ['agg_trips_daily_core','agg_mobility_hourly','agg_route_monthly']:
    q(f'create or replace table dds.{g} as '+dbt(g)); log(g,q(f'select count(*) from dds.{g}').fetchone())
c.close(); log('done')
