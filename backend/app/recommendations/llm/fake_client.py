"""Deterministic Fake LLM Client for offline unit & integration testing."""

from __future__ import annotations

from typing import Any

from app.recommendations.llm.base import LLMClient
from app.recommendations.llm.schemas import LLMOutputPayload, LLMRecommendationItem
from app.recommendations.schemas import EvidenceItem


class FakeLLMClient(LLMClient):
    """Scriptable mock LLM client for deterministic testing."""

    def __init__(
        self,
        canned_payload: LLMOutputPayload | None = None,
        should_raise: Exception | None = None,
    ) -> None:
        self.should_raise = should_raise
        self.call_count = 0
        if canned_payload is not None:
            self.canned_payload = canned_payload
        else:
            self.canned_payload = LLMOutputPayload(
                executive_summary="Community shows active baseline engagement with key opportunities to optimize event attendance and member retention.",
                recommendations=[
                    LLMRecommendationItem(
                        id="REC_GEMINI_01",
                        title="Boost attendance with calendar invites and reminder cadence",
                        category="retention",
                        priority="high",
                        confidence=0.88,
                        confidence_reason="Grounds recommendation in low attendance signal S01.",
                        rationale="Mean attendance rate is currently below benchmark (S01: 0.40). Automated reminders will reduce no-show rates.",
                        evidence=[EvidenceItem(signal_id="S01", value_as_cited=0.40)],
                        action_steps=[
                            "Integrate automated calendar invite delivery upon registration",
                            "Send 24-hour and 1-hour pre-event reminder notifications",
                            "Track attendance conversion improvements over next 30 days",
                        ],
                        expected_impact="Improve attendance rates by 15-20%",
                        success_metric="Attendance rate exceeds 60%",
                    ),
                    LLMRecommendationItem(
                        id="REC_GEMINI_02",
                        title="Stem multi-week interaction dropoff with Champion-led challenges",
                        category="retention",
                        priority="high",
                        confidence=0.85,
                        confidence_reason="Directly addresses declining weekly interaction slope S03.",
                        rationale="Weekly interaction rate is dropping (S03: -12.0). Empowering Champions will reactivate discussions.",
                        evidence=[EvidenceItem(signal_id="S03", value_as_cited=-12.0)],
                        action_steps=[
                            "Convene top 5 Champions to host bi-weekly topic discussions",
                            "Introduce a community badge program for helpful answers",
                            "Review weekly interaction trends every Monday",
                        ],
                        expected_impact="Stabilize weekly interaction dropoff within 2 weeks",
                        success_metric="Weekly slope returns above 0.0",
                    ),
                    LLMRecommendationItem(
                        id="REC_GEMINI_03",
                        title="Diversify discussion contributors to mitigate power-user concentration",
                        category="growth",
                        priority="medium",
                        confidence=0.80,
                        confidence_reason="Cites top 10 percent volume share S07.",
                        rationale="A small fraction of members generate most interactions (S07: 0.65). Creating beginner spaces will broaden engagement.",
                        evidence=[EvidenceItem(signal_id="S07", value_as_cited=0.65)],
                        action_steps=[
                            "Create an AMA channel for first-time question askers",
                            "Welcome new members personally within 24 hours of joining",
                            "Pair Regulars with Champions on community projects",
                        ],
                        expected_impact="Broaden organic member contribution base",
                        success_metric="Top 10% share drops under 50%",
                    ),
                ],
            )

    def generate_recommendations(
        self,
        system_prompt: str,
        user_prompt: str,
        attempt: int = 1,
    ) -> tuple[LLMOutputPayload, dict[str, Any]]:
        self.call_count += 1
        if self.should_raise:
            raise self.should_raise

        meta = {
            "model": "fake-gemini",
            "latency_ms": 15.0,
            "tokens_in": 1200,
            "tokens_out": 850,
            "attempts": attempt,
        }
        return self.canned_payload, meta
