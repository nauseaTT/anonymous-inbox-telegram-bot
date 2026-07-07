# Author: nauseatt
"""Core feature: routing anonymous messages between users."""

from __future__ import annotations

import html
import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.database import repo
from bot.database.models import User
from bot.handlers.states import AnonFlow
from bot.keyboards import anon_message_actions_kb
from bot.locales.translations import t
from bot.utils import answer_with_ui, bot_text_defaults

router = Router(name="anon")
log = logging.getLogger(__name__)


async def _deliver_anon_message(
    bot: Bot,
    source_message: Message,
    sender_id: int,
    recipient_id: int,
    user_lang: str,
    reply_to_db_id: int | None = None,
) -> bool:
    if await repo.is_blocked(recipient_id, sender_id):
        return False

    recipient = await repo.get_user_by_tg_id(recipient_id)
    if not recipient or recipient.is_banned:
        return False
    r_lang = recipient.lang
    is_admin_recipient = bool(recipient.is_admin or recipient.is_owner)

    header_key = "you_got_reply" if reply_to_db_id else "you_got_message"
    header_text = t(header_key, lang=r_lang)
    if recipient.is_owner:
        header_text += t("owner_badge_appended", lang=r_lang)

    try:
        await bot.send_message(chat_id=recipient_id, text=header_text, **bot_text_defaults(recipient_id))
    except (TelegramForbiddenError, TelegramBadRequest):
        return False

    try:
        copied = await bot.copy_message(
            chat_id=recipient_id,
            from_chat_id=source_message.chat.id,
            message_id=source_message.message_id,
        )
    except (TelegramForbiddenError, TelegramBadRequest) as e:
        log.warning("copy_message failed: %s", e)
        return False

    msg = await repo.save_anon_message(
        sender_id=sender_id,
        recipient_id=recipient_id,
        recipient_chat_message_id=copied.message_id,
        reply_to_id=reply_to_db_id,
    )

    promo_text, promo_url = await repo.get_promo()

    try:
        await bot.edit_message_reply_markup(
            chat_id=recipient_id,
            message_id=copied.message_id,
            reply_markup=anon_message_actions_kb(
                message_db_id=msg.id,
                sender_id=sender_id,
                lang=r_lang,
                is_admin_recipient=is_admin_recipient,
                promo_text=promo_text,
                promo_url=promo_url,
            ),
        )
    except TelegramBadRequest:
        pass

    return True


@router.message(AnonFlow.waiting_for_message)
async def composing_anon_message(
    message: Message,
    state: FSMContext,
    db_user: User,
    user_lang: str,
    is_banned: bool,
    bot: Bot,
    **_: object,
) -> None:
    if is_banned:
        reason = f"\n📝 {html.escape(db_user.ban_reason)}" if db_user.ban_reason else ""
        await answer_with_ui(message, t("you_are_banned", lang=user_lang, reason=reason))
        return

    data = await state.get_data()
    target_id: int | None = data.get("target_tg_id")
    if not target_id:
        await state.clear()
        await answer_with_ui(message, t("invalid_link", lang=user_lang))
        return

    ok = await _deliver_anon_message(
        bot=bot,
        source_message=message,
        sender_id=db_user.tg_id,
        recipient_id=target_id,
        user_lang=user_lang,
    )
    if ok:
        await answer_with_ui(message, t("message_sent", lang=user_lang))
    else:
        await answer_with_ui(message, t("blocked_by_recipient", lang=user_lang))


@router.message(F.reply_to_message)
async def native_reply_router(
    message: Message,
    db_user: User,
    user_lang: str,
    is_banned: bool,
    bot: Bot,
    **_: object,
) -> None:
    if is_banned or not message.reply_to_message:
        return

    orig = await repo.get_message_by_recipient_msg_id(
        recipient_id=db_user.tg_id,
        recipient_chat_message_id=message.reply_to_message.message_id,
    )
    if not orig:
        return

    ok = await _deliver_anon_message(
        bot=bot,
        source_message=message,
        sender_id=db_user.tg_id,
        recipient_id=orig.sender_id,
        user_lang=user_lang,
        reply_to_db_id=orig.id,
    )
    if ok:
        await answer_with_ui(message, t("reply_sent_to_sender", lang=user_lang))
    else:
        await answer_with_ui(message, t("blocked_by_recipient", lang=user_lang))


@router.callback_query(F.data.startswith("reply:"))
async def cb_reply_button(
    cb: CallbackQuery, state: FSMContext, user_lang: str, **_: object
) -> None:
    try:
        db_id = int(cb.data.split(":", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await cb.answer()
        return
    await state.set_state(AnonFlow.waiting_for_reply)
    await state.update_data(reply_to_db_id=db_id)
    await cb.message.answer(  # type: ignore[union-attr]
        "💬 پاسخت رو بنویس و بفرست…" if user_lang == "fa" else "💬 Type and send your reply…",
        **bot_text_defaults(cb.from_user.id),
    )
    await cb.answer()


@router.message(AnonFlow.waiting_for_reply)
async def reply_payload(
    message: Message,
    state: FSMContext,
    db_user: User,
    user_lang: str,
    bot: Bot,
    **_: object,
) -> None:
    data = await state.get_data()
    db_id: int | None = data.get("reply_to_db_id")
    await state.clear()
    if not db_id:
        return

    anon = await repo.get_anon_message(db_id)
    if not anon:
        return

    ok = await _deliver_anon_message(
        bot=bot,
        source_message=message,
        sender_id=db_user.tg_id,
        recipient_id=anon.sender_id,
        user_lang=user_lang,
        reply_to_db_id=db_id,
    )
    if ok:
        await answer_with_ui(message, t("reply_sent_to_sender", lang=user_lang))
    else:
        await answer_with_ui(message, t("blocked_by_recipient", lang=user_lang))


@router.callback_query(F.data.startswith("block:"))
async def cb_block(cb: CallbackQuery, db_user: User, user_lang: str, **_: object) -> None:
    try:
        sender_id = int(cb.data.split(":", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await cb.answer()
        return
    ok = await repo.block_user(owner_id=db_user.tg_id, blocked_id=sender_id)
    if ok:
        await cb.answer("🚫 بلاک شد" if user_lang == "fa" else "🚫 Blocked", show_alert=True)
    else:
        await cb.answer(
            "ℹ️ قبلاً بلاک شده بود" if user_lang == "fa" else "ℹ️ Already blocked",
            show_alert=True,
        )


@router.callback_query(F.data == "seen:done")
async def cb_seen_already_done(cb: CallbackQuery, user_lang: str, **_: object) -> None:
    await cb.answer(t("seen_already", lang=user_lang), show_alert=False)


@router.callback_query(F.data.startswith("seen:"))
async def cb_seen(
    cb: CallbackQuery, db_user: User, user_lang: str, bot: Bot, **_: object
) -> None:
    try:
        db_id = int(cb.data.split(":", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await cb.answer()
        return

    anon = await repo.get_anon_message(db_id)
    if not anon:
        await cb.answer()
        return

    if anon.recipient_id != db_user.tg_id:
        await cb.answer()
        return

    first_time = await repo.mark_seen_notified(db_id)

    if first_time:
        sender = await repo.get_user_by_tg_id(anon.sender_id)
        sender_lang = sender.lang if sender else "fa"
        try:
            await bot.send_message(
                chat_id=anon.sender_id,
                text=t("seen_notify_sender", lang=sender_lang),
                **bot_text_defaults(anon.sender_id),
            )
        except (TelegramForbiddenError, TelegramBadRequest):
            pass

        promo_text, promo_url = await repo.get_promo()
        try:
            await bot.edit_message_reply_markup(
                chat_id=cb.message.chat.id,  # type: ignore[union-attr]
                message_id=cb.message.message_id,  # type: ignore[union-attr]
                reply_markup=anon_message_actions_kb(
                    message_db_id=db_id,
                    sender_id=anon.sender_id,
                    lang=user_lang,
                    is_admin_recipient=bool(db_user.is_admin or db_user.is_owner),
                    promo_text=promo_text,
                    promo_url=promo_url,
                    seen_already=True,
                ),
            )
        except TelegramBadRequest:
            pass

        await cb.answer(t("seen_notified_recipient", lang=user_lang), show_alert=False)
    else:
        await cb.answer(t("seen_already", lang=user_lang), show_alert=False)


@router.callback_query(F.data.startswith("reveal:"))
async def cb_reveal(
    cb: CallbackQuery, db_user: User, is_admin: bool, user_lang: str, **_: object
) -> None:
    if not is_admin:
        await cb.answer()
        return

    try:
        db_id = int(cb.data.split(":", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await cb.answer()
        return

    anon = await repo.get_anon_message(db_id)
    if not anon:
        await cb.answer(t("user_not_found", lang=user_lang), show_alert=True)
        return

    if anon.recipient_id != db_user.tg_id:
        await cb.answer()
        return

    sender = await repo.get_user_by_tg_id(anon.sender_id)
    if not sender:
        await cb.answer(t("user_not_found", lang=user_lang), show_alert=True)
        return

    first = html.escape(sender.first_name or "")
    last = html.escape(sender.last_name or "")
    full_name = (first + " " + last).strip() or "—"
    username = f"@{html.escape(sender.username)}" if sender.username else "—"

    info = t(
        "reveal_info",
        lang=user_lang,
        tg_id=sender.tg_id,
        full_name=full_name,
        username=username,
    )
    await cb.message.answer(info, **bot_text_defaults(cb.from_user.id))  # type: ignore[union-attr]
    await cb.answer()
