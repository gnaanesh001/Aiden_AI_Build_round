"""Unit tests for the recommendation engine repair and fallback state machine."""

from __future__ import annotations

import pytest
from app.recommendations.engine import RecommendationEngine
from app.recommendations.llm.fake_client import FakeLLMClient
from app.recommendations.llm.schemas import LLMOutputPayload, LLMRecommendationItem
from app.recommendations.schemas import EvidenceItem

from tests.unit.test_rules import create_mock_analysis


def test_state_machine_with_valid_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """When LLM returns valid grounded output, engine produces status='ok' and source='llm'."""
    mock_analysis = create_mock_analysis()
    fake_client = FakeLLMClient()

    class MockAnalysisService:
        def __init__(self, session):
            pass

        def analyze_dataset(self, dataset_id: str, refresh: bool = False):
            return mock_analysis, False

    engine = RecommendationEngine(session=None, llm_client=fake_client)  # type: ignore
    engine.analysis_service = MockAnalysisService(None)  # type: ignore
    engine.settings.GEMINI_API_KEY = "test-key"
    engine.cache.clear()  # Pretend key exists
    engine.cache.clear()

    res, _ = engine.generate_recommendations("dataset-123", engine="ai")

    assert res.ai.status == "ok"
    assert res.meta["recommendation_count"] >= 3
    for r in res.recommendations:
        assert r.source == "llm"


def test_state_machine_with_hallucinated_evidence_repair(monkeypatch: pytest.MonkeyPatch) -> None:
    """When initial LLM output has hallucinated signals, validator triggers repair and falls back gracefully."""
    mock_analysis = create_mock_analysis()

    # Initial response with bad signal ID S99 (3 items, all with bad signal)
    bad_payload = LLMOutputPayload(
        executive_summary="Summary",
        recommendations=[
            LLMRecommendationItem(
                id=f"REC_BAD_{i}",
                title=f"Invalid recommendation {i}",
                category="retention",
                priority="high",
                confidence=0.8,
                confidence_reason="Reason",
                rationale="Bad signal S99.",
                evidence=[EvidenceItem(signal_id="S99", value_as_cited=123.0)],
                action_steps=["Action 1", "Action 2"],
                expected_impact="Impact",
                success_metric="Metric",
            )
            for i in range(1, 4)
        ],
    )

    fake_client = FakeLLMClient(canned_payload=bad_payload)

    class MockAnalysisService:
        def __init__(self, session):
            pass

        def analyze_dataset(self, dataset_id: str, refresh: bool = False):
            return mock_analysis, False

    engine = RecommendationEngine(session=None, llm_client=fake_client)  # type: ignore
    engine.analysis_service = MockAnalysisService(None)  # type: ignore
    engine.settings.GEMINI_API_KEY = "test-key"
    engine.cache.clear()

    res, _ = engine.generate_recommendations("dataset-123", engine="ai")

    # Since repair also returned bad_payload, fallback triggers to ensure >= 3 recommendations
    assert res.ai.status == "partial_fallback"
    assert len(res.recommendations) >= 3
    sources = [r.source for r in res.recommendations]
    assert "rule_fallback" in sources


def test_state_machine_llm_exception_full_fallback() -> None:
    """When Gemini throws an API or network exception, engine cleanly falls back to rules."""
    mock_analysis = create_mock_analysis()
    fake_client = FakeLLMClient(should_raise=RuntimeError("503 Service Unavailable"))

    class MockAnalysisService:
        def __init__(self, session):
            pass

        def analyze_dataset(self, dataset_id: str, refresh: bool = False):
            return mock_analysis, False

    engine = RecommendationEngine(session=None, llm_client=fake_client)  # type: ignore
    engine.analysis_service = MockAnalysisService(None)  # type: ignore
    engine.settings.GEMINI_API_KEY = "test-key"
    engine.cache.clear()

    res, _ = engine.generate_recommendations("dataset-123", engine="ai")

    assert res.ai.status == "fallback"
    assert "503" in (res.ai.fallback_reason or "")
    assert len(res.recommendations) >= 3
    for r in res.recommendations:
        assert r.source == "rule_fallback"
