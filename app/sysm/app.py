"""Point d'entrée GTK4 / Libadwaita de PS5 Fedora - System Manager."""

from __future__ import annotations

import argparse
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk  # noqa: E402

from . import i18n, paths  # noqa: E402
from .theme import ThemeSync  # noqa: E402
from .window import MainWindow  # noqa: E402


class SystemManagerApplication(Adw.Application):
    def __init__(self, initial_page: str | None = None, query: str = "") -> None:
        super().__init__(
            application_id=paths.APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.window: MainWindow | None = None
        self.initial_page = initial_page
        self.query = query

    def do_activate(self) -> None:  # noqa: N802 - API GTK
        paths.ensure_dirs()
        config = paths.load_config()
        i18n.set_language(str(config.get("language") or "fr"))
        theme = ThemeSync()
        theme.apply(config)
        try:
            Gtk.Window.set_default_icon_name(paths.APP_SLUG)
        except AttributeError:
            pass
        if self.window is None:
            self.window = MainWindow(self, config, theme, self.initial_page, self.query)
        self.window.present()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=paths.APP_SLUG,
        description="Gérer tout le système Fedora : DNF, Flatpak, Pacman, dépôts, AppImages et maintenance.",
    )
    parser.add_argument("--version", action="store_true", help="affiche la version et quitte")
    parser.add_argument(
        "--page",
        default=os.environ.get("PS5SM_PAGE", ""),
        help="page à ouvrir au démarrage (home, apps, dnf, flatpak, pacman, repos, appimage, system, about)",
    )
    args, remaining = parser.parse_known_args(argv)

    if args.version:
        print(paths.APP_VERSION)
        return 0

    query = os.environ.get("PS5SM_QUERY", "")
    # Theme force dans l'application : ignorer un GTK_THEME sombre du bureau
    # (Libadwaita choisit alors lui-meme la variante claire ou sombre).
    try:
        early_config = paths.load_config()
    except Exception:  # noqa: BLE001 - configuration illisible
        early_config = {}
    if str(early_config.get("theme") or "system") in ("light", "dark"):
        os.environ.pop("GTK_THEME", None)
        os.environ.pop("GTK_THEME_DARK", None)
    application = SystemManagerApplication(args.page or None, query)
    return application.run([sys.argv[0], *remaining])


if __name__ == "__main__":
    raise SystemExit(main())
