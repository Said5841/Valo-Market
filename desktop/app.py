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
        background_color="#0f1923",
    )
    api.attach_window(window)

    if sys.platform == "win32":
        webview.start(gui="edgechromium")
    else:
        webview.start()


if __name__ == "__main__":
    main()
