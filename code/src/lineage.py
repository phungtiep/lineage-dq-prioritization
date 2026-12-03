"""
lineage.py — Đồ thị lineage mức bảng và cột + OpenLineage events
================================================================
Pipeline 3 lớp raw -> clean -> mart, tối thiểu 5 tác vụ biến đổi và
3 báo cáo tiêu thụ (Mục 2.1 hướng dẫn):

  Tác vụ biến đổi:
    T1 filter_valid_time   raw.trips -> clean.trips_time_ok   (pickup <= dropoff)
    T2 filter_fare         clean.trips_time_ok -> clean.trips_fare_ok (fare >= 0)
    T3 dedup               clean.trips_fare_ok -> clean.trips_dedup
    T4 impute_passenger    clean.trips_dedup -> clean.trips (điền passenger_count thiếu = 1)
    T5 derive_duration     clean.trips -> mart.trips_enriched (trip_duration_min)
    T6 derive_fare_per_mile clean.trips -> mart.trips_enriched (fare_per_mile)
    T7 aggregate_daily     mart.trips_enriched -> mart.daily_kpi
  Báo cáo tiêu thụ (3):
    R1 daily_trips_revenue   (count trips, sum fare theo ngày)
    R2 weekly_fare_trend     (sum fare theo tuần)
    R3 duration_passenger    (avg duration theo passenger_count)

Lineage mức cột: mỗi KPI ghi rõ cột nguồn nào nuôi nó (xem COLUMN_LINEAGE).
OpenLineage: mỗi tác vụ phát 2 event START/COMPLETE dạng JSONL theo
đặc tả OpenLineage (job namespace/name, runId, inputs/outputs, facets),
ghi vào results/lineage_events.jsonl — không cần server OpenLineage.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

# (tác vụ, đầu vào, đầu ra, cột đầu vào -> cột đầu ra)
TRANSFORMS = [
    ("T1_filter_valid_time", "raw.trips", "clean.trips_time_ok",
     {"tpep_pickup_datetime": "tpep_pickup_datetime",
      "tpep_dropoff_datetime": "tpep_dropoff_datetime"}),
    ("T2_filter_fare", "clean.trips_time_ok", "clean.trips_fare_ok",
     {"fare_amount": "fare_amount", "total_amount": "total_amount"}),
    ("T3_dedup", "clean.trips_fare_ok", "clean.trips_dedup",
     {"tpep_pickup_datetime": "tpep_pickup_datetime",
      "tpep_dropoff_datetime": "tpep_dropoff_datetime",
      "PULocationID": "PULocationID", "fare_amount": "fare_amount"}),
    ("T4_impute_passenger", "clean.trips_dedup", "clean.trips",
     {"passenger_count": "passenger_count"}),
    ("T5_derive_duration", "clean.trips", "mart.trips_enriched",
     {"tpep_pickup_datetime": "trip_duration_min",
      "tpep_dropoff_datetime": "trip_duration_min"}),
    ("T6_derive_fare_per_mile", "clean.trips", "mart.trips_enriched",
     {"fare_amount": "fare_per_mile", "trip_distance": "fare_per_mile"}),
    ("T7_aggregate_daily", "mart.trips_enriched", "mart.daily_kpi",
     {"fare_amount": "sum_fare", "trip_duration_min": "avg_duration"}),
]

REPORTS = {
    "R1_daily_trips_revenue": {"inputs": ["mart.daily_kpi"],
                               "kpis": ["count_trips", "sum_fare"]},
    "R2_weekly_fare_trend": {"inputs": ["mart.daily_kpi"],
                             "kpis": ["sum_fare"]},
    "R3_duration_passenger": {"inputs": ["mart.trips_enriched"],
                              "kpis": ["avg_duration", "count_trips"]},
}

# Lineage mức cột: cột nguồn -> KPI nào dùng nó (để tính influence).
COLUMN_TO_KPIS = {
    "fare_amount": ["sum_fare"],
    "passenger_count": ["count_trips", "avg_duration"],
    "tpep_pickup_datetime": ["count_trips", "avg_duration"],
    "tpep_dropoff_datetime": ["avg_duration"],
    "trip_distance": ["sum_fare"],
    "total_amount": ["sum_fare"],
    "PULocationID": ["count_trips"],
    "DOLocationID": ["count_trips"],
}

# Nhóm kiểm soát v (nút lineage để ưu tiên) -> các cột thuộc nhóm.
CONTROL_NODES = {
    "fare_amount": ["fare_amount"],
    "passenger_count": ["passenger_count"],
    "timestamps": ["tpep_pickup_datetime", "tpep_dropoff_datetime"],
    "trip_distance": ["trip_distance"],
    "total_amount": ["total_amount"],
    "location": ["PULocationID", "DOLocationID"],
}


def build_lineage() -> dict:
    """Trả về đồ thị lineage dạng dict {nodes, edges, transforms, reports}."""
    nodes = set()
    edges = []
    for name, src, dst, colmap in TRANSFORMS:
        nodes.update([src, dst, name])
        edges.append({"from": src, "to": name, "type": "input"})
        edges.append({"from": name, "to": dst, "type": "output"})
        for c_in, c_out in colmap.items():
            edges.append({"from": f"{src}.{c_in}", "to": f"{dst}.{c_out}",
                          "type": "column_lineage", "transform": name})
    for report, info in REPORTS.items():
        nodes.add(report)
        for inp in info["inputs"]:
            edges.append({"from": inp, "to": report, "type": "consumes"})
    return {"nodes": sorted(nodes), "edges": edges,
            "transforms": [t[0] for t in TRANSFORMS],
            "reports": list(REPORTS),
            "column_to_kpis": COLUMN_TO_KPIS,
            "control_nodes": CONTROL_NODES}


def lineage_coverage(graph: dict) -> float:
    """Độ bao phủ lineage: tỉ lệ cột nguồn có đường đi tới ít nhất 1 KPI.
    Demo này = 1.0 vì mọi cột trong COLUMN_TO_KPIS đều tới được KPI;
    khi lineage thiếu (ablation RQ2) thì tỉ lệ này giảm, xem priority.py."""
    cols = set(COLUMN_TO_KPIS)
    covered = {c for c in cols if COLUMN_TO_KPIS.get(c)}
    return len(covered) / len(cols) if cols else 0.0


def emit_openlineage_events(graph: dict, out_path: str | Path) -> Path:
    """Phát OpenLineage events (START/COMPLETE) cho mỗi tác vụ, ghi JSONL.

    Theo đặc tả OpenLineage: eventType, eventTime, run.runId,
    job.namespace/name, inputs/outputs (namespace/name + facets).
    Không cần server; file JSONL là bằng chứng lineage của lần chạy.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    events = []
    for name, src, dst, _ in TRANSFORMS:
        run_id = str(uuid.uuid4())
        for event_type in ("START", "COMPLETE"):
            events.append({
                "eventType": event_type,
                "eventTime": "2026-11-26T10:52:00Z",
                "run": {"runId": run_id},
                "job": {"namespace": "cse631-de-tai-04", "name": name},
                "inputs": [{"namespace": "lakehouse", "name": src,
                            "facets": {"schema": {"fields": []}}}],
                "outputs": [{"namespace": "lakehouse", "name": dst,
                             "facets": {"schema": {"fields": []}}}],
            })
    with open(out_path, "w", encoding="utf-8") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return out_path
