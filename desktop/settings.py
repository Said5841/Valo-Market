"""Cross-platform settings and resource path helpers for Valo-Market Desktop."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_DESKTOP_LANGUAGES = {
    "tr": "tr-TR",
    "en": "en-US",
    "es": "es-ES",
    "de": "de-DE",
}

SUPPORTED_THEMES = ("dark", "light")
DEFAULT_LANGUAGE = "tr"
DEFAULT_THEME = "dark"


def get_app_data_dir() -> Path:
    """Return a writable per-user data directory across Windows, Linux, and macOS."""
    override = os.getenv("VALO_MARKET_DATA_DIR", "").strip()
    if override:
        data_dir = Path(override)
    elif sys.platform == "win32":
        appdata = os.getenv("APPDATA", "").strip()
        base = Path(appdata) if appdata else (Path.home() / "AppData" / "Roaming")
        data_dir = base / "Valo-Market"
    elif sys.platform == "darwin":
        data_dir = Path.home() / "Library" / "Application Support" / "Valo-Market"
    else:
        xdg_config = os.getenv("XDG_CONFIG_HOME", "").strip()
        base = Path(xdg_config) if xdg_config else (Path.home() / ".config")
        data_dir = base / "valo-market"

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_resource_path(relative_path: str) -> Path:
    """Resolve bundled resources for both source runs and PyInstaller executables."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).resolve().parent.parent
    return base_dir / relative_path


@dataclass
class DesktopSettings:
    language: str = DEFAULT_LANGUAGE
    theme: str = DEFAULT_THEME
    minimize_to_tray: bool = True
    daily_notify: bool = True

    @property
    def api_language(self) -> str:
        return SUPPORTED_DESKTOP_LANGUAGES.get(self.language, SUPPORTED_DESKTOP_LANGUAGES[DEFAULT_LANGUAGE])


def _settings_file(data_dir: Path | None = None) -> Path:
    return (data_dir or get_app_data_dir()) / "settings.json"


def load_settings(data_dir: Path | None = None) -> DesktopSettings:
    """Load desktop preferences from disk, falling back to defaults on invalid data."""
    path = _settings_file(data_dir)
    if not path.exists():
        return DesktopSettings()

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return DesktopSettings()
        lang = str(raw.get("language", DEFAULT_LANGUAGE)).strip().lower()
        if lang not in SUPPORTED_DESKTOP_LANGUAGES:
            lang = DEFAULT_LANGUAGE
        theme = str(raw.get("theme", DEFAULT_THEME)).strip().lower()
        if theme not in SUPPORTED_THEMES:
            theme = DEFAULT_THEME
        minimize_to_tray = bool(raw.get("minimize_to_tray", True))
        daily_notify = bool(raw.get("daily_notify", True))
        return DesktopSettings(
            language=lang,
            theme=theme,
            minimize_to_tray=minimize_to_tray,
            daily_notify=daily_notify,
        )
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return DesktopSettings()


def save_settings(settings: DesktopSettings, data_dir: Path | None = None) -> Path:
    """Persist desktop preferences to disk."""
    target_dir = data_dir or get_app_data_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "settings.json"
    lang = settings.language if settings.language in SUPPORTED_DESKTOP_LANGUAGES else DEFAULT_LANGUAGE
    theme = settings.theme if settings.theme in SUPPORTED_THEMES else DEFAULT_THEME
    payload = {
        "language": lang,
        "theme": theme,
        "minimize_to_tray": bool(settings.minimize_to_tray),
        "daily_notify": bool(settings.daily_notify),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path
