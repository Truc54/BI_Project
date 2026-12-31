# Báo cáo tổng kết đồ án

## Biên dịch
- Trên máy: `cd report && tectonic main.tex`
- Overleaf: tải cả thư mục `report/` lên, chọn `main.tex` làm tệp chính (pdfLaTeX hoặc XeLaTeX).
- `report/main.pdf` được lưu trong git. Sửa tệp `.tex` hoặc ảnh thì biên dịch lại và commit cả PDF.
- `powerbi/Dashboard_Loc.pbix` (400 MB) lưu bằng Git LFS: cần cài `git-lfs` rồi chạy `git lfs pull` để tải tệp thật.

## Ai sửa tệp nào
| Tệp trong `chapters/` | Nội dung | Phụ trách |
|---|---|---|
| `00_phan_cong.tex` | Phân công, đánh giá mức độ hoàn thành | Cả nhóm |
| `01`, `02a`, `03d` | Tổng quan, chỉ số, kiểm thử | Phúc |
| `02b`, `02e`, `03b`, `04a` | Khái niệm, logic, quyết định, clean_view, lớp OLAP | Lộc |
| `02c`, `02d`, `03a` | Vật lý, đối chiếu, kiến trúc và Staging | Trực |
| `03c`, `04b` | DDS, Trang 1 | Dũng |
| `04c` | Trang 2 | Trực |
| `04d` | Trang 3 | Lộc |
| `04e` | Trang 4, **bản nháp do Lộc soạn, chờ Phúc xác nhận** | Phúc |
| `05_ket_luan.tex` | Kết luận | Lộc, cả nhóm rà |

## Ảnh cần bổ sung vào `figures/`
Còn thiếu `dashboard_trang1.png` (Dũng) và `dashboard_trang4.png` (Phúc). Chụp sau khi Refresh đủ 24 tháng, bộ lọc để "Tất cả". Có ảnh đúng tên thì khung "Chờ ảnh" tự được thay.

## Nội dung đã sửa trong phần của thành viên khác, cần chủ phần xác nhận
| Tệp | Thay đổi |
|---|---|
| `03d` (Phúc) | Cập nhật kết quả C2 đến C8 và E1 đến E5 theo đủ 24 tháng. Ví dụ C2 CMT tại Manhattan 27,6% (trước ghi 50,2%), C6 Queens 61,63 USD/chuyến (trước ghi 35 đến 40) |
| `02c` (Trực) | Viết lại theo đúng bảng dbt hiện hành: Fact 34 cột, 8 Dimension |
| `03a` (Trực) | Thêm block `run_dbt_transforms` trước `commit_watermark`, sửa cổng pgAdmin. Thứ tự DAG này đã có trên `main` |
| `03c` (Dũng) | `dim_date` 1.462 dòng, 8 chỉ mục, biến `ingestion_month` |
| `04e` (Phúc) | Nội dung E1, E2, E3 tính từ kho 24 tháng; mô tả biểu đồ theo `Dashboard.pbix` nhánh `phase3_Phuc` |
| `01` (Phúc) | Mở rộng phạm vi sang ba giai đoạn |
| `04b` (Dũng) | Rút gọn từ `bao_cao_phase3_phan_d.md` |
| `04a` (Phúc) | Bảng phép toán OLAP rút gọn từ `olap_traceability.md`; wireframe kết xuất từ tệp HTML |

### Đợt rà soát toàn văn ngày 31/12/2026
| Tệp | Thay đổi về nội dung |
|---|---|
| `01` (Phúc), `04b` (Dũng) | Chênh lệch cấu phần của Vendor 1: `extra` nhiều khả năng đã gộp phụ phí ùn tắc và phí sân bay (bình quân 2,72 so với 0,36 USD/chuyến của Vendor 2). Bản cũ ghi tổng tiền không gồm các phí này |
| `04b` (Dũng) | C1: ba ngày 22 đến 24/09/2023 đều thiếu bản ghi, không chỉ ngày 22 |
| `04c` (Trực) | Sửa mốc 4 giờ của Manhattan (10,9), khoảng của Queens (24,5 đến 33,0); giải thích lại 523 lượt trả; thêm lưu ý cự ly trung bình; bỏ kết luận về lịch bay |
| `02c` (Trực) | Ba bảng `agg_*` gọi là Fact tổng hợp thay cho Periodic Snapshot |
| `03a` (Trực) | Bốn schema khởi tạo, thêm block `has_pending_months`, "tính lũy đẳng" thay "tính bất biến" |
| `03c` (Dũng) | DDS là Dimensional Data Store; tên nhóm khách theo kho; bỏ mã QĐ3, QĐ4 |
| `03d` (Phúc) | Bảy kiểm thử tùy biến; phần chạy lại và phục hồi viết theo thiết kế và 9 kiểm thử đơn vị |

Bản báo cáo gốc trước khi tách chương nằm trong lịch sử git: `git show 7db1794:report/_goc/main_giai_doan_1_2.tex`.
