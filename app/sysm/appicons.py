"""Recherche des icônes d'applications sur le disque.

Les icônes viennent des thèmes du système (hicolor, pixmaps), des applications
Flatpak exportées et des dossiers locaux de l'utilisateur. L'interface affiche
l'icône trouvée, sinon une pastille avec l'initiale du nom.
"""

from __future__ import annotations

from pathlib import Path

# Dossiers « hicolor » qui contiennent des sous-dossiers par taille.
HICOLOR_ROOTS = (
    "~/.local/share/icons/hicolor",
    "/usr/share/icons/hicolor",
    "/usr/local/share/icons/hicolor",
    "~/.local/share/flatpak/exports/share/icons/hicolor",
    "/var/lib/flatpak/exports/share/icons/hicolor",
)

# Tailles essayées, de la plus grande à la plus petite (scalable en dernier).
SIZES = (
    "512x512",
    "256x256",
    "128x128",
    "96x96",
    "64x64",
    "48x48",
    "32x32",
    "24x24",
    "16x16",
    "scalable",
)

# Dossiers plats (fichiers PNG/SVG/XPM directement dedans).
FLAT_ROOTS = (
    "~/.local/share/pixmaps",
    "/usr/share/pixmaps",
    "~/.icons",
    "~/.local/share/flatpak/exports/share/pixmaps",
    "/var/lib/flatpak/exports/share/pixmaps",
)

EXTENSIONS = (".png", ".svg", ".xpm")

_CACHE: dict[str, Path | None] = {}


def clear_cache() -> None:
    _CACHE.clear()


def find(icon_name: str, extra_roots: tuple[str, ...] | list[str] = ()) -> Path | None:
    """Chemin du fichier d'icône pour ``icon_name``, ou ``None``."""
    name = (icon_name or "").strip()
    if not name:
        return None
    key = name + "|" + "|".join(extra_roots)
    if key in _CACHE:
        return _CACHE[key]
    found = _find_uncached(name, extra_roots)
    _CACHE[key] = found
    return found


def _find_uncached(name: str, extra_roots) -> Path | None:
    # Chemin absolu donné directement dans le fichier .desktop (Icon=/chemin/x.png).
    if "/" in name:
        candidate = Path(name).expanduser()
        if candidate.is_file():
            return candidate
        for ext in EXTENSIONS:
            with_ext = Path(str(candidate) + ext)
            if with_ext.is_file():
                return with_ext
        return None

    base = name
    for ext in EXTENSIONS:
        if base.endswith(ext):
            base = base[: -len(ext)]
            break

    for root_text in (*extra_roots, *HICOLOR_ROOTS):
        root = Path(root_text).expanduser()
        for size in SIZES:
            for ext in (".png", ".svg"):
                for sub in ("apps", "mimetypes", "emblems"):
                    candidate = root / size / sub / (base + ext)
                    if candidate.is_file():
                        return candidate

    for root_text in (*extra_roots, *FLAT_ROOTS):
        root = Path(root_text).expanduser()
        for ext in EXTENSIONS:
            candidate = root / (base + ext)
            if candidate.is_file():
                return candidate
    return None
