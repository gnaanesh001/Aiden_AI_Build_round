"""Unit tests for the thread-safe InMemoryTTLLRUCache and key builder."""

from __future__ import annotations

import time

from app.cache.keys import build_analysis_cache_key
from app.cache.memory import InMemoryTTLLRUCache


def test_cache_set_and_get() -> None:
    """Basic set and get operations."""
    cache = InMemoryTTLLRUCache(max_size=10)
    cache.set("key1", {"data": 123})
    assert cache.get("key1") == {"data": 123}
    assert cache.get("nonexistent") is None


def test_cache_ttl_expiration() -> None:
    """Expired keys return None."""
    cache = InMemoryTTLLRUCache(max_size=10)
    cache.set("short_lived", "value", ttl_seconds=1)
    assert cache.get("short_lived") == "value"
    # Sleep slightly over TTL
    time.sleep(1.05)
    assert cache.get("short_lived") is None


def test_cache_lru_eviction() -> None:
    """When max_size is exceeded, least recently used item is evicted."""
    cache = InMemoryTTLLRUCache(max_size=3)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)

    # Access 'a' so 'b' becomes least recently used
    assert cache.get("a") == 1

    # Add 'd' -> 'b' should be evicted
    cache.set("d", 4)
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3
    assert cache.get("d") == 4


def test_cache_delete_and_clear() -> None:
    """Delete and clear remove cached items."""
    cache = InMemoryTTLLRUCache(max_size=10)
    cache.set("x", 1)
    cache.set("y", 2)
    cache.delete("x")
    assert cache.get("x") is None
    assert cache.get("y") == 2

    cache.clear()
    assert cache.get("y") is None


def test_single_flight_lock_concurrency() -> None:
    """Single flight locks coalesce concurrent execution for the same key."""
    cache = InMemoryTTLLRUCache(max_size=10)
    lock1 = cache.get_flight_lock("same_key")
    lock2 = cache.get_flight_lock("same_key")
    assert lock1 is lock2


def test_key_builder_deterministic() -> None:
    """Key builder produces deterministic, collision-resistant keys."""
    k1 = build_analysis_cache_key("sha_abc123", "1.0.0")
    k2 = build_analysis_cache_key("sha_abc123", "1.0.0")
    k3 = build_analysis_cache_key("sha_diff", "1.0.0")

    assert k1 == k2
    assert k1 != k3
    assert k1.startswith("cc:analysis:")
