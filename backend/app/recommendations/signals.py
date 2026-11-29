"""Signals extraction: flattens analysis metrics into structured, stable-ID signals.

Signals provide a deterministic, auditable numerical bridge between raw analysis
and the recommendation engine (rules and Gemini LLM prompt).
"""

from __future__ import annotations

from typing import Any

from app.analysis.schemas import AnalysisResponse
from pydantic import BaseModel


class Signal(BaseModel):
    """A named, auditable numeric or categorical signal with a stable ID."""

    id: str  # e.g., "S01", "S02"
    name: str
    value: Any
    unit: str
    benchmark: float | str | None = None
    direction: str | None = None
    period: str = "full_range"
    description: str


def extract_signals(analysis: AnalysisResponse) -> list[Signal]:
    """Extract a salient list of named numeric signals from AnalysisResponse."""
    signals: list[Signal] = []

    stats = analysis.statistics
    segments = analysis.segments
    trend = analysis.time_series.trend
    breakdowns = analysis.breakdowns

    total_members = segments.total_members
    row_count = analysis.meta.rows

    # S01: overall_attendance_rate
    att_mean = stats.attendance_rate.mean if stats.attendance_rate else None
    signals.append(
        Signal(
            id="S01",
            name="overall_attendance_rate",
            value=att_mean,
            unit="ratio",
            benchmark=0.75,
            direction="below_benchmark"
            if (att_mean is not None and att_mean < 0.75)
            else "at_or_above",
            description=f"Mean attendance rate across events is {att_mean * 100:.1f}%"
            if att_mean is not None
            else "No attendance data",
        )
    )

    # S02: overall_interactions_per_member
    int_mem = stats.interactions_per_member.mean if stats.interactions_per_member else 0.0
    signals.append(
        Signal(
            id="S02",
            name="overall_interactions_per_member",
            value=int_mem,
            unit="interactions/member",
            benchmark=10.0,
            direction="below_benchmark" if int_mem < 10.0 else "at_or_above",
            description=f"Average interactions per member is {int_mem:.1f}",
        )
    )

    # S03: weekly_trend_slope
    signals.append(
        Signal(
            id="S03",
            name="weekly_trend_slope",
            value=trend.slope,
            unit="interactions/week",
            benchmark=0.0,
            direction=trend.direction,
            description=f"Weekly interactions trend slope is {trend.slope:.2f}/week ({trend.direction})",
        )
    )

    # S04: trend_direction
    signals.append(
        Signal(
            id="S04",
            name="trend_direction",
            value=trend.direction,
            unit="category",
            description=f"Trend direction is {trend.direction}",
        )
    )

    # S05: trend_sufficient_data
    signals.append(
        Signal(
            id="S05",
            name="trend_sufficient_data",
            value=trend.sufficient_data,
            unit="boolean",
            description="Whether at least 4 weeks of data are available for linear trend fit",
        )
    )

    # S06: gini_coefficient
    gini = segments.concentration.gini
    signals.append(
        Signal(
            id="S06",
            name="gini_coefficient",
            value=gini,
            unit="ratio",
            benchmark=0.50,
            direction="high_inequality" if gini > 0.50 else "balanced",
            description=f"Engagement inequality Gini coefficient is {gini:.2f}",
        )
    )

    # S07: top_10_pct_interaction_share
    top10 = segments.concentration.top_10_pct_share
    signals.append(
        Signal(
            id="S07",
            name="top_10_pct_interaction_share",
            value=top10,
            unit="ratio",
            benchmark=0.50,
            direction="high_concentration" if top10 > 0.50 else "balanced",
            description=f"Top 10% of members generate {top10 * 100:.1f}% of total community interactions",
        )
    )

    # S08: dormant_member_share
    dormant_share = segments.percentages.get("Dormant", 0.0)
    signals.append(
        Signal(
            id="S08",
            name="dormant_member_share",
            value=dormant_share,
            unit="ratio",
            benchmark=0.25,
            direction="above_benchmark" if dormant_share > 0.25 else "normal",
            description=f"Dormant members represent {dormant_share * 100:.1f}% of the community",
        )
    )

    # S09: one_and_done_share
    one_and_done_share = segments.percentages.get("One-and-Done", 0.0)
    signals.append(
        Signal(
            id="S09",
            name="one_and_done_share",
            value=one_and_done_share,
            unit="ratio",
            benchmark=0.30,
            direction="above_benchmark" if one_and_done_share > 0.30 else "normal",
            description=f"One-and-Done members represent {one_and_done_share * 100:.1f}% of the community",
        )
    )

    # S10: champions_share
    champions_share = segments.percentages.get("Champions", 0.0)
    signals.append(
        Signal(
            id="S10",
            name="champions_share",
            value=champions_share,
            unit="ratio",
            benchmark=0.10,
            direction="below_benchmark" if champions_share < 0.10 else "healthy",
            description=f"Champions represent {champions_share * 100:.1f}% of the community",
        )
    )

    # Event Type Performance: S11 (best) and S12 (worst)
    event_types = breakdowns.get("by_event_type", [])
    valid_et = [et for et in event_types if et.attendance_rate is not None]
    if valid_et:
        best_et = max(valid_et, key=lambda x: x.attendance_rate or 0)
        worst_et = min(valid_et, key=lambda x: x.attendance_rate or 1)
        spread = (best_et.attendance_rate or 0) - (worst_et.attendance_rate or 0)
    else:
        best_et = None
        worst_et = None
        spread = 0.0

    signals.append(
        Signal(
            id="S11",
            name="best_event_type",
            value=best_et.key if best_et else None,
            unit="name",
            description=f"Best performing event type by attendance is '{best_et.key}' ({best_et.attendance_rate * 100:.1f}%)"
            if best_et and best_et.attendance_rate
            else "No event type data",
        )
    )
    signals.append(
        Signal(
            id="S12",
            name="worst_event_type",
            value=worst_et.key if worst_et else None,
            unit="name",
            description=f"Lowest performing event type by attendance is '{worst_et.key}' ({worst_et.attendance_rate * 100:.1f}%)"
            if worst_et and worst_et.attendance_rate
            else "No event type data",
        )
    )
    signals.append(
        Signal(
            id="S15",
            name="event_type_attendance_spread",
            value=round(spread, 4),
            unit="ratio",
            description=f"Spread between best and worst event type attendance is {spread * 100:.1f}%",
        )
    )

    # Weekday Performance: S13 (best) and S14 (worst)
    weekdays = breakdowns.get("by_weekday", [])
    if weekdays:
        best_day = max(weekdays, key=lambda x: x.total_interactions)
        worst_day = min(weekdays, key=lambda x: x.total_interactions)
        w_spread = (best_day.total_interactions - worst_day.total_interactions) / max(
            1, best_day.total_interactions
        )
    else:
        best_day = None
        worst_day = None
        w_spread = 0.0

    signals.append(
        Signal(
            id="S13",
            name="best_weekday",
            value=best_day.key if best_day else None,
            unit="name",
            description=f"Most active day is {best_day.key} ({best_day.total_interactions} interactions)"
            if best_day
            else "No weekday data",
        )
    )
    signals.append(
        Signal(
            id="S14",
            name="worst_weekday",
            value=worst_day.key if worst_day else None,
            unit="name",
            description=f"Least active day is {worst_day.key} ({worst_day.total_interactions} interactions)"
            if worst_day
            else "No weekday data",
        )
    )
    signals.append(
        Signal(
            id="S16",
            name="weekday_engagement_spread",
            value=round(w_spread, 4),
            unit="ratio",
            description=f"Weekday engagement dropoff is {w_spread * 100:.1f}%",
        )
    )

    # Anomalies: S17 and S18
    anomalies = analysis.anomalies
    signals.append(
        Signal(
            id="S17",
            name="anomaly_count",
            value=len(anomalies),
            unit="count",
            description=f"Identified {len(anomalies)} statistical anomaly data points",
        )
    )

    # Meta / Scale: S19 to S22
    signals.append(
        Signal(
            id="S19",
            name="total_members",
            value=total_members,
            unit="count",
            description=f"Total active community members: {total_members}",
        )
    )
    signals.append(
        Signal(
            id="S21",
            name="total_records",
            value=row_count,
            unit="count",
            description=f"Total analyzed engagement records: {row_count}",
        )
    )
    signals.append(
        Signal(
            id="S22",
            name="week_count",
            value=trend.week_count,
            unit="count",
            description=f"Dataset spans {trend.week_count} distinct weeks",
        )
    )

    return signals
