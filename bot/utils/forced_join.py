# Author: nauseatt
"""
Forced-join (sponsor) check helpers.

The bot can require users to be members of one or more channels/groups
before they can use it. Admins toggle this from the admin panel.
"""

from __future__ import annotations

import logging
from typing import Sequence

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from bot.database import repo
from bot.database.models import SponsorChannel

log = logging.getLogger(__name__)

# Memberships that count as "joined".
_JOINED_STATUSES = {"creator", "administrator", "member", "restricted"}


def _normalize_chat_identifier(chat_identifier: str) -> str:
    chat_identifier = chat_identifier.strip()
    if chat_identifier.startswith("@") or chat_identifier.lstrip("-").isdigit():
        return chat_identifier
    return "@" + chat_identifier.lstrip("@")


async def get_unjoined_sponsors(bot: Bot, user_id: int) -> list[SponsorChannel]:
    """Return the list of *active* sponsor channels the user has NOT joined yet.

    Important: forced-join must fail closed. If Telegram refuses membership
    inspection for a configured sponsor (for example the bot is no longer admin
    in that channel), we must still keep the sponsor in the blocking list so the
    feature cannot be bypassed silently.
    """

    sponsors = await repo.list_sponsors(only_active=True)
    not_joined: list[SponsorChannel] = []

    for sp in sponsors:
        chat_id = _normalize_chat_identifier(sp.chat_identifier)
        try:
            member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            log.warning(
                "Forced-join check failed for sponsor %s and user %s: %s",
                sp.chat_identifier,
                user_id,
                exc,
            )
            not_joined.append(sp)
            continue
        except Exception:
            log.exception(
                "Unexpected forced-join check failure for sponsor %s and user %s",
                sp.chat_identifier,
                user_id,
            )
            not_joined.append(sp)
            continue

        if getattr(member, "status", None) not in _JOINED_STATUSES:
            not_joined.append(sp)

    return not_joined


async def all_active_sponsors() -> Sequence[SponsorChannel]:
    return await repo.list_sponsors(only_active=True)
