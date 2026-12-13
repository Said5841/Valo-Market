"""Python <-> JavaScript RPC bridge for the Valo-Market desktop application."""

from __future__ import annotations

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
    SUPPORTED_DESKTOP_LANGUAGES,
    DesktopSettings,
    get_app_data_dir,
    load_settings,
    save_settings,
)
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
        )
        self._main_window: Any = None
        self._login_lock = threading.Lock()
        self._login_active = False

    def attach_window(self, window: Any) -> None:
        self._main_window = window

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
            "authenticated": bool(self.auth_client.has_saved_tokens()),
            "auth_url": self.auth_client.get_browser_auth_url(),
            "data_dir": str(self.data_dir),
            "platform": sys.platform,
        }

    def set_language(self, lang: str) -> dict[str, Any]:
        normalized = str(lang or "").strip().lower()
        if normalized not in SUPPORTED_DESKTOP_LANGUAGES:
            normalized = DEFAULT_LANGUAGE
        self.settings = DesktopSettings(language=normalized)
        save_settings(self.settings, self.data_dir)
        self.store_client.language = self.settings.api_language
        return {
            "ok": True,
            "language": normalized,
            "api_language": self.settings.api_language,
        }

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
                background_color="#0f1923",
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
            return {"ok": True, "puuid": tokens.puuid}
        except Exception as exc:
            return _error_response(exc)

    def logout(self) -> dict[str, Any]:
        try:
            self.auth_client.clear_session()
            return {"ok": True}
        except Exception as exc:
            return _error_response(exc)

    def get_store_data(self) -> dict[str, Any]:
        try:
            result = self.store_client.fetch_daily_store()
            player_name = ""
            cached = self.auth_client._load_cached_tokens()
            if cached and cached.id_token:
                player_name = self.store_client._decode_player_name(cached.id_token)
            return {
                "ok": True,
                "data": {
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
                },
            }
        except Exception as exc:
            return _error_response(exc)

    def get_loadout_data(self) -> dict[str, Any]:
        try:
            result = self.store_client.fetch_player_loadout()
            return {
                "ok": True,
                "data": asdict(result),
            }
        except Exception as exc:
            return _error_response(exc)

    def get_collection_data(self) -> dict[str, Any]:
        try:
            grouped = self.store_client.fetch_owned_skins()
            weapons = []
            total_skins = 0
            for weapon_name in sorted(grouped.keys()):
                skins = sorted(grouped[weapon_name])
                total_skins += len(skins)
                weapons.append({"weapon": weapon_name, "skins": skins, "count": len(skins)})
            return {
                "ok": True,
                "data": {
                    "weapons": weapons,
                    "total_skins": total_skins,
                },
            }
        except Exception as exc:
            return _error_response(exc)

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
                os.startfile(str(self.data_dir))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(self.data_dir)])
            else:
                subprocess.Popen(["xdg-open", str(self.data_dir)])
            return {"ok": True}
        except Exception as exc:
            return _error_response(exc)
