# ADR-004: In-Memory TTL+LRU vs Redis for Caching

## Status
Accepted

## Context
Repeated identical requests to `/analysis` and `/recommendations` should be served from cache and return significantly faster than cold computation (Requirement 5). We need a caching backend strategy.

## Decision
Use an **in-memory thread-safe TTL + LRU cache with per-key single-flight locking** as default, abstracted behind a `CacheBackend` interface.

## Rationale
- **Zero Infrastructure**: Reviewers do not need to install or run a Redis instance to verify caching.
- **Microsecond Latency**: In-memory retrieval takes `< 1 ms`, delivering a measurable $> 10\times$ speedup over database queries or LLM calls.
- **Dog-Piling / Thundering Herd Prevention**: The single-flight mutex per key ensures concurrent identical requests only compute the statistics or LLM prompt once.
- **Swappable**: The `CacheBackend` ABC allows straightforward swapping to a distributed Redis backend for multi-worker container deployments.

## Trade-offs
- Process isolation: Cache is lost on process restart and not shared across separate OS processes. For a single-user community engagement desktop/container platform, this is optimal.
