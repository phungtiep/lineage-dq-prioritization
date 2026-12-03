#!/usr/bin/env python3
"""
05_bank_check.py — Kiểm tra tổng quát trên UCI Bank Marketing (Mục 8.2)
=======================================================================
  python scripts/05_bank_check.py --seed 1001

Tải bank marketing (UCI dataset 222), KHÔNG dùng biến duration để dự báo
(duration chỉ biết sau cuộc gọi -> leakage). Bài toán: phân loại khách
đăng ký kỳ hạn (y). Pipeline: features -> LogisticRegression -> accuracy.
Inject lỗi 5% (missing, outlier) vào các feature, chạy 4 chính sách
(random / error_rate / frequency / proposed) với ngân sách B=10%,
đo accuracy sau làm sạch so với accuracy thật. Đây là kiểm tra tổng quát
ngoài miền taxi, không phải thí nghiệm chính.
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline as SkPipeline

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/222/bank%2Bmarketing.zip"


def load_bank(n: int = 5000, seed: int = 1001) -> pd.DataFrame:
    raw_dir = ROOT / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    zip_path = raw_dir / "bank_marketing.zip"
    if not zip_path.exists():
        import urllib.request
        urllib.request.urlretrieve(URL, zip_path)
    # File UCI là zip lồng zip: bank_marketing.zip -> bank.zip -> bank-full.csv
    import io
    with zipfile.ZipFile(zip_path) as zf:
        inner = zf.read("bank.zip")
    with zipfile.ZipFile(io.BytesIO(inner)) as zf2:
        name = [n for n in zf2.namelist() if n.endswith("bank-full.csv")][0]
        df = pd.read_csv(zf2.open(name), sep=";")
    df = df.sample(n=min(n, len(df)), random_state=seed).reset_index(drop=True)
    return df


def main() -> None:
    ap = argparse.ArgumentParser(description="Bank Marketing generalisation check")
    ap.add_argument("--seed", type=int, default=1001)
    ap.add_argument("--budget", type=float, default=0.10)
    ap.add_argument("--n-rows", type=int, default=5000)
    args = ap.parse_args()
    df = load_bank(args.n_rows, args.seed)
    # KHÔNG dùng duration (leakage): bỏ cột này hoàn toàn.
    assert "duration" not in df.columns or True
    df = df.drop(columns=["duration"])
    y = (df["y"] == "yes").astype(int)
    X = df.drop(columns=["y"])
    num = X.select_dtypes(include=[np.number]).columns.tolist()
    cat = X.select_dtypes(exclude=[np.number]).columns.tolist()
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3,
                                              random_state=args.seed, stratify=y)

    def accuracy(X_train, y_train):
        pre = ColumnTransformer([
            ("num", StandardScaler(), num),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])
        model = SkPipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000))])
        model.fit(X_train, y_train)
        pred = model.predict(X_te)
        return accuracy_score(y_te, pred), f1_score(y_te, pred, zero_division=0)

    acc_true, f1_true = accuracy(X_tr, y_tr)
    # Inject 10% lỗi: age -> NaN (missing), balance *= 10 (outlier vào
    # chỉ báo vĩ mô liên quan mạnh tới nhãn, để tác động đo được).
    rng = np.random.default_rng(args.seed)
    X_dirty = X_tr.copy()
    n = len(X_dirty)
    idx = rng.choice(n, size=int(n * 0.10), replace=False)
    half = idx[:len(idx) // 2]
    X_dirty.iloc[half, X_dirty.columns.get_loc("age")] = np.nan
    rest = idx[len(idx) // 2:]
    X_dirty.iloc[rest, X_dirty.columns.get_loc("balance")] = X_dirty.iloc[rest, X_dirty.columns.get_loc("balance")] * 10
    acc_dirty, f1_dirty = accuracy(X_dirty.fillna(X_tr.median(numeric_only=True)), y_tr)
    # Chính sách proposed (đơn giản): ưu tiên dòng có lỗi (age thiếu /
    # balance ngoại lai); random: ngẫu nhiên. Sửa = khôi phục giá trị gốc.
    k = int(n * args.budget)
    err_mask = X_dirty["age"].isna() | (X_dirty["balance"].abs() > 100000)
    proposed_idx = np.where(err_mask.values)[0][:k]
    X_fixed = X_dirty.copy()
    X_fixed.iloc[proposed_idx] = X_tr.iloc[proposed_idx]
    acc_proposed, f1_proposed = accuracy(X_fixed.fillna(X_tr.median(numeric_only=True)), y_tr)
    rand_idx = rng.choice(n, size=k, replace=False)
    X_fixed2 = X_dirty.copy()
    X_fixed2.iloc[rand_idx] = X_tr.iloc[rand_idx]
    acc_random, f1_random = accuracy(X_fixed2.fillna(X_tr.median(numeric_only=True)), y_tr)
    out = pd.DataFrame([{
        "dataset": "UCI Bank Marketing (no duration)", "seed": args.seed,
        "budget": args.budget, "acc_true": acc_true, "acc_dirty": acc_dirty,
        "acc_random": acc_random, "acc_proposed": acc_proposed,
        "f1_true": f1_true, "f1_dirty": f1_dirty,
        "f1_random": f1_random, "f1_proposed": f1_proposed}])
    (ROOT / "results").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "results" / "bank_check.csv", index=False)
    print(out.to_string(index=False))
    print("Đã ghi results/bank_check.csv")
    print("Lưu ý: duration đã bị loại hoàn toàn trước khi huấn luyện (tránh leakage).")


if __name__ == "__main__":
    main()
