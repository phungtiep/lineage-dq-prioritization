"""
rules.py — 10 quy tắc chất lượng cho NYC TLC Yellow Taxi (Mục 7.1 hướng dẫn)
============================================================================
Mỗi quy tắc tương đương một Great Expectations expectation (ghi rõ mapping
trong RULES); demo này cài đặt quy tắc bằng DuckDB/pandas thay vì chạy
Great Expectations thật (GX nặng, không cần cho logic quy tắc), và ghi rõ
điều đó trong README. Ngưỡng lấy từ data dictionary của NYC TLC:
passenger_count hợp lệ 1-6, fare_amount >= 0, pickup <= dropoff, v.v.
Không giả định mọi giá trị thiếu trong dữ liệu gốc đều là lỗi nghiệp vụ:
quy tắc chỉ ĐO tỉ lệ vi phạm, việc sửa hay không do chính sách quyết định.

Quy tắc (id, mô tả, cột liên quan, expectation tương đương):
  R01 pickup_datetime không null
  R02 dropoff_datetime không null
  R03 pickup_datetime <= dropoff_datetime
  R04 fare_amount >= 0
  R05 fare_amount không null
  R06 passenger_count trong 1..6 và không null
  R07 trip_distance >= 0 và không null
  R08 total_amount >= 0
  R09 các cột bắt buộc không null (VendorID, PULocationID, DOLocationID, payment_type)
  R10 duy nhất: không trùng (pickup, dropoff, PULocationID, fare_amount)
"""

from __future__ import annotations

import duckdb
import pandas as pd

RULES = [
    ("R01", "tpep_pickup_datetime không null", ["tpep_pickup_datetime"],
     "expect_column_values_to_not_be_null"),
    ("R02", "tpep_dropoff_datetime không null", ["tpep_dropoff_datetime"],
     "expect_column_values_to_not_be_null"),
    ("R03", "pickup_datetime <= dropoff_datetime", ["tpep_pickup_datetime", "tpep_dropoff_datetime"],
     "expect_column_pair_values_A_to_be_less_than_or_equal_to_B"),
    ("R04", "fare_amount >= 0", ["fare_amount"],
     "expect_column_values_to_be_between"),
    ("R05", "fare_amount không null", ["fare_amount"],
     "expect_column_values_to_not_be_null"),
    ("R06", "passenger_count trong 1..6 và không null", ["passenger_count"],
     "expect_column_values_to_be_between"),
    ("R07", "trip_distance >= 0 và không null", ["trip_distance"],
     "expect_column_values_to_be_between"),
    ("R08", "total_amount >= 0", ["total_amount"],
     "expect_column_values_to_be_between"),
    ("R09", "cột bắt buộc không null (VendorID, PULocationID, DOLocationID, payment_type)",
     ["VendorID", "PULocationID", "DOLocationID", "payment_type"],
     "expect_column_values_to_not_be_null"),
    ("R10", "duy nhất theo (pickup, dropoff, PULocationID, fare_amount)",
     ["tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID", "fare_amount"],
     "expect_compound_columns_to_be_unique"),
]

# Ánh xạ quy tắc -> nhóm kiểm soát v (nút lineage) để tính P(error_v).
RULE_TO_NODE = {
    "R01": "timestamps", "R02": "timestamps", "R03": "timestamps",
    "R04": "fare_amount", "R05": "fare_amount",
    "R06": "passenger_count",
    "R07": "trip_distance",
    "R08": "total_amount",
    "R09": "location",
    "R10": "timestamps",
}


def rule_violation_mask(df: pd.DataFrame, rule_id: str) -> pd.Series:
    """Trả về Series bool: True = dòng vi phạm quy tắc rule_id."""
    if rule_id == "R01":
        return df["tpep_pickup_datetime"].isna()
    if rule_id == "R02":
        return df["tpep_dropoff_datetime"].isna()
    if rule_id == "R03":
        return (df["tpep_pickup_datetime"].notna() & df["tpep_dropoff_datetime"].notna()
                & (df["tpep_pickup_datetime"] > df["tpep_dropoff_datetime"]))
    if rule_id == "R04":
        return df["fare_amount"] < 0
    if rule_id == "R05":
        return df["fare_amount"].isna()
    if rule_id == "R06":
        return df["passenger_count"].isna() | (df["passenger_count"] < 1) | (df["passenger_count"] > 6)
    if rule_id == "R07":
        return df["trip_distance"].isna() | (df["trip_distance"] < 0)
    if rule_id == "R08":
        return df["total_amount"] < 0
    if rule_id == "R09":
        return (df["VendorID"].isna() | df["PULocationID"].isna()
                | df["DOLocationID"].isna() | df["payment_type"].isna())
    if rule_id == "R10":
        key = ["tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID", "fare_amount"]
        return df.duplicated(subset=key, keep=False)
    raise ValueError(f"Quy tắc không biết: {rule_id}")


def evaluate_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Đánh giá cả 10 quy tắc, trả về bảng: rule, n_violations, violation_rate,
    precision của quy tắc sẽ được đo ở bước so sánh (khi có ground truth)."""
    rows = []
    for rule_id, desc, cols, gx in RULES:
        mask = rule_violation_mask(df, rule_id)
        rows.append({
            "rule": rule_id, "description": desc, "columns": ",".join(cols),
            "gx_expectation": gx,
            "n_violations": int(mask.sum()),
            "violation_rate": float(mask.mean()) if len(df) else 0.0,
        })
    return pd.DataFrame(rows)


def evaluate_rules_duckdb(parquet_path: str) -> pd.DataFrame:
    """Đánh giá 10 quy tắc bằng DuckDB trực tiếp trên file Parquet
    (dùng cho toàn bộ tháng, không cần nạp hết vào RAM)."""
    con = duckdb.connect()
    n = con.execute(f"SELECT count(*) FROM '{parquet_path}'").fetchone()[0]
    sql = {
        "R01": "tpep_pickup_datetime IS NULL",
        "R02": "tpep_dropoff_datetime IS NULL",
        "R03": "tpep_pickup_datetime IS NOT NULL AND tpep_dropoff_datetime IS NOT NULL AND tpep_pickup_datetime > tpep_dropoff_datetime",
        "R04": "fare_amount < 0",
        "R05": "fare_amount IS NULL",
        "R06": "passenger_count IS NULL OR passenger_count < 1 OR passenger_count > 6",
        "R07": "trip_distance IS NULL OR trip_distance < 0",
        "R08": "total_amount < 0",
        "R09": "VendorID IS NULL OR PULocationID IS NULL OR DOLocationID IS NULL OR payment_type IS NULL",
        "R10": None,  # trùng lặp tính riêng bằng pandas (cần group by)
    }
    rows = []
    for rule_id, desc, cols, gx in RULES:
        if sql[rule_id] is None:
            rows.append({"rule": rule_id, "description": desc,
                         "n_violations": None, "violation_rate": None,
                         "note": "tính bằng pandas trên mẫu (xem evaluate_rules)"})
            continue
        cnt = con.execute(
            f"SELECT count(*) FROM '{parquet_path}' WHERE {sql[rule_id]}").fetchone()[0]
        rows.append({"rule": rule_id, "description": desc,
                     "n_violations": int(cnt),
                     "violation_rate": float(cnt / n) if n else 0.0})
    con.close()
    return pd.DataFrame(rows)
