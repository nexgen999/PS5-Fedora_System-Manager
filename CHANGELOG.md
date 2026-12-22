# Journal des versions

## 0.5.9 - 2026-12-22

### Retrait de Pacman

- **Pacman retiré** : la page, ses 20 commandes, la recherche unifiée, la fiche d'application, l'état du système, les réglages et les traductions ne parlent plus de Pacman.
- L'application gère maintenant **DNF** et **Flatpak** uniquement.

## 0.5.8 - 2026-12-20

### Protection des paquets RPM vitaux de Fedora

- **Paquets protégés** : les applications et paquets dont Fedora a besoin (nautilus, gnome-control-center, gnome-shell, gdm, gnome-session, systemd, dbus, polkit, dnf, dnf5, rpm, glibc, bash, coreutils, sudo, noyau, GRUB, shim, dracut, linux-firmware, NetworkManager, firewalld, openssh, selinux-policy, pipewire, xorg, gnome-terminal, gnome-text-editor…) ne peuvent plus être désinstallés.
- **Fiche application** : le bouton **Désinstaller** est remplacé par la ligne **Application système protégée** avec la pastille **Protégé**.
- **DNF → Paquets installés** : pastille **Protégé** à la place du bouton corbeille.
- **Garde-fou** : `dnf remove` et `dnf group-remove` refusent tout paquet protégé, même saisi à la main ou avec un joker (`nautilus*`). Un message explique le refus.

## 0.5.7 - 2026-12-20

### Dépôts d'AppImages (GitHub, GitLab, Forgejo, lien direct)

- **Dépôts d'AppImages** : un groupe en tête de la page AppImage pour **Gérer mes dépôts** et **Vérifier les mises à jour**.
- **GitHub, GitLab, Forgejo / Gitea (Codeberg…) ou lien direct** vers un `.AppImage` : l'adresse est reconnue automatiquement, les versions publiées sont lues via l'API du dépôt. Seules les vraies AppImages sont proposées.
- **Liste sauvegardée** dans `~/.config/ps5-system-manager/appimage_sources.json` : elle survit aux mises à jour de l'application (l'installateur ne touche pas au dossier de configuration).
- **Gestion** : ajouter ou retirer un dépôt, **icône personnalisée** (PNG, SVG, JPG, WebP) pour un dépôt sans icône, copiée dans `~/.config/ps5-system-manager/appimage_icons/`.
- **Installer, désinstaller, mettre à jour** une AppImage depuis la liste des versions d'un dépôt. Le fichier est vérifié (ELF), rendu exécutable, son icône est extraite et le lien avec le dépôt est enregistré.
- **Mises à jour** : « Vérifier » compare les versions des AppImages liées à un dépôt (par famille de fichier, sans la version ni l'architecture) et propose **Mettre à jour** ; l'ancien fichier est sauvegardé pendant le téléchargement et restauré en cas d'échec.
- 42 icônes vérifiées, traductions FR / EN complètes.

## 0.5.6 - 2026-12-20

### Fiche RPM complète, Accueil enrichi et confort visuel

- **Applications RPM** : la fiche d'une application RPM (issue du menu) affiche maintenant **Lancer** (sans terminal), **Mettre à jour**, **Désinstaller**, fiche et fichiers, comme une application Flatpak. Le paquet RPM est retrouvé automatiquement à partir du fichier `.desktop`.
- **Après une installation** : la fiche se reconstruit et propose directement **Lancer**.
- **Filtres** : champ de filtre sur les applications Flatpak installées et les paquets Pacman installés (en plus des paquets et groupes DNF).
- **Accueil** :
  - nouvelle carte **Mises à jour système** : bouton **Vérifier** (compte les paquets DNF et applications Flatpak à mettre à jour) et bouton **Tout mettre à jour** (DNF puis Flatpak, avec progression dans le terminal) ;
  - **État du système** : espace disque libre et mémoire vive utilisée ;
  - **Activité récente** : les 8 dernières installations, désinstallations et mises à jour réussies, avec la date.
- **Confort** :
  - **fil d'Ariane** (« DNF › Groupes de paquets ») en haut des sous-pages ;
  - réglage **Densité** (Confortable / Compact) dans les réglages ;
  - bouton **Pourquoi ?** sur le bandeau d'outil manquant (Pacman sur Fedora), avec une explication claire ;
  - ligne Fallback : la ligne « Lancer l'application » reste disponible pour les applications RPM du menu.

## 0.5.5 - 2026-12-20

### Thème clair/sombre fiable et icônes vérifiées

- **Thème forcé** : les modes **Clair** et **Sombre** des réglages forcent maintenant le thème de l'application, même si le bureau est dans l'autre thème ou impose `GTK_THEME=Adwaita:dark`. Le mode **Système** continue de suivre le bureau.
- **Couleurs des pastilles** : les pastilles Installé (vert), Mise à jour (orange) et erreur (rouge) utilisent les couleurs du thème : elles restent lisibles en clair comme en sombre.
- **Icônes** : deux icônes absentes du thème standard ont été remplacées (`emblem-synchronizing-symbolic`, `software-update-available-symbolic`). Toutes les icônes de l'application existent dans Adwaita.
- **README** : mis à jour (version 0.5.5, nouvelles listes visuelles, fiche d'application, AppImage, thème, redémarrage après mise à jour) et nouvelles captures d'écran.

## 0.5.4 - 2026-12-20

### Plus de fond bleu autour des icônes

- **Bandeau d'application** : l'encart n'a plus de fond bleu. Il est gris discret comme les cartes en dessous, et le cadre autour de l'icône est transparent.
- **Icônes des menus** : les cartes des pages de catégories (DNF, Flatpak, Pacman, Dépôts, Système, AppImage) n'ont plus de carré bleu derrière l'icône. L'icône est bleue, directement sur la carte.

## 0.5.3 - 2026-12-20

### Fiches plus claires et AppImage soignée

- **Plus de texte sélectionné au clic** : le titre du bandeau n'est plus sélectionnable. Cliquer sur la fiche ne met plus le titre ni le bandeau en surbrillance.
- **Bouton information seul** : la section « Informations » est retirée de la page principale. Le bouton ⓘ à droite de la barre de titre ouvre la sous-page « Informations » (bandeau + détails).
- **Fiche AppImage repensée** : même bandeau coloré que les autres applications (icône, nom, chemin, pastilles AppImage / Exécutable / Raccourci / taille), une seule partie « Gérer l'AppImage », bouton information dans la barre de titre pour le chemin complet, la taille, l'état et le fichier de raccourci.

## 0.5.1 - 2026-12-20

### Groupes DNF lisibles

- **Lecture de `dnf group list` (dnf5)** : la sortie réelle est un tableau `ID / Name / Installed`. Le tableau est analysé colonne par colonne ; les lignes parasites (« Repositories loaded. », en-tête `ID Name Installed`, résumé « Groups: 49 (0 installed, 49 available) ») ne sont plus affichées comme des groupes.
- **Affichage** : seul le nom lisible du groupe apparaît (plus d'identifiant technique), trié par ordre alphabétique, avec un champ de filtre.
- **Indicateur visuel** : coche verte + pastille « Installé » + bouton supprimer pour un groupe installé ; icône de paquet + pastille « Non installé » + bouton « Installer » pour un groupe disponible.

## 0.5.2 - 2026-12-20

### Fiche d'application repensée

- **Bandeau d'application** : grande carte colorée avec icône, nom, résumé et pastilles Source / Installé (vert) ou Non installé / **numéro de version**.
- **Version réelle** : la version installée est lue sur le système (`rpm -q` pour DNF/RPM, `flatpak info` pour Flatpak, `pacman -Q` pour Pacman) au lieu d'un tiret.
- **Deux parties distinctes** : « Gérer l'application » (installer, lancer, mettre à jour, désinstaller, fiche, fichiers) et « Informations » (source, identifiant, dépôt, version, état).
- **Actions adaptées à l'état** : bouton Installer seulement si l'application n'est pas installée ; Lancer en premier pour une application Flatpak installée.
- **Bouton information** dans la barre de titre : ouvre une sous-page « Informations » avec le bandeau et tous les détails, actualisable.

## 0.5.0 - 2026-12-20

### Tout faire sans le terminal : listes, recherches et menus visuels

- **Groupes DNF** : la page affiche maintenant les groupes de `dnf group list` (français ou anglais, dnf4 ou dnf5, avec repli si la sortie est différente). Chaque groupe a un bouton Installer ou une pastille Installé + poubelle.
- **DNF > Paquets disponibles** : nouveau menu. Tape un nom, appuie sur Entrée : les paquets des dépôts s'affichent avec version, dépôt et bouton Installer.
- **DNF > Paquets installés** : bouton Actualiser dans la barre de titre et liste mise à jour après chaque désinstallation.
- **Flatpak > Rechercher une application** : recherche visuelle sur Flathub avec icônes, pastille Installé ou bouton Installer.
- **Pacman > Paquets installés** et **Pacman > Rechercher un paquet** : listes visuelles avec boutons Désinstaller / Installer.
- **Largeur commune** : toutes les sous-pages utilisent maintenant la même largeur que les pages d'accueil de module (900 px), au lieu d'une zone plus étroite.
- **Mise à jour automatique** : après une mise à jour réussie, l'application se ferme et redémarre toute seule avec la nouvelle version.

## 0.4.0 - 2026-12-20

### Noyau PS5, listes visuelles et barre de progression

- **Icônes des cartes** : icônes blanches sur une pastille de couleur pleine (contraste net en thème clair comme en thème sombre).
- **Système > Noyau PS5** : le sous-menu ne propose plus que le noyau Fedora adapté à la PS5 (adresse fixe `PS5-Fedora_Test_Build`). Il affiche le noyau actuel, l'adresse du paquet et un bouton « Installer » : téléchargement avec progression, puis `dnf install -y` (droits root). Aucune autre commande noyau/micrologiciel.
- **Listes visuelles** :
  - DNF > Paquets installés : liste des paquets RPM avec filtre, version, résumé et bouton Désinstaller (confirmation).
  - DNF > Groupes de paquets : liste des groupes DNF, bouton Installer ou Désinstaller selon l'état.
  - Flatpak > Applications installées : liste avec icône, version, dépôt, bouton Lancer et bouton Désinstaller (confirmation).
- **Barre de progression globale** : en haut du contenu, un bandeau (barre + nom de la tâche) reste visible même quand le terminal est replié ; il suit la progression des téléchargements.

## 0.3.1 - 2026-12-20

### Installation propre et désinstallation

- **Installation minimale** : `install.sh` ne copie que les fichiers utiles à l'application (lanceur, code `sysm/`, traductions `langs/`, icônes, `version.txt`, `install.sh`, notes de version). Le README, COMMANDS.md, LICENSE, `docs/` et `tools/` ne sont plus installés.
- **Désinstallation** : retire aussi l'icône vectorielle (`scalable/apps/ps5-system-manager.svg`) et le raccourci du menu ; indique que les réglages et les AppImages sont conservés. Depuis l'application, la fenêtre se ferme une fois l'application désinstallée.
- **README** : commande d'installation robuste (téléchargement dans `/tmp`, `curl -fL`) et commande de désinstallation depuis `/opt/ps5-system-manager/app/install.sh --uninstall`.

## 0.3.0 - 2026-12-20

### Filtres, icônes, dépôts et mises à jour automatiques

- **Applications** : les filtres de source (Toutes les sources, DNF, Flatpak) trient aussi les applications installées. Le filtre Flatpak s'appelle « Flatpak » (et non plus « Flathub »).
- **Icônes des menus** : les icônes des cartes de catégories sont centrées dans leur pastille et agrandies (54 px, icône 30 px).
- **Dépôts** : la page devient un menu de cartes (Dépôts RPM, Ajouter un dépôt RPM, Dépôts Flatpak, Ajouter un dépôt Flatpak), chacune ouvrant une sous-page propre qui se rafraîchit après chaque action.
- **AppImage** : l'icône contenue dans l'AppImage est extraite et utilisée dans les tuiles, la fiche et le raccourci du menu ; extraction automatique en arrière-plan pour les AppImages déjà installées.
- **Mises à jour automatiques** : nouvelle option (Réglages de l'accueil) pour installer la nouvelle version de System Manager au démarrage ; mise à jour depuis la branche `main`.
- **Sous-pages** : elles se reconstruisent après une action (par exemple activer un dépôt) sans revenir en arrière.

## 0.2.0 - 2026-12-20

### Interface simplifiée et corrections

- **Correction majeure** : les commandes écrites en une seule chaîne (par exemple `flatpak list --app`, `dnf check-update`, `dnf repolist --all`, `dnf history`, `dnf group list`) étaient lancées comme un seul programme et échouaient. Elles sont maintenant découpées en arguments et fonctionnent.
- **`dnf check-update`** : le code de sortie 100 (« des mises à jour sont disponibles ») est affiché comme une information, plus comme une erreur.
- **Menus en sous-pages** : DNF, Flatpak, Pacman et Système affichent maintenant de grandes cartes de catégories (Mises à jour, Installer, Désinstaller, Rechercher, Historique, Nettoyage…). Chaque carte ouvre un sous-menu simple, avec un bouton par action.
- **Applications installées** : la page Applications montre aussi les applications RPM du système, les applications Flatpak et les AppImages présentes dans le menu, avec leur vraie icône.
- **Icônes** : recherche des icônes dans les thèmes du système (hicolor, pixmaps) et dans les exports Flatpak ; pastille avec l'initiale quand aucune icône n'existe.
- **Fiches** : l'icône de l'application remplace la pastille d'initiale quand elle est disponible.

## 0.1.0 - 2026-12-20

### Première version

- **Accueil** sur le modèle de PS5 Fedora - Gaming Center : bandeau (logo Fedora, nom, version), onglets « Informations », « Mises à jour » et « Réglages ».
- **Mises à jour de l'application** : vérification de la version publiée, bouton de mise à jour (dépôt git ou archive `main`), notes de version (changelog) et désinstallation.
- **Applications** : recherche unifiée en tuiles (DNF, Flatpak, Pacman) avec filtres par source, état « Installé » et fiche dédiée pour chaque application (installer, mettre à jour, désinstaller, lancer, informations, fichiers).
- **DNF** : mises à jour (complètes, sécurité, paquet précis, distro-sync, downgrade), installation (paquet, groupe, fichier .rpm local), désinstallation et orphelins, recherche, informations, historique (détail, annulation, retour arrière), nettoyage.
- **Flatpak** : mises à jour, installation (dépôt + identifiant, fichier .flatpak / .flatpakref, ajout de Flathub), désinstallation (application, données, runtimes inutilisés, tout), listes, informations, permissions, lancement, arrêt, recherche, entretien (réparation, appstream, historique).
- **Pacman** : synchronisation et mise à jour, installation, désinstallation, orphelins, recherche, informations, nettoyage du cache, vérification de la base.
- **Dépôts** : liste visuelle des dépôts RPM (`/etc/yum.repos.d`) et des dépôts Flatpak ; interrupteurs pour activer/désactiver, ajout (URL de fichier .repo, formulaire manuel, remote Flatpak, Flathub) et suppression avec confirmation.
- **AppImage** : installation depuis un fichier local ou depuis un lien de téléchargement (barre de progression, vérification du format), tuiles des AppImages installées, fiche dédiée (lancer, rendre exécutable, raccourci dans le menu, supprimer).
- **Système** : informations visuelles (disque, mémoire), services systemd, journal et erreurs, pare-feu, date et heure, nettoyage, noyau et micrologiciel (fwupd, dracut), paquets RPM.
- **Terminal intégré** à droite, repliable, avec sortie colorée en direct, barre de progression, arrêt de la commande, copie et effacement.
- **Interface** en français et en anglais, thème clair / sombre / bureau, couleur d'accentuation, icône au logo Fedora.
- **Documentation** : `README.md`, `instructions.md`, et `COMMANDS.md` généré depuis le catalogue (118 commandes listées par module et par groupe).
