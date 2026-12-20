"""Accueil : identité de l'application, mises à jour et réglages en onglets.

Même mise en page que PS5 Fedora - Gaming Center : bandeau (logo, nom,
version), puis trois onglets « Informations », « Mises à jour » et « Réglages ».
"""

from __future__ import annotations

import os
import platform
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import i18n, paths, runner as runner_module  # noqa: E402
from ..i18n import T  # noqa: E402
from ..theme import ACCENT_ORDER, ThemeSync  # noqa: E402
from . import common  # noqa: E402

THEME_MODES = ("system", "light", "dark")
TOOLS = ("dnf", "flatpak", "pacman")


def _os_name() -> str:
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system() or "Linux"


def build(window) -> Adw.NavigationPage:
    stack = Adw.ViewStack()
    pages = (
        ("info", "home.tab.info", "dialog-information-symbolic", _information(window)),
        ("updates", "home.tab.updates", "software-update-available-symbolic", _updates(window)),
        ("settings", "home.tab.settings", "emblem-system-symbolic", _settings(window)),
    )
    for name, label_key, icon, content in pages:
        page = stack.add_titled(common.scroller(content), name, T(label_key))
        try:
            page.set_icon_name(icon)
        except AttributeError:  # Libadwaita < 1.2
            pass
    try:
        stack.set_visible_child_name(os.environ.get("PS5SM_HOME_TAB") or window.home_tab or "info")
    except (AttributeError, TypeError):
        pass

    def on_tab(_stack, _param) -> None:
        name = stack.get_visible_child_name()
        if name:
            window.home_tab = name

    stack.connect("notify::visible-child", on_tab)

    switcher = Adw.ViewSwitcher(stack=stack)
    switcher.set_policy(Adw.ViewSwitcherPolicy.WIDE)
    switcher.set_halign(Gtk.Align.CENTER)
    bar = Gtk.Box(halign=Gtk.Align.CENTER)
    bar.set_margin_bottom(10)
    bar.append(switcher)

    top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    top.append(_hero())
    top.append(bar)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    outer.append(common.clamp(top))
    outer.append(stack)
    return common.page(window, T("section.home"), outer)


# ---------------------------------------------------------------------- bandeau


def _hero() -> Gtk.Widget:
    """Logo, nom et version centrés."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.set_halign(Gtk.Align.CENTER)
    box.set_margin_top(18)
    box.set_margin_bottom(10)

    icon_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
    if icon_file.is_file():
        image = Gtk.Image.new_from_file(str(icon_file))
        image.set_pixel_size(72)
        image.set_halign(Gtk.Align.CENTER)
        box.append(image)

    title = Gtk.Label(label=paths.APP_NAME, halign=Gtk.Align.CENTER, justify=Gtk.Justification.CENTER)
    title.add_css_class("sysm-hero-title")
    box.append(title)

    subtitle = Gtk.Label(
        label=T("home.hero_sub", version=paths.APP_VERSION),
        halign=Gtk.Align.CENTER,
        justify=Gtk.Justification.CENTER,
        wrap=True,
    )
    subtitle.add_css_class("caption")
    subtitle.add_css_class("dim-label")
    box.append(subtitle)
    return box


# ----------------------------------------------------------------- informations


def _information(window) -> Gtk.Widget:
    box = common.column()

    about = common.group(T("home.app"), T("home.app_sub"))
    about.add(common.row(T("manager.version"), paths.APP_VERSION, "software-update-available-symbolic"))
    update = window.app_update
    about.add(
        common.row(
            T("manager.available"),
            T("manager.update_found", version=update.version)
            if update and update.available
            else T("manager.up_to_date"),
            "software-update-available-symbolic",
        )
    )
    about.add(
        common.row(
            T("home.changelog_title"),
            T("home.changelog_row_sub", version=paths.APP_VERSION),
            "document-open-recent-symbolic",
            activatable=True,
            callback=window.open_changelog,
        )
    )
    about.add(
        common.row(
            T("home.repo_row"),
            T("home.repo_row_sub"),
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(paths.REPO_URL),
        )
    )
    common.add(box, about)

    state = common.group(T("home.state"), T("home.state_sub"))
    state.add(common.row(T("home.os"), _os_name(), "computer-symbolic"))
    state.add(common.row(T("home.kernel"), platform.release(), "application-x-firmware-symbolic"))
    tool_icons = ("system-software-install-symbolic", "application-x-addon-symbolic", "system-run-symbolic")
    for tool, key, icon in zip(TOOLS, ("tool.dnf", "tool.flatpak", "tool.pacman"), tool_icons):
        installed = runner_module.has_tool(tool)
        row = common.row(T(key), T("tool.present") if installed else T("tool.absent"), icon)
        row.add_suffix(
            common.pill(T("state.installed") if installed else T("state.absent"), "ok" if installed else "muted")
        )
        state.add(row)
    common.add(box, state)

    quick = common.group(T("home.quick"), T("home.quick_sub"))
    quick.add(
        common.row(
            T("home.quick_search"),
            T("home.quick_search_sub"),
            "system-search-symbolic",
            activatable=True,
            callback=lambda: window.select_section("apps"),
        )
    )
    quick.add(window.cmd_row("dnf.check-update", icon="software-update-available-symbolic"))
    quick.add(
        window.cmd_row(
            "dnf.upgrade", icon="folder-download-symbolic", suggested=True, button=T("action.update_all")
        )
    )
    quick.add(
        window.cmd_row(
            "flatpak.update-all",
            icon="application-x-addon-symbolic",
            button=T("action.update_all"),
        )
    )
    common.add(box, quick)

    maintenance = common.group(T("home.maintenance"), T("home.maintenance_sub"))
    uninstall_row = common.row(T("manager.uninstall_app"), T("manager.uninstall_app_sub"), "user-trash-symbolic")
    uninstall_row.add_suffix(
        common.suffix_button(
            "user-trash-symbolic",
            T("action.uninstall"),
            window.confirm_uninstall_self,
            destructive=True,
        )
    )
    maintenance.add(uninstall_row)
    common.add(box, maintenance)
    return box


# ------------------------------------------------------------------ mises à jour


def _updates(window) -> Gtk.Widget:
    box = common.column()

    app_group = common.group(T("home.updates"), T("home.updates_app_sub"))
    app_group.add(common.row(T("manager.version"), paths.APP_VERSION, "software-update-available-symbolic"))
    update = window.app_update
    app_group.add(
        common.row(
            T("manager.available"),
            T("manager.update_found", version=update.version)
            if update and update.available
            else T("manager.up_to_date"),
            "software-update-available-symbolic",
        )
    )
    check_row = common.row(T("manager.check"), T("manager.check_sub"), "view-refresh-symbolic")
    check_row.add_suffix(common.text_button(T("action.check"), window.check_app_update, suggested=True))
    app_group.add(check_row)
    update_row = common.row(T("manager.update_app"), T("manager.update_app_sub"), "folder-download-symbolic")
    update_row.add_suffix(common.text_button(T("action.update"), window.update_app, suggested=True))
    app_group.add(update_row)
    common.add(box, app_group)

    system_group = common.group(T("home.updates_system"), T("home.updates_system_sub"))
    system_group.add(window.cmd_row("dnf.check-update", icon="software-update-available-symbolic"))
    system_group.add(
        window.cmd_row("dnf.upgrade", icon="folder-download-symbolic", suggested=True, button=T("action.update_all"))
    )
    system_group.add(window.cmd_row("dnf.upgrade-security", icon="security-high-symbolic"))
    system_group.add(window.cmd_row("dnf.upgrade-refresh", icon="view-refresh-symbolic"))
    system_group.add(window.cmd_row("flatpak.update-all", icon="application-x-addon-symbolic"))
    system_group.add(window.cmd_row("pacman.sync-upgrade", icon="system-run-symbolic"))
    common.add(box, system_group)
    return box


# ----------------------------------------------------------------------- réglages


def _index(codes: tuple[str, ...], value: str) -> int:
    return codes.index(value) if value in codes else 0


def _settings(window) -> Gtk.Widget:
    box = common.column()
    common.add(box, _appearance_group(window))
    common.add(box, _general_group(window))
    return box


def _appearance_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("home.appearance"), T("home.appearance_sub"))

    theme_row = common.row(T("home.theme"), T("home.theme_sub"))
    theme_row.add_suffix(
        common.dropdown(
            [T(f"theme.{mode}") for mode in THEME_MODES],
            _index(THEME_MODES, str(window.config.get("theme") or "system")),
            lambda index: window.set_config("theme", THEME_MODES[index]),
        )
    )
    group.add(theme_row)

    accents = ("system", *ACCENT_ORDER)
    accent_row = common.row(T("home.accent"), T("home.accent_sub"))
    accent_row.add_suffix(
        common.dropdown(
            [T(f"accent.{name}") for name in accents],
            _index(accents, str(window.config.get("accent") or "system")),
            lambda index: window.set_config("accent", accents[index]),
        )
    )
    group.add(accent_row)

    animations_row = common.row(T("home.animations"), T("home.animations_sub"))
    animations_row.add_suffix(
        common.switch(
            bool(window.config.get("animations", True)),
            lambda active: window.set_config("animations", active),
        )
    )
    group.add(animations_row)
    return group


def _general_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("home.settings"))

    languages = i18n.available_languages()
    codes = list(languages)
    current = str(window.config.get("language", "fr"))
    language_row = common.row(T("manager.language"), T("manager.language_sub"))
    language_row.add_suffix(
        common.dropdown(
            [languages[code] for code in codes],
            _index(tuple(codes), current),
            lambda index: window.set_language(codes[index]),
        )
    )
    group.add(language_row)

    terminal_row = common.row(T("manager.terminal"), T("manager.terminal_sub"))
    terminal_row.add_suffix(
        common.switch(
            bool(window.config.get("terminal_open", True)),
            lambda active: window.set_config("terminal_open", active),
        )
    )
    group.add(terminal_row)

    check_row = common.row(T("manager.auto_check"), T("manager.auto_check_sub"))
    check_row.add_suffix(
        common.switch(
            bool(window.config.get("check_updates", True)),
            lambda active: window.set_config("check_updates", active),
        )
    )
    group.add(check_row)

    auto_row = common.row(T("home.auto_update"), T("home.auto_update_sub"))
    auto_row.add_suffix(
        common.switch(
            bool(window.config.get("auto_update", True)),
            lambda active: window.set_config("auto_update", active),
        )
    )
    group.add(auto_row)
    return group


# Le thème global est aussi accessible ici pour les pages qui en ont besoin.
__all__ = ["build", "ThemeSync"]
