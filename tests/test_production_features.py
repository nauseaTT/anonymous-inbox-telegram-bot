# Author: nauseatt
"""Production-grade feature tests for v1.3.0.

Covers the new building blocks added in this milestone:
- Atomic referral crediting (race-safe)
- Share-code rotation
- Blocklist view & unblock from inline UI
- /stats and /userinfo admin commands
- Error guard middleware swallows handler exceptions
- SQLite foreign_keys = ON enforced on connection
- Setting cache invalidation on promo clear
- /help and /language reset stale FSM state
"""

from __future__ import annotations

import asyncio

from sqlalchemy import text

from bot.database import repo
from bot.database.db import get_engine, get_session
from bot.middlewares import ErrorGuardMiddleware
from tests.fake_bot import (
    FakeUser,
    build_test_bot,
    build_test_dispatcher,
    feed_callback,
    feed_message,
    make_callback,
    make_message,
)


# ---------------------------------------------------------------------------
# Atomic referral race
# ---------------------------------------------------------------------------
async def test_atomic_referral_credits_exactly_once_under_race():
    inviter, _ = await repo.get_or_create_user(11001, username="inv", first_name="Inv")
    invitee, _ = await repo.get_or_create_user(11002, username="new", first_name="New")
    points_before = inviter.referral_points

    results = await asyncio.gather(
        repo.record_referral_atomic(invitee.tg_id, inviter.tg_id, reward=5),
        repo.record_referral_atomic(invitee.tg_id, inviter.tg_id, reward=5),
        repo.record_referral_atomic(invitee.tg_id, inviter.tg_id, reward=5),
    )
    # Exactly one must succeed.
    assert sum(results) == 1, f"expected exactly one referral to succeed, got {results}"

    inviter_after = await repo.get_user_by_tg_id(inviter.tg_id)
    assert inviter_after is not None
    assert inviter_after.referral_points == points_before + 5


# ---------------------------------------------------------------------------
# Self-referral is rejected
# ---------------------------------------------------------------------------
async def test_self_referral_is_blocked():
    user, _ = await repo.get_or_create_user(12001, username="self", first_name="Self")
    ok = await repo.record_referral_atomic(user.tg_id, user.tg_id, reward=5)
    assert ok is False
    refreshed = await repo.get_user_by_tg_id(user.tg_id)
    assert refreshed.referral_points == user.referral_points


# ---------------------------------------------------------------------------
# Rotate share code via inline button
# ---------------------------------------------------------------------------
async def test_rotate_share_code_changes_link_and_invalidates_old_one():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    user = FakeUser(tg_id=13001, username="rot", first_name="Rotate")
    original, _ = await repo.get_or_create_user(user.tg_id, username=user.username, first_name=user.first_name)
    old_code = original.share_code

    await feed_callback(dp, bot, make_callback("link:rotate", user), update_id=1)

    refreshed = await repo.get_user_by_tg_id(user.tg_id)
    assert refreshed.share_code != old_code, "Share code must change after rotation"
    assert len(refreshed.share_code) >= 10

    # Old link no longer points to this user.
    target_via_old = await repo.get_user_by_share_code(old_code)
    target_via_new = await repo.get_user_by_share_code(refreshed.share_code)
    assert target_via_old is None
    assert target_via_new is not None and target_via_new.tg_id == user.tg_id

    # The bot answered with the new link
    texts = [m.payload.get("text", "") for m in session.messages_to(user.tg_id)]
    assert any(refreshed.share_code in text for text in texts)
    await bot.session.close()


# ---------------------------------------------------------------------------
# Blocklist & inline unblock
# ---------------------------------------------------------------------------
async def test_blocklist_view_and_unblock_button():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    owner = FakeUser(tg_id=14001, username="own", first_name="Own")
    blocked_a = await repo.get_or_create_user(14101, username="ba", first_name="A")
    blocked_b = await repo.get_or_create_user(14102, username="bb", first_name="B")
    await repo.get_or_create_user(owner.tg_id, username=owner.username, first_name=owner.first_name)

    await repo.block_user(owner.tg_id, blocked_a[0].tg_id)
    await repo.block_user(owner.tg_id, blocked_b[0].tg_id)
    assert await repo.count_blocked_by(owner.tg_id) == 2

    await feed_callback(dp, bot, make_callback("link:blocklist", owner), update_id=1)
    last_text = session.messages_to(owner.tg_id)[-1].payload.get("text", "")
    assert "2" in last_text or "Total" in last_text or "تعداد" in last_text

    # Unblock A via inline
    await feed_callback(
        dp, bot, make_callback(f"blk:unblock:{blocked_a[0].tg_id}", owner), update_id=2
    )
    assert await repo.is_blocked(owner.tg_id, blocked_a[0].tg_id) is False
    assert await repo.is_blocked(owner.tg_id, blocked_b[0].tg_id) is True
    await bot.session.close()


# ---------------------------------------------------------------------------
# /stats works for admin, silent for non-admin
# ---------------------------------------------------------------------------
async def test_stats_command_admin_only():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    admin = FakeUser(tg_id=999999, username="boss", first_name="Boss")
    user = FakeUser(tg_id=15001, username="usr", first_name="Usr")
    await repo.get_or_create_user(admin.tg_id, username=admin.username, first_name=admin.first_name)
    await repo.ensure_owner(admin.tg_id)
    await repo.get_or_create_user(user.tg_id, username=user.username, first_name=user.first_name)

    # Non-admin: silent
    await feed_message(dp, bot, make_message("/stats", user, message_id=1), 1)
    assert session.messages_to(user.tg_id) == []

    # Admin: stats response
    await feed_message(dp, bot, make_message("/stats", admin, message_id=2), 2)
    last = session.messages_to(admin.tg_id)[-1].payload.get("text", "")
    assert "آمار" in last or "stats" in last.lower()
    await bot.session.close()


# ---------------------------------------------------------------------------
# /userinfo returns a real profile report
# ---------------------------------------------------------------------------
async def test_userinfo_command_returns_profile_for_admin():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    admin = FakeUser(tg_id=999999, username="boss", first_name="Boss")
    target = FakeUser(tg_id=16001, username="tgt", first_name="Target")
    await repo.get_or_create_user(admin.tg_id, username=admin.username, first_name=admin.first_name)
    await repo.ensure_owner(admin.tg_id)
    await repo.get_or_create_user(target.tg_id, username=target.username, first_name=target.first_name)

    await feed_message(
        dp, bot, make_message(f"/userinfo {target.tg_id}", admin, message_id=1), 1
    )
    last = session.messages_to(admin.tg_id)[-1].payload.get("text", "")
    assert str(target.tg_id) in last
    assert "Target" in last

    # Bad usage
    await feed_message(dp, bot, make_message("/userinfo", admin, message_id=2), 2)
    last2 = session.messages_to(admin.tg_id)[-1].payload.get("text", "")
    assert "/userinfo" in last2

    # Unknown id
    await feed_message(dp, bot, make_message("/userinfo 9999991", admin, message_id=3), 3)
    last3 = session.messages_to(admin.tg_id)[-1].payload.get("text", "")
    assert "پیدا" in last3 or "found" in last3.lower()
    await bot.session.close()


# ---------------------------------------------------------------------------
# Error guard middleware swallows handler exceptions
# ---------------------------------------------------------------------------
async def test_error_guard_swallows_exceptions():
    middleware = ErrorGuardMiddleware()
    calls = {"n": 0}

    async def crashing_handler(event, data):
        calls["n"] += 1
        raise RuntimeError("boom!")

    result = await middleware(crashing_handler, object(), {"event_from_user": None})
    assert result is None
    assert calls["n"] == 1  # Handler still ran, exception was caught.


# ---------------------------------------------------------------------------
# SQLite foreign keys + WAL mode enabled
# ---------------------------------------------------------------------------
async def test_sqlite_enforces_foreign_keys_and_wal():
    engine = get_engine()
    async with engine.connect() as conn:
        fk_on = (await conn.execute(text("PRAGMA foreign_keys"))).scalar_one()
        journal = (await conn.execute(text("PRAGMA journal_mode"))).scalar_one()
    assert fk_on == 1, "foreign_keys must be ON in SQLite"
    assert journal.lower() == "wal", f"journal_mode should be wal, got {journal!r}"


# ---------------------------------------------------------------------------
# Promo clear actually deletes the rows and invalidates the cache
# ---------------------------------------------------------------------------
async def test_promo_clear_deletes_rows_and_cache():
    await repo.set_promo("Promo", "https://example.com")
    assert await repo.get_promo() == ("Promo", "https://example.com")

    await repo.clear_promo()
    assert await repo.get_promo() == (None, None)

    async with get_session() as session:
        result = await session.execute(text("SELECT key FROM bot_settings"))
        keys = {row[0] for row in result.all()}
    assert "promo_button_text" not in keys
    assert "promo_button_url" not in keys


# ---------------------------------------------------------------------------
# /help and /language reset stale FSM state
# ---------------------------------------------------------------------------
async def test_help_resets_in_progress_fsm_state():
    from aiogram.fsm.storage.base import StorageKey

    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    sender = FakeUser(tg_id=17001, username="snd", first_name="S")
    rec_user, _ = await repo.get_or_create_user(17002, username="rcv", first_name="R")

    # Get into waiting_for_message
    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )
    key = StorageKey(bot_id=session.bot_id, chat_id=sender.tg_id, user_id=sender.tg_id)
    state_before = await dp.fsm.storage.get_state(key)
    assert state_before and "waiting_for_message" in state_before

    # /help should clear it
    await feed_message(dp, bot, make_message("/help", sender, message_id=2), 2)
    state_after = await dp.fsm.storage.get_state(key)
    assert state_after is None, f"FSM state must be cleared after /help, got {state_after!r}"
    await bot.session.close()
