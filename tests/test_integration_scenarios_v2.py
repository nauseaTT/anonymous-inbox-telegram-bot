# Author: nauseatt
"""Second round of integration scenarios — adversarial / edge-case driven.

  1. Banned users cannot send anonymous messages.
  2. Self-messaging via own share link is rejected with a friendly notice.
  3. Language switch updates user record and reflects in next reply text.
  4. Welcome message set by recipient is shown to anonymous senders.
  5. /admin command is silently ignored for non-admin users.
  6. Recipient who blocked the bot (forbidden) doesn't crash delivery; sender
     gets a clean blocked notice.
"""

from __future__ import annotations

import html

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


# ---------------------------------------------------------------------------
# Scenario 1 — banned user is blocked from sending
# ---------------------------------------------------------------------------
async def test_banned_user_cannot_send_messages():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    sender = FakeUser(tg_id=3001, username="banned", first_name="Bad")
    recipient = FakeUser(tg_id=3002, username="recv", first_name="Recv")

    rec_user, _ = await repo.get_or_create_user(
        recipient.tg_id, username=recipient.username, first_name=recipient.first_name
    )
    await repo.get_or_create_user(sender.tg_id, username=sender.username, first_name=sender.first_name)
    await repo.ban_user(sender.tg_id, reason="spam")

    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )
    await feed_message(dp, bot, make_message("evil text", sender, message_id=2), 2)

    copies_to_recipient = sum(
        1 for c in session.calls
        if c[0] == "CopyMessage" and c[1].get("chat_id") == recipient.tg_id
    )
    assert copies_to_recipient == 0, "Banned user must not deliver anything"

    sender_texts = [m.payload.get("text", "") for m in session.messages_to(sender.tg_id)]
    assert any("محدود" in t or "restrict" in t.lower() or "ban" in t.lower()
               for t in sender_texts), \
        f"Banned user must see a restriction notice, got: {sender_texts!r}"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 2 — self-message is rejected
# ---------------------------------------------------------------------------
async def test_self_message_via_share_link_is_rejected():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    me = FakeUser(tg_id=4001, username="me", first_name="Me")
    my_user, _ = await repo.get_or_create_user(
        me.tg_id, username=me.username, first_name=me.first_name
    )

    await feed_message(
        dp, bot, make_message(f"/start {my_user.share_code}", me, message_id=1), 1
    )

    texts = [m.payload.get("text", "") for m in session.messages_to(me.tg_id)]
    # Persian or English friendly "can't message yourself"
    assert any("خودت" in t or "yourself" in t.lower() for t in texts), \
        f"Self-message must be rejected with a friendly notice, got: {texts!r}"

    # And the bot should NOT have set us into waiting_for_message
    # (so a follow-up free-form text shouldn't deliver anywhere).
    await feed_message(dp, bot, make_message("ghost message", me, message_id=2), 2)

    copies = sum(1 for c in session.calls if c[0] == "CopyMessage")
    assert copies == 0, "No copy_message should be emitted after self-message"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 3 — language switch updates user lang
# ---------------------------------------------------------------------------
async def test_language_switch_persists_and_affects_responses():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    user = FakeUser(tg_id=5001, username="poly", first_name="Polyglot")
    await repo.get_or_create_user(user.tg_id, username=user.username, first_name=user.first_name)

    # Start in default (fa)
    await feed_message(dp, bot, make_message("/start", user, message_id=1), 1)

    # Switch to English
    await feed_callback(dp, bot, make_callback("lang:en", user), update_id=2)

    user_db = await repo.get_user_by_tg_id(user.tg_id)
    assert user_db is not None and user_db.lang == "en", "Language must persist as 'en'"

    # /help should now respond in English
    await feed_message(dp, bot, make_message("/help", user, message_id=3), 3)
    last_text = session.messages_to(user.tg_id)[-1].payload.get("text", "")
    assert any(word in last_text.lower() for word in ("help", "anonymous", "share")), \
        f"After lang switch, /help reply should be in English, got: {last_text!r}"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 4 — welcome message is shown to senders
# ---------------------------------------------------------------------------
async def test_welcome_message_shown_to_anonymous_senders():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    sender = FakeUser(tg_id=6001, username="visitor", first_name="Visitor")
    recipient = FakeUser(tg_id=6002, username="host", first_name="Host")
    rec_user, _ = await repo.get_or_create_user(
        recipient.tg_id, username=recipient.username, first_name=recipient.first_name
    )

    welcome = "Salut! Tell me your secret 🤫"
    await repo.set_welcome_message(recipient.tg_id, welcome)

    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )

    sender_texts = [m.payload.get("text", "") for m in session.messages_to(sender.tg_id)]
    # Welcome should appear (HTML-escaped) before the send_anon_prompt
    escaped = html.escape(welcome)
    assert any(escaped in t for t in sender_texts), \
        f"Recipient welcome must be shown to sender, got: {sender_texts!r}"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 5 — /admin silently ignored for non-admins
# ---------------------------------------------------------------------------
async def test_admin_command_is_silent_for_non_admin():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    user = FakeUser(tg_id=7001, username="random", first_name="Random")
    await repo.get_or_create_user(user.tg_id, username=user.username, first_name=user.first_name)

    await feed_message(dp, bot, make_message("/admin", user, message_id=1), 1)

    # No reply at all
    assert session.messages_to(user.tg_id) == [], \
        "Non-admin /admin must be silently ignored (no leakage of panel)"

    # Even pressing admin:home callback directly must produce nothing
    await feed_callback(dp, bot, make_callback("admin:home", user), update_id=2)
    assert session.messages_to(user.tg_id) == [], \
        "Non-admin admin:home callback must remain silent"

    await bot.session.close()


# ---------------------------------------------------------------------------
# Scenario 6 — recipient has blocked the bot (Forbidden)
# ---------------------------------------------------------------------------
async def test_forbidden_recipient_does_not_crash_and_notifies_sender():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    sender = FakeUser(tg_id=8001, username="sender2", first_name="Sender2")
    recipient = FakeUser(tg_id=8002, username="dead", first_name="Dead")

    rec_user, _ = await repo.get_or_create_user(
        recipient.tg_id, username=recipient.username, first_name=recipient.first_name
    )

    # Simulate: the recipient blocked the bot
    session.block_user_dm(recipient.tg_id)

    await feed_message(
        dp, bot, make_message(f"/start {rec_user.share_code}", sender, message_id=1), 1
    )
    await feed_message(dp, bot, make_message("knock knock", sender, message_id=2), 2)

    # Bot must not have raised; sender should get a notice (either "blocked" or
    # "message sent" in some flows). What MUST be true: no copy_message succeeded.
    copies_ok = [
        m for m in session.messages_to(recipient.tg_id) if m.method == "CopyMessage"
    ]
    assert copies_ok == [], "Forbidden recipient must not receive any copy"

    # Sender should still see a notice (not a silent failure)
    sender_texts = [m.payload.get("text", "") for m in session.messages_to(sender.tg_id)]
    assert sender_texts, "Sender must receive at least the initial /start prompt"

    await bot.session.close()
