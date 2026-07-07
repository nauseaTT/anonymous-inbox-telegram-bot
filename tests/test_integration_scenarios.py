# Author: nauseatt
"""End-to-end integration tests that drive the dispatcher with fake updates.

Six realistic Telegram scenarios:
  1. New user runs /start with a deep link -> anonymous message delivered.
  2. Recipient replies via callback button -> reply gets back to sender.
  3. Recipient blocks sender -> subsequent messages are silently dropped.
  4. Recipient presses Seen -> sender gets notified exactly once.
  5. Admin reveal -> sender identity revealed only to admins.
  6. Referral flow -> inviter gets referral_reward points; main menu shown.
"""

from __future__ import annotations

from aiogram.fsm.storage.base import StorageKey

from bot.database import repo
from tests.fake_bot import (
    FakeUser,
    build_test_bot,
    build_test_dispatcher,
    feed_callback,
    feed_message,
    make_callback,
    make_message,
)


async def _bootstrap_users(owner_id: int = 999999):
    sender = FakeUser(tg_id=1001, username="alice", first_name="Alice")
    recipient = FakeUser(tg_id=1002, username="bob", first_name="Bob")
    owner = FakeUser(tg_id=owner_id, username="boss", first_name="Boss")

    # Pre-create the recipient so we have a real share code.
    rec_user, _ = await repo.get_or_create_user(
        recipient.tg_id, username=recipient.username, first_name=recipient.first_name
    )
    return sender, recipient, owner, rec_user


# ---------------------------------------------------------------------------
# Scenario 1
# ---------------------------------------------------------------------------
async def test_scenario_1_full_anonymous_message_roundtrip():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    sender, recipient, _, rec_user = await _bootstrap_users()

    # 1. Sender opens the share link
    start_msg = make_message(f"/start {rec_user.share_code}", sender, message_id=1)
    await feed_message(dp, bot, start_msg, update_id=1)

    # Sender should have received a prompt "send anonymous message to Bob"
    sender_msgs = session.messages_to(sender.tg_id)
    assert sender_msgs, "Sender should receive a prompt after /start"
    sender_texts_initial = [m.payload.get("text") or "" for m in sender_msgs]
    assert any("Bob" in text for text in sender_texts_initial), \
        "Prompt must mention the recipient's name (Bob)"

    # 2. Sender writes the anonymous message
    anon = make_message("Hello stranger 👋", sender, message_id=2)
    await feed_message(dp, bot, anon, update_id=2)

    # Recipient must have received header + copied message + reply markup updated
    recv_calls = [c for c in session.calls if c[1].get("chat_id") == recipient.tg_id]
    methods = [c[0] for c in recv_calls]
    assert "SendMessage" in methods, "Header notification should be sent"
    assert "CopyMessage" in methods, "Payload should be copied"
    assert "EditMessageReplyMarkup" in methods, "Inline action buttons should be attached"

    # Sender should have a 'message sent' confirmation as the last SendMessage to them
    sender_texts = [m.payload.get("text", "") for m in session.messages_to(sender.tg_id)]
    assert any("ارسال" in t or "sent" in t.lower() for t in sender_texts)

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 2
# ---------------------------------------------------------------------------
async def test_scenario_2_reply_button_routes_back_to_sender():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    sender, recipient, _, rec_user = await _bootstrap_users()

    # Deliver one message so we have a row in anon_messages
    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )
    await feed_message(dp, bot, make_message("Hi Bob!", sender, message_id=2), 2)

    copy_msg = next(
        m for m in session.messages_to(recipient.tg_id) if m.method == "CopyMessage"
    )
    msg = await repo.get_message_by_recipient_msg_id(
        recipient_id=recipient.tg_id,
        recipient_chat_message_id=copy_msg.message_id,
    )
    assert msg is not None
    db_id = msg.id

    # Recipient presses Reply button
    await feed_callback(
        dp,
        bot,
        make_callback(f"reply:{db_id}", recipient),
        update_id=3,
    )

    # Now the dispatcher should be in waiting_for_reply state for recipient.
    storage_key = StorageKey(
        bot_id=session.bot_id, chat_id=recipient.tg_id, user_id=recipient.tg_id
    )
    state = await dp.fsm.storage.get_state(storage_key)
    assert state and "waiting_for_reply" in state

    # Recipient sends a reply
    reply_msg = make_message("Hi back, anonymous friend!", recipient, message_id=10)
    await feed_message(dp, bot, reply_msg, update_id=4)

    # Sender must now have received that reply (after the initial prompt)
    sender_methods = [c[0] for c in session.calls if c[1].get("chat_id") == sender.tg_id]
    assert sender_methods.count("CopyMessage") >= 1, "Reply copy should reach the sender"
    assert sender_methods.count("SendMessage") >= 2

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 3
# ---------------------------------------------------------------------------
async def test_scenario_3_block_button_silences_further_messages():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    sender, recipient, _, rec_user = await _bootstrap_users()

    # First message goes through
    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )
    await feed_message(dp, bot, make_message("first hello", sender, message_id=2), 2)
    first_copies = sum(
        1 for c in session.calls
        if c[0] == "CopyMessage" and c[1].get("chat_id") == recipient.tg_id
    )
    assert first_copies == 1

    # Recipient blocks sender
    await feed_callback(
        dp, bot, make_callback(f"block:{sender.tg_id}", recipient), update_id=3
    )
    assert await repo.is_blocked(recipient.tg_id, sender.tg_id) is True

    # Sender sends again from the share link
    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=4), 4
    )
    await feed_message(dp, bot, make_message("second hello", sender, message_id=5), 5)

    later_copies = sum(
        1 for c in session.calls
        if c[0] == "CopyMessage" and c[1].get("chat_id") == recipient.tg_id
    )
    assert later_copies == 1, "Blocked sender must not deliver a second time"

    # Sender should see a "blocked by recipient" notice (uses "مسدود" in fa or "blocked" in en).
    sender_texts = [m.payload.get("text", "") for m in session.messages_to(sender.tg_id)]
    assert any("مسدود" in t or "blocked" in t.lower() for t in sender_texts), \
        f"Expected blocked-by-recipient notice, got: {sender_texts!r}"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 4
# ---------------------------------------------------------------------------
async def test_scenario_4_seen_button_notifies_sender_exactly_once():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    sender, recipient, _, rec_user = await _bootstrap_users()

    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )
    await feed_message(dp, bot, make_message("hey there", sender, message_id=2), 2)

    copy_msg = next(
        m for m in session.messages_to(recipient.tg_id) if m.method == "CopyMessage"
    )
    msg = await repo.get_message_by_recipient_msg_id(
        recipient_id=recipient.tg_id,
        recipient_chat_message_id=copy_msg.message_id,
    )
    assert msg is not None
    db_id = msg.id

    sender_msgs_before = len(session.messages_to(sender.tg_id))

    # Recipient taps Seen
    await feed_callback(dp, bot, make_callback(f"seen:{db_id}", recipient), update_id=3)
    sender_msgs_after_first = len(session.messages_to(sender.tg_id))
    assert sender_msgs_after_first == sender_msgs_before + 1, "Seen must notify exactly once"

    # Tapping Seen again must NOT send another notification
    await feed_callback(dp, bot, make_callback(f"seen:{db_id}", recipient), update_id=4)
    sender_msgs_after_second = len(session.messages_to(sender.tg_id))
    assert sender_msgs_after_second == sender_msgs_after_first, "Seen must be idempotent"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 5
# ---------------------------------------------------------------------------
async def test_scenario_5_admin_reveal_only_for_admins():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    sender, recipient, owner, _rec_user = await _bootstrap_users(owner_id=999999)

    # Pre-create the owner and elevate them.
    owner_user, _ = await repo.get_or_create_user(
        owner.tg_id, username=owner.username, first_name=owner.first_name
    )
    await repo.set_admin(owner.tg_id, True)
    await repo.ensure_owner(owner.tg_id)

    # Sender opens the owner's anonymous share link and writes a message.
    await feed_message(
        dp, bot, make_message(f"/start {owner_user.share_code}", sender, message_id=2), 2
    )
    await feed_message(dp, bot, make_message("secret note", sender, message_id=3), 3)

    copy_msg = next(
        m for m in session.messages_to(owner.tg_id) if m.method == "CopyMessage"
    )
    msg = await repo.get_message_by_recipient_msg_id(
        recipient_id=owner.tg_id,
        recipient_chat_message_id=copy_msg.message_id,
    )
    assert msg is not None
    db_id = msg.id

    # Non-admin (the recipient user from earlier) attempts reveal -> nothing happens
    pre_count = len(session.messages_to(recipient.tg_id))
    await feed_callback(dp, bot, make_callback(f"reveal:{db_id}", recipient), update_id=4)
    assert len(session.messages_to(recipient.tg_id)) == pre_count, \
        "Non-admin reveal must not leak any data"

    # Owner reveals
    owner_pre = len(session.messages_to(owner.tg_id))
    await feed_callback(dp, bot, make_callback(f"reveal:{db_id}", owner), update_id=5)
    owner_post = len(session.messages_to(owner.tg_id))
    assert owner_post > owner_pre, "Owner should receive sender info"
    last = session.messages_to(owner.tg_id)[-1].payload.get("text", "")
    assert str(sender.tg_id) in last or "Alice" in last

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 6
# ---------------------------------------------------------------------------
async def test_scenario_6_referral_link_credits_inviter():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()
    inviter = FakeUser(tg_id=2001, username="inviter", first_name="Carol")
    invited = FakeUser(tg_id=2002, username="invited", first_name="Dan")

    inviter_user, _ = await repo.get_or_create_user(
        inviter.tg_id, username=inviter.username, first_name=inviter.first_name
    )
    points_before = inviter_user.referral_points

    # The invited user opens a referral deep link
    await feed_message(
        dp,
        bot,
        make_message(f"/start ref_{inviter.tg_id}", invited, message_id=1),
        1,
    )

    inviter_after = await repo.get_user_by_tg_id(inviter.tg_id)
    assert inviter_after is not None
    assert inviter_after.referral_points == points_before + 5, \
        "Inviter must receive referral_reward (5) points"

    invited_user = await repo.get_user_by_tg_id(invited.tg_id)
    assert invited_user is not None
    assert invited_user.referred_by == inviter.tg_id

    # Invited user got the main menu welcome message
    invited_msgs = session.messages_to(invited.tg_id)
    assert invited_msgs, "Invited user should see the main menu"

    # Re-running the same deep link must NOT double-credit
    await feed_message(
        dp,
        bot,
        make_message(f"/start ref_{inviter.tg_id}", invited, message_id=2),
        2,
    )
    inviter_again = await repo.get_user_by_tg_id(inviter.tg_id)
    assert inviter_again.referral_points == points_before + 5, \
        "Referral must be one-time only"

    await bot.session.close()
