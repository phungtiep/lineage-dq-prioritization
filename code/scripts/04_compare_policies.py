#!/usr/bin/env python3
"""
04_compare_policies.py — So sánh các chính sách cùng ngân sách B
===============================================================
  python scripts/04_compare_policies.py --budget 0.1
  python scripts/04_compare_policies.py --budget 0.1 --full
  python scripts/04_compare_policies.py --budget 0.1 --ablation no_lineage

Mặc định (demo nhanh): seeds 1001-1003, error rate 0.05, distribution
uniform, budgets [0.01, 0.05, 0.10, 0.20] (tham số --budget chỉ lọc
hiển thị, mọi budget vẫn chạy để vẽ trade-off). --full: seeds 1001-1010,
rates [0.01, 0.05, 0.10], distributions [uniform, time_cluster,
group_cluster]. --ablation: no_lineage | no_kpi_weight | no_confidence.

Mỗi lần chạy (seed, rate, distribution, budget, policy):
  1. Lấy mẫu 50.000 dòng (seed), tính KPI thật (trước injection).
  2. Inject lỗi, tính KPI bẩn và P(error_v) theo 10 quy tắc.
  3. Tính impact(v)/priority(v) theo công thức Mục 3.6; chọn B*N bản ghi
     theo từng chính sách; sửa bằng oracle repair (ground truth).
  4. Đo MAPE 3 KPI, precision rule, false reject, lineage coverage,
     chi phí/100.000 bản ghi, runtime.
Kết quả thô: results/comparison.csv; tóm tắt mean±SD + 95% CI:
results/summary.md; hình trade-off: figures/tradeoff.png.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import yaml

from baselines.policies import POLICIES
from src.data import load_sample
from src.inject import inject_errors, repair_records
from src.kpi import compute_kpis, kpi_relative_errors
from src.lineage import CONTROL_NODES, COLUMN_TO_KPIS, build_lineage, lineage_coverage
from src.metrics import cost_per_100k, mean_sd_ci, precision_and_false_reject
from src.priority import confidence, impact, priority
from src.rules import RULE_TO_NODE, evaluate_rules, rule_violation_mask

ROOT = Path(__file__).resolve().parents[1]


def load_config() -> dict:
    with open(ROOT / "configs" / "pipeline.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def node_priorities(df_dirty: pd.DataFrame, cfg: dict, ablation: str | None) -> tuple[dict, dict]:
    """Tính P(error_v), impact(v), priority(v) cho từng nút kiểm soát v.

    Ablation (RQ2 / Mục 10.3):
      no_lineage:    impact(v) = 1 cho mọi v (không dùng lineage).
      no_kpi_weight: w_k bằng nhau cho mọi KPI.
      no_confidence: confidence(v) = 1 cho mọi v.
    """
    # configs/pipeline.yaml lưu mỗi KPI dạng {weight, description} -> rút weight ra.
    weights = {k: float(v["weight"]) for k, v in cfg["kpi"].items()}
    if ablation == "no_kpi_weight":
        weights = {k: 1.0 / len(weights) for k in weights}
    rules = evaluate_rules(df_dirty)
    # P(error_v): tỉ lệ vi phạm lớn nhất trong các quy tắc thuộc về nút v.
    p_error = {}
    for node in CONTROL_NODES:
        rates = [rules.loc[rules["rule"] == r, "violation_rate"].iloc[0]
                 for r in RULE_TO_NODE if RULE_TO_NODE[r] == node]
        p_error[node] = float(max(rates)) if rates else 0.0
    costs = cfg["cost_per_1000_records"]
    prio, imp = {}, {}
    for node in CONTROL_NODES:
        imp_v = 1.0 if ablation == "no_lineage" else impact(
            node, weights, COLUMN_TO_KPIS, CONTROL_NODES)
        conf = 1.0 if ablation == "no_confidence" else confidence(len(df_dirty))
        imp[node] = imp_v
        prio[node] = priority(p_error[node], imp_v, conf, costs[node])
    return prio, p_error


def violation_by_node(df: pd.DataFrame) -> tuple[dict[str, pd.Series], pd.Series]:
    """Mặt nạ vi phạm theo nút + số quy tắc vi phạm theo dòng."""
    by_node: dict[str, pd.Series] = {}
    count = pd.Series(0, index=df.index)
    for rule_id, node in RULE_TO_NODE.items():
        mask = rule_violation_mask(df, rule_id)
        count = count + mask.astype(int)
        by_node[node] = by_node[node] | mask if node in by_node else mask
    return by_node, count


def run_one(df_clean: pd.DataFrame, seed: int, rate: float, distribution: str,
            budget: float, cfg: dict, ablation: str | None) -> list[dict]:
    """Một lần chạy đầy đủ cho mọi chính sách, trả về list dict kết quả."""
    kpi_true = compute_kpis(df_clean)
    dirty, log = inject_errors(df_clean, rate, seed, distribution)
    error_rows = set(log["row_id"].unique().tolist())
    kpi_dirty = compute_kpis(dirty)
    node_prio, p_error = node_priorities(dirty, cfg, ablation)
    by_node, viol_count = violation_by_node(dirty)
    rows_out = []
    for name, fn in POLICIES.items():
        t0 = time.perf_counter()
        kwargs = {"violation_count": viol_count,
                  "violation_by_node": by_node, "node_priority": node_prio}
        selected = fn(dirty, budget, seed, **kwargs)
        fixed = repair_records(dirty, log, selected)
        kpi_after = compute_kpis(fixed)
        errs = kpi_relative_errors(kpi_after, kpi_true)
        pr = precision_and_false_reject(selected, error_rows)
        runtime = time.perf_counter() - t0
        rows_out.append({
            "seed": seed, "error_rate": rate, "distribution": distribution,
            "budget": budget, "policy": name, "ablation": ablation or "none",
            "mape": errs["mape"], "err_count": errs["count_trips"],
            "err_sum_fare": errs["sum_fare"], "err_avg_duration": errs["avg_duration"],
            "mape_dirty": kpi_relative_errors(kpi_dirty, kpi_true)["mape"],
            "precision": pr["precision"], "false_reject": pr["false_reject"],
            "n_selected": pr["n_selected"], "n_errors_found": pr["n_true_errors_found"],
            "lineage_coverage": lineage_coverage(build_lineage()),
            "cost_per_100k": cost_per_100k(len(selected), len(dirty)),
            "runtime_s": runtime,
        })
    return rows_out


def main() -> None:
    ap = argparse.ArgumentParser(description="Compare cleaning policies")
    ap.add_argument("--budget", type=float, default=0.1, help="Ngân sách B để lọc hiển thị")
    ap.add_argument("--full", action="store_true", help="Chạy đầy đủ: 10 seeds x 3 rates x 3 distributions")
    ap.add_argument("--ablation", default=None,
                    choices=[None, "no_lineage", "no_kpi_weight", "no_confidence"])
    ap.add_argument("--n-rows", type=int, default=50000)
    ap.add_argument("--input", default="data/processed/tlc_2025_01.parquet")
    args = ap.parse_args()
    cfg = load_config()
    budgets = cfg["budgets"]
    if args.full:
        seeds, rates, dists = cfg["seeds"], cfg["error_rates"], ["uniform", "time_cluster", "group_cluster"]
    else:
        seeds, rates, dists = [1001, 1002, 1003], [0.05], ["uniform"]
    all_rows = []
    for seed in seeds:
        df_clean = load_sample(ROOT / args.input, args.n_rows, seed)
        for rate in rates:
            for dist in dists:
                for budget in budgets:
                    all_rows.extend(run_one(df_clean, seed, rate, dist, budget, cfg, args.ablation))
        print(f"  xong seed {seed} ({len(all_rows)} dòng kết quả)")
    results = pd.DataFrame(all_rows)
    (ROOT / "results").mkdir(parents=True, exist_ok=True)
    suffix = f"_{args.ablation}" if args.ablation else ""
    results.to_csv(ROOT / "results" / f"comparison{suffix}.csv", index=False)

    # Tóm tắt mean ± SD + 95% CI theo (policy, budget) ở rate/dist mặc định.
    sub = results[(results["error_rate"] == rates[0]) & (results["distribution"] == dists[0])]
    lines = ["# Tóm tắt so sánh chính sách (mean ± SD, 95% CI qua các seed)",
             "",
             f"- Seeds: {seeds}; error_rate: {rates[0]}; distribution: {dists[0]}; "
             f"ablation: {args.ablation or 'none'}; n_rows: {args.n_rows}",
             f"- Ngân sách hiển thị --budget {args.budget} (mọi budget đều chạy).",
             "",
             "| policy | budget | MAPE mean | MAPE SD | 95% CI | precision mean | false_reject mean | runtime p95 (s) |",
             "|--------|--------|-----------|---------|--------|----------------|-------------------|-----------------|"]
    for (policy, budget), grp in sub.groupby(["policy", "budget"]):
        st = mean_sd_ci(grp["mape"].tolist())
        p95 = float(grp["runtime_s"].quantile(0.95))
        lines.append(f"| {policy} | {budget} | {st['mean']:.4f} | {st['sd']:.4f} | "
                     f"[{st['ci95_low']:.4f}, {st['ci95_high']:.4f}] | "
                     f"{grp['precision'].mean():.3f} | {grp['false_reject'].mean():.3f} | {p95:.3f} |")
    lines += ["",
              "Đọc kết quả: MAPE càng thấp càng tốt (sai số KPI sau làm sạch so với KPI thật).",
              "Bảng này KHÔNG kết luận trước phương pháp đề xuất thắng; xem figures/tradeoff.png "
              "và toàn bộ results/comparison.csv trước khi viết kết luận (theo Mục 2.2 hướng dẫn)."]
    (ROOT / "results" / f"summary{suffix}.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"\nĐã ghi results/comparison{suffix}.csv và results/summary{suffix}.md")


if __name__ == "__main__":
    main()
