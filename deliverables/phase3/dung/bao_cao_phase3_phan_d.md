# Kho dữ liệu đa chiều và phân tích tăng trưởng NYC Yellow Taxi giai đoạn 2022–2023

**Dương Viết Dũng · 23120241**  
Nhóm 7 · CSC12107 · Phase 3, phần D

Năm 2023, NYC Yellow Taxi ghi nhận **ít hơn 1.345.445 chuyến nhưng doanh thu cao hơn 230.994.220,62 USD** so với năm 2022. Doanh thu bình quân tăng từ 21,67 lên 28,46 USD/chuyến, bù được phần giảm do số chuyến đi xuống. Mức giảm số chuyến tập trung ở quý III và khác nhau giữa các quận đón khách.

Báo cáo trình bày cách tổ chức kho dữ liệu để kiểm tra kết quả trên ở nhiều cấp độ, từ số liệu cả năm đến từng ngày và khu vực. Ba câu hỏi trên trang [1. Overview & Growth](../../../powerbi/Dung_Overview_24M.pbix) lần lượt xem xét sản lượng và lượt khách (C1), các khoản tiền ghi nhận (C8) và tăng trưởng so với kỳ trước (E4).

## 1. Triển khai kho dữ liệu đa chiều DDS và tầng tổng hợp OLAP (G3.3)

### 1.1. Xác định đơn vị quan sát và phạm vi phân tích

Dữ liệu chuyến xe và danh mục vùng taxi được nạp vào schema `stage` của PostgreSQL. dbt chuẩn hóa dữ liệu tại `clean_view`, sau đó xây dựng các bảng chiều, bảng sự kiện chi tiết và ba bảng sự kiện tổng hợp trong `dds`. [Luồng xử lý Mage](../../../lab_project/pipelines/yellow_taxi_ingestion/metadata.yaml) đặt bước cập nhật mốc nạp thành công (`commit_watermark`) sau bước chạy mô hình và kiểm thử dbt. Khi dbt báo lỗi, mốc nạp cũ được giữ lại để có thể xử lý lại kỳ đó.

Trong [fact_yellow_taxi_trip](../../../dbt/models/marts/fact_yellow_taxi_trip.sql), một dòng tương ứng với một bản ghi chuyến xe của tệp nguồn. Khóa `trip_record_key` được tạo từ tháng tệp và số thứ tự dòng trong tệp. Cặp giá trị này cho phép truy vết bản ghi khi nạp lại cùng tệp. Hai dòng có nội dung nghiệp vụ giống nhau vẫn có thể có khóa khác nhau.

**Tháng tệp phục vụ nạp dữ liệu. Ngày đón khách quyết định kỳ báo cáo.** [Kết quả khảo sát nguồn](../../phase1/01_data_understanding/selected_data_profile_observed.md) ghi nhận 2.194 dòng có tháng đón khác tháng tệp. Vì vậy, các bảng tổng hợp chọn chuyến theo cờ `is_in_study_period`, ứng với thời điểm đón từ đầu ngày 01/01/2022 đến trước ngày 01/01/2024.

| Phạm vi | Số bản ghi |
|---|---:|
| Toàn bộ 24 tệp nguồn | 77.966.324 |
| Có thời điểm đón ngoài kỳ nghiên cứu | 623 |
| Thuộc kỳ phân tích C1, C8 và E4 | **77.965.701** |

Các chuyến có khoản tiền âm vẫn được giữ khi tính tổng tiền. Các cờ kiểm tra thời lượng, vận tốc và tỷ lệ tiền tip chỉ áp dụng cho chỉ tiêu tương ứng. Cách xử lý này giúp C1, C8 và E4 dùng chung tập chuyến, đồng thời giữ lại dấu vết để kiểm tra ngoại lệ tài chính.

### 1.2. Lựa chọn lược đồ hình sao

Bảng sự kiện chi tiết liên kết với tám bảng chiều qua 11 khóa tham chiếu logic. Ba chiều ngày, thời gian và vùng taxi cùng đóng hai vai trò đón và trả khách. Các [kiểm thử trong schema dbt](../../../dbt/models/marts/schema.yml) kiểm tra quan hệ giữa khóa ở bảng sự kiện và thành viên của từng chiều.

| Bảng chiều | Khóa trên bảng sự kiện | Nội dung phân tích |
|---|---|---|
| `dim_date` | `pickup_date_key`, `dropoff_date_key` | Ngày, tháng, quý, năm đón hoặc trả |
| `dim_time` | `pickup_time_key`, `dropoff_time_key` | Phút trong ngày và khung giờ |
| `dim_taxi_zone` | `pickup_zone_key`, `dropoff_zone_key` | Vùng taxi và quận ở hai đầu chuyến |
| `dim_vendor` | `vendor_key` | Nhà cung cấp dữ liệu |
| `dim_rate_code` | `rate_code_key` | Nhóm biểu giá |
| `dim_payment_type` | `payment_type_key` | Phương thức thanh toán |
| `dim_passenger_group` | `passenger_group_key` | Nhóm quy mô hành khách |
| `dim_distance_range` | `distance_range_key` | Khoảng quãng đường |

Với **Star Schema**, một lần nối đến `dim_date` đã cung cấp đủ bốn cấp năm, quý, tháng và ngày cho C1. Tương tự, bộ lọc quận có thể dùng trực tiếp thuộc tính `borough` của `dim_taxi_zone`. Trang tổng quan dùng vai trò **điểm đón**, nên một chuyến từ Manhattan đến Queens được tính vào Manhattan khi lọc theo quận.

Nếu dùng **Snowflake Schema**, nhóm có thể tách tháng, quý, năm và quận thành các bảng riêng để giảm lặp nhãn. Đổi lại, truy vấn từ chuyến đến năm hoặc quận cần đi qua nhiều quan hệ hơn. Hai danh mục ngày và vùng có quy mô nhỏ so với gần 78 triệu bản ghi chuyến, nên tiết kiệm dung lượng ở các nhãn này có giá trị hạn chế. Nhóm giữ các phân cấp trong cùng bảng chiều và giảm số dòng cần xử lý ở phía bảng sự kiện bằng các bảng tổng hợp theo nhu cầu phân tích.

### 1.3. Chiến lược tám chỉ mục

[Tập lệnh tạo chỉ mục](../../../sql/02_dds_indexes.sql) định nghĩa tám chỉ mục B-tree trên `dds.fact_yellow_taxi_trip`. Thứ tự cột trong chỉ mục ghép phản ánh cách truy vấn giới hạn dữ liệu theo nhóm và đi sâu vào từng nhóm.

| Chỉ mục | Cột theo thứ tự trong chỉ mục | Mục đích |
|---|---|---|
| `idx_fact_pickup_date_study` | `pickup_date_key` với `is_in_study_period = TRUE` | Tra cứu kỳ đón trong phạm vi nghiên cứu cho C1, C8, E4 |
| `idx_fact_dropoff_date` | `dropoff_date_key` | Giới hạn ngày trả khách cho C4, C6 |
| `idx_fact_route_zones` | `pickup_zone_key`, `dropoff_zone_key` | Tra cứu tuyến có hướng cho C7 |
| `idx_fact_pickup_zone` | `pickup_zone_key` | Lọc riêng vùng đón cho C2, C3, E5 |
| `idx_fact_vendor_payment` | `vendor_key`, `payment_type_key` | Phân tích phương thức thanh toán theo nhà cung cấp cho C2, C3 |
| `idx_fact_rate_code` | `rate_code_key` | Lọc biểu giá cho C5, E1 |
| `idx_fact_passenger_distance` | `passenger_group_key`, `distance_range_key` | Đối chiếu nhóm khách và quãng đường cho C5 |
| `idx_fact_pickup_time` | `pickup_time_key` | Giới hạn thời gian đón trong ngày cho C4, E5 |

Chỉ mục ngày đón có điều kiện chỉ loại 623 dòng ngoài kỳ. Lợi ích tiềm năng chủ yếu đến từ việc chọn khoảng ngày hẹp. Với truy vấn toàn kỳ, PostgreSQL vẫn có thể chọn quét tuần tự. Chỉ mục vùng đón đơn cũng trùng cột đầu của chỉ mục tuyến. Để quyết định có nên duy trì cả hai, cần so sánh kế hoạch `EXPLAIN (ANALYZE, BUFFERS)` với chi phí lưu trữ và cập nhật chỉ mục khi nạp.

Sau khi tạo lại bảng chi tiết, cần chạy lại tập lệnh chỉ mục riêng. Trong chế độ Import, Power BI xử lý thao tác lọc trên dữ liệu đã nhập. Vì vậy, số dòng giảm ở tầng tổng hợp dưới đây đo quy mô dữ liệu, chưa cho biết thời gian phản hồi của dashboard.

### 1.4. Ba bảng sự kiện tổng hợp phục vụ OLAP

Mỗi bảng tổng hợp lưu một dòng cho mỗi tổ hợp giá trị chiều xuất hiện trong dữ liệu. dbt dựng cả ba dưới dạng bảng vật lý. Power BI nhập tám bảng chiều và ba bảng tổng hợp, còn bảng chi tiết được giữ ở PostgreSQL để truy vết và đối soát.

| Bảng | Mức chi tiết của một dòng | Số dòng thực tế | Giảm so với số chuyến trong kỳ |
|---|---|---:|---:|
| [agg_trips_daily_core](../../../dbt/models/marts/agg_trips_daily_core.sql) | Ngày đón × vùng đón × nhà cung cấp × biểu giá × thanh toán × nhóm khách × khoảng cách | 4.269.256 | 94,52% |
| [agg_mobility_hourly](../../../dbt/models/marts/agg_mobility_hourly.sql) | Ngày × giờ × vùng × nhà cung cấp | 4.823.189 | 93,81% |
| [agg_route_monthly](../../../dbt/models/marts/agg_route_monthly.sql) | Tháng đón × vùng đón × vùng trả | 578.821 | 99,26% |

**Theo ngày.** C1, C8 và E4 đều dùng `agg_trips_daily_core`. Bảng còn đủ chi tiết để xem từng ngày và lọc quận. Số chuyến được tính bằng `SUM(trip_count)`. Đếm số dòng của bảng này sẽ chỉ cho ra số tổ hợp chiều có phát sinh chuyến. Trung bình mỗi dòng đại diện cho 18,26 chuyến.

**Theo giờ.** Mô hình tính lượt đón và lượt trả theo thời điểm, địa điểm tương ứng rồi ghép bằng `FULL OUTER JOIN`. Ví dụ, một chuyến đón lúc 23 giờ và trả lúc 0 giờ hôm sau đóng góp vào hai ô thời gian khác nhau. Doanh thu chỉ ghi ở phía đón để tránh tính hai lần.

**Theo tuyến.** Mô hình giữ thứ tự điểm đầu và điểm cuối, nên chiều đi và chiều về là hai tuyến khác nhau. Bảng này phù hợp để xếp hạng tuyến theo tháng. Do không còn khóa nhà cung cấp, bảng không thể trả lời câu hỏi về từng nhà cung cấp trên một tuyến.

Ba bảng mô tả cùng tập chuyến. Nối trực tiếp chúng theo ngày hoặc vùng có thể nhân số dòng do mức chi tiết khác nhau. Khi tổng hợp lên năm, cần cộng lại từng tử số và mẫu số trước khi chia. Chẳng hạn, một ngày có 20 chuyến khai báo số khách không thể có trọng số ngang với một ngày có hơn 100.000 chuyến khai báo.

## 2. Phân tích kinh doanh trên trang Overview & Growth (G5.2)

### 2.1. Đối chiếu các chỉ tiêu toàn kỳ

Sáu thẻ KPI trên trang tổng quan dùng cùng bộ lọc năm, tháng và quận đón. Năm 2023 được chọn mặc định để thẻ tăng trưởng doanh thu có đủ năm gốc 2022. Bảng dưới đây tổng hợp từ [dữ liệu đối chiếu 24 tháng](doi_chieu_24_thang.csv) và số chuyến khai báo hành khách trong bảng tổng hợp ngày.

| Chỉ tiêu | 2022 | 2023 | Cả kỳ |
|---|---:|---:|---:|
| Số chuyến | 39.655.573 | 38.310.128 | 77.965.701 |
| Chuyến ghi nhận số khách lớn hơn 0 | 37.523.926 | 36.417.767 | 73.941.693 |
| Lượt khách ghi nhận | 53.646.203 | 50.706.835 | 104.353.038 |
| Khách bình quân trên chuyến có khai báo | 1,43 | 1,39 | 1,41 |
| Doanh thu (USD) | 859.384.673,38 | 1.090.378.894,00 | 1.949.763.567,38 |
| Doanh thu bình quân (USD/chuyến) | 21,67 | 28,46 | 25,01 |

Doanh thu năm 2023 tăng **26,88%**, số chuyến giảm **3,39%** và lượt khách ghi nhận giảm **5,48%**. Vì doanh thu bằng số chuyến nhân với doanh thu bình quân mỗi chuyến, có thể tách phần thay đổi do sản lượng và phần thay đổi do mức thu bình quân bằng cách lần lượt thay từng đại lượng.

| Bước tính | Chênh lệch doanh thu (USD) |
|---|---:|
| Thay số chuyến năm 2022 bằng số chuyến năm 2023, giữ nguyên mức thu bình quân năm 2022 | −29.157.435,50 |
| Áp dụng mức thu bình quân năm 2023 trên 38.310.128 chuyến | +260.151.656,12 |
| **Chênh lệch thực tế giữa hai năm** | **+230.994.220,62** |

Phép tính dùng số bình quân chưa làm tròn. Mức thu bình quân tăng **31,33%** là yếu tố số học giải thích tăng trưởng. Chỉ tiêu này bao gồm nhiều khoản ngoài cước gốc và thay đổi theo cơ cấu chuyến. Muốn xác định riêng tác động của biểu giá, cần so sánh các chuyến tương đồng về tuyến, quãng đường và loại giá.

### 2.2. C1 — Số chuyến giảm tập trung ở giai đoạn nào?

Biểu đồ C1 dùng cột cho số chuyến và đường cho lượt khách ghi nhận. Hai trục tung có đơn vị riêng nên cần đọc giá trị theo từng trục. Phép **Roll-up** cộng số chuyến và lượt khách từ ngày lên tháng, quý và năm. So sánh cùng quý giữa hai năm giúp nhận diện giai đoạn đóng góp nhiều nhất vào mức giảm cả năm.

| Quý | Chuyến 2022 | Chuyến 2023 | Thay đổi cùng kỳ | Lượt khách ghi nhận 2023 |
|---|---:|---:|---:|---:|
| I | 9.071.207 | 9.384.394 | +3,45% | 12.400.399 |
| II | 10.745.886 | 10.109.172 | −5,93% | 13.448.657 |
| III | 9.510.841 | 8.578.035 | **−9,81%** | 11.422.684 |
| IV | 10.327.639 | 10.238.527 | −0,86% | 13.435.095 |

Quý III giảm 932.806 chuyến, tương đương **69,33% mức giảm ròng cả năm**. Cả ba tháng trong quý đều giảm so với cùng kỳ, từ 8,42% trong tháng 7 đến 10,59% trong tháng 9. Sang quý IV, số chuyến đã gần bằng cùng kỳ năm trước.

Phép **Drill-down** theo nhánh **2023 → quý III → tháng 9 → ngày 22/09** giúp kiểm tra một điểm bất thường. Trong 2.846.741 chuyến tháng 9, ngày 22/09 chỉ ghi nhận 4.633 chuyến. Chỉ 20 chuyến trong ngày có số khách lớn hơn 0, tương ứng 0,43%, thấp hơn nhiều so với 94,84% trên toàn kỳ. Tổng lượt khách ghi nhận ngày đó là 34, nên giá trị bình quân trên biểu đồ là 34 / 20 = 1,70 khách/chuyến.

Ví dụ này cho thấy vì sao [chỉ tiêu bình quân C1](../../../tests/business_queries/q_c1_trips_passengers_by_date.sql) dùng số chuyến có khai báo làm mẫu số. Trước khi diễn giải mức giảm lượt khách ngày 22/09 là biến động nhu cầu, cần kiểm tra độ đầy đủ của dữ liệu ngày đó theo nhà cung cấp.

### 2.3. C8 — Những khoản nào tạo nên số tiền ghi nhận?

C8 dùng ma trận theo năm–tháng để đặt tổng tiền và tám khoản ghi nhận cạnh nhau. Phép **Slice** theo năm giúp so sánh quy mô từng khoản. Khi một khoản biến động mạnh, đọc các dòng tháng trong năm đó giúp xác định kỳ cần kiểm tra.

| Khoản tiền | 2022 (USD) | 2023 (USD) | So với tổng tiền 2023 |
|---|---:|---:|---:|
| Cước gốc | 410.938.535,31 | 747.898.324,92 | 68,59% |
| Tiền tip ghi nhận | 286.907.494,20 | 134.938.323,42 | 12,38% |
| Phụ phí ùn tắc | 87.350.321,55 | 83.792.395,75 | 7,68% |
| Phí cầu đường | 21.266.316,53 | 22.592.771,77 | 2,07% |
| Phí sân bay | 3.729.871,75 | 5.182.552,70 | 0,48% |
| Phụ phí cải thiện dịch vụ | 12.536.126,10 | 37.522.815,10 | 3,44% |
| Phụ phí khác | 39.954.668,92 | 59.612.811,45 | 5,47% |
| Thuế MTA | 19.383.943,17 | 18.604.041,49 | 1,71% |
| **Tổng tiền theo `total_amount`** | **859.384.673,38** | **1.090.378.894,00** | **100,00%** |

**Vì sao tám tỷ lệ có thể cộng thành hơn 100%?** Năm 2023, cộng ngang tám khoản thu được 1.110.144.036,60 USD, cao hơn tổng tiền ghi nhận **19.765.142,60 USD**. [Khảo sát nguồn ở Phase 1](../../phase1/01_data_understanding/selected_data_profile_observed.md) cho thấy trong nhóm bản ghi của Vendor 1 có `payment_type ≠ 0`, 94,6% có chênh lệch giữa tổng tiền và tổng các khoản. Dạng chênh lệch phù hợp với giả thuyết `extra` đã bao gồm phụ phí ùn tắc hoặc sân bay.

Theo quy ước OD-02, [truy vấn C8](../../../tests/business_queries/q_c8_total_revenue_breakdown.sql) lấy doanh thu từ `SUM(total_amount)` và tính riêng từng khoản. Ma trận giữ được chênh lệch này, trong khi biểu đồ cơ cấu 100% sẽ khiến người đọc hiểu rằng các khoản loại trừ lẫn nhau.

**Ngoại lệ tháng 12/2022.** Tháng này có tổng cước gốc −120.178.754,99 USD và tiền tip 188.307.347,69 USD. Khi xem chi tiết ngày 14/12/2022 theo Vendor 2, hai dòng tổng hợp có cước và tip lớn bất thường, gần như triệt tiêu lẫn nhau.

| Số chuyến trong nhóm | Cước gốc (USD) | Tip ghi nhận (USD) | Tổng tiền ghi nhận (USD) |
|---:|---:|---:|---:|
| 5 | −133.391.361,87 | 133.391.375,94 | 30,57 |
| 7 | −44.463.664,23 | 44.463.810,91 | 176,33 |

Tổng tip cả năm 2023 thấp hơn năm 2022 **52,97%**. Tuy nhiên, nếu cùng giới hạn ở tháng 1–11 của mỗi năm, tổng tip tăng từ 98.600.146,51 lên 123.062.975,71 USD, tương ứng **+24,81%**. Việc đổi chiều kết quả cho thấy so sánh tiền tip cả năm rất nhạy với tháng 12/2022. Báo cáo giữ nguyên KPI đủ 12 tháng và chỉ dùng phép so sánh 11 tháng để kiểm tra độ nhạy. Dữ liệu hiện có chưa đủ để kết luận hành khách giảm mức trả tip.

### 2.4. E4 — Tăng trưởng có diễn ra đều trong năm?

E4 so sánh kỳ hiện tại với tháng liền trước (MoM) và cùng tháng năm trước (YoY). Mỗi tỷ lệ bằng chênh lệch chia cho giá trị kỳ gốc. [Các measure DAX](../../../plans/phase3/measures_setup.tmdl) dịch khoảng ngày bằng `DATEADD`. [Truy vấn SQL đối chiếu](doi_chieu_24_thang.sql) dùng `LAG` với độ trễ 1 và 12 trên chuỗi đủ 24 tháng liên tiếp, trước khi lọc năm hiển thị. Tháng 1/2022 thiếu kỳ gốc MoM và cả năm 2022 thiếu kỳ gốc YoY, nên các ô tương ứng để trống.

![Tăng trưởng doanh thu và số chuyến từng tháng năm 2023 so với cùng tháng năm 2022](tang_truong_yoy_2023.svg)

*Hình 1. Hai chuỗi tăng trưởng dùng chung trục phần trăm. Mỗi điểm so sánh cùng một tháng giữa hai năm. Nguồn tính toán từ [bảng đối chiếu 24 tháng](doi_chieu_24_thang.csv).*

Doanh thu tăng so với cùng kỳ trong **12/12 tháng**, còn số chuyến chỉ tăng trong **tháng 1 và tháng 11**. Bốn tháng dưới đây minh họa sự khác nhau giữa biến động ngắn hạn và tăng trưởng cùng kỳ.

| Tháng | Số chuyến | MoM chuyến | YoY chuyến | Doanh thu (USD) | MoM doanh thu | YoY doanh thu |
|---|---:|---:|---:|---:|---:|---:|
| 01/2023 | 3.066.731 | −9,79% | +24,47% | 82.863.705,31 | −0,72% | +75,44% |
| 07/2023 | 2.907.093 | −12,10% | −8,42% | 83.050.030,30 | −13,61% | +22,05% |
| 10/2023 | 3.522.269 | +23,73% | −4,17% | 102.749.077,92 | +21,19% | +25,66% |
| 12/2023 | 3.376.527 | +1,10% | −0,68% | 96.371.223,25 | +0,56% | +15,46% |

Tháng 1/2023 có doanh thu thấp hơn tháng 12/2022 (83.466.471,48 USD), nhưng cao hơn đáng kể so với tháng 1/2022 (47.231.556,17 USD). Mức tăng 75,44% vì thế cần được đọc cùng mức nền thấp của tháng 1/2022. Tháng 10/2023 đạt doanh thu cao nhất năm dù số chuyến vẫn thấp hơn cùng kỳ 4,17%. Ở cấp năm, mức tăng 26,88% được tính lại từ tổng tiền của hai năm để mỗi tháng có trọng số theo quy mô doanh thu kỳ gốc.

### 2.5. Slice theo quận đón — Manhattan và Queens

Giữ nguyên phạm vi thời gian và lần lượt chọn Manhattan, Queens trên bộ lọc `borough` cho phép so sánh cùng một bộ chỉ tiêu giữa hai địa bàn. Tỷ lệ YoY trong bảng được tính riêng cho từng quận so với năm 2022.

| Quận đón | Chuyến 2023 | YoY chuyến | Doanh thu 2023 (USD) | YoY doanh thu | USD/chuyến |
|---|---:|---:|---:|---:|---:|
| Manhattan | 33.806.169 | −4,18% | 801.950.673,12 | +24,20% | 23,72 |
| Queens | 3.761.524 | +8,93% | 262.533.951,21 | +44,14% | 69,79 |

Manhattan chiếm 88,24% số chuyến và 73,55% doanh thu năm 2023. Riêng quận này giảm 1.475.210 chuyến, lớn hơn mức giảm ròng toàn hệ thống. Queens tăng 308.276 chuyến, bù một phần mức giảm tại Manhattan. Với 9,82% số chuyến, Queens tạo ra 24,08% doanh thu.

Kết quả gợi ý hai hướng kiểm tra tiếp theo. Tại Manhattan, nên phân tích số chuyến theo tháng và vùng đón để xác định nơi tập trung phần sụt giảm. Tại Queens, cần phân tổ theo quãng đường và biểu giá trước khi lý giải mức thu 69,79 USD/chuyến. Tổng tiền ghi nhận chưa trừ chi phí vận hành nên chưa thể dùng để xếp hạng lợi nhuận giữa các quận.

## 3. Đối soát và giới hạn kiểm chứng

Kết quả dưới đây được tính trực tiếp từ bản sao lưu [dds_powerbi_11tables_24m.dump](../../../powerbi/dds_powerbi_11tables_24m.dump). Với bảng theo giờ, doanh thu được cộng theo thời điểm đón. Lượt trả được kiểm tra riêng trên toàn bộ ngày trả có trong bảng.

| Nguồn | Số chuyến đón | Doanh thu (USD) |
|---|---:|---:|
| Tổng hợp ngày | 77.965.701 | 1.949.763.567,38 |
| Tổng hợp giờ | 77.965.701 | 1.949.763.567,38 |
| Tổng hợp tuyến tháng | 77.965.701 | 1.949.763.567,38 |

Cả ba bảng khớp về số chuyến và doanh thu. Tổng lượt trả theo giờ cũng bằng 77.965.701. [Kết quả đối chiếu trang Power BI](README.md) ghi nhận 17 chỉ tiêu theo 24 tháng và ba chỉ tiêu C1 theo 730 ngày khớp với dữ liệu tổng hợp ở độ chính xác hiển thị.

Bản sao lưu gồm tám bảng chiều và ba bảng tổng hợp, thiếu bảng chi tiết `fact_yellow_taxi_trip` và dữ liệu `stage`. Vì vậy, kết quả trên xác nhận tính nhất quán giữa các bảng tổng hợp và báo cáo. Việc xác nhận từng bảng với dữ liệu chi tiết cần kho đầy đủ và các kiểm thử sau.

- [Đối chiếu 24 tháng nguồn](../../../dbt/tests/marts/assert_phase3_source_24_months.sql) kiểm tra số dòng từng tháng tệp theo kết quả khảo sát ban đầu.
- [Đối chiếu toàn kỳ](../../../dbt/tests/marts/assert_agg_facts_reconcile_with_fact.sql) yêu cầu số chuyến khớp tuyệt đối và chênh lệch doanh thu không vượt quá 0,01 USD.
- [Đối chiếu từng tháng](../../../dbt/tests/marts/assert_phase3_aggregates_by_month.sql) kiểm tra số chuyến và doanh thu theo tháng đón, đồng thời kiểm tra lượt trả theo tháng trả. Kiểm tra theo tháng giúp phát hiện trường hợp lệch kỳ nhưng tổng năm vẫn đúng.

## 4. Kết luận

Trên trang tổng quan, 4.269.256 dòng tổng hợp theo ngày vẫn cho phép phân tích 77.965.701 chuyến đến cấp ngày và quận đón. Kết quả nổi bật nhất là mức thu bình quân tăng đủ để bù số chuyến sụt giảm. Hai chỉ tiêu cần được theo dõi riêng khi đánh giá hoạt động, đặc biệt ở Manhattan, nơi doanh thu tăng 24,20% trong khi số chuyến giảm 4,18%.

Với dữ liệu này, hai việc cần ưu tiên trước khi đưa ra khuyến nghị vận hành là kiểm tra độ đầy đủ của số khách trong các ngày bất thường và truy vết các khoản cước, tip trái dấu ngày 14/12/2022. Hai trường hợp cho thấy tổng tiền hoặc số chuyến có thể khớp giữa các bảng trong khi từng chỉ tiêu thành phần vẫn cần được kiểm tra.

## Phụ lục. Tái lập số liệu phân tích

[SQL đối chiếu 24 tháng](doi_chieu_24_thang.sql) tái lập các chỉ tiêu C1, C8 và E4 trên bảng tổng hợp ngày. Khi có bảng chi tiết, có thể so sánh với truy vấn gốc [C1](../../../tests/business_queries/q_c1_trips_passengers_by_date.sql), [C8](../../../tests/business_queries/q_c8_total_revenue_breakdown.sql) và [E4](../../../tests/business_queries/q_e4_period_comparison_yoy_mom.sql).

Truy vấn PostgreSQL dưới đây bổ sung các mức năm, quý, tháng, ngày và quận đón. Mỗi dòng kết quả thuộc một cấp tổng hợp. Khi tính lại một chỉ tiêu cần chọn đúng cấp để tránh cộng trùng.

```sql
SELECT CASE
           WHEN GROUPING(z.borough) = 0 THEN 'borough'
           WHEN GROUPING(d.full_date) = 0 THEN 'day'
           WHEN GROUPING(d.year_month) = 0 THEN 'month'
           WHEN GROUPING(d.quarter) = 0 THEN 'quarter'
           ELSE 'year'
       END AS report_level,
       d.year, d.quarter, d.year_month, d.full_date, z.borough,
       SUM(a.trip_count) AS trips,
       SUM(a.reported_passenger_trips) AS reported_trips,
       SUM(a.passenger_sum) AS passengers,
       ROUND(SUM(a.passenger_sum)::numeric
             / NULLIF(SUM(a.reported_passenger_trips), 0), 2) AS avg_passengers,
       ROUND(SUM(a.total_amount_sum), 2) AS revenue,
       ROUND(SUM(a.total_amount_sum)
             / NULLIF(SUM(a.trip_count), 0), 2) AS revenue_per_trip
FROM dds.agg_trips_daily_core AS a
JOIN dds.dim_date AS d ON d.date_key = a.pickup_date_key
JOIN dds.dim_taxi_zone AS z ON z.zone_key = a.pickup_zone_key
GROUP BY GROUPING SETS (
    (d.year),
    (d.year, d.quarter),
    (d.year, d.quarter, d.year_month),
    (d.year, d.quarter, d.year_month, d.full_date),
    (d.year, z.borough)
)
ORDER BY d.year, report_level, d.quarter, d.year_month, d.full_date, z.borough;
```

Truy vấn sau xác định hai nhóm bất thường ở C8. Ngưỡng 10 triệu USD chỉ phục vụ tra cứu trong ngày đã chọn, không được dùng để loại dữ liệu khỏi KPI.

```sql
SELECT daily_core_key, trip_count, fare_amount_sum,
       tip_amount_sum, total_amount_sum
FROM dds.agg_trips_daily_core
WHERE pickup_date_key = 20221214
  AND vendor_key = 2
  AND fare_amount_sum < -10000000
  AND tip_amount_sum > 10000000
ORDER BY trip_count;
```
