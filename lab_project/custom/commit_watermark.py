from pathlib import Path
import psycopg2
from mage_ai.settings.repo import get_repo_path
from mage_ai.io.config import ConfigFileLoader
if 'custom' not in globals():
    from mage_ai.data_preparation.decorators import custom


def _find_io_config_path() -> Path:
    candidates = [
        Path(get_repo_path()) / 'io_config.yaml',
        Path('/home/src/io_config.yaml'),
        Path('/home/src/lab_project/io_config.yaml'),
        Path('io_config.yaml'),
        Path('lab_project/io_config.yaml'),
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(
        f"Không tìm thấy io_config.yaml trong các vị trí: {[str(c) for c in candidates]}"
    )


@custom
def commit_watermark(payload, *args, **kwargs):
    """
    Cập nhật watermark và ghi nhật ký tiến trình (Batch Log) ở bước cuối cùng của pipeline,
    chỉ chạy sau khi cả load_stage và run_dbt_transforms (clean_view + dds + dbt test) đều thành công:
    - FULL LOAD: LSET cập nhật lên mốc kết thúc '2023-12-01 00:00:00', log ghi nhận 'FULL'.
    - INCREMENTAL LOAD: LSET cập nhật theo CET của batch vừa nạp, log ghi nhận 'INCREMENTAL'.
    """
    if isinstance(payload, dict) and 'cet' not in payload and isinstance(payload.get('watermark_payload'), dict):
        payload = payload['watermark_payload']

    load_mode = str(payload.get('load_mode') or 'incremental')
    cet = payload['cet']
    rows_read = int(payload.get('rows_read') or 0)
    rows_inserted = int(payload.get('rows_inserted') or 0)
    file_name = str(payload.get('file_name') or 'parquet_batch')[:255]
    batch_month = str(payload.get('batch_month') or '2022-01')[:7]

    config_path = _find_io_config_path()
    config = ConfigFileLoader(str(config_path), 'default').config

    conn = psycopg2.connect(
        dbname=config.get('POSTGRES_DBNAME'),
        user=config.get('POSTGRES_USER'),
        password=config.get('POSTGRES_PASSWORD'),
        host=config.get('POSTGRES_HOST'),
        port=config.get('POSTGRES_PORT'),
    )
    cursor = conn.cursor()

    try:
        # 1. Cập nhật control.etl_watermark
        cursor.execute("""
            UPDATE control.etl_watermark
            SET lset = %s,
                cet = %s,
                last_status = 'SUCCESS',
                updated_at = CURRENT_TIMESTAMP
            WHERE pipeline_name = 'yellow_taxi_ingestion';
        """, (cet, cet))

        # 2. Ghi nhật ký vào control.etl_batch_log
        cursor.execute("""
            INSERT INTO control.etl_batch_log (
                pipeline_name, file_name, source_file_month, load_type,
                rows_read, rows_inserted, status, completed_at
            )
            VALUES (
                'yellow_taxi_ingestion', %s, %s, %s,
                %s, %s, 'SUCCESS', CURRENT_TIMESTAMP
            );
        """, (file_name, batch_month, load_mode.upper(), rows_read, rows_inserted))

        conn.commit()
        print(f"[✓] Commit Watermark thành công! LSET mới = {cet} | Ghi log mẻ nạp {load_mode.upper()}.")
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

    return {
        'status': 'SUCCESS',
        'load_mode': load_mode,
        'committed_watermark': cet,
        'rows_inserted': rows_inserted,
    }
