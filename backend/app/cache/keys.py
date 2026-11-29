"""Content-addressed cache key builder.

Ensures automatic invalidation when dataset contents, analysis version,
or engine configurations change.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def build_analysis_cache_key(
    content_sha256: str,
    analysis_version: str = "1.0.0",
) -> str:
    """Build a deterministic cache key for dataset analysis."""
    raw = f"analysis:{content_sha256}:{analysis_version}"
    hashed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"cc:analysis:{hashed}"


def build_recommendations_cache_key(
    content_sha256: str,
    engine: str,
    prompt_version: str = "v1",
    model: str | None = None,
    config_extra: dict[str, Any] | None = None,
) -> str:
    """Build a deterministic cache key for dataset recommendations."""
    config_str = json.dumps(config_extra or {}, sort_keys=True)
    raw = f"recs:{content_sha256}:{engine}:{prompt_version}:{model or 'default'}:{config_str}"
    hashed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"cc:recs:{hashed}"
