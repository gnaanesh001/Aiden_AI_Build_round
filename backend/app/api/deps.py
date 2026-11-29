"""FastAPI dependency injection providers.

Centralizes dependency creation so routers stay thin and testable.
Dependencies are added as milestones land (DB session, cache, LLM client).
"""

from __future__ import annotations
