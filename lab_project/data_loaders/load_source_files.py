from pathlib import Path

import pandas as pd

if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader


MONTHS_2022_2023 = [
    f"{year}-{month:02d}"
    for year in (2022, 2023)
    for month in range(1, 13)
]


def _source_path(month):
    name = f"yellow_tripdata_{month}.parquet"
    for root in (Path('/home/src/dataset/trip_data'), Path('dataset/trip_data')):
        if (root / name).is_file():
            return root / name
    raise FileNotFoundError(f"Thiếu tệp nguồn {name}.")


@data_loader
def load_source_files(window_data, *args, **kwargs):
    """Dùng cùng cửa sổ với filter_incremental, kể cả khi chỉ định batch_month."""
    load_mode = window_data['load_mode']
    months = window_data['target_months']
    if load_mode == 'full':
        if months != MONTHS_2022_2023:
            raise ValueError('Full load yêu cầu đủ 24 tháng từ 2022-01 đến 2023-12.')
    elif load_mode == 'incremental':
        if not months:
            # Khi chạy riêng block, không để dữ liệu rỗng đi vào filter_incremental.
            return {'status': 'SKIPPED', 'months': [], 'rows_read': 0, 'load_mode': load_mode}
        if len(months) != 1 or months[0] not in MONTHS_2022_2023:
            raise ValueError(f"Batch tháng không hợp lệ: {months}")
        lset_month = window_data['lset'][:7]
        next_month = next((m for m in MONTHS_2022_2023 if m > lset_month), None)
        if months[0] > lset_month and months[0] != next_month:
            raise ValueError(f"Không thể bỏ qua tháng {next_month} để nạp {months[0]}.")
    else:
        raise ValueError(f"Chế độ nạp không hợp lệ: {load_mode}")

    # Kiểm tra toàn bộ đường dẫn trước khi đọc tệp đầu tiên hoặc TRUNCATE Stage.
    paths = [_source_path(month) for month in months]
    dfs = []
    for month, file_path in zip(months, paths):
        print(f"[*] Đọc file: {file_path.name}")
        df = pd.read_parquet(file_path, engine='pyarrow')
        if df.empty:
            raise ValueError(f"Tệp nguồn rỗng: {file_path.name}")
        df['source_file_month'] = month
        df['source_row_number'] = range(1, len(df) + 1)
        dfs.append(df)

    combined_df = pd.concat(dfs, ignore_index=True) if len(dfs) > 1 else dfs[0]
    return {
        'df': combined_df,
        'rows_read': len(combined_df),
        'months': months,
        'load_mode': load_mode,
        'file_name': paths[0].name if len(paths) == 1 else 'all_24_months.parquet',
    }
