#!/usr/bin/env python3
"""Vẽ hình trade-off MAPE theo ngân sách từ results/comparison.csv.

  python scripts/make_figures.py

Ghi figures/tradeoff.png (MAPE trung bình qua seed theo budget, rate 5%,
distribution uniform). Trục có đơn vị chuẩn.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    csv = ROOT / "results" / "comparison.csv"
    if not csv.exists():
        print("Chưa có results/comparison.csv — chạy 04_compare_policies.py trước.")
        raise SystemExit(1)
    df = pd.read_csv(csv)
    sub = df[(df["error_rate"] == 0.05) & (df["distribution"] == "uniform")]
    if sub.empty:
        sub = df
    pivot = sub.groupby(["policy", "budget"])["mape"].mean().unstack(0)
    fig, ax = plt.subplots(figsize=(8, 5))
    for policy in pivot.columns:
        ax.plot(pivot.index * 100, pivot[policy], marker="o", label=policy)
    dirty = float(sub["mape_dirty"].mean())
    ax.axhline(dirty, color="gray", linestyle="--", label=f"dirty (MAPE={dirty:.4f})")
    ax.set_xlabel("Ngân sách kiểm tra B (% bản ghi)")
    ax.set_ylabel("MAPE 3 KPI (càng thấp càng tốt)")
    ax.set_title("Trade-off: MAPE sau làm sạch theo ngân sách (rate 5%, uniform)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    out = ROOT / "figures" / "tradeoff.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print(f"Đã ghi {out}")


if __name__ == "__main__":
    main()
