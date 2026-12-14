"""Cross-platform PyInstaller build script for Valo-Market Desktop (Windows & Linux)."""

from __future__ import annotations

import hashlib
import os
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
UI_DIR = ROOT_DIR / "desktop" / "ui"
ICON_PATH = UI_DIR / "icon.ico"
DIST_DIR = ROOT_DIR / "dist"


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _render_icon_png(size: int = 64) -> bytes:
    """Render a minimal Valorant-styled geometric VM emblem PNG with no external deps."""
    bg = (15, 25, 35, 255)      # #0f1923
    accent = (255, 70, 85, 255) # #ff4655
    light = (236, 232, 225, 255)

    rows = []
    for y in range(size):
        row = bytearray([0])  # filter type 0
        ny = y / (size - 1)
        for x in range(size):
            nx = x / (size - 1)
            # Rounded-square border check
            margin = 0.08
            in_card = margin <= nx <= 1 - margin and margin <= ny <= 1 - margin
            if not in_card:
                row.extend((0, 0, 0, 0))
                continue

            # Geometric 'V' slash emblem
            left_slash = 0.22 <= ny <= 0.78 and abs((nx - 0.24) - (ny - 0.22) * 0.48) < 0.095
            right_slash = 0.22 <= ny <= 0.62 and abs((0.76 - nx) - (ny - 0.22) * 0.48) < 0.095
            bottom_accent = 0.72 <= ny <= 0.80 and 0.42 <= nx <= 0.76

            if left_slash or right_slash:
                row.extend(accent)
            elif bottom_accent:
                row.extend(light)
            else:
                row.extend(bg)
        rows.append(bytes(row))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(b"".join(rows), level=9)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def ensure_icon() -> Path:
    """Create desktop/ui/icon.ico (PNG-in-ICO) if it does not already exist."""
    if ICON_PATH.exists() and ICON_PATH.stat().st_size > 0:
        return ICON_PATH
    UI_DIR.mkdir(parents=True, exist_ok=True)
    png_bytes = _render_icon_png(64)
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 64, 64, 0, 0, 1, 32, len(png_bytes), 22)
    ICON_PATH.write_bytes(header + entry + png_bytes)
    return ICON_PATH


def _platform_target() -> tuple[str, str]:
    if sys.platform == "win32":
        return ("Valo-Market-Windows-x64", "windows")
    if sys.platform.startswith("linux"):
        return ("Valo-Market-Linux-x64", "linux")
    return ("Valo-Market-macOS", "macos")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build() -> Path:
    ensure_icon()
    name, os_label = _platform_target()
    add_data = f"{UI_DIR}{os.pathsep}desktop/ui"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--name",
        name,
        "--collect-all",
        "curl_cffi",
        "--add-data",
        add_data,
        "--hidden-import",
        "webview",
        "--hidden-import",
        "pystray",
        "--hidden-import",
        "PIL",
    ]

    if sys.platform == "win32":
        cmd.extend([
            "--icon",
            str(ICON_PATH),
            "--hidden-import",
            "clr_loader",
            "--hidden-import",
            "pythonnet",
        ])

    cmd.append(str(ROOT_DIR / "desktop" / "app.py"))

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT_DIR, check=True)

    artifact_name = f"{name}.exe" if sys.platform == "win32" else name
    artifact_path = DIST_DIR / artifact_name
    if not artifact_path.exists():
        raise FileNotFoundError(f"Expected build artifact not found: {artifact_path}")

    checksum = _sha256_file(artifact_path)
    checksum_path = DIST_DIR / f"SHA256SUMS-{os_label}.txt"
    checksum_path.write_text(f"{checksum}  {artifact_name}\n", encoding="utf-8")

    print(f"Built artifact: {artifact_path} ({artifact_path.stat().st_size:,} bytes)")
    print(f"SHA256 checksum written to: {checksum_path}")
    return artifact_path


if __name__ == "__main__":
    build()
