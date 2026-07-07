# Author: nauseatt
"""Admin / owner panel. All actions live inside the bot, accessed via inline keyboards."""

from __future__ import annotations

import asyncio
import html
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import get_settings
from bot.database import repo
from bot.handlers.states import AdminFlow
from bot.keyboards import admin_panel_kb, sponsors_list_kb
from bot.locales.translations import t
from bot.utils import answer_with_ui, bot_text_defaults, safe_edit_text

router = Router(name="admin")
log = logging.getLogger(__name__)

_JOIN_CHECKABLE_BOT_STATUSES = {"creator", "administrator"}


async def _silent_deny(cb: CallbackQuery) -> None:
    try:
        await cb.answer()
    except Exception:
        pass


async def _broadcast_one(bot: Bot, source: Message, uid: int, allow_paid: bool) -> bool:
    try:
        await bot.copy_message(
            chat_id=uid,
            from_chat_id=source.chat.id,
            message_id=source.message_id,
            allow_paid_broadcast=allow_paid,
        )
        return True
    except (TelegramForbiddenError, TelegramBadRequest):
        return False
    except Exception as e:
        log.debug("Broadcast failed for %s: %s", uid, e)
        return False


@router.message(Command("admin"))
async def cmd_admin(
    message: Message, is_admin: bool, is_owner: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        return
    await answer_with_ui(
        message,
        t("admin_panel", lang=user_lang),
        reply_markup=admin_panel_kb(lang=user_lang, is_owner=is_owner),
    )


@router.message(Command("stats"))
async def cmd_stats(
    message: Message, is_admin: bool, user_lang: str, state: FSMContext, **_: object
) -> None:
    if not is_admin:
        return
    await state.clear()
    stats = await repo.get_stats()
    await answer_with_ui(message, t("stats_quick", lang=user_lang, **stats))


@router.message(Command("userinfo"))
async def cmd_userinfo(
    message: Message, is_admin: bool, user_lang: str, state: FSMContext, **_: object
) -> None:
    if not is_admin:
        return
    await state.clear()
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().lstrip("-").isdigit():
        await answer_with_ui(message, t("userinfo_usage", lang=user_lang))
        return
    tg_id = int(parts[1].strip())
    user = await repo.get_user_by_tg_id(tg_id)
    if not user:
        await answer_with_ui(message, t("user_not_found", lang=user_lang))
        return

    first = html.escape(user.first_name or "")
    last = html.escape(user.last_name or "")
    full = (first + " " + last).strip() or "—"
    username = f"@{html.escape(user.username)}" if user.username else "—"
    report = t(
        "userinfo_report",
        lang=user_lang,
        tg_id=user.tg_id,
        full_name=full,
        username=username,
        user_language=html.escape(user.lang),
        is_admin="✅" if user.is_admin else "❌",
        is_owner="👑" if user.is_owner else "❌",
        is_banned="✅" if user.is_banned else "❌",
        sent=user.messages_sent,
        received=user.messages_received,
        created_at=user.created_at.isoformat(timespec="seconds"),
        last_active=user.last_active.isoformat(timespec="seconds"),
    )
    await answer_with_ui(message, report)


@router.callback_query(F.data == "admin:home")
async def cb_admin_home(
    cb: CallbackQuery, is_admin: bool, is_owner: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    await safe_edit_text(
        cb,
        t("admin_panel", lang=user_lang),
        reply_markup=admin_panel_kb(lang=user_lang, is_owner=is_owner),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data == "admin:stats")
async def cb_stats(cb: CallbackQuery, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    stats = await repo.get_stats()
    await cb.message.answer(t("admin_stats", lang=user_lang, **stats), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.callback_query(F.data == "admin:broadcast")
async def cb_broadcast(
    cb: CallbackQuery, state: FSMContext, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_broadcast)
    await cb.message.answer(t("broadcast_prompt", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.message(AdminFlow.waiting_broadcast)
async def do_broadcast(
    message: Message,
    state: FSMContext,
    is_admin: bool,
    user_lang: str,
    bot: Bot,
    **_: object,
) -> None:
    await state.clear()
    if not is_admin:
        return

    settings = get_settings()
    user_ids = await repo.all_user_ids()
    await answer_with_ui(message, t("broadcast_sending", lang=user_lang, count=len(user_ids)))

    ok = 0
    fail = 0
    batch_size = 50 if settings.allow_paid_broadcast else 25
    delay = 0 if settings.allow_paid_broadcast else 1

    for start in range(0, len(user_ids), batch_size):
        chunk = user_ids[start : start + batch_size]
        results = await asyncio.gather(
            *[_broadcast_one(bot, message, uid, settings.allow_paid_broadcast) for uid in chunk]
        )
        ok += sum(1 for item in results if item)
        fail += sum(1 for item in results if not item)
        if delay and start + batch_size < len(user_ids):
            await asyncio.sleep(delay)

    await answer_with_ui(message, t("broadcast_done", lang=user_lang, ok=ok, fail=fail))


@router.callback_query(F.data == "admin:ban")
async def cb_ban(cb: CallbackQuery, state: FSMContext, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_ban_id)
    await cb.message.answer(t("ask_user_id", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.message(AdminFlow.waiting_ban_id)
async def ban_id_received(
    message: Message, state: FSMContext, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        await state.clear()
        return
    try:
        tg_id = int((message.text or "").strip())
    except ValueError:
        await answer_with_ui(message, "❌ Invalid ID")
        await state.clear()
        return
    if not await repo.get_user_by_tg_id(tg_id):
        await answer_with_ui(message, t("user_not_found", lang=user_lang))
        await state.clear()
        return
    await state.update_data(target_id=tg_id)
    await state.set_state(AdminFlow.waiting_ban_reason)
    await answer_with_ui(message, t("ask_ban_reason", lang=user_lang))


@router.message(AdminFlow.waiting_ban_reason)
async def ban_reason_received(
    message: Message, state: FSMContext, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        await state.clear()
        return
    data = await state.get_data()
    tg_id: int = data["target_id"]
    reason = (message.text or "").strip()
    if reason == "-":
        reason = None
    else:
        reason = html.escape(reason)[:255]
    await repo.ban_user(tg_id, reason)
    await state.clear()
    await answer_with_ui(message, t("user_banned", lang=user_lang, tg_id=tg_id))


@router.callback_query(F.data == "admin:unban")
async def cb_unban(cb: CallbackQuery, state: FSMContext, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_unban_id)
    await cb.message.answer(t("ask_user_id", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.message(AdminFlow.waiting_unban_id)
async def unban_received(
    message: Message, state: FSMContext, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        await state.clear()
        return
    try:
        tg_id = int((message.text or "").strip())
    except ValueError:
        await answer_with_ui(message, "❌ Invalid ID")
        await state.clear()
        return
    await repo.unban_user(tg_id)
    await state.clear()
    await answer_with_ui(message, t("user_unbanned", lang=user_lang, tg_id=tg_id))


@router.callback_query(F.data == "admin:addadmin")
async def cb_addadmin(
    cb: CallbackQuery, state: FSMContext, is_owner: bool, user_lang: str, **_: object
) -> None:
    if not is_owner:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_addadmin_id)
    await cb.message.answer(t("ask_user_id", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.message(AdminFlow.waiting_addadmin_id)
async def addadmin_received(
    message: Message, state: FSMContext, is_owner: bool, user_lang: str, **_: object
) -> None:
    if not is_owner:
        await state.clear()
        return
    try:
        tg_id = int((message.text or "").strip())
    except ValueError:
        await answer_with_ui(message, "❌ Invalid ID")
        await state.clear()
        return
    if not await repo.get_user_by_tg_id(tg_id):
        await answer_with_ui(message, t("user_not_found", lang=user_lang))
        await state.clear()
        return
    await repo.set_admin(tg_id, True)
    await state.clear()
    await answer_with_ui(message, t("admin_added", lang=user_lang, tg_id=tg_id))


@router.callback_query(F.data == "admin:deladmin")
async def cb_deladmin(cb: CallbackQuery, state: FSMContext, is_owner: bool, user_lang: str, **_: object) -> None:
    if not is_owner:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_deladmin_id)
    await cb.message.answer(t("ask_user_id", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.message(AdminFlow.waiting_deladmin_id)
async def deladmin_received(
    message: Message, state: FSMContext, is_owner: bool, user_lang: str, **_: object
) -> None:
    if not is_owner:
        await state.clear()
        return
    try:
        tg_id = int((message.text or "").strip())
    except ValueError:
        await answer_with_ui(message, "❌ Invalid ID")
        await state.clear()
        return
    user = await repo.get_user_by_tg_id(tg_id)
    if not user:
        await answer_with_ui(message, t("user_not_found", lang=user_lang))
        await state.clear()
        return
    if user.is_owner:
        await answer_with_ui(message, "👑 Cannot demote the owner.")
        await state.clear()
        return
    await repo.set_admin(tg_id, False)
    await state.clear()
    await answer_with_ui(message, t("admin_removed", lang=user_lang, tg_id=tg_id))


@router.callback_query(F.data == "admin:sponsors")
async def cb_sponsors(cb: CallbackQuery, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    sponsors = list(await repo.list_sponsors())
    await safe_edit_text(
        cb,
        t("sponsors_menu", lang=user_lang),
        reply_markup=sponsors_list_kb(sponsors, lang=user_lang),
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.callback_query(F.data == "sp:add")
async def cb_sponsor_add(cb: CallbackQuery, state: FSMContext, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_sponsor_id)
    await cb.message.answer(t("add_sponsor_prompt", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


def _normalize_sponsor_identifier(identifier: str) -> str:
    identifier = identifier.strip()
    if identifier.startswith("@") or identifier.lstrip("-").isdigit():
        return identifier
    return f"@{identifier.lstrip('@')}"


async def _resolve_sponsor_payload(bot: Bot, identifier: str) -> tuple[str, str, str]:
    normalized = _normalize_sponsor_identifier(identifier)
    chat = await bot.get_chat(normalized)
    me = await bot.get_me()
    bot_member = await bot.get_chat_member(chat.id, me.id)
    if getattr(bot_member, "status", None) not in _JOIN_CHECKABLE_BOT_STATUSES:
        raise PermissionError("bot_not_admin")

    public_username = getattr(chat, "username", None)
    invite_link = getattr(chat, "invite_link", None)
    title = chat.title or public_username or str(chat.id)
    join_link = f"https://t.me/{public_username}" if public_username else invite_link
    if not join_link:
        raise ValueError("missing_join_link")

    chat_identifier = f"@{public_username}" if public_username else str(chat.id)
    return chat_identifier, title, join_link


@router.message(AdminFlow.waiting_sponsor_id)
async def sponsor_add_received(
    message: Message, state: FSMContext, is_admin: bool, user_lang: str, bot: Bot, **_: object
) -> None:
    if not is_admin:
        await state.clear()
        return
    ident = (message.text or "").strip()
    await state.clear()
    if not ident:
        return

    try:
        resolved_identifier, title, invite = await _resolve_sponsor_payload(bot, ident)
    except PermissionError:
        await answer_with_ui(message, t("sponsor_bot_not_admin", lang=user_lang))
        return
    except ValueError:
        await answer_with_ui(message, t("sponsor_missing_join_link", lang=user_lang))
        return
    except (TelegramBadRequest, TelegramForbiddenError):
        await answer_with_ui(message, t("sponsor_invalid", lang=user_lang))
        return
    except Exception:
        log.exception("Failed to validate sponsor target: %s", ident)
        await answer_with_ui(message, t("sponsor_invalid", lang=user_lang))
        return

    existing = next(
        (sp for sp in await repo.list_sponsors() if sp.chat_identifier == resolved_identifier),
        None,
    )
    if existing:
        if not existing.is_active:
            await repo.toggle_sponsor(existing.id, True)
        await answer_with_ui(message, t("sponsor_exists", lang=user_lang))
        return

    await repo.add_sponsor(chat_identifier=resolved_identifier, title=title, invite_link=invite)
    await answer_with_ui(message, t("sponsor_added", lang=user_lang))


@router.callback_query(F.data.startswith("sp:toggle:"))
async def cb_sponsor_toggle(cb: CallbackQuery, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    try:
        sp_id = int(cb.data.split(":")[2])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        return await _silent_deny(cb)
    sponsors = list(await repo.list_sponsors())
    sp = next((s for s in sponsors if s.id == sp_id), None)
    if not sp:
        return await cb.answer("404", show_alert=True)
    await repo.toggle_sponsor(sp_id, not sp.is_active)
    sponsors = list(await repo.list_sponsors())
    await cb.message.edit_reply_markup(reply_markup=sponsors_list_kb(sponsors, lang=user_lang))  # type: ignore[union-attr]
    await cb.answer("✅")


@router.callback_query(F.data.startswith("sp:del:"))
async def cb_sponsor_del(cb: CallbackQuery, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    try:
        sp_id = int(cb.data.split(":")[2])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        return await _silent_deny(cb)
    await repo.remove_sponsor(sp_id)
    sponsors = list(await repo.list_sponsors())
    await cb.message.edit_reply_markup(reply_markup=sponsors_list_kb(sponsors, lang=user_lang))  # type: ignore[union-attr]
    await cb.answer(t("sponsor_removed", lang=user_lang), show_alert=True)


@router.callback_query(F.data == "admin:promo")
async def cb_promo(cb: CallbackQuery, state: FSMContext, is_admin: bool, user_lang: str, **_: object) -> None:
    if not is_admin:
        return await _silent_deny(cb)
    await state.set_state(AdminFlow.waiting_promo_text)
    await cb.message.answer(t("set_promo_text_prompt", lang=user_lang), **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()


@router.message(AdminFlow.waiting_promo_text)
async def promo_text_received(
    message: Message, state: FSMContext, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        await state.clear()
        return

    text = (message.text or "").strip()
    if text == "-":
        await repo.clear_promo()
        await state.clear()
        await answer_with_ui(message, t("promo_cleared", lang=user_lang))
        return

    if not text:
        return

    text = text[:64]
    await state.update_data(promo_text=text)
    await state.set_state(AdminFlow.waiting_promo_url)
    await answer_with_ui(message, t("set_promo_url_prompt", lang=user_lang))


@router.message(AdminFlow.waiting_promo_url)
async def promo_url_received(
    message: Message, state: FSMContext, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        await state.clear()
        return

    url = (message.text or "").strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        await answer_with_ui(message, t("promo_invalid_url", lang=user_lang))
        return

    data = await state.get_data()
    text = data.get("promo_text")
    await state.clear()
    if not text:
        return

    await repo.set_promo(text=text, url=url)
    await answer_with_ui(message, t("promo_saved", lang=user_lang))
