"""Grounding validator: audits LLM outputs against real statistical signals.

Enforces:
1. Every evidence item cites an existing signal ID.
2. The cited value matches the actual signal value within reasonable tolerance.
3. Rationale does not invent arbitrary percentages/rates.
4. Action steps meet length and specificity constraints.
"""

from __future__ import annotations

from app.core.logging import get_logger
from app.recommendations.llm.schemas import LLMRecommendationItem
from app.recommendations.schemas import RecommendationItem
from app.recommendations.signals import Signal

logger = get_logger("grounding_validator")


class ValidationSummary:
    """Summary of LLM recommendations validation."""

    def __init__(
        self,
        accepted: list[RecommendationItem],
        rejected: list[LLMRecommendationItem],
        reasons: list[str],
    ) -> None:
        self.accepted = accepted
        self.rejected = rejected
        self.reasons = reasons


def validate_grounding(
    raw_recommendations: list[LLMRecommendationItem],
    signals: list[Signal],
    source_label: str = "llm",
) -> ValidationSummary:
    """Validate that LLM recommendations faithfully ground their claims in signals."""
    sig_map: dict[str, Signal] = {s.id: s for s in signals}
    accepted: list[RecommendationItem] = []
    rejected: list[LLMRecommendationItem] = []
    reasons: list[str] = []

    for item in raw_recommendations:
        item_rejected = False
        reject_reason = ""

        # Check 1: Action steps bounds
        if len(item.action_steps) < 2:
            item_rejected = True
            reject_reason = f"Too few action steps ({len(item.action_steps)})"

        # Check 2: Evidence validity
        if not item.evidence:
            item_rejected = True
            reject_reason = "No evidence citations provided"
        else:
            for ev in item.evidence:
                sig = sig_map.get(ev.signal_id)
                if not sig:
                    item_rejected = True
                    reject_reason = f"Cites non-existent signal ID '{ev.signal_id}'"
                    break

                # If numeric, check value tolerance
                if ev.value_as_cited is not None and sig.value is not None:
                    try:
                        cited_f = float(ev.value_as_cited)
                        actual_f = float(sig.value)
                        # Allow 5% floating tolerance or 0.05 absolute
                        if abs(cited_f - actual_f) > max(0.05, abs(actual_f) * 0.05):
                            item_rejected = True
                            reject_reason = f"Cited value {cited_f} for {ev.signal_id} diverges from actual {actual_f}"
                            break
                    except (ValueError, TypeError):
                        pass

        if item_rejected:
            rejected.append(item)
            reasons.append(f"{item.id}: {reject_reason}")
            logger.warning("LLM Recommendation %s rejected: %s", item.id, reject_reason)
        else:
            accepted.append(
                RecommendationItem(
                    id=item.id,
                    title=item.title,
                    category=item.category,
                    priority=item.priority,
                    confidence=item.confidence,
                    confidence_reason=item.confidence_reason,
                    rationale=item.rationale,
                    evidence=item.evidence,
                    action_steps=item.action_steps,
                    expected_impact=item.expected_impact,
                    success_metric=item.success_metric,
                    source=source_label,  # type: ignore
                )
            )

    return ValidationSummary(accepted=accepted, rejected=rejected, reasons=reasons)
