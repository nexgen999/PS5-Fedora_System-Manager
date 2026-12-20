"""Chemins XDG, constantes et configuration de PS5 Fedora - System Manager."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "PS5 Fedora - System Manager"
APP_SHORT = "System Manager"
APP_ID = "io.github.nexgen999.SystemManager"
APP_SLUG = "ps5-system-manager"
REPO_SLUG = "nexgen999/PS5-Fedora_System-Manager"
BRANCH = "main"
REPO_URL = f"https://github.com/{REPO_SLUG}"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO_SLUG}/{BRANCH}"
RELEASES_LIST_API = f"https://api.github.com/repos/{REPO_SLUG}/releases"

APP_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = APP_DIR.parent
LANGS_DIR = APP_DIR / "langs"
ICONS_DIR = APP_DIR / "icons"


def _read_version() -> str:
    try:
        return (APP_DIR / "version.txt").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


APP_VERSION = _read_version()


def changelog_file(english: bool = False) -> Path:
    """Notes de version : CHANGELOG.en.md en anglais, sinon CHANGELOG.md."""
    names = ("CHANGELOG.en.md", "CHANGELOG.md") if english else ("CHANGELOG.md",)
    for base in (APP_DIR, REPO_DIR):
        for name in names:
            candidate = base / name
            if candidate.is_file():
                return candidate
    return APP_DIR / "CHANGELOG.md"


def _xdg(name: str, fallback: str) -> Path:
    value = os.environ.get(name, "").strip()
    return Path(value).expanduser() if value else Path(fallback).expanduser()


DATA_HOME = _xdg("XDG_DATA_HOME", "~/.local/share") / APP_SLUG
CONFIG_HOME = _xdg("XDG_CONFIG_HOME", "~/.config") / APP_SLUG
ACTIVITY_FILE = CONFIG_HOME / "activity.json"
STATE_HOME = _xdg("XDG_STATE_HOME", "~/.local/state") / APP_SLUG
CACHE_HOME = _xdg("XDG_CACHE_HOME", "~/.cache") / APP_SLUG

CONFIG_FILE = CONFIG_HOME / "config.json"
HISTORY_FILE = STATE_HOME / "history.log"
DOWNLOADS_DIR = CACHE_HOME / "downloads"

# Dossier des AppImages : ~/Applications, l'emplacement habituel des AppImages.
APPIMAGE_DIR = Path(
    os.environ.get("PS5SM_APPIMAGE_DIR") or "~/Applications"
).expanduser()

# Dossier des fichiers .repo de DNF. Variable d'environnement réservée aux tests.
YUM_REPOS_DIR = Path(os.environ.get("PS5SM_YUM_REPOS_DIR") or "/etc/yum.repos.d")

APPLICATIONS_DIR = _xdg("XDG_DATA_HOME", "~/.local/share") / "applications"

DEFAULT_CONFIG: dict[str, Any] = {
    "language": "fr",
    "theme": "system",
    "accent": "system",
    "animations": True,
    "density": "comfortable",
    "terminal_open": True,
    "terminal_width": 430,
    "check_updates": True,
    "auto_update": True,
    "appimage_dir": str(APPIMAGE_DIR),
}


def ensure_dirs() -> None:
    for folder in (DATA_HOME, CONFIG_HOME, STATE_HOME, DOWNLOADS_DIR, APPIMAGE_DIR):
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass


def load_config() -> dict[str, Any]:
    config = dict(DEFAULT_CONFIG)
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return config
    if isinstance(data, dict):
        config.update({key: value for key, value in data.items() if key in DEFAULT_CONFIG})
    return config


def save_config(config: dict[str, Any]) -> None:
    try:
        CONFIG_HOME.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(
            json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError:
        pass


def appimage_dir(config: dict[str, Any] | None = None) -> Path:
    """Dossier des AppImages (configurable, ~/Applications par défaut)."""
    value = (config or {}).get("appimage_dir") or os.environ.get("PS5SM_APPIMAGE_DIR")
    return Path(str(value)).expanduser() if value else APPIMAGE_DIR
