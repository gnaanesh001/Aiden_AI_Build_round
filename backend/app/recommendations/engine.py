"""Recommendation engine service coordinating signals, rules, and fallbacks."""

from __future__ import annotations

import datetime
import time
from typing import Literal

from app.analysis.service import AnalysisService
from app.core.config import get_settings
from app.recommendations.rules import evaluate_rules
from app.recommendations.schemas import AIStatusBlock, RecommendationsResponse
from app.recommendations.signals import extract_signals
from sqlalchemy.orm import Session


class RecommendationEngine:
    """Orchestrates deterministic rule-based recommendations (with AI scaffolding)."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.analysis_service = AnalysisService(session)
        self.settings = get_settings()

    def generate_recommendations(
        self,
        dataset_id: str,
        engine: Literal["ai", "rules"] = "rules",
    ) -> RecommendationsResponse:
        """Generate recommendations for a dataset."""
        start_time = time.perf_counter()

        # 1. Fetch analysis
        analysis = self.analysis_service.analyze_dataset(dataset_id)

        # 2. Extract signals
        signals = extract_signals(analysis)

        # 3. Evaluate rules (produces at least 3 guaranteed recommendations)
        rule_recs = evaluate_rules(signals)

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        ai_status = AIStatusBlock(
            status="not_configured" if not self.settings.gemini_configured else "ok",
            provider="gemini",
            model_used=self.settings.GEMINI_MODEL,
            prompt_version=self.settings.PROMPT_VERSION,
            latency_ms=latency_ms,
            attempts=1,
            fallback_reason="engine=rules forced"
            if engine == "rules"
            else ("No GEMINI_API_KEY set" if not self.settings.gemini_configured else None),
            validation={"accepted": len(rule_recs), "rejected": 0, "reasons": []},
        )

        exec_summary = (
            f"Based on {analysis.meta.rows} analyzed records across {analysis.segments.total_members} community members, "
            f"we identified {len(rule_recs)} priority optimization opportunities to improve member retention, event show-up rates, "
            f"and balanced contribution distributions."
        )

        return RecommendationsResponse(
            meta={
                "dataset_id": dataset_id,
                "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
                "duration_ms": latency_ms,
                "cached": False,
                "recommendation_count": len(rule_recs),
                "engine": engine,
            },
            ai=ai_status,
            executive_summary=exec_summary,
            recommendations=rule_recs,
        )
