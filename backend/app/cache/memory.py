"""Thread-safe In-Memory TTL + LRU Cache implementation with Single-Flight locking.

Features:
- OrderedDict-based LRU eviction when capacity is reached.
- Monotonic clock TTL expiration.
- Single-flight lock per key to prevent dog-piling / cache stampedes on concurrent calls.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Any

from app.cache.base import CacheBackend


class CacheEntry:
    """A single cache value with expiration timestamp."""

    def __init__(self, value: Any, expires_at: float | None = None) -> None:
        self.value = value
        self.expires_at = expires_at

    def is_expired(self, now: float) -> bool:
        if self.expires_at is None:
            return False
        return now >= self.expires_at


class InMemoryTTLLRUCache(CacheBackend):
    """Thread-safe in-memory cache supporting TTL, LRU eviction, and single-flight locking."""

    def __init__(self, max_size: int = 1000) -> None:
        self.max_size = max_size
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.Lock()
        self._flight_locks: dict[str, threading.Lock] = {}
        self._flight_registry_lock = threading.Lock()

    def get_flight_lock(self, key: str) -> threading.Lock:
        """Obtain a single-flight mutex for a given key to coalesce concurrent compute."""
        with self._flight_registry_lock:
            if key not in self._flight_locks:
                self._flight_locks[key] = threading.Lock()
            return self._flight_locks[key]

    def get(self, key: str) -> Any | None:
        """Get an entry, evicting if expired. Moves accessed key to end of LRU."""
        now = time.monotonic()
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            if entry.is_expired(now):
                del self._cache[key]
                return None
            # Move to MRU position
            self._cache.move_to_end(key)
            return entry.value

    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        """Set a key with optional TTL, evicting oldest item if max_size is exceeded."""
        now = time.monotonic()
        expires_at = now + ttl_seconds if ttl_seconds is not None and ttl_seconds > 0 else None
        entry = CacheEntry(value=value, expires_at=expires_at)

        with self._lock:
            if key in self._cache:
                del self._cache[key]
            elif len(self._cache) >= self.max_size:
                # Evict least recently used (first item)
                self._cache.popitem(last=False)
            self._cache[key] = entry

    def delete(self, key: str) -> None:
        with self._lock:
            self._cache.pop(key, None)

    def delete_prefix(self, prefix: str) -> None:
        with self._lock:
            matching = [k for k in self._cache if k.startswith(prefix)]
            for k in matching:
                del self._cache[k]

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()


_default_cache: CacheBackend | None = None


def get_cache() -> CacheBackend:
    """Singleton cache instance."""
    global _default_cache
    if _default_cache is None:
        _default_cache = InMemoryTTLLRUCache(max_size=2000)
    return _default_cache
