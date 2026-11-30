"""Application configuration via environment variables.

Uses pydantic-settings to load validated, typed config from .env files
and environment variables. All thresholds and tuning parameters live here
so business logic never contains magic numbers.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    APP_NAME: str = "CommunityConnect"
    APP_VERSION: str = "0.1.0"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: str = "http://localhost:5173"

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./communityconnect.db"

    # --- Gemini AI ---
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.8-flash"
    GEMINI_FALLBACK_MODELS: str = "gemini-3.5-flash-lite"
    GEMINI_TIMEOUT_SECONDS: int = 30
    GEMINI_MAX_CONCURRENT: int = 2
    GEMINI_TEMPERATURE: float = 0.2
    GEMINI_MAX_OUTPUT_TOKENS: int = 4096

    # --- Prompt ---
    PROMPT_VERSION: str = "v1"

    # --- Cache ---
    CACHE_BACKEND: str = "memory"
    CACHE_TTL_SECONDS: int = 3600
    CACHE_TRANSIENT_TTL_SECONDS: int = 60
    REDIS_URL: str | None = None

    # --- Ingestion ---
    MAX_UPLOAD_MB: int = 25
    MAX_REJECT_RATIO: float = 0.20

    # --- LLM Privacy ---
    LLM_SEND_EVENT_NAMES: bool = True

    # --- Recommendation Rule Thresholds ---
    RULE_LOW_ATTENDANCE_THRESHOLD: float = 0.55
    RULE_HIGH_NO_SHOW_THRESHOLD: float = 0.45
    RULE_NO_SHOW_SPREAD_THRESHOLD: float = 0.15
    RULE_DECLINING_TREND_THRESHOLD: float = -0.05
    RULE_HIGH_CONCENTRATION_GINI: float = 0.60
    RULE_HIGH_CONCENTRATION_TOP10: float = 0.50
    RULE_HIGH_DORMANT_THRESHOLD: float = 0.30
    RULE_HIGH_ONE_AND_DONE_THRESHOLD: float = 0.35
    RULE_WEEKDAY_SPREAD_THRESHOLD: float = 0.25
    RULE_LOW_CHAMPION_THRESHOLD: float = 0.08
    RULE_MIN_ROWS: int = 20
    RULE_MIN_WEEKS: int = 2

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def gemini_fallback_model_list(self) -> list[str]:
        """Parse comma-separated fallback model names."""
        return [m.strip() for m in self.GEMINI_FALLBACK_MODELS.split(",") if m.strip()]

    @property
    def max_upload_bytes(self) -> int:
        """Maximum upload size in bytes."""
        return self.MAX_UPLOAD_MB * 1024 * 1024

    @property
    def gemini_configured(self) -> bool:
        """Whether a Gemini API key is available."""
        return bool(self.GEMINI_API_KEY)


def get_settings() -> Settings:
    """Factory for dependency injection; enables test overrides."""
    return Settings()
