"""Traductions FR/EN avec repli automatique sur l'anglais.

Les textes sont dans ``app/langs/<code>.json``. Ajouter une langue revient à
créer un fichier ``<code>.json`` et à l'inscrire dans ``LANG_NAMES``.
"""

from __future__ import annotations

import json
from typing import Any

from . import paths

LANG = "fr"
LANG_NAMES = {"fr": "Français", "en": "English"}
_CACHE: dict[str, dict[str, str]] = {}


def available_languages() -> dict[str, str]:
    """Langues réellement présentes dans ``app/langs``."""
    found: dict[str, str] = {}
    for code, name in LANG_NAMES.items():
        if (paths.LANGS_DIR / f"{code}.json").is_file():
            found[code] = name
    return found


def _load(lang: str) -> dict[str, str]:
    if lang not in _CACHE:
        try:
            data: Any = json.loads((paths.LANGS_DIR / f"{lang}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        _CACHE[lang] = {
            str(key): str(value) for key, value in data.items() if not str(key).startswith("_")
        }
    return _CACHE[lang]


def reload() -> None:
    """Vide le cache (utile aux tests)."""
    _CACHE.clear()


def set_language(lang: str) -> str:
    global LANG
    LANG = lang if lang in available_languages() else "fr"
    _load(LANG)
    return LANG


def T(key: str, **fmt: Any) -> str:
    """Chaîne traduite, avec repli anglais puis clé brute."""
    value = _load(LANG).get(key) or _load("en").get(key) or key
    if fmt:
        try:
            return value.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return value
    return value


def _L(fr: str, en: str) -> str:
    """Choix direct entre deux variantes (textes dynamiques)."""
    return fr if LANG == "fr" else en
