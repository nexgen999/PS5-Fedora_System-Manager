# Journal des versions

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
