"""Abstract Base Class for Cache Backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CacheBackend(ABC):
    """Abstract interface for application caching."""

    @abstractmethod
    def get(self, key: str) -> Any | None:
        """Retrieve a cached value by key. Returns None if missing or expired."""
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        """Store a value with an optional TTL in seconds."""
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove a key from the cache."""
        pass

    @abstractmethod
    def delete_prefix(self, prefix: str) -> None:
        """Remove all keys starting with prefix."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Flush the entire cache."""
        pass
