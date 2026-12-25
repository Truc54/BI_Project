"""Validate actual Parquet source footers against Phase 1 inventory (stdlib only).

This checks file names, lengths and metadata row counts, not row contents or
warehouse ingestion. Parquet FileMetaData uses Thrift Compact Protocol.
"""
import csv
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class CompactReader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def byte(self):
        if self.pos >= len(self.data):
            raise ValueError("Unexpected end of metadata")
        val = self.data[self.pos]
        self.pos += 1
        return val

    def varint(self):
        val = 0
        for shift in range(0, 70, 7):
            b = self.byte()
            val |= (b & 127) << shift
            if b < 128:
                return val
        raise ValueError("Invalid compact varint")

    def integer(self):
        val = self.varint()
        return (val >> 1) ^ -(val & 1)

    def advance(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise ValueError("Invalid compact metadata length")
        self.pos += n

    def fields(self):
        last = 0
        while True:
            header = self.byte()
            kind = header & 15
            if kind == 0:
                return
            delta = header >> 4
            field = last + delta if delta else self.integer()
            last = field
            yield field, kind

    def skip(self, kind, collection=False):
        if kind in (1, 2):
            if collection:
                self.byte()
        elif kind == 3:
            self.advance(1)
        elif kind in (4, 5, 6):
            self.varint()
        elif kind == 7:
            self.advance(8)
        elif kind == 8:
            self.advance(self.varint())
        elif kind in (9, 10):
            header = self.byte()
            size, element = header >> 4, header & 15
            if size == 15:
                size = self.varint()
            for _ in range(size):
                self.skip(element, collection=True)
        elif kind == 11:
            size = self.varint()
            if size:
                header = self.byte()
                for _ in range(size):
                    self.skip(header >> 4, collection=True)
                    self.skip(header & 15, collection=True)
        elif kind == 12:
            for _, nested_kind in self.fields():
                self.skip(nested_kind)
        else:
            raise ValueError(f"Unknown compact type {kind}")


def footer_rows(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        if f.read(4) != b"PAR1" or size < 12:
            raise ValueError(f"Invalid Parquet header: {path.name}")
        f.seek(-8, 2)
        length, magic = struct.unpack("<I4s", f.read(8))
        if magic != b"PAR1" or length <= 0 or length > size - 12:
            raise ValueError(f"Invalid Parquet footer: {path.name}")
        f.seek(-8-length, 2)
        reader = CompactReader(f.read(length))
    for field, kind in reader.fields():
        if field == 3:
            if kind != 6:
                raise ValueError("Parquet num_rows is not i64")
            value = reader.integer()
            if value < 0:
                raise ValueError("Negative row count")
            return value
        reader.skip(kind)
    raise ValueError("Missing Parquet num_rows")


def main():
    profile = json.loads((ROOT / "deliverables/phase1/01_data_understanding/profile_results.json").read_text(encoding="utf-8"))
    expected = {item["file"]: item for item in profile["_meta"]["files"]}
    source = ROOT / "dataset/trip_data"
    names = {p.name for p in source.glob("yellow_tripdata_*.parquet")}
    evidence = []
    for name in sorted(expected.keys() | names):
        path = source / name
        item = expected.get(name, {})
        row_count = footer_rows(path) if path.exists() else None
        size = path.stat().st_size if path.exists() else None
        evidence.append({"file": name, "expected_rows": item.get("rows"),
                         "footer_rows": row_count, "expected_bytes": item.get("bytes"),
                         "actual_bytes": size,
                         "status": "PASS" if item and row_count == item["rows"] and size == item["bytes"] else "FAIL"})
    out = HERE / "evidence"
    out.mkdir(exist_ok=True)
    with (out / "source_inventory_check.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(evidence[0]))
        writer.writeheader()
        writer.writerows(evidence)
    passed = sum(row["status"] == "PASS" for row in evidence)
    total = sum(row["footer_rows"] or 0 for row in evidence)
    report = {"source_files": len(names), "matching_files": passed,
              "footer_rows": total, "expected_rows": profile["_meta"]["total_rows"],
              "status": "PASS" if passed == len(evidence) == 24 and total == profile["_meta"]["total_rows"] else "FAIL",
              "scope": "Raw Parquet footer and byte length only; not checksum, row-content, ETL or DW acceptance."}
    (out / "source_inventory_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
