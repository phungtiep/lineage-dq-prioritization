"""Unit test cho công thức impact / priority / knapsack (Mục 3.6).

Chạy:  python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.priority import confidence, greedy_knapsack, impact, priority


class TestPriority(unittest.TestCase):
    def test_impact_sums_kpi_weights(self):
        weights = {"count_trips": 0.3, "sum_fare": 0.4, "avg_duration": 0.3}
        col2kpi = {"fare_amount": ["sum_fare"], "passenger_count": ["count_trips"]}
        nodes = {"fare_amount": ["fare_amount"], "passenger_count": ["passenger_count"]}
        self.assertAlmostEqual(impact("fare_amount", weights, col2kpi, nodes), 0.4)
        self.assertAlmostEqual(impact("passenger_count", weights, col2kpi, nodes), 0.3)

    def test_priority_formula(self):
        # P=0.05, impact=5, conf=1, cost=1 -> 0.25 (khớp ví dụ tay Mục 4).
        self.assertAlmostEqual(priority(0.05, 5.0, 1.0, 1.0), 0.25)

    def test_confidence_increases_with_n(self):
        self.assertLess(confidence(10), confidence(1000))
        self.assertEqual(confidence(1), 0.0)

    def test_greedy_knapsack_respects_budget(self):
        items = [{"node": "a", "gain": 10.0, "cost": 5.0},
                 {"node": "b", "gain": 9.0, "cost": 5.0},
                 {"node": "c", "gain": 5.0, "cost": 1.0}]
        chosen = greedy_knapsack(items, budget=6.0)
        total_cost = sum(i["cost"] for i in chosen)
        self.assertLessEqual(total_cost, 6.0)
        self.assertIn("a", [i["node"] for i in chosen])  # gain/cost cao nhất


if __name__ == "__main__":
    unittest.main()
