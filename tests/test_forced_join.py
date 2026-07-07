# Author: nauseatt
from __future__ import annotations

from aiogram.exceptions import TelegramForbiddenError

from bot.database import repo
from bot.utils.forced_join import get_unjoined_sponsors
from tests.fake_bot import FakeUser, build_test_bot, build_test_dispatcher, feed_message, make_message


async def test_forced_join_fails_closed_when_member_check_errors():
    bot, session = build_test_bot()
    await repo.add_sponsor(chat_identifier="@mustjoin", title="Must Join", invite_link="https://t.me/mustjoin")

    session.set_chat_member_error(
        "@mustjoin",
        5551,
        TelegramForbiddenError(method="GetChatMember", message="Forbidden: bot is not admin"),
    )

    unjoined = await get_unjoined_sponsors(bot, 5551)
    assert len(unjoined) == 1
    assert unjoined[0].chat_identifier == "@mustjoin"

    await bot.session.close()


async def test_start_shows_forced_join_message_when_check_errors():
    bot, session = build_test_bot()
    dp = build_test_dispatcher()

    user = FakeUser(tg_id=5552, username="guest", first_name="Guest")
    await repo.add_sponsor(chat_identifier="@mustjoin", title="Must Join", invite_link="https://t.me/mustjoin")
    session.set_chat_member_error(
        "@mustjoin",
        user.tg_id,
        TelegramForbiddenError(method="GetChatMember", message="Forbidden: bot is not admin"),
    )

    await feed_message(dp, bot, make_message("/start", user, message_id=1), 1)

    texts = [m.payload.get("text", "") for m in session.messages_to(user.tg_id)]
    assert any("عضو کانال" in text or "join the channels" in text.lower() for text in texts)

    await bot.session.close()
