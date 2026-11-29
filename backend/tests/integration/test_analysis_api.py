"""Integration tests for the /api/datasets/{id}/analysis endpoint."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from tests.fixtures.hand_computed import HAND_COMPUTED_CSV


def test_analysis_endpoint_hand_computed_cross_check(client: TestClient) -> None:
    """Upload hand-computed dataset and verify exact statistics in JSON response."""
    files = {
        "file": ("hand_computed.csv", io.BytesIO(HAND_COMPUTED_CSV.encode("utf-8")), "text/csv")
    }
    upload_res = client.post("/api/datasets", files=files, data={"name": "Hand Computed Dataset"})
    assert upload_res.status_code == 201
    dataset_id = upload_res.json()["dataset"]["id"]

    # Call /analysis
    res = client.get(f"/api/datasets/{dataset_id}/analysis")
    assert res.status_code == 200
    assert res.headers["x-cache"] == "MISS"

    body = res.json()
    assert body["meta"]["dataset_id"] == dataset_id
    assert body["meta"]["rows"] == 8

    stats = body["statistics"]

    # Check interactions_per_member
    # M1=18, M2=5, M3=4, M4=2 -> mean=7.25, median=4.5, count=4
    int_stats = stats["interactions_per_member"]
    assert int_stats["mean"] == 7.25
    assert int_stats["median"] == 4.5
    assert int_stats["count"] == 4
    assert int_stats["min"] == 2.0
    assert int_stats["max"] == 18.0

    # Check attendance_rate (3 events: 2/3=0.6667, 1.0, 1/3=0.3333) -> mean=0.6667
    att_stats = stats["attendance_rate"]
    assert att_stats["count"] == 3
    assert abs(att_stats["mean"] - 0.6667) < 0.001
    assert abs(att_stats["median"] - 0.6667) < 0.001

    # Check breakdowns exist
    assert "by_event_type" in body["breakdowns"]
    assert "by_weekday" in body["breakdowns"]
    event_types = [b["key"] for b in body["breakdowns"]["by_event_type"]]
    assert "workshop" in event_types

    # Check segments and concentration
    segments = body["segments"]
    assert segments["total_members"] == 4
    assert "concentration" in segments
    assert segments["concentration"]["gini"] >= 0.0

    # Check time series and anomalies structure
    assert "weekly" in body["time_series"]
    assert "anomalies" in body


def test_analysis_unknown_dataset_404(client: TestClient) -> None:
    """Non-existent dataset returns 404 DATASET_NOT_FOUND."""
    res = client.get("/api/datasets/00000000-0000-0000-0000-000000000000/analysis")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "DATASET_NOT_FOUND"
