"""Pydantic schemas for data analysis responses."""

from __future__ import annotations

import datetime

from pydantic import BaseModel


class MetricStats(BaseModel):
    """Statistical summary of a single metric."""

    mean: float
    median: float
    mode: list[float]
    std: float | None = None
    min: float
    max: float
    count: int


class StatisticsBlock(BaseModel):
    """Full suite of engagement statistics required by [MUST 2]."""

    attendance_rate: MetricStats | None = None
    interactions_per_member: MetricStats | None = None
    interaction_count: MetricStats | None = None
    events_attended_per_member: MetricStats | None = None
    duration_minutes: MetricStats | None = None


class BreakdownItem(BaseModel):
    """Categorical aggregation item."""

    key: str
    records: int
    attendance_rate: float | None = None
    total_interactions: int = 0
    mean_interactions: float | None = None
    weekday_num: int | None = None


class WeeklyDataPoint(BaseModel):
    """Weekly time-series aggregation point."""

    week_start: str
    active_members: int
    attendance_rate: float | None = None
    total_interactions: int = 0
    event_count: int = 0


class TrendInfo(BaseModel):
    """Linear regression trend on weekly interactions."""

    slope: float
    normalized_slope: float | None = None
    r_squared: float
    direction: str
    sufficient_data: bool
    week_count: int = 0


class TimeSeriesBlock(BaseModel):
    """Weekly timeline with linear trend analysis."""

    weekly: list[WeeklyDataPoint]
    trend: TrendInfo


class ConcentrationBlock(BaseModel):
    """Engagement concentration metrics."""

    gini: float
    top_10_pct_share: float


class SegmentBlock(BaseModel):
    """Member segmentation breakdown."""

    counts: dict[str, int]
    percentages: dict[str, float]
    concentration: ConcentrationBlock
    total_members: int


class AnomalyItem(BaseModel):
    """Detected anomaly."""

    kind: str
    target: str
    value: float
    expected: float
    z_score: float
    direction: str


class AnalysisMeta(BaseModel):
    """Metadata regarding dataset analysis execution."""

    dataset_id: str
    rows: int
    date_range: dict[str, str | None]
    analysis_version: str = "1.0.0"
    generated_at: datetime.datetime
    duration_ms: float
    cached: bool = False


class AnalysisResponse(BaseModel):
    """Complete analysis response."""

    meta: AnalysisMeta
    statistics: StatisticsBlock
    breakdowns: dict[str, list[BreakdownItem]]
    time_series: TimeSeriesBlock
    segments: SegmentBlock
    anomalies: list[AnomalyItem]
