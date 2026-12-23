# Kế hoạch Phân công Phase 3: Lê Văn Lộc (`23120141`)

## 1. Trách nhiệm chính
1. **Sửa dứt điểm tồn đọng phần Sơ đồ Mô hình DDS & Chế bản Báo cáo (từ Phase 1 & Phase 2):** Vẽ cập nhật lại bộ sơ đồ Conceptual & Logical DDS cho khớp 100% với schema thực tế đã tinh gọn và lớp 3 bảng Aggregate Fact; khắc phục triệt để các lỗi tham chiếu LaTeX (`Mục ??`, `Bảng ??`).
2. **Xây dựng Dashboard Trang 3 (`C3, C4, C5`) & Viết báo cáo phần tương ứng:** Trực quan hóa và phân tích Hành vi thanh toán, Cân đối nhịp độ Đón/Trả theo thời gian và Phân khúc hành khách đa chiều.
3. **Chủ trì Khung LaTeX & Biên dịch Báo cáo Tổng kết Toàn Dự án:** Dựng cấu trúc file LaTeX chuẩn cho cả 3 giai đoạn (Khảo sát & Thiết kế DDS → ETL & QA → OLAP & Dashboard), ghép nối các chương của 4 thành viên và xuất bản PDF cuối cùng chỉn chu.

---

## 2. Đầu vào (Inputs)
* Đề bài gốc: [cq_BI_PROJECT_LAB_2627.pdf](../../cq_BI_PROJECT_LAB_2627.pdf) (đặc biệt Chuẩn đầu ra `G3.2`, `G3.3`, `G5.2`, `G5.3`) và [phase3_overview.md](phase3_overview.md).
* Mã nguồn sơ đồ hiện có tại `deliverables/phase1/03_dimensional_model/` (`.drawio`, `.mmd`) và schema thực tế trong `dbt/models/marts/`.
* File mẫu `YellowTaxi_Base_Model.pbix` do Trực bàn giao và Wireframe chung do Phúc thiết kế.

---

## 3. Các đầu việc chi tiết (Tasks)

### A. Sửa Tồn đọng Phần Lộc Phụ trách (Phase 1 & Phase 2)
1. **Đồng bộ Bộ Sơ đồ Lược đồ Đa chiều DDS (`Draw.io` / `Mermaid` → `PNG` độ phân giải cao):**
   * Cập nhật **Logical Star Schema của `dds`** khớp 100% với database hiện tại:
     * Bảng `FactYellowTaxiTrip` (34 cột): đã bỏ `TripRecordCount` và `speed_mph`.
     * Bảng `DimDate`: phạm vi `2021-01-01` → `2024-12-31` + `-1`, có `year_month` & `days_in_month`, đã bỏ `IsInStudyPeriod` trùng lặp.
     * Bảng `DimTime`: `TimeKey` là số phút trong ngày `0..1439` + `-1`, có `daypart_sort_order`.
     * Bảng `DimPassengerGroup`: thiết kế **4 dòng nhóm** (`1 passenger`, `2-4 passengers`, `5+ passengers`, `Unknown/Zero`) kèm `min_passengers`, `max_passengers` (bỏ `PassengerCountValue`).
     * Bảng `DimPaymentType`: giữ thành viên `0`, bỏ `AllowsElectronicTip`.
   * Vẽ thêm **1 sơ đồ kiến trúc lớp Serving OLAP** thể hiện mối liên kết từ `FactYellowTaxiTrip` sang 3 bảng Aggregate Fact (`agg_trips_daily_core`, `agg_mobility_hourly`, `agg_route_monthly`) chia sẻ chung 8 Conformed Dimensions để minh họa trực quan trong báo cáo.
2. **Xử lý Triệt để Lỗi Chế bản LaTeX & Dựng Khung Báo cáo Tổng kết:**
   * Sửa toàn bộ các nhãn `\label{...}` / `\ref{...}` bị gãy gây hiển thị **`Mục ??`** và **`Bảng ??`** (ở các trang 7, 9, 10 của `report.pdf` cũ).
   * Rà soát xóa bỏ các câu văn cũ còn sót kiểu *"đang chờ thống nhất OD-..."* hoặc *"chưa khẳng định kho dữ liệu đã được triển khai"* khi nâng cấp từ báo cáo Phase 1 lên Báo cáo Tổng kết toàn dự án.
   * Chia sẵn cấu trúc thư mục các file `.tex` theo từng chương để Trực, Dũng, Phúc điền nội dung song song mà không bị xung đột khi ghép.

---

### B. Xây dựng Dashboard Trang 3: Thanh toán, Nhịp độ Đón/Trả & Phân khúc Hành khách (`C3, C4, C5`)
Làm việc độc lập trên tab **`3. Payment, Time & Segments`** của bản sao `YellowTaxi_Base_Model.pbix`:
1. **Visual cho Yêu cầu `C3` (Số chuyến theo Hình thức Thanh toán × Quận × Tháng):**
   * Biểu đồ 100% Stacked Bar / Matrix kết hợp `[Total Trips]` và `[Payment Share %]` theo `dim_taxi_zone[borough]`, `dim_date[year_month]` và `dim_payment_type[payment_description]` (hiển thị rõ sự áp đảo của `Credit card` vs `Cash` cũng như nhóm đặc biệt `Code 0` ~3,43%).
2. **Visual cho Yêu cầu `C4` (Đối sánh Lượt Đón xe và Trả khách theo Thời điểm):**
   * Dùng các measure của `agg_mobility_hourly` (`[Pickup Trips]`, `[Dropoff Trips]`, `[Net Mobility Flow]`):
     * Biểu đồ cột ghép / đường đôi so sánh **Đón vs. Trả** theo **Khung giờ trong ngày** (`dim_time[time_of_day_bucket]` → drill-down xuống `hour_24`).
     * Heatmap hoặc Matrix theo **Thứ trong tuần** (`dim_date[day_name]`, đã sort chuẩn Thứ Hai → Chủ Nhật) và **Tháng trong năm** (`month_name`).
3. **Visual cho Yêu cầu `C5` (Chuyến đi theo Nhóm số lượng khách × Loại biểu phí × Dải cự ly):**
   * Matrix đa chiều / Decomposition Tree hoặc Clustered Chart phân tích `[Total Trips]`, `[Reported Passengers]`, `[Avg Distance (Miles)]` và `[Revenue per Trip]` theo 3 chiều: `dim_passenger_group[passenger_group_name]` (`1 passenger`, `2-4 passengers`, `5+ passengers`, `Unknown/Zero`) × `dim_rate_code[rate_description]` × `dim_distance_range[distance_range_name]`.
   * Slicers trên trang: `dim_date[year]`, `dim_date[month_name]`, `dim_taxi_zone[borough]` (các bộ lọc chuyên biệt `dim_payment_type`, `dim_passenger_group`, `dim_rate_code`, `dim_distance_range` nếu đặt thêm thì dùng *Edit interactions* tắt lọc sang biểu đồ `C4`).

---

### C. Viết Phần Báo cáo Phụ trách & Biên dịch Bản PDF Cuối cùng
* Cập nhật chương **Mô hình Khái niệm, Mô hình Logic DDS (`G3.2`, `G3.3`) & Quy tắc Làm sạch Tầng `clean_view` (`docs/cleaning_rules.md`)**.
* Phân tích kết quả & giải thích phép toán OLAP (`G5.2`: *Slice & Dice* đa chiều trên `C3` và `C5`, *Drill-down* `Daypart → Hour` và *Pivot* `Thứ × Khung giờ` trên `C4`) cho `C3, C4, C5`.
* Tổng hợp toàn bộ các chương LaTeX + hình ảnh chụp Dashboard 24 tháng từ cả nhóm, kiểm tra mục lục/tham chiếu chéo và xuất bản PDF Báo cáo Tổng kết hoàn chỉnh.

---

## 4. Đầu ra bàn giao (Outputs)
* Bộ sơ đồ DDS & Aggregate Layer bản cập nhật mới nhất (`.drawio`, `.mmd`, `.png`).
* Trang 3 Power BI hoàn chỉnh bàn giao cho Trực ghép vào file tổng.
* Bản thảo chương Mô hình Logic, `clean_view` & phân tích `C3–C5`.
* File PDF Báo cáo Tổng kết toàn dự án đã biên dịch sạch lỗi tham chiếu.

---

## 5. Tiêu chí hoàn thành (Done Definition)
* Sơ đồ trong báo cáo khớp 100% từng tên bảng và cột với schema PostgreSQL hiện tại; file PDF báo cáo tổng kết không còn bất kỳ ký tự `??` nào.
* Trang 3 Power BI hiển thị đúng thứ tự Thứ/Tháng/Khung giờ/Dải cự ly và khớp 100% số liệu với các truy vấn `q_c3`, `q_c4`, `q_c5`.
