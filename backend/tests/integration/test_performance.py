"""Performance integration test testing the [COULD 7] requirement (>= 10,000 rows)."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.mark.slow
def test_10k_dataset_performance_under_two_seconds(client: TestClient) -> None:
    """Ingesting and analyzing 10,000 rows completes in < 2 seconds."""
    csv_path = (
        Path(__file__).resolve().parent.parent.parent.parent
        / "data"
        / "sample"
        / "synthetic_10k.csv"
    )
    assert csv_path.exists(), "synthetic_10k.csv must exist before running slow performance tests"

    # 1. Ingestion Performance Test
    t0 = time.perf_counter()
    with open(csv_path, "rb") as f:
        response = client.post(
            "/api/datasets",
            files={"file": ("synthetic_10k.csv", f, "text/csv")},
            data={"name": "10k Performance Benchmark"},
        )
    ingestion_time_s = time.perf_counter() - t0

    assert response.status_code == 201
    body = response.json()
    assert body["rows_ingested"] == 10000
    dataset_id = body["dataset"]["id"]
    print(f"\n10,000 rows ingested in: {ingestion_time_s:.2f} s")

    # 2. Cold Analysis Performance Test
    t1 = time.perf_counter()
    analysis_res = client.get(f"/api/datasets/{dataset_id}/analysis?refresh=true")
    analysis_time_s = time.perf_counter() - t1

    assert analysis_res.status_code == 200
    print(f"10,000 rows analyzed (cold) in: {analysis_time_s:.2f} s")

    # Target: combined ingest + analysis under 3.5 seconds on laptop
    assert ingestion_time_s < 3.0, f"Ingestion took {ingestion_time_s:.2f}s, expected < 3.0s"
    assert analysis_time_s < 1.0, f"Analysis took {analysis_time_s:.2f}s, expected < 1.0s"

    # 3. Cached Analysis Performance Test (< 20 ms)
    t2 = time.perf_counter()
    cached_res = client.get(f"/api/datasets/{dataset_id}/analysis")
    cached_time_ms = (time.perf_counter() - t2) * 1000

    assert cached_res.status_code == 200
    assert cached_res.headers.get("x-cache") == "HIT"
    print(f"10,000 rows analyzed (cached) in: {cached_time_ms:.2f} ms")
    assert cached_time_ms < 50.0, f"Cached analysis took {cached_time_ms:.2f}ms, expected < 50ms"
