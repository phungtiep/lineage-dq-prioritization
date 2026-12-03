"""Unit test tái hiện ví dụ tính tay Mục 4 của hướng dẫn (bắt buộc).

A: 5% lỗi, ảnh hưởng X (trọng số 3), Y (2) -> 0,05 x (3+2) = 0,25
B: 9% lỗi, ảnh hưởng Z (trọng số 1)      -> 0,09 x 1      = 0,09
=> ưu tiên A dù tỉ lệ lỗi thấp hơn. Ghi rõ: đây chỉ là heuristic.
Chạy:  python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.priority import hand_example


class TestHandExample(unittest.TestCase):
    def test_values(self):
        ex = hand_example()
        self.assertAlmostEqual(ex["A"], 0.25, places=6)
        self.assertAlmostEqual(ex["B"], 0.09, places=6)

    def test_priority_order(self):
        ex = hand_example()
        self.assertEqual(ex["priority_first"], "A")
        self.assertGreater(ex["A"], ex["B"])

    def test_heuristic_note(self):
        ex = hand_example()
        self.assertIn("Heuristic", ex["note"])


if __name__ == "__main__":
    unittest.main()
