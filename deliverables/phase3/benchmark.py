"""Read-only Phase 3 benchmark. Run from any directory with Docker Compose up."""
import argparse
import csv
import datetime as dt
import io
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def query(sql: str) -> bytes:
    # Enforce a read-only session even if a supplied query accidentally mutates data.
    cmd = ["docker", "compose", "exec", "-T", "postgres", "psql", "-X",
           "-U", "labuser", "-d", "warehouse", "-q", "--csv",
           "-v", "ON_ERROR_STOP=1"]
    sql = "BEGIN READ ONLY;\n" + sql.rstrip() + "\nCOMMIT;\n"
    proc = subprocess.run(cmd, cwd=REPO, input=sql.encode("utf-8"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace"))
    return proc.stdout


def rows(data: bytes):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))


def month_keys():
    return {f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-partial", action="store_true",
                        help="Explicitly allow preview data; never counts as final QA.")
    args = parser.parse_args()
    try:
        preflight = query("""
          WITH stage_counts AS (
            SELECT source_file_month, count(*) AS stage_rows
            FROM stage.raw_yellow_tripdata GROUP BY 1
          ), fact_counts AS (
            SELECT source_file_month, count(*) AS fact_rows,
                   count(*) FILTER (WHERE is_in_study_period) AS study_trips
            FROM dds.fact_yellow_taxi_trip GROUP BY 1
          )
          SELECT coalesce(s.source_file_month, f.source_file_month)::text AS month,
                 coalesce(s.stage_rows, 0) AS stage_rows,
                 coalesce(f.fact_rows, 0) AS fact_rows,
                 coalesce(f.study_trips, 0) AS study_trips
          FROM stage_counts s FULL JOIN fact_counts f USING (source_file_month)
          ORDER BY 1;
        """)
    except (OSError, RuntimeError) as error:
        raise SystemExit(f"Benchmark preflight failed: {error}") from None
    data = rows(preflight)
    actual = {r["month"][:7] for r in data if int(r["fact_rows"]) > 0}
    counts_match = all(int(r["stage_rows"]) == int(r["fact_rows"]) for r in data)
    complete = month_keys() == actual and counts_match
    if not data or (not complete and not args.allow_partial):
        raise SystemExit(f"Expected source months 2022-01..2023-12 and matching Stage/Fact; "
                         f"found {sorted(actual)}, counts_match={counts_match}. "
                         "Wait for full load, or use --allow-partial for preview.")
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out = HERE / "benchmark_results" / stamp
    out.mkdir(parents=True)
    (out / "coverage.csv").write_bytes(preflight)
    # Save raw data exactly as returned by PostgreSQL CSV.
    files = sorted((REPO / "sql/business_queries").glob("q_*.sql"))
    if len(files) != 13:
        raise SystemExit(f"Expected 13 primary SQL scripts, found {len(files)}")
    files.append(HERE / "q_e5b_hourly_heatmap.sql")
    result = {"scope": "24 source months present, Stage=Fact" if complete else "PARTIAL PREVIEW",
              "warning": "Month presence is not proof of row completeness or visual reconciliation.",
              "source_months": sorted(actual), "stage_fact_counts_match": counts_match,
              "source_profile_expected_rows": 77966324,
              "fact_rows": sum(int(r["fact_rows"]) for r in data),
              "queries": []}
    failures = 0
    for path in files:
        try:
            raw = query(path.read_text(encoding="utf-8-sig"))
            target = out / (path.stem + ".csv")
            target.write_bytes(raw)
            count = len(rows(raw))
            result["queries"].append({"query": path.name, "status": "EXPORTED" if count else "EMPTY",
                                      "rows": count, "file": target.name})
            if not count:
                failures += 1
            print(f"{path.name}: {count} rows")
        except Exception as error:
            failures += 1
            result["queries"].append({"query": path.name, "status": "ERROR", "error": str(error)})
    (out / "manifest.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Evidence: {out}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
