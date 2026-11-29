"""Recommendations API router supporting ?engine=ai|rules queries."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.recommendations.engine import RecommendationEngine
from app.recommendations.schemas import RecommendationsResponse

router = APIRouter(prefix="/datasets", tags=["recommendations"])


def get_recommendation_engine(session: Session = Depends(get_db)) -> RecommendationEngine:
    """Provide RecommendationEngine dependency."""
    return RecommendationEngine(session)


@router.get(
    "/{dataset_id}/recommendations",
    response_model=RecommendationsResponse,
    summary="Get community improvement recommendations",
)
def get_recommendations(
    dataset_id: str,
    response: Response,
    engine: Literal["ai", "rules"] = Query("rules", description="Engine mode: 'ai' or 'rules'"),
    service: RecommendationEngine = Depends(get_recommendation_engine),
) -> RecommendationsResponse:
    """Generate actionable, grounded recommendations based on dataset analysis.

    Always guarantees >= 3 recommendations with concrete evidence, action steps,
    and expected impacts.
    """
    recs = service.generate_recommendations(dataset_id=dataset_id, engine=engine)
    response.headers["X-Cache"] = "MISS"
    return recs
