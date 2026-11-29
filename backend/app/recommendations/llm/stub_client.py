"""No-key stub returning fallback indicator when GEMINI_API_KEY is not configured."""

from __future__ import annotations

from typing import Any

from app.recommendations.llm.base import LLMClient
from app.recommendations.llm.schemas import LLMOutputPayload


class StubClient(LLMClient):
    """Stub client used when GEMINI_API_KEY is not set."""

    def generate_recommendations(
        self,
        system_prompt: str,
        user_prompt: str,
        attempt: int = 1,
    ) -> tuple[LLMOutputPayload, dict[str, Any]]:
        raise RuntimeError("GEMINI_API_KEY is not configured.")
