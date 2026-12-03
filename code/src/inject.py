"""
inject.py — Fault injection có kiểm soát + ground-truth log (Mục 7.1)
=====================================================================
Tỉ lệ gây lỗi: 1% / 5% / 10% số bản ghi (tham số --rate).
Loại lỗi (mỗi bản ghi được chọn nhận đúng 1 loại, chia đều):
  missing  : fare_amount -> NULL (và 1/2 số đó passenger_count -> NULL)
  outlier  : fare_amount *= 10 (cước phi lý)
  swapped  : hoán đổi pickup <-> dropoff (vi phạm R03)
  duplicate: sao chép nguyên dòng (vi phạm R10; dòng trùng được thêm cuối)
Phân bố lỗi (cho RQ3):
  uniform      : chọn ngẫu nhiên đều trên toàn bộ mẫu
  time_cluster : lỗi tập trung trong 1 tuần giữa tháng (ngày 8-14)
  group_cluster: lỗi tập trung ở 3 PULocationID đông chuyến nhất
Ground-truth log: CSV gồm row_id, field, error_type, original_value,
để việc "làm sạch" trong thí nghiệm sửa đúng lỗi đã inject (oracle).
LƯU Ý ĐẠO ĐỨC (Mục 13 hướng dẫn): nhãn lỗi nhân tạo KHÔNG phải lỗi gốc
của dữ liệu công khai; mọi kết luận chỉ nói về lỗi đã inject.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ERROR_TYPES = ["missing", "outlier", "swapped", "duplicate"]


def _fmt(value) -> str:
    """Định dạng giá trị gốc thành chuỗi parse được (tránh repr của numpy
    như 'np.float64(15.0)' mà float() không đọc được)."""
    if pd.isna(value):
        return "nan"
    if hasattr(value, "item"):  # numpy scalar -> Python scalar
        value = value.item()
    return str(value)


def _pick_indices(df: pd.DataFrame, n_pick: int, rng: np.random.Generator,
                  distribution: str) -> np.ndarray:
    n = len(df)
    if distribution == "uniform":
        return rng.choice(n, size=n_pick, replace=False)
    if distribution == "time_cluster":
        pickup = pd.to_datetime(df["tpep_pickup_datetime"], errors="coerce")
        mask = (pickup.dt.day >= 8) & (pickup.dt.day <= 14)
        pool = np.where(mask.values)[0]
        if len(pool) < n_pick:  # tuần đó không đủ dòng -> lấy thêm ngẫu nhiên
            extra = rng.choice(np.setdiff1d(np.arange(n), pool),
                               size=n_pick - len(pool), replace=False)
            return np.concatenate([pool, extra])
        return rng.choice(pool, size=n_pick, replace=False)
    if distribution == "group_cluster":
        top_zones = df["PULocationID"].value_counts().head(3).index.tolist()
        pool = np.where(df["PULocationID"].isin(top_zones).values)[0]
        if len(pool) < n_pick:
            extra = rng.choice(np.setdiff1d(np.arange(n), pool),
                               size=n_pick - len(pool), replace=False)
            return np.concatenate([pool, extra])
        return rng.choice(pool, size=n_pick, replace=False)
    raise ValueError(f"Phân bố không biết: {distribution}")


def inject_errors(df: pd.DataFrame, rate: float, seed: int,
                  distribution: str = "uniform") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Gây lỗi vào bản sao của df. Trả về (df_bẩn, ground_truth_log).

    ground_truth_log có các cột: row_id (chỉ số trong df_bẩn), field,
    error_type, original_value (dạng chuỗi). Với duplicate, row_id là
    chỉ số dòng trùng mới thêm vào cuối.
    """
    rng = np.random.default_rng(seed)
    dirty = df.reset_index(drop=True).copy()
    n_pick = int(len(dirty) * rate)
    idx = _pick_indices(dirty, n_pick, rng, distribution)
    # Chia đều 4 loại lỗi (phần dư dồn cho loại cuối).
    chunks = np.array_split(idx, 4)
    log_rows = []

    # missing: fare_amount -> NULL; một nửa trong số đó passenger_count -> NULL.
    for i, j in enumerate(chunks[0]):
        log_rows.append({"row_id": int(j), "field": "fare_amount",
                         "error_type": "missing",
                         "original_value": _fmt(dirty.at[j, "fare_amount"])})
        dirty.at[j, "fare_amount"] = np.nan
        if i % 2 == 0:
            log_rows.append({"row_id": int(j), "field": "passenger_count",
                             "error_type": "missing",
                             "original_value": _fmt(dirty.at[j, "passenger_count"])})
            dirty.at[j, "passenger_count"] = np.nan

    # outlier: fare_amount *= 10.
    for j in chunks[1]:
        log_rows.append({"row_id": int(j), "field": "fare_amount",
                         "error_type": "outlier",
                         "original_value": _fmt(dirty.at[j, "fare_amount"])})
        dirty.at[j, "fare_amount"] = dirty.at[j, "fare_amount"] * 10

    # swapped: hoán đổi pickup <-> dropoff.
    for j in chunks[2]:
        log_rows.append({"row_id": int(j), "field": "tpep_pickup_datetime",
                         "error_type": "swapped",
                         "original_value": str(dirty.at[j, "tpep_pickup_datetime"])})
        log_rows.append({"row_id": int(j), "field": "tpep_dropoff_datetime",
                         "error_type": "swapped",
                         "original_value": str(dirty.at[j, "tpep_dropoff_datetime"])})
        pu, do = dirty.at[j, "tpep_pickup_datetime"], dirty.at[j, "tpep_dropoff_datetime"]
        dirty.at[j, "tpep_pickup_datetime"] = do
        dirty.at[j, "tpep_dropoff_datetime"] = pu

    # duplicate: sao chép nguyên dòng, thêm vào cuối.
    dup = dirty.iloc[chunks[3]].copy()
    start = len(dirty)
    dirty = pd.concat([dirty, dup], ignore_index=True)
    for k, j in enumerate(chunks[3]):
        log_rows.append({"row_id": int(start + k), "field": "__row__",
                         "error_type": "duplicate",
                         "original_value": f"copy_of_row_{int(j)}"})

    log = pd.DataFrame(log_rows, columns=["row_id", "field", "error_type", "original_value"])
    return dirty, log


def repair_records(dirty: pd.DataFrame, log: pd.DataFrame,
                   row_ids: set[int]) -> pd.DataFrame:
    """Sửa (oracle) các bản ghi trong row_ids về giá trị gốc trong log.

    Chỉ sửa lỗi đã inject; lỗi tự nhiên có sẵn trong dữ liệu TLC không sửa.
    Dòng duplicate được sửa bằng cách XOÁ dòng trùng khỏi bảng.
    """
    fixed = dirty.copy()
    to_drop = set()
    for _, r in log.iterrows():
        rid = int(r["row_id"])
        if rid not in row_ids or rid >= len(fixed):
            continue
        if r["error_type"] == "duplicate":
            to_drop.add(rid)
            continue
        field = r["field"]
        if field not in fixed.columns:
            continue
        orig = r["original_value"]
        if orig in ("nan", "None", "NaT"):
            fixed.at[rid, field] = np.nan
        elif "datetime" in field:
            fixed.at[rid, field] = pd.to_datetime(orig)
        else:
            fixed.at[rid, field] = float(orig) if "." in str(orig) else int(float(orig))
    if to_drop:
        fixed = fixed.drop(index=sorted(to_drop)).reset_index(drop=True)
    return fixed
