#!/usr/bin/env bash
# Installation de PS5 Fedora - System Manager (Fedora, GTK4 / Libadwaita).
# Usage : ./install.sh [--source DIR] [--uninstall]
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SRC"
PREFIX="/opt/ps5-system-manager"
BIN="/usr/local/bin/ps5-system-manager"
DESKTOP="/usr/share/applications/ps5-system-manager.desktop"
ICON="/usr/share/pixmaps/ps5-system-manager.png"
ICON_ROOT="/usr/share/icons/hicolor"
SLUG="ps5-system-manager"
MODE="install"

usage() {
    cat <<'EOF'
Usage : install.sh [options]

  --source DIR   dossier de l'application à installer (défaut : ce dossier)
  --uninstall    supprime System Manager du système
  -h, --help     affiche cette aide
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --source)
            SOURCE="$(cd "$2" && pwd)"
            shift 2
            ;;
        --uninstall)
            MODE="uninstall"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "Option inconnue : $1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if [ "$(id -u)" -ne 0 ]; then
    if command -v pkexec >/dev/null 2>&1; then
        exec pkexec bash "$0" "$@"
    fi
    echo "Cette installation demande les droits root : lance-la avec sudo." >&2
    exit 1
fi

if [ "$MODE" = "uninstall" ]; then
    rm -rf "$PREFIX"
    rm -f "$BIN" "$DESKTOP" "$ICON"
    for size in 48 64 128 256 512; do
        rm -f "$ICON_ROOT/${size}x${size}/apps/${SLUG}.png"
    done
    gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true
    update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
    echo "PS5 Fedora - System Manager désinstallé."
    exit 0
fi

if ! python3 -c "import gi" >/dev/null 2>&1; then
    if command -v dnf >/dev/null 2>&1; then
        echo "Installation des dépendances GTK4 / Libadwaita…"
        dnf install -y python3-gobject gtk4 libadwaita polkit desktop-file-utils
    else
        echo "PyGObject manquant : installe python3-gobject, gtk4 et libadwaita." >&2
        exit 1
    fi
fi

if [ ! -f "$SOURCE/${SLUG}" ]; then
    echo "Source invalide : $SOURCE" >&2
    exit 1
fi

install -d -m 0755 "$PREFIX"
rm -rf "$PREFIX/app"
cp -a "$SOURCE" "$PREFIX/app"
rm -rf "$PREFIX/app/__pycache__" "$PREFIX/app"/sysm/__pycache__ "$PREFIX/app"/sysm/pages/__pycache__

# Notes de version : l'application les lit dans app/ (CHANGELOG.md / .en.md).
REPO_ROOT="$(cd "$SOURCE/.." && pwd)"
for name in CHANGELOG.md CHANGELOG.en.md COMMANDS.md README.md LICENSE; do
    if [ -f "$REPO_ROOT/$name" ]; then
        cp -a "$REPO_ROOT/$name" "$PREFIX/app/$name"
    fi
done

ln -sfn "$PREFIX/app/${SLUG}" "$BIN"
install -m 0644 "$PREFIX/app/${SLUG}.desktop" "$DESKTOP"
chmod 0755 "$PREFIX/app/${SLUG}"
chmod 0755 "$PREFIX/app/install.sh"

for size in 48 64 128 256 512; do
    if [ -f "$PREFIX/app/icons/$size/${SLUG}.png" ]; then
        install -Dm0644 "$PREFIX/app/icons/$size/${SLUG}.png" \
            "$ICON_ROOT/${size}x${size}/apps/${SLUG}.png"
    fi
done
if [ -f "$PREFIX/app/icons/512/${SLUG}.png" ]; then
    install -Dm0644 "$PREFIX/app/icons/512/${SLUG}.png" "$ICON"
fi
# Icône vectorielle (logo Fedora) en complément des PNG.
if [ -f "$PREFIX/app/icons/${SLUG}.svg" ]; then
    install -Dm0644 "$PREFIX/app/icons/${SLUG}.svg" \
        "$ICON_ROOT/scalable/apps/${SLUG}.svg"
fi
gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true
update-desktop-database /usr/share/applications >/dev/null 2>&1 || true

VERSION="$(cat "$PREFIX/app/version.txt" 2>/dev/null || echo "0.0.0")"
echo "PS5 Fedora - System Manager $VERSION installé dans $PREFIX."
if "$BIN" --version >/dev/null 2>&1; then
    echo "Lanceur vérifié : $SLUG $VERSION"
else
    echo "Attention : le lanceur n'a pas répondu correctement." >&2
    echo "Diagnostic : python3 -c 'import gi' && $BIN --version" >&2
fi
echo "Lance-le depuis le menu des applications ou avec : $SLUG"
