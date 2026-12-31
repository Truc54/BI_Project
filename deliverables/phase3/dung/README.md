# Phase 3 · Phần C · Dương Viết Dũng (23120241)

Mở [Dung_Overview_24M.pbix](../../../powerbi/Dung_Overview_24M.pbix) trong Power BI Desktop. Trang **1. Overview & Growth** mặc định chọn năm 2023 để so sánh với năm 2022. Bộ lọc quận áp dụng cho **điểm đón**. Dữ liệu đã nhập sẵn để xem ngoại tuyến. Chỉ bấm Refresh khi nguồn PostgreSQL `localhost:5433/warehouse` của nhóm đã có đủ 24 tháng.

## Ghép trang

- **Dùng PBIX** — Chọn trang đầu trong bản của Dũng, bấm vào nền rồi Ctrl+A và Ctrl+C. Dán vào trang Overview trống 1920 × 1080 của file chung. Đặt nền `#F8FAFC`, bộ lọc cấp trang `dim_date[year]` gồm 2022 và 2023, slicer năm mặc định 2023. Giữ nguyên bảng `_Measures` và `Calendar Hierarchy`.
- **Dùng PBIP** — Khi ghép vào bản sao cùng mẫu, thay thư mục trang trống có cùng ID trong `*.Report/definition/pages/` bằng [thư mục trang PBIR](pages/fd96b417c3baa3b34824). Thư mục này chứa cấu hình trang và 15 visual, không chứa dữ liệu. Mở lại dự án và đối chiếu các mốc bên dưới. Chia sẻ tệp PBIX khoảng 400 MB riêng với nhóm.

## Demo trong Power BI Desktop

1. **C1** — Trên biểu đồ góc trái, dùng *Drill up* để xem quý và năm. Dùng *Expand all down one level* để mở lại từng tháng. Bật *Drill down* rồi chọn một tháng để xem ngày. Di chuột lên cột để xem số khách trung bình. Mẫu số là số chuyến có `passenger_count > 0`.
2. **C8** — Xem tổng doanh thu và tám khoản theo tháng ở bảng bên phải. Theo OD-02, `extra` của Vendor 1 có thể bao gồm phí ùn tắc hoặc sân bay. Lấy tổng từ `Total Revenue`. Cộng ngang tám khoản có thể đếm trùng.
3. **E4** — Chọn năm 2023, tháng January và tất cả quận. Doanh thu đạt **82.863.705,31 USD**, giảm **0,72%** so với tháng 12/2022 nhưng tăng **75,44%** so với tháng 1/2022. Số chuyến đạt **3.066.731**, lần lượt giảm **9,79%** và tăng **24,47%**. Xóa lọc tháng để xem cả năm.

Giữ một năm khi đọc KPI YoY. Năm 2022 không có kỳ gốc 2021 nên YoY để trống. Nếu xóa lọc năm, KPI YoY dùng toàn bộ khoảng ngày được chọn theo công thức chung. Dùng từng dòng tháng ở bảng E4 để so sánh theo tháng.

## Đối chiếu dữ liệu

| Phạm vi | Số chuyến | Lượt khách ghi nhận | Khách TB/chuyến | Doanh thu (USD) | USD/chuyến |
|---|---:|---:|---:|---:|---:|
| 2022 | 39.655.573 | 53.646.203 | 1,43 | 859.384.673,38 | 21,67 |
| 2023 | 38.310.128 | 50.706.835 | 1,39 | 1.090.378.894,00 | 28,46 |
| Cả kỳ | 77.965.701 | 104.353.038 | 1,41 | 1.949.763.567,38 | 25,01 |

Năm 2023 doanh thu tăng **26,88%** dù số chuyến giảm **3,39%**. Doanh thu bình quân tăng từ 21,67 lên 28,46 USD/chuyến. Đây là so sánh mô tả, chưa xác định nguyên nhân.

**Ngoại lệ tháng 12/2022.** Tổng cước gốc là −120.178.754,99 USD và tip là 188.307.347,69 USD. Hai nhóm dữ liệu ngày 14/12 của Vendor 2 có cước và tip trái dấu với độ lớn bất thường. Hai nhóm này có tổng tiền lần lượt 30,57 USD và 176,33 USD. Giữ nguyên dữ liệu gốc theo quy ước C8. Không suy ra hành vi trả tip từ tháng này.

[Bảng 24 tháng](doi_chieu_24_thang.csv) dùng dấu chấm thập phân. Các cột phần trăm dùng đơn vị phần trăm, ví dụ `75.44` tương ứng 75,44%. Ô trống là kỳ thiếu dữ liệu gốc. Chạy [SQL đối chiếu](doi_chieu_24_thang.sql) trên cơ sở dữ liệu có schema `dds` để tái lập kết quả.

Nguồn kiểm tra là `powerbi/dds_powerbi_11tables_24m.dump`, trong đó `agg_trips_daily_core` có 4.269.256 dòng tổng hợp theo ngày đón và các chiều. Bản dump chỉ chứa 8 chiều và 3 bảng tổng hợp. Việc nghiệm thu trực tiếp trên `fact_yellow_taxi_trip` cần kho DDS đầy đủ với ba truy vấn [C1](../../../tests/business_queries/q_c1_trips_passengers_by_date.sql), [C8](../../../tests/business_queries/q_c8_total_revenue_breakdown.sql) và [E4](../../../tests/business_queries/q_e4_period_comparison_yoy_mom.sql).

Khi mở lại bản Import, 17 measure × 24 tháng và 3 chỉ số C1 × 730 ngày đều khớp với dữ liệu tổng hợp ở độ chính xác hiển thị. Riêng tháng 1/2023, chọn Manhattan cho kết quả 2.715.348 chuyến và 61.071.394,41 USD. Cả ba bảng tổng hợp đều cho cùng số chuyến theo năm.
