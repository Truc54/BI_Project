# NYC Yellow Taxi — UI Style Guide và hướng dẫn dựng Dashboard

**Owner:** Nguyễn Hồng Phúc (23120331) • Phase 3 • Thiết kế trước khi triển khai.

Mở `dashboard_wireframes.drawio` bằng diagrams.net / Draw.io Desktop. File có 4 trang chỉnh sửa độc lập; hình biểu đồ chỉ minh họa kiểu trình bày, không phải số liệu thật. File `nyc_yellow_taxi_theme.json` nhập trong Power BI Desktop qua View → Themes → Browse for themes.

## Hệ thống thiết kế

| Thành phần | Quy tắc |
|---|---|
| Canvas | 1280 × 720 (16:9), nền #F3F5F8 |
| Header | Nền #182638, tiêu đề trắng Segoe UI 16–18pt; slicer phía phải |
| KPI | 4–6 thẻ đồng cao; giá trị 17pt, nhãn 9pt; không chồng đơn vị |
| Visual | Nền trắng #FFFFFF, bo góc 12px, viền #DEE5ED; khoảng cách 12–16px |
| Tiêu đề visual | 11–12pt Semibold, mã câu C/E trước tên |
| Màu | #E9AC32 chính, #182638 đối sánh, #527FAF bổ trợ, #238D87 tăng, #EF4444 giảm |
| Số liệu | USD $#,0.00, đếm #,0, tỷ lệ 0.0% chart / 0.00% table; tốc độ mph, khoảng cách miles |
| Accessibility | Không chỉ dùng màu để báo tăng/giảm; hiện dấu và số, tooltip nêu mẫu số, period và đơn vị |

## Data binding, filter và interaction

Tất cả visual đọc **_Measures** của file nền `powerbi/Dashboard.pbix`, không Import Fact gốc và không đổi schema/measure. Giữ Date = 2022–2023 cho kết quả benchmark; các lựa chọn 2021 trong dimension chỉ hỗ trợ time intelligence.

| Trang | Slicer và tương tác | Visual và measure |
|---|---|---|
| 1 Overview | Year, Month, Borough | C1: Total Trips + Reported Passengers (Avg Passengers per Trip tooltip), drill calendar; C8: Total Revenue và 8 cấu phần; E4: Revenue/Trips MoM% & YoY% |
| 2 Spatial & Routes | Year, Month, Borough, Vendor; tắt Vendor → C7; kiểm tra ngữ nghĩa Borough của route (pickup) | E5a Shape Map theo zone, Pickup Trips/Dropoff Trips/Net Mobility Flow; C6 matrix vận hành quận; C2 Hourly Revenue, Pickup Trips theo Vendor và time; C7 Route Trips/Revenue theo O-D; E5b heatmap theo giờ × tháng |
| 3 Payment, Time & Segments | Year, Month, Borough, Payment; tắt Payment, Rate/Distance/Passenger → C4 | C3 Total Trips + Payment Share % theo payment; C4 Pickup/Dropoff Trips, Net Mobility Flow; C5 Total Trips, Reported Passengers, Revenue per Trip, Avg Distance (Miles) |
| 4 Fare & Revenue Drivers | Year, Month, Borough và Rate; tắt Month → E2 để giữ May & June; E2 luôn so cả 2022/2023 trừ khi người xem chủ động lọc năm | E1 Weighted Tip Ratio %, Avg Speed (mph), Total Trips; E2 Total Revenue + Daily Avg Revenue, Total Trips, Revenue per Trip, Avg Distance (Miles); E3 Total Trips + Revenue per Trip, 5 cấu phần avg/trip |

Các visual mobility dùng giờ/zone của sự kiện đón hoặc trả, không gán cột đón cho cả hai. C7 chỉ có route monthly grain; không drill đến ngày/giờ. Map phải dùng TopoJSON đúng khóa LocationID và loại vùng không có geometry khỏi bản đồ (vẫn giữ trong QA/matrix nếu phù hợp). Không dùng bản đồ giả trong báo cáo kết quả.

## Hướng dẫn triển khai Trang 4 (Phúc)

1. Sao chép `powerbi/Dashboard.pbix` thành file riêng của Phúc; mở bản sao. Import theme và tạo page `4. Fare & Revenue Drivers`. Giữ nguyên tất cả 36 measures; kiểm tra tên bảng/cột theo TMDL.
2. KPI: Total Revenue, Total Trips, Revenue per Trip, Weighted Tip Ratio %, Avg Speed (mph).
3. E1 combo: axis rate_description, columns Weighted Tip Ratio %, line Avg Speed (mph) secondary axis, tooltip Total Trips. Tooltip ghi tip chỉ thẻ hợp lệ, tốc độ là tổng distance/tổng giờ hợp lệ, không AVG các tỷ lệ.
4. E2 matrix/clustered bars: rows year và month_name (sort theo month), visual filter tháng 5, 6; values Total Revenue, Daily Avg Revenue, Total Trips, Revenue per Trip, Avg Distance (Miles). Total và daily revenue khác quy mô, tránh chung trục. Ghi chú 31 vs 30 ngày; kiểm định bằng benchmark trước khi kết luận.
5. E3: combo theo year_month: columns Total Trips, line Revenue per Trip. Line chart kế bên gồm Avg Base Fare per Trip, Avg Tip per Trip, Avg Surcharges per Trip, Avg Tolls per Trip, Avg Airport Fee per Trip. Thêm mốc tháng 12/2022 và 04/2023 như giả thuyết từ plan; xác minh bằng nguồn chính sách và benchmark. Không ép tổng cấu phần khớp doanh thu nguồn vì OD-02.
6. Bật tooltip, điều chỉnh interactions, kiểm tra 24 tháng, xuất Show as table cho E1/E2/E3 để đối soát CSV. Lưu PBIX bản sao, bàn giao Trực.

**Implementation update:** `powerbi/Dashboard.pbix` contains the approved V2 for all four pages at 1280x720. Native dark rounded slicers, white compact KPI cards with gold dots, and heatmap gradients verified. Month-to-E2 is disabled. E5a uses a zone matrix pending TopoJSON. C1 is monthly; full 24-month reconciliation remains pending. Historical PBIP intermediates were removed.
