"""Official Google GenAI SDK Client implementation for Gemini.

Features:
- Uses `google-genai` >= 3.6 SDK (`from google import genai`).
- Enforces strict Pydantic JSON schema generation via `response_schema`.
- Model fallback chain support (e.g. gemini-3.8-flash -> gemini-3.5-flash-lite).
- Exponential backoff retries on rate limits (429) or transient 5xx errors via tenacity.
- Reports tokens, latency, and exact model used.
"""

from __future__ import annotations

import json
import time
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.recommendations.llm.base import LLMClient
from app.recommendations.llm.schemas import LLMOutputPayload
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential

logger = get_logger("gemini_client")


class GeminiClient(LLMClient):
    """Client for generating recommendations via Google Gemini Developer API."""

    def __init__(self, api_key: str | None = None) -> None:
        self.settings = get_settings()
        key = api_key or self.settings.GEMINI_API_KEY
        if not key:
            raise ValueError("GEMINI_API_KEY is required to initialize GeminiClient.")
        self.client = genai.Client(api_key=key)

    def _call_model(
        self,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
    ) -> tuple[LLMOutputPayload, dict[str, Any]]:
        """Execute structured generation with a specified model."""
        start_time = time.perf_counter()

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
            response_schema=LLMOutputPayload,
            temperature=self.settings.GEMINI_TEMPERATURE,
            max_output_tokens=self.settings.GEMINI_MAX_OUTPUT_TOKENS,
        )

        response = self.client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=config,
        )

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        raw_text = response.text or "{}"
        parsed_data = json.loads(raw_text)
        payload = LLMOutputPayload.model_validate(parsed_data)

        # Token usage if available from SDK response metadata
        usage = getattr(response, "usage_metadata", None)
        tokens_in = getattr(usage, "prompt_token_count", None) if usage else None
        tokens_out = getattr(usage, "candidates_token_count", None) if usage else None

        meta = {
            "model": model_name,
            "latency_ms": latency_ms,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
        }
        return payload, meta

    def generate_recommendations(
        self,
        system_prompt: str,
        user_prompt: str,
        attempt: int = 1,
    ) -> tuple[LLMOutputPayload, dict[str, Any]]:
        """Generate structured recommendations with model fallback chain and retries."""
        models_to_try = [self.settings.GEMINI_MODEL] + self.settings.gemini_fallback_model_list
        last_error: Exception | None = None

        for model_name in models_to_try:
            try:
                logger.info("Calling Gemini model: %s (attempt %d)", model_name, attempt)
                payload, meta = self._call_model_with_retry(model_name, system_prompt, user_prompt)
                meta["attempts"] = attempt
                return payload, meta
            except Exception as exc:
                last_error = exc
                err_str = str(exc).lower()
                logger.warning("Gemini model %s failed: %s", model_name, exc)
                # If model not found or deprecated, try next in chain
                if "not found" in err_str or "deprecated" in err_str or "404" in err_str:
                    continue
                # For rate limits or other fatal errors, stop early if chain doesn't help
                raise exc

        raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1.0, min=2.0, max=10.0),
        reraise=True,
    )
    def _call_model_with_retry(
        self,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
    ) -> tuple[LLMOutputPayload, dict[str, Any]]:
        """Wrap _call_model with tenacity retry for 429/transient network errors."""
        return self._call_model(model_name, system_prompt, user_prompt)
