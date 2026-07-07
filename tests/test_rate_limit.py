# Author: nauseatt
from __future__ import annotations

import asyncio

from aiogram.types import CallbackQuery, Chat, Message, Update, User

from bot.middlewares.rate_limit import RateLimitMiddleware


class DummyHandler:
    def __init__(self):
        self.calls = 0

    async def __call__(self, event, data):
        self.calls += 1
        return "ok"


async def test_rate_limit_blocks_after_burst():
    middleware = RateLimitMiddleware()
    middleware.limit = 100
    middleware.burst_limit = 2

    user = User(id=1, is_bot=False, first_name="Test")
    chat = Chat(id=1, type="private")
    msg = Message(message_id=1, date=0, chat=chat, from_user=user, text="hi")
    update = Update(update_id=1, message=msg)
    data = {"event_from_user": user, "user_lang": "en"}
    handler = DummyHandler()

    result1 = await middleware(handler, update, data)
    result2 = await middleware(handler, update, data)
    result3 = await middleware(handler, update, data)

    assert result1 == "ok"
    assert result2 == "ok"
    assert result3 is None
    assert handler.calls == 2


async def test_rate_limit_skips_callback_queries():
    middleware = RateLimitMiddleware()
    middleware.limit = 0
    middleware.burst_limit = 0

    user = User(id=2, is_bot=False, first_name="Tester")
    chat = Chat(id=2, type="private")
    message = Message(message_id=2, date=0, chat=chat, from_user=user, text="button")
    callback = CallbackQuery(id="1", from_user=user, chat_instance="ci", data="menu:home", message=message)
    data = {"event_from_user": user, "user_lang": "en"}
    handler = DummyHandler()

    result = await middleware(handler, callback, data)

    assert result == "ok"
    assert handler.calls == 1


async def test_rate_limit_recovers_after_wait():
    middleware = RateLimitMiddleware()
    middleware.limit = 100
    middleware.burst_limit = 1
    middleware.burst_window = 0.05

    user = User(id=3, is_bot=False, first_name="Recover")
    chat = Chat(id=3, type="private")
    msg = Message(message_id=3, date=0, chat=chat, from_user=user, text="hello")
    update = Update(update_id=3, message=msg)
    data = {"event_from_user": user, "user_lang": "en"}
    handler = DummyHandler()

    assert await middleware(handler, update, data) == "ok"
    assert await middleware(handler, update, data) is None
    await asyncio.sleep(0.06)
    assert await middleware(handler, update, data) == "ok"
    assert handler.calls == 2
