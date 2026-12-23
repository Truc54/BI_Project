# Kế hoạch Phân công Phase 3: Trần Lê Trung Trực (`23120180`)

## 1. Trách nhiệm chính
1. **Sửa dứt điểm tồn đọng phần Ingestion & Đặc tả vật lý (từ Phase 1 & Phase 2):** Bổ sung ghi log `FAILED` vào `control.etl_batch_log` trên block `load_stage.py` của Mage AI; thiết lập Schedule Trigger tự động hóa; đồng bộ lại phần Đặc tả vật lý DDS trong báo cáo.
2. **Khởi tạo & Quản trị File Power BI Nền (`YellowTaxi_Base_Model.pbix`):** Dựng mô hình dữ liệu chuẩn (11 bảng `dds`, 14 quan hệ, Hierarchies, Sort by Column, 36 DAX Measures) bàn giao sớm cho nhóm làm song song, và ghép nối 4 trang Dashboard vào file `.pbix` cuối cùng.
3. **Xử lý Bản đồ GIS (`Shapefile → TopoJSON`) & Xây dựng Dashboard Trang 2 (`C2, C6, C7, E5a, E5b`):** Phụ trách trọn gói cụm phân tích **Không gian Địa lý, Quận/Vùng, Nhà cung cấp & Tuyến lộ trình có hướng** (chủ động từ khâu xuất TopoJSON đến vẽ bản đồ Shape Map trên Trang 2 mà không phải chờ thành viên khác).

---

## 2. Đầu vào (Inputs)
* Đề bài gốc: [cq_BI_PROJECT_LAB_2627.pdf](../../cq_BI_PROJECT_LAB_2627.pdf) và kế hoạch tổng quan [phase3_overview.md](phase3_overview.md).
* Pipeline Mage AI hiện hành (`lab_project/`) và script CLI [`mage/run_etl.py`](../../mage/run_etl.py).
* Bộ tệp Shapefile ranh giới vùng: `dataset/taxi_zones/taxi_zones/` (`.shp`, `.dbf`, `.prj`, `.shx`).
* 11 bảng trong schema `dds` trên PostgreSQL (`8 dim_*` + `3 agg_*`) và script DAX chuẩn [measures_setup.tmdl](measures_setup.tmdl).
* Bản Wireframe & Style Guide chung do Phúc thống nhất ở đầu Phase 3.

---

## 3. Các đầu việc chi tiết (Tasks)

### A. Sửa Tồn đọng Phần Trực Phụ trách (Phase 1 & Phase 2)
1. **Ghi nhật ký lỗi `FAILED` trong [`lab_project/data_exporters/load_stage.py`](../../lab_project/data_exporters/load_stage.py):**
   * Hiện tại khi `COPY` hoặc kết nối gặp lỗi, `load_stage.py` mới gọi `conn.rollback()` và `raise e` ra Mage UI Logs chứ chưa ghi vào `control.etl_batch_log` (khác với `mage/run_etl.py`).
   * **Cần sửa:** Ngay trong khối `except Exception as e:` (sau `conn.rollback()`), thực hiện `INSERT INTO control.etl_batch_log` với `status = 'FAILED'`, `rows_inserted = 0`, `error_message = str(e)` rồi `conn.commit()` (bọc trong `try...except` an toàn) trước khi `raise e`.
2. **Thiết lập Luồng Tự động hóa ETL trên Mage AI UI (Yêu cầu thiết kế đề bài):**
   * Tạo một **Schedule Trigger** (ví dụ: `monthly_yellow_taxi_incremental_trigger`, lịch chạy định kỳ) với Runtime Variables chuẩn: `load_mode = 'incremental'`, `batch_month = null`, `dbt_run_tests = true`.
   * Kích hoạt chạy thử qua Trigger và chụp màn hình cấu hình + lịch sử Trigger Runs làm minh chứng đưa vào báo cáo.
3. **Đồng bộ Phần Báo cáo Đặc tả Vật lý DDS (phần Trực viết ở `report.pdf`):**
   * Xóa dòng `ExtraResidualAmount` còn sót ở Bảng 8 (Đặc tả vật lý Fact) và Bảng 17 (Ma trận đối chiếu C8) cho khớp với quyết định OD-02.
   * Bổ sung đủ các cột của `DimDate` (`DayOfMonth`/`day`, `MonthName`, `Quarter`, `IsWeekend`, `YearMonth`, `DaysInMonth`), cập nhật việc loại bỏ 4 cột dư (`trip_record_count`, `speed_mph`, `dim_date.is_in_study_period`, `allows_electronic_tip`) và bổ sung bảng đặc tả vật lý cho **3 bảng Aggregate Fact (`agg_trips_daily_core`, `agg_mobility_hourly`, `agg_route_monthly`)**.

---

### B. Dựng & Bàn giao Sớm File Nền `YellowTaxi_Base_Model.pbix` (Ưu tiên Ngày 1–2)
> **Mục tiêu giảm lệ thuộc:** Phát hành ngay bản `v1` trên 5 tháng đang có sẵn trong DB để cả 4 thành viên bắt tay vẽ biểu đồ song song từ Ngày 2 mà không phải chờ Dũng nạp xong 24 tháng.

1. **Kết nối & Power Query:**
   * Tắt *Autodetect new relationships* trong Power BI Options → Data Load.
   * Kết nối PostgreSQL `localhost:5433`, database `warehouse`, chế độ **`Import`**, chọn đúng **11 bảng** thuộc schema `dds`: `8 bảng dim_*` + `3 bảng agg_*` (**không** tích `fact_yellow_taxi_trip`).
   * Đổi tên bảng bỏ tiền tố `dds ` (giữ đúng `dim_date`, `agg_trips_daily_core`,...).
   * Trên bảng `dim_date`, lọc bỏ dòng `date_key = -1` để cột `full_date` liên tục `2021-01-01` → `2024-12-31`.
2. **Thiết lập 14 Quan hệ `1:*` (Cross-filter = `Single`):**
   * **7 đường `Active` vào `agg_trips_daily_core`:** từ `dim_date` (`pickup_date_key`), `dim_taxi_zone` (`pickup_zone_key`), `dim_vendor`, `dim_rate_code`, `dim_payment_type`, `dim_passenger_group`, `dim_distance_range`.
   * **4 đường `Active` vào `agg_mobility_hourly`:** từ `dim_date` (`date_key`), `dim_time` (`time_key` → `hour_time_key`), `dim_taxi_zone` (`zone_key`), `dim_vendor` (`vendor_key`).
   * **3 đường vào `agg_route_monthly`:** `dim_date` → `month_date_key` (**Active**), `dim_taxi_zone` → `pickup_zone_key` (**Active**), `dim_taxi_zone` → `dropoff_zone_key` (**Inactive**).
3. **Chuẩn hóa Hiển thị & Nạp Bộ 36 DAX Measures:**
   * Bật **Mark as date table** cho `dim_date` (cột `full_date`).
   * Cấu hình **Sort by Column**: `month_name` theo `month`; `day_name` theo `day_of_week`; `time_of_day_bucket` theo `daypart_sort_order`; `distance_range_name` theo `sort_order`; `passenger_group_name` theo `passenger_group_key`.
   * Tạo 2 cây phân cấp: `Calendar Hierarchy` (`year → quarter → month_name → full_date`) trên `dim_date` và `Zone Hierarchy` (`borough → zone_name`) trên `dim_taxi_zone`.
   * Tạo bảng `_Measures`, chạy script [measures_setup.tmdl](measures_setup.tmdl) trong **TMDL view** để khởi tạo trọn bộ **36 Measures** chuẩn (xóa cột rỗng `Column1`), tạo sẵn 4 tab trang trống và gửi file cho nhóm.

---

### C. Chuyển đổi Shapefile GIS & Xây dựng Dashboard Trang 2: Không gian GIS, Quận, Nhà cung cấp & Tuyến lộ trình (`C2, C6, C7, E5a, E5b`)

1. **Chuyển đổi Shapefile sang TopoJSON cho câu `E5a`:**
   * Mở https://mapshaper.org → kéo thả bộ tệp trong `dataset/taxi_zones/taxi_zones/` (`.shp`, `.dbf`, `.prj`, `.shx`) vào → mở Console gõ `-proj wgs84` để chuyển về hệ tọa độ GPS `EPSG:4326` → Export định dạng **TopoJSON** lưu thành `data/reference/nyc_taxi_zones.topo.json`.
2. **Thiết kế các Visual trên tab `2. Spatial & Routes`:**
   * **Bản đồ Không gian GIS (`E5a`) & Tổng hợp Quận/Vùng (`C6`):**
     * Bật Preview feature *Shape map visual* trong Power BI; gắn `nyc_taxi_zones.topo.json`, kéo `dim_taxi_zone[location_id]` vào Location (lọc `has_geometry = TRUE`), tô màu theo `[Pickup Trips]` / `[Dropoff Trips]` / `[Net Mobility Flow]`; đặt bảng phụ nhỏ cho 2 mã không có đa giác (`264`, `265`).
     * Bảng/Matrix KPI vận hành Quận (`C6`) dùng `Zone Hierarchy` (`borough → zone_name`, *Drill-down* từ Quận xuống Khu phố) hiển thị `[Pickup Trips]`, `[Dropoff Trips]`, `[Net Mobility Flow]`, `[Total Revenue]`, `[Avg Base Fare per Trip]`, `[Avg Distance (Miles)]`, `[Avg Duration (Min)]`.
   * **Doanh thu Quận theo Nhà cung cấp & Xu hướng Khung giờ (`C2` & `E5b`):**
     * Biểu đồ / Matrix `C2` phân tích `[Hourly Revenue]` và `[Pickup Trips]` của mỗi Quận theo nhà cung cấp `dim_vendor[vendor_short_name]` (`CMT`, `VeriFone`, `Code 5/6`) qua Năm, Tháng, Ngày, Giờ (`dim_time[hour_24]`).
     * Bảng doanh thu từng Quận qua các tháng + Đồ thị xu hướng hoạt động theo các khung giờ trong ngày (`dim_time[time_of_day_bucket]` → `hour_24`) cho `E5b`.
   * **Top N Tuyến Lộ trình Phổ biến Nhất Có Hướng (`C7`):**
     * Dùng bảng `agg_route_monthly`: Bảng xếp hạng / Bar Chart **Top 10** `route_label` (`Pickup Zone -> Dropoff Zone`, lọc `is_valid_route_zones = TRUE`, Top N = 10 theo `[Route Trips]`), hiển thị kèm `pickup_borough`, `dropoff_borough`, `[Route Trips]`, `[Route Revenue]`, `[Route Avg Distance]`, `[Route Avg Duration (Min)]`.
   * **Lưu ý Slicer trên Trang 2:** Dùng **Format → Edit interactions** tắt tương tác lọc từ Slicer `dim_vendor` sang visual Top 10 Tuyến (`C7`).

---

### D. Ghép File Power BI Tổng & Viết Phần Báo cáo Phụ trách
1. **Tích hợp file `.pbix` cuối cùng:** Sau khi Dũng (Trang 1), Lộc (Trang 3), Phúc (Trang 4) hoàn thành trên bản sao của file nền và Dũng nạp xong dữ liệu 24 tháng, Trực copy toàn bộ Visual ghép vào 1 file tổng duy nhất và bấm **Refresh** để lên đủ số liệu 24 tháng.
2. **Viết nội dung Báo cáo Tổng kết:**
   * Cập nhật mục **Đặc tả Vật lý DDS & Lớp Aggregate Fact**.
   * Chương **Kiến trúc Kho dữ liệu 3 Tầng, Cài đặt Metadata (`control`), Cơ chế Watermark & Tự động hóa Mage AI**.
   * Mục **Tích hợp Dữ liệu Không gian GIS Shapefile** và phân tích kết quả + giải thích phép toán OLAP (`G5.2`: *Drill-down* `Borough → Zone`, *Pivot* `Giờ × Tháng × Quận`, *Slice* theo Vendor) cho `C2, C6, C7, E5a, E5b`.

---

## 4. Đầu ra bàn giao (Outputs)
* Code cập nhật [`lab_project/data_exporters/load_stage.py`](../../lab_project/data_exporters/load_stage.py) + ảnh chụp Schedule Trigger trên Mage AI.
* Tệp bản đồ chuẩn `data/reference/nyc_taxi_zones.topo.json`.
* File nền `YellowTaxi_Base_Model.pbix` (Ngày 1–2) và File Power BI hoàn chỉnh 4 trang (cuối Phase 3).
* Bản thảo LaTeX/Markdown các mục báo cáo thuộc phạm vi phụ trách.

---

## 5. Tiêu chí hoàn thành (Done Definition)
* Giả lập lỗi ở `load_stage.py` xác nhận rollback sạch dữ liệu `stage` và xuất hiện đúng dòng `status = 'FAILED'` trong `control.etl_batch_log`.
* Bản đồ GIS Shape Map hiển thị đúng 263 vùng NYC không lệch tọa độ; Trang 2 hiển thị khớp 100% số liệu với các truy vấn `q_c2`, `q_c6`, `q_c7`, `q_e5`.
