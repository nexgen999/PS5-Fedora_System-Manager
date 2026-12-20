#!/usr/bin/env python3
"""Génère COMMANDS.md à partir du catalogue des commandes (app/sysm/catalog.py).

Usage : python3 tools/gen_commands_doc.py
Le document liste chaque commande par module et par groupe, avec sa commande
exacte (préfixée par ``sudo`` quand elle demande les droits root), son rôle et
une note éventuelle. Relancer le script après toute modification du catalogue.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from sysm import catalog  # noqa: E402

MODULE_ORDER = ("dnf", "flatpak", "pacman", "repos", "appimage", "system", "rpm")

# Ordre d'affichage des groupes à l'intérieur d'un module (sinon ordre du catalogue).
GROUP_ORDER = (
    "info", "updates", "install", "remove", "search", "history", "list",
    "services", "firewall", "clock", "clean", "kernel", "query", "maintenance",
    "dnf", "flatpak",
)

EXTRA_NOTES = {
    "appimage": [
        "Le téléchargement depuis un lien est fait par le module réseau intégré (équivalent : "
        "`curl -L -o ~/Applications/MonApp.AppImage <URL>`), avec barre de progression et "
        "vérification du format exécutable Linux.",
        "L'installation depuis un fichier local copie le fichier dans `~/Applications` "
        "(équivalent : `cp MonApp.AppImage ~/Applications/`) puis applique `chmod +x`.",
        "Le raccourci de menu écrit `~/.local/share/applications/sysm-<nom>.desktop` "
        "(Exec pointant vers l'AppImage, Icon=application-x-executable).",
    ],
    "repos": [
        "Supprimer un dépôt RPM retire sa section du fichier `.repo` (écriture avec "
        "`sudo tee <fichier>`, section retirée) ; le fichier est supprimé s'il devient vide.",
        "Ajouter un dépôt RPM manuellement écrit `/etc/yum.repos.d/<id>.repo` "
        "(`sudo tee /etc/yum.repos.d/<id>.repo`).",
        "Les commandes Flatpak de gestion des dépôts (remote-add, remote-delete, "
        "remote-modify) demandent l'autorisation via polkit, sans `sudo`.",
    ],
}

NOT_INCLUDED = [
    ("DNF", "`dnf system-upgrade` (passage de version Fedora) : réservé à une opération "
            "majeure, à faire avec la documentation officielle."),
    ("DNF", "`dnf mark install/uninstall`, `dnf versionlock`, `dnf repoquery --whatrequires` : "
            "utilitaires avancés, ajoutables plus tard."),
    ("Flatpak", "`flatpak override` (permissions fines), `flatpak create-usb`, "
                "`flatpak build-*` : pour utilisateurs avancés."),
    ("Pacman", "`pacman-key`, `makepkg`, `reflector` : spécifiques à Arch, hors périmètre Fedora."),
    ("Système", "GRUB/BLS (`grub2-mkconfig`), gestion des utilisateurs (`useradd`, `passwd`), "
                "NetworkManager (`nmcli`), imprimantes (`lpadmin`), Bluetooth (`bluetoothctl`), "
                "Snapshots Btrfs/Snapper : à ajouter si besoin."),
    ("Système", "`rpm --import` de clés GPG et `rpm -e` (désinstallation forcée) : "
                "préférer `dnf` pour garder la base cohérente."),
]


def command_text(cmd: catalog.Cmd) -> str:
    text = " ".join(cmd.argv)
    if cmd.root:
        text = "sudo " + text
    return text


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def group_key(cmd: catalog.Cmd) -> tuple[int, int, int]:
    module_index = MODULE_ORDER.index(cmd.module) if cmd.module in MODULE_ORDER else len(MODULE_ORDER)
    group_index = GROUP_ORDER.index(cmd.group) if cmd.group in GROUP_ORDER else len(GROUP_ORDER)
    return module_index, group_index, catalog.COMMANDS.index(cmd)


def main() -> int:
    commands = sorted(catalog.COMMANDS, key=group_key)
    lines: list[str] = []
    lines.append("# Commandes de PS5 Fedora - System Manager")
    lines.append("")
    lines.append("Ce document liste **toutes les commandes** que l'application sait lancer, "
                 "classées par module puis par groupe. Il est généré automatiquement depuis "
                 "le catalogue `app/sysm/catalog.py` :")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 tools/gen_commands_doc.py")
    lines.append("```")
    lines.append("")
    lines.append("Conventions :")
    lines.append("")
    lines.append("- `sudo …` : la commande a besoin des droits root. L'application la lance "
                 "avec `pkexec` (fenêtre d'autorisation graphique) ; la commande affichée "
                 "dans le terminal garde le préfixe `sudo`.")
    lines.append("- Sans `sudo` : la commande tourne avec les droits de l'utilisateur "
                 "(recherche, listes, Flatpak qui gère lui-même polkit, etc.).")
    lines.append("- Chaque bouton de l'interface affiche la commande exacte qu'il exécute. "
                 "La sortie s'affiche dans le terminal, à droite.")
    lines.append("- Les options `-y` / `--noconfirm` évitent toute question interactive "
                 "dans le terminal.")
    lines.append("- Les jetons entre accolades (`{args}`, `{path}`, `{id}`, `{url}`, `{name}`, "
                 "`{service}`…) sont remplacés par la valeur saisie dans l'interface ou "
                 "choisie (fichier, URL). `{args}` peut contenir plusieurs valeurs séparées "
                 "par des espaces.")
    lines.append("")
    lines.append("## Sommaire")
    lines.append("")
    for module in MODULE_ORDER:
        count = sum(1 for c in commands if c.module == module)
        if not count:
            continue
        name = catalog.MODULES[module][0]
        anchor = name.lower().replace(" ", "-").replace("è", "e").replace("é", "e")
        lines.append(f"- [{name}](#{anchor}) — {count} commande(s)")
    lines.append(f"- [Total](#total) — {len(commands)} commande(s)")
    lines.append("")
    lines.append("## Total")
    lines.append("")
    lines.append(f"**{len(commands)} commandes** réparties dans {len(MODULE_ORDER)} modules.")
    lines.append("")

    for module in MODULE_ORDER:
        module_commands = [c for c in commands if c.module == module]
        if not module_commands:
            continue
        lines.append(f"## {catalog.MODULES[module][0]}")
        lines.append("")
        groups: list[str] = []
        for cmd in module_commands:
            if cmd.group not in groups:
                groups.append(cmd.group)
        groups.sort(key=lambda g: GROUP_ORDER.index(g) if g in GROUP_ORDER else len(GROUP_ORDER))
        for group in groups:
            group_cmds = [c for c in module_commands if c.group == group]
            title = catalog.GROUPS[group][0]
            lines.append(f"### {title}")
            lines.append("")
            lines.append("| Commande | Rôle | Note |")
            lines.append("| --- | --- | --- |")
            for cmd in group_cmds:
                note = cmd.note if cmd.note else ""
                if cmd.need and not note:
                    note = f"Outil requis : `{cmd.need}`"
                elif cmd.need:
                    note = f"{note} Outil requis : `{cmd.need}`"
                lines.append(f"| `{cell(command_text(cmd))}` | {cell(cmd.label)} | {cell(note)} |")
            lines.append("")
        for extra in EXTRA_NOTES.get(module, []):
            lines.append(f"> {extra}")
            lines.append("")
        lines.append("")

    lines.append("## À voir plus tard (non inclus volontairement)")
    lines.append("")
    lines.append("Ces commandes existent mais n'ont pas été ajoutées pour rester simple et sûr :")
    lines.append("")
    for module, note in NOT_INCLUDED:
        lines.append(f"- **{module}** — {note}")
    lines.append("")

    output = ROOT / "COMMANDS.md"
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{output.name} : {len(commands)} commandes, {len(lines)} lignes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
