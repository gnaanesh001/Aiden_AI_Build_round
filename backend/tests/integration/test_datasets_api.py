"""Integration tests for the /api/datasets endpoints."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient


def test_upload_valid_dataset(client: TestClient) -> None:
    """Uploading a valid CSV succeeds with 201 Created and persists records."""
    csv_content = (
        "member_id,event_id,event_name,event_type,event_date,registered,attended,interaction_count\n"
        "M1,E1,Workshop 1,workshop,2026-01-15,true,true,5\n"
        "M2,E1,Workshop 1,workshop,2026-01-15,true,true,3\n"
        "M3,E1,Workshop 1,workshop,2026-01-15,true,false,0\n"
    )
    files = {"file": ("test_upload.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    response = client.post("/api/datasets", files=files, data={"name": "Test Dataset"})

    assert response.status_code == 201
    body = response.json()
    assert body["deduplicated"] is False
    assert body["rows_ingested"] == 3
    assert body["rows_rejected"] == 0
    dataset = body["dataset"]
    assert dataset["name"] == "Test Dataset"
    assert dataset["row_count"] == 3
    dataset_id = dataset["id"]

    # Verify GET /api/datasets/{id}
    detail_res = client.get(f"/api/datasets/{dataset_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["dataset"]["id"] == dataset_id

    # Verify idempotent re-upload (200 OK)
    files_dupe = {"file": ("test_upload.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    dupe_res = client.post("/api/datasets", files=files_dupe)
    assert dupe_res.status_code == 200
    assert dupe_res.json()["deduplicated"] is True
    assert dupe_res.json()["dataset"]["id"] == dataset_id

    # Verify DELETE
    del_res = client.delete(f"/api/datasets/{dataset_id}")
    assert del_res.status_code == 204

    # Now 404
    assert client.get(f"/api/datasets/{dataset_id}").status_code == 404


def test_upload_invalid_non_csv(client: TestClient) -> None:
    """Non-CSV file extensions are rejected with 415."""
    files = {"file": ("image.png", io.BytesIO(b"fake png data"), "image/png")}
    response = client.post("/api/datasets", files=files)
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_upload_missing_columns(client: TestClient) -> None:
    """Missing required columns return 422 with structured details."""
    csv_content = "name,date,score\nAlice,2026-01-01,90\n"
    files = {"file": ("bad.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    response = client.post("/api/datasets", files=files)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "MISSING_REQUIRED_COLUMNS"


def test_upload_partial_quarantine(client: TestClient) -> None:
    """Files with acceptable row error rates succeed as partial with error samples."""
    csv_content = (
        "member_id,event_id,event_date,attended,interaction_count\n"
        "M1,E1,2026-01-15,true,5\n"
        "M2,E1,2026-01-15,true,3\n"
        "M3,E1,2026-01-15,true,2\n"
        "M4,E1,2026-01-15,true,1\n"
        "M5,E1,invalid-date,true,4\n"
    )
    files = {"file": ("partial.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    response = client.post("/api/datasets", files=files)
    assert response.status_code == 201
    body = response.json()
    assert body["rows_ingested"] == 4
    assert body["rows_rejected"] == 1
    assert len(body["error_sample"]) == 1
    assert body["error_sample"][0]["column"] == "event_date"
    assert body["dataset"]["status"] == "partial"
