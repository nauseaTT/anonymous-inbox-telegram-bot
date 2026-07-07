# Author: nauseatt
"""Per-user settings: custom welcome message, language, etc."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database import repo
from bot.database.models import User
from bot.handlers.states import SettingsFlow
from bot.locales.translations import t
from bot.utils import answer_with_ui

router = Router(name="settings")


@router.callback_query(F.data == "settings:welcome")
async def cb_set_welcome(cb: CallbackQuery, state: FSMContext, user_lang: str, **_: object) -> None:
    await state.set_state(SettingsFlow.waiting_for_welcome)
    await cb.message.answer(t("set_welcome_prompt", lang=user_lang), **{"link_preview_options": None})  # type: ignore[union-attr]
    await cb.answer()


@router.message(SettingsFlow.waiting_for_welcome)
async def save_welcome(
    message: Message,
    state: FSMContext,
    db_user: User,
    user_lang: str,
    **_: object,
) -> None:
    text = (message.text or "").strip()
    if text == "-":
        await repo.set_welcome_message(db_user.tg_id, None)
    elif text:
        await repo.set_welcome_message(db_user.tg_id, text[:1000])
    await state.clear()
    await answer_with_ui(message, t("welcome_saved", lang=user_lang))
