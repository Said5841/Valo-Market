from __future__ import annotations

import re
from datetime import UTC
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from desktop.bridge import DesktopApi
from desktop.settings import (
    DEFAULT_LANGUAGE,
    SUPPORTED_DESKTOP_LANGUAGES,
    DesktopSettings,
    get_app_data_dir,
    load_settings,
    save_settings,
)
from riot_auth import RiotAuthError, RiotTokens
from valorant_store import (
    AccessoryItem,
    BundleInfo,
    EquippedGun,
    NightMarketItem,
    PlayerLoadoutResult,
    StoreItem,
    StoreResult,
    WalletInfo,
)


def _make_api(tmp_path: Path) -> tuple[DesktopApi, MagicMock, MagicMock]:
    auth = MagicMock()
    auth.has_saved_tokens.return_value = True
    auth.get_browser_auth_url.return_value = "https://auth.riotgames.com/authorize?test=1"
    auth._load_cached_tokens.return_value = None

    store = MagicMock()
    store.language = "tr-TR"
    api = DesktopApi(data_dir=tmp_path, auth_client=auth, store_client=store)
    return api, auth, store


def test_settings_defaults_and_persistence(tmp_path: Path) -> None:
    defaults = load_settings(tmp_path)
    assert defaults.language == DEFAULT_LANGUAGE
    assert defaults.theme == "dark"
    saved = save_settings(DesktopSettings(language="en", theme="light"), tmp_path)
    assert saved.exists()
    loaded = load_settings(tmp_path)
    assert loaded.language == "en"
    assert loaded.theme == "light"
    assert loaded.api_language == "en-US"


def test_settings_recovers_from_invalid_json_and_language(tmp_path: Path) -> None:
    (tmp_path / "settings.json").write_text("{broken", encoding="utf-8")
    assert load_settings(tmp_path).language == DEFAULT_LANGUAGE
    assert load_settings(tmp_path).theme == "dark"

    (tmp_path / "settings.json").write_text('{"language": "jp", "theme": "neon"}', encoding="utf-8")
    loaded = load_settings(tmp_path)
    assert loaded.language == DEFAULT_LANGUAGE
    assert loaded.theme == "dark"


def test_theme_and_language_preserve_each_other(tmp_path: Path) -> None:
    api, _, _ = _make_api(tmp_path)
    assert api.set_theme("light") == {"ok": True, "theme": "light"}
    assert api.set_language("en")["language"] == "en"
    loaded = load_settings(tmp_path)
    assert loaded.theme == "light"
    assert loaded.language == "en"
    assert api.get_initial_state()["theme"] == "light"


def test_app_data_dir_env_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "custom_data"
    monkeypatch.setenv("VALO_MARKET_DATA_DIR", str(target))
    resolved = get_app_data_dir()
    assert resolved == target
    assert target.exists()


def test_initial_state_and_language_switch(tmp_path: Path) -> None:
    api, auth, store = _make_api(tmp_path)
    state = api.get_initial_state()
    assert state["ok"] is True
    assert state["authenticated"] is True
    assert state["language"] == "tr"
    assert state["auth_url"].startswith("https://auth.riotgames.com/")

    res = api.set_language("de")
    assert res == {"ok": True, "language": "de", "api_language": "de-DE"}
    assert store.language == "de-DE"
    assert load_settings(tmp_path).language == "de"

    fallback = api.set_language("unknown")
    assert fallback["language"] == DEFAULT_LANGUAGE
    auth.has_saved_tokens.assert_called_once()


def test_submit_redirect_url_and_logout(tmp_path: Path) -> None:
    api, auth, _ = _make_api(tmp_path)
    auth.authenticate_with_redirect_url.return_value = RiotTokens("a", "b", "c", "puuid-123")
    res = api.submit_redirect_url("https://playvalorant.com/opt_in#access_token=a&id_token=b")
    assert res == {"ok": True, "puuid": "puuid-123"}

    auth.authenticate_with_redirect_url.side_effect = RiotAuthError("Invalid link")
    err = api.submit_redirect_url("bad")
    assert err["ok"] is False
    assert err["code"] == "AUTH_EXPIRED"

    assert api.logout() == {"ok": True}
    auth.clear_session.assert_called_once()


def test_get_store_data_serialization(tmp_path: Path) -> None:
    api, auth, store = _make_api(tmp_path)
    auth._load_cached_tokens.return_value = RiotTokens("a", "id-tok", "e", "p")
    store._decode_player_name.return_value = "Player#EUW"
    store.fetch_daily_store.return_value = StoreResult(
        items=[StoreItem(uuid="1", name="Reaver Vandal", icon_url="https://img/1.png", price=1775)],
        remaining_seconds=3600,
        wallet=WalletInfo(vp=2000, radianite=80, kingdom_credits=5000),
        bundle=BundleInfo(uuid="b1", name="Prime", icon_url="https://img/b.png", price=7100, remaining_seconds=7200),
        night_market=[
            NightMarketItem(
                uuid="nm1",
                name="Oni Phantom",
                icon_url="https://img/nm.png",
                original_price=1775,
                discounted_price=1242,
                discount_percent=30,
            )
        ],
        accessory_store=[
            AccessoryItem(uuid="a1", name="Card", item_type_name="Player Card", icon_url="https://img/a.png", price=4000)
        ],
        accessory_remaining_seconds=10000,
        shard="eu",
    )

    res = api.get_store_data()
    assert res["ok"] is True
    data = res["data"]
    assert data["player_name"] == "Player#EUW"
    assert data["shard"] == "eu"
    assert data["wallet"]["vp"] == 2000
    assert data["items"][0]["price"] == 1775
    assert data["bundle"]["name"] == "Prime"
    assert data["night_market"][0]["discount_percent"] == 30
    assert data["accessory_store"][0]["price"] == 4000


def test_get_loadout_and_collection_serialization(tmp_path: Path) -> None:
    api, _, store = _make_api(tmp_path)
    loadout_result = PlayerLoadoutResult(
        player_name="Player#TR1",
        account_level=150,
        player_card_name="Test Card",
        player_card_image="https://img/card.png",
        player_title="Legend",
        guns=[EquippedGun(weapon_name="Vandal", category="Rifle", skin_name="Prime Vandal", icon_url="https://img/v.png", charm_name="Gold")],
        total_owned_skins=42,
        shard="eu",
    )
    store.fetch_raw_loadout.return_value = {"guns": []}
    store.localize_loadout.return_value = loadout_result
    loadout = api.get_loadout_data()
    assert loadout["ok"] is True
    assert loadout["data"]["account_level"] == 150
    assert loadout["data"]["guns"][0]["weapon_name"] == "Vandal"

    # Switching language re-localizes cached raw loadout without calling fetch_raw_loadout again
    api.set_language("en")
    loadout_en = api.get_loadout_data(force=False)
    assert loadout_en["ok"] is True
    assert loadout_en["cached"] is True
    assert store.fetch_raw_loadout.call_count == 1
    assert store.localize_loadout.call_count == 2

    store.fetch_owned_skin_ids.return_value = ["id-1", "id-2", "id-3"]
    store.group_owned_skins.return_value = {
        "Vandal": ["Reaver Vandal", "Prime Vandal"],
        "Phantom": ["Oni Phantom"],
    }
    col = api.get_collection_data()
    assert col["ok"] is True
    assert col["data"]["total_skins"] == 3
    assert [w["weapon"] for w in col["data"]["weapons"]] == ["Phantom", "Vandal"]
    assert col["data"]["weapons"][1]["skins"] == ["Prime Vandal", "Reaver Vandal"]


def test_store_cache_and_instant_language_relocalization(tmp_path: Path) -> None:
    api, _, store = _make_api(tmp_path)
    store.fetch_daily_store.return_value = StoreResult(
        items=[StoreItem(uuid="vandal-1", name="Yağmacı Vandal", icon_url="https://img/tr.png", price=1775)],
        remaining_seconds=3600,
        wallet=WalletInfo(vp=1000, radianite=20, kingdom_credits=3000),
        bundle=BundleInfo(uuid="bundle-1", name="Türkçe Paket", icon_url="https://img/b.png", price=5100, remaining_seconds=7200),
        shard="eu",
    )
    store._get_weapons_data.return_value = {
        "weapon_map": {},
        "skin_map": {"vandal-1": {"skin": "Reaver Vandal", "icon": "https://img/en.png"}},
    }
    store._get_bundle_details.return_value = ("English Bundle", "https://img/b-en.png")

    first = api.get_store_data(force=False)
    second = api.get_store_data(force=False)
    assert first["ok"] is True
    assert second["cached"] is True
    assert store.fetch_daily_store.call_count == 1

    # Switching language re-localizes locally without calling fetch_daily_store again
    api.set_language("en")
    en_res = api.get_store_data(force=False)
    assert en_res["ok"] is True
    assert store.fetch_daily_store.call_count == 1
    assert en_res["data"]["items"][0]["name"] == "Reaver Vandal"
    assert en_res["data"]["bundle"]["name"] == "English Bundle"

    # Force refresh hits Riot store again
    forced = api.get_store_data(force=True)
    assert forced["ok"] is True
    assert forced["cached"] is False
    assert store.fetch_daily_store.call_count == 2


def test_collection_cache_and_logout_clears_caches(tmp_path: Path) -> None:
    api, _, store = _make_api(tmp_path)
    store.fetch_owned_skin_ids.return_value = ["s1", "s2"]
    store.group_owned_skins.side_effect = [
        {"Vandal": ["Yağmacı Vandal", "Asil Vandal"]},
        {"Vandal": ["Reaver Vandal", "Prime Vandal"]},
    ]

    first = api.get_collection_data(force=False)
    assert first["ok"] is True
    assert store.fetch_owned_skin_ids.call_count == 1

    # Switch language -> re-maps cached item IDs without calling Riot API
    api.set_language("en")
    second = api.get_collection_data(force=False)
    assert second["ok"] is True
    assert store.fetch_owned_skin_ids.call_count == 1
    assert second["data"]["weapons"][0]["skins"] == ["Prime Vandal", "Reaver Vandal"]

    # Logout clears caches
    api.logout()
    assert api._cached_owned_item_ids is None
    assert api._store_cache == {}
    assert api._collection_cache == {}
    assert api._raw_loadout_data is None


@pytest.mark.parametrize(
    ("type_id", "expected_path", "expected_label", "api_payload", "expected_icon"),
    [
        (
            "3f296c07-64c3-494c-923b-fe692a4fa1bd",
            "playercards",
            "Oyuncu Kartı",
            {"displayName": "Card A", "largeArt": "https://img/card.png"},
            "https://img/card.png",
        ),
        (
            "dd3bf334-87f3-40bd-b043-682a57a8dc3a",
            "buddies/levels",
            "Silah Uğurluğu",
            {"displayName": "Buddy A", "displayIcon": "https://img/buddy.png"},
            "https://img/buddy.png",
        ),
        (
            "d5f120f8-ff8c-4aac-92ea-f2b5acbe9475",
            "sprays",
            "Sprey",
            {"displayName": "Spray A", "fullTransparentIcon": "https://img/spray.png"},
            "https://img/spray.png",
        ),
        (
            "de7caa6b-adf7-4588-bbd1-143831e786c6",
            "playertitles",
            "Unvan",
            {"titleText": "Clutch"},
            "",
        ),
    ],
)
def test_accessory_details_uses_official_item_type_ids(
    type_id: str,
    expected_path: str,
    expected_label: str,
    api_payload: dict,
    expected_icon: str,
) -> None:
    from valorant_store import ValorantStoreClient

    ValorantStoreClient._accessory_cache.clear()
    client = ValorantStoreClient(auth_client=MagicMock(), language="tr-TR")
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"data": api_payload}
    client.session = MagicMock()
    client.session.get.return_value = mock_resp

    label, name, icon = client._get_accessory_details(type_id, "item-uuid-test")
    called_url = client.session.get.call_args[0][0]
    assert f"/v1/{expected_path}/item-uuid-test?language=tr-TR" in called_url
    assert label == expected_label
    assert name == (api_payload.get("displayName") or api_payload.get("titleText"))
    assert icon == expected_icon


def test_error_mapping(tmp_path: Path) -> None:
    api, auth, store = _make_api(tmp_path)

    store.fetch_daily_store.side_effect = RiotAuthError("expired")
    res = api.get_store_data()
    assert res["code"] == "AUTH_EXPIRED"
    auth.clear_session.assert_called_once()

    store.fetch_daily_store.side_effect = RuntimeError("Bu hesapta Valorant mağazası bulunamadı (HTTP 404).")
    assert api.get_store_data()["code"] == "NO_PROFILE"

    store.fetch_daily_store.side_effect = RuntimeError("Unexpected failure")
    assert api.get_store_data()["code"] == "ERROR"


def test_riot_auth_windowed_none_stdin_raises_auth_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from riot_auth import RiotAuthClient

    monkeypatch.setattr("riot_auth.sys.stdin", None)
    client = RiotAuthClient(
        cookies_path=tmp_path / "cookies.json",
        tokens_path=tmp_path / "tokens.json",
    )
    with pytest.raises(RiotAuthError):
        client.authenticate()


@pytest.mark.parametrize(
    "bad_url",
    [
        "file:///etc/passwd",
        "javascript:alert(1)",
        "http://example.com",
        "not-a-url",
        "",
    ],
)
def test_open_external_url_blocks_unsafe_schemes(tmp_path: Path, bad_url: str) -> None:
    api, _, _ = _make_api(tmp_path)
    res = api.open_external_url(bad_url)
    assert res["ok"] is False
    assert res["code"] == "INVALID_URL"


def test_open_external_url_allows_https(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    api, _, _ = _make_api(tmp_path)
    opened: list[str] = []
    monkeypatch.setattr("desktop.bridge.webbrowser.open", lambda url: opened.append(url))
    res = api.open_external_url("https://github.com/Said5841/Valo-Market")
    assert res == {"ok": True}
    assert opened == ["https://github.com/Said5841/Valo-Market"]


def test_desktop_i18n_js_key_parity() -> None:
    js_path = Path(__file__).resolve().parent.parent / "desktop" / "ui" / "i18n.js"
    content = js_path.read_text(encoding="utf-8")

    lang_blocks: dict[str, set[str]] = {}
    for lang in SUPPORTED_DESKTOP_LANGUAGES:
        match = re.search(rf"\b{lang}:\s*\{{(.*?)\n  \}}", content, re.DOTALL)
        assert match is not None, f"Language block '{lang}' not found in desktop/ui/i18n.js"
        keys = set(re.findall(r"^\s*([a-z0-9_]+):", match.group(1), re.MULTILINE))
        assert len(keys) > 20, f"Too few keys parsed for '{lang}'"
        lang_blocks[lang] = keys

    base_keys = lang_blocks[DEFAULT_LANGUAGE]
    for lang, keys in lang_blocks.items():
        assert keys == base_keys, f"Key mismatch in desktop/ui/i18n.js for '{lang}': diff={keys ^ base_keys}"


def test_updater_version_and_asset_selection(tmp_path: Path) -> None:
    import hashlib

    from desktop.updater import detect_install_mode, parse_version, select_release_asset, verify_sha256

    assert parse_version("v1.2.0") > parse_version("v1.1.4")
    assert parse_version("1.10.0") > parse_version("1.2.0")

    assert detect_install_mode(frozen=False) == "source"
    win_dir = tmp_path / "win"
    win_dir.mkdir()
    win_exe = win_dir / "Valo-Market.exe"
    assert detect_install_mode(frozen=True, executable=win_exe, platform="win32") == "windows-portable"
    (win_dir / "unins000.exe").write_text("", encoding="utf-8")
    assert detect_install_mode(frozen=True, executable=win_exe, platform="win32") == "windows-setup"
    assert detect_install_mode(frozen=True, executable=Path("/usr/bin/valo-market"), platform="linux") == "linux-deb"
    assert detect_install_mode(frozen=True, executable=Path("/home/u/Valo-Market-Linux-x64"), platform="linux") == "linux-portable"

    assets = [
        {"name": "Valo-Market-Setup-Windows-x64.exe", "browser_download_url": "https://github.com/Said5841/Valo-Market/releases/download/v1.2.0/Valo-Market-Setup-Windows-x64.exe"},
        {"name": "Valo-Market-Windows-x64.exe", "browser_download_url": "https://github.com/Said5841/Valo-Market/releases/download/v1.2.0/Valo-Market-Windows-x64.exe"},
        {"name": "SHA256SUMS.txt", "browser_download_url": "https://github.com/Said5841/Valo-Market/releases/download/v1.2.0/SHA256SUMS.txt"},
    ]
    asset, sums = select_release_asset(assets, "windows-setup")
    assert asset is not None and asset["name"] == "Valo-Market-Setup-Windows-x64.exe"
    assert sums is not None and sums["name"] == "SHA256SUMS.txt"

    sample = tmp_path / "Valo-Market-Setup-Windows-x64.exe"
    sample.write_bytes(b"valo-market-binary")
    good_hash = hashlib.sha256(b"valo-market-binary").hexdigest()
    assert verify_sha256(sample, f"{good_hash}  Valo-Market-Setup-Windows-x64.exe\n", "Valo-Market-Setup-Windows-x64.exe") is True
    assert verify_sha256(sample, f"{'0' * 64}  Valo-Market-Setup-Windows-x64.exe\n", "Valo-Market-Setup-Windows-x64.exe") is False


def test_tray_daily_notification_and_preferences(tmp_path: Path) -> None:
    from datetime import datetime

    from desktop.tray import TrayController

    api, _, _ = _make_api(tmp_path)
    res = api.set_preferences(minimize_to_tray=False, daily_notify=True)
    assert res == {"ok": True, "minimize_to_tray": False, "daily_notify": True}
    assert load_settings(tmp_path).minimize_to_tray is False

    notified: list[tuple[str, str]] = []
    tray = TrayController(
        get_settings=lambda: api.settings,
        get_daily_summary=lambda: ("Daily Store", "Prime Vandal (1775 VP)"),
        on_show_window=lambda: None,
        on_refresh_store=lambda: None,
        on_quit=lambda: None,
    )
    tray.notify = lambda title, body: notified.append((title, body)) or True  # type: ignore[method-assign]

    # Wrong minute -> does not fire
    assert tray.check_daily_notification_tick(datetime(2026, 12, 15, 0, 0, tzinfo=UTC)) is False
    # 00:01 UTC -> fires once
    assert tray.check_daily_notification_tick(datetime(2026, 12, 15, 0, 1, tzinfo=UTC)) is True
    # Same day second tick -> deduplicated
    assert tray.check_daily_notification_tick(datetime(2026, 12, 15, 0, 1, tzinfo=UTC)) is False
    assert notified == [("Daily Store", "Prime Vandal (1775 VP)")]
