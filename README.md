<p align="center">
  <img src="app/icons/256/ps5-system-manager.png" width="140" alt="Icône PS5 Fedora - System Manager">
</p>

<h1 align="center">PS5 Fedora - System Manager</h1>

<p align="center">
  <b>Toute la maintenance de Fedora dans une seule fenêtre : DNF, Flatpak, Pacman, dépôts, AppImages et système.</b><br>
  Une interface graphique GTK4 / Libadwaita pensée pour les débutants : des boutons simples, des tuiles, un terminal intégré.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.5.8-3C6EB4" alt="Version 0.5.8">
  <img src="https://img.shields.io/badge/Fedora-45-51A2DA?logo=fedora&logoColor=white" alt="Fedora 45">
  <img src="https://img.shields.io/badge/GTK4-Libadwaita-4A86CF" alt="GTK4 et Libadwaita">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/licence-GPL--3.0--or--later-3C6EB4" alt="Licence GPL-3.0-or-later">
</p>

---

## Présentation

**PS5 Fedora - System Manager** est la petite sœur de *PS5 Fedora - Gaming Center* : même
langage visuel, même page d'accueil, mais elle s'occupe de **tout le système** et plus
seulement du jeu. Elle pilote les vrais outils de Fedora (`dnf`, `flatpak`, `rpm`,
`systemctl`, `firewall-cmd`, `fwupd`…) et de quoi gérer aussi une machine Arch (`pacman`).

Tout ce que fait l'application est visible : chaque bouton affiche la commande exacte
qu'il lance (par exemple `sudo dnf install -y htop`) et son résultat s'affiche dans le
terminal, à droite.

## Aperçu

| Accueil | Applications (tuiles) |
| --- | --- |
| ![Accueil](docs/screenshots/accueil.png) | ![Applications](docs/screenshots/applications.png) |

| DNF | Dépôts |
| --- | --- |
| ![DNF](docs/screenshots/dnf.png) | ![Dépôts](docs/screenshots/depots.png) |

| Fiche d'une application + terminal | AppImage |
| --- | --- |
| ![Fiche et terminal](docs/screenshots/fiche-terminal.png) | ![AppImage](docs/screenshots/appimage.png) |

> Captures d'écran réalisées dans un environnement de test (les listes de paquets sont
> simulées) ; sur Fedora, les mêmes écrans affichent tes vrais paquets et dépôts.

## Fonctionnalités

### Accueil (modèle Gaming Center)

- Bandeau : logo Fedora, nom du programme, **version installée**.
- Trois onglets : **Informations**, **Mises à jour** et **Réglages**.
- **Mises à jour système** : un bouton **Vérifier** compte les paquets DNF et les
  applications Flatpak à mettre à jour ; un bouton **Tout mettre à jour** lance DNF
  puis Flatpak d'affilée, avec la progression dans le terminal.
- **État du système** : espace disque libre et mémoire vive utilisée.
- **Activité récente** : les 8 dernières installations, désinstallations et mises à
  jour réussies, avec la date.
- Bouton **Vérifier les mises à jour**, bouton **Mettre à jour** l'application, liste
  des nouveautés (**changelog**), lien vers le dépôt, désinstallation.
- Après une mise à jour réussie, l'application se ferme et redémarre seule avec la
  nouvelle version.
- État du système : version de Fedora, noyau, présence de DNF, Flatpak et Pacman.
- Réglages : thème (**Clair** et **Sombre** forcent le mode même si le bureau est dans
  l'autre thème, **Système** suit le bureau), couleur d'accentuation, animations,
  **densité** (Confortable / Compact), langue, terminal ouvert au lancement,
  vérification au démarrage.

### Applications : recherche en tuiles

- Tape un nom, appuie sur Entrée : l'application lance `dnf search`, `flatpak search`
  et `pacman -Ss` en même temps et affiche les résultats en **tuiles**.
- Filtres par source (Toutes, DNF, Flathub, Pacman), pastille « Installé ».
- Un clic sur une tuile ouvre sa **page dédiée** :
  - un **bandeau** gris avec l'icône, le nom, la description et les pastilles source,
    état (**Installé** en vert / **Non installé**) et **numéro de version** réel
    (`rpm -q`, `flatpak info` ou `pacman -Q`) ;
  - la partie **Gérer l'application** : installer, lancer, mettre à jour, désinstaller,
    fiche, fichiers. Les actions s'adaptent à l'état (pas de bouton Installer si
    l'application est déjà installée) ;
  - un bouton **ⓘ** à droite de la barre de titre ouvre la sous-page **Informations**
    (source, identifiant, dépôt, version, état).
  - pour une **application RPM** du menu : **Lancer** (sans terminal), **Mettre à
    jour**, **Désinstaller**, fiche et fichiers ; le paquet RPM est retrouvé depuis
    le fichier `.desktop`.
- Sans recherche, la page affiche les applications déjà installées.

### DNF

- **Mises à jour** : vérifier, tout mettre à jour, actualiser puis mettre à jour,
  mises à jour de sécurité, paquet précis, synchronisation avec les dépôts, rétrograder.
- **Installer** : un ou plusieurs paquets, réinstaller, fichier `.rpm` local, groupes.
- **Désinstaller** : paquet, groupe, paquets orphelins (`autoremove`).
- **Rechercher** : `dnf search`, `dnf info`, `dnf provides`.
- **Paquets installés** : liste visuelle (version · dépôt) avec bouton supprimer.
- **Paquets disponibles** : tape un nom, appuie sur Entrée : les paquets des dépôts
  s'affichent avec version, dépôt et bouton **Installer**.
- **Groupes de paquets** : tous les groupes de `dnf group list` (français ou anglais,
  dnf4 ou dnf5), triés par ordre alphabétique, avec champ de filtre, coche verte +
  pastille **Installé** + bouton supprimer, ou pastille **Non installé** + bouton
  **Installer**. Les lignes techniques (« Repositories loaded. », identifiants,
  ligne de résumé) ne sont plus affichées.
- **Historique** : liste, détail, annulation (`undo`), retour arrière (`rollback`).
- **Nettoyage** : `dnf clean all`, `dnf makecache`.

### Flatpak

- Mises à jour (toutes ou une seule), installation (dépôt + identifiant, fichier
  `.flatpak` / `.flatpakref`, ajout de Flathub).
- Désinstallation : application, application et ses données, runtimes inutilisés, tout.
- **Applications installées** : liste visuelle avec icône, version, dépôt, bouton
  **Lancer** et bouton supprimer.
- **Rechercher une application** : recherche visuelle sur Flathub avec icône, pastille
  **Installé** ou bouton **Installer**.
- Fiche, permissions, lancement, arrêt.
- Entretien : réparation (utilisateur / système), métadonnées appstream, historique.

### Pacman

- Mises à jour : liste des paquets à mettre à jour, `-Syu`, `-Su`, `-Sy`.
- Installer : `-S`, paquet local `-U`, téléchargement seul `-Sw`.
- Désinstaller : `-R`, `-Rns`, orphelins.
- **Rechercher un paquet** : liste visuelle (`pacman -Ss`) avec bouton **Installer**
  ou pastille **Installé**.
- **Paquets installés** : liste visuelle (`pacman -Q`) avec bouton supprimer.
- Autres : `-Qs`, `-Qe`, `-Qi`, `-Ql`, `-Qo`.
- Nettoyage : `-Sc`, `-Scc`, vérification de la base.

> Sur Fedora, Pacman n'est pas installé : la page reste visible avec un message clair
> et des boutons inactifs. Elle devient pleinement fonctionnelle sur une machine Arch.

### Dépôts

- **Dépôts RPM** : chaque dépôt de `/etc/yum.repos.d` apparaît dans une carte avec son
  nom, son identifiant, son URL et un **interrupteur** pour l'activer ou le désactiver.
  - Ajout depuis l'URL d'un fichier `.repo` (`dnf config-manager addrepo --from-repofile=…`).
  - Ajout manuel : identifiant, nom, URL, vérification GPG → écrit `/etc/yum.repos.d/<id>.repo`.
  - Suppression d'un dépôt avec confirmation (sa section est retirée du fichier).
- **Dépôts Flatpak** : liste des remotes (y compris désactivés), interrupteur
  activer/désactiver, ajout de Flathub en un clic, ajout d'un dépôt personnalisé
  (nom + URL), suppression avec confirmation.

### AppImage

- **Depuis un fichier local** : choisir un `.AppImage`, il est copié dans `~/Applications`
  et rendu exécutable.
- **Depuis un lien de téléchargement** : coller l'URL du fichier, le téléchargement est
  suivi dans le terminal (barre de progression), le fichier est vérifié puis rendu exécutable.
- **Dépôts d'AppImages** : ajouter un dépôt **GitHub**, **GitLab**, **Forgejo / Gitea**
  (Codeberg…) ou un lien direct vers un `.AppImage`. La liste est enregistrée dans
  `~/.config/ps5-system-manager/appimage_sources.json` et **conservée entre les mises à
  jour** de l'application (l'installateur ne touche jamais à ce dossier).
  - **Gérer mes dépôts** : ajouter ou retirer un dépôt, choisir une **icône
    personnalisée** (PNG, SVG, JPG, WebP) quand l'AppImage n'en a pas.
  - **Voir les AppImages** d'un dépôt : installer une version, mettre à jour,
    désinstaller. Seules les vraies AppImages publiées dans les versions sont listées.
  - **Mises à jour des AppImages** : vérifie les nouvelles versions des AppImages liées
    à un dépôt (comparaison de version par famille de fichier) et propose **Mettre à jour**.
- Chaque AppImage installée est une **tuile** avec sa page dédiée : un bandeau gris
  (icône, nom, chemin, pastilles **AppImage**, **Exécutable**, **Raccourci**, taille),
  la partie **Gérer l'AppImage** (lancer, rendre exécutable, créer / retirer le
  raccourci du menu, ouvrir le dossier, supprimer) et un bouton **ⓘ** dans la barre
  de titre pour les informations (chemin complet, taille, état, fichier de raccourci).

### Protection des applications système

- Les paquets RPM vitaux de Fedora (**nautilus**, **gnome-control-center**, **gnome-shell**,
  **systemd**, **dnf**, **glibc**, noyau, GRUB, polkit, NetworkManager…) ne peuvent pas être
  désinstallés : la fiche affiche **Application système protégée** à la place de
  Désinstaller, et la liste **DNF → Paquets installés** montre une pastille **Protégé**.
- La commande `dnf remove` refuse aussi les paquets protégés saisis à la main (DNF → Retirer).

### Système

- **Informations** : système, noyau, nom de la machine, barres d'utilisation du disque
  et de la mémoire, `hostnamectl`, `uname`, `df`, `free`, `uptime`.
- **Services systemd** : saisir un nom de service puis afficher l'état, démarrer,
  redémarrer, arrêter, activer ou désactiver ; liste des services actifs et en échec.
- **Journal** : erreurs du dernier démarrage, journal complet, réduction de la taille.
- **Pare-feu** : état, règles, rechargement, ouverture d'un port.
- **Date et heure** : état, heure automatique (NTP), fuseau horaire.
- **Nettoyage** : miniatures, journal, cache DNF, runtimes Flatpak inutilisés.
- **Noyau et micrologiciel** : `fwupdmgr` (recherche, liste, installation), reconstruction
  de l'initramfs (`dracut`).
- **RPM** : liste, fiche, fichiers, propriétaire d'un fichier, vérification d'intégrité.

### Terminal intégré

- Panneau à droite, **repliable** avec le bouton terminal de la barre de titre.
- Sortie en direct et colorée (commande, erreurs, succès), barre de progression,
  bouton d'arrêt, copie de la sortie, effacement.
- S'ouvre automatiquement quand une commande démarre ; se ferme d'un clic.

### Langues et apparence

- Français et anglais complets (le changement de langue est immédiat).
- D'autres langues s'ajoutent en déposant un fichier `app/langs/<code>.json`.
- Thème **Clair** / **Sombre** / **Système** : les modes Clair et Sombre forcent le
  thème de l'application, même si le bureau (GNOME, KDE…) est réglé dans l'autre
  thème. Le mode Système suit le bureau.
- Couleur d'accentuation, animations, densité compacte.
- Fil d'Ariane (« DNF › Groupes de paquets ») en haut des sous-pages, champ de filtre
  sur les listes installées Flatpak et Pacman, bouton **Pourquoi ?** sur les bandeaux
  d'outil manquant.
- Icônes : toutes les icônes viennent du thème standard (Adwaita), sans fond bleu
  autour des icônes des menus.

## Installation

### Prérequis

- Fedora 40 ou plus récent (Fedora 45 recommandé), avec `dnf` (dnf5 sur Fedora 41+).
  Optionnel : `flatpak`, `pacman` (systèmes Arch), `polkit` (`pkexec`), `curl`.
- Python 3.10+ avec PyGObject, GTK 4 et Libadwaita (installés par `install.sh` si besoin).

### Depuis le dépôt Git

```bash
git clone https://github.com/nexgen999/PS5-Fedora_System-Manager.git
cd PS5-Fedora_System-Manager
sudo ./app/install.sh
```

### Depuis l'archive de `main`

```bash
cd /tmp
curl -fL -o system-manager.tar.gz \
  https://github.com/nexgen999/PS5-Fedora_System-Manager/archive/refs/heads/main.tar.gz
rm -rf PS5-Fedora_System-Manager-main
tar -xzf system-manager.tar.gz
sudo ./PS5-Fedora_System-Manager-main/app/install.sh
rm -rf PS5-Fedora_System-Manager-main system-manager.tar.gz
```

Le dossier `/tmp` est utilisé pour le téléchargement : il ne reste rien dans ton dossier personnel. L'installateur ne copie que ce qui est utile à l'application : lanceur, code (`sysm/`), traductions (`langs/`), icônes, notes de version, dans `/opt/ps5-system-manager/app`. La documentation du dépôt (README, COMMANDS, docs, tools) n'est pas installée.

L'installeur copie l'application dans `/opt/ps5-system-manager`, crée le lanceur
`/usr/local/bin/ps5-system-manager`, le raccourci du menu et les icônes (logo Fedora).
Il installe au besoin `python3-gobject`, `gtk4`, `libadwaita`, `polkit` et
`desktop-file-utils` avec DNF.

Lance ensuite **PS5 Fedora - System Manager** depuis le menu des applications, ou :

```bash
ps5-system-manager
```

### Mise à jour

- Depuis l'application : **Accueil → Mises à jour → Mettre à jour**. Une fois la mise
  à jour terminée, l'application se ferme et redémarre toute seule.
- Ou à la main : `git pull` dans le dépôt puis `sudo ./app/install.sh` à nouveau.

### Désinstallation

```bash
sudo /opt/ps5-system-manager/app/install.sh --uninstall
```

Depuis ce dossier : `sudo ./app/install.sh --uninstall`. La désinstallation retire `/opt/ps5-system-manager`, le lanceur `/usr/local/bin/ps5-system-manager`, le raccourci du menu et les icônes. Les réglages (`~/.config/ps5-system-manager`) et les AppImages (`~/Applications`) sont conservés.

ou **Accueil → Informations → Désinstaller System Manager**.

## Documentation

| Document | Contenu |
| --- | --- |
| [`COMMANDS.md`](COMMANDS.md) | **Toutes les commandes** par module et par groupe (118 commandes), généré depuis le catalogue. |
| [`instructions.md`](instructions.md) | Consignes de développement, architecture, conventions, comment ajouter une commande, une page ou une langue. |
| [`CHANGELOG.md`](CHANGELOG.md) / [`CHANGELOG.en.md`](CHANGELOG.en.md) | Journal des versions (affiché dans l'application). |

## Structure du projet

```text
.
├── app/
│   ├── ps5-system-manager          # lanceur Python
│   ├── ps5-system-manager.desktop  # entrée du menu
│   ├── install.sh                  # installation / désinstallation
│   ├── version.txt                 # version de l'application
│   ├── icons/                      # logo Fedora et icônes PNG 48 → 512
│   ├── langs/                      # fr.json, en.json
│   └── sysm/
│       ├── app.py                  # application Adw, options de lancement
│       ├── window.py               # fenêtre, navigation, tâches, terminal
│       ├── catalog.py              # catalogue des commandes (source de COMMANDS.md)
│       ├── runner.py               # exécution (pkexec), journal, écriture root
│       ├── packages.py             # requêtes DNF / Flatpak / Pacman, lecture des dépôts
│       ├── appimage.py             # AppImages : scan, téléchargement, raccourcis
│       ├── appimage_sources.py     # dépôts d'AppImages (GitHub, GitLab, Forgejo, lien)
│       ├── updater.py              # mise à jour de l'application
│       ├── net.py                  # téléchargements avec progression
│       ├── i18n.py, theme.py, paths.py, sections.py, changelog.py, terminal.py
│       └── pages/                  # home, apps, detail, dnf, flatpak, pacman,
│                                   # repos, appimage, system, changelog, about, common
├── tools/gen_commands_doc.py       # génère COMMANDS.md depuis catalog.py
├── docs/screenshots/               # captures pour ce README
└── README.md, COMMANDS.md, CHANGELOG*.md, instructions.md, LICENSE
```

## Sécurité et transparence

- Les commandes qui demandent les droits root sont lancées avec **`pkexec`** : Fedora
  affiche sa fenêtre d'autorisation habituelle. Rien n'est exécuté en root sans accord.
- Les actions destructrices (désinstaller, supprimer un dépôt, annuler une transaction,
  vider un cache, reconstruire l'initramfs…) demandent une **confirmation** qui rappelle
  la commande exacte.
- Les options `-y` / `--noconfirm` évitent les questions interactives dans le terminal.
- Flatpak gère lui-même l'autorisation (polkit) pour les dépôts et l'installation système.

## Logo

L'icône de l'application et du dépôt reprend le **logo Fedora** (marque de la Fedora
Project, utilisée ici pour identifier le système géré). Le logo officiel est conservé
dans `app/icons/fedora-logo.svg` ; les icônes de l'application sont générées à partir
de lui (`app/icons/ps5-system-manager.svg` et les PNG 48 → 512).

## Licence

GPL-3.0-or-later — voir [`LICENSE`](LICENSE). Projet PS5 Fedora, par nexgen999.
