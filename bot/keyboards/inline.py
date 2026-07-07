# Author: nauseatt
"""Reusable Telegram-first inline keyboard builders with modern button styles."""

from __future__ import annotations

from aiogram.types import CopyTextButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.database.models import SponsorChannel
from bot.locales.translations import t
from bot.utils import button_style


def main_menu_kb(lang: str = "fa", is_admin: bool = False) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text=t("btn_my_link", lang=lang),
        callback_data="menu:link",
        style=button_style("primary"),
    )
    kb.button(
        text=t("btn_referral", lang=lang),
        callback_data="menu:referral",
        style=button_style("success"),
    )
    kb.button(
        text=t("btn_settings", lang=lang),
        callback_data="menu:settings",
        style=button_style("primary"),
    )
    kb.button(
        text=t("btn_help", lang=lang),
        callback_data="menu:help",
        style=button_style("primary"),
    )
    kb.button(
        text=t("btn_lang", lang=lang),
        callback_data="menu:lang",
        style=button_style("primary"),
    )
    if is_admin:
        kb.button(
            text=t("btn_admin", lang=lang),
            callback_data="admin:home",
            style=button_style("danger"),
        )
    kb.adjust(2, 2, 1, 1)
    return kb.as_markup()


def share_link_kb(
    link: str,
    lang: str = "fa",
    *,
    show_rotate: bool = False,
    show_blocklist: bool = False,
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text=t("btn_copy_link", lang=lang),
        copy_text=CopyTextButton(text=link),
        style=button_style("success"),
    )
    kb.button(
        text=t("btn_open_link", lang=lang),
        url=link,
        style=button_style("primary"),
    )
    extra_in_row: list[int] = []
    if show_rotate:
        kb.button(
            text=t("btn_rotate_link", lang=lang),
            callback_data="link:rotate",
            style=button_style("danger"),
        )
        extra_in_row.append(1)
    if show_blocklist:
        kb.button(
            text=t("btn_blocklist", lang=lang),
            callback_data="link:blocklist",
            style=button_style("primary"),
        )
    kb.button(
        text=t("btn_back", lang=lang),
        callback_data="menu:home",
        style=button_style("primary"),
    )
    # 2 buttons on first row (copy + open), the rest stacked 1-per-row.
    rows: list[int] = [2]
    rows.extend([1] * (1 + (1 if show_rotate else 0) + (1 if show_blocklist else 0)))
    kb.adjust(*rows)
    return kb.as_markup()


def blocklist_kb(
    entries: list[tuple[int, str]], lang: str = "fa"
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for blocked_id, label in entries:
        kb.button(
            text=f"\U0001f464 {label}",
            callback_data=f"blk:noop:{blocked_id}",
            style=button_style("primary"),
        )
        kb.button(
            text=t("btn_unblock", lang=lang),
            callback_data=f"blk:unblock:{blocked_id}",
            style=button_style("success"),
        )
    kb.button(
        text=t("btn_back", lang=lang),
        callback_data="menu:link",
        style=button_style("primary"),
    )
    kb.adjust(2)
    return kb.as_markup()


def settings_kb(lang: str = "fa") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text=t("btn_welcome_message", lang=lang),
        callback_data="settings:welcome",
        style=button_style("primary"),
    )
    kb.button(
        text=t("btn_lang", lang=lang),
        callback_data="menu:lang",
        style=button_style("primary"),
    )
    kb.button(
        text=t("btn_back", lang=lang),
        callback_data="menu:home",
        style=button_style("primary"),
    )
    kb.adjust(1)
    return kb.as_markup()


def language_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🇮🇷 فارسی", callback_data="lang:fa", style=button_style("primary"))
    kb.button(text="🇬🇧 English", callback_data="lang:en", style=button_style("primary"))
    kb.button(text="🔙 Back", callback_data="menu:home", style=button_style("primary"))
    kb.adjust(2, 1)
    return kb.as_markup()


def anon_message_actions_kb(
    message_db_id: int,
    sender_id: int,
    lang: str = "fa",
    is_admin_recipient: bool = False,
    promo_text: str | None = None,
    promo_url: str | None = None,
    seen_already: bool = False,
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text=t("btn_reply", lang=lang),
        callback_data=f"reply:{message_db_id}",
        style=button_style("primary"),
    )
    kb.button(
        text=t("btn_block", lang=lang),
        callback_data=f"block:{sender_id}",
        style=button_style("danger"),
    )

    seen_label = t("btn_seen_done" if seen_already else "btn_seen", lang=lang)
    seen_cb = "seen:done" if seen_already else f"seen:{message_db_id}"
    kb.button(
        text=seen_label,
        callback_data=seen_cb,
        style=button_style("success"),
    )

    if is_admin_recipient:
        kb.button(
            text=t("btn_reveal", lang=lang),
            callback_data=f"reveal:{message_db_id}",
            style=button_style("danger"),
        )

    if promo_text and promo_url:
        kb.button(
            text=promo_text,
            url=promo_url,
            style=button_style("primary"),
        )

    kb.adjust(2, 1, 1, 1)
    return kb.as_markup()


def forced_join_kb(sponsors: list[SponsorChannel], lang: str = "fa") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for sp in sponsors:
        title = sp.title or sp.chat_identifier
        url = sp.invite_link
        if not url:
            ident = sp.chat_identifier.lstrip("@")
            url = f"https://t.me/{ident}"
        kb.button(text=f"➕ {title}", url=url, style=button_style("primary"))
    kb.button(
        text=t("btn_verify", lang=lang),
        callback_data="join:verify",
        style=button_style("success"),
    )
    kb.adjust(1)
    return kb.as_markup()


def admin_panel_kb(lang: str = "fa", is_owner: bool = False) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=t("btn_stats", lang=lang), callback_data="admin:stats", style=button_style("primary"))
    kb.button(text=t("btn_broadcast", lang=lang), callback_data="admin:broadcast", style=button_style("success"))
    kb.button(text=t("btn_ban", lang=lang), callback_data="admin:ban", style=button_style("danger"))
    kb.button(text=t("btn_unban", lang=lang), callback_data="admin:unban", style=button_style("success"))
    kb.button(text=t("btn_sponsors", lang=lang), callback_data="admin:sponsors", style=button_style("primary"))
    kb.button(text=t("btn_promo", lang=lang), callback_data="admin:promo", style=button_style("primary"))
    if is_owner:
        kb.button(text=t("btn_add_admin", lang=lang), callback_data="admin:addadmin", style=button_style("success"))
        kb.button(text=t("btn_del_admin", lang=lang), callback_data="admin:deladmin", style=button_style("danger"))
    kb.button(text=t("btn_back", lang=lang), callback_data="menu:home", style=button_style("primary"))
    kb.adjust(2, 2, 2, 2, 1)
    return kb.as_markup()


def sponsors_list_kb(sponsors: list[SponsorChannel], lang: str = "fa") -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for sp in sponsors:
        title = sp.title or sp.chat_identifier
        prefix = "🟢" if sp.is_active else "🔴"
        kb.button(
            text=f"{prefix} {title}",
            callback_data=f"sp:toggle:{sp.id}",
            style=button_style("primary" if sp.is_active else "danger"),
        )
        kb.button(
            text="🗑 حذف" if lang == "fa" else "🗑 Delete",
            callback_data=f"sp:del:{sp.id}",
            style=button_style("danger"),
        )
    kb.button(text=t("btn_add", lang=lang), callback_data="sp:add", style=button_style("success"))
    kb.button(text=t("btn_back", lang=lang), callback_data="admin:home", style=button_style("primary"))
    kb.adjust(2)
    return kb.as_markup()
