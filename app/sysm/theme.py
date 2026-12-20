"""Thème de l'application : clair/sombre, couleur d'accentuation, animations.

Par défaut, l'application suit les réglages GNOME. Les choix faits dans
l'application (onglet « Réglages » de l'accueil) prennent le dessus.
"""

from __future__ import annotations

import os
import subprocess

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gtk  # noqa: E402

# Couleurs d'accent GNOME (accent-color) : (fond, survol).
ACCENTS: dict[str, tuple[str, str]] = {
    "blue": ("#3584e4", "#1c71d8"),
    "teal": ("#2190a4", "#19788a"),
    "green": ("#3a944a", "#2f7d3d"),
    "yellow": ("#c88800", "#a87300"),
    "orange": ("#ed5b00", "#d14f00"),
    "red": ("#e62d42", "#c6263a"),
    "pink": ("#d56199", "#bc5288"),
    "purple": ("#9141ac", "#7d3995"),
    "slate": ("#6f8396", "#5f7284"),
}

# Ordre d'affichage dans les réglages.
ACCENT_ORDER = ("blue", "teal", "green", "yellow", "orange", "red", "pink", "purple", "slate")

# Styles propres à l'application : bandeau d'accueil, pastilles, tuiles, terminal.
APP_CSS = """
.sysm-hero-title {
    font-size: 1.5em;
    font-weight: 800;
}
.sysm-pill {
    border-radius: 999px;
    padding: 1px 9px;
    font-size: smaller;
    background-color: alpha(@window_fg_color, 0.08);
}
.sysm-pill.installed {
    background-color: alpha(@accent_bg_color, 0.20);
    color: @accent_color;
}
.sysm-pill.update {
    background-color: alpha(@warning_color, 0.22);
    color: @warning_color;
}
.sysm-pill.muted {
    color: alpha(@window_fg_color, 0.55);
}
.sysm-pill.error {
    background-color: alpha(@error_color, 0.18);
    color: @error_color;
}
.sysm-pill.ok {
    background-color: alpha(@success_color, 0.20);
    color: @success_color;
}
.sysm-release {
    font-size: 1.15em;
    font-weight: 700;
}
.sysm-release-card {
    padding: 14px 16px;
}
.sysm-avatar {
    border-radius: 999px;
    min-width: 44px;
    min-height: 44px;
    color: #ffffff;
    font-weight: 800;
    font-size: 1.1em;
}
.sysm-avatar-small {
    min-width: 28px;
    min-height: 28px;
    font-size: 0.85em;
}
.sysm-avatar.av0 { background-color: #3584e4; }
.sysm-avatar.av1 { background-color: #2a9d8f; }
.sysm-avatar.av2 { background-color: #e66100; }
.sysm-avatar.av3 { background-color: #9141ac; }
.sysm-avatar.av4 { background-color: #c64600; }
.sysm-avatar.av5 { background-color: #1a5fb4; }
.sysm-avatar.av6 { background-color: #986a44; }
.sysm-avatar.av7 { background-color: #3d7a3d; }
.sysm-terminal {
    border-left: 1px solid alpha(@window_fg_color, 0.12);
}
.sysm-term-header {
    padding: 6px 6px 6px 12px;
    border-bottom: 1px solid alpha(@window_fg_color, 0.10);
    min-height: 46px;
}
.sysm-term-title {
    font-weight: 700;
}
.sysm-terminal textview {
    font-family: monospace;
    font-size: 0.92em;
}
.sysm-terminal textview text {
    background-color: transparent;
}
.sysm-tile-hint {
    font-size: smaller;
    color: alpha(@window_fg_color, 0.55);
}
.sysm-app-icon {
    border-radius: 8px;
}
button.sysm-hub-card {
    padding: 18px;
    border-radius: 16px;
    background-color: alpha(@window_fg_color, 0.035);
    border: 1px solid alpha(@window_fg_color, 0.08);
    box-shadow: none;
}
button.sysm-hub-card:hover {
    background-color: alpha(@window_fg_color, 0.075);
}
button.sysm-hub-card:active {
    background-color: alpha(@window_fg_color, 0.12);
}
.sysm-hub-icon {
    min-width: 54px;
    min-height: 54px;
    border-radius: 15px;
    background-color: transparent;
    color: @accent_color;
}
.sysm-hub-icon image {
    color: @accent_color;
    -gtk-icon-size: 34px;
}
.sysm-global-progress {
    padding: 6px 12px 4px 12px;
    background-color: alpha(@window_fg_color, 0.03);
    border-bottom: 1px solid alpha(@window_fg_color, 0.08);
}
.sysm-hero-card {
    padding: 20px 22px 20px 22px;
    border-radius: 20px;
    background-color: alpha(@window_fg_color, 0.045);
    border: 1px solid alpha(@window_fg_color, 0.09);
}
.sysm-hero-icon {
    padding: 8px;
    border-radius: 18px;
    background-color: transparent;
}
.sysm-hero-card .sysm-hero-title {
    font-size: 1.8em;
}
.sysm-hero-card .sysm-pill {
    padding: 3px 12px;
    font-weight: 600;
}
.sysm-visual-list {
    background-color: transparent;
}
.sysm-compact list row,
.sysm-compact .sysm-compact-row {
    padding-top: 4px;
    padding-bottom: 4px;
    min-height: 0;
}
.sysm-compact .sysm-hero-card {
    padding: 12px 16px 12px 16px;
}
.sysm-compact .sysm-hero-card .sysm-hero-title {
    font-size: 1.4em;
}
.sysm-group-installed {
    color: @success_color;
}
"""


def _gsettings(schema: str, key: str) -> str:
    try:
        result = subprocess.run(
            ["gsettings", "get", schema, key],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip().strip("'\"") if result.returncode == 0 else ""


class ThemeSync:
    """Applique le thème : réglages GNOME, puis choix faits dans l'application."""

    def __init__(self) -> None:
        self.style_manager = Adw.StyleManager.get_default()
        self._provider: Gtk.CssProvider | None = None
        self._app_provider: Gtk.CssProvider | None = None
        self.accent = "blue"

    def apply(self, config: dict | None = None) -> None:
        settings = config or {}
        mode = str(settings.get("theme") or "system")
        self.set_mode(mode)
        accent = str(settings.get("accent") or "system")
        if accent not in ACCENTS:
            # « system » ou valeur inconnue : on suit GNOME.
            accent = _gsettings("org.gnome.desktop.interface", "accent-color") or "blue"
        self.set_accent(accent if accent in ACCENTS else "blue")
        self.set_animations(bool(settings.get("animations", True)))
        self._install_app_css()

    # ---------------------------------------------------------------- couleurs

    def set_mode(self, mode: str) -> None:
        """``system`` suit GNOME, ``light`` et ``dark`` forcent le mode."""
        if mode in ("light", "dark"):
            # Un GTK_THEME force par le bureau (Adwaita:dark...) empeche
            # Libadwaita de changer de variante : on reprend la main.
            for key in ("GTK_THEME", "GTK_THEME_DARK"):
                os.environ.pop(key, None)
            gtk_settings = Gtk.Settings.get_default()
            if gtk_settings is not None:
                try:
                    if str(gtk_settings.get_property("gtk-theme-name") or "") != "Adwaita":
                        gtk_settings.set_property("gtk-theme-name", "Adwaita")
                except (AttributeError, TypeError):
                    pass
        if mode == "light":
            self.style_manager.set_color_scheme(Adw.ColorScheme.PREFER_LIGHT)
        elif mode == "dark":
            self.style_manager.set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        else:
            self.style_manager.set_color_scheme(Adw.ColorScheme.DEFAULT)

    def set_accent(self, name: str) -> None:
        base, hover = ACCENTS.get(name, ACCENTS["blue"])
        self.accent = name if name in ACCENTS else "blue"
        css = f"""
        @define-color accent_bg_color {base};
        @define-color accent_color {base};
        @define-color accent_fg_color #ffffff;
        @define-color accent_hover_color {hover};
        """
        display = Gdk.Display.get_default()
        if display is None:
            return
        self._provider = self._load(display, self._provider, css)

    def set_animations(self, enabled: bool) -> None:
        settings = Gtk.Settings.get_default()
        if settings is None:
            return
        try:
            settings.set_property("gtk-enable-animations", enabled)
        except (AttributeError, TypeError):
            pass

    def _install_app_css(self) -> None:
        display = Gdk.Display.get_default()
        if display is None:
            return
        self._app_provider = self._load(display, self._app_provider, APP_CSS)

    @staticmethod
    def _load(display: Gdk.Display, provider: Gtk.CssProvider | None, css: str) -> Gtk.CssProvider:
        if provider is None:
            provider = Gtk.CssProvider()
            try:
                provider.load_from_string(css)
            except AttributeError:  # GTK < 4.12
                provider.load_from_data(css.encode("utf-8"))
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
            return provider
        try:
            provider.load_from_string(css)
        except AttributeError:
            provider.load_from_data(css.encode("utf-8"))
        return provider
