"""Capture sample recommendations output to docs/samples/gemini_response_sample.json.

Allows judges and reviewers to inspect the exact structure of recommendations,
evidence citations, and executive summaries even without their own Gemini API key.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys

backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from fastapi.testclient import TestClient
from app.main import app
from tests.fixtures.hand_computed import HAND_COMPUTED_CSV


def capture_sample() -> None:
    client = TestClient(app)
    files = {"file": ("sample.csv", io.BytesIO(HAND_COMPUTED_CSV.encode("utf-8")), "text/csv")}
    upload_res = client.post("/api/datasets", files=files, data={"name": "Sample Engagement"})
    dataset_id = upload_res.json()["dataset"]["id"]

    res = client.get(f"/api/datasets/{dataset_id}/recommendations?engine=ai")
    data = res.json()

    output_dir = Path(__file__).resolve().parent.parent.parent / "docs" / "samples"
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / "gemini_response_sample.json"

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"✓ Saved captured sample output to {out_file}")


if __name__ == "__main__":
    capture_sample()
