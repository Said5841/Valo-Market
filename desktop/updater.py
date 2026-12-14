"""In-app GitHub Releases updater with SHA-256 verification for Windows & Linux."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from desktop import APP_VERSION

GITHUB_REPO = "Said5841/Valo-Market"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
ALLOWED_DOWNLOAD_PREFIX = f"https://github.com/{GITHUB_REPO}/"


def parse_version(version_str: str) -> tuple[int, ...]:
    """Parse a semantic version string such as 'v1.2.0' into a comparable integer tuple."""
    cleaned = str(version_str or "").strip().lstrip("vV")
    parts = re.findall(r"\d+", cleaned)
    return tuple(int(p) for p in parts) if parts else (0,)


def detect_install_mode(
    frozen: bool | None = None,
    executable: Path | None = None,
    platform: str | None = None,
) -> str:
    """Determine how the desktop app is installed so the updater picks the right artifact."""
    is_frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    if not is_frozen:
        return "source"

    plat = sys.platform if platform is None else platform
    exe = Path(sys.executable) if executable is None else Path(executable)

    if plat == "win32":
        if (exe.parent / "unins000.exe").exists():
            return "windows-setup"
        return "windows-portable"

    if plat.startswith("linux"):
        if exe.as_posix().startswith("/usr/"):
            return "linux-deb"
        return "linux-portable"

    return "manual"


def select_release_asset(
    assets: list[dict[str, Any]],
    install_mode: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Select the matching release asset and SHA256SUMS.txt entry for the current install mode."""
    target_names = {
        "windows-setup": "Valo-Market-Setup-Windows-x64.exe",
        "windows-portable": "Valo-Market-Windows-x64.exe",
        "linux-deb": "Valo-Market-Linux-x64.deb",
        "linux-portable": "Valo-Market-Linux-x64",
    }
    wanted = target_names.get(install_mode)
    asset_match: dict[str, Any] | None = None
    checksum_match: dict[str, Any] | None = None

    for asset in assets or []:
        name = str(asset.get("name") or "")
        if wanted and name == wanted:
            asset_match = asset
        elif name == "SHA256SUMS.txt":
            checksum_match = asset

    return asset_match, checksum_match


def verify_sha256(file_path: Path, sums_text: str, asset_name: str) -> bool:
    """Verify a downloaded file's SHA-256 digest against SHA256SUMS.txt."""
    expected_hash: str | None = None
    for line in str(sums_text or "").splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and parts[-1].lstrip("*") == asset_name:
            expected_hash = parts[0].lower()
            break

    if not expected_hash or len(expected_hash) != 64:
        return False

    digest = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest().lower() == expected_hash


def _http_get_bytes(url: str, timeout: int = 10) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"Valo-Market-Desktop/{APP_VERSION}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def check_for_updates(current_version: str = APP_VERSION) -> dict[str, Any]:
    """Check GitHub Releases for a newer version of Valo-Market Desktop."""
    install_mode = detect_install_mode()
    try:
        raw = _http_get_bytes(LATEST_RELEASE_API, timeout=8)
        release = json.loads(raw.decode("utf-8"))
        latest_tag = str(release.get("tag_name") or "").strip()
        release_url = str(release.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest")
        assets = release.get("assets") or []

        update_available = bool(latest_tag and parse_version(latest_tag) > parse_version(current_version))
        asset, checksum_asset = select_release_asset(assets, install_mode)

        return {
            "ok": True,
            "update_available": update_available,
            "current_version": current_version,
            "latest_version": latest_tag.lstrip("vV") or current_version,
            "release_url": release_url,
            "install_mode": install_mode,
            "asset_name": asset.get("name") if asset else None,
            "download_url": asset.get("browser_download_url") if asset else None,
            "checksum_url": checksum_asset.get("browser_download_url") if checksum_asset else None,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "code": "UPDATE_CHECK_FAILED",
            "message": str(exc),
            "current_version": current_version,
            "install_mode": install_mode,
        }


def download_and_apply_update(
    download_url: str,
    asset_name: str,
    checksum_url: str | None = None,
    install_mode: str | None = None,
    on_quit: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Download, SHA-256 verify, and apply an update for the current install mode."""
    mode = install_mode or detect_install_mode()
    if mode == "source":
        return {
            "ok": False,
            "code": "SOURCE_MODE",
            "message": "Running from source. Pull the latest changes via git or download a release from GitHub.",
        }

    if not str(download_url or "").startswith(ALLOWED_DOWNLOAD_PREFIX):
        return {
            "ok": False,
            "code": "INVALID_URL",
            "message": "Update download URL must point to the official Valo-Market GitHub repository.",
        }

    safe_name = Path(str(asset_name or "")).name
    if not safe_name:
        return {"ok": False, "code": "INVALID_ASSET", "message": "Missing release asset name."}

    update_dir = Path(tempfile.gettempdir()) / "Valo-Market-Update"
    update_dir.mkdir(parents=True, exist_ok=True)
    target_path = update_dir / safe_name

    try:
        data = _http_get_bytes(download_url, timeout=60)
        target_path.write_bytes(data)

        if checksum_url:
            if not str(checksum_url).startswith(ALLOWED_DOWNLOAD_PREFIX):
                target_path.unlink(missing_ok=True)
                return {"ok": False, "code": "INVALID_URL", "message": "Invalid checksum URL."}
            sums_text = _http_get_bytes(checksum_url, timeout=15).decode("utf-8", errors="replace")
            if not verify_sha256(target_path, sums_text, safe_name):
                target_path.unlink(missing_ok=True)
                return {
                    "ok": False,
                    "code": "CHECKSUM_MISMATCH",
                    "message": "SHA-256 verification failed. The downloaded update was discarded.",
                }
    except Exception as exc:  # noqa: BLE001
        target_path.unlink(missing_ok=True)
        return {"ok": False, "code": "DOWNLOAD_FAILED", "message": str(exc)}

    def _schedule_quit() -> None:
        if on_quit is not None:
            threading.Timer(0.6, on_quit).start()

    try:
        if mode == "windows-setup":
            subprocess.Popen([str(target_path), "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"])
            _schedule_quit()
            return {"ok": True, "action": "installer_launched", "path": str(target_path)}

        if mode == "windows-portable":
            current_exe = Path(sys.executable)
            bat_path = update_dir / "apply_update.bat"
            bat_content = (
                "@echo off\r\n"
                "timeout /t 2 /nobreak >nul\r\n"
                f'move /y "{target_path}" "{current_exe}" >nul\r\n'
                f'start "" "{current_exe}"\r\n'
                'del "%~f0"\r\n'
            )
            bat_path.write_text(bat_content, encoding="utf-8")
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.Popen(["cmd", "/c", str(bat_path)], creationflags=creation_flags)
            _schedule_quit()
            return {"ok": True, "action": "portable_replacing", "path": str(current_exe)}

        if mode == "linux-portable":
            current_bin = Path(sys.executable)
            target_path.chmod(0o755)
            os.replace(target_path, current_bin)
            return {"ok": True, "action": "linux_replaced", "path": str(current_bin)}

        if mode == "linux-deb":
            return {
                "ok": True,
                "action": "deb_downloaded",
                "path": str(target_path),
                "command": f"sudo apt install -y {target_path}",
            }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "code": "APPLY_FAILED", "message": str(exc)}

    return {"ok": False, "code": "UNSUPPORTED_MODE", "message": f"Unsupported install mode: {mode}"}
