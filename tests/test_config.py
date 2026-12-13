import base64
import json

import pytest

import config


def test_client_platform_is_valid_base64_json() -> None:
    decoded = base64.b64decode(config.CLIENT_PLATFORM).decode("utf-8")
    payload = json.loads(decoded)
    assert isinstance(payload, dict)
    assert "platformType" in payload
    assert "platformOS" in payload


def test_currency_uuid_constants_are_non_empty() -> None:
    for const in (config.VP_CURRENCY_ID, config.RADIANITE_CURRENCY_ID, config.KC_CURRENCY_ID):
        assert isinstance(const, str)
        assert len(const.strip()) > 0


def test_validate_config_exits_when_token_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setattr(config, "AUTHORIZED_CHAT_ID", 123456)
    with pytest.raises(SystemExit) as exc_info:
        config.validate_config()
    assert exc_info.value.code == 1


def test_validate_config_exits_when_chat_id_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "dummy-token")
    monkeypatch.setattr(config, "AUTHORIZED_CHAT_ID", 0)
    with pytest.raises(SystemExit) as exc_info:
        config.validate_config()
    assert exc_info.value.code == 1


def test_validate_config_passes_when_both_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "dummy-token")
    monkeypatch.setattr(config, "AUTHORIZED_CHAT_ID", 123456)
    config.validate_config()
