"""Robust anomaly detection using Median Absolute Deviation (MAD) and IQR."""

from __future__ import annotations

from typing import Any

import numpy as np


def compute_anomalies(
    weekly_data: list[dict[str, Any]],
    event_attendance: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Detect anomalies in weekly total interactions and per-event attendance.

    Uses modified Z-score based on MAD:
        M_i = 0.6745 * (x_i - median) / MAD
    Flags outliers where |M_i| >= 2.5. Fallback to IQR if MAD == 0.
    """
    anomalies: list[dict[str, Any]] = []

    # 1. Weekly interaction anomalies
    if len(weekly_data) >= 4:
        values = np.array([w["total_interactions"] for w in weekly_data], dtype=float)
        med = float(np.median(values))
        mad = float(np.median(np.abs(values - med)))

        for w in weekly_data:
            val = float(w["total_interactions"])
            if mad > 0:
                mod_z = 0.6745 * (val - med) / mad
            else:
                # Fallback to IQR
                q75, q25 = np.percentile(values, [75, 25])
                iqr = q75 - q25
                mod_z = (val - med) / (iqr + 1e-6)

            if abs(mod_z) >= 2.5:
                anomalies.append(
                    {
                        "kind": "weekly_interactions",
                        "target": w["week_start"],
                        "value": round(val, 2),
                        "expected": round(med, 2),
                        "z_score": round(float(mod_z), 2),
                        "direction": "high" if mod_z > 0 else "low",
                    }
                )

    # 2. Per-event attendance rate anomalies
    if event_attendance and len(event_attendance) >= 4:
        rates = [
            e["attendance_rate"] for e in event_attendance if e.get("attendance_rate") is not None
        ]
        if len(rates) >= 4:
            arr = np.array(rates, dtype=float)
            med = float(np.median(arr))
            mad = float(np.median(np.abs(arr - med)))

            for e in event_attendance:
                rate = e.get("attendance_rate")
                if rate is None:
                    continue
                if mad > 0:
                    mod_z = 0.6745 * (rate - med) / mad
                else:
                    q75, q25 = np.percentile(arr, [75, 25])
                    iqr = q75 - q25
                    mod_z = (rate - med) / (iqr + 1e-6)

                if abs(mod_z) >= 2.5:
                    anomalies.append(
                        {
                            "kind": "event_attendance_rate",
                            "target": e.get("event_name") or e.get("event_id"),
                            "value": round(rate, 4),
                            "expected": round(med, 4),
                            "z_score": round(float(mod_z), 2),
                            "direction": "high" if mod_z > 0 else "low",
                        }
                    )

    return anomalies
