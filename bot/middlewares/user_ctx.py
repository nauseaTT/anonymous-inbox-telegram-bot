# Author: nauseatt
"""
Resolves the current user from DB and injects (user, lang, is_admin, is_owner)
into the handler's context.
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from bot.config import get_settings
from bot.database import repo


class UserContextMiddleware(BaseMiddleware):
    """Loads / creates the user record and exposes useful flags."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        settings = get_settings()
        user, _created = await repo.get_or_create_user(
            tg_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            last_name=tg_user.last_name,
            default_lang=settings.default_lang,
        )

        # First time the owner ID is seen, mark them owner+admin.
        if user.tg_id == settings.owner_id and not user.is_owner:
            await repo.set_admin(user.tg_id, True)
            await repo.ensure_owner(user.tg_id)
            user = await repo.get_user_by_tg_id(user.tg_id)  # type: ignore[assignment]

        data["db_user"]    = user
        data["user_lang"]  = user.lang if user else settings.default_lang
        data["is_admin"]   = bool(user and (user.is_admin or user.is_owner))
        data["is_owner"]   = bool(user and user.is_owner)
        data["is_banned"]  = bool(user and user.is_banned)

        return await handler(event, data)
