#!/usr/bin/env python3
"""
03_inject_errors.py — Fault injection + ground-truth log
=========================================================
  python scripts/03_inject_errors.py --rate 0.05 --seed 1001
  python scripts/03_inject_errors.py --rate 0.05 --seed 1001 --distribution time_cluster

Lấy mẫu từ dữ liệu đã ingest, gây lỗi theo tỉ lệ --rate, ghi:
  data/processed/tlc_injected_seed<seed>_rate<rate>_<distribution>.parquet
  data/processed/ground_truth_seed<seed>_rate<rate>_<distribution>.csv
  (mỗi dòng manifest được ghi thêm vào data/processed/manifest.csv)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data import load_sample, write_manifest
from src.inject import inject_errors

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser(description="Inject controlled errors")
    ap.add_argument("--rate", type=float, default=0.05, help="Tỉ lệ gây lỗi 0.01/0.05/0.10")
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--distribution", default="uniform",
                    choices=["uniform", "time_cluster", "group_cluster"])
    ap.add_argument("--n-rows", type=int, default=50000, help="Cỡ mẫu (mặc định 50000)")
    ap.add_argument("--input", default="data/processed/tlc_2025_01.parquet")
    args = ap.parse_args()
    df = load_sample(ROOT / args.input, args.n_rows, args.seed)
    dirty, log = inject_errors(df, args.rate, args.seed, args.distribution)
    tag = f"seed{args.seed}_rate{args.rate}_{args.distribution}"
    out = ROOT / "data" / "processed" / f"tlc_injected_{tag}.parquet"
    log_path = ROOT / "data" / "processed" / f"ground_truth_{tag}.csv"
    dirty.to_parquet(out, index=False)
    log.to_csv(log_path, index=False)
    write_manifest(ROOT / "data" / "processed" / "manifest.csv", {
        "dataset_name": "NYC TLC Yellow 2025-01 (injected)",
        "source_url": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
        "version": f"2025-01 injected rate={args.rate} seed={args.seed} dist={args.distribution}",
        "download_date": "2026-11-26",
        "schema": ";".join(df.columns),
        "original_n": len(df), "filtered_n": len(dirty),
        "split": f"sample n={args.n_rows} seed={args.seed}; no train/test split (KPI evaluation, not ML training)",
        "sha256": "", "license": "NYC TLC public data",
        "notes": f"Injected errors are ARTIFICIAL labels, not original TLC errors. "
                 f"Ground truth: {log_path.name}, {len(log)} log rows, "
                 f"{log['row_id'].nunique()} rows affected.",
    })
    print(f"Inject xong: {len(df)} -> {len(dirty)} dòng (thêm dòng trùng), "
          f"{log['row_id'].nunique()} dòng bị gây lỗi, {len(log)} log rows")
    print(f"  -> {out}\n  -> {log_path}")


if __name__ == "__main__":
    main()
