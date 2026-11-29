"""Integration tests for the /api/datasets/{id}/recommendations endpoint."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from tests.fixtures.hand_computed import HAND_COMPUTED_CSV


def test_recommendations_endpoint_returns_at_least_three(client: TestClient) -> None:
    """Verify that calling recommendations returns >= 3 actionable items with evidence."""
    files = {"file": ("recs_test.csv", io.BytesIO(HAND_COMPUTED_CSV.encode("utf-8")), "text/csv")}
    upload_res = client.post("/api/datasets", files=files, data={"name": "Recs Test Dataset"})
    assert upload_res.status_code == 201
    dataset_id = upload_res.json()["dataset"]["id"]

    # Call recommendations with default engine=rules
    res = client.get(f"/api/datasets/{dataset_id}/recommendations?engine=rules")
    assert res.status_code == 200
    assert res.headers["x-cache"] == "MISS"

    body = res.json()
    assert body["meta"]["dataset_id"] == dataset_id
    assert "executive_summary" in body
    assert body["ai"]["status"] in ("ok", "not_configured")

    recs = body["recommendations"]
    assert len(recs) >= 3, f"Expected at least 3 recommendations, got {len(recs)}"

    for rec in recs:
        assert rec["id"].startswith("REC_")
        assert len(rec["title"]) > 5
        assert rec["priority"] in ("high", "medium", "low")
        assert 0.0 <= rec["confidence"] <= 1.0
        assert len(rec["action_steps"]) >= 1
        assert len(rec["expected_impact"]) > 0
        assert len(rec["success_metric"]) > 0
        assert len(rec["evidence"]) >= 1
        # Check signal ID formatting
        for ev in rec["evidence"]:
            assert ev["signal_id"].startswith("S")


def test_recommendations_unknown_dataset_404(client: TestClient) -> None:
    """Non-existent dataset returns 404 DATASET_NOT_FOUND."""
    res = client.get("/api/datasets/00000000-0000-0000-0000-000000000000/recommendations")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "DATASET_NOT_FOUND"
