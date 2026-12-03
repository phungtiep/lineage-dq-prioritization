"""Unit test cho 10 quy tắc chất lượng và fault injection.

Chạy:  python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.inject import inject_errors, repair_records
from src.kpi import compute_kpis, kpi_relative_errors
from src.rules import RULES, evaluate_rules, rule_violation_mask


def _toy_df():
    return pd.DataFrame({
        "VendorID": [1, 1, 2],
        "tpep_pickup_datetime": pd.to_datetime(["2025-01-01 08:00", "2025-01-01 09:00", "2025-01-01 10:00"]),
        "tpep_dropoff_datetime": pd.to_datetime(["2025-01-01 08:30", "2025-01-01 09:20", "2025-01-01 10:15"]),
        "passenger_count": [1, 2, 1],
        "trip_distance": [2.0, 3.0, 1.0],
        "PULocationID": [100, 101, 102],
        "DOLocationID": [200, 201, 202],
        "payment_type": [1, 1, 2],
        "fare_amount": [10.0, 15.0, 8.0],
        "total_amount": [12.0, 18.0, 10.0],
    })


class TestRules(unittest.TestCase):
    def test_ten_rules_defined(self):
        self.assertEqual(len(RULES), 10)

    def test_clean_data_has_no_violations(self):
        df = _toy_df()
        res = evaluate_rules(df)
        self.assertTrue((res["n_violations"] == 0).all())

    def test_pickup_after_dropoff_violates_R03(self):
        df = _toy_df()
        df.at[0, "tpep_pickup_datetime"] = df.at[0, "tpep_dropoff_datetime"]
        df.at[0, "tpep_dropoff_datetime"] = pd.Timestamp("2025-01-01 08:00")
        df.at[0, "tpep_pickup_datetime"] = pd.Timestamp("2025-01-01 08:30")
        self.assertTrue(rule_violation_mask(df, "R03").iloc[0])

    def test_negative_fare_violates_R04(self):
        df = _toy_df()
        df.at[1, "fare_amount"] = -5.0
        self.assertTrue(rule_violation_mask(df, "R04").iloc[1])

    def test_kpi_and_relative_error(self):
        df = _toy_df()
        kpi = compute_kpis(df)
        self.assertEqual(kpi["count_trips"], 3)
        self.assertAlmostEqual(kpi["sum_fare"], 33.0)
        errs = kpi_relative_errors({"count_trips": 3, "sum_fare": 30.0, "avg_duration": 20.0},
                                   {"count_trips": 3, "sum_fare": 33.0, "avg_duration": 20.0})
        self.assertAlmostEqual(errs["sum_fare"], 3 / 33, places=6)

    def test_inject_and_repair_roundtrip(self):
        df = _toy_df()
        # Dùng mẫu lớn hơn để injection 10% có ý nghĩa.
        big = pd.concat([df] * 40, ignore_index=True)
        dirty, log = inject_errors(big, rate=0.10, seed=1001)
        self.assertGreater(len(log), 0)
        # Sửa tất cả các dòng có lỗi -> KPI phải trở về KPI thật (trừ dòng trùng đã xoá).
        error_rows = set(log["row_id"].unique().tolist())
        fixed = repair_records(dirty, log, error_rows)
        kpi_true = compute_kpis(big)
        kpi_fixed = compute_kpis(fixed)
        self.assertAlmostEqual(kpi_fixed["sum_fare"], kpi_true["sum_fare"], places=4)


if __name__ == "__main__":
    unittest.main()
