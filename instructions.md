# Instructions de développement — PS5 Fedora - System Manager

Ce fichier garde les consignes et les informations du projet. **À lire avant toute
modification et à mettre à jour quand le projet change.**

Dernière mise à jour : 2026-12-20 — version 0.1.0.

## 1. Objectif

Application graphique **GTK 4 / Libadwaita** (Python, PyGObject) qui permet à un
débutant de gérer tout un système Fedora (et Pacman pour Arch) :

- Accueil sur le modèle de **PS5 Fedora - Gaming Center** (bandeau logo/nom/version,
  onglets Informations / Mises à jour / Réglages, changelog, mise à jour de l'app).
- Recherche d'applications en **tuiles** avec **page dédiée** par application.
- Modules distincts : **DNF, Flatpak, Pacman, Dépôts, AppImage, Système**.
- **Terminal** à droite, repliable, qui montre les commandes et leur sortie.
- **Français + anglais**, d'autres langues ajoutées plus tard.
- Logo **Fedora** comme icône de l'application et du dépôt.

## 2. Conventions

- **Python 3.10+**, aucune dépendance externe (uniquement PyGObject / GTK 4 /
  Libadwaita, `urllib`, `json`, `tarfile`…). Cibler **libadwaita 1.5+** (pas de
  `Adw.Spinner`, `Adw.ButtonRow`, `Adw.Dialog` récents ; utiliser `Gtk.Spinner`).
- Commentaires et textes **en français**, identifiants **en anglais**.
- Un module = une responsabilité ; pas de fichier de plus de ~800 lignes.
- Pas de couleur codée en dur dans les widgets : classes CSS Libadwaita (`heading`,
  `dim-label`, `caption`, `card`, `suggested-action`, `destructive-action`) et classes
  `sysm-*` définies dans `app/sysm/theme.py`.
- Pas de `# type: ignore` décoratif ; annotations `from __future__ import annotations`.

## 3. Architecture

```text
app/
  ps5-system-manager        lanceur (cherche le paquet sysm à côté ou dans /opt)
  ps5-system-manager.desktop
  install.sh                install / uninstall (root via pkexec)
  version.txt               version affichée et comparée par l'updater
  icons/                    fedora-logo.svg (officiel), ps5-system-manager.svg + PNG
  langs/fr.json, en.json    traductions (clé → texte)
  sysm/
    app.py                  Adw.Application, options --version / --page
    window.py               MainWindow : sidebar, NavigationView, Paned + terminal,
                            tâches (run_cmd, exec, run_job), lignes de commande
                            (cmd_row, arg_row, file_row), réglages, mise à jour
    catalog.py              catalogue des commandes (source unique de vérité)
    runner.py               Journal + Runner : exécution, pkexec, capture, write root
    packages.py             DNF/Flatpak/Pacman : installés, recherche, parsing,
                            dépôts RPM (.repo) et remotes Flatpak
    appimage.py             scan ~/Applications, noms, tailles, raccourcis, ELF
    net.py                  fetch texte/JSON, download avec progression
    updater.py              vérification / application des MAJ de l'application
    i18n.py                 T(), _L(), langues disponibles
    theme.py                ThemeSync (clair/sombre, accent, animations) + APP_CSS
    sections.py             sections de la barre latérale (id, clé i18n, icône, groupe)
    terminal.py             panneau terminal (TextView + tags couleur + progression)
    changelog.py            parseur de CHANGELOG.md
    pages/
      common.py             page(), group(), row(), text_button(), confirm(), avatar(),
                            pill(), dropdown(), switch(), empty_state(), open_url()
      home.py               accueil (3 onglets)
      apps.py               recherche unifiée en tuiles (AppsView)
      detail.py             fiche d'une application (Pkg)
      dnf.py, flatpak.py, pacman.py
      repos.py              dépôts RPM + Flatpak (activation, ajout, suppression)
      appimage.py           liste + fiche AppImage (build, build_detail)
      system.py             maintenance système (infos, services, journal, etc.)
      changelog.py, about.py
tools/gen_commands_doc.py   génère COMMANDS.md depuis catalog.py
```

### Flux d'une commande

1. La page appelle `window.run_cmd("dnf.install", args="htop", confirm=…, refresh=…)`
   (ou `cmd_row` / `arg_row` / `file_row` pour construire la ligne).
2. `run_cmd` lit `catalog.BY_ID[id]`, construit `argv` avec `catalog.argv_of`, vérifie
   l'outil requis (`cmd.need`) et propose une confirmation (`Adw.AlertDialog`) si demandé.
3. `window.exec(argv, root, title, on_done)` : ouvre le terminal, affiche le spinner,
   lance `Runner.run` dans un thread, puis revient sur le thread GTK (`GLib.idle_add`).
4. `Runner.run` préfixe par `pkexec` si `root=True` (ou `sudo`, ou rien), force
   `LC_ALL=C.UTF-8`, diffuse chaque ligne au `Journal`, et renvoie un `Result`.
5. Le terminal (`TerminalPane`) écoute le `Journal` et colore les lignes
   (`cmd`, `out`, `err`, `ok`, `info`, `warning`). Les lignes contenant un mot d'erreur
   passent en rouge.
6. `_finish_command` : toast (succès / échec / annulé), puis `on_done(result)` et
   éventuellement `refresh_current()` (reconstruit la page ou rappelle son
   `refresh_callback`).
7. Les tâches Python (recherche, téléchargement, écriture root, MAJ de l'app)
   passent par `window.run_job(title, worker, on_done)` ; `worker(runner, journal,
   report)` renvoie `(ok, message)` et `report(fraction, texte)` pilote la barre de
   progression.

**Une seule tâche à la fois** (`window.busy`) : les autres boutons sont refusés avec un
toast. Le bouton stop appelle `Runner.cancel()` (SIGTERM sur le groupe de processus).

### Écriture de fichiers root

`Runner.write(path, content, root=True)` écrit via `pkexec sh -c 'cat > "$1" && chmod 644 "$1"'`.
Utilisé pour : créer un `.repo`, retirer une section d'un `.repo`, supprimer un fichier
vide (`rm -f` avec le préfixe d'élévation). Sans droits root (tests), `PS5SM_ELEVATE=""`.

### Dépôts

- **RPM** : lecture directe de `paths.YUM_REPOS_DIR` (`/etc/yum.repos.d`), découpage
  brut par section `[id]` (pas de configparser : on préserve le format). Activation /
  désactivation par `dnf config-manager setopt <id>.enabled=1|0` (dnf5) ou
  `--set-enabled/--set-disabled <id>` (dnf4), version détectée par `dnf --version`.
- **Flatpak** : `flatpak remotes --show-disabled --columns=name,url,options` ; l'option
  `disabled` indique un dépôt désactivé. Activation : `remote-modify --enable/--disable`,
  ajout : `remote-add --if-not-exists <nom> <url>` (polkit géré par Flatpak, pas de pkexec).

### Fichiers et dossiers

| Contenu | Chemin |
| --- | --- |
| Configuration | `~/.config/ps5-system-manager/config.json` |
| État / historique | `~/.local/state/ps5-system-manager/` |
| Téléchargements temporaires | `~/.cache/ps5-system-manager/downloads/` |
| AppImages | `~/Applications` (clé `appimage_dir` de la config) |
| Raccourcis AppImage | `~/.local/share/applications/sysm-<slug>.desktop` |

## 4. Ajouter une commande

1. Déclarer l'entrée dans `app/sysm/catalog.py` avec `_c(...)` :
   `id`, `module`, `group`, `label` (fr), `label_en`, `argv` (gabarit, jetons
   `{args}` découpé comme un shell, `{path}`, `{service}`, `{id}`, `{url}`, `{name}`,
   `{remote}`, `{value}`…), `root=True` si droits root, `need="dnf"` si l'outil est
   requis, `note` / `note_en` facultatives.
2. Ajouter la ligne dans la page concernée :
   - commande simple : `window.cmd_row("dnf.upgrade", icon=…, suggested=True, confirm=True)` ;
   - avec saisie : `window.arg_row("dnf.install", placeholder=T("ph.packages"), param="args")` ;
   - avec fichier : `window.file_row("dnf.install-local", param="path", patterns=["*.rpm"])` ;
   - valeur fixe : `window.cmd_row("appimage.run", fixed={"path": str(path)})` ;
   - champ partagé : `window.cmd_row(..., shared_entry=entry, param="service")`.
   Le titre de la ligne vient du catalogue (fr/en) ; le sous-titre affiche la commande
   (`$ sudo …`) ; le bouton « Exécuter » est désactivé si l'outil est absent.
3. Regénérer la documentation : `python3 tools/gen_commands_doc.py` (met à jour
   `COMMANDS.md`). Vérifier la section « À voir plus tard » si la commande n'est pas
   ajoutée.

## 5. Ajouter une page

1. Créer `app/sysm/pages/ma_page.py` avec `build(window) -> Adw.NavigationPage`
   (utiliser `common.page(window, T("section.xxx"), contenu, sous_titre)` pour avoir
   le bouton retour, les boutons de fenêtre et le bouton terminal).
2. Ajouter la section dans `app/sysm/sections.py` (`id`, clé i18n, icône, groupe).
3. Ajouter le builder dans `MainWindow._build_section_page` (`builders = {...}`).
4. Ajouter les clés i18n dans `fr.json` et `en.json` (mêmes clés, mêmes `{placeholders}`).
5. Pour une page avec bouton Actualiser dans l'en-tête : `refresh=window.refresh_section`.
   Pour une fiche empilée : `refresh=callback` (le callback met la fiche à jour,
   `window.refresh_current()` l'appelle).

## 6. Ajouter une langue

1. Copier `app/langs/en.json` vers `app/langs/<code>.json` et traduire les valeurs
   (ne pas changer les clés ni les `{placeholders}`, ne pas traduire les clés
   commençant par `_`).
2. Inscrire le code et son nom dans `i18n.LANG_NAMES` (`app/sysm/i18n.py`).
3. La langue apparaît automatiquement dans **Accueil → Réglages → Langue**.

Règles i18n : `T("clé")` pour les textes d'interface, `_L("fr", "en")` pour les messages
dynamiques du moteur (threads), `catalog` fournit les titres des commandes
(`cmd.title(i18n.LANG)`). Les `Adw.ActionRow` créés avec du texte dynamique doivent
appeler `set_use_markup(False)` avant `set_title`/`set_subtitle` (les URL contiennent
`&` et `<`).

## 7. Lancement et tests de développement

Options : `--version`, `--page <home|apps|dnf|flatpak|pacman|repos|appimage|system|about>`.

Variables d'environnement (développement / tests uniquement) :

| Variable | Effet |
| --- | --- |
| `PS5SM_PAGE` | page ouverte au démarrage (comme `--page`) |
| `PS5SM_QUERY` | pré-remplit la recherche de la page Applications |
| `PS5SM_HOME_TAB` | onglet de l'accueil (`info`, `updates`, `settings`) |
| `PS5SM_ELEVATE` | remplace le préfixe d'élévation (`""` = aucun, `"sudo"`, `"pkexec"`…) |
| `PS5SM_YUM_REPOS_DIR` | dossier des `.repo` lu/écrit (défaut `/etc/yum.repos.d`) |
| `PS5SM_APPIMAGE_DIR` | dossier des AppImages (défaut `~/Applications`) |
| `PS5SM_APP_DIR` | dossier de l'application cherché par le lanceur |

Vérifications rapides (obligatoires avant de livrer) :

```bash
python3 -m compileall -q app/sysm app/ps5-system-manager tools   # syntaxe
python3 tools/gen_commands_doc.py                                 # COMMANDS.md à jour
```

Contrôle i18n (à refaire si des clés changent) : toutes les clés `T("…")` des fichiers
`.py` doivent exister dans `fr.json` et `en.json`, avec les mêmes `{placeholders}`.

Tests effectués pour la version 0.1.0 (environnement Ubuntu avec GTK 4.14 /
libadwaita 1.5, `dnf` et `flatpak` simulés par des scripts de test, `PS5SM_ELEVATE=""`) :
pages Accueil (3 onglets), Applications (recherche `firefox`), DNF, Flatpak, Dépôts,
AppImage, Système, À propos, changelog, fiche d'application (installation `dnf` avec
sortie dans le terminal), fiche AppImage, terminal replié. **Pas testé sur une vraie
Fedora 45** : les vrais `pkexec`, `dnf5`, `flatpak`, `pacman`, `systemctl`,
`firewall-cmd`, `fwupdmgr` restent à valider sur la machine cible.

## 8. État d'avancement

- [x] Accueil (modèle Gaming Center) : version, mise à jour de l'app, changelog, réglages, désinstallation.
- [x] Applications : recherche unifiée DNF / Flatpak / Pacman en tuiles + fiche dédiée.
- [x] DNF : 27 commandes (mises à jour, installer, désinstaller, rechercher, historique, nettoyage).
- [x] Flatpak : 19 commandes.
- [x] Pacman : 20 commandes (page prête, inactive sans l'outil).
- [x] Dépôts : RPM (liste, activer/désactiver, ajouter URL/manuel, supprimer) et Flatpak (liste, activer/désactiver, ajouter, supprimer).
- [x] AppImage : fichier local, lien de téléchargement, tuiles, fiche, raccourci, suppression.
- [x] Système : infos, services, journal, pare-feu, date/heure, nettoyage, noyau/micrologiciel, RPM.
- [x] Terminal à droite, repliable, coloré, progression, arrêt, copie, effacement.
- [x] FR / EN, thème clair/sombre/bureau, accent, icône logo Fedora.
- [x] `README.md`, `instructions.md`, `COMMANDS.md` (généré), `CHANGELOG.md` / `.en.md`, `LICENSE`.
- [ ] Validation sur une vraie Fedora 45 (pkexec, dnf5, flatpak réels).
- [ ] Captures d'écran refaites sur Fedora (celles du README viennent de l'environnement de test).
- [ ] Idées : `dnf system-upgrade`, gestion des utilisateurs, NetworkManager, sauvegardes Btrfs/Snapper, profils de permissions Flatpak (voir « À voir plus tard » dans `COMMANDS.md`).
- [ ] Autres langues (le mécanisme est prêt : `app/langs/<code>.json` + `LANG_NAMES`).

## 9. Journal des décisions

- **2026-12-20** — Création du projet, version 0.1.0. Recherche par vraies commandes
  (`dnf search`, `flatpak search`, `pacman -Ss`) analysées puis affichées en tuiles.
  Les commandes en lecture seule tournent sans root ; seules celles qui modifient le
  système utilisent `pkexec` (affiché `sudo`). Flatpak gère son autorisation lui-même.
  Icône générée depuis le logo Fedora officiel (Wikimedia Commons) sur un carré arrondi clair.
