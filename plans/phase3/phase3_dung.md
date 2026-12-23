# Kế hoạch Phân công Phase 3: Dương Viết Dũng (`23120241`)

## 1. Trách nhiệm chính
1. **Sửa dứt điểm tồn đọng phần Tích hợp Mage–dbt & Reference Dimensions (từ Phase 1 & Phase 2):** Đảo thứ tự DAG để `commit_watermark` chỉ chạy sau khi `run_dbt_transforms` thành công; bổ sung ghi log `FAILED` khi dbt lỗi; sửa lỗi bỏ qua tham số `batch_month` trong `load_source_files.py`; cập nhật tài liệu các chiều tham chiếu.
2. **Vận hành Nạp Hoàn tất 24 Tháng Dữ liệu (`2022-01` → `2023-12`) vào Kho DDS & Lớp Aggregate:** Chạy nạp đầy đủ bộ dữ liệu 24 tháng qua pipeline đã sửa, cập nhật bảng Fact, 8 Indexes và 3 bảng `dds.agg_*` phục vụ lần Refresh cuối của Power BI.
3. **Xây dựng Dashboard Trang 1 — Overview (`C1, C8, E4`) & Viết báo cáo phần tương ứng:** Trực quan hóa và phân tích Tổng quan sản lượng chuyến/hành khách, Phân rã 8 cấu phần tổng doanh thu và Tăng trưởng định kỳ MoM/YoY.

---

## 2. Đầu vào (Inputs)
* Đề bài gốc: [cq_BI_PROJECT_LAB_2627.pdf](../../cq_BI_PROJECT_LAB_2627.pdf) và kế hoạch tổng quan [phase3_overview.md](phase3_overview.md).
* Các tệp pipeline Mage AI đã tích hợp ở Phase 2: [`lab_project/pipelines/yellow_taxi_ingestion/metadata.yaml`](../../lab_project/pipelines/yellow_taxi_ingestion/metadata.yaml), [`lab_project/custom/run_dbt_transforms.py`](../../lab_project/custom/run_dbt_transforms.py), [`lab_project/custom/commit_watermark.py`](../../lab_project/custom/commit_watermark.py), [`lab_project/data_loaders/load_source_files.py`](../../lab_project/data_loaders/load_source_files.py).
* 24 tệp Parquet nguồn (`2022-01` → `2023-12`) và các model `dbt/models/marts/`.
* File mẫu `YellowTaxi_Base_Model.pbix` do Trực khởi tạo và Wireframe chung do Phúc thiết kế.

---

## 3. Các đầu việc chi tiết (Tasks)

### A. Sửa Tồn đọng Phần Dũng Phụ trách (Phase 1 & Phase 2)
1. **Đảo Thứ tự `commit_watermark` Xuống Cuối Pipeline Mage AI:**
   * Hiện tại thứ tự đang là `load_stage → commit_watermark → run_dbt_transforms`, nên nếu `dbt run` hoặc `dbt test` thất bại thì `control.etl_watermark` đã lỡ ghi `SUCCESS` và tăng `LSET` sớm.
   * **Cần sửa trong [`metadata.yaml`](../../lab_project/pipelines/yellow_taxi_ingestion/metadata.yaml) & 2 block custom:**
     * Đổi luồng phụ thuộc thành: **`load_stage → run_dbt_transforms → commit_watermark`**.
     * Truyền nguyên vẹn `payload` metadata (`cet`, `batch_month`, `file_name`, `load_mode`, `rows_read`, `rows_inserted`) từ `load_stage` đi xuyên qua `run_dbt_transforms` sang `commit_watermark` để `commit_watermark` chỉ cập nhật `LSET = CET` sau khi cả `stage`, `clean_view` và `dds` (Fact + 8 Dim + 3 `agg_*`) đều thành công.
     * Bổ sung tùy chọn truyền `--full-refresh` cho `dbt run` trong `run_dbt_transforms.py` khi `payload.get('load_mode') == 'full'`.
2. **Ghi Nhật ký Lỗi `FAILED` trong [`run_dbt_transforms.py`](../../lab_project/custom/run_dbt_transforms.py):**
   * Khi `dbt run` hoặc `dbt test` trả về `exit_code != 0`, trước khi `raise RuntimeError`, mở kết nối PostgreSQL ghi 1 dòng `status = 'FAILED'` (kèm tóm tắt lỗi `error_message`) vào `control.etl_batch_log` và cập nhật `control.etl_watermark.last_status = 'FAILED'` (giữ nguyên `lset` cũ không đổi!).
3. **Sửa Lỗi Bỏ qua `batch_month` trong [`load_source_files.py`](../../lab_project/data_loaders/load_source_files.py):**
   * Ở nhánh `incremental`, kiểm tra `if batch_month:` trước — nếu người dùng chỉ định `batch_month` (ví dụ `'2022-03'`) thì đọc đúng tệp của `batch_month` đó (đồng bộ 100% với `get_extraction_window.py`); chỉ khi `batch_month` là `None` mới tự truy vấn `LSET` từ DB để lấy tháng kế tiếp.
4. **Đồng bộ Phần Báo cáo Reference Dimensions:**
   * Cập nhật mô tả `DimPaymentType` (giữ mã `0`, đã lược bỏ cột `AllowsElectronicTip`), `DimVendor` (giữ mã `1, 2, 5, 6`), `DimRateCode` (mã `99`), `DimTaxiZone` (`264, 265, -1`) khớp tuyệt đối với code `dbt/models/marts/`.

---

### B. Nạp Hoàn tất 24 Tháng Dữ liệu (`2022-01` → `2023-12`) & Cập nhật Lớp `dds.agg_*`
1. Kiểm tra ổ đĩa máy chạy có tối thiểu `50 GB` trống (hoặc dùng cơ chế dọn tạm các tháng cũ ở `stage` sau khi đã đẩy sang `dds.fact_yellow_taxi_trip` để tiết kiệm ~17 GB dung lượng).
2. Nạp tiếp 19 tháng còn lại (`2022-06` → `2023-12`), chạy `dbt run --select marts`, thực thi `sql/02_dds_indexes.sql` và chạy `dbt test` xác nhận toàn bộ 24 tháng (`77.966.324` dòng gốc) khớp 100% với 3 bảng `agg_trips_daily_core`, `agg_mobility_hourly`, `agg_route_monthly`.
3. Cung cấp kết nối DB (hoặc dump 11 bảng gọn nhẹ `8 dim_* + 3 agg_*`) để Trực bấm **Refresh** cập nhật file Power BI tổng lên đủ 24 tháng.

---

### C. Xây dựng Dashboard Trang 1 (Overview): Tổng quan Tài chính & Tăng trưởng (`C1, C8, E4`)
Làm việc độc lập trên tab **`1. Overview & Growth`** của bản sao `YellowTaxi_Base_Model.pbix` (sử dụng `agg_trips_daily_core` + `dim_date` + `dim_taxi_zone`):
1. **Thanh KPI Tổng hợp & Slicer Mở đầu Dashboard:**
   * KPI Cards nổi bật: `[Total Trips]`, `[Reported Passengers]`, `[Avg Passengers per Trip]`, `[Total Revenue]`, `[Revenue per Trip]`, `[Revenue YoY %]`.
   * Slicers chung: `dim_date[year]`, `dim_date[month_name]`, `dim_taxi_zone[borough]`.
2. **Visual cho Yêu cầu `C1` (Thống kê số lượng chuyến & hành khách theo Ngày → Tháng → Năm):**
   * Biểu đồ kết hợp (Line and Clustered Column Chart) với trục X là `Calendar Hierarchy` (bật tính năng **Drill-down / Roll-up** đầy đủ giữa Năm ↔ Quý ↔ Tháng ↔ Ngày), trục cột là `[Total Trips]`, trục đường là `[Reported Passengers]` (kèm tooltip `[Avg Passengers per Trip]`).
3. **Visual cho Yêu cầu `C8` (Tổng doanh thu & Phân rã chi tiết 8 cấu phần):**
   * Biểu đồ Stacked Column / Waterfall hoặc bảng Matrix theo Năm–Tháng trình bày `[Total Revenue]` và cơ cấu đóng góp của 8 cấu phần (`[Base Fare]`, `[Recorded Tips]`, `[Congestion Surcharge]`, `[Tolls Amount]`, `[Airport Fee]`, `[Improvement Surcharge]`, `[Extra Surcharge]`, `[MTA Tax]`), kèm ghi chú giải thích đặc thù chồng lấp `extra` ở Vendor 1 (OD-02).
4. **Visual cho Yêu cầu `E4` (So sánh Doanh thu & Số chuyến cùng kỳ MoM & YoY):**
   * Bảng Matrix định dạng có điều kiện (Conditional Formatting mũi tên xanh/đỏ) kết hợp Combo Chart theo trục `dim_date[year_month]` hiển thị `[Total Revenue]`, `[Revenue MoM %]`, `[Revenue YoY %]`, `[Total Trips]`, `[Trips MoM %]`, `[Trips YoY %]`.

---

### D. Viết Phần Báo cáo Phụ trách
* Chương **Triển khai Kho dữ liệu Đa chiều DDS, Chiến lược Tối ưu Chỉ mục (8 Indexes) & Thiết kế Tầng Aggregate Fact OLAP (`agg_*`)** — giải thích vì sao chọn Star Schema cho `dds` kết hợp Aggregate Fact thay vì Snowflake Schema (`G3.3`).
* Phân tích kết quả kinh doanh & giải thích lựa chọn phép toán OLAP (`G5.2`: *Roll-up / Drill-down* theo phân cấp `Year → Quarter → Month → Day`, *Slice* theo Năm/Quận) cho `C1, C8, E4`.

---

## 4. Đầu ra bàn giao (Outputs)
* Code cập nhật pipeline Mage AI (`metadata.yaml`, `run_dbt_transforms.py`, `commit_watermark.py`, `load_source_files.py`).
* Dữ liệu đủ 24 tháng (`2022–2023`) trên 8 bảng `dim_*` và 3 bảng `dds.agg_*` đã pass `dbt test`.
* Trang 1 Power BI (Overview) hoàn chỉnh bàn giao cho Trực ghép vào file tổng.
* Bản thảo LaTeX/Markdown các chương báo cáo phụ trách.

---

## 5. Tiêu chí hoàn thành (Done Definition)
* Trên Mage AI UI, `commit_watermark` nằm ở cuối cùng sau `run_dbt_transforms`; giả lập lỗi dbt xác nhận `LSET` không bị tăng sớm và có bản ghi `FAILED` trong `control.etl_batch_log`.
* Bài test đối soát `assert_agg_facts_reconcile_with_fact` đạt `PASS` trên dữ liệu đủ 24 tháng; số liệu Trang 1 khớp 100% với các truy vấn `q_c1`, `q_c8`, `q_e4`.
