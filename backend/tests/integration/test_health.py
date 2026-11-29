"""Integration test for the health endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    """Health endpoint reports system status and LLM config without leaking keys."""
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert body["cache_backend"] == "memory"
    # LLM section present but key never exposed
    llm = body["llm"]
    assert "configured" in llm
    assert llm["provider"] == "gemini"
    assert "model" in llm
    assert "fallback_models" in llm
    # Ensure API key is never in the response
    import json

    raw = json.dumps(body)
    assert "api_key" not in raw.lower()
    assert "secret" not in raw.lower()


def test_health_has_request_id(client: TestClient) -> None:
    """Every response should carry an X-Request-ID header for log correlation."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert "x-request-id" in response.headers
    assert len(response.headers["x-request-id"]) == 12
