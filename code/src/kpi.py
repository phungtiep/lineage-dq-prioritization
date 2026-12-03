"""
kpi.py — 3 KPI downstream (Mục 7.1 hướng dẫn)
===============================================
  count_trips : số chuyến
  sum_fare    : tổng fare_amount (giá trị thiếu tính là 0)
  avg_duration: thời gian chuyến trung bình, phút = (dropoff - pickup).
                Dòng có timestamp thiếu hoặc dropoff < pickup vẫn tính
                như dữ liệu ghi (đó chính là lỗi cần đo), trừ khi thiếu hẳn
                thì loại khỏi trung bình và ghi rõ.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_kpis(df: pd.DataFrame) -> dict:
    """Tính 3 KPI trên một DataFrame chuyến taxi."""
    duration_min = (
        (pd.to_datetime(df["tpep_dropoff_datetime"], errors="coerce")
         - pd.to_datetime(df["tpep_pickup_datetime"], errors="coerce"))
        .dt.total_seconds() / 60.0
    )
    return {
        "count_trips": float(len(df)),
        "sum_fare": float(df["fare_amount"].fillna(0).sum()),
        "avg_duration": float(duration_min.mean()) if duration_min.notna().any() else 0.0,
    }


def kpi_relative_errors(kpi_after: dict, kpi_true: dict) -> dict:
    """Sai số tuyệt đối tương đối từng KPI: |sau - thật| / |thật|.
    MAPE = trung bình 3 KPI (khi mẫu số khác 0; nếu thật = 0 thì bỏ qua KPI đó
    và ghi chú — ở dữ liệu taxi cả 3 KPI đều khác 0)."""
    errs = {}
    for k, true_v in kpi_true.items():
        if true_v == 0:
            errs[k] = float("nan")
        else:
            errs[k] = abs(kpi_after[k] - true_v) / abs(true_v)
    valid = [v for v in errs.values() if v == v]  # loại NaN
    errs["mape"] = float(np.mean(valid)) if valid else float("nan")
    return errs
