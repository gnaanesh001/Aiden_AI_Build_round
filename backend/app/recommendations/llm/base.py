"""Abstract Base Class for LLM Clients."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.recommendations.llm.schemas import LLMOutputPayload


class LLMClient(ABC):
    """Provider-agnostic interface for generating structured recommendations."""

    @abstractmethod
    def generate_recommendations(
        self,
        system_prompt: str,
        user_prompt: str,
        attempt: int = 1,
    ) -> tuple[LLMOutputPayload, dict[str, Any]]:
        """Generate structured recommendations.

        Returns:
            tuple[LLMOutputPayload, metadata_dict]
        """
        pass
