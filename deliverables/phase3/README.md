# Phase 3 — Nguyễn Hồng Phúc (23120331)

## Bàn giao hiện tại

| Hạng mục | File | Trạng thái |
|---|---|---|
| B. Wireframe 4 trang | [dashboard_wireframes.drawio](dashboard_wireframes.drawio) | Thiết kế có thể chỉnh sửa, dữ liệu minh họa ký hiệu |
| B. UI Style Guide | [ui_style_guide.md](ui_style_guide.md) | Đã soạn, cần thống nhất với nhóm |
| B. Power BI theme | [nyc_yellow_taxi_theme.json](nyc_yellow_taxi_theme.json) | Extracted from the final V2 PBIX; navy/gold theme. |
| A1. QA report | [data_quality_report.md](../../docs/data_quality_report.md) | Đã cập nhật đặc tả, chờ kiểm thử thực |
| A2. Kịch bản ETL | [etl_qa_runbook.md](etl_qa_runbook.md), [qa_snapshot.sql](qa_snapshot.sql) | Sẵn sàng chạy khi DAG đã sửa và DB chạy |
| A3. SQL benchmark | [benchmark.py](benchmark.py), [q_e5b_hourly_heatmap.sql](q_e5b_hourly_heatmap.sql) | Script sẵn sàng, chưa có CSV kết quả thật |
| D. OLAP G5.2 | [olap_traceability.md](olap_traceability.md) | Đã soạn bảng 13 yêu cầu, chờ đối soát |
| C. Dashboard PBIX | [Dashboard.pbix](../../powerbi/Dashboard.pbix) | Approved V2 with revised matrix formatting across four pages; 97 visual containers. Full 24-month QA pending. |
| D2. Kiểm kê nguồn 24 tháng | [source_inventory_check.py](source_inventory_check.py), [source_inventory_check.csv](evidence/source_inventory_check.csv), [source_inventory_summary.json](evidence/source_inventory_summary.json) | **PASS giới hạn:** 24/24 footer, 77.966.324 dòng, byte length khớp Phase 1 |
| D2. Biên bản môi trường | [completion_status.md](completion_status.md) | Ghi nhận blockers thực tế; chưa nghiệm thu DW/PBIX |

## Blockers / lưu ý

- Docker Engine chưa khởi chạy trong kiểm tra local kể cả sau `docker desktop start --detach`. WSL trả `Wsl/E_ACCESSDENIED`. Chưa thể đo kết quả DW 24 tháng.
- DAG local tại commit `60a3a1d` vẫn commit watermark trước dbt; chờ sửa của Dũng/Trực. Không gán PASS cho Failure/Recovery.
- Final approved V2 is now `powerbi/Dashboard.pbix` (87,550,399 bytes); the original baseline can be recovered from Git commit `60a3a1d`. Import coverage: January-May 2022 plus 22 June trips. E5a uses a zone matrix pending TopoJSON. Prior Page 4 evidence is historical.
- E5b trong q_e5 gốc đang comment; tách query bổ sung để đảm bảo đủ cả hai phần E5.
- Kiểm tra E3 AVG vs SUM/COUNT và các visual dùng chung grain khi nghiệm thu; không sửa measure chuẩn của nhóm một mình.

## Checklist cuối Phase 3
- [ ] Nhóm duyệt wireframe và style.
- [ ] Hoàn thiện Page 4 Power BI trên bản sao, xác minh E1/E2/E3.
- [ ] Chạy dbt test, Idempotency, Failure & Recovery, lưu ảnh và snapshot.
- [ ] Xuất đủ 13 câu SQL + E5b trên 24 tháng, đối soát mọi trang.
- [ ] Tích hợp chương QA, wireframe, OLAP và insight đã kiểm chứng vào báo cáo.
- [ ] Nhóm xác nhận đóng góp thực tế của từng thành viên (không tự điền %).
- [ ] Kiểm tra gói nộp `7_23120141_23120180_23120241_23120331`, PDF không còn ??, PBIX mở offline.

## Bảng phân công và đánh giá (chờ xác nhận)

| Thành viên | MSSV | Phase 1 | Phase 2 | Phase 3 (theo plan) | Đóng góp thực tế |
|---|---|---|---|---|---|
| Lê Văn Lộc | 23120141 | Theo phase1_loc | Theo phase2_loc | DDS, LaTeX, Page 3 | Chờ nhóm xác nhận |
| Trần Lê Trung Trực | 23120180 | Theo phase1_truc | Theo phase2_truc | Stage log, Base model, GIS, Page 2, merge reports | Chờ nhóm xác nhận |
| Dương Viết Dũng | 23120241 | Theo phase1_dung | Theo phase2_dung | DAG, 24 tháng, Page 1 | Chờ nhóm xác nhận |
| Nguyễn Hồng Phúc | 23120331 | Theo phase1_phuc | Theo phase2_phuc | QA, wireframe, Page 4, OLAP, nghiệm thu | Chờ nhóm xác nhận |

## Final file cleanup

- The only PBIX in `powerbi/` is `Dashboard.pbix`. Old PBIP sources and intermediate PBIX files were removed; the PBIX remains editable in Desktop.
- The approved Draw.io file and preview are `dashboard_wireframes.drawio` and `dashboard_wireframes_preview.html`.
- Historical build scripts (`apply_page4_wireframe.py`, `apply_wireframes_v2.py`, `refine_wireframes_v2.py`) are retained as implementation history, not as runnable scripts against the cleaned folder. QA scripts and prior evidence remain unchanged.
