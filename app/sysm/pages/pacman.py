"""Page Pacman (systèmes Arch) : menu de catégories avec sous-menus simples."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402
from .dnf import missing_notice  # noqa: E402


def _updates(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("pacman.g_updates"), T("pacman.g_updates_sub"))
    group.add(window.cmd_row("pacman.upgradable", icon="software-update-available-symbolic"))
    group.add(window.cmd_row("pacman.sync-upgrade", icon="folder-download-symbolic", suggested=True, confirm=True, button=T("action.update_all")))
    group.add(window.cmd_row("pacman.sysupgrade", icon="folder-download-symbolic", confirm=True))
    group.add(window.cmd_row("pacman.refresh", icon="view-refresh-symbolic", confirm=True))
    page.add(group)
    return page


def _install(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("pacman.g_install"), T("pacman.g_install_sub"))
    group.add(window.arg_row("pacman.install", placeholder=T("ph.packages"), icon="list-add-symbolic", suggested=True, button=T("action.install")))
    group.add(window.file_row("pacman.install-local", param="path", patterns=["*.pkg.tar.zst", "*.pkg.tar.xz"], icon="document-open-symbolic", button=T("action.choose_file")))
    group.add(window.arg_row("pacman.download-only", placeholder=T("ph.packages"), icon="folder-download-symbolic"))
    page.add(group)
    return page


def _remove(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("pacman.g_remove"), T("pacman.g_remove_sub"))
    group.add(window.arg_row("pacman.remove", placeholder=T("ph.packages"), icon="user-trash-symbolic", destructive=True, confirm=True, button=T("action.uninstall")))
    group.add(window.arg_row("pacman.remove-deps", placeholder=T("ph.packages"), destructive=True, confirm=True, button=T("action.uninstall")))
    group.add(window.cmd_row("pacman.remove-orphans", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    page.add(group)
    return page


def _search(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("pacman.g_search"), T("pacman.g_search_sub"))
    group.add(window.arg_row("pacman.search", placeholder=T("ph.search_term"), icon="system-search-symbolic", suggested=True, button=T("action.search"), width_chars=24))
    group.add(window.arg_row("pacman.search-installed", placeholder=T("ph.search_term"), icon="system-search-symbolic", width_chars=24))
    group.add(
        common.row(
            T("apps.tile_search_title"),
            T("apps.tile_search_sub"),
            "view-grid-symbolic",
            activatable=True,
            callback=lambda: window.select_section("apps"),
        )
    )
    group.add(window.cmd_row("pacman.list-installed", icon="view-list-symbolic"))
    group.add(window.cmd_row("pacman.explicit", icon="view-list-symbolic"))
    group.add(window.arg_row("pacman.info", placeholder=T("ph.package"), icon="dialog-information-symbolic"))
    group.add(window.arg_row("pacman.files", placeholder=T("ph.package"), icon="text-x-generic-symbolic"))
    group.add(window.arg_row("pacman.owns", placeholder=T("ph.file_path"), icon="system-search-symbolic"))
    page.add(group)
    return page


def _clean(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("pacman.g_clean"), T("pacman.g_clean_sub"))
    group.add(window.cmd_row("pacman.clean-cache", icon="edit-clear-all-symbolic", confirm=True))
    group.add(window.cmd_row("pacman.clean-all", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    group.add(window.cmd_row("pacman.check-dbs", icon="emblem-system-symbolic"))
    page.add(group)
    return page


CATEGORIES: tuple[tuple[str, str, str, object], ...] = (
    ("software-update-available-symbolic", "pacman.g_updates", "pacman.g_updates_sub", _updates),
    ("list-add-symbolic", "pacman.g_install", "pacman.g_install_sub", _install),
    ("user-trash-symbolic", "pacman.g_remove", "pacman.g_remove_sub", _remove),
    ("system-search-symbolic", "pacman.g_search", "pacman.g_search_sub", _search),
    ("edit-clear-all-symbolic", "pacman.g_clean", "pacman.g_clean_sub", _clean),
)


def build(window) -> Adw.NavigationPage:
    cards = []
    for icon, title_key, sub_key, builder in CATEGORIES:
        def open_page(builder=builder, title_key=title_key, sub_key=sub_key) -> None:
            window.nav.push(common.subpage(window, T(title_key), T("section.pacman"), builder(window)))

        cards.append((icon, T(title_key), T(sub_key), open_page))
    notices = []
    if not has_tool("pacman"):
        notices.append(missing_notice("pacman", "Pacman"))
        notices.append(common.notice("dialog-information-symbolic", T("pacman.fedora_note_title") + " — " + T("pacman.fedora_note")))
    return common.hub_page(window, T("section.pacman"), T("pacman.subtitle"), T("hub.intro"), cards, notices)
