# Author: nauseatt
"""Lifecycle helpers: setMyCommands, graceful shutdown, owner notifications."""

from __future__ import annotations

import logging
from typing import Iterable

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
)

log = logging.getLogger(__name__)


_PUBLIC_COMMANDS_FA = [
    ("start", "🚀 شروع کار با ربات"),
    ("link", "🔗 لینک ناشناس من"),
    ("language", "🌐 تغییر زبان"),
    ("help", "❓ راهنما"),
    ("cancel", "❌ لغو عملیات فعلی"),
]

_PUBLIC_COMMANDS_EN = [
    ("start", "🚀 Start the bot"),
    ("link", "🔗 My anonymous link"),
    ("language", "🌐 Change language"),
    ("help", "❓ Help"),
    ("cancel", "❌ Cancel current action"),
]

_ADMIN_COMMANDS_FA = _PUBLIC_COMMANDS_FA + [
    ("admin", "👑 پنل ادمین"),
    ("stats", "📊 آمار سریع"),
    ("userinfo", "🔍 جستجوی کاربر بر اساس آیدی"),
]
_ADMIN_COMMANDS_EN = _PUBLIC_COMMANDS_EN + [
    ("admin", "👑 Admin panel"),
    ("stats", "📊 Quick stats"),
    ("userinfo", "🔍 Look up a user by ID"),
]


def _to_bot_commands(pairs: Iterable[tuple[str, str]]) -> list[BotCommand]:
    return [BotCommand(command=cmd, description=desc) for cmd, desc in pairs]


async def install_bot_commands(bot: Bot, admin_ids: Iterable[int]) -> None:
    """Publish the in-app command menu (the slash-popup) for users + admins."""
    try:
        # Persian = default for all private chats.
        await bot.set_my_commands(
            commands=_to_bot_commands(_PUBLIC_COMMANDS_FA),
            scope=BotCommandScopeAllPrivateChats(),
            language_code="fa",
        )
        await bot.set_my_commands(
            commands=_to_bot_commands(_PUBLIC_COMMANDS_EN),
            scope=BotCommandScopeAllPrivateChats(),
            language_code="en",
        )

        for admin_id in admin_ids:
            try:
                await bot.set_my_commands(
                    commands=_to_bot_commands(_ADMIN_COMMANDS_FA),
                    scope=BotCommandScopeChat(chat_id=admin_id),
                    language_code="fa",
                )
                await bot.set_my_commands(
                    commands=_to_bot_commands(_ADMIN_COMMANDS_EN),
                    scope=BotCommandScopeChat(chat_id=admin_id),
                    language_code="en",
                )
            except (TelegramBadRequest, TelegramForbiddenError) as e:
                log.warning("Could not publish admin commands to %s: %s", admin_id, e)
    except Exception:
        log.exception("install_bot_commands failed")


async def notify_owner_startup(bot: Bot, owner_id: int, version: str) -> None:
    try:
        await bot.send_message(
            chat_id=owner_id,
            text=(
                f"🟢 <b>Anonymous Inbox is online</b>\n"
                f"Version: <code>{version}</code>\n"
                f"Telegram-first, production mode."
            ),
        )
    except (TelegramBadRequest, TelegramForbiddenError) as e:
        log.info("Owner startup notification skipped: %s", e)
    except Exception:
        log.exception("notify_owner_startup failed")


async def notify_owner_shutdown(bot: Bot, owner_id: int) -> None:
    try:
        await bot.send_message(chat_id=owner_id, text="🔴 <b>Anonymous Inbox is going offline…</b>")
    except Exception:
        # Shutdown path — don't crash here.
        pass
