"""Unit tests for signals extraction and rule catalog evaluation."""

from __future__ import annotations

from app.analysis.schemas import (
    AnalysisMeta,
    AnalysisResponse,
    BreakdownItem,
    ConcentrationBlock,
    MetricStats,
    SegmentBlock,
    StatisticsBlock,
    TimeSeriesBlock,
    TrendInfo,
)
from app.recommendations.rules import evaluate_rules
from app.recommendations.signals import extract_signals


def create_mock_analysis(
    att_mean: float = 0.40,
    slope: float = -12.0,
    direction: str = "declining",
    top10_share: float = 0.65,
    gini: float = 0.62,
    dormant_share: float = 0.35,
    one_and_done: float = 0.40,
    worst_et_spread: float = 0.30,
    weekday_spread: float = 0.35,
    rows: int = 200,
    weeks: int = 8,
) -> AnalysisResponse:
    """Helper creating an AnalysisResponse with controlled parameters."""
    return AnalysisResponse(
        meta=AnalysisMeta(
            dataset_id="test-id",
            rows=rows,
            date_range={"min": "2026-01-01", "max": "2026-02-28"},
            analysis_version="1.0.0",
            generated_at="2026-01-01T00:00:00Z",
            duration_ms=10.0,
            cached=False,
        ),
        statistics=StatisticsBlock(
            attendance_rate=MetricStats(
                mean=att_mean, median=att_mean, mode=[att_mean], std=0.1, min=0.1, max=0.9, count=10
            ),
            interactions_per_member=MetricStats(
                mean=8.0, median=6.0, mode=[4.0], std=5.0, min=1.0, max=40.0, count=50
            ),
        ),
        breakdowns={
            "by_event_type": [
                BreakdownItem(
                    key="workshop", records=50, attendance_rate=0.70, total_interactions=200
                ),
                BreakdownItem(
                    key="meetup",
                    records=50,
                    attendance_rate=0.70 - worst_et_spread,
                    total_interactions=80,
                ),
            ],
            "by_weekday": [
                BreakdownItem(key="Wednesday", records=50, total_interactions=100),
                BreakdownItem(
                    key="Friday", records=50, total_interactions=int(100 * (1 - weekday_spread))
                ),
            ],
        },
        time_series=TimeSeriesBlock(
            weekly=[],
            trend=TrendInfo(
                slope=slope,
                r_squared=0.75,
                direction=direction,
                sufficient_data=True,
                week_count=weeks,
            ),
        ),
        segments=SegmentBlock(
            counts={
                "Champions": 5,
                "Regulars": 15,
                "At-Risk": 10,
                "Dormant": int(50 * dormant_share),
                "One-and-Done": int(50 * one_and_done),
            },
            percentages={
                "Champions": 0.10,
                "Regulars": 0.30,
                "At-Risk": 0.20,
                "Dormant": dormant_share,
                "One-and-Done": one_and_done,
            },
            concentration=ConcentrationBlock(gini=gini, top_10_pct_share=top10_share),
            total_members=50,
        ),
        anomalies=[],
    )


def test_extract_signals_stable_ids() -> None:
    """Signals extraction generates stable IDs with correctly parsed benchmarks."""
    analysis = create_mock_analysis()
    signals = extract_signals(analysis)

    sig_ids = [s.id for s in signals]
    assert "S01" in sig_ids
    assert "S03" in sig_ids
    assert "S06" in sig_ids
    assert "S07" in sig_ids

    s01 = next(s for s in signals if s.id == "S01")
    assert s01.value == 0.40
    assert s01.direction == "below_benchmark"


def test_evaluate_rules_trigger_conditions() -> None:
    """Rules trigger when specific signal thresholds are crossed."""
    analysis = create_mock_analysis(
        att_mean=0.45,  # < 0.55 triggers R02 LOW_ATTENDANCE
        slope=-10.0,
        direction="declining",  # triggers R04 DECLINING_TREND
        top10_share=0.70,  # > 0.50 triggers R05 HIGH_CONCENTRATION
    )
    signals = extract_signals(analysis)
    recommendations = evaluate_rules(signals)

    rec_ids = [r.id for r in recommendations]
    assert "REC_LOW_ATTENDANCE" in rec_ids
    assert "REC_DECLINING_TREND" in rec_ids
    assert "REC_HIGH_CONCENTRATION" in rec_ids
    assert len(recommendations) >= 3


def test_guaranteed_at_least_three_recommendations_on_healthy_dataset() -> None:
    """Even on a perfectly healthy dataset where 0 issue rules fire, baseline rules guarantee >= 3."""
    healthy_analysis = create_mock_analysis(
        att_mean=0.90,  # Healthy
        slope=15.0,
        direction="growing",  # Healthy
        top10_share=0.30,  # Balanced
        gini=0.35,  # Balanced
        dormant_share=0.10,  # Low
        one_and_done=0.15,  # Low
        worst_et_spread=0.05,
        weekday_spread=0.05,
    )
    signals = extract_signals(healthy_analysis)
    recs = evaluate_rules(signals)

    assert len(recs) >= 3
    sources = [r.source for r in recs]
    assert "baseline" in sources
