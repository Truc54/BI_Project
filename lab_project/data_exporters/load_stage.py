from io import StringIO
from os import path
import psycopg2
from mage_ai.settings.repo import get_repo_path
from mage_ai.io.config import ConfigFileLoader
if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter

@data_exporter
def load_stage(payload, *args, **kwargs):
    """
    Nạp dữ liệu vào stage.raw_yellow_tripdata:
    - FULL LOAD: TRUNCATE bảng trước khi nạp toàn bộ.
    - INCREMENTAL LOAD: Xóa batch cũ tương ứng và nạp thêm batch mới (Idempotent Append).
    """
    df = payload['df']
    load_mode = payload.get('load_mode', 'incremental')
    target_months = payload.get('target_months', [])

    if df.empty:
        print("[!] DataFrame rỗng, không có dữ liệu để ghi CSDL.")
        return payload

    config_path = path.join(get_repo_path(), 'io_config.yaml')
    config = ConfigFileLoader(config_path, 'default').config

    conn = psycopg2.connect(
        dbname=config.get('POSTGRES_DBNAME'),
        user=config.get('POSTGRES_USER'),
        password=config.get('POSTGRES_PASSWORD'),
        host=config.get('POSTGRES_HOST'),
        port=config.get('POSTGRES_PORT'),
    )
    cursor = conn.cursor()

    try:
        if load_mode == 'full':
            print("[*] [FULL LOAD] Đang TRUNCATE TABLE stage.raw_yellow_tripdata để làm mới hoàn toàn...")
            cursor.execute("TRUNCATE TABLE stage.raw_yellow_tripdata;")
        else:
            # Incremental: Xóa các tháng có trong đợt nạp này để tránh trùng dòng khi chạy lại
            months_to_clear = list(df['source_file_month'].unique())
            cursor.execute("DELETE FROM stage.raw_yellow_tripdata WHERE source_file_month = ANY(%s);", (months_to_clear,))
            print(f"[*] [INCREMENTAL LOAD] Đã dọn dẹp các tháng cũ (nếu có): {months_to_clear}")

        # Streaming copy theo từng batch 250,000 dòng để tối ưu bộ nhớ RAM
        cols = list(df.columns)
        copy_sql = f"""
            COPY stage.raw_yellow_tripdata ({', '.join(cols)})
            FROM STDIN WITH (FORMAT text, NULL '\\N');
        """
        chunk_size = 250_000
        for i in range(0, len(df), chunk_size):
            chunk = df.iloc[i:i + chunk_size]
            buffer = StringIO()
            chunk.to_csv(buffer, index=False, header=False, sep='\t', na_rep='\\N')
            buffer.seek(0)
            cursor.copy_expert(copy_sql, buffer)
            buffer.close()

        conn.commit()

        print(f"[✓] Đã nạp thành công {len(df):,} dòng vào stage.raw_yellow_tripdata (Chế độ: {load_mode.upper()}).")

        # Giải phóng DataFrame khỏi payload để tránh đầy RAM cho các block downstream
        del payload['df']
        import gc
        gc.collect()
    except Exception as e:
        conn.rollback()
        error_msg = str(e)[:2000]
        file_name = str(payload.get('file_name') or 'yellow_tripdata.parquet')[:255]
        batch_month = str(
            payload.get('batch_month')
            or (target_months[0] if target_months else 'UNKNOWN')
        )[:7]
        rows_read = int(payload.get('rows_read', len(df)))
        load_type = str(load_mode).upper()[:20]
        try:
            cursor.execute("""
                UPDATE control.etl_watermark
                SET last_status = 'FAILED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE pipeline_name = 'yellow_taxi_ingestion';
            """)
            cursor.execute("""
                INSERT INTO control.etl_batch_log (
                    pipeline_name, file_name, source_file_month, load_type,
                    rows_read, rows_inserted, status, error_message, completed_at
                )
                VALUES (
                    'yellow_taxi_ingestion', %s, %s, %s,
                    %s, 0, 'FAILED', %s, CURRENT_TIMESTAMP
                );
            """, (file_name, batch_month, load_type, rows_read, error_msg))
            conn.commit()
            print(f"[!] Đã rollback stage và ghi log FAILED vào control.etl_batch_log cho batch {batch_month}.")
        except Exception as log_err:
            if not conn.closed:
                conn.rollback()
            print(f"[!] Không thể ghi log FAILED vào CSDL: {log_err}")
        raise e
    finally:
        cursor.close()
        conn.close()

    return payload
