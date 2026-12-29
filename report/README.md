# Báo cáo tổng kết đồ án

## Biên dịch
- Trên máy: `cd report && tectonic main.tex`
- Overleaf: tải cả thư mục `report/` lên, chọn `main.tex` làm tệp chính (pdfLaTeX hoặc XeLaTeX).
- `*.pdf` nằm trong `.gitignore`, nên phải nộp hoặc gửi tệp PDF riêng.

## Ai sửa tệp nào
| Tệp trong `chapters/` | Nội dung | Phụ trách |
|---|---|---|
| `00_phan_cong.tex` | Phân công, đánh giá (cột % và nhận xét còn trống) | Cả nhóm |
| `01`, `02a`, `03d` | Tổng quan, chỉ số, kiểm thử | Phúc |
| `02b`, `02e`, `03b`, `04a` | Khái niệm, logic, quyết định, clean_view, lớp OLAP | Lộc |
| `02c`, `02d`, `03a` | Vật lý, đối chiếu, kiến trúc và Staging | Trực |
| `03c`, `04b` | DDS, Trang 1 | Dũng |
| `04c` | Trang 2, **chưa có nội dung** | Trực |
| `04d` | Trang 3 | Lộc |
| `04e` | Trang 4, **chưa có nội dung** | Phúc |
| `05_ket_luan.tex` | Kết luận | Lộc, cả nhóm rà |

Đầu tệp `04c` và `04e` có sẵn số liệu 24 tháng để đối chiếu. Viết xong thì xóa dòng `\phancho{...}`.

## Ảnh cần bổ sung vào `figures/`
`dashboard_trang1.png`, `dashboard_trang2.png`, `dashboard_trang3.png`, `dashboard_trang4.png`. Chụp sau khi Refresh đủ 24 tháng, bộ lọc để "Tất cả". Có ảnh đúng tên thì khung "Chờ ảnh" tự được thay.

## Nội dung đã sửa trong phần của thành viên khác, cần chủ phần xác nhận
| Tệp | Thay đổi |
|---|---|
| `03d` (Phúc) | Cập nhật kết quả C2 đến C8 và E1 đến E5 theo đủ 24 tháng. Ví dụ C2 CMT tại Manhattan 27,6% (trước ghi 50,2%), C6 Queens 61,63 USD/chuyến (trước ghi 35 đến 40) |
| `02c` (Trực) | Viết lại theo đúng bảng dbt hiện hành: Fact 34 cột, 8 Dimension |
| `03a` (Trực) | Thêm block `run_dbt_transforms` trước `commit_watermark`, sửa cổng pgAdmin. Thứ tự DAG này đang ở nhánh `phase3_Dung`, cần merge trước khi nộp |
| `03c` (Dũng) | `dim_date` 1.462 dòng, 8 chỉ mục, biến `ingestion_month` |
| `01` (Phúc) | Mở rộng phạm vi sang ba giai đoạn |
| `04b` (Dũng) | Rút gọn từ `bao_cao_phase3_phan_d.md` |
| `04a` (Phúc) | Bảng phép toán OLAP rút gọn từ `olap_traceability.md`; wireframe kết xuất từ tệp HTML |

Bản báo cáo gốc trước khi tách chương: `_goc/main_giai_doan_1_2.tex`.
