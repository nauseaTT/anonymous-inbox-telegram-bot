# Author: nauseatt
"""
Repository layer: every database query goes through here.
"""

from __future__ import annotations

import secrets
import string
from datetime import UTC, datetime, timedelta
from typing import Optional, Sequence

from cachetools import TTLCache
from sqlalchemy import delete, func, select, update

from bot.database.db import get_session
from bot.database.models import (
    AnonMessage,
    BlockedUser,
    BotSetting,
    SponsorChannel,
    User,
)

_SETTING_CACHE: TTLCache[str, str | None] = TTLCache(maxsize=128, ttl=60)
_SPONSOR_CACHE: TTLCache[str, Sequence[SponsorChannel]] = TTLCache(maxsize=4, ttl=30)


def _generate_share_code(length: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _invalidate_setting_cache(key: str | None = None) -> None:
    if key is None:
        _SETTING_CACHE.clear()
        return
    _SETTING_CACHE.pop(key, None)


def _invalidate_sponsor_cache() -> None:
    _SPONSOR_CACHE.clear()


async def get_or_create_user(
    tg_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
    referred_by: Optional[int] = None,
    default_lang: str = "fa",
) -> tuple[User, bool]:
    async with get_session() as session:
        result = await session.execute(select(User).where(User.tg_id == tg_id))
        user = result.scalar_one_or_none()

        if user:
            user.last_active = datetime.now(UTC)
            if user.username != username:
                user.username = username
            if user.first_name != first_name:
                user.first_name = first_name
            if user.last_name != last_name:
                user.last_name = last_name
            await session.flush()
            return user, False

        code = await _allocate_unique_share_code(session)
        user = User(
            tg_id=tg_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            share_code=code,
            lang=default_lang,
            referred_by=referred_by,
            last_active=datetime.now(UTC),
        )
        session.add(user)
        await session.flush()
        return user, True


async def _allocate_unique_share_code(session, length: int = 10, attempts: int = 12) -> str:
    for _ in range(attempts):
        code = _generate_share_code(length)
        exists = await session.execute(select(User.id).where(User.share_code == code))
        if not exists.scalar_one_or_none():
            return code
    # Extremely unlikely fallback: grow the length.
    return _generate_share_code(length + 4)


async def regenerate_share_code(tg_id: int) -> Optional[str]:
    """Rotate a user's share code (e.g. when they think their link leaked)."""
    async with get_session() as session:
        result = await session.execute(select(User).where(User.tg_id == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            return None
        new_code = await _allocate_unique_share_code(session)
        user.share_code = new_code
        await session.flush()
        return new_code


async def record_referral_atomic(new_user_id: int, inviter_id: int, reward: int) -> bool:
    """Award `reward` points to inviter for new_user, exactly once.

    Returns True if the referral was newly recorded, False otherwise.
    Implemented as a conditional UPDATE so two concurrent /start calls can't
    double-credit the inviter.
    """
    if new_user_id == inviter_id:
        return False

    async with get_session() as session:
        result = await session.execute(
            update(User)
            .where(User.tg_id == new_user_id, User.referred_by.is_(None))
            .values(referred_by=inviter_id)
        )
        if (result.rowcount or 0) == 0:
            return False

        await session.execute(
            update(User)
            .where(User.tg_id == inviter_id)
            .values(referral_points=User.referral_points + reward)
        )
        return True


async def count_blocked_by(owner_id: int) -> int:
    async with get_session() as session:
        result = await session.execute(
            select(func.count(BlockedUser.id)).where(BlockedUser.owner_id == owner_id)
        )
        return result.scalar_one() or 0


async def list_blocked_by(owner_id: int, limit: int = 50) -> Sequence[BlockedUser]:
    async with get_session() as session:
        result = await session.execute(
            select(BlockedUser)
            .where(BlockedUser.owner_id == owner_id)
            .order_by(BlockedUser.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()


async def get_user_by_tg_id(tg_id: int) -> Optional[User]:
    async with get_session() as session:
        result = await session.execute(select(User).where(User.tg_id == tg_id))
        return result.scalar_one_or_none()


async def get_user_by_share_code(code: str) -> Optional[User]:
    async with get_session() as session:
        result = await session.execute(select(User).where(User.share_code == code))
        return result.scalar_one_or_none()


async def set_user_language(tg_id: int, lang: str) -> None:
    async with get_session() as session:
        await session.execute(update(User).where(User.tg_id == tg_id).values(lang=lang))


async def set_welcome_message(tg_id: int, text: Optional[str]) -> None:
    async with get_session() as session:
        await session.execute(
            update(User).where(User.tg_id == tg_id).values(welcome_message=text)
        )


async def ban_user(tg_id: int, reason: Optional[str] = None) -> None:
    async with get_session() as session:
        await session.execute(
            update(User)
            .where(User.tg_id == tg_id)
            .values(is_banned=True, ban_reason=reason)
        )


async def unban_user(tg_id: int) -> None:
    async with get_session() as session:
        await session.execute(
            update(User)
            .where(User.tg_id == tg_id)
            .values(is_banned=False, ban_reason=None)
        )


async def set_admin(tg_id: int, is_admin: bool) -> None:
    async with get_session() as session:
        await session.execute(
            update(User).where(User.tg_id == tg_id).values(is_admin=is_admin)
        )


async def ensure_owner(owner_tg_id: int) -> None:
    async with get_session() as session:
        result = await session.execute(select(User).where(User.tg_id == owner_tg_id))
        user = result.scalar_one_or_none()
        if user:
            if not user.is_owner or not user.is_admin:
                user.is_owner = True
                user.is_admin = True
                await session.flush()


async def list_admins() -> Sequence[User]:
    async with get_session() as session:
        result = await session.execute(
            select(User).where(User.is_admin.is_(True)).order_by(User.created_at)
        )
        return result.scalars().all()


async def all_user_ids() -> list[int]:
    async with get_session() as session:
        result = await session.execute(select(User.tg_id).where(User.is_banned.is_(False)))
        return [row[0] for row in result.all()]


async def save_anon_message(
    sender_id: int,
    recipient_id: int,
    recipient_chat_message_id: int,
    reply_to_id: Optional[int] = None,
) -> AnonMessage:
    async with get_session() as session:
        msg = AnonMessage(
            sender_id=sender_id,
            recipient_id=recipient_id,
            recipient_chat_message_id=recipient_chat_message_id,
            reply_to_id=reply_to_id,
        )
        session.add(msg)

        await session.execute(
            update(User)
            .where(User.tg_id == sender_id)
            .values(messages_sent=User.messages_sent + 1, last_active=datetime.now(UTC))
        )
        await session.execute(
            update(User)
            .where(User.tg_id == recipient_id)
            .values(messages_received=User.messages_received + 1, last_active=datetime.now(UTC))
        )
        await session.flush()
        return msg


async def get_message_by_recipient_msg_id(
    recipient_id: int, recipient_chat_message_id: int
) -> Optional[AnonMessage]:
    async with get_session() as session:
        result = await session.execute(
            select(AnonMessage).where(
                AnonMessage.recipient_id == recipient_id,
                AnonMessage.recipient_chat_message_id == recipient_chat_message_id,
            )
        )
        return result.scalar_one_or_none()


async def flag_message(message_db_id: int, flagged: bool = True) -> None:
    async with get_session() as session:
        await session.execute(
            update(AnonMessage)
            .where(AnonMessage.id == message_db_id)
            .values(is_flagged=flagged)
        )


async def mark_read(message_db_id: int) -> None:
    async with get_session() as session:
        await session.execute(
            update(AnonMessage)
            .where(AnonMessage.id == message_db_id)
            .values(is_read=True)
        )


async def get_anon_message(message_db_id: int) -> Optional[AnonMessage]:
    async with get_session() as session:
        result = await session.execute(
            select(AnonMessage).where(AnonMessage.id == message_db_id)
        )
        return result.scalar_one_or_none()


async def mark_seen_notified(message_db_id: int) -> bool:
    async with get_session() as session:
        result = await session.execute(
            update(AnonMessage)
            .where(
                AnonMessage.id == message_db_id,
                AnonMessage.seen_notified_at.is_(None),
            )
            .values(seen_notified_at=datetime.now(UTC), is_read=True)
        )
        return (result.rowcount or 0) > 0


async def block_user(owner_id: int, blocked_id: int) -> bool:
    async with get_session() as session:
        exists = await session.execute(
            select(BlockedUser.id).where(
                BlockedUser.owner_id == owner_id,
                BlockedUser.blocked_id == blocked_id,
            )
        )
        if exists.scalar_one_or_none():
            return False
        session.add(BlockedUser(owner_id=owner_id, blocked_id=blocked_id))
        return True


async def unblock_user(owner_id: int, blocked_id: int) -> None:
    async with get_session() as session:
        await session.execute(
            delete(BlockedUser).where(
                BlockedUser.owner_id == owner_id,
                BlockedUser.blocked_id == blocked_id,
            )
        )


async def is_blocked(owner_id: int, sender_id: int) -> bool:
    async with get_session() as session:
        result = await session.execute(
            select(BlockedUser.id).where(
                BlockedUser.owner_id == owner_id,
                BlockedUser.blocked_id == sender_id,
            )
        )
        return result.scalar_one_or_none() is not None


async def add_sponsor(
    chat_identifier: str,
    title: Optional[str] = None,
    invite_link: Optional[str] = None,
    promo_text: Optional[str] = None,
) -> SponsorChannel:
    async with get_session() as session:
        sp = SponsorChannel(
            chat_identifier=chat_identifier,
            title=title,
            invite_link=invite_link,
            promo_text=promo_text,
            is_active=True,
        )
        session.add(sp)
        await session.flush()
        _invalidate_sponsor_cache()
        return sp


async def remove_sponsor(sponsor_id: int) -> None:
    async with get_session() as session:
        await session.execute(delete(SponsorChannel).where(SponsorChannel.id == sponsor_id))
    _invalidate_sponsor_cache()


async def toggle_sponsor(sponsor_id: int, active: bool) -> None:
    async with get_session() as session:
        await session.execute(
            update(SponsorChannel).where(SponsorChannel.id == sponsor_id).values(is_active=active)
        )
    _invalidate_sponsor_cache()


async def list_sponsors(only_active: bool = False) -> Sequence[SponsorChannel]:
    cache_key = "active" if only_active else "all"
    cached = _SPONSOR_CACHE.get(cache_key)
    if cached is not None:
        return cached

    async with get_session() as session:
        stmt = select(SponsorChannel).order_by(SponsorChannel.created_at)
        if only_active:
            stmt = stmt.where(SponsorChannel.is_active.is_(True))
        result = await session.execute(stmt)
        sponsors = result.scalars().all()
        _SPONSOR_CACHE[cache_key] = sponsors
        return sponsors


async def get_active_promo_text() -> Optional[str]:
    async with get_session() as session:
        result = await session.execute(
            select(SponsorChannel.promo_text)
            .where(
                SponsorChannel.is_active.is_(True),
                SponsorChannel.promo_text.is_not(None),
            )
            .limit(1)
        )
        row = result.first()
        return row[0] if row else None


_PROMO_TEXT_KEY = "promo_button_text"
_PROMO_URL_KEY = "promo_button_url"


async def get_promo() -> tuple[Optional[str], Optional[str]]:
    text = await get_setting(_PROMO_TEXT_KEY)
    url = await get_setting(_PROMO_URL_KEY)
    if not text or not url:
        return None, None
    return text, url


async def set_promo(text: Optional[str], url: Optional[str]) -> None:
    if not text or not url:
        await clear_promo()
        return
    await set_setting(_PROMO_TEXT_KEY, text)
    await set_setting(_PROMO_URL_KEY, url)


async def clear_promo() -> None:
    async with get_session() as session:
        await session.execute(
            delete(BotSetting).where(BotSetting.key.in_([_PROMO_TEXT_KEY, _PROMO_URL_KEY]))
        )
    _invalidate_setting_cache(_PROMO_TEXT_KEY)
    _invalidate_setting_cache(_PROMO_URL_KEY)


async def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    if key in _SETTING_CACHE:
        cached = _SETTING_CACHE[key]
        return default if cached is None else cached

    async with get_session() as session:
        result = await session.execute(select(BotSetting.value).where(BotSetting.key == key))
        row = result.first()
        value = row[0] if row else default
        _SETTING_CACHE[key] = value
        return value


async def set_setting(key: str, value: str) -> None:
    async with get_session() as session:
        result = await session.execute(select(BotSetting).where(BotSetting.key == key))
        item = result.scalar_one_or_none()
        if item:
            item.value = value
        else:
            session.add(BotSetting(key=key, value=value))
    _invalidate_setting_cache(key)


async def get_stats() -> dict:
    async with get_session() as session:
        total_users = (await session.execute(select(func.count(User.id)))).scalar_one()
        banned_users = (
            await session.execute(select(func.count(User.id)).where(User.is_banned.is_(True)))
        ).scalar_one()
        total_messages = (await session.execute(select(func.count(AnonMessage.id)))).scalar_one()

        cutoff = datetime.now(UTC) - timedelta(hours=24)
        active_24h = (
            await session.execute(select(func.count(User.id)).where(User.last_active >= cutoff))
        ).scalar_one()

        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        msgs_today = (
            await session.execute(
                select(func.count(AnonMessage.id)).where(AnonMessage.created_at >= today_start)
            )
        ).scalar_one()

        return {
            "total_users": total_users,
            "banned_users": banned_users,
            "total_messages": total_messages,
            "active_24h": active_24h,
            "messages_today": msgs_today,
        }
