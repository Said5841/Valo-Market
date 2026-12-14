"""System tray icon and 03:01 (00:01 UTC) daily store notification scheduler."""

from __future__ import annotations

import logging
import subprocess
import sys
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from desktop import APP_NAME
from desktop.settings import DesktopSettings, get_resource_path

logger = logging.getLogger("ValoMarketTray")


class TrayController:
    """Manages optional pystray system tray icon and daily 00:01 UTC store notifications."""

    def __init__(
        self,
        get_settings: Callable[[], DesktopSettings],
        get_daily_summary: Callable[[], tuple[str, str]],
        on_show_window: Callable[[], None],
        on_refresh_store: Callable[[], None],
        on_quit: Callable[[], None],
        icon_path: Path | None = None,
    ) -> None:
        self._get_settings = get_settings
        self._get_daily_summary = get_daily_summary
        self._on_show_window = on_show_window
        self._on_refresh_store = on_refresh_store
        self._on_quit = on_quit
        self._icon_path = icon_path or get_resource_path("desktop/ui/icon.ico")

        self._icon: Any = None
        self.tray_available = False
        self.is_quitting = False
        self._stop_event = threading.Event()
        self._scheduler_thread: threading.Thread | None = None
        self._last_notified_date: str | None = None

    def _load_tray_image(self) -> Any:
        from PIL import Image, ImageDraw

        if self._icon_path.exists():
            try:
                return Image.open(self._icon_path)
            except OSError:
                pass

        img = Image.new("RGBA", (64, 64), (15, 25, 35, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, 54, 54], fill=(255, 70, 85, 255))
        return img

    def start(self) -> None:
        """Start the system tray icon (if supported) and the daily notification scheduler."""
        try:
            import pystray

            image = self._load_tray_image()
            menu = pystray.Menu(
                pystray.MenuItem("Valo-Market", lambda _icon, _item: self._on_show_window(), default=True),
                pystray.MenuItem("Check Store", lambda _icon, _item: self._trigger_check_store()),
                pystray.MenuItem("Quit", lambda _icon, _item: self.quit_app()),
            )
            self._icon = pystray.Icon(APP_NAME, image, APP_NAME, menu)
            self._icon.run_detached()
            self.tray_available = True
        except Exception as exc:
            logger.debug(f"System tray unavailable: {exc}")
            self._icon = None
            self.tray_available = False

        if self._scheduler_thread is None or not self._scheduler_thread.is_alive():
            self._stop_event.clear()
            self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self._scheduler_thread.start()

    def _trigger_check_store(self) -> None:
        self._on_show_window()
        self._on_refresh_store()

    def stop(self) -> None:
        self._stop_event.set()
        if self._icon is not None:
            try:
                self._icon.stop()
            except Exception:
                pass
            self._icon = None

    def quit_app(self) -> None:
        self.is_quitting = True
        self.stop()
        self._on_quit()

    def handle_window_closing(self) -> bool:
        """Hide window to tray when enabled; return True to allow real exit."""
        if self.is_quitting or not self._get_settings().minimize_to_tray or not self.tray_available:
            self.stop()
            return True
        return False

    def notify(self, title: str, message: str) -> bool:
        """Show a desktop notification across Windows and Linux."""
        if sys.platform.startswith("linux"):
            try:
                subprocess.run(
                    ["notify-send", "-a", APP_NAME, title, message],
                    check=False,
                    timeout=5,
                )
                return True
            except Exception:
                pass

        if self._icon is not None:
            try:
                self._icon.notify(message, title)
                return True
            except Exception as exc:
                logger.debug(f"Tray notification failed: {exc}")
        return False

    def check_daily_notification_tick(self, now_utc: datetime | None = None) -> bool:
        """Check whether the 00:01 UTC (03:01 TR) daily store notification should fire."""
        if not self._get_settings().daily_notify:
            return False

        now = now_utc or datetime.now(UTC)
        today_key = now.strftime("%Y-%m-%d")
        if now.hour == 0 and now.minute == 1 and self._last_notified_date != today_key:
            self._last_notified_date = today_key
            try:
                title, body = self._get_daily_summary()
                return self.notify(title, body)
            except Exception as exc:
                logger.debug(f"Daily store summary failed: {exc}")
        return False

    def _scheduler_loop(self) -> None:
        while not self._stop_event.wait(30):
            self.check_daily_notification_tick()
