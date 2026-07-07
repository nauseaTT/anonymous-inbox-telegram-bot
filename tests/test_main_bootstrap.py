# Author: nauseatt
"""Bootstrap smoke test for main.py production entry point."""

from __future__ import annotations

import logging

from aiogram import Dispatcher
from aiogram.enums import ParseMode

from main import build_bot, build_dispatcher, setup_logging


async def test_setup_logging_is_idempotent():
    setup_logging("INFO")
    setup_logging("DEBUG")
    assert logging.getLogger("aiogram.event").level == logging.WARNING


async def test_build_bot_uses_html_parse_mode():
    bot = build_bot()
    try:
        assert bot.default.parse_mode == ParseMode.HTML
        assert bot.default.link_preview_is_disabled is True
    finally:
        await bot.session.close()


async def test_build_dispatcher_has_all_middlewares_and_routers():
    dp = build_dispatcher()
    assert isinstance(dp, Dispatcher)

    # ErrorGuard + UserContext + RateLimit installed as outer middlewares
    outer = dp.update.outer_middleware._middlewares  # noqa: SLF001
    names = [type(m).__name__ for m in outer]
    assert "ErrorGuardMiddleware" in names
    assert "UserContextMiddleware" in names
    assert "RateLimitMiddleware" in names

    sub_names = [r.name for r in dp.sub_routers]
    assert "root" in sub_names
