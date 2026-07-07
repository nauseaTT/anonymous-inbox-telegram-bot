# Author: nauseatt
"""
Async SQLAlchemy engine + session factory.

The database layer is lazy-initialized so tests and deployments can swap DATABASE_URL
without importing stale engine instances.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from bot.config import get_settings
from bot.database.models import Base

log = logging.getLogger(__name__)

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None
_engine_url: str | None = None


def get_engine() -> AsyncEngine:
    global _engine, _sessionmaker, _engine_url

    settings = get_settings()
    if _engine is None or _engine_url != settings.database_url:
        _engine = create_async_engine(
            settings.database_url,
            echo=False,
            future=True,
            pool_pre_ping=True,
        )
        # Enforce foreign-key constraints for SQLite (off by default).
        if settings.database_url.startswith("sqlite"):
            sync_engine = _engine.sync_engine

            @event.listens_for(sync_engine, "connect")
            def _enable_sqlite_fk(dbapi_connection, _record) -> None:  # noqa: ARG001
                cur = dbapi_connection.cursor()
                cur.execute("PRAGMA foreign_keys=ON")
                cur.execute("PRAGMA journal_mode=WAL")
                cur.execute("PRAGMA synchronous=NORMAL")
                cur.close()

        _sessionmaker = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
        _engine_url = settings.database_url
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _sessionmaker
    if _sessionmaker is None:
        get_engine()
    assert _sessionmaker is not None
    return _sessionmaker


async def reset_database_connections() -> None:
    """Dispose current engine so tests or runtime config changes can rebuild it."""
    global _engine, _sessionmaker, _engine_url
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _sessionmaker = None
    _engine_url = None


# -----------------------------------------------------------------------------
# Lightweight in-place migrations
# -----------------------------------------------------------------------------
_MIGRATIONS: list[tuple[str, str]] = [
    (
        "add anon_messages.seen_notified_at",
        "ALTER TABLE anon_messages ADD COLUMN seen_notified_at DATETIME",
    ),
    (
        "create anon_messages recipient lookup index",
        "CREATE INDEX IF NOT EXISTS ix_anon_messages_recipient_lookup "
        "ON anon_messages (recipient_id, recipient_chat_message_id)",
    ),
    (
        "create sponsor_channels active index",
        "CREATE INDEX IF NOT EXISTS ix_sponsor_channels_active ON sponsor_channels (is_active)",
    ),
]


async def _apply_migrations() -> None:
    engine = get_engine()
    async with engine.begin() as conn:
        for desc, sql in _MIGRATIONS:
            try:
                await conn.execute(text(sql))
                log.info("DB migration applied: %s", desc)
            except Exception as e:
                msg = str(e).lower()
                if "duplicate" in msg or "already" in msg or "exists" in msg:
                    continue
                log.debug("Skipped migration '%s': %s", desc, e)


async def init_db() -> None:
    """Create all tables on first run, then apply pending migrations."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _apply_migrations()


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield an AsyncSession and ensure commit / rollback / cleanup."""
    async with get_sessionmaker()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
