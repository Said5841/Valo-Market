"""Build a Debian (.deb) installer package for Valo-Market Desktop on Linux."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from desktop import APP_VERSION
from desktop.build_desktop import _render_icon_png

DIST_DIR = ROOT_DIR / "dist"
BUILD_DEB_DIR = ROOT_DIR / "build" / "deb" / "valo-market"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_deb() -> Path:
    binary_src = DIST_DIR / "Valo-Market-Linux-x64"
    if not binary_src.exists():
        raise FileNotFoundError(f"Linux binary not found: {binary_src}")

    if BUILD_DEB_DIR.exists():
        shutil.rmtree(BUILD_DEB_DIR)

    debian_dir = BUILD_DEB_DIR / "DEBIAN"
    bin_dir = BUILD_DEB_DIR / "usr" / "bin"
    apps_dir = BUILD_DEB_DIR / "usr" / "share" / "applications"
    icon_dir = BUILD_DEB_DIR / "usr" / "share" / "icons" / "hicolor" / "64x64" / "apps"

    for d in (debian_dir, bin_dir, apps_dir, icon_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Copy binary
    bin_dst = bin_dir / "valo-market"
    shutil.copy2(binary_src, bin_dst)
    bin_dst.chmod(0o755)

    # Icon
    (icon_dir / "valo-market.png").write_bytes(_render_icon_png(64))

    # Desktop entry
    desktop_entry = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Valo-Market\n"
        "Comment=Check your daily Valorant store, Night Market, wallet, and collection\n"
        "Exec=/usr/bin/valo-market\n"
        "Icon=valo-market\n"
        "Terminal=false\n"
        "Categories=Game;Utility;\n"
    )
    (apps_dir / "valo-market.desktop").write_text(desktop_entry, encoding="utf-8")

    # Control file
    control = (
        "Package: valo-market\n"
        f"Version: {APP_VERSION}\n"
        "Section: games\n"
        "Priority: optional\n"
        "Architecture: amd64\n"
        "Depends: libwebkit2gtk-4.1-0, gir1.2-webkit2-4.1, gir1.2-gtk-3.0\n"
        "Maintainer: Muhammed Said Cekic <https://github.com/Said5841/Valo-Market>\n"
        "Description: Cross-platform Valorant Store desktop viewer\n"
        " View your daily Valorant store, Night Market, wallet, accessories,\n"
        " equipped loadout, and full skin collection without launching the game.\n"
    )
    (debian_dir / "control").write_text(control, encoding="utf-8")

    deb_out = DIST_DIR / "Valo-Market-Linux-x64.deb"
    subprocess.run(["dpkg-deb", "--build", "--root-owner-group", str(BUILD_DEB_DIR), str(deb_out)], check=True)

    checksum_path = DIST_DIR / "SHA256SUMS-linux.txt"
    line = f"{_sha256(deb_out)}  {deb_out.name}\n"
    if checksum_path.exists():
        checksum_path.write_text(checksum_path.read_text(encoding="utf-8") + line, encoding="utf-8")
    else:
        checksum_path.write_text(line, encoding="utf-8")

    print(f"Built Debian package: {deb_out} ({deb_out.stat().st_size:,} bytes)")
    return deb_out


if __name__ == "__main__":
    build_deb()
