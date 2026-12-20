"""Gestion des AppImages : lister, installer, lancer, raccourci, supprimer."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from dataclasses import dataclass
from pathlib import Path

from . import paths

SAFE_NAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


@dataclass
class AppImageInfo:
    path: Path
    name: str
    size: int
    executable: bool
    shortcut: bool
    icon: str = ""


def slug(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value or "appimage"


def pretty_name(stem: str) -> str:
    """Nom lisible : « MyApp-1.2-x86_64 » devient « MyApp 1.2 x86_64 »."""
    return re.sub(r"[-_]+", " ", stem).strip() or stem


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("o", "Kio", "Mio", "Gio", "Tio"):
        if value < 1024 or unit == "Tio":
            return f"{value:.0f} {unit}" if unit == "o" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} o"


def shortcut_file(path: Path) -> Path:
    return paths.APPLICATIONS_DIR / f"sysm-{slug(path.name)}.desktop"


def icon_name(path: Path) -> str:
    """Nom de l'icône de l'AppImage dans le thème de l'utilisateur."""
    return f"sysm-{slug(path.name)}"


def _icon_dirs() -> tuple[Path, Path]:
    base = Path.home() / ".local/share/icons/hicolor"
    return base / "256x256" / "apps", base / "scalable" / "apps"


def _shortcut_icon(path: Path) -> str:
    """Icône lue dans le raccourci du menu (ou l'icône extraite si elle existe)."""
    extracted = icon_name(path)
    for folder in _icon_dirs():
        for ext in (".png", ".svg"):
            if (folder / f"{extracted}{ext}").is_file():
                return extracted
    try:
        for line in shortcut_file(path).read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Icon="):
                value = line.split("=", 1)[1].strip()
                if value and value != "application-x-executable":
                    return value
    except OSError:
        pass
    return ""


def extract_icon(path: Path) -> str:
    """Extrait l'icône contenue dans l'AppImage et la copie dans le thème utilisateur.

    Renvoie le nom de l'icône, ou ``""`` si l'extraction n'est pas possible.
    """
    if not is_elf(path):
        return ""
    png_dir, svg_dir = _icon_dirs()
    name = icon_name(path)
    for folder in (png_dir, svg_dir):
        for ext in (".png", ".svg"):
            if (folder / f"{name}{ext}").is_file():
                return name
    with tempfile.TemporaryDirectory(prefix="sysm-icon-") as temporary:
        try:
            subprocess.run(
                [str(path), "--appimage-extract"],
                cwd=temporary,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=25,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        root = Path(temporary) / "squashfs-root"
        if not root.is_dir():
            return ""
        candidates: list[tuple[int, Path, str]] = []
        for pattern, ext in (("*.png", ".png"), ("*.svg", ".svg")):
            for file in root.rglob(pattern):
                try:
                    size = file.stat().st_size
                except OSError:
                    continue
                # Les grandes images d'abord ; on ignore les vignettes minuscules.
                if ext == ".png":
                    candidates.append((size, file, ext))
                else:
                    candidates.append((size // 8 + 1, file, ext))
        candidates.sort(key=lambda item: item[0], reverse=True)
        for _weight, file, ext in candidates:
            target_dir = png_dir if ext == ".png" else svg_dir
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target_dir / f"{name}{ext}")
                return name
            except OSError:
                continue
    return ""


def scan(directory: Path) -> list[AppImageInfo]:
    items: list[AppImageInfo] = []
    try:
        entries = sorted(directory.iterdir(), key=lambda item: item.name.lower())
    except OSError:
        return items
    for path in entries:
        if not path.is_file() or path.name.endswith(".part"):
            continue
        if path.suffix.lower() != ".appimage":
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        items.append(
            AppImageInfo(
                path=path,
                name=pretty_name(path.stem),
                size=size,
                executable=os.access(path, os.X_OK),
                shortcut=shortcut_file(path).is_file(),
                icon=_shortcut_icon(path),
            )
        )
    return items


def write_shortcut(path: Path, name: str, icon: str = "application-x-executable") -> Path:
    """Crée un raccourci dans le menu des applications."""
    target = shortcut_file(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Version=1.0\n"
        f"Name={name}\n"
        "Comment=AppImage\n"
        f'Exec="{path}" %U\n'
        f"Icon={icon or 'application-x-executable'}\n"
        "Terminal=false\n"
        "Categories=Utility;\n"
        "StartupNotify=true\n",
        encoding="utf-8",
    )
    return target


def remove_shortcut(path: Path) -> None:
    try:
        shortcut_file(path).unlink(missing_ok=True)
    except OSError:
        pass


def filename_from_url(url: str, custom_name: str = "") -> str:
    """Nom de fichier sûr déduit de l'URL ou du nom saisi."""
    parsed = urllib.parse.urlparse(url.strip())
    base = urllib.parse.unquote(Path(parsed.path).name)
    name = SAFE_NAME.sub("_", (custom_name or base).strip()) or "application.AppImage"
    if not name.lower().endswith(".appimage"):
        name = f"{name}.AppImage"
    return name


def is_elf(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(4) == b"\x7fELF"
    except OSError:
        return False


def unique_path(directory: Path, filename: str) -> Path:
    """``directory/filename`` ou ``filename-2``, ``filename-3``… s'il existe déjà."""
    candidate = directory / filename
    if not candidate.exists():
        return candidate
    stem, suffix = candidate.stem, candidate.suffix
    index = 2
    while True:
        candidate = directory / f"{stem}-{index}{suffix}"
        if not candidate.exists():
            return candidate
        index += 1
