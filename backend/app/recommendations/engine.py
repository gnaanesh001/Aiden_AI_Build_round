"""Recommendation engine service coordinating signals, rules, Gemini LLM, and fallbacks."""

from __future__ import annotations

import datetime
import json
import time
from pathlib import Path
from typing import Literal

from app.analysis.service import AnalysisService
from app.cache.keys import build_recommendations_cache_key
from app.cache.memory import get_cache
from app.core.config import get_settings
from app.core.logging import get_logger
from app.recommendations.llm.base import LLMClient
from app.recommendations.llm.gemini_client import GeminiClient
from app.recommendations.llm.stub_client import StubClient
from app.recommendations.rules import evaluate_rules
from app.recommendations.schemas import AIStatusBlock, RecommendationItem, RecommendationsResponse
from app.recommendations.signals import extract_signals
from app.recommendations.validator import validate_grounding
from sqlalchemy.orm import Session

logger = get_logger("recommendation_engine")


def load_prompt_templates(version: str = "v1") -> tuple[str, str]:
    """Load versioned system and user prompt templates from files."""
    base_dir = Path(__file__).parent / "prompts" / version
    sys_path = base_dir / "system.txt"
    usr_path = base_dir / "user_template.txt"

    if not sys_path.exists() or not usr_path.exists():
        raise FileNotFoundError(f"Prompt templates for version {version} not found in {base_dir}")

    return sys_path.read_text(encoding="utf-8"), usr_path.read_text(encoding="utf-8")


class RecommendationEngine:
    """Orchestrates deterministic rule-based and AI-driven recommendations."""

    def __init__(
        self,
        session: Session,
        llm_client: LLMClient | None = None,
    ) -> None:
        self.session = session
        self.analysis_service = AnalysisService(session)
        self.settings = get_settings()
        self.cache = get_cache()

        if llm_client is not None:
            self.llm_client = llm_client
        elif self.settings.gemini_configured:
            try:
                self.llm_client = GeminiClient()
            except Exception as exc:
                logger.warning("Failed to initialize GeminiClient: %s", exc)
                self.llm_client = StubClient()
        else:
            self.llm_client = StubClient()

    def generate_recommendations(
        self,
        dataset_id: str,
        engine: Literal["ai", "rules"] = "ai",
        refresh: bool = False,
    ) -> tuple[RecommendationsResponse, bool]:
        """Execute the recommendation pipeline:

        Statistics ground -> Rules candidate -> LLM reasons -> Validator verifies -> Repair/Fallback backstops.
        """
        start_time = time.perf_counter()

        dataset = getattr(self.analysis_service, "repo", None)
        dataset_obj = dataset.get_by_id(dataset_id) if dataset else None
        content_sha256 = dataset_obj.content_sha256 if dataset_obj else "unknown"

        cache_key = build_recommendations_cache_key(
            content_sha256=content_sha256,
            engine=engine,
            prompt_version=self.settings.PROMPT_VERSION,
            model=self.settings.GEMINI_MODEL if engine == "ai" else "rules",
        )

        if not refresh:
            cached_data = self.cache.get(cache_key)
            if cached_data is not None:
                duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
                resp = RecommendationsResponse.model_validate(cached_data)
                resp.meta["duration_ms"] = duration_ms
                resp.meta["cached"] = True
                return resp, True

        # 1. Deterministic Analysis
        analysis, _ = self.analysis_service.analyze_dataset(dataset_id, refresh=refresh)

        # 2. Extract Signals
        signals = extract_signals(analysis)

        # 3. Candidate Findings from Rule Engine
        rule_candidates = evaluate_rules(signals)

        # If rules engine explicitly requested or LLM not configured
        if (
            engine == "rules"
            or not self.settings.gemini_configured
            or isinstance(self.llm_client, StubClient)
        ):
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
            ai_status = AIStatusBlock(
                status="not_configured" if not self.settings.gemini_configured else "ok",
                provider="gemini",
                model_used=self.settings.GEMINI_MODEL if self.settings.gemini_configured else None,
                prompt_version=self.settings.PROMPT_VERSION,
                latency_ms=latency_ms,
                attempts=1,
                fallback_reason="engine=rules forced"
                if engine == "rules"
                else "No GEMINI_API_KEY configured",
                validation={"accepted": len(rule_candidates), "rejected": 0, "reasons": []},
            )
            exec_summary = (
                f"Based on {analysis.meta.rows} records across {analysis.segments.total_members} community members, "
                f"our rule engine identified {len(rule_candidates)} targeted improvement strategies."
            )
            resp_rules = RecommendationsResponse(
                meta={
                    "dataset_id": dataset_id,
                    "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
                    "duration_ms": latency_ms,
                    "cached": False,
                    "recommendation_count": len(rule_candidates),
                    "engine": "rules",
                },
                ai=ai_status,
                executive_summary=exec_summary,
                recommendations=rule_candidates,
            )
            self.cache.set(
                cache_key, resp_rules.model_dump(), ttl_seconds=self.settings.CACHE_TTL_SECONDS
            )
            return resp_rules, False

        # 4. Gemini Primary Generation Path
        system_tmpl, user_tmpl = load_prompt_templates(self.settings.PROMPT_VERSION)

        signals_json = json.dumps([s.model_dump() for s in signals], indent=2)
        candidates_json = json.dumps([r.model_dump() for r in rule_candidates], indent=2)

        user_prompt = user_tmpl.format(
            row_count=analysis.meta.rows,
            member_count=analysis.segments.total_members,
            date_range=f"{analysis.meta.date_range.get('min')} to {analysis.meta.date_range.get('max')}",
            signals_json=signals_json,
            candidate_findings_json=candidates_json,
        )

        llm_status: Literal["ok", "partial_fallback", "fallback"] = "ok"
        fallback_reason: str | None = None
        attempts = 1
        llm_meta: dict = {}
        final_recommendations: list[RecommendationItem] = []
        exec_summary: str | None = None

        try:
            # First call
            payload, llm_meta = self.llm_client.generate_recommendations(
                system_prompt=system_tmpl,
                user_prompt=user_prompt,
                attempt=1,
            )
            exec_summary = payload.executive_summary

            # Grounding Validation
            val_summary = validate_grounding(payload.recommendations, signals, source_label="llm")
            final_recommendations = val_summary.accepted

            # If fewer than 3 passed validation, attempt a single repair call
            if len(final_recommendations) < 3 and val_summary.rejected:
                logger.info(
                    "Attempting LLM repair call (only %d passed validation)",
                    len(final_recommendations),
                )
                attempts = 2
                repair_prompt = (
                    f"{user_prompt}\n\n"
                    f"CRITICAL REPAIR INSTRUCTION:\n"
                    f"Your previous attempt had {len(val_summary.rejected)} recommendations rejected due to grounding errors:\n"
                    f"{json.dumps(val_summary.reasons, indent=2)}\n"
                    f"Please regenerate recommendations ensuring every claim strictly matches a provided signal_id."
                )
                try:
                    repair_payload, repair_meta = self.llm_client.generate_recommendations(
                        system_prompt=system_tmpl,
                        user_prompt=repair_prompt,
                        attempt=2,
                    )
                    repair_val = validate_grounding(
                        repair_payload.recommendations, signals, source_label="llm_repaired"
                    )
                    final_recommendations.extend(repair_val.accepted)
                    if repair_payload.executive_summary:
                        exec_summary = repair_payload.executive_summary
                except Exception as repair_exc:
                    logger.warning("Repair call failed: %s", repair_exc)

            # If still < 3 valid recommendations, backstop from rule candidates
            if len(final_recommendations) < 3:
                llm_status = "partial_fallback"
                fallback_reason = "Fewer than 3 LLM recommendations passed grounding validation; supplemented with rules."
                existing_titles = {r.title.lower() for r in final_recommendations}
                for rc in rule_candidates:
                    if len(final_recommendations) >= 3:
                        break
                    if rc.title.lower() not in existing_titles:
                        rc.source = "rule_fallback"
                        final_recommendations.append(rc)
                        existing_titles.add(rc.title.lower())

        except Exception as exc:
            logger.error("LLM Generation failed: %s. Initiating rule engine fallback.", exc)
            llm_status = "fallback"
            fallback_reason = f"Gemini error: {exc}"
            for rc in rule_candidates:
                rc.source = "rule_fallback"
            final_recommendations = rule_candidates
            exec_summary = (
                f"Generated by rule engine fallback due to LLM unavailability. "
                f"Identified {len(final_recommendations)} grounded improvement opportunities."
            )

        # Guarantee >= 3 always
        if len(final_recommendations) < 3:
            for rc in rule_candidates:
                if len(final_recommendations) >= 3:
                    break
                final_recommendations.append(rc)

        total_latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        ai_status = AIStatusBlock(
            status=llm_status,
            provider="gemini",
            model_used=llm_meta.get("model", self.settings.GEMINI_MODEL),
            prompt_version=self.settings.PROMPT_VERSION,
            latency_ms=llm_meta.get("latency_ms", total_latency_ms),
            attempts=attempts,
            tokens_in=llm_meta.get("tokens_in"),
            tokens_out=llm_meta.get("tokens_out"),
            fallback_reason=fallback_reason,
            validation={"accepted": len(final_recommendations), "attempts": attempts},
        )

        resp_final = RecommendationsResponse(
            meta={
                "dataset_id": dataset_id,
                "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
                "duration_ms": total_latency_ms,
                "cached": False,
                "recommendation_count": len(final_recommendations),
                "engine": engine,
            },
            ai=ai_status,
            executive_summary=exec_summary,
            recommendations=final_recommendations,
        )

        # Cache successful AI or transient fallbacks with short TTL
        ttl = (
            self.settings.CACHE_TTL_SECONDS
            if llm_status == "ok"
            else self.settings.CACHE_TRANSIENT_TTL_SECONDS
        )
        self.cache.set(cache_key, resp_final.model_dump(), ttl_seconds=ttl)

        return resp_final, False
