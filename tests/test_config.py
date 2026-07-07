# Author: nauseatt
from bot.config import get_settings


def test_settings_are_telegram_first():
    settings = get_settings()
    assert settings.platform == "telegram"
    assert settings.api_base == "https://api.telegram.org"
    assert settings.share_link_prefix == f"https://t.me/{settings.bot_username}?start="
