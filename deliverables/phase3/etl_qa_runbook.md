# Phase 3 — Kịch bản kiểm thử ETL thực tế

Owner: Nguyễn Hồng Phúc • **PENDING thực nghiệm** (không phải biên bản PASS).

## G0 — Điều kiện tiên quyết
- Dũng/Trực đã sửa DAG để `load_stage → run_dbt_transforms → commit_watermark`; payload phải được giữ qua dbt, và lỗi stage/dbt phải ghi FAILED có error_message.
- Docker Engine đang chạy; môi trường thử nghiệm riêng, nguồn tháng thử nghiệm sẵn, không chạy lịch song song. Backup DB/volume trước thử nghiệm; không thay watermark hoặc gây lỗi trên DW dùng chung.
- Dùng `dashboard_rules.md` để đồng bộ schema theo lệnh Docker/dbt đã thống nhất. Không chạy full-refresh trong khi người khác đang dùng DB. Khi đủ 24 tháng, chạy dbt test và lưu log bao gồm WARN OD-02.
- Chốt tháng replay: một tháng đã có; tháng failure/recovery: một tháng chưa được commit. Với chế độ incremental hiện tại có logic tự chọn theo Watermark, không giả định việc đặt batch_month sẽ replay đúng tháng. Nếu chưa có chế độ replay được nhóm xác nhận, dùng bản sao DB và fixture do Dũng chuẩn bị, không chỉnh LSET trên DB chính.

## G1 — Chụp snapshot
Tại root repo, dùng PowerShell (thay target phù hợp từng ca):

```powershell
$target = '2022-01'
$run = Join-Path 'deliverables/phase3/evidence' (Get-Date -Format 'yyyyMMdd_HHmmss')
New-Item -ItemType Directory -Force $run | Out-Null
Get-Content -Raw deliverables/phase3/qa_snapshot.sql |
  docker compose exec -T postgres psql -X -U labuser -d warehouse -v ON_ERROR_STOP=1 -v "target_month=$target" |
  Tee-Object -FilePath (Join-Path $run '01_before.txt')
if ($LASTEXITCODE -ne 0) { throw 'Snapshot failed' }
```

Snapshot gồm watermark LSET/CET, batch log của tháng, Stage count, Fact count, distinct keys, total revenue, số chuyến study period. Cần lưu ảnh Mage UI và bảng SQL tương ứng với kết quả mỗi lần chạy. Không chụp thông tin mật.

## G2 — Idempotency
1. Chụp trước (G1). Xác nhận month đang tồn tại ở Stage/Fact.
2. Qua Mage UI, replay cùng tệp/tháng bằng chế độ replay được nhóm hỗ trợ; xác nhận chính xác source month trong stdout và log.
3. Chụp lại cùng truy vấn vào `02_after_replay.txt`; chạy dbt tests.
4. PASS khi Stage/Fact counts giữ nguyên, distinct key = Fact count, revenue giữ nguyên trong dung sai 0,01 USD, không có bản ghi trùng và watermark không bị lùi. Nếu chỉ chạy incremental tháng khác, chưa kiểm chứng idempotency.

## G3 — Failure & Recovery
Thực hiện trên môi trường riêng sau khi đồng đội sửa code. Dùng fault-injection **có kiểm soát**, ưu tiên Dũng/Trực cung cấp cờ giả lập lỗi có thể bật/tắt, không làm hỏng schema thực. Lỗi mất kết nối hoàn toàn có thể không ghi được log cho đến khi DB hồi phục, do đó chọn lỗi mà kết nối ghi log vẫn còn.

| Bước | Hành động | Bằng chứng/tiêu chí |
|---|---|---|
| F0 | Snapshot baseline, ghi lại batch id mới nhất và LSET | 03_before_failure.txt |
| F1 | Gây lỗi được kiểm soát tại load_stage | FAILED mới đúng batch, error_message có nội dung; stage transaction rollback; LSET không đổi |
| F2 | Tắt lỗi, chạy lại cùng tháng | SUCCESS, row count đúng, LSET chỉ commit sau dbt |
| F3 | Lặp lại với lỗi dbt trên tháng thử khác | FAILED mới đúng batch; LSET giữ nguyên; Stage có thể đã commit và cần replay an toàn |
| F4 | Tắt lỗi dbt và chạy lại | SUCCESS mới, không trùng Fact, đủ Stage→Fact, LSET tiến đúng CET |

Sau mỗi bước chạy snapshot như G1 với tên file mới (04_stage_failed, 05_recovered, 06_dbt_failed, 07_recovered). Ghi thời điểm, batch_id và target month; chụp màn hình Mage run + control tables. Không sửa log thủ công để đạt tiêu chí.

## G4 — Benchmark 24 tháng

```powershell
python deliverables/phase3/benchmark.py
```

Script SQL read-only, kiểm tra 24 source months, xuất 13 SQL gốc và E5b bổ sung thành CSV + manifest. `--allow-partial` chỉ dùng preview. Full acceptance còn yêu cầu đối soát số dòng nguồn, Stage, Fact và 3 aggregates; số tháng có mặt không phải bằng chứng đã nạp đủ số dòng.

Sau đó chạy:

```powershell
docker compose exec mage dbt test --project-dir /home/src/dbt --profiles-dir /home/src/dbt |
  Tee-Object -FilePath (Join-Path $run '08_dbt_test.txt')
```

Kiểm tra exit code và tổng PASS/WARN/ERROR, lưu kết quả assert_agg_facts_reconcile_with_fact. Không đổi severity WARN để che lỗi khác. Sau khi refresh PBIX đủ 24 tháng, export visual và hoàn thiện bảng `olap_traceability.md`.

## G5 — Bảng nghiệm thu

| Check | Kỳ vọng | Observed | Evidence | Status |
|---|---|---|---|---|
| Idempotency | Same month, counts & revenue unchanged | Chưa chạy | — | PENDING |
| Stage failure | FAILED + error, LSET unchanged | Chưa chạy | — | PENDING |
| Stage retry | SUCCESS, valid counts | Chưa chạy | — | PENDING |
| dbt failure | FAILED + error, LSET unchanged | Chưa chạy | — | PENDING |
| dbt retry | SUCCESS, LSET advanced, no duplicates | Chưa chạy | — | PENDING |
| 24 months + aggregates | Counts exact, revenue diff ≤ $0.01 | Chưa chạy | — | PENDING |
| Power BI | Match SQL at same grain and filter | Chưa chạy | — | PENDING |
