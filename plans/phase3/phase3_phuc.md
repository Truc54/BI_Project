# Kế hoạch Phân công Phase 3: Nguyễn Hồng Phúc (`23120331`)

## 1. Trách nhiệm chính
1. **Sửa dứt điểm tồn đọng phần Báo cáo QA & Nghiệm thu Chịu lỗi Thực tế (từ Phase 1 & Phase 2):** Đồng bộ tài liệu `docs/data_quality_report.md` khớp 100% với cấu trúc cột mới và kết quả thực tế; thực thi kịch bản giả lập lỗi thật trên Mage AI sau khi Trực & Dũng sửa xong; xuất bộ kết quả chuẩn của 13 câu SQL trên dữ liệu 24 tháng để đối soát Dashboard.
2. **Chủ trì Thiết kế Giao diện Dashboard Tổng thể (Wireframe & UI Style Guide):** Thiết kế bản vẽ bố cục 4 trang Dashboard đáp ứng trực tiếp mục *"Thiết kế giao diện dashboard"* trong đề bài.
3. **Xây dựng Dashboard Trang 4 (`E1, E2, E3`), Tổng hợp Phép toán OLAP (`G5.2`) & Kiểm soát Quy chuẩn Nộp bài Moodle:** Thực hiện 3 bài phân tích chuyên sâu nhất phần Mở rộng, lập bảng đánh giá thành viên & toàn nhóm và kiểm định gói nộp bài cuối cùng.

---

## 2. Đầu vào (Inputs)
* Đề bài gốc: [cq_BI_PROJECT_LAB_2627.pdf](../../cq_BI_PROJECT_LAB_2627.pdf) (đặc biệt Mục 3 Yêu cầu thiết kế/phân tích mở rộng & Mục 4 Quy định nộp bài) và [phase3_overview.md](phase3_overview.md).
* Báo cáo QA hiện tại [`docs/data_quality_report.md`](../../docs/data_quality_report.md), bộ test `dbt/tests/` và 13 câu truy vấn `sql/business_queries/`.
* File mẫu `YellowTaxi_Base_Model.pbix` do Trực bàn giao.

---

## 3. Các đầu việc chi tiết (Tasks)

### A. Sửa Tồn đọng Phần Phúc Phụ trách (Phase 1 & Phase 2)
1. **Cập nhật [`docs/data_quality_report.md`](../../docs/data_quality_report.md) Khớp 100% Thực tế Hiện hành:**
   * **Mục 2.3 (Accepted Values):** Gỡ bỏ 2 dòng nhắc tới cột đã xóa (`fact_yellow_taxi_trip.trip_record_count` và `dim_payment_type.allows_electronic_tip`); bổ sung giá trị `'UNKNOWN'` vào miền của `dim_time.time_of_day_bucket` và cập nhật miền mới của `vendor_id` (`1, 2, 5, 6, -1`) & `payment_type` (`0..6, -1`).
   * **Mục 3.2 (`assert_revenue_components_balance.sql`):** Sửa câu *"Kết quả: Trả về 0 dòng vi phạm"* thành mô tả trung thực kết quả chạy thật: bài test được cấu hình `severity = 'warn'` để ghi nhận kiểm toán độ lệch tự nhiên từ nguồn của `VendorID = 1` (~26% bản ghi có phụ phí chồng lấp trong `extra` theo phát hiện OD-02) mà không làm gãy pipeline.
   * **Mục 3.4 (`assert_duration_and_speed_logic.sql`):** Cập nhật lại đúng logic kiểm thử mới trên hai cờ `is_valid_duration` và `is_valid_for_speed` (thay cho mô tả cột `speed_mph` đã xóa khỏi bảng Fact).
   * **Bổ sung Mục 3.5 (`assert_agg_facts_reconcile_with_fact.sql`):** Ghi nhận bài kiểm thử đối soát tổng số chuyến và tổng doanh thu giữa 3 bảng Aggregate Fact (`agg_*`) với bảng Atomic Fact (`fact_yellow_taxi_trip`) đạt khớp tuyệt đối `100%` (`0` sai lệch).
2. **Thực nghiệm & Chụp Bằng chứng Sống Kịch bản Lỗi (`Idempotency` & `Failure/Recovery Test`):**
   * Sau khi Trực & Dũng cập nhật xong ghi log `FAILED` trên Mage AI, Phúc trực tiếp chạy:
     1. *Idempotency Test:* Chạy nạp lặp lại 1 tháng đã có, chụp kết quả `SELECT COUNT(*)` trước và sau không đổi.
     2. *Failure & Recovery Test:* Giả lập lỗi kết nối / lỗi dbt, chụp bảng `control.etl_batch_log` xuất hiện dòng `status = 'FAILED'` + `error_message` và bảng `control.etl_watermark` giữ nguyên `LSET` cũ, sau đó chạy lại thành công (`SUCCESS`).
3. **Xuất Bộ Số liệu Chuẩn 13 Câu SQL (`QA Benchmark`):**
   * Chạy 13 script trong `sql/business_queries/` trên bộ dữ liệu hoàn chỉnh, lưu bảng kết quả tóm tắt để cả 4 thành viên đối chiếu con số trên Power BI (đảm bảo Power BI và SQL khớp nhau 100%).

---

### B. Thiết kế Giao diện Dashboard Tổng thể (Wireframe — Ưu tiên Ngày 1–2)
> Đáp ứng yêu cầu bắt buộc trong đề bài: **"Thiết kế giao diện dashboard"** (trình bày bản thiết kế trước khi đi vào ảnh chụp kết quả cài đặt Power BI).

1. Dùng **Draw.io / Figma / PowerPoint** vẽ sơ đồ Wireframe bố cục chuẩn cho 4 trang Dashboard (khung `16:9`):
   * Quy định thống nhất vị trí: Thanh tiêu đề + Bộ lọc Slicer cố định ở trên/trái; Hàng thẻ KPI Cards tóm tắt ở đầu trang; Khu vực biểu đồ chính và bảng chi tiết ở phần thân.
   * Thống nhất bảng màu nhận diện NYC Yellow Taxi (Vàng chủ đạo `#F7B731`, Xanh than `#1E293B`, Xanh lục tăng trưởng `#10B981`, Đỏ suy giảm `#EF4444`, Nền sáng `#F8FAFC`) để 4 thành viên áp dụng đồng nhất, không mỗi trang một kiểu màu.

---

### C. Xây dựng Dashboard Trang 4: Phân tích Chuyên sâu Biểu giá & Động lực Doanh thu (`E1, E2, E3`)
Làm việc độc lập trên tab **`4. Fare & Revenue Drivers`** của bản sao `YellowTaxi_Base_Model.pbix` (dùng bảng `agg_trips_daily_core`):
1. **Visual cho Yêu cầu `E1` (So sánh Tỷ lệ tiền boa TB & Vận tốc TB theo Loại biểu phí):**
   * Biểu đồ Combo / Clustered Bar hoặc Scatter Plot theo `dim_rate_code[rate_description]` (nhóm theo `rate_category`) đặt cạnh nhau hai chỉ số `[Weighted Tip Ratio %]` và `[Avg Speed (mph)]` (kèm `[Total Trips]` làm quy mô).
   * Nêu bật insight đối lập: `Standard rate` nội đô tốc độ thấp (~11–13 mph) nhưng tỷ lệ tip thẻ cao (~20–21%), trong khi tuyến sân bay `JFK` / `Newark` chạy cao tốc vận tốc cao (~23–32 mph) với cơ cấu tip khác biệt.
2. **Visual cho Yêu cầu `E2` (Doanh thu Tháng 5 vs. Tháng 6 năm 2022 & 2023 — Giải thích nguyên nhân):**
   * Cụm biểu đồ so sánh trực tiếp Tháng 5 và Tháng 6 tách riêng cho từng năm `2022` và `2023`: đặt song song **`[Total Revenue]`** (tổng tháng) và **`[Daily Avg Revenue]`** (doanh thu bình quân/ngày chuẩn hóa theo `days_in_month`: 31 ngày vs 30 ngày), kèm `[Total Trips]`, `[Revenue per Trip]`, `[Avg Distance (Miles)]`.
   * Hộp chú thích phân tích rõ hiệu ứng lịch (*Calendar Effect*: chênh lệch 1 ngày vận hành giải thích phần lớn mức giảm doanh thu gộp Tháng 6) so với biến động thực theo ngày.
3. **Visual cho Yêu cầu `E3` (Doanh thu tăng khi số chuyến đi ngang — Động lực làm tăng `Revenue per Trip`):**
   * Biểu đồ Combo theo chuỗi tháng `dim_date[year_month]`: cột nền là `[Total Trips]` (ổn định) + đường chính `[Revenue per Trip]` (tăng vọt từ cuối 2022), kết hợp biểu đồ Stacked Area / Line phân rã 5 cấu phần bình quân/chuyến (`[Avg Base Fare per Trip]`, `[Avg Tip per Trip]`, `[Avg Surcharges per Trip]`, `[Avg Tolls per Trip]`, `[Avg Airport Fee per Trip]`).
   * Đánh dấu rõ mốc chính sách tăng cước đồng hồ TLC tháng `12/2022` (và `improvement_surcharge` `\$0.30 → \$1.00`, `airport_fee` `\$1.25 → \$1.75` từ `04/2023`).

---

### D. Viết Phần Báo cáo Phụ trách & Kiểm soát Quy chuẩn Nộp bài Moodle
1. **Viết các chương báo cáo:**
   * Chương **Thiết kế Giao diện Dashboard (Wireframe) & Tổng hợp Bảng Lựa chọn Phép toán OLAP (`G5.2`)** cho toàn bộ 13 yêu cầu (`Roll-up`, `Drill-down`, `Slice`, `Dice`, `Pivot`).
   * Chương **Kiểm thử Chất lượng Dữ liệu (QA), Đối soát Kế toán & Thử nghiệm Chịu lỗi**.
   * Phân tích chuyên sâu insight kinh doanh cho `E1, E2, E3`.
2. **Đảm bảo Quy định Nộp bài Mục 4 Đề bài:**
   * Soạn trang mở đầu báo cáo gồm đầy đủ: **Mã nhóm (Nhóm 7), MSSV, Họ tên 4 thành viên**, kèm **Bảng phân công chi tiết qua cả 3 giai đoạn và đánh giá mức độ hoàn thành / % đóng góp của từng thành viên và toàn nhóm**.
   * Kiểm tra lần cuối toàn bộ gói nộp Moodle mang đúng định dạng tên quy định: **`7_23120141_23120180_23120241_23120331`** (gồm file Báo cáo PDF tổng kết, file Power BI `.pbix` chạy offline mượt và mã nguồn sạch).

---

## 4. Đầu ra bàn giao (Outputs)
* Bản vẽ Wireframe 4 trang Dashboard & UI Style Guide (Ngày 1–2).
* Tài liệu [`docs/data_quality_report.md`](../../docs/data_quality_report.md) đã cập nhật chuẩn xác + ảnh chụp log thực nghiệm lỗi thật + bảng kết quả chuẩn 13 SQL.
* Trang 4 Power BI hoàn chỉnh bàn giao cho Trực ghép vào file tổng.
* Bảng đánh giá thành viên & toàn nhóm + biên bản nghiệm thu gói nộp Moodle.

---

## 5. Tiêu chí hoàn thành (Done Definition)
* `docs/data_quality_report.md` không còn bất kỳ thông tin cũ hay mâu thuẫn nào so với code `dbt` hiện tại.
* Mọi con số hiển thị trên cả 4 trang Power BI được Phúc đối chiếu khớp với kết quả chạy 13 câu SQL trên PostgreSQL.
* Hồ sơ nộp bài đáp ứng 100% quy định hành chính tại Mục 4 của `cq_BI_PROJECT_LAB_2627.pdf`.
