"""
metrics.py — Các phép đo đánh giá (Mục 10.2 hướng dẫn)
========================================================
  downstream KPI relative absolute error / MAPE: xem src/kpi.py
  precision rule: trong số bản ghi chính sách chọn để kiểm tra, bao nhiêu
                  bản ghi thật sự có lỗi đã inject (ground truth).
  false reject:   tỉ lệ bản ghi sạch bị chọn nhầm (lãng phí ngân sách)
                  = 1 - precision (khi mỗi bản ghi chọn là một "reject").
  lineage coverage: tỉ lệ cột nguồn có đường đi tới ít nhất 1 KPI
                    (xem src/lineage.py); ở mức bản ghi: tỉ lệ bản ghi
                    đã sửa thuộc về nút lineage có ảnh hưởng tới KPI.
  cost / 100.000 bản ghi: ngân sách đã dùng (số bản ghi kiểm tra) quy đổi.
  runtime p95: phân vị 95 của thời gian chạy mỗi lần lặp (giây).
  mean ± SD và 95% CI qua các seed độc lập (t, df = n-1).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def precision_and_false_reject(selected: set[int], error_rows: set[int]) -> dict:
    """precision = |chọn giao lỗi| / |chọn|; false reject = 1 - precision."""
    if not selected:
        return {"precision": 0.0, "false_reject": 0.0, "n_selected": 0,
                "n_true_errors_found": 0}
    found = len(selected & error_rows)
    precision = found / len(selected)
    return {"precision": float(precision), "false_reject": float(1.0 - precision),
            "n_selected": len(selected), "n_true_errors_found": found}


def cost_per_100k(n_checked: int, total_n: int, unit_cost: float = 1.0) -> float:
    """Chi phí quy đổi trên 100.000 bản ghi (đơn vị chi phí giả định)."""
    if total_n == 0:
        return 0.0
    return float(n_checked / total_n * 100000 / 1000 * unit_cost)


def mean_sd_ci(values: list[float]) -> dict:
    """mean ± SD và 95% CI (t, df=n-1) qua các seed độc lập.
    n < 2 thì CI không tính được -> trả về NaN và ghi chú."""
    arr = np.asarray(values, dtype=float)
    n = len(arr)
    mean = float(arr.mean()) if n else float("nan")
    sd = float(arr.std(ddof=1)) if n > 1 else float("nan")
    if n > 1:
        # t_{0.975, df=n-1}; dùng giá trị t xấp xỉ cho n=10: 2.262
        from math import sqrt
        t_crit = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571,
                  7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262}.get(n, 1.96)
        half = t_crit * sd / sqrt(n)
        ci = (mean - half, mean + half)
    else:
        ci = (float("nan"), float("nan"))
    return {"mean": mean, "sd": sd, "n": n,
            "ci95_low": float(ci[0]), "ci95_high": float(ci[1])}


def summarize(df: pd.DataFrame, group_cols: list, value_col: str) -> pd.DataFrame:
    """Gộp raw metrics theo nhóm, tính mean/SD/95% CI cho value_col."""
    rows = []
    for keys, grp in df.groupby(group_cols):
        keys = keys if isinstance(keys, tuple) else (keys,)
        stats = mean_sd_ci(grp[value_col].tolist())
        rows.append({**dict(zip(group_cols, keys)), **stats})
    return pd.DataFrame(rows)
