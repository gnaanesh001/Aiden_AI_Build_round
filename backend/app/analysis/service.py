"""Service orchestrating pure analysis components on structured dataset records."""

from __future__ import annotations

import datetime
import time
from typing import Any

import pandas as pd
from app.analysis.aggregations import compute_breakdowns
from app.analysis.anomalies import compute_anomalies
from app.analysis.schemas import (
    AnalysisMeta,
    AnalysisResponse,
    AnomalyItem,
    BreakdownItem,
    ConcentrationBlock,
    MetricStats,
    SegmentBlock,
    StatisticsBlock,
    TimeSeriesBlock,
    TrendInfo,
    WeeklyDataPoint,
)
from app.analysis.segmentation import compute_member_segments
from app.analysis.statistics import compute_metric_stats
from app.analysis.trends import compute_weekly_time_series
from app.api.errors import NotFoundError
from app.cache.keys import build_analysis_cache_key
from app.cache.memory import get_cache
from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import EngagementRecord
from app.db.repositories import DatasetRepository
from sqlalchemy import select
from sqlalchemy.orm import Session

logger = get_logger("analysis_service")


class AnalysisService:
    """Computes comprehensive engagement statistics and metrics for a dataset."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = DatasetRepository(session)
        self.cache = get_cache()
        self.settings = get_settings()

    def analyze_dataset(
        self, dataset_id: str, refresh: bool = False
    ) -> tuple[AnalysisResponse, bool]:
        """Fetch records from SQLite into pandas and run pure analysis functions.

        Returns:
            tuple[AnalysisResponse, was_cached: bool]
        """
        start_time = time.perf_counter()

        dataset = self.repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError("Dataset", dataset_id)

        cache_key = build_analysis_cache_key(dataset.content_sha256, analysis_version="1.0.0")

        # Check cache if refresh is not forced
        if not refresh:
            cached_data = self.cache.get(cache_key)
            if cached_data is not None:
                duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
                # Clone cached response with updated runtime duration and cached flag
                resp = AnalysisResponse.model_validate(cached_data)
                resp.meta.duration_ms = duration_ms
                resp.meta.cached = True
                return resp, True

        # Select only needed columns for speed and lower memory usage
        stmt = select(
            EngagementRecord.member_id,
            EngagementRecord.event_id,
            EngagementRecord.event_name,
            EngagementRecord.event_type,
            EngagementRecord.event_date,
            EngagementRecord.registered,
            EngagementRecord.attended,
            EngagementRecord.interaction_count,
            EngagementRecord.interaction_type,
            EngagementRecord.channel,
            EngagementRecord.duration_minutes,
        ).where(EngagementRecord.dataset_id == dataset_id)

        rows = self.session.execute(stmt).fetchall()
        df = pd.DataFrame(
            rows,
            columns=[
                "member_id",
                "event_id",
                "event_name",
                "event_type",
                "event_date",
                "registered",
                "attended",
                "interaction_count",
                "interaction_type",
                "channel",
                "duration_minutes",
            ],
        )

        row_count = len(df)

        # 1. Statistics module [MUST 2]
        # (a) attendance_rate per event (attended / registered, guard registered=0)
        attendance_stats: dict[str, Any] | None = None
        event_attendance_list: list[dict[str, Any]] = []

        if "attended" in df.columns and "registered" in df.columns and not df.empty:
            event_rates: list[float] = []
            for eid, group in df.groupby("event_id"):
                reg_sum = group["registered"].sum()
                if reg_sum > 0:
                    att_rate = float(group["attended"].sum() / reg_sum)
                    event_rates.append(att_rate)
                    event_attendance_list.append(
                        {
                            "event_id": str(eid),
                            "event_name": group["event_name"].iloc[0]
                            if pd.notna(group["event_name"].iloc[0])
                            else str(eid),
                            "attendance_rate": att_rate,
                        }
                    )
            if event_rates:
                # Round to 2 decimals for continuous mode
                attendance_stats = compute_metric_stats(event_rates, round_mode_decimals=2)

        # (b) interactions_per_member
        interactions_per_member_stats: dict[str, Any] | None = None
        if "interaction_count" in df.columns and not df.empty:
            member_interactions = df.groupby("member_id")["interaction_count"].sum()
            interactions_per_member_stats = compute_metric_stats(member_interactions)

        # (c) interaction_count per record
        raw_interaction_stats: dict[str, Any] | None = None
        if "interaction_count" in df.columns and not df.empty:
            raw_interaction_stats = compute_metric_stats(df["interaction_count"])

        # (d) events_attended_per_member
        events_attended_stats: dict[str, Any] | None = None
        if "attended" in df.columns and not df.empty:
            member_attended = df.groupby("member_id")["attended"].sum()
            events_attended_stats = compute_metric_stats(member_attended)

        # (e) duration_minutes
        duration_stats: dict[str, Any] | None = None
        if "duration_minutes" in df.columns and not df["duration_minutes"].dropna().empty:
            duration_stats = compute_metric_stats(df["duration_minutes"], round_mode_decimals=1)

        statistics_block = StatisticsBlock(
            attendance_rate=MetricStats(**attendance_stats) if attendance_stats else None,
            interactions_per_member=MetricStats(**interactions_per_member_stats)
            if interactions_per_member_stats
            else None,
            interaction_count=MetricStats(**raw_interaction_stats)
            if raw_interaction_stats
            else None,
            events_attended_per_member=MetricStats(**events_attended_stats)
            if events_attended_stats
            else None,
            duration_minutes=MetricStats(**duration_stats) if duration_stats else None,
        )

        # 2. Breakdowns
        raw_breakdowns = compute_breakdowns(df)
        breakdowns = {
            name: [BreakdownItem(**item) for item in items]
            for name, items in raw_breakdowns.items()
        }

        # 3. Time Series & Trends
        raw_ts = compute_weekly_time_series(df)
        time_series_block = TimeSeriesBlock(
            weekly=[WeeklyDataPoint(**w) for w in raw_ts["weekly"]],
            trend=TrendInfo(**raw_ts["trend"]),
        )

        # 4. Member Segmentation & Concentration
        raw_segments = compute_member_segments(df)
        segment_block = SegmentBlock(
            counts=raw_segments["counts"],
            percentages=raw_segments["percentages"],
            concentration=ConcentrationBlock(**raw_segments["concentration"]),
            total_members=raw_segments["total_members"],
        )

        # 5. Anomalies
        raw_anomalies = compute_anomalies(raw_ts["weekly"], event_attendance_list)
        anomalies = [AnomalyItem(**a) for a in raw_anomalies]

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        meta = AnalysisMeta(
            dataset_id=dataset.id,
            rows=row_count,
            date_range={
                "min": dataset.date_min.isoformat() if dataset.date_min else None,
                "max": dataset.date_max.isoformat() if dataset.date_max else None,
            },
            analysis_version="1.0.0",
            generated_at=datetime.datetime.now(datetime.UTC),
            duration_ms=duration_ms,
            cached=False,
        )

        response_obj = AnalysisResponse(
            meta=meta,
            statistics=statistics_block,
            breakdowns=breakdowns,
            time_series=time_series_block,
            segments=segment_block,
            anomalies=anomalies,
        )

        # Store in cache
        self.cache.set(
            cache_key, response_obj.model_dump(), ttl_seconds=self.settings.CACHE_TTL_SECONDS
        )
        return response_obj, False
