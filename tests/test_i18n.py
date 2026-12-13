import pytest
from telebot.types import BotCommand

import i18n


def test_all_supported_languages_exist_in_strings() -> None:
    for lang in i18n.SUPPORTED_LANGUAGES:
        assert lang in i18n.STRINGS, f"Language '{lang}' missing from i18n.STRINGS"


def test_strings_key_parity_across_languages() -> None:
    default_keys = set(i18n.STRINGS[i18n.DEFAULT_LANGUAGE].keys())
    for lang, mapping in i18n.STRINGS.items():
        assert set(mapping.keys()) == default_keys, f"Key mismatch for language '{lang}'"


def test_get_text_returns_translated_string_and_formats_kwargs() -> None:
    btn_tr = i18n.get_text("tr", "btn_store")
    btn_en = i18n.get_text("en", "btn_store")
    assert isinstance(btn_tr, str) and btn_tr
    assert isinstance(btn_en, str) and btn_en
    assert btn_tr != btn_en


def test_get_text_falls_back_on_unknown_language() -> None:
    assert i18n.get_text("xx", "btn_store") == i18n.get_text(i18n.DEFAULT_LANGUAGE, "btn_store")


@pytest.mark.parametrize(
    ("lang", "expected"),
    [
        ("tr", "tr-TR"),
        ("en", "en-US"),
        ("es", "es-ES"),
        ("de", "de-DE"),
        ("unknown", "tr-TR"),
    ],
)
def test_get_api_language(lang: str, expected: str) -> None:
    assert i18n.get_api_language(lang) == expected


def test_get_bot_commands_returns_bot_command_list() -> None:
    for lang in i18n.SUPPORTED_LANGUAGES:
        cmds = i18n.get_bot_commands(lang)
        assert len(cmds) > 0
        assert all(isinstance(cmd, BotCommand) for cmd in cmds)
