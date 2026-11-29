"""Member segmentation using vectorized RFM quantile scoring and concentration metrics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def compute_gini_coefficient(values: np.ndarray) -> float:
    """Compute the Gini coefficient of an array (0=equality, 1=extreme inequality)."""
    if len(values) == 0:
        return 0.0
    v = np.sort(values).astype(float)
    if v.sum() == 0:
        return 0.0
    n = len(v)
    index = np.arange(1, n + 1)
    return float(((2 * np.sum(index * v)) / (n * np.sum(v))) - ((n + 1) / n))


def compute_member_segments(df: pd.DataFrame) -> dict[str, Any]:
    """Segment members into Champions, Regulars, At-Risk, Dormant, One-and-Done.

    Fully vectorized across DataFrame columns for maximum performance on 10k-100k rows.
    """
    empty_result = {
        "counts": {"Champions": 0, "Regulars": 0, "At-Risk": 0, "Dormant": 0, "One-and-Done": 0},
        "percentages": {
            "Champions": 0.0,
            "Regulars": 0.0,
            "At-Risk": 0.0,
            "Dormant": 0.0,
            "One-and-Done": 0.0,
        },
        "concentration": {"gini": 0.0, "top_10_pct_share": 0.0},
        "total_members": 0,
    }

    if "member_id" not in df.columns or df["member_id"].dropna().empty:
        return empty_result

    # Vectorized member grouping
    agg_dict: dict[str, Any] = {}
    if "interaction_count" in df.columns:
        agg_dict["interaction_count"] = "sum"
    if "attended" in df.columns:
        agg_dict["attended"] = "sum"
    if "event_date" in df.columns:
        agg_dict["event_date"] = "max"

    if not agg_dict:
        return empty_result

    grouped = df.groupby("member_id", as_index=False).agg(agg_dict)
    total_members = len(grouped)
    if total_members == 0:
        return empty_result

    # Columns
    interactions_series = (
        grouped["interaction_count"]
        if "interaction_count" in grouped.columns
        else pd.Series(1, index=grouped.index)
    )
    attended_series = (
        grouped["attended"] if "attended" in grouped.columns else pd.Series(1, index=grouped.index)
    )

    if "event_date" in grouped.columns:
        today = pd.to_datetime(df["event_date"]).max()
        last_dates = pd.to_datetime(grouped["event_date"])
        recency_series = (today - last_dates).dt.days.fillna(0).clip(lower=0)
    else:
        recency_series = pd.Series(0, index=grouped.index)

    # Gini & Concentration calculation
    interaction_arr = interactions_series.to_numpy(dtype=float)
    gini = compute_gini_coefficient(interaction_arr)

    top_10_count = max(1, int(np.ceil(total_members * 0.10)))
    top_10_interactions = float(interactions_series.nlargest(top_10_count).sum())
    total_interactions = float(interactions_series.sum())
    top_10_share = (top_10_interactions / total_interactions) if total_interactions > 0 else 0.0

    # Vectorized RFM categorization
    r_med = recency_series.median()
    f_med = attended_series.median()
    champ_thresh = interactions_series.quantile(0.75)

    is_one_and_done = (attended_series <= 1) & (recency_series > r_med)
    is_dormant = (~is_one_and_done) & (recency_series > r_med) & (attended_series < f_med)
    is_at_risk = (
        (~is_one_and_done) & (~is_dormant) & (recency_series > r_med) & (attended_series >= f_med)
    )
    is_champion = (
        (~is_one_and_done)
        & (~is_dormant)
        & (~is_at_risk)
        & (attended_series > f_med)
        & (interactions_series >= champ_thresh)
    )

    one_and_done_count = int(is_one_and_done.sum())
    dormant_count = int(is_dormant.sum())
    at_risk_count = int(is_at_risk.sum())
    champion_count = int(is_champion.sum())
    regulars_count = total_members - (
        one_and_done_count + dormant_count + at_risk_count + champion_count
    )

    counts = {
        "Champions": champion_count,
        "Regulars": regulars_count,
        "At-Risk": at_risk_count,
        "Dormant": dormant_count,
        "One-and-Done": one_and_done_count,
    }

    percentages = {k: round(v / total_members, 4) for k, v in counts.items()}

    return {
        "counts": counts,
        "percentages": percentages,
        "concentration": {
            "gini": round(gini, 4),
            "top_10_pct_share": round(top_10_share, 4),
        },
        "total_members": total_members,
    }
