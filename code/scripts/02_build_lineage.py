#!/usr/bin/env python3
"""
02_build_lineage.py — Xây lineage mức bảng/cột + OpenLineage events
=====================================================================
  python scripts/02_build_lineage.py --schema configs/pipeline.yml

Ghi results/lineage.json (đồ thị) và results/lineage_events.jsonl
(OpenLineage START/COMPLETE cho 7 tác vụ T1-T7), in độ bao phủ lineage.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.lineage import build_lineage, emit_openlineage_events, lineage_coverage

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser(description="Build lineage graph")
    ap.add_argument("--schema", default="configs/pipeline.yml")
    args = ap.parse_args()
    graph = build_lineage()
    (ROOT / "results").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "lineage.json").write_text(
        json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")
    events = emit_openlineage_events(graph, ROOT / "results" / "lineage_events.jsonl")
    print(f"Tác vụ biến đổi: {len(graph['transforms'])} ({', '.join(graph['transforms'])})")
    print(f"Báo cáo tiêu thụ: {len(graph['reports'])} ({', '.join(graph['reports'])})")
    print(f"Cạnh lineage (bảng + cột): {len(graph['edges'])}")
    print(f"Độ bao phủ lineage: {lineage_coverage(graph):.2f}")
    print(f"  -> results/lineage.json")
    print(f"  -> {events} ({sum(1 for _ in open(events))} events)")


if __name__ == "__main__":
    main()
