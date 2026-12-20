#!/usr/bin/env bash
# Installation de PS5 Fedora - System Manager (Fedora, GTK4 / Libadwaita).
# Usage : sudo ./app/install.sh [--source DIR] [--uninstall]
# Seuls les fichiers de l'application sont copiés (pas la documentation du dépôt).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SRC"
PREFIX="${PS5SM_PREFIX:-/opt/ps5-system-manager}"
BIN="${PS5SM_BIN:-/usr/local/bin/ps5-system-manager}"
DESKTOP="${PS5SM_DESKTOP:-/usr/share/applications/ps5-system-manager.desktop}"
ICON="${PS5SM_ICON:-/usr/share/pixmaps/ps5-system-manager.png}"
ICON_ROOT="${PS5SM_ICON_ROOT:-/usr/share/icons/hicolor}"
SKIP_DEPS="${PS5SM_SKIP_DEPS:-0}"
SLUG="ps5-system-manager"
SIZES="48 64 128 256 512"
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

# PS5SM_PREFIX et les autres variables PS5SM_* servent aux tests : elles
# permettent d'installer dans un dossier choisi sans être root.
if [ "$(id -u)" -ne 0 ] && [ -z "${PS5SM_PREFIX:-}" ]; then
    if command -v pkexec >/dev/null 2>&1; then
        exec pkexec bash "$0" "$@"
    fi
    echo "Cette installation demande les droits root : lance-la avec sudo." >&2
    exit 1
fi

# ------------------------------------------------------------------ désinstallation

if [ "$MODE" = "uninstall" ]; then
    rm -rf "$PREFIX"
    rm -f "$BIN" "$DESKTOP" "$ICON"
    for size in $SIZES; do
        rm -f "$ICON_ROOT/${size}x${size}/apps/${SLUG}.png"
    done
    rm -f "$ICON_ROOT/scalable/apps/${SLUG}.svg"
    gtk-update-icon-cache -f -t "$ICON_ROOT" >/dev/null 2>&1 || true
    update-desktop-database "$(dirname "$DESKTOP")" >/dev/null 2>&1 || true
    echo "PS5 Fedora - System Manager désinstallé."
    echo "Les réglages personnels (~/.config/${SLUG}) et les AppImages (~/Applications) sont conservés."
    exit 0
fi

# ------------------------------------------------------------------------ installation

if [ "$SKIP_DEPS" != "1" ] && ! python3 -c "import gi" >/dev/null 2>&1; then
    if command -v dnf >/dev/null 2>&1; then
        echo "Installation des dépendances GTK4 / Libadwaita…"
        dnf install -y python3-gobject gtk4 libadwaita polkit desktop-file-utils
    else
        echo "PyGObject manquant : installe python3-gobject, gtk4 et libadwaita." >&2
        exit 1
    fi
fi

if [ ! -f "$SOURCE/${SLUG}" ] || [ ! -d "$SOURCE/sysm" ]; then
    echo "Source invalide : $SOURCE (dossier app/ attendu)" >&2
    exit 1
fi

# Seuls les fichiers utiles au fonctionnement sont copiés dans $PREFIX/app :
# lanceur, code (sysm), traductions (langs), icônes et notes de version.
rm -rf "$PREFIX/app"
install -d -m 0755 "$PREFIX/app"
install -m 0755 "$SOURCE/${SLUG}" "$PREFIX/app/${SLUG}"
if [ -f "$SOURCE/install.sh" ]; then
    install -m 0755 "$SOURCE/install.sh" "$PREFIX/app/install.sh"
fi
install -m 0644 "$SOURCE/${SLUG}.desktop" "$PREFIX/app/${SLUG}.desktop"
if [ -f "$SOURCE/version.txt" ]; then
    install -m 0644 "$SOURCE/version.txt" "$PREFIX/app/version.txt"
fi
cp -a "$SOURCE/sysm" "$PREFIX/app/sysm"
cp -a "$SOURCE/langs" "$PREFIX/app/langs"

for size in $SIZES; do
    if [ -f "$SOURCE/icons/$size/${SLUG}.png" ]; then
        install -Dm0644 "$SOURCE/icons/$size/${SLUG}.png" "$PREFIX/app/icons/$size/${SLUG}.png"
    fi
done
for name in "${SLUG}.svg" "${SLUG}.png"; do
    if [ -f "$SOURCE/icons/$name" ]; then
        install -Dm0644 "$SOURCE/icons/$name" "$PREFIX/app/icons/$name"
    fi
done

# Notes de version : l'application lit app/CHANGELOG.md (ou .en.md).
REPO_ROOT="$(cd "$SOURCE/.." && pwd)"
for name in CHANGELOG.en.md CHANGELOG.md; do
    if [ -f "$REPO_ROOT/$name" ]; then
        install -m 0644 "$REPO_ROOT/$name" "$PREFIX/app/$name"
    fi
done
find "$PREFIX/app" -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true

# ------------------------------------------------------------------ intégration système

install -d -m 0755 "$(dirname "$BIN")"
ln -sfn "$PREFIX/app/${SLUG}" "$BIN"
install -d -m 0755 "$(dirname "$DESKTOP")"
install -m 0644 "$PREFIX/app/${SLUG}.desktop" "$DESKTOP"

for size in $SIZES; do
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
update-desktop-database "$(dirname "$DESKTOP")" >/dev/null 2>&1 || true

VERSION="$(cat "$PREFIX/app/version.txt" 2>/dev/null || echo "0.0.0")"
echo "PS5 Fedora - System Manager $VERSION installé dans $PREFIX."
if PYTHONDONTWRITEBYTECODE=1 "$BIN" --version >/dev/null 2>&1; then
    echo "Lanceur vérifié : $SLUG $VERSION"
else
    echo "Attention : le lanceur n'a pas répondu correctement." >&2
    echo "Diagnostic : python3 -c 'import gi' && $BIN --version" >&2
fi
echo "Lance-le depuis le menu des applications ou avec : $SLUG"
echo "Désinstallation : sudo $PREFIX/app/install.sh --uninstall"
