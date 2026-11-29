"""Smoke test script for verifying Gemini API connectivity and structured outputs.

Run directly via:
    python scripts/llm_smoke_test.py
"""

from __future__ import annotations

import sys
from app.core.config import get_settings
from app.recommendations.llm.gemini_client import GeminiClient
from app.recommendations.llm.schemas import LLMOutputPayload


def main() -> None:
    settings = get_settings()
    if not settings.GEMINI_API_KEY:
        print("[SKIP] GEMINI_API_KEY is not set. Smoke test skipped (app will use rule-based fallback).")
        sys.exit(0)

    print(f"Testing Gemini API with primary model: {settings.GEMINI_MODEL}...")

    client = GeminiClient()
    system_prompt = "You are a helpful assistant. Output must adhere strictly to the JSON schema."
    user_prompt = "Suggest 3 community engagement initiatives for a new software developer community with 100 members."

    try:
        payload, meta = client.generate_recommendations(system_prompt, user_prompt)
        print("✓ Gemini structured output call succeeded!")
        print(f"  Model used: {meta.get('model')}")
        print(f"  Latency: {meta.get('latency_ms')} ms")
        print(f"  Tokens in: {meta.get('tokens_in')}, out: {meta.get('tokens_out')}")
        print(f"  Executive summary: {payload.executive_summary[:100]}...")
        print(f"  Recommendations generated: {len(payload.recommendations)}")
    except Exception as exc:
        print(f"✗ Gemini smoke test failed: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
