# Quy tắc Chung: Cập nhật Lược đồ Dữ liệu & Đồng bộ Thiết kế Dashboard (Phase 3)

Tài liệu này quy định **2 việc ngắn gọn bắt buộc** cho cả 4 thành viên trước và trong khi làm Dashboard Power BI để dữ liệu khớp 100% và 4 trang báo cáo nhìn như một sản phẩm thống nhất.

---

## 1. Bắt buộc Chạy Lại Dữ liệu (`dbt`) Do Lược đồ Đã Cập nhật

Lược đồ tầng `clean_view` và `dds` vừa được tinh chỉnh để chuẩn hóa cho Phase 3:
- Đã loại bỏ 4 cột dư thừa (`trip_record_count`, `speed_mph` trên Fact; `is_in_study_period` trên `dim_date`; `allows_electronic_tip` trên `dim_payment_type`).
- Giữ đúng mã gốc `VendorID` (`5, 6`) và `PaymentType` (`0`) thay vì gộp vào `-1`.
- Mở rộng `dim_date` về `2021-01-01` và bổ sung `days_in_month`, `year_month` (`dim_date`), `daypart_sort_order` (`dim_time`).
- Bổ sung **3 bảng Aggregate Fact** phục vụ Power BI: `dds.agg_trips_daily_core`, `dds.agg_mobility_hourly`, `dds.agg_route_monthly`.

### Các lệnh cần chạy ngay sau khi `git pull` (bật Docker trước):

```powershell
# 1. Cập nhật container mở cổng 5433 (giữ nguyên dữ liệu đã nạp)
docker compose up -d

# 2. Dựng lại toàn bộ view và bảng tầng dds theo lược đồ mới (--full-refresh để bỏ cột cũ trên Fact)
docker compose exec mage dbt run --full-refresh --project-dir /home/src/dbt --profiles-dir /home/src/dbt

# 3. Tạo lại 8 chỉ mục tối ưu trên bảng Fact
Get-Content sql/02_dds_indexes.sql | docker compose exec -T postgres psql -U labuser -d warehouse

# 4. Chạy kiểm thử xác nhận toàn bộ hệ thống PASS
docker compose exec mage dbt test --project-dir /home/src/dbt --profiles-dir /home/src/dbt
```
*(Nếu dùng Linux / macOS / Git Bash thì thay dòng số 3 bằng: `docker compose exec -T postgres psql -U labuser -d warehouse < sql/02_dds_indexes.sql`).*

---

## 2. Quy tắc Thiết kế Dashboard Đồng Nhất (Đơn giản – Dễ ghép bài)

### 2.1. Quy tắc Dữ liệu & Measure (Chống lỗi khi ghép 4 trang)
1. **Làm trên bản sao của cùng 1 file Power BI mẫu** do Trực gửi (`Dashboard.pbix` / `YellowTaxi_Base_Model.pbix`).
2. **Chỉ kéo số liệu từ bảng `_Measures`:** Không kéo trực tiếp các cột số thô từ 3 bảng `agg_*`.
3. **Không tự ý đổi tên bảng, tên cột hoặc sửa công thức Measure có sẵn.** Nếu cần thêm Measure mới, nhắn nhóm thống nhất để thêm vào file gốc.
4. **Kiểm soát Slicer:**
   - Bộ lọc dùng chung an toàn cho mọi trang: `dim_date` (`year`, `month_name`) và `dim_taxi_zone` (`borough`).
   - Nếu trang có biểu đồ không nối với Slicer riêng (ví dụ Slicer `dim_vendor` với biểu đồ Top 10 tuyến `C7`, hoặc Slicer `dim_payment_type` với biểu đồ Đón/Trả `C4`), vào **Format → Edit interactions** tắt lọc sang biểu đồ đó.

### 2.2. Quy tắc Bố cục Trang (Layout `16:9` chuẩn)
Mỗi trang giữ bố cục **3 tầng cố định từ trên xuống dưới**, tối đa **3–4 biểu đồ chính/trang** (không nhồi nhét quá nhiều visual nhỏ):
1. **Tầng 1 — Header (trên cùng):** Tên trang rõ ràng bên trái + Thanh Slicer lọc nhanh bên phải.
2. **Tầng 2 — Hàng KPI Cards:** 4–6 thẻ KPI tóm tắt các con số quan trọng nhất của trang, cùng chiều cao và căn đều khoảng cách.
3. **Tầng 3 — Thân trang (Biểu đồ & Bảng phân tích):** Sắp xếp từ tổng quan (bên trái / phía trên) sang chi tiết (bên phải / phía dưới), chừa khoảng cách đều nhau (`12–16px`) giữa các khung.

### 2.3. Quy tắc Màu sắc & Phông chữ (Chủ đề NYC Yellow Taxi)
- **Phông chữ duy nhất:** `Segoe UI`
  - Tiêu đề trang: `16–18 pt`, **Bold**
  - Tiêu đề từng biểu đồ: `11–12 pt`, **Semibold** *(ghi kèm mã câu hỏi gọn ở đầu, ví dụ: `C1. Sản lượng chuyến & hành khách theo thời gian`)*
  - Nội dung trục / nhãn số: `9–10 pt`, Regular
- **Bảng màu thống nhất 4 trang:**
  - **Màu chính (Vàng Taxi):** `#F7B731` *(dùng cho chỉ số chính như Doanh thu / Lượt đón)*
  - **Màu đối sánh (Xanh than / Xanh dương):** `#1E293B` hoặc `#3B82F6` *(dùng khi đặt cạnh vế thứ 2 như Số chuyến / Lượt trả)*
  - **Tăng trưởng / Dương (`> 0`):** `#10B981` (Xanh lá)
  - **Sụt giảm / Âm (`< 0`):** `#EF4444` (Đỏ)
  - **Màu nền:** Nền trang xám sáng `#F8FAFC`; nền từng khung visual màu trắng `#FFFFFF`, bo góc `8 px`, viền mảnh `#E2E8F0`.

### 2.4. Quy tắc Định dạng Con số
- **Tiền tệ (USD):** Có dấu `$` (`$#,0.00` cho đơn giá trung bình/chuyến; để tự động rút gọn `K` / `M` trên thẻ KPI và trục biểu đồ tổng).
- **Tỷ lệ (`%`):** `0.00%` trong bảng chi tiết, `0.0%` trên nhãn biểu đồ.
- **Số đếm (Chuyến, Hành khách):** Số nguyên có dấu phẩy ngăn cách hàng nghìn (`#,0`).
