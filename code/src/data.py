"""
data.py — Nạp dữ liệu đã ingest + lấy mẫu thí nghiệm + manifest
================================================================
Manifest cho mỗi thí nghiệm (Mục 8 hướng dẫn) gồm: dataset_name,
source_url, version/download_date, schema, original_n, filtered_n,
split, sha256, license, notes. Manifest được ghi bởi 01_ingest_tlc.py
và được 03/04 đọc lại để gắn vào kết quả.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_sample(processed_parquet: str, n: int, seed: int) -> pd.DataFrame:
    """Lấy mẫu xác định n dòng từ file Parquet đã ingest (seed cố định)."""
    df = pd.read_parquet(processed_parquet)
    if n is not None and len(df) > n:
        df = df.sample(n=n, random_state=seed).reset_index(drop=True)
    return df


def write_manifest(path: str | Path, row: dict) -> Path:
    """Ghi một dòng manifest.csv (tạo file + header nếu chưa có)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = ["dataset_name", "source_url", "version", "download_date", "schema",
            "original_n", "filtered_n", "split", "sha256", "license", "notes"]
    new = pd.DataFrame([{c: row.get(c, "") for c in cols}])
    if path.exists():
        old = pd.read_csv(path)
        out = pd.concat([old, new], ignore_index=True)
    else:
        out = new
    out.to_csv(path, index=False)
    return path
