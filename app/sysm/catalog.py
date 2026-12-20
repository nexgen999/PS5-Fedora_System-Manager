"""Catalogue central des commandes système.

Chaque commande utilisée par l'interface est déclarée ici, une seule fois :
titre français / anglais, commande (gabarit ``argv``), besoin de root, outil
requis et note. Les pages appellent ``run_cmd("<id>")`` et le document
``COMMANDS.md`` est généré depuis ce catalogue (tools/gen_commands_doc.py),
ce qui garantit que la documentation reste à jour.

Gabarits : un jeton ``{args}`` est découpé en plusieurs arguments (comme un
shell), les autres jetons ``{nom}`` sont remplacés par la valeur donnée.
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass

MODULES: dict[str, tuple[str, str]] = {
    "dnf": ("DNF", "DNF"),
    "flatpak": ("Flatpak", "Flatpak"),
    "pacman": ("Pacman", "Pacman"),
    "repos": ("Dépôts", "Repositories"),
    "appimage": ("AppImage", "AppImage"),
    "system": ("Système", "System"),
    "rpm": ("RPM", "RPM"),
}

# L'ordre du dictionnaire est l'ordre d'affichage dans les pages et dans COMMANDS.md.
GROUPS: dict[str, tuple[str, str]] = {
    "info": ("Informations système", "System information"),
    "updates": ("Mises à jour", "Updates"),
    "install": ("Installer", "Install"),
    "remove": ("Désinstaller", "Remove"),
    "search": ("Rechercher et informations", "Search and information"),
    "history": ("Historique", "Transaction history"),
    "list": ("Lister et informations", "List and information"),
    "services": ("Services systemd", "systemd services"),
    "firewall": ("Pare-feu (firewalld)", "Firewall (firewalld)"),
    "clock": ("Date et heure", "Date and time"),
    "clean": ("Nettoyage", "Cleanup"),
    "kernel": ("Noyau et micrologiciel", "Kernel and firmware"),
    "query": ("Interroger les paquets RPM", "Query RPM packages"),
    "maintenance": ("Entretien", "Maintenance"),
    "dnf": ("Dépôts RPM (DNF)", "RPM repositories (DNF)"),
    "flatpak": ("Dépôts Flatpak", "Flatpak remotes"),
}


@dataclass(frozen=True)
class Cmd:
    id: str
    module: str
    group: str
    label: str
    label_en: str
    argv: tuple[str, ...]
    root: bool = False
    need: str | None = None
    note: str = ""
    note_en: str = ""

    def title(self, lang: str = "fr") -> str:
        return self.label_en if lang == "en" else self.label


def _c(
    id: str,
    module: str,
    group: str,
    label: str,
    label_en: str,
    argv: str | tuple[str, ...],
    root: bool = False,
    need: str | None = None,
    note: str = "",
    note_en: str = "",
) -> Cmd:
    tokens: tuple[str, ...] | list[str] = shlex.split(argv) if isinstance(argv, str) else argv
    return Cmd(id, module, group, label, label_en, tuple(tokens), root, need, note, note_en)


COMMANDS: tuple[Cmd, ...] = (
    # ------------------------------------------------------------------- DNF
    _c("dnf.check-update", "dnf", "updates", "Vérifier les mises à jour disponibles",
       "Check for available updates", "dnf check-update", need="dnf"),
    _c("dnf.upgrade", "dnf", "updates", "Mettre à jour tout le système",
       "Update the whole system", "dnf upgrade -y", root=True, need="dnf"),
    _c("dnf.upgrade-refresh", "dnf", "updates", "Rafraîchir les métadonnées puis tout mettre à jour",
       "Refresh metadata, then update everything", "dnf upgrade --refresh -y", root=True, need="dnf"),
    _c("dnf.upgrade-security", "dnf", "updates", "Installer seulement les mises à jour de sécurité",
       "Install security updates only", "dnf upgrade --security -y", root=True, need="dnf"),
    _c("dnf.upgrade-pkg", "dnf", "updates", "Mettre à jour un paquet précis",
       "Update one package", ("dnf", "upgrade", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.distro-sync", "dnf", "updates", "Synchroniser les paquets avec les dépôts",
       "Sync installed packages with the repositories", "dnf distro-sync -y", root=True, need="dnf",
       note="Alignement sur les versions des dépôts (utile après un changement de dépôt).",
       note_en="Aligns packages on repository versions (useful after changing a repository)."),
    _c("dnf.downgrade", "dnf", "updates", "Rétrograder un paquet vers la version précédente",
       "Downgrade a package to the previous version", ("dnf", "downgrade", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.install", "dnf", "install", "Installer un paquet", "Install a package",
       ("dnf", "install", "-y", "{args}"), root=True, need="dnf",
       note="Plusieurs paquets : sépare-les par une espace.",
       note_en="Several packages: separate them with a space."),
    _c("dnf.reinstall", "dnf", "install", "Réinstaller un paquet", "Reinstall a package",
       ("dnf", "reinstall", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.install-local", "dnf", "install", "Installer un fichier .rpm local",
       "Install a local .rpm file", ("dnf", "install", "-y", "{path}"), root=True, need="dnf"),
    _c("dnf.group-list", "dnf", "install", "Lister les groupes de paquets",
       "List package groups", "dnf group list", need="dnf"),
    _c("dnf.group-install", "dnf", "install", "Installer un groupe de paquets",
       "Install a package group", ("dnf", "group", "install", "-y", "{args}"), root=True, need="dnf",
       note="Exemples : \"Development Tools\", \"Design Suite\".",
       note_en="Examples: \"Development Tools\", \"Design Suite\"."),
    _c("dnf.group-remove", "dnf", "remove", "Désinstaller un groupe de paquets",
       "Remove a package group", ("dnf", "group", "remove", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.remove", "dnf", "remove", "Désinstaller un paquet", "Remove a package",
       ("dnf", "remove", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.autoremove", "dnf", "remove", "Supprimer les paquets orphelins",
       "Remove orphaned packages", "dnf autoremove -y", root=True, need="dnf",
       note="Supprime les dépendances qui ne servent plus à rien.",
       note_en="Removes dependencies that are no longer needed."),
    _c("dnf.search", "dnf", "search", "Rechercher un paquet", "Search for a package",
       ("dnf", "search", "{args}"), need="dnf"),
    _c("dnf.info", "dnf", "search", "Afficher la fiche d'un paquet", "Show package details",
       ("dnf", "info", "{args}"), need="dnf"),
    _c("dnf.list-installed", "dnf", "search", "Lister les paquets installés", "List installed packages",
       "dnf list --installed", need="dnf"),
    _c("dnf.list-available", "dnf", "search", "Lister les paquets disponibles",
       "List available packages", "dnf list --available", need="dnf"),
    _c("dnf.provides", "dnf", "search", "Trouver le paquet qui fournit un fichier ou une commande",
       "Find the package that provides a file or command", ("dnf", "provides", "{args}"), need="dnf",
       note="Exemple : */bin/htop.", note_en="Example: */bin/htop."),
    _c("dnf.repoquery-files", "dnf", "search", "Lister les fichiers installés par un paquet",
       "List the files installed by a package", ("dnf", "repoquery", "-l", "{args}"), need="dnf"),
    _c("dnf.history", "dnf", "history", "Afficher l'historique des transactions",
       "Show transaction history", "dnf history", need="dnf"),
    _c("dnf.history-info", "dnf", "history", "Afficher le détail d'une transaction",
       "Show one transaction", ("dnf", "history", "info", "{args}"), need="dnf",
       note="Remplace l'argument par le numéro (ID) de la transaction.",
       note_en="Replace the argument with the transaction number (ID)."),
    _c("dnf.history-undo", "dnf", "history", "Annuler une transaction",
       "Undo a transaction", ("dnf", "history", "undo", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.history-rollback", "dnf", "history", "Revenir à l'état d'une transaction",
       "Roll back to a transaction", ("dnf", "history", "rollback", "-y", "{args}"), root=True, need="dnf"),
    _c("dnf.clean-all", "dnf", "clean", "Nettoyer le cache de DNF", "Clean the DNF cache",
       "dnf clean all", root=True, need="dnf"),
    _c("dnf.makecache", "dnf", "clean", "Reconstruire le cache des métadonnées",
       "Rebuild the metadata cache", "dnf makecache", root=True, need="dnf"),

    # --------------------------------------------------------------- Dépôts DNF
    _c("repo.dnf-list", "repos", "dnf", "Lister tous les dépôts RPM (activés et désactivés)",
       "List all RPM repositories (enabled and disabled)", "dnf repolist --all", need="dnf"),
    _c("repo.dnf-refresh", "repos", "dnf", "Forcer le rafraîchissement des dépôts",
       "Force a refresh of the repositories", "dnf makecache --refresh", root=True, need="dnf"),
    _c("repo.dnf-add-url", "repos", "dnf", "Ajouter un dépôt depuis l'URL d'un fichier .repo",
       "Add a repository from the URL of a .repo file",
       ("dnf", "config-manager", "addrepo", "--from-repofile={url}"), root=True, need="dnf",
       note="Commande de dnf5 (Fedora 41 et plus récent).",
       note_en="dnf5 command (Fedora 41 and newer)."),
    _c("repo.dnf-add-url4", "repos", "dnf", "Ajouter un dépôt depuis l'URL d'un fichier .repo (dnf4)",
       "Add a repository from the URL of a .repo file (dnf4)",
       ("dnf", "config-manager", "--add-repo", "{url}"), root=True, need="dnf",
       note="Ancienne commande de dnf4.", note_en="Older dnf4 command."),
    _c("repo.dnf-enable", "repos", "dnf", "Activer un dépôt (dnf5)", "Enable a repository (dnf5)",
       ("dnf", "config-manager", "setopt", "{id}.enabled=1"), root=True, need="dnf"),
    _c("repo.dnf-disable", "repos", "dnf", "Désactiver un dépôt (dnf5)", "Disable a repository (dnf5)",
       ("dnf", "config-manager", "setopt", "{id}.enabled=0"), root=True, need="dnf"),
    _c("repo.dnf-enable4", "repos", "dnf", "Activer un dépôt (dnf4)", "Enable a repository (dnf4)",
       ("dnf", "config-manager", "--set-enabled", "{id}"), root=True, need="dnf"),
    _c("repo.dnf-disable4", "repos", "dnf", "Désactiver un dépôt (dnf4)", "Disable a repository (dnf4)",
       ("dnf", "config-manager", "--set-disabled", "{id}"), root=True, need="dnf"),

    # --------------------------------------------------------------- Dépôts Flatpak
    _c("repo.flatpak-remotes", "repos", "flatpak", "Lister les dépôts Flatpak (y compris désactivés)",
       "List Flatpak remotes (including disabled ones)",
       ("flatpak", "remotes", "--show-disabled", "--columns=name,url,options"), need="flatpak"),
    _c("repo.flatpak-add-flathub", "repos", "flatpak", "Ajouter le dépôt Flathub",
       "Add the Flathub repository",
       ("flatpak", "remote-add", "--if-not-exists", "flathub",
        "https://flathub.org/repo/flathub.flatpakrepo"), need="flatpak"),
    _c("repo.flatpak-add", "repos", "flatpak", "Ajouter un dépôt Flatpak",
       "Add a Flatpak repository", ("flatpak", "remote-add", "--if-not-exists", "{name}", "{url}"),
       need="flatpak",
       note="Flatpak demande l'autorisation lui-même (polkit).",
       note_en="Flatpak asks for authorization itself (polkit)."),
    _c("repo.flatpak-delete", "repos", "flatpak", "Supprimer un dépôt Flatpak",
       "Delete a Flatpak repository", ("flatpak", "remote-delete", "{name}"), need="flatpak"),
    _c("repo.flatpak-enable", "repos", "flatpak", "Activer un dépôt Flatpak",
       "Enable a Flatpak repository", ("flatpak", "remote-modify", "--enable", "{name}"), need="flatpak"),
    _c("repo.flatpak-disable", "repos", "flatpak", "Désactiver un dépôt Flatpak",
       "Disable a Flatpak repository", ("flatpak", "remote-modify", "--disable", "{name}"), need="flatpak"),

    # ----------------------------------------------------------------- Flatpak
    _c("flatpak.update-all", "flatpak", "updates", "Mettre à jour toutes les applications Flatpak",
       "Update all Flatpak applications", "flatpak update -y", need="flatpak"),
    _c("flatpak.update-app", "flatpak", "updates", "Mettre à jour une application Flatpak",
       "Update one Flatpak application", ("flatpak", "update", "-y", "{args}"), need="flatpak"),
    _c("flatpak.install", "flatpak", "install", "Installer une application Flatpak",
       "Install a Flatpak application", ("flatpak", "install", "-y", "{remote}", "{args}"),
       need="flatpak",
       note="Le dépôt (« flathub » par défaut) précède l'identifiant de l'application.",
       note_en="The remote (\"flathub\" by default) comes before the application ID."),
    _c("flatpak.install-file", "flatpak", "install", "Installer depuis un fichier .flatpak ou .flatpakref",
       "Install from a .flatpak or .flatpakref file", ("flatpak", "install", "-y", "{path}"),
       need="flatpak"),
    _c("flatpak.uninstall", "flatpak", "remove", "Désinstaller une application Flatpak",
       "Uninstall a Flatpak application", ("flatpak", "uninstall", "-y", "{args}"), need="flatpak"),
    _c("flatpak.uninstall-data", "flatpak", "remove", "Désinstaller une application et ses données",
       "Uninstall an application and delete its data",
       ("flatpak", "uninstall", "-y", "--delete-data", "{args}"), need="flatpak"),
    _c("flatpak.uninstall-unused", "flatpak", "remove", "Supprimer les runtimes qui ne servent plus",
       "Remove unused runtimes", "flatpak uninstall -y --unused", need="flatpak"),
    _c("flatpak.uninstall-all", "flatpak", "remove", "Désinstaller toutes les applications Flatpak",
       "Uninstall every Flatpak application", "flatpak uninstall -y --all", need="flatpak"),
    _c("flatpak.list-apps", "flatpak", "list", "Lister les applications Flatpak installées",
       "List installed Flatpak applications", "flatpak list --app", need="flatpak"),
    _c("flatpak.list-all", "flatpak", "list", "Lister applications et runtimes Flatpak",
       "List Flatpak applications and runtimes", "flatpak list", need="flatpak"),
    _c("flatpak.info", "flatpak", "list", "Afficher la fiche d'une application Flatpak",
       "Show Flatpak application details", ("flatpak", "info", "{args}"), need="flatpak"),
    _c("flatpak.info-permissions", "flatpak", "list", "Afficher les permissions d'une application",
       "Show an application's permissions",
       ("flatpak", "info", "--show-permissions", "{args}"), need="flatpak"),
    _c("flatpak.run", "flatpak", "list", "Lancer une application Flatpak",
       "Run a Flatpak application", ("flatpak", "run", "{args}"), need="flatpak"),
    _c("app.launch", "rpm", "list", "Lancer une application du menu",
       "Launch a menu application", ("gtk-launch", "{args}"), need="gtk-launch"),
    _c("flatpak.kill", "flatpak", "list", "Arrêter une application Flatpak en cours d'exécution",
       "Stop a running Flatpak application", ("flatpak", "kill", "{args}"), need="flatpak"),
    _c("flatpak.search", "flatpak", "search", "Rechercher une application Flatpak",
       "Search for a Flatpak application", ("flatpak", "search", "{args}"), need="flatpak"),
    _c("flatpak.repair-user", "flatpak", "maintenance", "Réparer l'installation Flatpak de l'utilisateur",
       "Repair the user's Flatpak installation", "flatpak repair --user", need="flatpak"),
    _c("flatpak.repair-system", "flatpak", "maintenance", "Réparer l'installation Flatpak du système",
       "Repair the system Flatpak installation", "flatpak repair", need="flatpak"),
    _c("flatpak.update-appstream", "flatpak", "maintenance", "Actualiser les métadonnées du magasin (appstream)",
       "Refresh store metadata (appstream)", "flatpak update --appstream -y", need="flatpak"),
    _c("flatpak.history", "flatpak", "maintenance", "Afficher l'historique des opérations Flatpak",
       "Show Flatpak operation history", "flatpak history", need="flatpak"),

    # ------------------------------------------------------------------ Pacman
    _c("pacman.sync-upgrade", "pacman", "updates", "Mettre à jour tout le système (synchroniser + mise à jour)",
       "Update the whole system (sync + upgrade)", "pacman -Syu --noconfirm", root=True, need="pacman"),
    _c("pacman.refresh", "pacman", "updates", "Synchroniser seulement les bases de paquets",
       "Sync package databases only", "pacman -Sy", root=True, need="pacman",
       note="À éviter seul : préfère « -Syu » pour ne pas casser les dépendances.",
       note_en="Avoid using alone: prefer \"-Syu\" to keep dependencies consistent."),
    _c("pacman.upgradable", "pacman", "updates", "Lister les paquets à mettre à jour",
       "List upgradable packages", "pacman -Qu", need="pacman"),
    _c("pacman.sysupgrade", "pacman", "updates", "Mettre à jour les paquets installés",
       "Upgrade installed packages", "pacman -Su --noconfirm", root=True, need="pacman"),
    _c("pacman.install", "pacman", "install", "Installer un paquet", "Install a package",
       ("pacman", "-S", "--noconfirm", "{args}"), root=True, need="pacman"),
    _c("pacman.install-local", "pacman", "install", "Installer un paquet local (.pkg.tar.zst)",
       "Install a local package (.pkg.tar.zst)", ("pacman", "-U", "--noconfirm", "{path}"),
       root=True, need="pacman"),
    _c("pacman.download-only", "pacman", "install", "Télécharger un paquet sans l'installer",
       "Download a package without installing it", ("pacman", "-Sw", "--noconfirm", "{args}"),
       root=True, need="pacman"),
    _c("pacman.remove", "pacman", "remove", "Désinstaller un paquet",
       "Remove a package", ("pacman", "-R", "--noconfirm", "{args}"), root=True, need="pacman"),
    _c("pacman.remove-deps", "pacman", "remove", "Désinstaller un paquet et ses dépendances inutiles",
       "Remove a package and its unused dependencies",
       ("pacman", "-Rns", "--noconfirm", "{args}"), root=True, need="pacman"),
    _c("pacman.remove-orphans", "pacman", "remove", "Supprimer les paquets orphelins",
       "Remove orphaned packages",
       ("sh", "-c", "pacman -Qtdq | pacman -Rns --noconfirm -"), root=True, need="pacman"),
    _c("pacman.search", "pacman", "search", "Rechercher un paquet", "Search for a package",
       ("pacman", "-Ss", "{args}"), need="pacman"),
    _c("pacman.search-installed", "pacman", "search", "Rechercher parmi les paquets installés",
       "Search installed packages", ("pacman", "-Qs", "{args}"), need="pacman"),
    _c("pacman.list-installed", "pacman", "search", "Lister les paquets installés",
       "List installed packages", "pacman -Q", need="pacman"),
    _c("pacman.explicit", "pacman", "search", "Lister les paquets installés volontairement",
       "List explicitly installed packages", "pacman -Qe", need="pacman"),
    _c("pacman.info", "pacman", "search", "Afficher la fiche d'un paquet", "Show package details",
       ("pacman", "-Qi", "{args}"), need="pacman"),
    _c("pacman.files", "pacman", "search", "Lister les fichiers d'un paquet",
       "List the files of a package", ("pacman", "-Ql", "{args}"), need="pacman"),
    _c("pacman.owns", "pacman", "search", "Trouver le paquet qui possède un fichier",
       "Find the package that owns a file", ("pacman", "-Qo", "{args}"), need="pacman"),
    _c("pacman.clean-cache", "pacman", "clean", "Nettoyer le cache des paquets non installés",
       "Clean the cache of uninstalled packages", "pacman -Sc --noconfirm", root=True, need="pacman"),
    _c("pacman.clean-all", "pacman", "clean", "Vider tout le cache des paquets",
       "Empty the whole package cache", "pacman -Scc --noconfirm", root=True, need="pacman"),
    _c("pacman.check-dbs", "pacman", "clean", "Vérifier la cohérence de la base locale",
       "Check local database consistency", "pacman -Dk", need="pacman"),

    # ----------------------------------------------------------------- AppImage
    _c("appimage.chmod", "appimage", "maintenance", "Rendre une AppImage exécutable",
       "Make an AppImage executable", ("chmod", "+x", "{path}")),
    _c("appimage.run", "appimage", "maintenance", "Lancer une AppImage", "Run an AppImage",
       ("{path}",)),
    _c("appimage.remove", "appimage", "maintenance", "Supprimer une AppImage",
       "Delete an AppImage", ("rm", "-f", "{path}")),

    # ------------------------------------------------------------------ Système
    _c("sys.hostnamectl", "system", "info", "Afficher la fiche complète du système",
       "Show full system information", "hostnamectl"),
    _c("sys.uname", "system", "info", "Afficher la version du noyau et de la machine",
       "Show kernel and machine version", "uname -a"),
    _c("sys.disk", "system", "info", "Afficher l'espace disque de chaque partition",
       "Show disk space of each partition", "df -h"),
    _c("sys.memory", "system", "info", "Afficher l'utilisation de la mémoire",
       "Show memory usage", "free -h"),
    _c("sys.uptime", "system", "info", "Afficher depuis combien de temps le système tourne",
       "Show how long the system has been running", "uptime"),
    _c("sys.services-running", "system", "services", "Lister les services en cours d'exécution",
       "List running services", "systemctl list-units --type=service --state=running --no-pager"),
    _c("sys.failed-units", "system", "services", "Lister les services en échec",
       "List failed units", "systemctl --failed --no-pager"),
    _c("sys.service-status", "system", "services", "Afficher l'état d'un service",
       "Show a service's status", ("systemctl", "status", "{service}", "--no-pager"),
       need="systemctl"),
    _c("sys.service-start", "system", "services", "Démarrer un service", "Start a service",
       ("systemctl", "start", "{service}"), root=True, need="systemctl"),
    _c("sys.service-restart", "system", "services", "Redémarrer un service", "Restart a service",
       ("systemctl", "restart", "{service}"), root=True, need="systemctl"),
    _c("sys.service-stop", "system", "services", "Arrêter un service", "Stop a service",
       ("systemctl", "stop", "{service}"), root=True, need="systemctl"),
    _c("sys.service-enable", "system", "services", "Activer un service au démarrage",
       "Enable a service at boot", ("systemctl", "enable", "--now", "{service}"),
       root=True, need="systemctl"),
    _c("sys.service-disable", "system", "services", "Désactiver un service au démarrage",
       "Disable a service at boot", ("systemctl", "disable", "--now", "{service}"),
       root=True, need="systemctl"),
    _c("sys.errors-boot", "system", "services", "Afficher les erreurs du dernier démarrage",
       "Show errors from the last boot", "journalctl -p 3 -b --no-pager"),
    _c("sys.boot-log", "system", "services", "Afficher le journal du dernier démarrage",
       "Show the last boot log", "journalctl -b --no-pager"),
    _c("sys.fw-state", "system", "firewall", "Vérifier si le pare-feu est actif",
       "Check whether the firewall is running", "firewall-cmd --state", need="firewall-cmd"),
    _c("sys.fw-list", "system", "firewall", "Afficher les règles du pare-feu",
       "Show firewall rules", "firewall-cmd --list-all", need="firewall-cmd"),
    _c("sys.fw-reload", "system", "firewall", "Recharger le pare-feu", "Reload the firewall",
       "firewall-cmd --reload", root=True, need="firewall-cmd"),
    _c("sys.fw-open-port", "system", "firewall", "Ouvrir un port dans le pare-feu",
       "Open a port in the firewall", ("firewall-cmd", "--permanent", "--add-port={args}"),
       root=True, need="firewall-cmd",
       note="Exemple : 8080/tcp. Le rechargement du pare-feu se fait ensuite avec « Recharger ».",
       note_en="Example: 8080/tcp. Then reload the firewall with \"Reload\"."),
    _c("sys.timedatectl", "system", "clock", "Afficher la date, l'heure et le fuseau horaire",
       "Show date, time and timezone", "timedatectl"),
    _c("sys.ntp-on", "system", "clock", "Activer la synchronisation automatique de l'heure (NTP)",
       "Turn on automatic time sync (NTP)", "timedatectl set-ntp true", root=True),
    _c("sys.timezone", "system", "clock", "Changer le fuseau horaire", "Change the timezone",
       ("timedatectl", "set-timezone", "{args}"), root=True,
       note="Exemple : Europe/Paris.", note_en="Example: Europe/Paris."),
    _c("sys.journal-vacuum", "system", "clean", "Réduire la taille du journal système",
       "Shrink the system journal", ("journalctl", "--vacuum-size={args}"), root=True,
       note="Taille à conserver, par exemple 100M ou 1G.",
       note_en="Size to keep, for example 100M or 1G."),
    _c("sys.cache-thumbnails", "system", "clean", "Vider le cache des miniatures",
       "Clear the thumbnail cache", ("sh", "-c", "rm -rf \"$HOME/.cache/thumbnails\"/*")),
    _c("sys.firmware-refresh", "system", "kernel", "Rechercher des mises à jour de micrologiciel",
       "Look for firmware updates", "fwupdmgr refresh --force", need="fwupdmgr"),
    _c("sys.firmware-updates", "system", "kernel", "Lister les mises à jour de micrologiciel disponibles",
       "List available firmware updates", "fwupdmgr get-updates", need="fwupdmgr"),
    _c("sys.firmware-update", "system", "kernel", "Installer les mises à jour de micrologiciel",
       "Install firmware updates", "fwupdmgr update -y", need="fwupdmgr"),
    _c("sys.initramfs", "system", "kernel", "Reconstruire l'initramfs du noyau actuel",
       "Rebuild the current kernel initramfs", "dracut --force --verbose", root=True, need="dracut",
       note="Opération sensible : à lancer seulement en cas de problème de démarrage.",
       note_en="Sensitive operation: only run if the system has boot problems."),

    # ---------------------------------------------------------------------- RPM
    _c("rpm.list-all", "rpm", "query", "Lister tous les paquets RPM installés",
       "List every installed RPM package", "rpm -qa", need="rpm"),
    _c("rpm.query", "rpm", "query", "Vérifier si un paquet RPM est installé",
       "Check whether an RPM package is installed", ("rpm", "-q", "{args}"), need="rpm"),
    _c("rpm.info", "rpm", "query", "Afficher la fiche d'un paquet RPM installé",
       "Show details of an installed RPM package", ("rpm", "-qi", "{args}"), need="rpm"),
    _c("rpm.files", "rpm", "query", "Lister les fichiers d'un paquet RPM installé",
       "List the files of an installed RPM package", ("rpm", "-ql", "{args}"), need="rpm"),
    _c("rpm.owner", "rpm", "query", "Trouver le paquet RPM propriétaire d'un fichier",
       "Find the RPM package that owns a file", ("rpm", "-qf", "{args}"), need="rpm"),
    _c("rpm.verify-pkg", "rpm", "query", "Vérifier l'intégrité d'un paquet RPM",
       "Verify an RPM package's integrity", ("rpm", "-V", "{args}"), need="rpm"),
    _c("rpm.verify-all", "rpm", "query", "Vérifier l'intégrité de tous les paquets RPM",
       "Verify the integrity of every RPM package", "rpm -Va --nofiles --nodigest", need="rpm",
       note="Peut prendre plusieurs minutes.", note_en="May take several minutes."),
)

BY_ID: dict[str, Cmd] = {cmd.id: cmd for cmd in COMMANDS}


def get(cmd_id: str) -> Cmd:
    return BY_ID[cmd_id]


def title(cmd_id: str, lang: str = "fr") -> str:
    return BY_ID[cmd_id].title(lang)


def argv_of(cmd_id: str, **params: object) -> list[str]:
    """Construit la liste d'arguments finale à partir du gabarit."""
    cmd = BY_ID[cmd_id]
    missing = [name for name in params if name not in " ".join(cmd.argv)]
    result: list[str] = []
    for token in cmd.argv:
        if token == "{args}":
            result.extend(shlex.split(str(params.get("args", ""))))
            continue
        try:
            result.append(token.format(**params))
        except KeyError as exc:
            raise KeyError(f"{cmd_id}: paramètre manquant {exc}") from exc
    del missing
    return result


def preview(cmd_id: str, with_sudo: bool = True, **params: object) -> str:
    """Commande lisible pour l'interface : les valeurs manquantes restent visibles."""
    cmd = BY_ID[cmd_id]
    text = " ".join(cmd.argv)
    for key, value in params.items():
        text = text.replace("{" + key + "}", str(value))
    text = text.replace("{args}", "…")
    prefix = "sudo " if (with_sudo and cmd.root) else ""
    return prefix + text
