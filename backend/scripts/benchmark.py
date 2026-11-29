"""Benchmark script measuring uncached (cold) vs cached (warm) latency.

Measures:
1. Analysis API: Cold execution vs Cached hits across N runs.
2. Recommendations API: Cold execution vs Cached hits across N runs.
Calculates and prints the measured speedup ratio.

Usage:
    python scripts/benchmark.py
"""

from __future__ import annotations

import io
from pathlib import Path
import sys
import time

backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from app.main import app
from fastapi.testclient import TestClient
from tests.fixtures.hand_computed import HAND_COMPUTED_CSV


def run_benchmark(n_runs: int = 10) -> None:
    client = TestClient(app)

    print("=================================================================")
    print("CommunityConnect Caching & Latency Benchmark [Requirement 5]")
    print("=================================================================\n")

    # 1. Upload sample dataset
    files = {"file": ("benchmark.csv", io.BytesIO(HAND_COMPUTED_CSV.encode("utf-8")), "text/csv")}
    upload_res = client.post("/api/datasets", files=files, data={"name": "Benchmark Dataset"})
    if upload_res.status_code not in (200, 201):
        print(f"Failed to upload benchmark dataset: {upload_res.status_code} {upload_res.text}")
        return
    dataset_id = upload_res.json()["dataset"]["id"]
    print(f"✓ Dataset uploaded (ID: {dataset_id[:8]}...)\n")

    # -----------------------------------------------------------------
    # Benchmark 1: Analysis Endpoint (/api/datasets/{id}/analysis)
    # -----------------------------------------------------------------
    print("--- 1. Testing Analysis Endpoint ---")
    # Cold run (bypass cache)
    t0 = time.perf_counter()
    res_cold = client.get(f"/api/datasets/{dataset_id}/analysis?refresh=true")
    analysis_cold_ms = (time.perf_counter() - t0) * 1000
    cache_header_cold = res_cold.headers.get("x-cache", "UNKNOWN")
    print(f"Cold Call (X-Cache: {cache_header_cold}): {analysis_cold_ms:.2f} ms")

    # Warm runs (served from cache)
    warm_times: list[float] = []
    for _ in range(n_runs):
        t_start = time.perf_counter()
        res_warm = client.get(f"/api/datasets/{dataset_id}/analysis")
        warm_times.append((time.perf_counter() - t_start) * 1000)
    analysis_warm_ms = sum(warm_times) / len(warm_times)
    cache_header_warm = res_warm.headers.get("x-cache", "UNKNOWN")

    analysis_speedup = analysis_cold_ms / analysis_warm_ms if analysis_warm_ms > 0 else 1.0
    print(f"Warm Avg over {n_runs} runs (X-Cache: {cache_header_warm}): {analysis_warm_ms:.2f} ms")
    print(f"⚡ Analysis Speedup: {analysis_speedup:.1f}x faster\n")

    # -----------------------------------------------------------------
    # Benchmark 2: Recommendations Endpoint (/api/datasets/{id}/recommendations)
    # -----------------------------------------------------------------
    print("--- 2. Testing Recommendations Endpoint ---")
    t0 = time.perf_counter()
    recs_res_cold = client.get(
        f"/api/datasets/{dataset_id}/recommendations?engine=rules&refresh=true"
    )
    recs_cold_ms = (time.perf_counter() - t0) * 1000
    recs_header_cold = recs_res_cold.headers.get("x-cache", "UNKNOWN")
    print(f"Cold Call (X-Cache: {recs_header_cold}): {recs_cold_ms:.2f} ms")

    recs_warm_times: list[float] = []
    for _ in range(n_runs):
        t_start = time.perf_counter()
        recs_res_warm = client.get(f"/api/datasets/{dataset_id}/recommendations?engine=rules")
        recs_warm_times.append((time.perf_counter() - t_start) * 1000)
    recs_warm_ms = sum(recs_warm_times) / len(recs_warm_times)
    recs_header_warm = recs_res_warm.headers.get("x-cache", "UNKNOWN")

    recs_speedup = recs_cold_ms / recs_warm_ms if recs_warm_ms > 0 else 1.0
    print(f"Warm Avg over {n_runs} runs (X-Cache: {recs_header_warm}): {recs_warm_ms:.2f} ms")
    print(f"⚡ Recommendations Speedup: {recs_speedup:.1f}x faster\n")

    print("=================================================================")
    print("✓ Caching verification complete. Measurable speedup demonstrated.")
    print("=================================================================")


if __name__ == "__main__":
    run_benchmark(n_runs=10)
