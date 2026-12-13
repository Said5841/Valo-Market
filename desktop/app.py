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


if __name__ == "__main__":
    main()
