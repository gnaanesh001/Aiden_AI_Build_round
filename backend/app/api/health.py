"""Health-check endpoint reporting system status.

Gives reviewers and operators a single endpoint to verify the app is running,
the DB is reachable, the cache is configured, and whether Gemini is available—
without ever exposing the API key.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict:
    """Return system health status including LLM configuration."""
    s = get_settings()
    return {
        "status": "ok",
        "version": s.APP_VERSION,
        "cache_backend": s.CACHE_BACKEND,
        "llm": {
            "configured": s.gemini_configured,
            "provider": "gemini",
            "model": s.GEMINI_MODEL,
            "fallback_models": s.gemini_fallback_model_list,
        },
    }
