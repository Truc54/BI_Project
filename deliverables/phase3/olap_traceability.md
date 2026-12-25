# G5.2 — Lựa chọn phép toán OLAP cho 13 yêu cầu

Mô hình dùng 8 dimension + 3 Aggregate Fact để Import offline; chỉ drill đến grain vật lý tương ứng. Atomic Fact vẫn là nguồn đối soát trên PostgreSQL. Phép toán ghi theo hành vi thực tế của visual, không coi mọi Slicer đều lọc được mọi Aggregate Fact.

| Mã / Trang | Grain, nguồn aggregate | Visual và phép toán OLAP | Kiểm tra |
|---|---|---|---|
| C1 / 1 | Ngày đón → tháng → quý → năm; daily core | Roll-up từ ngày lên tháng/năm; Drill-down xuống ngày; Slice theo năm | Count chuyến, tổng khách, tỷ lệ có trọng số |
| C2 / 2 | Quận đón × vendor × ngày/giờ; mobility hourly | Dice theo quận/vend/thời gian; Pivot qua vendor; Drill-down hour | Hourly Revenue theo sự kiện pickup; không gán doanh thu cho dropoff |
| C3 / 3 | Quận đón × thanh toán × tháng; daily core | Pivot phương thức thành cột; Slice theo tháng; Dice borough/payment | Count, tỷ lệ theo tổng chuyến cùng quận/tháng |
| C4 / 3 | Thời điểm đón/trả × weekday × month; mobility hourly | Roll-up hour→daypart; Drill-down daypart→hour; Pivot weekday×month | Lượt đón/trả theo timestamp của chính sự kiện; tắt slicer payment |
| C5 / 3 | Passenger group × rate × distance; daily core | Dice ba chiều; Pivot rate/distance | Count, passengers, avg distance; không AVG các average |
| C6 / 2 | Borough → taxi zone; daily core + mobility hourly | Roll-up zone→borough; Drill-down borough→zone | KPI đón/trả theo zone sự kiện; revenue, fare/duration/distance theo đón |
| C7 / 2 | O-D directed pair × tháng; route monthly | Dice O-D/tháng; Slice year; rank top 10 sau filter | Giữ hướng tuyến, tắt vendor; không drill ngày/giờ |
| C8 / 1 | Tháng/năm; daily core | Roll-up tháng→năm; Pivot cấu phần doanh thu | Total Amount độc lập; OD-02 có thể làm tổng thành phần khác total |
| E1 / 4 | Rate code; daily core | Dice rate × borough/time; Pivot tip% và mph | Tip = sum valid tips/sum valid fare; speed = valid distance/valid hours |
| E2 / 4 | Năm × tháng 5,6; daily core | Slice May/June; Pivot hai tháng theo năm; Dice year/month | So tổng tháng với revenue/ngày (31 vs 30), chuyến và $/trip |
| E3 / 4 | Tháng; daily core | Roll-up ngày→tháng; Pivot 5 thành phần avg/trip | Đối chiếu count và $/trip; kiểm tra residual do OD-02 |
| E4 / 1 | Tháng; daily core | Roll-up ngày→tháng; Slice year; Pivot MoM/YoY | Prior period không có dữ liệu → blank, không 0; kiểm tra year context |
| E5 / 2 | Zone đón/trả và borough × hour × month; mobility hourly | Drill-down borough→zone trên map; Pivot heatmap hour×month; Dice borough/time | Map geometry key; tách E5a (zone) và E5b (heatmap); tổng đón/trả không cộng chung thành số chuyến |

## Quy trình đối chiếu SQL ↔ Power BI
1. Chốt đúng phiên bản semantic model, lần Refresh, phạm vi 2022–2023 và bộ lọc (bao gồm unknown keys).
2. Chạy `benchmark.py` sau khi có đủ dữ liệu; lưu manifest và CSV. E5b có file bổ sung riêng vì phần B trong SQL E5 chính đang comment.
3. Export dữ liệu visual (Show as table) cùng grain. Ghép theo khóa định danh chứ không theo nhãn hiển thị. Kiểm tra tập khóa, số dòng, số chuyến, số passenger và doanh thu; tỷ lệ so theo cùng mẫu số.
4. Count phải bằng tuyệt đối; đối với USD dùng sai lệch ≤0,01 tại precision xuất; tỷ lệ/tốc độ so sau khi thống nhất đơn vị và làm tròn. Ghi nhận mọi sai lệch, không tự gắn PASS.
5. Cần xác nhận E3: SQL dùng AVG một số cột trong khi DAX chia SUM / Total Trips. Nếu NULL xuất hiện, mẫu số có thể khác. Đề nghị nhóm thống nhất trước khi chỉnh SQL/DAX. Daily Avg Revenue DAX chỉ phù hợp với **tháng trọn vẹn**, tránh date filter một phần tháng.

## Biên bản đối soát
| Mã | CSV | Visual export | Grain/filter | Sai lệch | Trạng thái |
|---|---|---|---|---|---|
| C1–C8, E1–E5 | Chưa xuất | Chưa xuất | Chốt sau refresh | Chưa đo | PENDING |
