"""So q_c3, q_c4, q_c5 trên Fact với công thức measure tính trên bảng agg."""
import argparse,pathlib
ap=argparse.ArgumentParser()
ap.add_argument('--db',required=True,help='tệp DuckDB tạm, đặt ngoài repo')
a=ap.parse_args()
R=pathlib.Path(__file__).resolve().parents[3]
import duckdb,glob,csv
c=duckdb.connect(a.db); c.execute("attach ':memory:' as t")
sql=lambda k:open(glob.glob(f'{R}/tests/business_queries/q_{k}_*.sql')[0]).read().rstrip().rstrip(';')
for k in('c3','c4','c5'): c.execute(f'create table t.{k} as '+sql(k))
def one(s): return c.execute(s).fetchall()
# DAX equivalents on aggregates
c.execute("""create table t.d3 as with a as (select z.borough,d.year y,d.month m,p.payment_description p,sum(trip_count) n,sum(total_amount_sum) r from dds.agg_trips_daily_core a
 join dds.dim_taxi_zone z on z.zone_key=pickup_zone_key join dds.dim_date d on d.date_key=pickup_date_key join dds.dim_payment_type p using(payment_type_key) group by all)
 select *,round(100.0*n/sum(n) over(partition by borough,y,m),2) s from a""")
print('C3 rows',one('select count(*) from t.c3'),one('select count(*) from t.d3'),'mismatch',one("""select count(*) from t.c3 c full join t.d3 d on c.pickup_borough=d.borough and trip_year=y and trip_month=m and payment_method=p
 where n is null or trip_count is null or n<>trip_count or abs(s-payment_trip_share_pct)>0.0001 or abs(r-total_revenue)>0.01"""),one('select sum(trip_count),sum(total_revenue) from t.c3'))
c.execute("""create table t.d4 as select d.year y,d.month m,d.day_of_week w,t.time_of_day_bucket b,t.hour_24 h,sum(pickup_trips) p,sum(dropoff_trips) q from dds.agg_mobility_hourly a
 join dds.dim_date d using(date_key) join dds.dim_time t on t.time_key=hour_time_key group by all""")
print('C4 rows',one('select count(*) from t.c4'),one('select count(*) from t.d4'),'mismatch',one("""select count(*) from t.c4 c full join t.d4 d on trip_year=y and trip_month=m and day_of_week=w and trip_hour=h
 where p is null or pickup_trip_count is null or p<>pickup_trip_count or q<>dropoff_trip_count or daypart_bucket<>b or net_pickup_surplus<>p-q"""),one('select sum(pickup_trip_count),sum(dropoff_trip_count) from t.c4'))
c.execute("""create table t.d5 as select passenger_group_name g,rate_description r,distance_range_name k,sum(trip_count) n,sum(passenger_sum) px,round(sum(trip_distance_sum)::double/sum(trip_count),2) dist,sum(total_amount_sum) rev,round(sum(total_amount_sum)::double/sum(trip_count),2) rpt
 from dds.agg_trips_daily_core join dds.dim_passenger_group using(passenger_group_key) join dds.dim_rate_code using(rate_code_key) join dds.dim_distance_range using(distance_range_key) group by all""")
print('C5 rows',one('select count(*) from t.c5'),one('select count(*) from t.d5'),'mismatch',one("""select count(*) from t.c5 c full join t.d5 d on passenger_group=g and rate_code_description=r and distance_range=k
 where n is null or trip_count is null or n<>trip_count or coalesce(total_reported_passengers,0)<>px or abs(dist-avg_distance_miles)>0.0101 or abs(rev-total_revenue)>0.01 or abs(rpt-avg_revenue_per_trip)>0.0101"""),one('select sum(trip_count),sum(total_reported_passengers),sum(total_revenue) from t.c5'))

def show(t,s):
    print('\n##',t); 
    for r in one(s): print('  ',*[x if not isinstance(x,float) else round(x,3) for x in r],sep=' | ')
A="dds.agg_trips_daily_core join dds.dim_date d on d.date_key=pickup_date_key join dds.dim_taxi_zone z on z.zone_key=pickup_zone_key join dds.dim_payment_type p using(payment_type_key) join dds.dim_passenger_group g using(passenger_group_key) join dds.dim_rate_code r using(rate_code_key) join dds.dim_distance_range k using(distance_range_key)"
show('KPI all/yr',f"select coalesce(year::text,'all'),sum(trip_count),round(100.0*sum(trip_count) filter(payment_type_key=1)/sum(trip_count),2),round(100.0*sum(trip_count) filter(payment_type_key=2)/sum(trip_count),2),round(100.0*sum(trip_count) filter(payment_type_key=0)/sum(trip_count),2),round(sum(passenger_sum)::double/sum(reported_passenger_trips),2),round(sum(total_amount_sum)::double/sum(trip_count),2) from {A} group by rollup(year) order by 1")
