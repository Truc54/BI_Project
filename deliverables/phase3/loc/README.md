# Đối soát Trang 3 (C3, C4, C5)

## Cách chạy
Cần Python với gói `duckdb` và 24 tệp Parquet của TLC. Không cần PostgreSQL.

```
python deliverables/phase3/loc/dung_kho_duckdb.py --parquet <thư mục parquet> --db <tệp tạm>.duckdb
python deliverables/phase3/loc/doi_chieu_trang3.py --db <tệp tạm>.duckdb
```

## Kết quả ngày 29/12/2026
| Mã | Số dòng so sánh | Số dòng lệch |
|---|---|---|
| C3 | 959 | 0 |
| C4 | 4.051 | 0 |
| C5 | 129 | 0 |

Phép so này kiểm tra SQL trên Fact với công thức measure viết lại bằng SQL trên bảng agg. Nó **không** đọc tệp Power BI, nên sau khi Refresh vẫn phải so thẻ KPI với bảng dưới.

Ngày 31/12/2026 đã Refresh đủ 24 tháng: cột "Tất cả" khớp với sáu thẻ KPI trên Trang 3.

## Giá trị đúng của thẻ KPI Trang 3
| Thẻ | Tất cả | 2022 | 2023 |
|---|---|---|---|
| Tổng số chuyến | 77.965.701 | 39.655.573 | 38.310.128 |
| Tỷ trọng Credit card | 76,88% | 75,87% | 77,93% |
| Tỷ trọng Cash | 18,17% | 19,58% | 16,72% |
| Tỷ trọng Code 0 | 3,43% | 3,45% | 3,42% |
| Số khách mỗi chuyến | 1,41 | 1,43 | 1,39 |
| Doanh thu mỗi chuyến (USD) | 25,01 | 21,67 | 28,46 |
