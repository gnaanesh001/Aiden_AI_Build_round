"""Unit tests verifying statistics module against Python's built-in statistics module."""

from __future__ import annotations

import statistics

from app.analysis.statistics import compute_metric_stats


def test_stats_matches_python_statistics() -> None:
    """Compare compute_metric_stats against Python stdlib statistics module."""
    data = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    result = compute_metric_stats(data)

    assert result is not None
    assert result["mean"] == round(statistics.mean(data), 4)
    assert result["median"] == round(statistics.median(data), 4)
    assert result["mode"] == [4.0]
    assert result["std"] == round(statistics.stdev(data), 4)
    assert result["min"] == 2.0
    assert result["max"] == 9.0
    assert result["count"] == 8


def test_stats_multimodal() -> None:
    """Multimodal distributions should return all modes sorted."""
    data = [1.0, 1.0, 2.0, 3.0, 3.0, 4.0]
    result = compute_metric_stats(data)

    assert result is not None
    assert result["mode"] == [1.0, 3.0]
    assert result["mean"] == round(14.0 / 6.0, 4)


def test_stats_single_value() -> None:
    """Single value series returns std=0.0 and mode=[x]."""
    result = compute_metric_stats([42.0])

    assert result is not None
    assert result["mean"] == 42.0
    assert result["median"] == 42.0
    assert result["mode"] == [42.0]
    assert result["std"] == 0.0
    assert result["count"] == 1


def test_stats_all_identical() -> None:
    """All identical values series has std=0.0 and mode=[x]."""
    result = compute_metric_stats([5.0, 5.0, 5.0, 5.0])

    assert result is not None
    assert result["mean"] == 5.0
    assert result["median"] == 5.0
    assert result["mode"] == [5.0]
    assert result["std"] == 0.0
    assert result["count"] == 4


def test_stats_empty_and_all_null() -> None:
    """Empty or all-null series returns None."""
    assert compute_metric_stats([]) is None
    assert compute_metric_stats([None, float("nan")]) is None


def test_stats_continuous_rounding_mode() -> None:
    """Continuous rates round values before mode counting."""
    data = [0.33333, 0.3312, 0.6666, 0.6678, 1.0]
    result = compute_metric_stats(data, round_mode_decimals=2)

    assert result is not None
    # 0.33 appears twice, 0.67 appears twice
    assert result["mode"] == [0.33, 0.67]
