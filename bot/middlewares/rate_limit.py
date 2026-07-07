# Author: nauseatt
"""Sliding-window + burst-aware rate limiter middleware."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable, Deque, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, TelegramObject, Update

from bot.config import get_settings
from bot.locales.translations import t


class RateLimitMiddleware(BaseMiddleware):
    """Rate limiter per user with minute and burst windows."""

    def __init__(self) -> None:
        s = get_settings()
        self.limit = s.rate_limit_per_minute
        self.burst_limit = s.rate_limit_burst
        self.window = 60.0
        self.burst_window = 3.0
        self.history: Dict[int, Deque[float]] = defaultdict(deque)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        inner = getattr(event, "event", event)
        if isinstance(inner, CallbackQuery):
            return await handler(event, data)

        now = time.monotonic()
        bucket = self.history[user.id]

        while bucket and now - bucket[0] > self.window:
            bucket.popleft()

        burst_count = sum(1 for ts in bucket if now - ts <= self.burst_window)
        if len(bucket) >= self.limit or burst_count >= self.burst_limit:
            lang = data.get("user_lang", "fa")
            if isinstance(event, Update) and event.message:
                try:
                    await event.message.answer(t("rate_limited", lang=lang))
                except Exception:
                    pass
            return

        bucket.append(now)
        return await handler(event, data)
