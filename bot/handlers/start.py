# Author: nauseatt
"""/start, /help, /link, /language, /cancel — public entry points."""

from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import get_settings
from bot.database import repo
from bot.database.models import User
from bot.handlers.states import AnonFlow
from bot.keyboards import (
    blocklist_kb,
    forced_join_kb,
    language_kb,
    main_menu_kb,
    settings_kb,
    share_link_kb,
)
from bot.locales.translations import t
from bot.utils import answer_with_ui, bot_text_defaults, get_unjoined_sponsors, safe_edit_text

router = Router(name="start")


@router.message(CommandStart(deep_link=True))
async def start_with_payload(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    db_user: User,
    user_lang: str,
    is_admin: bool,
    bot: Bot,
    **_: object,
) -> None:
    await state.clear()
    payload = (command.args or "").strip()

    unjoined = await get_unjoined_sponsors(bot, message.from_user.id)
    if unjoined:
        await answer_with_ui(
            message,
            t("must_join_channels", lang=user_lang),
            reply_markup=forced_join_kb(unjoined, lang=user_lang),
        )
        return

    if payload.startswith("ref_"):
        try:
            inviter_id = int(payload[4:])
            if await repo.get_user_by_tg_id(inviter_id):
                settings = get_settings()
                await repo.record_referral_atomic(
                    new_user_id=db_user.tg_id,
                    inviter_id=inviter_id,
                    reward=settings.referral_reward,
                )
        except ValueError:
            pass
        await _send_main_menu(message, db_user, user_lang, is_admin=is_admin)
        return

    target = await repo.get_user_by_share_code(payload)
    if not target:
        await answer_with_ui(message, t("invalid_link", lang=user_lang))
        await _send_main_menu(message, db_user, user_lang, is_admin=is_admin)
        return

    if target.tg_id == db_user.tg_id:
        await answer_with_ui(message, t("self_message_blocked", lang=user_lang))
        await _send_main_menu(message, db_user, user_lang, is_admin=is_admin)
        return

    if target.welcome_message:
        safe_welcome = html.escape(target.welcome_message)
        await answer_with_ui(message, f"💌 <i>{safe_welcome}</i>")

    raw_name = target.first_name or target.username or "کاربر"
    name = html.escape(raw_name)
    await answer_with_ui(message, t("send_anon_prompt", lang=user_lang, name=name))
    await state.set_state(AnonFlow.waiting_for_message)
    await state.update_data(target_tg_id=target.tg_id)


@router.message(CommandStart())
async def start_no_payload(
    message: Message,
    state: FSMContext,
    db_user: User,
    user_lang: str,
    is_admin: bool,
    bot: Bot,
    **_: object,
) -> None:
    await state.clear()

    unjoined = await get_unjoined_sponsors(bot, message.from_user.id)
    if unjoined:
        await answer_with_ui(
            message,
            t("must_join_channels", lang=user_lang),
            reply_markup=forced_join_kb(unjoined, lang=user_lang),
        )
        return

    await _send_main_menu(message, db_user, user_lang, is_admin=is_admin)


async def _send_main_menu(
    message: Message, db_user: User, user_lang: str, is_admin: bool = False
) -> None:
    raw_name = db_user.first_name or db_user.username or ""
    name = html.escape(raw_name)
    await answer_with_ui(
        message,
        t("start_welcome", lang=user_lang, name=name),
        reply_markup=main_menu_kb(lang=user_lang, is_admin=is_admin),
    )


# Referral crediting is now race-safe via repo.record_referral_atomic.


@router.message(Command("link"))
async def cmd_link(message: Message, db_user: User, user_lang: str, **_: object) -> None:
    settings = get_settings()
    link = settings.share_link_prefix + db_user.share_code
    await answer_with_ui(
        message,
        t("your_share_link", lang=user_lang, link=link),
        reply_markup=share_link_kb(
            link=link, lang=user_lang, show_rotate=True, show_blocklist=True
        ),
    )


@router.message(Command("help"))
async def cmd_help(message: Message, state: FSMContext, user_lang: str, **_: object) -> None:
    # /help should reset any in-progress flow so users aren't trapped.
    await state.clear()
    await answer_with_ui(message, t("help_text", lang=user_lang))


@router.message(Command("language"))
async def cmd_language(
    message: Message, state: FSMContext, user_lang: str, **_: object
) -> None:
    await state.clear()
    await answer_with_ui(message, t("btn_lang", lang=user_lang), reply_markup=language_kb())


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext, user_lang: str, **_: object) -> None:
    await state.clear()
    await answer_with_ui(message, t("cancel_ok", lang=user_lang))


@router.callback_query(F.data == "menu:home")
async def cb_home(
    cb: CallbackQuery, db_user: User, user_lang: str, is_admin: bool, **_: object
) -> None:
    raw_name = db_user.first_name or db_user.username or ""
    name = html.escape(raw_name)
    await safe_edit_text(
        cb,
        t("start_welcome", lang=user_lang, name=name),
        reply_markup=main_menu_kb(lang=user_lang, is_admin=is_admin),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data == "menu:link")
async def cb_link(cb: CallbackQuery, db_user: User, user_lang: str, **_: object) -> None:
    settings = get_settings()
    link = settings.share_link_prefix + db_user.share_code
    await cb.message.answer(  # type: ignore[union-attr]
        t("your_share_link", lang=user_lang, link=link),
        reply_markup=share_link_kb(
            link=link, lang=user_lang, show_rotate=True, show_blocklist=True
        ),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data == "link:rotate")
async def cb_rotate_link(
    cb: CallbackQuery, db_user: User, user_lang: str, **_: object
) -> None:
    settings = get_settings()
    new_code = await repo.regenerate_share_code(db_user.tg_id)
    if not new_code:
        await cb.answer()
        return
    new_link = settings.share_link_prefix + new_code
    await cb.message.answer(  # type: ignore[union-attr]
        t("link_rotated", lang=user_lang, link=new_link),
        reply_markup=share_link_kb(
            link=new_link, lang=user_lang, show_rotate=True, show_blocklist=True
        ),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer("♻️")


@router.callback_query(F.data == "link:blocklist")
async def cb_blocklist(
    cb: CallbackQuery, db_user: User, user_lang: str, **_: object
) -> None:
    blocks = await repo.list_blocked_by(db_user.tg_id, limit=50)
    count = await repo.count_blocked_by(db_user.tg_id)

    if not blocks:
        await cb.message.answer(t("blocklist_empty", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
        await cb.answer()
        return

    entries: list[tuple[int, str]] = []
    for row in blocks:
        user = await repo.get_user_by_tg_id(row.blocked_id)
        if user:
            raw = user.first_name or user.username or str(user.tg_id)
        else:
            raw = str(row.blocked_id)
        entries.append((row.blocked_id, html.escape(raw)[:40]))

    await cb.message.answer(  # type: ignore[union-attr]
        t("blocklist_header", lang=user_lang, count=count),
        reply_markup=blocklist_kb(entries, lang=user_lang),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("blk:unblock:"))
async def cb_unblock_user(
    cb: CallbackQuery, db_user: User, user_lang: str, **_: object
) -> None:
    try:
        blocked_id = int(cb.data.split(":")[2])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await cb.answer()
        return
    await repo.unblock_user(owner_id=db_user.tg_id, blocked_id=blocked_id)
    await cb.answer(t("user_unblocked", lang=user_lang), show_alert=True)


@router.callback_query(F.data.startswith("blk:noop:"))
async def cb_blk_noop(cb: CallbackQuery, **_: object) -> None:
    await cb.answer()


@router.callback_query(F.data == "menu:help")
async def cb_help(cb: CallbackQuery, user_lang: str, **_: object) -> None:
    await cb.message.answer(t("help_text", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.callback_query(F.data == "menu:settings")
async def cb_settings(cb: CallbackQuery, user_lang: str, **_: object) -> None:
    await safe_edit_text(
        cb,
        t("settings_menu", lang=user_lang),
        reply_markup=settings_kb(lang=user_lang),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data == "menu:lang")
async def cb_lang(cb: CallbackQuery, **_: object) -> None:
    await safe_edit_text(
        cb,
        "🌐 Language / زبان",
        reply_markup=language_kb(),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("lang:"))
async def cb_pick_lang(cb: CallbackQuery, db_user: User, is_admin: bool, **_: object) -> None:
    new_lang = cb.data.split(":", 1)[1]  # type: ignore[union-attr]
    if new_lang not in ("fa", "en"):
        await cb.answer("?")
        return
    await repo.set_user_language(db_user.tg_id, new_lang)
    raw_name = db_user.first_name or db_user.username or ""
    name = html.escape(raw_name)
    text = t("lang_changed", lang=new_lang) + "\n\n" + t(
        "start_welcome", lang=new_lang, name=name
    )
    await safe_edit_text(
        cb,
        text,
        reply_markup=main_menu_kb(lang=new_lang, is_admin=is_admin),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer("✅")


@router.callback_query(F.data == "menu:referral")
async def cb_referral(cb: CallbackQuery, db_user: User, user_lang: str, **_: object) -> None:
    settings = get_settings()
    link = settings.share_link_prefix + f"ref_{db_user.tg_id}"

    from sqlalchemy import func, select

    from bot.database.db import get_session

    async with get_session() as session:
        count = (
            await session.execute(select(func.count(User.id)).where(User.referred_by == db_user.tg_id))
        ).scalar_one()

    await cb.message.answer(  # type: ignore[union-attr]
        t(
            "referral_info",
            lang=user_lang,
            reward=settings.referral_reward,
            link=link,
            count=count,
            points=db_user.referral_points,
        ),
        reply_markup=share_link_kb(link=link, lang=user_lang),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data == "join:verify")
async def cb_verify_join(
    cb: CallbackQuery,
    db_user: User,
    user_lang: str,
    is_admin: bool,
    bot: Bot,
    **_: object,
) -> None:
    unjoined = await get_unjoined_sponsors(bot, db_user.tg_id)
    if unjoined:
        await cb.answer(t("join_not_verified", lang=user_lang), show_alert=True)
        return

    raw_name = db_user.first_name or db_user.username or ""
    name = html.escape(raw_name)
    text = t("join_verified", lang=user_lang) + "\n\n" + t(
        "start_welcome", lang=user_lang, name=name
    )
    await safe_edit_text(
        cb,
        text,
        reply_markup=main_menu_kb(lang=user_lang, is_admin=is_admin),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer("✅")
