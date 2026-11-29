"""Cache module init and factory helper."""

from __future__ import annotations

from app.cache.base import CacheBackend
from app.cache.keys import build_analysis_cache_key, build_recommendations_cache_key
from app.cache.memory import InMemoryTTLLRUCache, get_cache

__all__ = [
    "CacheBackend",
    "InMemoryTTLLRUCache",
    "build_analysis_cache_key",
    "build_recommendations_cache_key",
    "get_cache",
]
