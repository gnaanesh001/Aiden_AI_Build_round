"""Pydantic schemas for the recommendation engine (rules and Gemini LLM output)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    """An exact piece of evidence citing a signal ID and the cited value."""

    signal_id: str
    value_as_cited: float | str | None = None


class RecommendationItem(BaseModel):
    """A structured, actionable community recommendation."""

    id: str
    title: str = Field(..., max_length=140)
    category: str = Field(
        ..., description="retention | growth | optimization | data_quality | scheduling"
    )
    priority: Literal["high", "medium", "low"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_reason: str = ""
    rationale: str
    evidence: list[EvidenceItem] = Field(default_factory=list)
    action_steps: list[str] = Field(..., min_length=1)
    expected_impact: str
    success_metric: str
    source: Literal["rule", "baseline", "llm", "llm_repaired", "rule_fallback"] = "rule"


class AIStatusBlock(BaseModel):
    """Observability metadata about AI/LLM execution."""

    status: Literal["ok", "partial_fallback", "fallback", "not_configured"]
    provider: str = "gemini"
    model_used: str | None = None
    prompt_version: str = "v1"
    latency_ms: float = 0.0
    attempts: int = 1
    tokens_in: int | None = None
    tokens_out: int | None = None
    fallback_reason: str | None = None
    validation: dict[str, Any] = Field(default_factory=dict)


class RecommendationsResponse(BaseModel):
    """Complete recommendations endpoint response."""

    meta: dict[str, Any]
    ai: AIStatusBlock
    executive_summary: str | None = None
    recommendations: list[RecommendationItem]
