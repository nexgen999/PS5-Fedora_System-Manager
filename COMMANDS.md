# Commandes de PS5 Fedora - System Manager

Ce document liste **toutes les commandes** que l'application sait lancer, classées par module puis par groupe. Il est généré automatiquement depuis le catalogue `app/sysm/catalog.py` :

```bash
python3 tools/gen_commands_doc.py
```

Conventions :

- `sudo …` : la commande a besoin des droits root. L'application la lance avec `pkexec` (fenêtre d'autorisation graphique) ; la commande affichée dans le terminal garde le préfixe `sudo`.
- Sans `sudo` : la commande tourne avec les droits de l'utilisateur (recherche, listes, Flatpak qui gère lui-même polkit, etc.).
- Chaque bouton de l'interface affiche la commande exacte qu'il exécute. La sortie s'affiche dans le terminal, à droite.
- Les options `-y` / `--noconfirm` évitent toute question interactive dans le terminal.
- Les jetons entre accolades (`{args}`, `{path}`, `{id}`, `{url}`, `{name}`, `{service}`…) sont remplacés par la valeur saisie dans l'interface ou choisie (fichier, URL). `{args}` peut contenir plusieurs valeurs séparées par des espaces.

## Sommaire

- [DNF](#dnf) — 27 commande(s)
- [Flatpak](#flatpak) — 19 commande(s)
- [Pacman](#pacman) — 20 commande(s)
- [Dépôts](#depôts) — 14 commande(s)
- [AppImage](#appimage) — 3 commande(s)
- [Système](#systeme) — 28 commande(s)
- [RPM](#rpm) — 8 commande(s)
- [Total](#total) — 119 commande(s)

## Total

**119 commandes** réparties dans 7 modules.

## DNF

### Mises à jour

| Commande | Rôle | Note |
| --- | --- | --- |
| `dnf check-update` | Vérifier les mises à jour disponibles | Outil requis : `dnf` |
| `sudo dnf upgrade -y` | Mettre à jour tout le système | Outil requis : `dnf` |
| `sudo dnf upgrade --refresh -y` | Rafraîchir les métadonnées puis tout mettre à jour | Outil requis : `dnf` |
| `sudo dnf upgrade --security -y` | Installer seulement les mises à jour de sécurité | Outil requis : `dnf` |
| `sudo dnf upgrade -y {args}` | Mettre à jour un paquet précis | Outil requis : `dnf` |
| `sudo dnf distro-sync -y` | Synchroniser les paquets avec les dépôts | Alignement sur les versions des dépôts (utile après un changement de dépôt). Outil requis : `dnf` |
| `sudo dnf downgrade -y {args}` | Rétrograder un paquet vers la version précédente | Outil requis : `dnf` |

### Installer

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo dnf install -y {args}` | Installer un paquet | Plusieurs paquets : sépare-les par une espace. Outil requis : `dnf` |
| `sudo dnf reinstall -y {args}` | Réinstaller un paquet | Outil requis : `dnf` |
| `sudo dnf install -y {path}` | Installer un fichier .rpm local | Outil requis : `dnf` |
| `dnf group list` | Lister les groupes de paquets | Outil requis : `dnf` |
| `sudo dnf group install -y {args}` | Installer un groupe de paquets | Exemples : "Development Tools", "Design Suite". Outil requis : `dnf` |

### Désinstaller

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo dnf group remove -y {args}` | Désinstaller un groupe de paquets | Outil requis : `dnf` |
| `sudo dnf remove -y {args}` | Désinstaller un paquet | Outil requis : `dnf` |
| `sudo dnf autoremove -y` | Supprimer les paquets orphelins | Supprime les dépendances qui ne servent plus à rien. Outil requis : `dnf` |

### Rechercher et informations

| Commande | Rôle | Note |
| --- | --- | --- |
| `dnf search {args}` | Rechercher un paquet | Outil requis : `dnf` |
| `dnf info {args}` | Afficher la fiche d'un paquet | Outil requis : `dnf` |
| `dnf list --installed` | Lister les paquets installés | Outil requis : `dnf` |
| `dnf list --available` | Lister les paquets disponibles | Outil requis : `dnf` |
| `dnf provides {args}` | Trouver le paquet qui fournit un fichier ou une commande | Exemple : */bin/htop. Outil requis : `dnf` |
| `dnf repoquery -l {args}` | Lister les fichiers installés par un paquet | Outil requis : `dnf` |

### Historique

| Commande | Rôle | Note |
| --- | --- | --- |
| `dnf history` | Afficher l'historique des transactions | Outil requis : `dnf` |
| `dnf history info {args}` | Afficher le détail d'une transaction | Remplace l'argument par le numéro (ID) de la transaction. Outil requis : `dnf` |
| `sudo dnf history undo -y {args}` | Annuler une transaction | Outil requis : `dnf` |
| `sudo dnf history rollback -y {args}` | Revenir à l'état d'une transaction | Outil requis : `dnf` |

### Nettoyage

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo dnf clean all` | Nettoyer le cache de DNF | Outil requis : `dnf` |
| `sudo dnf makecache` | Reconstruire le cache des métadonnées | Outil requis : `dnf` |


## Flatpak

### Mises à jour

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak update -y` | Mettre à jour toutes les applications Flatpak | Outil requis : `flatpak` |
| `flatpak update -y {args}` | Mettre à jour une application Flatpak | Outil requis : `flatpak` |

### Installer

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak install -y {remote} {args}` | Installer une application Flatpak | Le dépôt (« flathub » par défaut) précède l'identifiant de l'application. Outil requis : `flatpak` |
| `flatpak install -y {path}` | Installer depuis un fichier .flatpak ou .flatpakref | Outil requis : `flatpak` |

### Désinstaller

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak uninstall -y {args}` | Désinstaller une application Flatpak | Outil requis : `flatpak` |
| `flatpak uninstall -y --delete-data {args}` | Désinstaller une application et ses données | Outil requis : `flatpak` |
| `flatpak uninstall -y --unused` | Supprimer les runtimes qui ne servent plus | Outil requis : `flatpak` |
| `flatpak uninstall -y --all` | Désinstaller toutes les applications Flatpak | Outil requis : `flatpak` |

### Rechercher et informations

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak search {args}` | Rechercher une application Flatpak | Outil requis : `flatpak` |

### Lister et informations

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak list --app` | Lister les applications Flatpak installées | Outil requis : `flatpak` |
| `flatpak list` | Lister applications et runtimes Flatpak | Outil requis : `flatpak` |
| `flatpak info {args}` | Afficher la fiche d'une application Flatpak | Outil requis : `flatpak` |
| `flatpak info --show-permissions {args}` | Afficher les permissions d'une application | Outil requis : `flatpak` |
| `flatpak run {args}` | Lancer une application Flatpak | Outil requis : `flatpak` |
| `flatpak kill {args}` | Arrêter une application Flatpak en cours d'exécution | Outil requis : `flatpak` |

### Entretien

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak repair --user` | Réparer l'installation Flatpak de l'utilisateur | Outil requis : `flatpak` |
| `flatpak repair` | Réparer l'installation Flatpak du système | Outil requis : `flatpak` |
| `flatpak update --appstream -y` | Actualiser les métadonnées du magasin (appstream) | Outil requis : `flatpak` |
| `flatpak history` | Afficher l'historique des opérations Flatpak | Outil requis : `flatpak` |


## Pacman

### Mises à jour

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo pacman -Syu --noconfirm` | Mettre à jour tout le système (synchroniser + mise à jour) | Outil requis : `pacman` |
| `sudo pacman -Sy` | Synchroniser seulement les bases de paquets | À éviter seul : préfère « -Syu » pour ne pas casser les dépendances. Outil requis : `pacman` |
| `pacman -Qu` | Lister les paquets à mettre à jour | Outil requis : `pacman` |
| `sudo pacman -Su --noconfirm` | Mettre à jour les paquets installés | Outil requis : `pacman` |

### Installer

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo pacman -S --noconfirm {args}` | Installer un paquet | Outil requis : `pacman` |
| `sudo pacman -U --noconfirm {path}` | Installer un paquet local (.pkg.tar.zst) | Outil requis : `pacman` |
| `sudo pacman -Sw --noconfirm {args}` | Télécharger un paquet sans l'installer | Outil requis : `pacman` |

### Désinstaller

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo pacman -R --noconfirm {args}` | Désinstaller un paquet | Outil requis : `pacman` |
| `sudo pacman -Rns --noconfirm {args}` | Désinstaller un paquet et ses dépendances inutiles | Outil requis : `pacman` |
| `sudo sh -c pacman -Qtdq \| pacman -Rns --noconfirm -` | Supprimer les paquets orphelins | Outil requis : `pacman` |

### Rechercher et informations

| Commande | Rôle | Note |
| --- | --- | --- |
| `pacman -Ss {args}` | Rechercher un paquet | Outil requis : `pacman` |
| `pacman -Qs {args}` | Rechercher parmi les paquets installés | Outil requis : `pacman` |
| `pacman -Q` | Lister les paquets installés | Outil requis : `pacman` |
| `pacman -Qe` | Lister les paquets installés volontairement | Outil requis : `pacman` |
| `pacman -Qi {args}` | Afficher la fiche d'un paquet | Outil requis : `pacman` |
| `pacman -Ql {args}` | Lister les fichiers d'un paquet | Outil requis : `pacman` |
| `pacman -Qo {args}` | Trouver le paquet qui possède un fichier | Outil requis : `pacman` |

### Nettoyage

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo pacman -Sc --noconfirm` | Nettoyer le cache des paquets non installés | Outil requis : `pacman` |
| `sudo pacman -Scc --noconfirm` | Vider tout le cache des paquets | Outil requis : `pacman` |
| `pacman -Dk` | Vérifier la cohérence de la base locale | Outil requis : `pacman` |


## Dépôts

### Dépôts RPM (DNF)

| Commande | Rôle | Note |
| --- | --- | --- |
| `dnf repolist --all` | Lister tous les dépôts RPM (activés et désactivés) | Outil requis : `dnf` |
| `sudo dnf makecache --refresh` | Forcer le rafraîchissement des dépôts | Outil requis : `dnf` |
| `sudo dnf config-manager addrepo --from-repofile={url}` | Ajouter un dépôt depuis l'URL d'un fichier .repo | Commande de dnf5 (Fedora 41 et plus récent). Outil requis : `dnf` |
| `sudo dnf config-manager --add-repo {url}` | Ajouter un dépôt depuis l'URL d'un fichier .repo (dnf4) | Ancienne commande de dnf4. Outil requis : `dnf` |
| `sudo dnf config-manager setopt {id}.enabled=1` | Activer un dépôt (dnf5) | Outil requis : `dnf` |
| `sudo dnf config-manager setopt {id}.enabled=0` | Désactiver un dépôt (dnf5) | Outil requis : `dnf` |
| `sudo dnf config-manager --set-enabled {id}` | Activer un dépôt (dnf4) | Outil requis : `dnf` |
| `sudo dnf config-manager --set-disabled {id}` | Désactiver un dépôt (dnf4) | Outil requis : `dnf` |

### Dépôts Flatpak

| Commande | Rôle | Note |
| --- | --- | --- |
| `flatpak remotes --show-disabled --columns=name,url,options` | Lister les dépôts Flatpak (y compris désactivés) | Outil requis : `flatpak` |
| `flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo` | Ajouter le dépôt Flathub | Outil requis : `flatpak` |
| `flatpak remote-add --if-not-exists {name} {url}` | Ajouter un dépôt Flatpak | Flatpak demande l'autorisation lui-même (polkit). Outil requis : `flatpak` |
| `flatpak remote-delete {name}` | Supprimer un dépôt Flatpak | Outil requis : `flatpak` |
| `flatpak remote-modify --enable {name}` | Activer un dépôt Flatpak | Outil requis : `flatpak` |
| `flatpak remote-modify --disable {name}` | Désactiver un dépôt Flatpak | Outil requis : `flatpak` |

> Supprimer un dépôt RPM retire sa section du fichier `.repo` (écriture avec `sudo tee <fichier>`, section retirée) ; le fichier est supprimé s'il devient vide.

> Ajouter un dépôt RPM manuellement écrit `/etc/yum.repos.d/<id>.repo` (`sudo tee /etc/yum.repos.d/<id>.repo`).

> Les commandes Flatpak de gestion des dépôts (remote-add, remote-delete, remote-modify) demandent l'autorisation via polkit, sans `sudo`.


## AppImage

### Entretien

| Commande | Rôle | Note |
| --- | --- | --- |
| `chmod +x {path}` | Rendre une AppImage exécutable |  |
| `{path}` | Lancer une AppImage |  |
| `rm -f {path}` | Supprimer une AppImage |  |

> Le téléchargement depuis un lien est fait par le module réseau intégré (équivalent : `curl -L -o ~/Applications/MonApp.AppImage <URL>`), avec barre de progression et vérification du format exécutable Linux.

> L'installation depuis un fichier local copie le fichier dans `~/Applications` (équivalent : `cp MonApp.AppImage ~/Applications/`) puis applique `chmod +x`.

> Le raccourci de menu écrit `~/.local/share/applications/sysm-<nom>.desktop` (Exec pointant vers l'AppImage, Icon=application-x-executable).


## Système

### Informations système

| Commande | Rôle | Note |
| --- | --- | --- |
| `hostnamectl` | Afficher la fiche complète du système |  |
| `uname -a` | Afficher la version du noyau et de la machine |  |
| `df -h` | Afficher l'espace disque de chaque partition |  |
| `free -h` | Afficher l'utilisation de la mémoire |  |
| `uptime` | Afficher depuis combien de temps le système tourne |  |

### Services systemd

| Commande | Rôle | Note |
| --- | --- | --- |
| `systemctl list-units --type=service --state=running --no-pager` | Lister les services en cours d'exécution |  |
| `systemctl --failed --no-pager` | Lister les services en échec |  |
| `systemctl status {service} --no-pager` | Afficher l'état d'un service | Outil requis : `systemctl` |
| `sudo systemctl start {service}` | Démarrer un service | Outil requis : `systemctl` |
| `sudo systemctl restart {service}` | Redémarrer un service | Outil requis : `systemctl` |
| `sudo systemctl stop {service}` | Arrêter un service | Outil requis : `systemctl` |
| `sudo systemctl enable --now {service}` | Activer un service au démarrage | Outil requis : `systemctl` |
| `sudo systemctl disable --now {service}` | Désactiver un service au démarrage | Outil requis : `systemctl` |
| `journalctl -p 3 -b --no-pager` | Afficher les erreurs du dernier démarrage |  |
| `journalctl -b --no-pager` | Afficher le journal du dernier démarrage |  |

### Pare-feu (firewalld)

| Commande | Rôle | Note |
| --- | --- | --- |
| `firewall-cmd --state` | Vérifier si le pare-feu est actif | Outil requis : `firewall-cmd` |
| `firewall-cmd --list-all` | Afficher les règles du pare-feu | Outil requis : `firewall-cmd` |
| `sudo firewall-cmd --reload` | Recharger le pare-feu | Outil requis : `firewall-cmd` |
| `sudo firewall-cmd --permanent --add-port={args}` | Ouvrir un port dans le pare-feu | Exemple : 8080/tcp. Le rechargement du pare-feu se fait ensuite avec « Recharger ». Outil requis : `firewall-cmd` |

### Date et heure

| Commande | Rôle | Note |
| --- | --- | --- |
| `timedatectl` | Afficher la date, l'heure et le fuseau horaire |  |
| `sudo timedatectl set-ntp true` | Activer la synchronisation automatique de l'heure (NTP) |  |
| `sudo timedatectl set-timezone {args}` | Changer le fuseau horaire | Exemple : Europe/Paris. |

### Nettoyage

| Commande | Rôle | Note |
| --- | --- | --- |
| `sudo journalctl --vacuum-size={args}` | Réduire la taille du journal système | Taille à conserver, par exemple 100M ou 1G. |
| `sh -c rm -rf "$HOME/.cache/thumbnails"/*` | Vider le cache des miniatures |  |

### Noyau et micrologiciel

| Commande | Rôle | Note |
| --- | --- | --- |
| `fwupdmgr refresh --force` | Rechercher des mises à jour de micrologiciel | Outil requis : `fwupdmgr` |
| `fwupdmgr get-updates` | Lister les mises à jour de micrologiciel disponibles | Outil requis : `fwupdmgr` |
| `fwupdmgr update -y` | Installer les mises à jour de micrologiciel | Outil requis : `fwupdmgr` |
| `sudo dracut --force --verbose` | Reconstruire l'initramfs du noyau actuel | Opération sensible : à lancer seulement en cas de problème de démarrage. Outil requis : `dracut` |


## RPM

### Lister et informations

| Commande | Rôle | Note |
| --- | --- | --- |
| `gtk-launch {args}` | Lancer une application du menu | Outil requis : `gtk-launch` |

### Interroger les paquets RPM

| Commande | Rôle | Note |
| --- | --- | --- |
| `rpm -qa` | Lister tous les paquets RPM installés | Outil requis : `rpm` |
| `rpm -q {args}` | Vérifier si un paquet RPM est installé | Outil requis : `rpm` |
| `rpm -qi {args}` | Afficher la fiche d'un paquet RPM installé | Outil requis : `rpm` |
| `rpm -ql {args}` | Lister les fichiers d'un paquet RPM installé | Outil requis : `rpm` |
| `rpm -qf {args}` | Trouver le paquet RPM propriétaire d'un fichier | Outil requis : `rpm` |
| `rpm -V {args}` | Vérifier l'intégrité d'un paquet RPM | Outil requis : `rpm` |
| `rpm -Va --nofiles --nodigest` | Vérifier l'intégrité de tous les paquets RPM | Peut prendre plusieurs minutes. Outil requis : `rpm` |


## À voir plus tard (non inclus volontairement)

Ces commandes existent mais n'ont pas été ajoutées pour rester simple et sûr :

- **DNF** — `dnf system-upgrade` (passage de version Fedora) : réservé à une opération majeure, à faire avec la documentation officielle.
- **DNF** — `dnf mark install/uninstall`, `dnf versionlock`, `dnf repoquery --whatrequires` : utilitaires avancés, ajoutables plus tard.
- **Flatpak** — `flatpak override` (permissions fines), `flatpak create-usb`, `flatpak build-*` : pour utilisateurs avancés.
- **Pacman** — `pacman-key`, `makepkg`, `reflector` : spécifiques à Arch, hors périmètre Fedora.
- **Système** — GRUB/BLS (`grub2-mkconfig`), gestion des utilisateurs (`useradd`, `passwd`), NetworkManager (`nmcli`), imprimantes (`lpadmin`), Bluetooth (`bluetoothctl`), Snapshots Btrfs/Snapper : à ajouter si besoin.
- **Système** — `rpm --import` de clés GPG et `rpm -e` (désinstallation forcée) : préférer `dnf` pour garder la base cohérente.

