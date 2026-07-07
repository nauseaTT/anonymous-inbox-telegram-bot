# Author: nauseatt
"""Realistic Telegram simulation helpers for integration tests.

These helpers let us drive the full aiogram dispatcher (including middlewares,
routers, FSM state) without ever opening a real network connection.
"""

from __future__ import annotations

import time
from types import SimpleNamespace
from dataclasses import dataclass, field
from typing import Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramForbiddenError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.methods import TelegramMethod
from aiogram.types import (
    CallbackQuery,
    Chat,
    Message,
    Update,
    User as TgUser,
)

from bot.handlers import get_main_router
from bot.middlewares import RateLimitMiddleware, UserContextMiddleware


@dataclass
class SentMessage:
    method: str
    chat_id: int
    payload: dict[str, Any]
    message_id: int


@dataclass
class FakeChatRecord:
    chat_id: int
    blocked: bool = False  # bot blocked by user
    messages: list[SentMessage] = field(default_factory=list)


class FakeSession(BaseSession):
    """Replacement for aiohttp session that resolves Bot API calls in-memory."""

    def __init__(self, bot_id: int = 100200300, bot_username: str = "HiddenChatBot") -> None:
        super().__init__()
        self.bot_id = bot_id
        self.bot_username = bot_username
        self.chats: dict[int, FakeChatRecord] = {}
        self.sent: list[SentMessage] = []
        self._msg_counter = 1000
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.blocked_chats: set[int] = set()
        self.chat_member_statuses: dict[tuple[str, int], str] = {}
        self.chat_member_errors: dict[tuple[str, int], Exception] = {}

    def block_user_dm(self, chat_id: int) -> None:
        self.blocked_chats.add(chat_id)

    def set_chat_member_status(self, chat_id: str | int, user_id: int, status: str) -> None:
        self.chat_member_statuses[(str(chat_id), user_id)] = status

    def set_chat_member_error(self, chat_id: str | int, user_id: int, exc: Exception) -> None:
        self.chat_member_errors[(str(chat_id), user_id)] = exc

    def _record(self, method_name: str, params: dict[str, Any]) -> SentMessage:
        chat_id = int(params.get("chat_id") or 0)
        if chat_id in self.blocked_chats:
            raise TelegramForbiddenError(
                method=method_name, message="Forbidden: bot was blocked by the user"
            )
        self._msg_counter += 1
        msg_id = self._msg_counter
        sent = SentMessage(
            method=method_name,
            chat_id=chat_id,
            payload=dict(params),
            message_id=msg_id,
        )
        self.sent.append(sent)
        rec = self.chats.setdefault(chat_id, FakeChatRecord(chat_id=chat_id))
        rec.messages.append(sent)
        return sent

    def messages_to(self, chat_id: int) -> list[SentMessage]:
        return [m for m in self.sent if m.chat_id == chat_id]

    async def close(self) -> None:  # pragma: no cover - aiogram interface
        return None

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[Any],
        timeout: int | None = None,
    ) -> Any:
        params = method.model_dump(exclude_none=True, warnings=False)
        name = method.__class__.__name__
        self.calls.append((name, params))

        if name == "GetMe":
            return TgUser(
                id=self.bot_id,
                is_bot=True,
                first_name="Alex",
                username=self.bot_username,
            )

        if name == "DeleteWebhook":
            return True

        if name == "AnswerCallbackQuery":
            return True

        if name in {"EditMessageReplyMarkup", "EditMessageText"}:
            # These methods do NOT create a new message — they just edit one.
            # Don't record them as new messages or assign new IDs.
            chat_id = int(params.get("chat_id") or 0)
            if chat_id in self.blocked_chats:
                raise TelegramForbiddenError(
                    method=name, message="Forbidden: bot was blocked by the user"
                )
            return True

        if name in {"SendMessage", "CopyMessage"}:
            sent = self._record(name, params)
            if name == "CopyMessage":
                from aiogram.types import MessageId

                return MessageId(message_id=sent.message_id)

            chat_id = sent.chat_id
            return Message(
                message_id=sent.message_id,
                date=int(time.time()),
                chat=Chat(id=chat_id, type="private"),
                from_user=TgUser(
                    id=self.bot_id,
                    is_bot=True,
                    first_name="Alex",
                    username=self.bot_username,
                ),
                text=params.get("text") or params.get("caption") or "",
            )

        if name == "GetChat":
            chat_id = params.get("chat_id")
            return Chat(id=hash(chat_id) % 10_000_000, type="channel", title="Test", username="test")

        if name == "GetChatMember":
            chat_key = str(params.get("chat_id"))
            user_id = int(params.get("user_id", 0))
            err = self.chat_member_errors.get((chat_key, user_id))
            if err is not None:
                raise err
            status = self.chat_member_statuses.get((chat_key, user_id), "member")
            return SimpleNamespace(status=status)

        # default: pretend success
        return True

    async def __call__(
        self,
        bot: Bot,
        method: TelegramMethod[Any],
        timeout: int | None = None,
    ) -> Any:
        return await self.make_request(bot, method, timeout=timeout)

    async def stream_content(self, *args: Any, **kwargs: Any):  # pragma: no cover
        raise NotImplementedError


def build_test_bot() -> tuple[Bot, FakeSession]:
    # Token first segment determines bot.id via aiogram's parser.
    bot_id = 100200300
    token = f"{bot_id}:TESTTOKEN-AAAA-BBBB-CCCC-DDDD-EEEE-FFFF-GGGG"
    session = FakeSession(bot_id=bot_id)
    bot = Bot(
        token=token,
        session=session,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=True,
            show_caption_above_media=True,
        ),
    )
    return bot, session


def build_test_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(UserContextMiddleware())
    dp.update.outer_middleware(RateLimitMiddleware())
    dp.include_router(get_main_router())
    return dp


@dataclass
class FakeUser:
    tg_id: int
    username: str
    first_name: str

    def as_tg(self) -> TgUser:
        return TgUser(
            id=self.tg_id,
            is_bot=False,
            first_name=self.first_name,
            username=self.username,
        )


def make_message(
    text: str,
    user: FakeUser,
    chat_id: int | None = None,
    message_id: int = 1,
    reply_to: Message | None = None,
) -> Message:
    return Message(
        message_id=message_id,
        date=int(time.time()),
        chat=Chat(id=chat_id or user.tg_id, type="private"),
        from_user=user.as_tg(),
        text=text,
        reply_to_message=reply_to,
    )


def make_callback(
    data: str,
    user: FakeUser,
    chat_id: int | None = None,
    message: Message | None = None,
) -> CallbackQuery:
    if message is None:
        message = make_message("anchor", user, chat_id=chat_id)
    return CallbackQuery(
        id=f"cb-{user.tg_id}-{data}",
        from_user=user.as_tg(),
        chat_instance="ci",
        data=data,
        message=message,
    )


async def feed_message(dp: Dispatcher, bot: Bot, message: Message, update_id: int) -> None:
    await dp.feed_update(bot, Update(update_id=update_id, message=message))


async def feed_callback(
    dp: Dispatcher, bot: Bot, cb: CallbackQuery, update_id: int
) -> None:
    await dp.feed_update(bot, Update(update_id=update_id, callback_query=cb))
