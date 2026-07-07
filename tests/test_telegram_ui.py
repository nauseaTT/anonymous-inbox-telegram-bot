# Author: nauseatt
from aiogram.enums import ButtonStyle, ParseMode
from aiogram.types import LinkPreviewOptions

from bot.config import get_settings
from bot.utils.telegram_ui import bot_text_defaults, button_style, private_effect_kwargs
from main import build_bot


def test_button_style_mapping_is_telegram_native():
    assert button_style("primary") == ButtonStyle.PRIMARY
    assert button_style("success") == ButtonStyle.SUCCESS
    assert button_style("danger") == ButtonStyle.DANGER
    assert button_style("unknown") is None


def test_bot_text_defaults_enable_clean_preview_by_default():
    defaults = bot_text_defaults(chat_id=123)
    preview = defaults.get("link_preview_options")

    assert isinstance(preview, LinkPreviewOptions)
    assert preview.is_disabled is True


def test_private_effect_kwargs_respects_missing_effect_id():
    assert private_effect_kwargs(chat_id=123) == {}
    assert private_effect_kwargs(chat_id=None) == {}


async def test_build_bot_uses_html_defaults():
    bot = build_bot()
    settings = get_settings()

    assert bot.default.parse_mode == ParseMode.HTML
    assert bot.default.link_preview_is_disabled == settings.disable_link_previews
    assert bot.default.show_caption_above_media == settings.show_caption_above_media

    await bot.session.close()
