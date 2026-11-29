"""Time series weekly aggregation and linear regression trend calculation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def compute_weekly_time_series(df: pd.DataFrame) -> dict[str, Any]:
    """Aggregate engagement into weekly buckets and compute linear trend slope."""
    if "event_date" not in df.columns or df["event_date"].dropna().empty:
        return {
            "weekly": [],
            "trend": {
                "slope": 0.0,
                "r_squared": 0.0,
                "direction": "insufficient_data",
                "sufficient_data": False,
            },
        }

    df_time = df.copy()
    df_time["dt"] = pd.to_datetime(df_time["event_date"])
    # Start weeks on Monday
    df_time["week_start"] = (
        df_time["dt"].dt.to_period("W-SUN").apply(lambda r: r.start_time.strftime("%Y-%m-%d"))
    )

    has_attended = "attended" in df_time.columns
    has_registered = "registered" in df_time.columns
    has_interactions = "interaction_count" in df_time.columns

    weekly_records: list[dict[str, Any]] = []
    for week_str, group in df_time.groupby("week_start"):
        active_members = int(group["member_id"].nunique())
        total_interactions = int(group["interaction_count"].sum()) if has_interactions else 0

        att_rate = None
        if has_attended and has_registered:
            reg_sum = group["registered"].sum()
            att_rate = round(float(group["attended"].sum() / reg_sum), 4) if reg_sum > 0 else None

        weekly_records.append(
            {
                "week_start": str(week_str),
                "active_members": active_members,
                "attendance_rate": att_rate,
                "total_interactions": total_interactions,
                "event_count": int(group["event_id"].nunique()),
            }
        )

    # Sort by week start date
    weekly_records.sort(key=lambda x: x["week_start"])

    # Trend computation on weekly interactions
    n_weeks = len(weekly_records)
    if n_weeks < 4:
        return {
            "weekly": weekly_records,
            "trend": {
                "slope": 0.0,
                "r_squared": 0.0,
                "direction": "insufficient_data",
                "sufficient_data": False,
                "week_count": n_weeks,
            },
        }

    y = np.array([w["total_interactions"] for w in weekly_records], dtype=float)
    x = np.arange(n_weeks, dtype=float)

    # Linear fit: y = slope * x + intercept
    slope, intercept = np.polyfit(x, y, 1)

    # R-squared calculation
    y_pred = slope * x + intercept
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r_squared = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    r_squared = max(0.0, min(1.0, float(r_squared)))

    # Normalized slope threshold relative to mean
    y_mean = np.mean(y) if np.mean(y) > 0 else 1.0
    rel_slope = slope / y_mean

    if rel_slope > 0.05:
        direction = "growing"
    elif rel_slope < -0.05:
        direction = "declining"
    else:
        direction = "stable"

    return {
        "weekly": weekly_records,
        "trend": {
            "slope": round(float(slope), 2),
            "normalized_slope": round(float(rel_slope), 4),
            "r_squared": round(float(r_squared), 4),
            "direction": direction,
            "sufficient_data": True,
            "week_count": n_weeks,
        },
    }
