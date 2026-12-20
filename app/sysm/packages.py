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
    icon: str = ""
    command: str = ""
    desktop: str = ""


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


RPM_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")


def owner_rpm(runner: Runner, pkg: Pkg) -> str:
    """Paquet RPM qui fournit une application du menu (source « rpm »)."""
    if pkg.source != "rpm":
        return pkg.ident or pkg.name
    targets: list[str] = []
    for app in desktop_apps():
        if (pkg.desktop and app.app_id == pkg.desktop) or (pkg.command and app.command == pkg.command):
            targets.append(str(app.path))
            break
    if pkg.command and pkg.command.startswith("/"):
        targets.append(pkg.command)
    if pkg.ident and pkg.ident.startswith("/"):
        targets.append(pkg.ident)
    for target in targets:
        ok, out = runner.capture(["rpm", "-qf", "--qf", "%{NAME}\n", target])
        if not ok or not out.strip():
            continue
        name = out.strip().splitlines()[0].strip()
        if RPM_NAME_RE.match(name):
            return name
    return ""


def installed_version(runner: Runner, pkg: Pkg) -> str:
    """Version installee du paquet (RPM, Flatpak, Pacman), ou ``pkg.version``."""
    source = pkg.source
    ident = pkg.ident or pkg.name
    if source == "rpm":
        package = owner_rpm(runner, pkg) or ident
        ok, out = runner.capture(["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}\n", package])
        if ok and out.strip():
            return out.strip().splitlines()[0].strip()
        return pkg.version
    if source == "dnf":
        ok, out = runner.capture(["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}\n", ident])
        if ok and out.strip():
            return out.strip().splitlines()[0].strip()
        ok, out = runner.capture(["dnf", "-q", "list", "--installed", ident])
        if out.strip():
            found = parse_dnf_list(out)
            if found:
                return found[0].version
        return pkg.version
    if source == "flatpak":
        ok, out = runner.capture(["flatpak", "info", ident])
        if ok:
            for line in out.splitlines():
                if line.strip().lower().startswith("version:"):
                    return line.split(":", 1)[1].strip()
        return pkg.version
    if source == "pacman":
        ok, out = runner.capture(["pacman", "-Q", ident])
        parts = out.split()
        if ok and len(parts) > 1:
            return parts[1]
        return pkg.version
    return pkg.version


# ------------------------------------------------------- listes visuelles


def installed_rpm_pkgs(runner: Runner) -> list[Pkg]:
    """Paquets RPM installés (nom, version, résumé) pour la liste visuelle."""
    ok, out = runner.capture(["rpm", "-qa", "--qf", "%{NAME}\t%{VERSION}-%{RELEASE}\t%{SUMMARY}\n"])
    items: list[Pkg] = []
    if ok:
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            name = parts[0].strip()
            if not name:
                continue
            items.append(
                Pkg(
                    "dnf",
                    name,
                    ident=name,
                    summary=parts[2].strip() if len(parts) > 2 else "",
                    installed=True,
                    version=parts[1].strip(),
                )
            )
        return sorted(items, key=lambda pkg: pkg.name.lower())
    # Repli si rpm n'est pas disponible : dnf list --installed.
    ok, out = runner.capture(["dnf", "-q", "list", "--installed"])
    if not ok:
        return items
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 2 or parts[0] in ("Installed", "Installés", "Paquet"):
            continue
        name = ARCH_SUFFIX.sub("", parts[0])
        items.append(Pkg("dnf", name, ident=name, installed=True, version=parts[1]))
    return sorted(items, key=lambda pkg: pkg.name.lower())


def _section_kind(header: str) -> str | None:
    """Type de section d'une sortie ``dnf group list`` (installe / disponible)."""
    lowered = header.lower()
    if "environment" not in lowered and "group" not in lowered and "groupe" not in lowered:
        return None
    if "available" in lowered or "disponible" in lowered:
        return "available"
    if "install" in lowered:
        return "installed"
    return None


def _clean_group_name(line: str) -> str:
    return re.sub(r"\s*\((installed|installé|installée)\)\s*$", "", line, flags=re.IGNORECASE).strip()


def _split_columns(line: str) -> list[str]:
    """Decoupe une ligne de tableau dnf5 (colonnes separees par 2 espaces ou tabulation)."""
    return [col.strip() for col in re.split(r"\t+|\s{2,}", line.strip()) if col.strip()]


TRUE_WORDS = ("yes", "true", "1", "oui", "installed", "installé", "installée")
NOISE_PREFIXES = ("last metadata", "dernière", "repositories loaded", "dépôts chargés", "depots charges")


def _is_noise(line: str) -> bool:
    lowered = line.lower()
    if not line or lowered in ("done", "terminé", "termine", "fini"):
        return True
    if lowered.startswith(NOISE_PREFIXES):
        return True
    # Ligne de resume : « Groups: 49 (0 installed, 49 available) ».
    if re.match(r"^(groups?|environments?|groupes?|environnements?)\s*:\s*\d+", lowered):
        return True
    return line.startswith(("=", "-"))


def parse_dnf_groups(output: str) -> list[tuple[str, bool]]:
    """Analyse ``dnf group list`` : dnf5 (tableau ID / Name / Installed) et dnf4 (sections)."""
    groups: list[tuple[str, bool]] = []
    seen: set[str] = set()
    section: str | None = None
    # Colonnes du tableau dnf5 : (index du nom, index de la colonne Installed).
    table: tuple[int, int | None] | None = None

    def push(name: str, installed: bool) -> None:
        name = name.strip()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            groups.append((name, installed))

    for raw in output.splitlines():
        line = raw.strip()
        if _is_noise(line):
            if _is_noise(line) and line.endswith(":"):
                section = _section_kind(line[:-1])
            continue

        columns = _split_columns(line)
        lowered_cols = [col.lower() for col in columns]

        # En-tete du tableau dnf5 : « ID   Name   Installed » (ou « Environment ID ... »).
        if any("installed" in col or "installé" in col for col in lowered_cols) and any(
            col == "name" or col == "nom" for col in lowered_cols
        ):
            idx_name = next((i for i, col in enumerate(lowered_cols) if col in ("name", "nom")), 1)
            idx_installed = next(
                (i for i, col in enumerate(lowered_cols) if "installed" in col or "installé" in col), None
            )
            table = (idx_name, idx_installed)
            section = None
            continue

        if line.endswith(":"):
            table = None
            section = _section_kind(line[:-1])
            continue

        if table is not None:
            idx_name, idx_installed = table
            if len(columns) == 1:
                # Nom seul sur sa ligne (sortie sans colonnes).
                push(_clean_group_name(columns[0]), False)
                continue
            name = columns[idx_name] if idx_name < len(columns) else columns[-1]
            installed = False
            if idx_installed is not None and idx_installed < len(columns):
                installed = columns[idx_installed].lower() in TRUE_WORDS
            elif idx_installed is not None:
                # Colonne « Installed » collee au nom (alignement irregulier) ;: « Nom   no ».
                match = re.match(r"^(.*?)\s+(yes|no|oui|non)$", name, flags=re.IGNORECASE)
                if match:
                    name = match.group(1)
                    installed = match.group(2).lower() in ("yes", "oui")
            push(_clean_group_name(name), installed)
            continue

        if section is not None:
            lowered = line.lower()
            name = _clean_group_name(line)
            installed = section == "installed" or lowered.endswith(("(installed)", "(installé)", "(installée)"))
            push(name, installed)
            continue

    if not groups:
        # Dernier recours : lignes indentees qui ressemblent a des noms de groupes.
        for raw in output.splitlines():
            if not raw[:1].isspace():
                continue
            line = raw.strip()
            if _is_noise(line) or line.endswith(":") or len(line) > 80:
                continue
            push(_clean_group_name(line), False)

    return sorted(groups, key=lambda item: (item[0].lower(), item[0]))


def dnf_groups(runner: Runner) -> list[tuple[str, bool]]:
    """Groupes DNF : installes et disponibles (sortie brute de ``dnf group list``)."""
    ok, out = runner.capture(["dnf", "group", "list"])
    if not out.strip():
        ok, out = runner.capture(["dnf", "-q", "group", "list"])
    if not out.strip():
        return []
    return parse_dnf_groups(out)


def parse_dnf_list(output: str) -> list[Pkg]:
    """Analyse ``dnf list`` (installes ou disponibles) : nom, version, depot."""
    pkgs: list[Pkg] = []
    seen: set[str] = set()
    for raw in output.splitlines():
        line = raw.strip()
        if not line or line.endswith(":") or line.startswith(("=", "Last metadata", "Dernière")):
            continue
        tokens = line.split()
        if len(tokens) < 2:
            continue
        name = ARCH_SUFFIX.sub("", tokens[0])
        if not name or name.lower() in ("installed", "available", "paquets", "paquet"):
            continue
        if name in seen:
            continue
        seen.add(name)
        repo = tokens[2] if len(tokens) > 2 else ""
        pkgs.append(Pkg("dnf", name, ident=name, version=tokens[1], remote=repo))
    return pkgs


def available_dnf(runner: Runner, term: str) -> list[Pkg]:
    """Paquets disponibles dans les depots dont le nom contient ``term``."""
    if not term.strip():
        return []
    ok, out = runner.capture(["dnf", "-q", "list", "--available", term.strip()])
    if not out.strip():
        return []
    return parse_dnf_list(out)


def installed_dnf_pkgs(runner: Runner, term: str = "") -> list[Pkg]:
    """Paquets installes (``dnf list --installed``) filtres par ``term``."""
    # rpm -qa est beaucoup plus rapide et donne le meme resultat que dnf list --installed.
    pkgs = installed_rpm_pkgs(runner)
    if not pkgs:
        ok, out = runner.capture(["dnf", "-q", "list", "--installed"])
        if out.strip():
            pkgs = parse_dnf_list(out)
    term = term.strip().lower()
    if term:
        pkgs = [pkg for pkg in pkgs if term in pkg.name.lower() or term in pkg.summary.lower()]
    return pkgs


def parse_pacman_installed(output: str) -> list[Pkg]:
    """Analyse ``pacman -Q`` : « nom version » par ligne."""
    pkgs: list[Pkg] = []
    for raw in output.splitlines():
        parts = raw.split()
        if len(parts) < 2:
            continue
        name, version = parts[0], parts[1]
        pkgs.append(Pkg("pacman", name, ident=name, installed=True, version=version))
    return sorted(pkgs, key=lambda pkg: pkg.name.lower())


def pacman_installed_pkgs(runner: Runner) -> list[Pkg]:
    ok, out = runner.capture(["pacman", "-Q"])
    if not out.strip():
        return []
    return parse_pacman_installed(out)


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
                icon=app_id,
            )
        )
    return items


# ---------------------------------------------------- applications de bureau

# Dossiers de fichiers .desktop : (dossier, source).
DESKTOP_DIRS = (
    ("/usr/share/applications", "rpm"),
    ("/var/lib/flatpak/exports/share/applications", "flatpak"),
    ("~/.local/share/flatpak/exports/share/applications", "flatpak"),
    ("~/.local/share/applications", "rpm"),
)

# Icônes exportées par les applications Flatpak installées.
FLATPAK_ICON_ROOTS = (
    "~/.local/share/flatpak/exports/share/icons/hicolor",
    "/var/lib/flatpak/exports/share/icons/hicolor",
)

FIELD_CODES = ("%U", "%u", "%F", "%f", "%D", "%d", "%n", "%N", "%i", "%c", "%k", "%v", "%m")


@dataclass
class DesktopApp:
    """Application visible dans le menu du bureau (fichier .desktop)."""

    name: str
    icon: str
    app_id: str
    source: str  # "rpm", "flatpak" ou "appimage"
    path: Path
    comment: str = ""
    command: str = ""


def _clean_exec(value: str) -> str:
    """Premier mot de la commande Exec (le programme lancé)."""
    tokens = []
    for raw in value.split():
        if raw in FIELD_CODES or raw.startswith("%"):
            continue
        tokens.append(raw.strip("'\""))
    while tokens and (tokens[0] == "env" or "=" in tokens[0] and "/" not in tokens[0]):
        tokens.pop(0)
    return tokens[0] if tokens else ""


def _parse_desktop_file(path: Path) -> dict[str, str] | None:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    data: dict[str, str] = {}
    in_entry = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("["):
            in_entry = line == "[Desktop Entry]"
            continue
        if not in_entry or not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data.setdefault(key.strip(), value.strip())
    if data.get("Type", "Application") != "Application":
        return None
    if data.get("NoDisplay", "").lower() == "true" or data.get("Hidden", "").lower() == "true":
        return None
    if not data.get("Name"):
        return None
    return data


def desktop_apps() -> list[DesktopApp]:
    """Applications du menu du bureau : RPM, Flatpak et AppImage installées."""
    apps: list[DesktopApp] = []
    seen: set[str] = set()
    for directory_text, source in DESKTOP_DIRS:
        directory = Path(directory_text).expanduser()
        try:
            files = sorted(directory.glob("*.desktop"))
        except OSError:
            continue
        for path in files:
            stem = path.stem
            if source == "rpm":
                # Les raccourcis créés par l'application pour les AppImage.
                if stem.startswith("sysm-"):
                    source_for_file = "appimage"
                elif directory_text.startswith("~"):
                    source_for_file = "user"
                else:
                    source_for_file = "rpm"
            else:
                source_for_file = source
            data = _parse_desktop_file(path)
            if data is None:
                continue
            key = f"{source_for_file}:{stem}"
            if key in seen:
                continue
            seen.add(key)
            command = _clean_exec(data.get("Exec", ""))
            final_source = "rpm" if source_for_file == "user" else source_for_file
            apps.append(
                DesktopApp(
                    name=data["Name"],
                    icon=data.get("Icon", ""),
                    app_id=stem,
                    source=final_source,
                    path=path,
                    comment=data.get("Comment", ""),
                    command=command,
                )
            )
    return apps


def installed_desktop_pkgs() -> list[Pkg]:
    """Applications installées prêtes pour les tuiles (RPM, Flatpak, AppImage)."""
    items: list[Pkg] = []
    seen: set[str] = set()
    for app in desktop_apps():
        if app.source == "flatpak":
            ident = app.app_id
            key = f"flatpak:{ident}"
        elif app.source == "appimage":
            ident = app.app_id
            key = f"appimage:{ident}"
        else:
            ident = app.command or app.app_id
            key = f"dnf:{ident}"
        if key in seen:
            continue
        seen.add(key)
        items.append(
            Pkg(
                app.source,
                app.name,
                ident=ident,
                summary=app.comment,
                installed=True,
                icon=app.icon or (app.app_id if app.source == "flatpak" else ""),
                command=app.command,
                desktop=app.app_id,
            )
        )
    return sorted(items, key=lambda pkg: pkg.name.lower())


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


def system_updates(runner: Runner) -> tuple[int, int]:
    """Nombre de mises a jour disponibles : (paquets DNF, applications Flatpak)."""
    dnf_count = 0
    flatpak_count = 0
    if has_tool("dnf"):
        _ok, out = runner.capture(["dnf", "-q", "check-update"])
        skip = ("last metadata", "dernière", "updating", "mises à jour", "obsoleting", "remplacement",
                "security", "sécurité", "loading", "chargement", "extra", "obsoleting packages")
        for raw in out.splitlines():
            line = raw.strip()
            if not line or line.lower().startswith(skip):
                continue
            parts = line.split()
            if len(parts) >= 3 and "." in parts[0] and re.search(r"\d", parts[1]):
                dnf_count += 1
    if has_tool("flatpak"):
        ok, out = runner.capture(["flatpak", "remote-ls", "--updates", "--columns=application"])
        if ok:
            flatpak_count = len({
                line.strip() for line in out.splitlines()
                if line.strip() and " " not in line.strip()
            })
    return dnf_count, flatpak_count


# ---------------------------------------------------- paquets RPM protégés

# Paquets Fedora dont la suppression casse le système ou le bureau.
# La désinstallation est refusée dans l'interface.
PROTECTED_RPM_EXACT = {
    # Base Fedora
    "fedora-release", "fedora-repos", "fedora-gpg-keys", "fedora-workstation-repositories",
    "fedora-third-party", "fedora-chromium-config", "fedora-flathub-remote",
    "filesystem", "setup", "basesystem", "rootfiles",
    # Noyau, démarrage, micrologiciel
    "kernel", "kernel-core", "kernel-modules", "kernel-modules-core", "kernel-modules-extra",
    "kernel-modules-internal", "kernel-uki-virt", "kernel-tools", "kernel-tools-libs",
    "grub2-common", "grub2-pc", "grub2-pc-modules", "grub2-tools", "grub2-tools-minimal",
    "grub2-tools-extra", "grub2-efi-x64", "grub2-efi-x64-cdboot", "shim-x64", "efi-filesystem",
    "dracut", "dracut-config-generic", "linux-firmware", "linux-firmware-whence", "microcode_ctl",
    # Outils de base
    "bash", "coreutils", "coreutils-common", "glibc", "glibc-common", "glibc-minimal-langpack",
    "util-linux", "util-linux-core", "shadow-utils", "sudo", "pam", "ca-certificates",
    "crypto-policies", "tzdata", "kbd", "kmod", "rpm", "rpm-libs", "rpm-plugin-systemd-inhibit",
    "rpm-sequoia", "rpm-build-libs", "rpm-sign-libs", "dnf", "dnf5", "dnf-plugins-core",
    "dnf-data", "dnf5-data", "libdnf", "libdnf5", "libdnf5-cli", "python3-dnf", "python3-rpm",
    "python3-libdnf", "libsolv", "librepo", "librepo-minimal", "libcomps", "hdrlist",
    "openssh", "openssh-clients", "openssh-server", "openssh-server-common", "openssh-keycat",
    "selinux-policy", "selinux-policy-targeted", "libselinux", "policycoreutils",
    "policycoreutils-python-utils", "checkpolicy",
    # Système et session
    "systemd", "systemd-libs", "systemd-pam", "systemd-udev", "systemd-resolved", "systemd-oomd",
    "systemd-boot-unsigned", "dbus", "dbus-broker", "dbus-common", "dbus-tools", "dbus-libs",
    "polkit", "polkit-libs", "polkit-pkla-compat",
    "NetworkManager", "NetworkManager-libnm", "NetworkManager-bluetooth", "NetworkManager-wifi",
    "NetworkManager-wwan", "wpa_supplicant", "dhcp-client", "iproute", "iputils",
    "firewalld", "firewalld-filesystem",
    # Bureau GNOME (Fedora Workstation)
    "gnome-shell", "mutter", "gnome-session", "gnome-session-wayland-session",
    "gnome-session-xsession", "gdm", "gnome-settings-daemon", "gnome-control-center",
    "gnome-keyring", "gnome-keyring-pam", "gnome-desktop4", "gnome-bluetooth", "gnome-bluetooth-libs",
    "nautilus", "gnome-terminal", "gnome-terminal-nautilus", "gnome-text-editor",
    "gnome-disk-utility", "gnome-system-monitor", "gnome-calculator", "gnome-console",
    "gnome-software", "gnome-initial-setup", "gnome-tour", "gnome-remote-desktop",
    "gnome-shell-extension-background-logo", "gnome-shell-extension-common",
    "xorg-x11-server-Xorg", "xorg-x11-server-Xwayland", "xorg-x11-server-common",
    "pipewire", "wireplumber", "pipewire-pulseaudio", "pipewire-alsa", "pipewire-gstreamer",
    "pipewire-libs", "gstreamer1-plugins-good", "gstreamer1-plugins-good-qt",
    "desktop-file-utils", "shared-mime-info", "xdg-utils", "xdg-desktop-portal",
    "xdg-desktop-portal-gnome", "xdg-user-dirs-gtk",
}

PROTECTED_RPM_PREFIXES = (
    "glibc-", "kernel-core-", "kernel-modules-", "kernel-uki-", "grub2-", "shim-",
    "linux-firmware-", "dracut-", "systemd-", "dbus-", "polkit-", "sudo-", "pam-",
    "selinux-policy-", "policycoreutils-", "NetworkManager-", "dnf5-", "dnf-", "libdnf",
    "rpm-libs", "rpm-plugin-", "python3-dnf", "python3-rpm", "openssh-",
    "gnome-shell-", "gnome-session-", "gdm-", "nautilus-", "gnome-control-center-",
    "gnome-settings-daemon-", "gnome-keyring-", "mutter-", "pipewire-", "wireplumber-",
    "fedora-release-", "fedora-repos-", "fedora-gpg-keys-", "xorg-x11-server-",
    "xdg-desktop-portal-",
)


def _rpm_base(name: str) -> str:
    """Nom de paquet sans architecture ni numéro de version simple."""
    text = name.strip().lower().rstrip("*?")
    for suffix in (".x86_64", ".noarch", ".i686", ".aarch64", ".src", ".fc"):
        if text.endswith(suffix):
            text = text[: -len(suffix)]
    if text.endswith(".fc45") or text.endswith(".fc44") or text.endswith(".fc43") or text.endswith(".fc42"):
        text = text[:-5]
    return text


def is_protected_rpm(name: str) -> bool:
    """Vrai si ce paquet RPM est vital pour Fedora (désinstallation refusée)."""
    base = _rpm_base(name)
    if not base:
        return False
    if base in {item.lower() for item in PROTECTED_RPM_EXACT}:
        return True
    return any(base.startswith(prefix) for prefix in PROTECTED_RPM_PREFIXES)


def protected_in(text: str) -> list[str]:
    """Paquets protégés présents dans une liste d'arguments (« a b », « a,b »)."""
    found: list[str] = []
    for raw in (text or "").replace(",", " ").split():
        if is_protected_rpm(raw) and raw not in found:
            found.append(raw)
    return found
