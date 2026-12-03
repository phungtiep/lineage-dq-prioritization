"""
priority.py — Công thức ưu tiên chính thức (Mục 3.6 hướng dẫn)
================================================================
  impact(v)   = Σ_{k downstream(v)} w_k · influence(v, k)
  priority(v) = P(error_v) × impact(v) × confidence(v) / cost_check(v)
  Tối đa hoá Σ gain_v · x_v  với Σ cost_v · x_v ≤ B  (ngân sách B)
  x_v ∈ {0,1} (chọn hay không chọn điểm kiểm soát v)

Đơn vị (ghi rõ theo hướng dẫn):
  P(error_v): tỉ lệ bản ghi vi phạm quy tắc tại v (không đơn vị, [0,1]).
  w_k: trọng số KPI, tổng = 1 (giả định thí nghiệm, xem configs/pipeline.yaml).
  influence(v,k): 1 nếu cột của v nuôi KPI k qua lineage, 0 nếu không
                  (mức cột; có thể thay bằng tỉ lệ đóng góp khi đo được).
  confidence(v): độ tin cậy của ước lượng P(error_v), [0,1]; demo dùng
                 1 - 1/sqrt(n_v) với n_v = số bản ghi đã kiểm tra tại v.
  cost_check(v): đơn vị chi phí / 1.000 bản ghi (giả định thí nghiệm).
  gain_v: lợi ích kỳ vọng khi làm sạch v = P(error_v) × impact(v)
          × (số bản ghi bị ảnh hưởng). Nếu các nhánh lineage chồng lặp,
          gain KHÔNG cộng tính: thuật toán greedy dưới đây trừ phần bản ghi
          đã được bao phủ bởi các nút đã chọn (khử trùng, dedup).

Ví dụ tính tay bắt buộc (Mục 4 hướng dẫn):
  A: 5% lỗi, ảnh hưởng X (w=3), Y (w=2) -> 0,05 × (3+2) = 0,25
  B: 9% lỗi, ảnh hưởng Z (w=1)        -> 0,09 × 1      = 0,09
  => ưu tiên A dù tỉ lệ lỗi thấp hơn. Đây chỉ là HEURISTIC, không phải
  chứng minh nhân quả; cần kiểm tra tương quan lỗi–sai số dashboard.
"""

from __future__ import annotations

import math

import numpy as np


def hand_example() -> dict:
    """Ví dụ tính tay Mục 4 — dùng trong README và unit test."""
    a = 0.05 * (3 + 2)   # A: 5% lỗi, ảnh hưởng X trọng số 3, Y trọng số 2
    b = 0.09 * 1         # B: 9% lỗi, ảnh hưởng Z trọng số 1
    return {"A": a, "B": b, "priority_first": "A",
            "note": "Heuristic tuyến tính; không phải chứng minh nhân quả."}


def impact(node: str, kpi_weights: dict, column_to_kpis: dict,
           control_nodes: dict) -> float:
    """impact(v) = Σ_k w_k · influence(v,k). influence = 1 nếu có cột của
    nhóm v nuôi KPI k, ngược lại 0."""
    cols = control_nodes.get(node, [])
    kpis = set()
    for col in cols:
        kpis.update(column_to_kpis.get(col, []))
    return float(sum(kpi_weights.get(k, 0.0) for k in kpis))


def confidence(n_checked: int) -> float:
    """Độ tin cậy của ước lượng tỉ lệ lỗi: 1 - 1/sqrt(n). n càng lớn càng tin."""
    if n_checked <= 1:
        return 0.0
    return float(1.0 - 1.0 / math.sqrt(n_checked))


def priority(p_error: float, impact_v: float, conf: float, cost: float) -> float:
    """priority(v) = P(error) × impact × confidence / cost_check."""
    if cost <= 0:
        raise ValueError("cost_check phải > 0")
    return float(p_error * impact_v * conf / cost)


def greedy_knapsack(items: list[dict], budget: float) -> list[dict]:
    """Chọn tập điểm kiểm soát tối đa hoá Σ gain dưới Σ cost ≤ B.

    items: [{node, gain, cost, ...}]. Greedy theo tỉ lệ gain/cost
    (xấp xỉ cho knapsack 0/1; đủ cho demo, ghi rõ không phải tối ưu tuyệt đối).
    Trả về danh sách items đã chọn, theo thứ tự chọn.
    """
    ranked = sorted(items, key=lambda it: it["gain"] / it["cost"]
                    if it["cost"] > 0 else 0.0, reverse=True)
    chosen, spent = [], 0.0
    for it in ranked:
        if spent + it["cost"] <= budget:
            chosen.append(it)
            spent += it["cost"]
    return chosen


def dedup_gain(record_scores: np.ndarray, already_covered: np.ndarray) -> np.ndarray:
    """Khử trùng gain khi các nhánh lineage chồng lặp: bản ghi đã được bao
    phủ bởi nút đã chọn thì gain biên = 0 (không cộng tính hai lần)."""
    marginal = record_scores.copy()
    marginal[already_covered] = 0.0
    return marginal
