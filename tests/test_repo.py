# Author: nauseatt
from __future__ import annotations

from bot.database import repo


async def _create_two_users():
    sender, _ = await repo.get_or_create_user(1001, username="sender", first_name="S")
    recipient, _ = await repo.get_or_create_user(1002, username="recipient", first_name="R")
    return sender, recipient


async def test_get_or_create_user_updates_last_active():
    user1, created1 = await repo.get_or_create_user(2001, username="first", first_name="A")
    old_last_active = user1.last_active
    user2, created2 = await repo.get_or_create_user(2001, username="updated", first_name="B")

    assert created1 is True
    assert created2 is False
    assert user2.username == "updated"
    assert user2.first_name == "B"
    assert user2.last_active >= old_last_active


async def test_mark_seen_notified_is_exactly_once():
    sender, recipient = await _create_two_users()
    msg = await repo.save_anon_message(
        sender_id=sender.tg_id,
        recipient_id=recipient.tg_id,
        recipient_chat_message_id=777,
    )

    assert await repo.mark_seen_notified(msg.id) is True
    assert await repo.mark_seen_notified(msg.id) is False


async def test_promo_roundtrip_and_clear():
    await repo.set_promo("My Promo", "https://example.com")
    assert await repo.get_promo() == ("My Promo", "https://example.com")

    await repo.clear_promo()
    assert await repo.get_promo() == (None, None)
