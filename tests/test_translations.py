# Author: nauseatt
from bot.locales.translations import t


def test_translation_fallbacks_to_persian():
    assert t("btn_help", lang="xx") == "❓ راهنما"


def test_translation_formats_values():
    text = t("your_share_link", lang="en", link="https://t.me/test")
    assert "https://t.me/test" in text
    assert "Your anonymous share link is ready" in text
