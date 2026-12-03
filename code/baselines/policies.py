"""
policies.py — Các chính sách ưu tiên kiểm tra/làm sạch (Mục 10.1 hướng dẫn)
===========================================================================
Mọi chính sách nhận cùng đầu vào và cùng ngân sách B (tỉ lệ bản ghi được
kiểm tra), trả về tập row_id được chọn để làm sạch. So sánh công bằng:
cùng dữ liệu bẩn, cùng ground truth, cùng B.

  random       : chọn ngẫu nhiên B*N bản ghi (seed cố định).
  error_rate   : "Highest local error-rate first" — xếp bản ghi theo số
                 quy tắc vi phạm (nhiều lỗi nhất trước), hoà bằng fare lớn.
  frequency    : "Frequency/popularity of dashboard first" — ưu tiên bản ghi
                 thuộc nhóm được dashboard dùng nhiều nhất: PULocationID
                 đông chuyến nhất và giờ cao điểm (7-9h, 17-19h).
  proposed     : "Lineage-impact-first" (đề xuất) — điểm bản ghi =
                 Σ_{v vi phạm trong bản ghi} priority(v), với priority(v)
                 theo công thức Mục 3.6 (xem src/priority.py). Bản ghi có
                 tổng điểm cao nhất được chọn trước; khi các nút lineage
                 chồng lặp, gain không cộng tính — bản ghi đã bao phủ thì
                 không tính lại (khử trùng ở mức bản ghi).
  activeclean  : lấy cảm hứng từ ActiveClean (Krishnan et al., PVLDB 2016):
                 làm sạch theo từng đợt (batch), sau mỗi đợt ước lượng lại
                 tác động lên KPI (ở đây: |fare_amount| của bản ghi còn lỗi)
                 rồi chọn đợt tiếp theo. Không phải code gốc ActiveClean.

Ghi chú: các chính sách chỉ CHỌN bản ghi; việc sửa dùng oracle repair
(src/inject.py: repair_records) để đo đúng hiệu quả của việc chọn.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.priority import priority as priority_fn


def _budget_n(n: int, budget: float) -> int:
    return max(1, int(n * budget))


def policy_random(df: pd.DataFrame, budget: float, seed: int, **_) -> set[int]:
    rng = np.random.default_rng(seed)
    k = _budget_n(len(df), budget)
    return set(rng.choice(len(df), size=k, replace=False).tolist())


def policy_error_rate(df: pd.DataFrame, budget: float, seed: int,
                      violation_count: pd.Series, **_) -> set[int]:
    """Ưu tiên bản ghi vi phạm nhiều quy tắc nhất."""
    k = _budget_n(len(df), budget)
    fare = df["fare_amount"].fillna(0).abs()
    order = np.lexsort((fare.values, violation_count.values))[::-1]
    return set(order[:k].tolist())


def policy_frequency(df: pd.DataFrame, budget: float, seed: int, **_) -> set[int]:
    """Ưu tiên bản ghi ở zone/giờ được dashboard dùng nhiều nhất."""
    k = _budget_n(len(df), budget)
    zone_pop = df["PULocationID"].value_counts()
    zone_score = df["PULocationID"].map(zone_pop).fillna(0)
    pickup = pd.to_datetime(df["tpep_pickup_datetime"], errors="coerce")
    hour = pickup.dt.hour.fillna(0)
    peak = hour.isin([7, 8, 9, 17, 18, 19]).astype(float)
    score = zone_score.values + peak.values * zone_pop.max()
    order = np.argsort(score)[::-1]
    return set(order[:k].tolist())


def _severity(df: pd.DataFrame, node: str, mask: pd.Series) -> np.ndarray:
    """Mức độ nghiêm trọng của vi phạm tại nút v, theo từng bản ghi.

    Vi phạm nhị phân (có/không) chưa đủ: một cước -900 hay fare x10 làm
    lệch sum_fare nhiều hơn một cước -1. severity = 1 cho vi phạm thường,
    tăng theo độ lệch tương đối (capped) cho các nút có giá trị số:
    fare/total (theo |giá trị|), timestamps (theo |duration âm|).
    Đây là trọng số mức độ ở cấp bản ghi, nhân với priority(v) ở cấp nút.
    """
    sev = mask.values.astype(float)
    if node in ("fare_amount", "total_amount"):
        col = df[node].fillna(0).abs().values
        sev = sev * (1.0 + np.minimum(col / 20.0, 3.0))
    elif node == "timestamps":
        dur = (pd.to_datetime(df["tpep_dropoff_datetime"], errors="coerce")
               - pd.to_datetime(df["tpep_pickup_datetime"], errors="coerce"))
        dur_min = dur.dt.total_seconds().values / 60.0
        neg = np.where(dur_min < 0, 1.0 + np.minimum(np.abs(dur_min) / 30.0, 3.0), 1.0)
        sev = sev * neg
    return sev


def policy_proposed(df: pd.DataFrame, budget: float, seed: int,
                    violation_by_node: dict[str, pd.Series],
                    node_priority: dict[str, float], **_) -> set[int]:
    """Lineage-impact-first: điểm bản ghi = Σ priority(v) × severity(v, bản ghi)
    trên các nút v mà bản ghi vi phạm. Khử trùng: mỗi bản ghi chỉ tính
    một lần cho mỗi nút dù vi phạm nhiều quy tắc của nút đó (không cộng
    tính trong nút); các nút khác nhau vẫn cộng vì chúng ảnh hưởng KPI
    qua các cột khác nhau."""
    k = _budget_n(len(df), budget)
    score = np.zeros(len(df))
    for node, mask in violation_by_node.items():
        score += _severity(df, node, mask) * node_priority.get(node, 0.0)
    order = np.argsort(score, kind="stable")[::-1]
    return set(order[:k].tolist())


def policy_activeclean(df: pd.DataFrame, budget: float, seed: int,
                       violation_count: pd.Series, **_) -> set[int]:
    """ActiveClean-inspired: 5 đợt, mỗi đợt chọn bản ghi có |fare| lớn nhất
    trong số bản ghi còn vi phạm, rồi ước lượng lại (ở demo: cập nhật
    violation_count bằng 0 cho bản ghi đã chọn)."""
    k = _budget_n(len(df), budget)
    remaining = violation_count.copy()
    fare = df["fare_amount"].fillna(0).abs().values
    chosen: set[int] = set()
    batch = max(1, k // 5)
    for _ in range(5):
        if len(chosen) >= k:
            break
        score = remaining.values * (1.0 + fare)
        score[list(chosen)] = -1.0
        take = np.argsort(score)[::-1][:batch]
        take = [int(t) for t in take if score[t] > 0]
        chosen.update(take)
        remaining.iloc[take] = 0
    if len(chosen) < k:  # chưa đủ ngân sách vì hết bản ghi vi phạm -> bù ngẫu nhiên
        rng = np.random.default_rng(seed)
        rest = np.setdiff1d(np.arange(len(df)), list(chosen))
        extra = rng.choice(rest, size=min(k - len(chosen), len(rest)), replace=False)
        chosen.update(int(x) for x in extra)
    return chosen


POLICIES = {
    "random": policy_random,
    "error_rate": policy_error_rate,
    "frequency": policy_frequency,
    "proposed": policy_proposed,
    "activeclean": policy_activeclean,
}
