from datetime import datetime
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
    - INCREMENTAL LOAD: Chỉ tiến một tháng. Nạp lại tháng cũ giữ nguyên mốc đã đạt.
    """
    if isinstance(payload, dict) and 'cet' not in payload and isinstance(payload.get('watermark_payload'), dict):
        payload = payload['watermark_payload']

    if payload.get('dbt_status') != 'SUCCESS' or payload.get('dbt_test_status') != 'SUCCESS':
        raise ValueError('Chưa xác nhận dbt run và dbt test thành công.')
    load_mode = payload['load_mode']
    cet = datetime.fromisoformat(str(payload['cet']))
    rows_read = int(payload.get('rows_read') or 0)
    rows_inserted = int(payload.get('rows_inserted') or 0)
    file_name = str(payload.get('file_name') or 'parquet_batch')[:255]
    if rows_inserted <= 0 or rows_read != rows_inserted:
        raise ValueError('Số dòng Stage không khớp dữ liệu nguồn.')
    if load_mode not in ('full', 'incremental'):
        raise ValueError(f'Chế độ nạp không hợp lệ: {load_mode}')
    batch_month = '2023-12' if load_mode == 'full' else payload['batch_month']
    if not ('2022-01' <= batch_month <= '2023-12') or cet != datetime.strptime(batch_month, '%Y-%m'):
        raise ValueError('CET không khớp tháng của batch.')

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
        # Đọc lại trong cùng giao dịch để hai lần chạy không ghi đè mốc của nhau.
        cursor.execute("""
            SELECT lset FROM control.etl_watermark
            WHERE pipeline_name = 'yellow_taxi_ingestion'
            FOR UPDATE;
        """)
        row = cursor.fetchone()
        if not row:
            raise RuntimeError('Thiếu watermark yellow_taxi_ingestion.')
        current = row[0]
        if load_mode == 'incremental' and cet > current:
            if current == datetime(1900, 1, 1):
                expected = datetime(2022, 1, 1)
            else:
                expected = datetime(current.year + current.month // 12, current.month % 12 + 1, 1)
            if cet != expected:
                raise ValueError(f'Không được bỏ qua tháng {expected:%Y-%m}.')
        watermark = max(current, cet)
        cursor.execute("""
            UPDATE control.etl_watermark
            SET lset = %s,
                cet = %s,
                last_status = 'SUCCESS',
                updated_at = CURRENT_TIMESTAMP
            WHERE pipeline_name = 'yellow_taxi_ingestion';
        """, (watermark, watermark))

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
        print(f"[✓] Commit Watermark thành công! LSET = {watermark} | Ghi log mẻ nạp {load_mode.upper()}.")
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    return {
        'status': 'SUCCESS',
        'load_mode': load_mode,
        'committed_watermark': str(watermark),
        'rows_inserted': rows_inserted,
    }
