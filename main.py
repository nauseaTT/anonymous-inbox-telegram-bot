# Author: nauseatt
"""Anonymous Inbox — Telegram-first production entry point.

Features in this entry point:
- Lazy DB initialization + safe migrations
- Owner promotion on startup
- Bot command menu (`setMyCommands`) per language and admin scope
- Graceful shutdown on SIGINT / SIGTERM
- Owner notifications on online / offline events
- Error-guard middleware so the dispatcher never dies on a single bad update
"""

from __future__ import annotations

import asyncio
import logging
import signal
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot import __version__
from bot.config import get_settings
from bot.database import init_db, repo
from bot.handlers import get_main_router
from bot.middlewares import (
    ErrorGuardMiddleware,
    RateLimitMiddleware,
    UserContextMiddleware,
)
from bot.utils import (
    install_bot_commands,
    notify_owner_shutdown,
    notify_owner_startup,
)


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s :: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,
    )
    # Tame noisy third-party loggers in production.
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("aiohttp").setLevel(logging.WARNING)


def build_bot() -> Bot:
    settings = get_settings()
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=settings.disable_link_previews,
            show_caption_above_media=settings.show_caption_above_media,
        ),
    )


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    # Order matters: error guard wraps everything else, so it must be outermost.
    dp.update.outer_middleware(ErrorGuardMiddleware())
    dp.update.outer_middleware(UserContextMiddleware())
    dp.update.outer_middleware(RateLimitMiddleware())
    dp.include_router(get_main_router())
    return dp


async def _run() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    log = logging.getLogger("hidden-chat")
    log.info("Booting Anonymous Inbox v%s (platform=%s)", __version__, settings.platform)

    await init_db()
    await repo.ensure_owner(settings.owner_id)

    bot = build_bot()
    dp = build_dispatcher()

    await bot.delete_webhook(drop_pending_updates=True)

    me = await bot.get_me()
    log.info("Logged in as @%s (id=%s)", me.username, me.id)
    log.info("Owner ID: %s", settings.owner_id)

    admins = await repo.list_admins()
    admin_ids = [a.tg_id for a in admins]
    await install_bot_commands(bot, admin_ids=admin_ids)
    await notify_owner_startup(bot, settings.owner_id, __version__)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    def _request_stop(_sig: int | None = None) -> None:
        log.warning("Shutdown signal received")
        stop_event.set()

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                loop.add_signal_handler(sig, _request_stop, sig)
            except NotImplementedError:
                # Windows / restricted env — fall back to KeyboardInterrupt.
                pass

    polling_task = asyncio.create_task(
        dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types()),
        name="dispatcher_polling",
    )

    try:
        await stop_event.wait()
    finally:
        log.info("Stopping dispatcher…")
        await dp.stop_polling()
        try:
            await asyncio.wait_for(polling_task, timeout=10)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            polling_task.cancel()
        await notify_owner_shutdown(bot, settings.owner_id)
        await bot.session.close()
        log.info("👋 Anonymous Inbox is offline. Bye!")


def main() -> None:
    try:
        asyncio.run(_run())
    except (KeyboardInterrupt, SystemExit):
        # Already handled in _run via stop_event, but be safe.
        pass


if __name__ == "__main__":
    main()
