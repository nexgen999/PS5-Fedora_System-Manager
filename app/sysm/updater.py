"""Mise à jour de l'application depuis le dépôt git, une release ou `main`."""

from __future__ import annotations

import os
import re
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import net, paths, runner as runner_module
from .i18n import _L

VERSION_URL = f"{paths.RAW_BASE}/app/version.txt"
BRANCH_ARCHIVE = f"https://github.com/{paths.REPO_SLUG}/archive/refs/heads/{paths.BRANCH}.tar.gz"
APP_TAG = re.compile(r"^v\d")


@dataclass
class AppUpdate:
    available: bool = False
    version: str = ""
    notes_url: str = ""
    error: str = ""


def _parse_version(text: str) -> tuple[int, ...]:
    cleaned = text.strip().lstrip("vV")
    parts: list[int] = []
    for chunk in cleaned.replace("-", ".").split("."):
        digits = "".join(char for char in chunk if char.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) if parts else (0,)


def _app_release() -> dict | None:
    """Première release dont le tag ressemble à une version (``v0.2.3``)."""
    releases = net.fetch_json_list(paths.RELEASES_LIST_API)
    for release in releases:
        if not isinstance(release, dict) or release.get("draft"):
            continue
        if not APP_TAG.match(str(release.get("tag_name") or "")):
            continue
        assets = release.get("assets")
        archives = [
            asset
            for asset in assets or []
            if isinstance(asset, dict) and str(asset.get("name", "")).endswith(".tar.gz")
        ]
        if archives:
            return release
    return None


def _branch_version() -> str:
    """Version publiée sur ``main``, même sans release ni tag."""
    try:
        return net.fetch_text(VERSION_URL).strip()
    except net.NetError:
        return ""


def check(journal=None) -> AppUpdate:
    """Compare la version installée avec la dernière version publiée."""
    version = ""
    notes_url = ""
    error = ""
    try:
        release = _app_release()
    except net.NetError as exc:
        release = None
        error = str(exc)
    if release:
        version = str(release.get("tag_name") or "").lstrip("vV")
        notes_url = str(release.get("html_url") or "")

    branch = _branch_version()
    if _parse_version(branch) > _parse_version(version):
        version = branch
        notes_url = f"{paths.REPO_URL}/blob/{paths.BRANCH}/CHANGELOG.md"

    if not version:
        message = error or _L(
            "Aucune version publiée pour l'application.",
            "No published version for the application.",
        )
        if journal:
            journal.emit(message, "warning")
        return AppUpdate(error=message)

    available = _parse_version(version) > _parse_version(paths.APP_VERSION)
    if journal:
        journal.emit(
            _L(f"Version publiée : {version}", f"Published version: {version}"),
            "info",
        )
    return AppUpdate(available=available, version=version, notes_url=notes_url)


def _is_git_checkout() -> bool:
    return (paths.REPO_DIR / ".git").exists()


def _privileged(command: list[str]) -> list[str]:
    if os.access(paths.REPO_DIR, os.W_OK):
        return command
    return [*runner_module.elevation_prefix(), *command]


def _apply_git(runner, progress=None) -> tuple[bool, str]:
    runner.journal.emit(_L("Mise à jour depuis le dépôt git…", "Updating from the git repository…"))
    steps = [
        _privileged(["git", "fetch", "--all", "--prune"]),
        _privileged(["git", "merge", "--ff-only", f"origin/{paths.BRANCH}"]),
    ]
    for command in steps:
        result = runner.run(command, cwd=str(paths.REPO_DIR))
        if not result.ok:
            return False, _L(
                "La mise à jour git a échoué (dépôt modifié localement ?).",
                "Git update failed (locally modified repository?).",
            )
    return True, _L(
        "Mise à jour terminée — redémarre System Manager.",
        "Update complete — restart System Manager.",
    )


def _apply_archive(runner, progress=None) -> tuple[bool, str]:
    runner.journal.emit(_L("Recherche de la dernière version…", "Looking for the latest version…"))
    release = None
    url = ""
    name = ""
    try:
        release = _app_release()
    except net.NetError:
        release = None

    if release:
        for candidate in release.get("assets") or []:
            if isinstance(candidate, dict) and str(candidate.get("name", "")).endswith(".tar.gz"):
                url = str(candidate.get("browser_download_url") or "")
                name = str(candidate.get("name") or "update.tar.gz")
                break
    if not url:
        url = BRANCH_ARCHIVE
        name = "main.tar.gz"

    with tempfile.TemporaryDirectory(prefix="sysm-update-") as temporary:
        archive = Path(temporary) / name
        try:
            net.download(url, archive, progress=progress)
        except net.NetError as exc:
            return False, str(exc)
        runner.journal.emit(_L("Extraction de l'archive…", "Extracting archive…"))
        try:
            with tarfile.open(archive) as bundle:
                try:
                    bundle.extractall(temporary, filter="data")
                except TypeError:
                    bundle.extractall(temporary)
        except (OSError, tarfile.TarError) as exc:
            return False, str(exc)

        roots = [path for path in Path(temporary).iterdir() if path.is_dir()]
        root = roots[0] if roots else Path(temporary)
        source = root / "app"
        script = root / "app" / "install.sh"
        if not script.is_file():
            script = root / "install.sh"
        if not script.is_file() or not source.is_dir():
            return False, _L("Archive d'installation invalide.", "Invalid installation archive.")
        runner.journal.emit(
            _L("Installation dans /opt/ps5-system-manager…", "Installing to /opt/ps5-system-manager…")
        )
        prefix = runner_module.elevation_prefix()
        result = runner.run([*prefix, "bash", str(script), "--source", str(source)], cwd=str(root))
        if not result.ok:
            return False, _L(
                "L'installation a échoué. Consulte le terminal pour le message complet.",
                "Installation failed. See the terminal for details.",
            )
    return True, _L(
        "Mise à jour terminée — redémarre System Manager.",
        "Update complete — restart System Manager.",
    )


def apply(runner, progress=None) -> tuple[bool, str]:
    """Applique la dernière version disponible (git en priorité, sinon archive)."""
    if _is_git_checkout():
        return _apply_git(runner, progress)
    return _apply_archive(runner, progress)


def uninstall_self(runner) -> tuple[bool, str]:
    script = paths.APP_DIR / "install.sh"
    if not script.is_file():
        return False, _L("install.sh introuvable.", "install.sh not found.")
    prefix = runner_module.elevation_prefix()
    result = runner.run([*prefix, "bash", str(script), "--uninstall"])
    if not result.ok:
        return False, _L("La désinstallation a échoué.", "Uninstallation failed.")
    return True, _L("System Manager a été désinstallé.", "System Manager has been uninstalled.")
