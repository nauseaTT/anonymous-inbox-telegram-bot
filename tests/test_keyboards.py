# Author: nauseatt
from aiogram.types import CopyTextButton

from bot.keyboards import anon_message_actions_kb, main_menu_kb, share_link_kb


def test_main_menu_has_admin_button_for_admins():
    kb = main_menu_kb(lang="fa", is_admin=True)
    texts = [button.text for row in kb.inline_keyboard for button in row]
    assert any("پنل ادمین" in text for text in texts)


def test_share_link_keyboard_has_copy_and_open_buttons():
    link = "https://t.me/HiddenChatBot?start=abc123"
    kb = share_link_kb(link=link, lang="en")
    buttons = [button for row in kb.inline_keyboard for button in row]

    copy_button = next(button for button in buttons if button.copy_text is not None)
    open_button = next(button for button in buttons if button.url is not None)

    assert isinstance(copy_button.copy_text, CopyTextButton)
    assert copy_button.copy_text.text == link
    assert open_button.url == link
    assert copy_button.style == "success"
    assert open_button.style == "primary"


def test_anon_message_keyboard_uses_colored_buttons():
    kb = anon_message_actions_kb(
        message_db_id=10,
        sender_id=20,
        lang="en",
        is_admin_recipient=True,
        promo_text="Visit channel",
        promo_url="https://t.me/example",
        seen_already=False,
    )
    buttons = [button for row in kb.inline_keyboard for button in row]
    style_map = {button.text: button.style for button in buttons}

    assert style_map["💬 Reply"] == "primary"
    assert style_map["🚫 Block"] == "danger"
    assert style_map["Seen 👀"] == "success"
    assert style_map["👁 Reveal"] == "danger"
