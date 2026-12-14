"""Entrypoint for the Valo-Market cross-platform desktop application."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running either as `python desktop/app.py` or frozen via PyInstaller.
if not getattr(sys, "frozen", False):
    repo_root = str(Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

import webview

from desktop import APP_NAME
from desktop.bridge import DesktopApi
from desktop.settings import get_resource_path
from desktop.tray import TrayController


def main() -> None:
    ui_index = get_resource_path("desktop/ui/index.html")
    api = DesktopApi()
    window = webview.create_window(
        APP_NAME,
        url=ui_index.as_uri(),
        js_api=api,
        width=1180,
        height=780,
        min_size=(920, 640),
        background_color="#0b0e14",
    )
    api.attach_window(window)

    def _show_window() -> None:
        try:
            window.show()
            window.restore()
        except Exception:
            pass

    def _refresh_from_tray() -> None:
        try:
            window.evaluate_js("window.__trayRefreshStore && window.__trayRefreshStore()")
        except Exception:
            pass

    def _quit_window() -> None:
        try:
            window.destroy()
        except Exception:
            pass

    tray = TrayController(
        get_settings=lambda: api.settings,
        get_daily_summary=api.get_daily_notification_summary,
        on_show_window=_show_window,
        on_refresh_store=_refresh_from_tray,
        on_quit=_quit_window,
    )
    api.attach_tray(tray, on_quit=_quit_window)

    def _on_closing() -> bool:
        allow_close = tray.handle_window_closing()
        if not allow_close:
            try:
                window.hide()
            except Exception:
                return True
        return allow_close

    window.events.closing += _on_closing
    tray.start()

    storage_dir = api.data_dir / "webview_profile"
    storage_dir.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, object] = {
        "private_mode": False,
        "storage_path": str(storage_dir),
    }
    if sys.platform == "win32":
        kwargs["gui"] = "edgechromium"

    try:
        webview.start(**kwargs)
    except TypeError:
        if sys.platform == "win32":
            webview.start(gui="edgechromium")
        else:
            webview.start()
    finally:
        tray.stop()


if __name__ == "__main__":
    main()
