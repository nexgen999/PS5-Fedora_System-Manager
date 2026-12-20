"""Requêtes sur les gestionnaires de paquets (DNF, Flatpak, Pacman) et dépôts.

Tout passe par ``Runner.capture`` : aucune sortie n'est envoyée au terminal.
Les sorties sont analysées avec des expressions régulières tolérantes pour
rester compatibles dnf4 / dnf5, flatpak et pacman.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import paths
from .runner import Runner, has_tool

ARCH_SUFFIX = re.compile(
    r"\.(x86_64|noarch|i686|i386|aarch64|ppc64le|s390x|armv7hl|armhfp|riscv64|src)$"
)
SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
DNF_ENTRY_RE = re.compile(r"^(\S+)\s+:\s+(.*)$")
PACMAN_ENTRY_RE = re.compile(r"^(\S+)/(\S+)\s+(\S+)\s*(.*)$")


@dataclass
class Pkg:
    """Application ou paquet trouvé par la recherche unifiée."""

    source: str  # "dnf", "flatpak" ou "pacman"
    name: str
    ident: str = ""
    summary: str = ""
    installed: bool = False
    remote: str = "flathub"
    version: str = ""


@dataclass
class Repo:
    """Dépôt RPM déclaré dans un fichier .repo de DNF."""

    id: str
    name: str
    url: str
    enabled: bool
    file: Path
    block: str = ""
    gpgcheck: bool = True


@dataclass
class Remote:
    """Dépôt Flatpak (remote)."""

    name: str
    url: str
    enabled: bool = True
    options: str = ""


# --------------------------------------------------------------------- outils


def dnf_major(runner: Runner) -> int:
    """Version majeure de DNF : 5 pour dnf5 (Fedora 41+), 4 pour dnf4, 0 absent."""
    if not has_tool("dnf"):
        return 0
    ok, out = runner.capture(["dnf", "--version"])
    text = (out or "").strip().lower()
    if not ok and not text:
        return 4
    if "dnf5" in text:
        return 5
    match = re.search(r"(\d+)\.", text)
    if match:
        return int(match.group(1))
    return 5 if "dnf5" in text else 4


def dnf5(runner: Runner) -> bool:
    return dnf_major(runner) >= 5


# ------------------------------------------------------- paquets installés


def installed_dnf(runner: Runner) -> set[str]:
    ok, out = runner.capture(["rpm", "-qa", "--qf", "%{NAME}\n"])
    if not ok:
        ok, out = runner.capture(["dnf", "-q", "list", "--installed"])
        if not ok:
            return set()
        names: set[str] = set()
        for line in out.splitlines():
            token = line.split()[0] if line.split() else ""
            if token and not token.startswith("Installed"):
                names.add(ARCH_SUFFIX.sub("", token))
        return names
    return {line.strip() for line in out.splitlines() if line.strip()}


def flatpak_installed(runner: Runner) -> dict[str, dict[str, str]]:
    """{identifiant: {name, version, origin}} pour les applications Flatpak."""
    ok, out = runner.capture(
        ["flatpak", "list", "--app", "--columns=application,name,version,origin"]
    )
    found: dict[str, dict[str, str]] = {}
    if not ok:
        return found
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        app_id, name, version, origin = (part.strip() for part in parts[:4])
        if not app_id:
            continue
        found[app_id] = {"name": name or app_id, "version": version, "origin": origin or "flathub"}
    return found


def pacman_installed(runner: Runner) -> set[str]:
    ok, out = runner.capture(["pacman", "-Qq"])
    if not ok:
        return set()
    return {line.strip() for line in out.splitlines() if line.strip()}


def is_installed(runner: Runner, pkg: Pkg) -> bool:
    if pkg.source == "dnf":
        ok, _ = runner.capture(["rpm", "-q", pkg.ident])
        return ok
    if pkg.source == "flatpak":
        ok, _ = runner.capture(["flatpak", "info", pkg.ident])
        return ok
    if pkg.source == "pacman":
        ok, _ = runner.capture(["pacman", "-Q", pkg.ident])
        return ok
    return pkg.installed


# --------------------------------------------------------------- recherches


def parse_dnf_search(output: str) -> list[Pkg]:
    """Analyse la sortie de ``dnf search`` (dnf4 et dnf5)."""
    pkgs: list[Pkg] = []
    seen: set[str] = set()
    current: Pkg | None = None
    for raw in output.splitlines():
        if not raw.strip():
            continue
        stripped = raw.strip()
        if stripped.startswith("=") or stripped.startswith("Last metadata"):
            current = None
            continue
        if raw[0].isspace():
            if current is not None:
                current.summary = (current.summary + " " + stripped).strip()
            continue
        match = DNF_ENTRY_RE.match(raw)
        if not match:
            current = None
            continue
        name = ARCH_SUFFIX.sub("", match.group(1))
        if name in seen:
            current = None
            continue
        seen.add(name)
        current = Pkg("dnf", name, ident=name, summary=match.group(2).strip())
        pkgs.append(current)
    return pkgs


def parse_flatpak_search(output: str, installed_ids: set[str]) -> list[Pkg]:
    """Analyse ``flatpak search --columns=name,application,description,version,remotes``."""
    pkgs: list[Pkg] = []
    seen: set[str] = set()
    for raw in output.splitlines():
        parts = [part.strip() for part in raw.split("\t")]
        if len(parts) < 2:
            continue
        name, app_id = parts[0], parts[1]
        if not app_id or app_id in seen:
            continue
        if name in ("Name", "Nom") and app_id in ("Application ID", "ID de l'application", "Application"):
            continue  # ligne d'en-tête éventuelle
        rest = parts[2:] + ["", "", ""]
        description, version, remotes = rest[0], rest[1], rest[2]
        seen.add(app_id)
        remote = remotes.split(",")[0].strip() if remotes else "flathub"
        pkgs.append(
            Pkg(
                "flatpak",
                name or app_id,
                ident=app_id,
                summary=description,
                installed=app_id in installed_ids,
                remote=remote or "flathub",
                version=version,
            )
        )
    return pkgs


def parse_pacman_search(output: str, installed: set[str]) -> list[Pkg]:
    """Analyse la sortie de ``pacman -Ss``."""
    pkgs: list[Pkg] = []
    current: Pkg | None = None
    for raw in output.splitlines():
        if not raw.strip():
            continue
        if raw[0].isspace():
            if current is not None:
                current.summary = (current.summary + " " + raw.strip()).strip()
            continue
        match = PACMAN_ENTRY_RE.match(raw)
        if not match:
            current = None
            continue
        _repo, name, version, rest = match.groups()
        current = Pkg(
            "pacman",
            name,
            ident=name,
            summary="",
            installed=("[installed" in rest) or (name in installed),
            version=version,
        )
        pkgs.append(current)
    return pkgs


def search_dnf(runner: Runner, term: str) -> list[Pkg]:
    ok, out = runner.capture(["dnf", "-q", "search", term])
    if not out.strip():
        return []
    pkgs = parse_dnf_search(out)
    installed = installed_dnf(runner) if pkgs else set()
    for pkg in pkgs:
        pkg.installed = pkg.ident in installed
    return pkgs


def search_flatpak(runner: Runner, term: str) -> list[Pkg]:
    ok, out = runner.capture(
        ["flatpak", "search", term, "--columns=name,application,description,version,remotes"]
    )
    if not out.strip():
        return []
    installed = flatpak_installed(runner) if ("\t" in out) else {}
    return parse_flatpak_search(out, set(installed))


def search_pacman(runner: Runner, term: str) -> list[Pkg]:
    ok, out = runner.capture(["pacman", "-Ss", term])
    if not out.strip():
        return []
    pkgs = parse_pacman_search(out, set())
    if pkgs:
        installed = pacman_installed(runner)
        for pkg in pkgs:
            pkg.installed = pkg.installed or pkg.ident in installed
    return pkgs


def search(runner: Runner, term: str, sources: tuple[str, ...], journal=None) -> list[Pkg]:
    """Recherche unifiée : DNF, Flatpak et Pacman (seulement les outils présents)."""
    results: list[Pkg] = []
    for source in sources:
        if source == "dnf" and has_tool("dnf"):
            found = search_dnf(runner, term)
        elif source == "flatpak" and has_tool("flatpak"):
            found = search_flatpak(runner, term)
        elif source == "pacman" and has_tool("pacman"):
            found = search_pacman(runner, term)
        else:
            continue
        if journal is not None:
            journal.emit(
                f"[{source}] {len(found)} " + ("résultat(s)" if len(found) != 1 else "résultat"),
                "info",
            )
        results.extend(found)
    return results


def installed_flatpak_pkgs(runner: Runner) -> list[Pkg]:
    """Applications Flatpak installées, prêtes pour la grille de tuiles."""
    items: list[Pkg] = []
    for app_id, meta in sorted(flatpak_installed(runner).items(), key=lambda kv: kv[1]["name"].lower()):
        items.append(
            Pkg(
                "flatpak",
                meta["name"],
                ident=app_id,
                summary=app_id,
                installed=True,
                remote=meta["origin"] or "flathub",
                version=meta["version"],
            )
        )
    return items


# ------------------------------------------------------------ dépôts DNF


def split_repo_blocks(text: str) -> list[tuple[str, str]]:
    """Découpe un fichier .repo en [(identifiant, bloc brut)]."""
    blocks: list[tuple[str, str]] = []
    current_id: str | None = None
    lines: list[str] = []

    def flush() -> None:
        if current_id is not None:
            raw = "".join(lines)
            if not raw.endswith("\n"):
                raw += "\n"
            blocks.append((current_id, raw))

    for raw in text.splitlines(keepends=True):
        match = SECTION_RE.match(raw)
        if match:
            flush()
            current_id = match.group(1).strip()
            lines = [raw]
        elif current_id is not None:
            lines.append(raw)
    flush()
    return blocks


def _parse_block(block: str) -> dict[str, str]:
    data: dict[str, str] = {}
    for raw in block.splitlines():
        line = raw.strip()
        if not line or line[0] in "#;" or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip().lower()] = value.strip()
    return data


def read_dnf_repos(directory: Path | None = None) -> list[Repo]:
    """Lit tous les fichiers *.repo du dossier des dépôts DNF."""
    root = directory or paths.YUM_REPOS_DIR
    repos: list[Repo] = []
    try:
        files = sorted(root.glob("*.repo"))
    except OSError:
        return repos
    for file in files:
        try:
            text = file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for repo_id, raw in split_repo_blocks(text):
            meta = _parse_block(raw)
            enabled = str(meta.get("enabled", "1")).strip().lower() in ("1", "true", "yes", "on")
            gpg = str(meta.get("gpgcheck", "1")).strip().lower() in ("1", "true", "yes", "on")
            url = meta.get("baseurl") or meta.get("mirrorlist") or meta.get("metalink") or ""
            repos.append(
                Repo(
                    id=repo_id,
                    name=meta.get("name") or repo_id,
                    url=url,
                    enabled=enabled,
                    file=file,
                    block=raw,
                    gpgcheck=gpg,
                )
            )
    return repos


def repo_file_without(file: Path, repo_id: str) -> str:
    """Contenu du fichier .repo sans la section ``repo_id``."""
    try:
        text = file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    kept = [raw for block_id, raw in split_repo_blocks(text) if block_id != repo_id]
    return "".join(kept)


def repo_file_content(repo_id: str, name: str, baseurl: str, gpgcheck: bool) -> str:
    """Contenu d'un nouveau fichier .repo (dépôt ajouté manuellement)."""
    return (
        f"[{repo_id}]\n"
        f"name={name}\n"
        f"baseurl={baseurl}\n"
        "enabled=1\n"
        f"gpgcheck={1 if gpgcheck else 0}\n"
        "repo_gpgcheck=0\n"
        "metadata_expire=6h\n"
    )


# --------------------------------------------------------- dépôts Flatpak


def parse_flatpak_remotes(output: str) -> list[Remote]:
    remotes: list[Remote] = []
    for raw in output.splitlines():
        if not raw.strip():
            continue
        parts = raw.split("\t")
        if len(parts) < 2:
            continue
        name = parts[0].strip()
        if len(parts) >= 3:
            url, options = parts[1].strip(), parts[2].strip()
        else:  # ancienne sortie : nom, options, url
            options, url = parts[1].strip(), (parts[2].strip() if len(parts) > 2 else "")
        if not name:
            continue
        enabled = "disabled" not in options.lower().replace(" ", ",").split(",")
        remotes.append(Remote(name=name, url=url, enabled=enabled, options=options))
    return remotes


def read_flatpak_remotes(runner: Runner) -> list[Remote]:
    ok, out = runner.capture(
        ["flatpak", "remotes", "--show-disabled", "--columns=name,url,options"]
    )
    if not ok:
        return []
    return parse_flatpak_remotes(out)
