# Author: nauseatt
"""Telegram UX helpers used across handlers and keyboards."""

from __future__ import annotations

from typing import Any

from aiogram.client.default import Default
from aiogram.enums import ButtonStyle
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, LinkPreviewOptions, Message

from bot.config import get_settings


def button_style(name: str) -> ButtonStyle | None:
    settings = get_settings()
    if settings.platform != "telegram":
        return None
    mapping = {
        "primary": ButtonStyle.PRIMARY,
        "success": ButtonStyle.SUCCESS,
        "danger": ButtonStyle.DANGER,
    }
    return mapping.get(name)


def clean_link_preview() -> LinkPreviewOptions | None:
    settings = get_settings()
    if not settings.disable_link_previews:
        return None
    return LinkPreviewOptions(is_disabled=True)


def private_effect_kwargs(chat_id: int | None) -> dict[str, str]:
    settings = get_settings()
    if chat_id is None or chat_id <= 0 or not settings.message_effect_id:
        return {}
    return {"message_effect_id": settings.message_effect_id}


def bot_text_defaults(chat_id: int | None = None) -> dict[str, Any]:
    defaults: dict[str, Any] = {}
    preview = clean_link_preview()
    if preview is not None:
        defaults["link_preview_options"] = preview
    defaults.update(private_effect_kwargs(chat_id))
    return defaults


async def safe_edit_text(
    cb: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    **kwargs: Any,
) -> None:
    """Edit callback message when possible, otherwise send a fresh message."""
    message = cb.message
    if message is None:
        await cb.answer()
        return
    try:
        await message.edit_text(text, reply_markup=reply_markup, **kwargs)
    except Exception:
        await message.answer(text, reply_markup=reply_markup, **kwargs)


async def answer_with_ui(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    **kwargs: Any,
) -> Message:
    merged = {**bot_text_defaults(message.chat.id), **kwargs}
    return await message.answer(text, reply_markup=reply_markup, **merged)


def plain_text_mode() -> dict[str, Any]:
    return {"parse_mode": None, "link_preview_options": Default("link_preview")}
