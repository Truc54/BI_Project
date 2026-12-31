import json
import os
from pathlib import Path
import shutil
import subprocess
import psycopg2

try:
    from mage_ai.settings.repo import get_repo_path
except ImportError:
    def get_repo_path():
        return os.getcwd()

try:
    from mage_ai.io.config import ConfigFileLoader
except ImportError:
    ConfigFileLoader = None

if 'custom' not in globals():
    try:
        from mage_ai.data_preparation.decorators import custom
    except ImportError:
        def custom(f):
            return f

if 'test' not in globals():
    try:
        from mage_ai.data_preparation.decorators import test
    except ImportError:
        def test(f):
            return f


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


def log_dbt_failure(payload: dict, error_message: str) -> None:
    """
    Ghi nhận trạng thái FAILED vào control.etl_batch_log và cập nhật
    control.etl_watermark.last_status = 'FAILED' (giữ nguyên mốc lset cũ không đổi).
    """
    if ConfigFileLoader is None:
        print("[!] Không thể import ConfigFileLoader để ghi log FAILED vào PostgreSQL.")
        return

    load_mode = str(payload.get('load_mode') or 'incremental').upper()
    batch_month = str(payload.get('batch_month') or 'UNKNOWN')[:7]
    file_name = str(payload.get('file_name') or 'dbt_transform')[:255]
    rows_read = int(payload.get('rows_read') or 0)
    rows_inserted = int(payload.get('rows_inserted') or 0)
    truncated_error = str(error_message)[:2000]

    conn = None
    cursor = None
    try:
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

        # 1. Cập nhật last_status = 'FAILED', tuyệt đối giữ nguyên lset cũ
        cursor.execute("""
            UPDATE control.etl_watermark
            SET last_status = 'FAILED',
                updated_at = CURRENT_TIMESTAMP
            WHERE pipeline_name = 'yellow_taxi_ingestion';
        """)

        # 2. Ghi 1 dòng FAILED kèm tóm tắt lỗi vào control.etl_batch_log
        cursor.execute("""
            INSERT INTO control.etl_batch_log (
                pipeline_name, file_name, source_file_month, load_type,
                rows_read, rows_inserted, status, error_message, completed_at
            )
            VALUES (
                'yellow_taxi_ingestion', %s, %s, %s,
                %s, %s, 'FAILED', %s, CURRENT_TIMESTAMP
            );
        """, (file_name, batch_month, load_mode, rows_read, rows_inserted, truncated_error))

        conn.commit()
        print(
            f"[!] Đã ghi log FAILED vào control.etl_batch_log (tháng={batch_month}) "
            f"và giữ nguyên mốc LSET trong control.etl_watermark."
        )
    except Exception as log_err:
        if conn is not None:
            conn.rollback()
        print(f"[!] Cảnh báo: Không thể ghi log FAILED vào PostgreSQL: {log_err}")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def find_dbt_project_dir() -> Path:
    """
    Xác định đường dẫn thư mục dbt project:
    - Trong Mage Docker container: /home/src/dbt
    - Khi chạy trên host hoặc repo path: ../dbt
    """
    candidates = [
        Path('/home/src/dbt'),
        Path('dbt'),
        Path(get_repo_path()).parent / 'dbt',
        Path(get_repo_path()) / 'dbt',
    ]
    if '__file__' in globals():
        candidates.append(Path(__file__).resolve().parent.parent.parent / 'dbt')

    for p in candidates:
        if p.exists() and (p / 'dbt_project.yml').exists():
            return p.resolve()
    
    raise FileNotFoundError(
        f"Không tìm thấy dbt_project.yml trong các thư mục kiểm tra: {[str(c) for c in candidates]}"
    )


def execute_dbt_command(command: list[str], cwd: Path) -> None:
    """
    Thực thi lệnh dbt với output streaming thời gian thực ra stdout/Mage logger.
    Ném ngoại lệ RuntimeError nếu mã thoát khác 0.
    """
    cmd_str = ' '.join(command)
    print(f"\n==================================================")
    print(f"[dbt] Đang thực thi: {cmd_str}")
    print(f"[dbt] Working Directory: {cwd}")
    print(f"==================================================\n", flush=True)

    env = os.environ.copy()
    # Đảm bảo mã hóa UTF-8 cho dbt
    env['PYTHONIOENCODING'] = 'utf-8'

    process = subprocess.Popen(
        command,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True,
        env=env,
    )

    output_lines = []
    if process.stdout:
        for line in iter(process.stdout.readline, ''):
            print(line, end='', flush=True)
            output_lines.append(line)
        process.stdout.close()

    exit_code = process.wait()
    if exit_code != 0:
        error_detail = ''.join(output_lines[-20:])  # 20 dòng cuối cùng
        raise RuntimeError(
            f"Lệnh dbt thất bại với exit code {exit_code}!\n"
            f"Chi tiết lỗi gần nhất:\n{error_detail}"
        )


@custom
def run_dbt_transforms(*args, **kwargs):
    """
    Kích hoạt dbt biến đổi dữ liệu sau khi load_stage thành công và trước commit_watermark:
    1. Chạy dbt run: biên dịch và thực thi Staging (clean_view) và Marts (dds: 8 Dim + Fact + 3 agg_*).
       Tự động truyền --full-refresh khi payload.get('load_mode') == 'full'.
    2. Chạy dbt test: kiểm thử toàn bộ ràng buộc schema và business logic.
    3. Nếu thất bại: ghi log FAILED vào control.etl_batch_log và đặt last_status = 'FAILED'
       (giữ nguyên LSET cũ), sau đó raise RuntimeError để dừng pipeline trước commit_watermark.
    4. Nếu thành công: trả về nguyên vẹn payload metadata cho commit_watermark.
    """
    raw_payload = args[0] if len(args) > 0 else kwargs.get('payload', {})
    payload = dict(raw_payload) if isinstance(raw_payload, dict) else {}
    print(f"[✓] Nhận tín hiệu từ load_stage: {payload}")

    try:
        dbt_dir = find_dbt_project_dir()
        dbt_bin = shutil.which('dbt') or 'dbt'
        load_mode = payload['load_mode']
        if load_mode not in ('incremental', 'full') or not payload.get('rows_inserted'):
            raise ValueError('Không có batch Stage hợp lệ để chạy dbt.')

        # Watermark đại diện cho toàn bộ pipeline, không cho phép bỏ qua một phần.
        if kwargs.get('dbt_select') or kwargs.get('dbt_run_tests', True) is not True:
            print('[dbt] Luôn chạy toàn bộ model và test trước khi cập nhật watermark.')
        options = ['--project-dir', str(dbt_dir), '--profiles-dir', str(dbt_dir)]
        if kwargs.get('dbt_threads'):
            options.extend(['--threads', str(kwargs['dbt_threads'])])
        run_cmd = [dbt_bin, 'run', *options]
        if load_mode == 'full' or kwargs.get('dbt_full_refresh') is True:
            run_cmd.append('--full-refresh')
        if load_mode == 'incremental':
            run_cmd.extend(['--vars', json.dumps({'ingestion_month': payload['batch_month']})])
        execute_dbt_command(run_cmd, dbt_dir)

        test_cmd = [dbt_bin, 'test', *options]
        # Nghiệm thu cả khi chạy lại tháng cũ trên kho đã hoàn tất.
        if (load_mode == 'full' or payload['batch_month'] == '2023-12'
                or str(payload.get('lset', ''))[:7] == '2023-12'):
            test_cmd.extend(['--vars', json.dumps({'phase3_acceptance': True})])
        execute_dbt_command(test_cmd, dbt_dir)
    except Exception as exc:
        log_dbt_failure(payload, str(exc))
        raise

    print("\n[✓] Toàn bộ quá trình dbt transform & test đã hoàn thành thành công!")

    # Truyền nguyên vẹn payload metadata sang commit_watermark
    result_payload = {
        **payload,
        'status': 'SUCCESS',
        'dbt_status': 'SUCCESS',
        'dbt_test_status': 'SUCCESS',
        'dbt_project': str(dbt_dir),
    }
    return result_payload


@test
def test_output(output, *args) -> None:
    """
    Kiểm thử đầu ra của block run_dbt_transforms
    """
    assert output is not None, 'Kết quả đầu ra của block dbt không được để trống'
    assert output.get('status') == 'SUCCESS', 'Tiến trình dbt không trả về trạng thái SUCCESS'
