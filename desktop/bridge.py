"""Python <-> JavaScript RPC bridge for the Valo-Market desktop application."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from dataclasses import asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from desktop import APP_VERSION
from desktop.settings import (
    DEFAULT_LANGUAGE,
    DEFAULT_THEME,
    SUPPORTED_DESKTOP_LANGUAGES,
    SUPPORTED_THEMES,
    DesktopSettings,
    get_app_data_dir,
    load_settings,
    save_settings,
)
from desktop.updater import check_for_updates as _check_updates_api
from desktop.updater import download_and_apply_update as _apply_update_api
from riot_auth import RiotAuthClient, RiotAuthError
from valorant_store import ValorantStoreClient


def _error_response(exc: Exception) -> dict[str, Any]:
    message = str(exc)
    if isinstance(exc, RiotAuthError):
        return {"ok": False, "code": "AUTH_EXPIRED", "message": message}
    lower = message.lower()
    if "404" in lower and ("store" in lower or "mağaza" in lower or "magaza" in lower):
        return {"ok": False, "code": "NO_PROFILE", "message": message}
    return {"ok": False, "code": "ERROR", "message": message}


class DesktopApi:
    """Exposed to pywebview as ``window.pywebview.api``."""

    def __init__(
        self,
        data_dir: Path | None = None,
        auth_client: RiotAuthClient | None = None,
        store_client: ValorantStoreClient | None = None,
    ) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else get_app_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.settings: DesktopSettings = load_settings(self.data_dir)

        self.auth_client = auth_client or RiotAuthClient(
            cookies_path=self.data_dir / "cookies.json",
            tokens_path=self.data_dir / "tokens.json",
        )
        self.store_client = store_client or ValorantStoreClient(
            auth_client=self.auth_client,
            language=self.settings.api_language,
            cache_dir=self.data_dir / "cache",
        )
        self._main_window: Any = None
        self._tray: Any = None
        self._on_quit_callback: Any = None
        self._login_lock = threading.Lock()
        self._login_active = False

        # Smart in-memory caches so tab switches & language changes stay instant
        self._store_cache: dict[str, dict[str, Any]] = {}
        self._last_store_data: dict[str, Any] | None = None
        self._loadout_cache: dict[str, dict[str, Any]] = {}
        self._raw_loadout_data: dict[str, Any] | None = None
        self._collection_cache: dict[str, dict[str, Any]] = {}
        self._cached_owned_item_ids: list[str] | None = None
        self._prewarm_started = False

    def _clear_caches(self) -> None:
        self._store_cache.clear()
        self._last_store_data = None
        self._loadout_cache.clear()
        self._raw_loadout_data = None
        self._collection_cache.clear()
        self._cached_owned_item_ids = None

    def _start_catalog_prewarm(self) -> None:
        """Warm weapons & buddies disk/memory caches for all languages in the background once."""
        if self._prewarm_started:
            return
        self._prewarm_started = True
        cache_dir = getattr(self.store_client, "cache_dir", None)
        if cache_dir is None:
            return

        def _worker() -> None:
            for api_lang in SUPPORTED_DESKTOP_LANGUAGES.values():
                try:
                    if api_lang in ValorantStoreClient._shared_weapons_caches and api_lang in ValorantStoreClient._shared_buddies_caches:
                        continue
                    warmer = ValorantStoreClient(
                        auth_client=self.auth_client,
                        language=api_lang,
                        cache_dir=cache_dir,
                    )
                    warmer._get_weapons_data()
                    warmer._get_buddies_data()
                except Exception:
                    continue

        threading.Thread(target=_worker, daemon=True).start()

    def attach_window(self, window: Any) -> None:
        self._main_window = window

    def attach_tray(self, tray: Any, on_quit: Any = None) -> None:
        self._tray = tray
        self._on_quit_callback = on_quit

    def _notify_main(self, callback_name: str, payload: str | None = None) -> None:
        if self._main_window is None:
            return
        try:
            if payload is None:
                js = f"window.{callback_name} && window.{callback_name}()"
            else:
                js = f"window.{callback_name} && window.{callback_name}({json.dumps(payload)})"
            self._main_window.evaluate_js(js)
        except Exception:
            pass

    def get_initial_state(self) -> dict[str, Any]:
        return {
            "ok": True,
            "version": APP_VERSION,
            "language": self.settings.language,
            "theme": self.settings.theme,
            "minimize_to_tray": self.settings.minimize_to_tray,
            "daily_notify": self.settings.daily_notify,
            "authenticated": bool(self.auth_client.has_saved_tokens()),
            "auth_url": self.auth_client.get_browser_auth_url(),
            "data_dir": str(self.data_dir),
            "platform": sys.platform,
        }

    def set_language(self, lang: str) -> dict[str, Any]:
        normalized = str(lang or "").strip().lower()
        if normalized not in SUPPORTED_DESKTOP_LANGUAGES:
            normalized = DEFAULT_LANGUAGE
        self.settings = DesktopSettings(
            language=normalized,
            theme=self.settings.theme,
            minimize_to_tray=self.settings.minimize_to_tray,
            daily_notify=self.settings.daily_notify,
        )
        save_settings(self.settings, self.data_dir)
        self.store_client.language = self.settings.api_language
        return {
            "ok": True,
            "language": normalized,
            "api_language": self.settings.api_language,
        }

    def set_theme(self, theme: str) -> dict[str, Any]:
        normalized = str(theme or "").strip().lower()
        if normalized not in SUPPORTED_THEMES:
            normalized = DEFAULT_THEME
        self.settings = DesktopSettings(
            language=self.settings.language,
            theme=normalized,
            minimize_to_tray=self.settings.minimize_to_tray,
            daily_notify=self.settings.daily_notify,
        )
        save_settings(self.settings, self.data_dir)
        return {"ok": True, "theme": normalized}

    def set_preferences(
        self,
        minimize_to_tray: bool | None = None,
        daily_notify: bool | None = None,
    ) -> dict[str, Any]:
        self.settings = DesktopSettings(
            language=self.settings.language,
            theme=self.settings.theme,
            minimize_to_tray=self.settings.minimize_to_tray if minimize_to_tray is None else bool(minimize_to_tray),
            daily_notify=self.settings.daily_notify if daily_notify is None else bool(daily_notify),
        )
        save_settings(self.settings, self.data_dir)
        return {
            "ok": True,
            "minimize_to_tray": self.settings.minimize_to_tray,
            "daily_notify": self.settings.daily_notify,
        }

    def check_for_updates(self) -> dict[str, Any]:
        return _check_updates_api(APP_VERSION)

    def install_update(
        self,
        download_url: str,
        asset_name: str,
        checksum_url: str | None = None,
        install_mode: str | None = None,
    ) -> dict[str, Any]:
        quit_fn = self._tray.quit_app if self._tray is not None else self._on_quit_callback
        return _apply_update_api(
            download_url=download_url,
            asset_name=asset_name,
            checksum_url=checksum_url,
            install_mode=install_mode,
            on_quit=quit_fn,
        )

    def get_daily_notification_summary(self) -> tuple[str, str]:
        titles = {
            "tr": "Valo-Market — Yeni Günlük Mağaza",
            "en": "Valo-Market — New Daily Store",
            "es": "Valo-Market — Nueva Tienda Diaria",
            "de": "Valo-Market — Neuer Täglicher Shop",
        }
        fallbacks = {
            "tr": "Günlük mağazan yenilendi! Görmek için Valo-Market'i aç.",
            "en": "Your daily Valorant store has refreshed! Open Valo-Market to inspect.",
            "es": "¡Tu tienda diaria se ha renovado! Abre Valo-Market para verla.",
            "de": "Dein täglicher Shop wurde aktualisiert! Öffne Valo-Market.",
        }
        lang = self.settings.language
        title = titles.get(lang, titles["en"])
        if not self.auth_client.has_saved_tokens():
            return title, fallbacks.get(lang, fallbacks["en"])
        res = self.get_store_data(force=True)
        if res.get("ok") and res.get("data", {}).get("items"):
            names = [f"{it['name']} ({it.get('price') or '?'} VP)" for it in res["data"]["items"][:4]]
            return title, " • ".join(names)
        return title, fallbacks.get(lang, fallbacks["en"])

    def send_test_notification(self) -> dict[str, Any]:
        if self._tray is None:
            return {"ok": False, "code": "TRAY_UNAVAILABLE", "message": "System tray is not active."}
        titles = {
            "tr": "Valo-Market Bildirim Testi",
            "en": "Valo-Market Notification Test",
            "es": "Valo-Market Prueba de Notificación",
            "de": "Valo-Market Benachrichtigungstest",
        }
        bodies = {
            "tr": "03:01 günlük mağaza bildirimleri bu şekilde görünecek.",
            "en": "Daily store notifications at 00:01 UTC will look like this.",
            "es": "Así se verán las notificaciones diarias de la tienda.",
            "de": "So sehen tägliche Shop-Benachrichtigungen aus.",
        }
        lang = self.settings.language
        sent = self._tray.notify(titles.get(lang, titles["en"]), bodies.get(lang, bodies["en"]))
        return {"ok": sent}

    def open_riot_login(self) -> dict[str, Any]:
        """Open a dedicated Riot Sign-On window and capture the OAuth redirect automatically."""
        with self._login_lock:
            if self._login_active:
                return {"ok": True, "already_open": True}
            self._login_active = True

        try:
            import webview

            auth_url = self.auth_client.get_browser_auth_url()
            login_window = webview.create_window(
                "Riot Sign-On — Valo-Market",
                url=auth_url,
                width=520,
                height=740,
                resizable=True,
                background_color="#0b0e14",
            )
        except Exception as exc:
            with self._login_lock:
                self._login_active = False
            return _error_response(exc)

        def _watch_login() -> None:
            captured_url: str | None = None
            try:
                while True:
                    time.sleep(0.25)
                    try:
                        current_url = login_window.get_current_url() or ""
                    except Exception:
                        break
                    if "playvalorant.com/opt_in" in current_url and "access_token=" in current_url:
                        captured_url = current_url
                        break
                try:
                    login_window.destroy()
                except Exception:
                    pass

                if captured_url:
                    self._clear_caches()
                    self.auth_client.authenticate_with_redirect_url(captured_url)
                    self._notify_main("__onRiotLoginSuccess")
            except Exception as exc:
                self._notify_main("__onRiotLoginError", str(exc))
            finally:
                with self._login_lock:
                    self._login_active = False

        threading.Thread(target=_watch_login, daemon=True).start()
        return {"ok": True, "opened": True}

    def submit_redirect_url(self, redirect_url: str) -> dict[str, Any]:
        try:
            tokens = self.auth_client.authenticate_with_redirect_url(redirect_url)
            self._clear_caches()
            return {"ok": True, "puuid": tokens.puuid}
        except Exception as exc:
            return _error_response(exc)

    def logout(self) -> dict[str, Any]:
        try:
            self.auth_client.clear_session()
            self._clear_caches()
            return {"ok": True}
        except Exception as exc:
            return _error_response(exc)

    def _relocalize_store_snapshot(self, base_data: dict[str, Any]) -> dict[str, Any]:
        """Re-localize cached store UUIDs using bulk weapons cache without hitting Riot APIs."""
        data = copy.deepcopy(base_data)
        weapons_cache = self.store_client._get_weapons_data()
        skin_map = weapons_cache.get("skin_map", {}) if isinstance(weapons_cache, dict) else {}

        for item in data.get("items") or []:
            info = skin_map.get(str(item.get("uuid", "")).lower())
            if info and info.get("skin"):
                item["name"] = info["skin"]
                if info.get("icon"):
                    item["icon_url"] = info["icon"]

        for item in data.get("night_market") or []:
            info = skin_map.get(str(item.get("uuid", "")).lower())
            if info and info.get("skin"):
                item["name"] = info["skin"]
                if info.get("icon"):
                    item["icon_url"] = info["icon"]

        bundle = data.get("bundle")
        if bundle and bundle.get("uuid"):
            try:
                b_name, b_icon = self.store_client._get_bundle_details(bundle["uuid"])
                if b_name:
                    bundle["name"] = b_name
                if b_icon:
                    bundle["icon_url"] = b_icon
            except Exception:
                pass

        for acc in data.get("accessory_store") or []:
            type_id = acc.get("item_type_id") or ""
            item_uuid = acc.get("uuid") or ""
            if type_id and item_uuid:
                try:
                    t_name, a_name, a_icon = self.store_client._get_accessory_details(type_id, item_uuid)
                    if t_name:
                        acc["item_type_name"] = t_name
                    if a_name:
                        acc["name"] = a_name
                    if a_icon is not None:
                        acc["icon_url"] = a_icon
                except Exception:
                    pass

        return data

    def get_store_data(self, force: bool = False) -> dict[str, Any]:
        lang = self.settings.language
        try:
            if not force and lang in self._store_cache:
                return {"ok": True, "data": self._store_cache[lang], "cached": True}

            if not force and self._last_store_data is not None:
                localized = self._relocalize_store_snapshot(self._last_store_data)
                self._store_cache[lang] = localized
                return {"ok": True, "data": localized, "cached": True}

            result = self.store_client.fetch_daily_store()
            player_name = ""
            cached = self.auth_client._load_cached_tokens()
            if cached and cached.id_token:
                player_name = self.store_client._decode_player_name(cached.id_token)
            data = {
                "player_name": player_name,
                "shard": result.shard,
                "remaining_seconds": result.remaining_seconds,
                "accessory_remaining_seconds": result.accessory_remaining_seconds,
                "items": [asdict(item) for item in result.items],
                "wallet": asdict(result.wallet) if result.wallet else None,
                "bundle": asdict(result.bundle) if result.bundle else None,
                "night_market": (
                    [asdict(item) for item in result.night_market]
                    if result.night_market is not None
                    else None
                ),
                "accessory_store": (
                    [asdict(item) for item in result.accessory_store]
                    if result.accessory_store is not None
                    else None
                ),
            }
            self._store_cache.clear()
            self._last_store_data = copy.deepcopy(data)
            self._store_cache[lang] = data
            self._start_catalog_prewarm()
            return {"ok": True, "data": data, "cached": False}
        except RiotAuthError as exc:
            self.auth_client.clear_session()
            self._clear_caches()
            return _error_response(exc)
        except Exception as exc:
            return _error_response(exc)

    def get_loadout_data(self, force: bool = False) -> dict[str, Any]:
        lang = self.settings.language
        try:
            if not force and lang in self._loadout_cache:
                return {"ok": True, "data": self._loadout_cache[lang], "cached": True}

            if not force and self._raw_loadout_data is not None:
                result = self.store_client.localize_loadout(self._raw_loadout_data)
                data = asdict(result)
                self._loadout_cache[lang] = data
                return {"ok": True, "data": data, "cached": True}

            if force:
                self._loadout_cache.clear()
                self._raw_loadout_data = None

            raw = self.store_client.fetch_raw_loadout()
            if isinstance(raw, dict) and "guns" in raw:
                self._raw_loadout_data = raw
                result = self.store_client.localize_loadout(raw)
            else:
                result = self.store_client.fetch_player_loadout()

            data = asdict(result)
            self._loadout_cache[lang] = data
            return {"ok": True, "data": data, "cached": False}
        except RiotAuthError as exc:
            self.auth_client.clear_session()
            self._clear_caches()
            return _error_response(exc)
        except Exception as exc:
            return _error_response(exc)

    def _format_collection(self, grouped: dict[str, list[str]]) -> dict[str, Any]:
        weapons = []
        total_skins = 0
        for weapon_name in sorted(grouped.keys()):
            skins = sorted(grouped[weapon_name])
            total_skins += len(skins)
            weapons.append({"weapon": weapon_name, "skins": skins, "count": len(skins)})
        return {"weapons": weapons, "total_skins": total_skins}

    def get_collection_data(self, force: bool = False) -> dict[str, Any]:
        lang = self.settings.language
        try:
            if not force and lang in self._collection_cache:
                return {"ok": True, "data": self._collection_cache[lang], "cached": True}

            if force or self._cached_owned_item_ids is None:
                if force:
                    self._collection_cache.clear()
                item_ids = self.store_client.fetch_owned_skin_ids()
                if isinstance(item_ids, list):
                    self._cached_owned_item_ids = item_ids
                    grouped = self.store_client.group_owned_skins(item_ids)
                else:
                    grouped = self.store_client.fetch_owned_skins()
            else:
                grouped = self.store_client.group_owned_skins(self._cached_owned_item_ids)

            data = self._format_collection(grouped)
            self._collection_cache[lang] = data
            return {"ok": True, "data": data, "cached": not force and self._cached_owned_item_ids is not None}
        except RiotAuthError as exc:
            self.auth_client.clear_session()
            self._clear_caches()
            return _error_response(exc)
        except Exception as exc:
            return _error_response(exc)

    def read_clipboard_text(self) -> dict[str, Any]:
        """Read plain text from the system clipboard without browser prompts or CMD flashes."""
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                cf_unicode_text = 13
                user32 = ctypes.windll.user32
                kernel32 = ctypes.windll.kernel32
                user32.OpenClipboard.argtypes = [wintypes.HWND]
                user32.OpenClipboard.restype = wintypes.BOOL
                user32.GetClipboardData.argtypes = [wintypes.UINT]
                user32.GetClipboardData.restype = wintypes.HANDLE
                user32.CloseClipboard.argtypes = []
                user32.CloseClipboard.restype = wintypes.BOOL
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.restype = wintypes.BOOL

                if not user32.OpenClipboard(None):
                    return {"ok": False, "code": "CLIPBOARD_BUSY", "message": "Clipboard is currently busy."}
                try:
                    handle = user32.GetClipboardData(cf_unicode_text)
                    if not handle:
                        return {"ok": False, "code": "CLIPBOARD_EMPTY", "message": "Clipboard is empty."}
                    ptr = kernel32.GlobalLock(handle)
                    if not ptr:
                        return {"ok": False, "code": "CLIPBOARD_EMPTY", "message": "Could not read clipboard text."}
                    try:
                        text = ctypes.wstring_at(ptr)
                    finally:
                        kernel32.GlobalUnlock(handle)
                    return {"ok": True, "text": text.strip()}
                finally:
                    user32.CloseClipboard()
            except Exception as exc:
                return _error_response(exc)

        commands = (["pbpaste"],) if sys.platform == "darwin" else (
            ["wl-paste", "-n"],
            ["xclip", "-selection", "clipboard", "-o"],
            ["xsel", "-ob"],
        )
        for cmd in commands:
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=True)
                return {"ok": True, "text": proc.stdout.strip()}
            except Exception:
                continue

        return {"ok": False, "code": "CLIPBOARD_EMPTY", "message": "Clipboard is empty."}

    def open_external_url(self, url: str) -> dict[str, Any]:
        parsed = urlparse(str(url or "").strip())
        if parsed.scheme != "https" or not parsed.netloc:
            return {
                "ok": False,
                "code": "INVALID_URL",
                "message": "Only valid https:// URLs can be opened.",
            }
        try:
            webbrowser.open(parsed.geturl())
            return {"ok": True}
        except Exception as exc:
            return _error_response(exc)

    def open_data_folder(self) -> dict[str, Any]:
        try:
            if sys.platform == "win32":
                os.startfile(str(self.data_dir))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(self.data_dir)])
            else:
                subprocess.Popen(["xdg-open", str(self.data_dir)])
            return {"ok": True}
        except Exception as exc:
            return _error_response(exc)
