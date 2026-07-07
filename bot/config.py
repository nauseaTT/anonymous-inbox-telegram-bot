# Author: nauseatt
"""
Configuration loader for Anonymous Inbox.

v1.2.0 is optimized for Telegram-first deployments and modern Bot API features.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed settings loaded from environment variables / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Bot identity ---
    bot_token: str = Field(..., description="Bot token from BotFather")
    bot_username: str = Field("AnonInboxBot", description="Bot username without @")

    # Telegram-first. Kept as a field so old .env files don't break.
    platform: str = Field("telegram")

    # --- Permissions ---
    owner_id: int = Field(..., description="Super admin user ID")

    # --- Storage ---
    database_url: str = Field("sqlite+aiosqlite:///./anon_inbox.db")

    # --- Localization ---
    default_lang: str = Field("fa")

    # --- Rate limiting ---
    rate_limit_per_minute: int = Field(12, ge=1, le=180)
    rate_limit_burst: int = Field(4, ge=1, le=30)

    # --- Referral system ---
    referral_reward: int = Field(5, ge=0)

    # --- Telegram UX / performance ---
    log_level: str = Field("INFO")
    disable_link_previews: bool = Field(True)
    show_caption_above_media: bool = Field(True)
    allow_paid_broadcast: bool = Field(False)
    message_effect_id: str | None = Field(
        None,
        description="Optional Telegram private-chat message effect ID for bot-generated text messages.",
    )

    @field_validator("bot_username")
    @classmethod
    def _normalize_username(cls, value: str) -> str:
        return value.strip().lstrip("@")

    @field_validator("platform")
    @classmethod
    def _normalize_platform(cls, value: str) -> str:
        # Telegram-only v1.2.0. Accept legacy values but always normalize.
        return "telegram"

    @field_validator("default_lang")
    @classmethod
    def _normalize_lang(cls, value: str) -> str:
        return value if value in {"fa", "en"} else "fa"

    @property
    def api_base(self) -> str:
        return "https://api.telegram.org"

    @property
    def share_link_prefix(self) -> str:
        return f"https://t.me/{self.bot_username}?start="


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings accessor."""
    return Settings()  # type: ignore[call-arg]
