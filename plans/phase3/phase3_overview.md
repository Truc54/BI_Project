# Kế hoạch Tổng quan Phase 3: Hoàn thiện ETL, OLAP/Dashboard Power BI & Báo cáo Tổng kết

## 1. Mục tiêu & Phạm vi Phase 3
Hoàn thành toàn bộ các hạng mục còn lại của đồ án môn **CSC12107 – HTTT Phục vụ Trí tuệ Kinh doanh** ([cq_BI_PROJECT_LAB_2627.pdf](../../cq_BI_PROJECT_LAB_2627.pdf)) để sẵn sàng bảo vệ và nộp bài đạt trọn vẹn 100% thang điểm:

1. **Khắc phục triệt để các điểm tồn đọng của Phase 1 & Phase 2** theo nguyên tắc *"ai phụ trách phần nào trước đây thì hoàn thiện dứt điểm phần đó"* (xử lý ghi log `FAILED` trên Mage AI, đảo thứ tự `commit_watermark` xuống sau `dbt`, sửa tham số `batch_month`, nạp đủ 24 tháng dữ liệu 2022–2023, đồng bộ sơ đồ DDS và sửa lỗi tham chiếu LaTeX trong báo cáo).
2. **Thiết kế giao diện & Xây dựng hệ thống Báo cáo / OLAP / Dashboard Power BI (35% cơ bản + 15% mở rộng):**
   - Thiết kế Wireframe giao diện 4 trang Dashboard trước khi cài đặt.
   - Sử dụng **Shared Semantic Model (`YellowTaxi_Base_Model.pbix`)** kết nối **8 bảng `dim_*` + 3 bảng Aggregate Fact (`dds.agg_*`)** cùng bộ **36 DAX Measures chuẩn** ([measures_setup.tmdl](measures_setup.tmdl)) để 4 thành viên làm việc song song không lệch số liệu.
   - Phủ kín 100% **8 yêu cầu cơ bản (`C1–C8`)** và **5 yêu cầu mở rộng (`E1–E5`)**, bao gồm bản đồ không gian GIS từ **Shapefile Taxi Zones (`E5a`)** và giải thích rõ các **phép toán OLAP (`G5.2`: Roll-up, Drill-down, Slice, Dice, Pivot)**.
3. **Hoàn thiện Báo cáo Tổng kết & Đóng gói nộp Moodle đúng quy định:** Tích hợp đầy đủ 3 giai đoạn, bảng phân công & đánh giá mức độ đóng góp của từng thành viên và toàn nhóm, đặt tên gói nộp đúng chuẩn `7_23120141_23120180_23120241_23120331`.

---

## 2. Đối chiếu Độ phủ Toàn bộ Thang điểm Đề bài (100%)

| Hạng mục Chấm điểm Đề bài | Trọng số | Sản phẩm đáp ứng ở Phase 3 | Người chủ trì |
| :--- | :---: | :--- | :--- |
| **1. Khảo sát & phân tích dữ liệu** | **5%** | Rà soát, giữ chuẩn số liệu 24 tệp 2022–2023 (`77.966.324` dòng) vào Chương 2 báo cáo tổng kết. | Dũng, Lộc |
| **2. Phân tích yêu cầu & thiết kế DDS (`G3.2`, `G3.3`)** | **15%** | Đồng bộ sơ đồ Conceptual/Logical/Physical với schema thực tế (sau khi bỏ 4 cột dư, giữ `Vendor 5/6`, `Payment 0`, thêm 3 bảng `agg_*`); giải thích chọn Star Schema + Aggregate Layer thay vì Snowflake. | Lộc, Dũng, Trực |
| **3. Cài đặt ETL nạp dữ liệu (`G5.1`)** | **30%** | Sửa ghi log `FAILED` ở `load_stage` & `run_dbt_transforms`; đảo `commit_watermark` xuống cuối DAG; cài **Schedule Trigger** trên Mage UI; nạp đủ 24 tháng; thực nghiệm lỗi & cập nhật QA Report. | Trực, Dũng, Phúc |
| **4. Report / OLAP / Dashboard (`G5.2`, `G5.3`)** | **35%** | Wireframe 4 trang + File Power BI hoàn chỉnh trả lời **C1–C8** & **E1–E5**, kèm phân tích lựa chọn phép toán OLAP cho từng yêu cầu. | Cả 4 thành viên (mỗi người 1 trang) |
| **5. Yêu cầu nâng cao (`E1–E5`)** | **15%** | Phân tích sâu tỷ lệ tip & vận tốc (`E1`), Tháng 5 vs Tháng 6 (`E2`), động lực tăng doanh thu/chuyến (`E3`), tăng trưởng MoM/YoY (`E4`) và bản đồ GIS đón/trả + xu hướng khung giờ (`E5a, E5b`). | Phúc, Dũng, Trực |
| **Quy chuẩn nộp bài (Mục 4 đề bài)** | Bắt buộc | Bìa + Mã nhóm + MSSV + Họ tên + **Bảng phân công & đánh giá từng thành viên và toàn nhóm**; đóng gói đúng tên `7_23120141_23120180_23120241_23120331`. | Phúc, Lộc |

---

## 3. Kiến trúc Phối hợp Giảm Thiểu Lệ Thuộc (Decoupled Workflow)

Để **4 thành viên làm việc song song ngay từ Ngày 1–2 mà không ai phải ngồi chờ nhau** (đặc biệt không phải chờ nạp xong 24 tháng dữ liệu mới vẽ được Power BI):

```text
[Ngày 1-2: Khởi tạo độc lập]
 ├── Trực : Bàn giao YellowTaxi_Base_Model.pbix (v1 chạy sẵn trên 5 tháng, đủ 14 quan hệ + 36 DAX Measures)
 │          + xuất file bản đồ nyc_taxi_zones.topo.json (WGS84) từ Shapefile cho Trang 2
 ├── Phúc : Vẽ Wireframe 4 trang Dashboard & Style Guide màu sắc/bố cục chung
 ├── Dũng : Sửa DAG Mage-dbt (đảo commit_watermark xuống cuối, fix batch_month, ghi log FAILED)
 └── Lộc  : Cập nhật bộ sơ đồ DDS chuẩn mới + dựng khung LaTeX Báo cáo Tổng kết (fix sạch lỗi ??)
        │
        ▼ (Tất cả dùng chung tên bảng dds.* và 36 Measures cố định trong _Measures)
[Ngày 3-6: Làm việc song song 100% độc lập — KHÔNG chặn nhau]
 ├── Dũng : Vẽ Trang 1 Power BI - Overview (C1, C8, E4) + chạy nạp hoàn tất 24 tháng vào DW & agg_*
 ├── Trực : Vẽ Trang 2 Power BI - Spatial GIS & Routes (C2, C6, C7, E5a, E5b) + sửa load_stage.py & tạo Mage Trigger
 ├── Lộc  : Vẽ Trang 3 Power BI - Payment, Time & Segments (C3, C4, C5) + viết chương Logic/clean_view
 └── Phúc : Vẽ Trang 4 Power BI - Fare & Revenue Drivers (E1, E2, E3) + chạy Failure Test thật & cập nhật QA Report
        │
        ▼
[Ngày 7-8: Tích hợp nhanh & Nghiệm thu nộp bài]
 ├── Trực : Copy/Paste Visual từ 4 file thành viên vào file tổng -> bấm Refresh 1 lần lên đủ số liệu 24 tháng
 ├── Phúc : Đối chiếu số liệu 4 trang Power BI với kết quả 13 câu SQL chuẩn + kiểm tra quy cách đặt tên nộp bài
 └── Lộc  : Ghép các chương LaTeX của 4 thành viên & biên dịch PDF Báo cáo Tổng kết hoàn chỉnh
```

---

## 4. Phân công Công việc Công bằng (Mỗi thành viên ~25% khối lượng)

| Thành viên | MSSV | Hạng mục Sửa tồn đọng (từ Phase trước) | Hạng mục Kỹ thuật / Thiết kế độc lập | Trang Power BI phụ trách | Kế hoạch chi tiết |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Trần Lê Trung Trực** | `23120180` | Ghi log `FAILED` trong `load_stage.py`; đồng bộ bảng Đặc tả vật lý DDS trong báo cáo (bỏ `ExtraResidualAmount`, thêm cột `DimDate`). | Dựng `YellowTaxi_Base_Model.pbix` cho nhóm; tạo Mage Schedule Trigger; chuyển Shapefile sang TopoJSON (`EPSG:4326`); ghép 4 trang `.pbix` cuối. | **Trang 2:** Không gian GIS, Quận, Nhà cung cấp & Tuyến (**C2, C6, C7, E5a, E5b**) | [phase3_truc.md](phase3_truc.md) |
| **Dương Viết Dũng** | `23120241` | Đảo `commit_watermark` xuống sau `run_dbt_transforms`; ghi log `FAILED` khi dbt lỗi; sửa `batch_month` ở `load_source_files.py`; cập nhật mô tả Reference Dims. | Chạy nạp hoàn tất 24 tháng (`2022-01` → `2023-12`) qua pipeline đã sửa, build lại `dds` (`fact` + `3 agg_*`) & 8 Indexes. | **Trang 1 (Overview):** Tổng quan Tài chính & Tăng trưởng (**C1, C8, E4**) | [phase3_dung.md](phase3_dung.md) |
| **Lê Văn Lộc** | `23120141` | Vẽ lại sơ đồ Conceptual & Logical DDS khớp code tinh gọn + sơ đồ lớp `agg_*`; triệt tiêu lỗi tham chiếu LaTeX `Mục ??`, `Bảng ??`. | Thiết lập khung LaTeX chuẩn cho toàn báo cáo tổng kết, điều phối ghép chương & biên dịch bản PDF hoàn chỉnh cuối cùng. | **Trang 3:** Thanh toán, Nhịp độ Đón/Trả & Phân khúc Khách (**C3, C4, C5**) | [phase3_loc.md](phase3_loc.md) |
| **Nguyễn Hồng Phúc** | `23120331` | Cập nhật `docs/data_quality_report.md` (bỏ 4 cột cũ, sửa giải thích `WARN` của `assert_revenue_components_balance`, thêm test đối soát `agg_*`). | Thiết kế **Wireframe giao diện 4 trang Dashboard**; thực nghiệm Failure & Recovery Test thật; xuất Benchmark 13 SQL 24 tháng; bảng đánh giá thành viên & quy chuẩn nộp bài. | **Trang 4:** Phân tích Chuyên sâu Biểu giá & Động lực Doanh thu (**E1, E2, E3**) | [phase3_phuc.md](phase3_phuc.md) |

---

## 5. Quy ước Bắt buộc Khi Cùng Làm Power BI (Chống Lệch Số & Vỡ File Khi Ghép)

> **Tài liệu quy chuẩn bắt buộc cho cả nhóm (lệnh chạy lại `dbt` cập nhật schema mới + quy tắc bố cục/màu sắc/font chữ Power BI):** xem chi tiết tại **[dashboard_rules.md](dashboard_rules.md)**.

1. **Chạy lại `dbt run --full-refresh` trước khi làm:** Toàn bộ thành viên phải chạy lại lệnh cập nhật schema theo hướng dẫn ở Mục 1 của [dashboard_rules.md](dashboard_rules.md) để DB đồng bộ lược đồ mới và có đủ 3 bảng `dds.agg_*`.
2. **Dùng duy nhất 1 File Nền:** Cả 4 thành viên đều mở bản sao từ file mẫu do Trực bàn giao (import đúng **8 bảng `dim_*` + 3 bảng `agg_*`**, không kéo `fact_yellow_taxi_trip`).
3. **Không tự sửa tên bảng, tên cột hay Measure dùng chung:** Mọi chỉ số trên biểu đồ lấy từ **36 Measures** trong bảng `_Measures` ([measures_setup.tmdl](measures_setup.tmdl)). Nếu thật sự cần thêm measure riêng, thống nhất trong nhóm để Trực thêm vào file gốc trước.
4. **Quy tắc đặt Slicer theo trang (do mô hình có 3 bảng Aggregate Fact):**
   - Các Slicer `dim_date` (`year`, `month_name`, `year_month`) và `dim_taxi_zone` (`borough`) lọc được **cả 3 bảng `agg_*`** → đặt tự do ở mọi trang.
   - Slicer `dim_vendor` lọc được `agg_trips_daily_core` và `agg_mobility_hourly` *(ở Trang 2 có biểu đồ C7 dùng `agg_route_monthly`, Trực dùng **Format → Edit interactions** tắt lọc từ Slicer `dim_vendor` sang biểu đồ C7)*.
   - Các Slicer `dim_payment_type`, `dim_rate_code`, `dim_passenger_group`, `dim_distance_range` chỉ dùng cho các visual thuộc `agg_trips_daily_core` (Trang 3, Trang 4).

---

## 6. Tiêu chí Nghiệm thu Tổng thể Trước Khi Nộp Moodle
- [ ] Pipeline Mage AI chạy mượt cả bằng Trigger lẫn thủ công; khi giả lập lỗi ở `load_stage` hoặc `run_dbt_transforms` đều rollback sạch, giữ nguyên `LSET` an toàn và ghi nhận bản ghi `status = 'FAILED'` vào `control.etl_batch_log`.
- [ ] Kho dữ liệu và 3 bảng `dds.agg_*` được nạp đủ 24 tháng (`2022-01` → `2023-12`), pass toàn bộ `dbt test` (bao gồm `assert_agg_facts_reconcile_with_fact`).
- [ ] File Power BI `.pbix` mở xem trực tiếp ở chế độ offline (Import Mode), 4 trang Dashboard trả lời trực quan đủ **13/13 câu hỏi (`C1–C8`, `E1–E5`)**, số liệu khớp 100% với 13 câu SQL nghiệm thu.
- [ ] Báo cáo tổng kết PDF hoàn chỉnh (0 lỗi `??`), có đủ sơ đồ kiến trúc, Wireframe Dashboard, giải thích phép toán OLAP (`G5.2`), và Bảng phân công + đánh giá từng thành viên & toàn nhóm ở đầu báo cáo.
- [ ] Đóng gói nộp bài đúng quy định đặt tên: `7_23120141_23120180_23120241_23120331`.
