# Author: nauseatt
from __future__ import annotations

import sys
from pathlib import Path

import pytest_asyncio

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.config import get_settings  # noqa: E402
from bot.database import init_db, reset_database_connections  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def isolated_env(monkeypatch, tmp_path):
    db_path = tmp_path / "test_anon_inbox.db"
    monkeypatch.setenv("BOT_TOKEN", "123456:TESTTOKEN")
    monkeypatch.setenv("OWNER_ID", "999999")
    monkeypatch.setenv("BOT_USERNAME", "AnonInboxBot")
    monkeypatch.setenv("PLATFORM", "telegram")
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_path}")
    monkeypatch.setenv("DEFAULT_LANG", "fa")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "12")
    monkeypatch.setenv("RATE_LIMIT_BURST", "4")
    monkeypatch.setenv("REFERRAL_REWARD", "5")
    monkeypatch.setenv("DISABLE_LINK_PREVIEWS", "true")
    monkeypatch.setenv("SHOW_CAPTION_ABOVE_MEDIA", "true")
    monkeypatch.setenv("ALLOW_PAID_BROADCAST", "false")
    monkeypatch.setenv("LOG_LEVEL", "INFO")

    get_settings.cache_clear()
    await reset_database_connections()
    await init_db()
    yield
    await reset_database_connections()
    get_settings.cache_clear()
