"""Member segmentation using RFM quantile scoring and concentration metrics."""

from __future__ import annotations

import datetime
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

    Also calculates interaction volume concentration (top 10% share & Gini coefficient).
    """
    if "member_id" not in df.columns or df["member_id"].dropna().empty:
        return {
            "counts": {
                "Champions": 0,
                "Regulars": 0,
                "At-Risk": 0,
                "Dormant": 0,
                "One-and-Done": 0,
            },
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

    has_attended = "attended" in df.columns
    has_interactions = "interaction_count" in df.columns

    today = (
        pd.to_datetime(df["event_date"]).max()
        if "event_date" in df.columns
        else datetime.datetime.now()
    )

    # Aggregate by member
    member_records = []
    for mid, group in df.groupby("member_id"):
        interactions = int(group["interaction_count"].sum()) if has_interactions else len(group)
        events_attended = int(group["attended"].sum()) if has_attended else len(group)
        last_date = (
            pd.to_datetime(group["event_date"]).max() if "event_date" in group.columns else today
        )
        recency_days = (today - last_date).days if pd.notna(last_date) else 0

        member_records.append(
            {
                "member_id": str(mid),
                "interactions": interactions,
                "events_attended": events_attended,
                "recency_days": max(0, recency_days),
            }
        )

    mdf = pd.DataFrame(member_records)
    total_members = len(mdf)
    if total_members == 0:
        return {
            "counts": {
                "Champions": 0,
                "Regulars": 0,
                "At-Risk": 0,
                "Dormant": 0,
                "One-and-Done": 0,
            },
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

    # Concentration calculation
    interaction_arr = mdf["interactions"].to_numpy(dtype=float)
    gini = compute_gini_coefficient(interaction_arr)

    top_10_count = max(1, int(np.ceil(total_members * 0.10)))
    top_10_interactions = float(mdf.nlargest(top_10_count, "interactions")["interactions"].sum())
    total_interactions = float(mdf["interactions"].sum())
    top_10_share = (top_10_interactions / total_interactions) if total_interactions > 0 else 0.0

    # Rule-based RFM classification
    r_med = mdf["recency_days"].median()
    f_med = mdf["events_attended"].median()

    counts = {"Champions": 0, "Regulars": 0, "At-Risk": 0, "Dormant": 0, "One-and-Done": 0}

    for _, row in mdf.iterrows():
        f = row["events_attended"]
        r = row["recency_days"]
        i = row["interactions"]

        if f <= 1 and r > r_med:
            counts["One-and-Done"] += 1
        elif r > r_med and f < f_med:
            counts["Dormant"] += 1
        elif r > r_med and f >= f_med:
            counts["At-Risk"] += 1
        elif f > f_med and i >= mdf["interactions"].quantile(0.75):
            counts["Champions"] += 1
        else:
            counts["Regulars"] += 1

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
