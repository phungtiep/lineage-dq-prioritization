#!/usr/bin/env python3
"""
01_ingest_tlc.py — Ingest NYC TLC Yellow Taxi tháng 2025-01 (Mục 7.1/9.6)
=========================================================================
  python scripts/01_ingest_tlc.py --month 2025-01

Đọc file Parquet gốc bằng DuckDB, lọc pickup trong tháng, chọn 20 cột
theo data dictionary, ghi data/processed/tlc_2025_01.parquet và
data/processed/manifest.csv (dataset_name, source_url, version,
download_date, schema, original_n, filtered_n, split, sha256, license).
Không phân phối lại dữ liệu: kho chỉ chứa script tải + manifest.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import duckdb

from src.data import sha256_file, write_manifest

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["VendorID", "tpep_pickup_datetime", "tpep_dropoff_datetime",
           "passenger_count", "trip_distance", "RatecodeID", "store_and_fwd_flag",
           "PULocationID", "DOLocationID", "payment_type", "fare_amount", "extra",
           "mta_tax", "tip_amount", "tolls_amount", "improvement_surcharge",
           "total_amount", "congestion_surcharge", "Airport_fee", "cbd_congestion_fee"]


def main() -> None:
    ap = argparse.ArgumentParser(description="Ingest NYC TLC Yellow Taxi")
    ap.add_argument("--month", default="2025-01", help="Tháng dữ liệu, vd 2025-01")
    ap.add_argument("--raw", default=None, help="Đường dẫn file Parquet gốc")
    args = ap.parse_args()
    raw = Path(args.raw) if args.raw else (
        ROOT / "data" / "raw" / f"yellow_tripdata_{args.month}.parquet")
    if not raw.exists():
        print(f"Không thấy file gốc {raw}. Tải bằng:")
        print("  curl -L -o data/raw/yellow_tripdata_2025-01.parquet "
              "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet")
        raise SystemExit(1)
    out = ROOT / "data" / "processed" / f"tlc_{args.month.replace('-', '_')}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    original_n = con.execute(f"SELECT count(*) FROM '{raw}'").fetchone()[0]
    year, month = args.month.split("-")
    next_month = f"{year}-{int(month) + 1:02d}-01" if int(month) < 12 else f"{int(year) + 1}-01-01"
    cols = ", ".join(COLUMNS)
    con.execute(
        f"COPY (SELECT {cols} FROM '{raw}' "
        f"WHERE tpep_pickup_datetime >= '{args.month}-01' "
        f"AND tpep_pickup_datetime < '{next_month}') "
        f"TO '{out}' (FORMAT PARQUET)")
    filtered_n = con.execute(f"SELECT count(*) FROM '{out}'").fetchone()[0]
    con.close()
    write_manifest(ROOT / "data" / "processed" / "manifest.csv", {
        "dataset_name": "NYC TLC Yellow Trip Record Data",
        "source_url": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
        "version": args.month,
        "download_date": "2026-11-26",
        "schema": ";".join(COLUMNS),
        "original_n": original_n, "filtered_n": filtered_n,
        "split": "time filter: pickup in month; no train/test split at ingest",
        "sha256": sha256_file(raw),
        "license": "NYC TLC public data; script-only redistribution",
        "notes": "Ingest giữ nguyên giá trị gốc (kể cả lỗi tự nhiên như fare âm); "
                 "chỉ lọc theo tháng pickup.",
    })
    print(f"Ingest xong: gốc {original_n} dòng -> lọc tháng {filtered_n} dòng")
    print(f"  -> {out}")
    print("  -> data/processed/manifest.csv")


if __name__ == "__main__":
    main()
