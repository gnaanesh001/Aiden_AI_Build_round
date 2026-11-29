"""Output schema contract for Gemini structured generation."""

from __future__ import annotations

from typing import Literal

from app.recommendations.schemas import EvidenceItem
from pydantic import BaseModel, Field


class LLMRecommendationItem(BaseModel):
    """Schema for individual recommendations produced by Gemini."""

    id: str = Field(..., description="e.g. REC_01")
    title: str = Field(..., max_length=140)
    category: str = Field(
        ..., description="retention | growth | optimization | data_quality | scheduling"
    )
    priority: Literal["high", "medium", "low"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_reason: str = Field(..., description="1 sentence explaining confidence")
    rationale: str = Field(..., description="2-4 sentences explaining the 'why'")
    evidence: list[EvidenceItem] = Field(..., min_length=1, description="Citations of signal IDs")
    action_steps: list[str] = Field(
        ..., min_length=2, max_length=6, description="3-5 concrete action steps"
    )
    expected_impact: str
    success_metric: str


class LLMOutputPayload(BaseModel):
    """Complete structured JSON output expected from Gemini."""

    executive_summary: str = Field(..., description="3-4 sentences executive summary")
    recommendations: list[LLMRecommendationItem] = Field(
        ..., min_length=3, description="3-7 recommendations"
    )
