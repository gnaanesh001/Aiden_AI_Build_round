"""Categorical aggregations and breakdowns across event attributes."""

from __future__ import annotations

from typing import Any

import pandas as pd


def compute_breakdowns(df: pd.DataFrame) -> dict[str, list[dict[str, Any]]]:
    """Compute breakdowns by event_type, weekday, interaction_type, and channel."""
    breakdowns: dict[str, list[dict[str, Any]]] = {}

    has_attended = "attended" in df.columns
    has_registered = "registered" in df.columns
    has_interactions = "interaction_count" in df.columns

    # 1. By Event Type
    if "event_type" in df.columns and df["event_type"].dropna().any():
        records = []
        for etype, group in df.groupby("event_type"):
            if not str(etype).strip():
                continue
            count = len(group)
            total_interactions = int(group["interaction_count"].sum()) if has_interactions else 0

            att_rate: float | None = None
            if has_attended and has_registered:
                reg_sum = group["registered"].sum()
                att_rate = (
                    round(float(group["attended"].sum() / reg_sum), 4) if reg_sum > 0 else None
                )

            records.append(
                {
                    "key": str(etype),
                    "records": count,
                    "attendance_rate": att_rate,
                    "total_interactions": total_interactions,
                    "mean_interactions": round(float(group["interaction_count"].mean()), 2)
                    if has_interactions and count > 0
                    else 0.0,
                }
            )
        breakdowns["by_event_type"] = sorted(records, key=lambda x: x["records"], reverse=True)

    # 2. By Weekday (0=Monday, 6=Sunday)
    if "event_date" in df.columns and df["event_date"].dropna().any():
        df_dates = df.copy()
        df_dates["dt"] = pd.to_datetime(df_dates["event_date"])
        df_dates["weekday_num"] = df_dates["dt"].dt.day_of_week
        weekday_names = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]

        records = []
        for w_num in range(7):
            w_name = weekday_names[w_num]
            group = df_dates[df_dates["weekday_num"] == w_num]
            count = len(group)
            if count == 0:
                continue
            total_interactions = int(group["interaction_count"].sum()) if has_interactions else 0

            att_rate = None
            if has_attended and has_registered:
                reg_sum = group["registered"].sum()
                att_rate = (
                    round(float(group["attended"].sum() / reg_sum), 4) if reg_sum > 0 else None
                )

            records.append(
                {
                    "key": w_name,
                    "weekday_num": w_num,
                    "records": count,
                    "attendance_rate": att_rate,
                    "total_interactions": total_interactions,
                }
            )
        breakdowns["by_weekday"] = records

    # 3. By Interaction Type
    if "interaction_type" in df.columns and df["interaction_type"].dropna().any():
        records = []
        for itype, group in df.groupby("interaction_type"):
            if not str(itype).strip():
                continue
            count = len(group)
            total_interactions = (
                int(group["interaction_count"].sum()) if has_interactions else count
            )
            records.append(
                {
                    "key": str(itype),
                    "records": count,
                    "total_interactions": total_interactions,
                }
            )
        breakdowns["by_interaction_type"] = sorted(
            records, key=lambda x: x["records"], reverse=True
        )

    # 4. By Channel
    if "channel" in df.columns and df["channel"].dropna().any():
        records = []
        for chan, group in df.groupby("channel"):
            if not str(chan).strip():
                continue
            count = len(group)
            total_interactions = int(group["interaction_count"].sum()) if has_interactions else 0
            records.append(
                {
                    "key": str(chan),
                    "records": count,
                    "total_interactions": total_interactions,
                }
            )
        breakdowns["by_channel"] = sorted(records, key=lambda x: x["records"], reverse=True)

    return breakdowns
