# Phase 3 — Biên bản kiểm tra điều kiện hoàn tất C và D2

Ngày kiểm tra: 25/12/2026 (giờ Việt Nam). Owner: Nguyễn Hồng Phúc.

| Kiểm tra | Kết quả thực tế | Trạng thái |
|---|---|---|
| Kiểm kê 24 Parquet | Đọc metadata footer trực tiếp: 24/24 tệp, 77.966.324 dòng, byte length từng file khớp hồ sơ Phase 1 | PASS nguồn |
| Bảo toàn file nền PBIX | Copy sang powerbi/Phuc_Fare_Revenue_Drivers.pbix; hai file 87.459.298 bytes, SHA256 trùng 59C13AB9C4A973E1113E7A52F49EA55286F6ABB3C33BEA2204CD15499E6A4A6F | PASS sao lưu |
| Open report copy | Updated Desktop opened successfully; saved Page 4 report | PASS |
| Docker Engine | `docker desktop start --detach` báo Starting Docker Desktop, nhưng `docker desktop status` và `docker compose ps` vẫn không kết nối linux engine named pipe | BLOCKED |
| WSL | `wsl --list --verbose` trả Wsl/E_ACCESSDENIED trong môi trường thực thi | BLOCKED |
| DAG upstream | Local đang ở 60a3a1d, GitHub main kiểm tra cũng 60a3a1d9bdf61c3b07976d70e785ed65ec0125fe; watermark vẫn commit trước dbt | BLOCKED — chờ sửa của nhóm |
| dbt tests, 13 SQL, E5b | Không thể kết nối PostgreSQL trong Docker | NOT RUN |
| Idempotency / Failure / Recovery | Không thực nghiệm khi Docker chưa chạy và DAG chưa sửa | NOT RUN |
| E1/E2/E3 visuals | Saved 21 visual containers in the new wireframe PBIX (5 cards, 4 slicers, 4 charts/table, 8 text boxes). Native Desktop interactions verified; all slicers reset. [Evidence](evidence/page4_wireframe_verification.json). | DESIGN PASS - full 24-month QA pending |

**Phạm vi PASS nguồn:** tên file, độ dài và số dòng đọc từ Parquet footer khớp hồ sơ Phase 1; không phải đối soát checksum, nội dung từng dòng hay số dòng kho dữ liệu.

## Cách tiếp tục khi môi trường sẵn sàng

1. Cập nhật Power BI Desktop tới phiên bản đủ mới hoặc lấy file tương thích từ Trực; mở bản sao của Phúc, dựng visual theo `ui_style_guide.md`. Không thay đổi file nền của nhóm.
2. Mở Docker Desktop trực tiếp từ Windows, đợi Engine running; kiểm tra `docker compose ps`. Nếu vẫn lỗi WSL, người có quyền quản trị cần xử lý; không tự thay đổi thiết lập bảo mật hệ thống.
3. Pull bản mới chứa fix DAG của Dũng/Trực, xác nhận thứ tự stage → dbt → watermark và log FAILED; làm trên DB thử nghiệm.
4. Dùng `etl_qa_runbook.md`, chạy snapshot, dbt tests, idempotency/failure/recovery, sau đó benchmark 24 tháng và đối soát.
5. Chỉ cập nhật trạng thái PASS của từng ca khi tồn tại kết quả và bằng chứng thật. Không coi file PBIX bản sao hiện tại là Page 4 hoàn tất.

Source evidence: [source_inventory_check.csv](evidence/source_inventory_check.csv), [source_inventory_summary.json](evidence/source_inventory_summary.json).

## Final V2 handoff

`powerbi/Dashboard.pbix` is the canonical report (4 pages; verified ZIP and embedded DataModel). The baseline remains in Git. Historical checks above refer to removed intermediate copies; the final PBIX does not resolve the Docker, DAG or full 24-month QA blockers.

## Matrix formatting revision (25/12/2026)

- Desktop verified four pages and E2 showing four selected months with all six columns; missing 2023 data remains blank.
- Eight matrices have revised widths, typography and backgrounds; two heatmaps use conditional cell colors. C6 retains a horizontal scrollbar and hourly labels may be abbreviated. C8 share and the E5a Shape Map remain pending.
- Final canonical PBIX size: 87,550,399 bytes; archive integrity validated, embedded DataModel retained, and 97 report visual containers across four pages. No claim of full 24-month QA.
