"""Accès réseau : texte, JSON et téléchargement avec suivi de progression."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from . import paths

USER_AGENT = f"Ps5SystemManager/{paths.APP_VERSION} (Fedora; +{paths.REPO_URL})"
Progress = Callable[[int, int | None], None]


class NetError(RuntimeError):
    """Erreur réseau ou fichier invalide, message destiné à l'utilisateur."""


def fetch_json_list(url: str, timeout: int = 20) -> list[Any]:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read()
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise NetError(str(exc)) from exc
    try:
        data = json.loads(payload.decode("utf-8"))
    except ValueError as exc:
        raise NetError("Réponse JSON invalide") from exc
    return data if isinstance(data, list) else []


def fetch_text(url: str, timeout: int = 20) -> str:
    """Télécharge un fichier texte brut (version.txt, listes…)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise NetError(str(exc)) from exc


def download(
    url: str,
    destination: Path,
    *,
    progress: Progress | None = None,
    timeout: int = 30,
) -> int:
    """Télécharge ``url`` vers ``destination`` ; renvoie le nombre d'octets écrits.

    Le fichier est d'abord écrit dans ``<destination>.part`` puis renommé : un
    téléchargement interrompu ne laisse jamais de fichier incomplet.
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    temporary = destination.with_name(destination.name + ".part")
    written = 0
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            try:
                total = int(response.headers.get("Content-Length") or 0) or None
            except ValueError:
                total = None
            destination.parent.mkdir(parents=True, exist_ok=True)
            with temporary.open("wb") as handle:
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
                    written += len(chunk)
                    if progress is not None:
                        progress(written, total)
            temporary.replace(destination)
            if progress is not None:
                progress(written, written or None)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise NetError(str(exc)) from exc
    return written
