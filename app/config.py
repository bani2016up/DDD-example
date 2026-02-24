"""Application settings loaded from environment / .env file."""

from __future__ import annotations
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """All configuration is loaded from env vars (or a `.env` file)."""

    tinkoff_token: str | None = None
    tinkoff_env: str = "PRODUCTION"  # PRODUCTION | SANDBOX
    tinkoff_openapi_base_url: str | None = None

    # External calls / resilience
    tinkoff_timeout_seconds: float = 15.0

    # In-memory cache for upstream market data
    market_data_cache_ttl_seconds: int = 60
    market_data_cache_maxsize: int = 256

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
