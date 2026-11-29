"""Analysis API router providing statistical metrics for uploaded datasets."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.analysis.schemas import AnalysisResponse
from app.analysis.service import AnalysisService
from app.db.session import get_db

router = APIRouter(prefix="/datasets", tags=["analysis"])


def get_analysis_service(session: Session = Depends(get_db)) -> AnalysisService:
    """Provide AnalysisService dependency."""
    return AnalysisService(session)


@router.get(
    "/{dataset_id}/analysis",
    response_model=AnalysisResponse,
    summary="Compute engagement statistics for a dataset",
)
def get_dataset_analysis(
    dataset_id: str,
    response: Response,
    refresh: bool = False,
    service: AnalysisService = Depends(get_analysis_service),
) -> AnalysisResponse:
    """Compute mean, median, mode, trends, anomalies, and segments for a dataset.

    Returns deterministic statistics verifiable against the uploaded CSV rows.
    Supports ?refresh=true to bypass cache.
    """
    analysis, was_cached = service.analyze_dataset(dataset_id, refresh=refresh)
    response.headers["X-Cache"] = "HIT" if was_cached else "MISS"
    return analysis
