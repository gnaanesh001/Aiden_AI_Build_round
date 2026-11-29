"""Pure statistical functions for metrics.

Calculates mean, median, mode, std, min, max, count.
Handles multimodal distributions, continuous value rounding, and null-safety.
Guarantees that NaN or Infinite values are never produced in the output.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def compute_metric_stats(
    series: pd.Series | list[float | int],
    round_mode_decimals: int | None = None,
) -> dict[str, Any] | None:
    """Compute summary statistics for a numeric or rate series.

    Rules:
    - Empty series or all-null returns None.
    - Mode: Returns list of modes. If continuous (round_mode_decimals given),
      rounds values first to avoid floating point precision artifacts.
      If all values appear only once and n > 1, returns [] to avoid returning
      a massive array on large datasets. If n == 1, returns [value].
    - std: Sample standard deviation (ddof=1) when n >= 2, 0.0 when n == 1, null when n == 0.
    - JSON-safe: All numbers guaranteed finite (no NaN, no Inf).
    """
    if isinstance(series, list):
        s = pd.Series(series, dtype=float)
    else:
        s = pd.to_numeric(series, errors="coerce")

    s = s.dropna()
    # Filter non-finite values
    s = s[np.isfinite(s)]

    if len(s) == 0:
        return None

    n = int(len(s))
    mean_val = float(s.mean())
    median_val = float(s.median())
    min_val = float(s.min())
    max_val = float(s.max())

    if n >= 2:
        std_val: float | None = float(s.std(ddof=1))
        if math.isnan(std_val):
            std_val = 0.0
    else:
        std_val = 0.0

    # Mode calculation
    mode_series = s
    if round_mode_decimals is not None:
        mode_series = s.round(round_mode_decimals)

    counts = mode_series.value_counts()
    if len(counts) == 0:
        modes: list[float] = []
    else:
        max_freq = int(counts.max())
        if max_freq > 1:
            # Pick all values that share the maximum frequency
            modes = sorted([float(x) for x in counts[counts == max_freq].index])
        elif n == 1:
            modes = [float(s.iloc[0])]
        else:
            # All elements are unique (frequency = 1) and n > 1
            modes = []

    return {
        "mean": round(mean_val, 4),
        "median": round(median_val, 4),
        "mode": [round(m, 4) for m in modes],
        "std": round(std_val, 4) if std_val is not None else None,
        "min": round(min_val, 4),
        "max": round(max_val, 4),
        "count": n,
    }
