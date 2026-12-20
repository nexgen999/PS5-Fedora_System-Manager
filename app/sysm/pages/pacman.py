"""Page Pacman (systèmes Arch) : mises à jour, installation, recherche, nettoyage."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402
from .dnf import missing_group  # noqa: E402


def build(window) -> Adw.NavigationPage:
    page = common.preferences_page()
    if not has_tool("pacman"):
        page.add(missing_group("pacman", "Pacman"))
        page.add(common.group(T("pacman.fedora_note_title"), T("pacman.fedora_note")))

    # ------------------------------------------------------------ mises à jour
    updates = common.group(T("pacman.g_updates"), T("pacman.g_updates_sub"))
    updates.add(window.cmd_row("pacman.upgradable", icon="software-update-available-symbolic"))
    updates.add(window.cmd_row("pacman.sync-upgrade", icon="folder-download-symbolic", suggested=True, confirm=True, button=T("action.update_all")))
    updates.add(window.cmd_row("pacman.sysupgrade", icon="folder-download-symbolic", confirm=True))
    updates.add(window.cmd_row("pacman.refresh", icon="view-refresh-symbolic", confirm=True))
    page.add(updates)

    # ---------------------------------------------------------------- installer
    install = common.group(T("pacman.g_install"), T("pacman.g_install_sub"))
    install.add(window.arg_row("pacman.install", placeholder=T("ph.packages"), icon="list-add-symbolic", suggested=True, button=T("action.install")))
    install.add(window.file_row("pacman.install-local", param="path", patterns=["*.pkg.tar.zst", "*.pkg.tar.xz"], icon="document-open-symbolic", button=T("action.choose_file")))
    install.add(window.arg_row("pacman.download-only", placeholder=T("ph.packages"), icon="folder-download-symbolic"))
    page.add(install)

    # ------------------------------------------------------------- désinstaller
    remove = common.group(T("pacman.g_remove"), T("pacman.g_remove_sub"))
    remove.add(window.arg_row("pacman.remove", placeholder=T("ph.packages"), icon="user-trash-symbolic", destructive=True, confirm=True, button=T("action.uninstall")))
    remove.add(window.arg_row("pacman.remove-deps", placeholder=T("ph.packages"), destructive=True, confirm=True, button=T("action.uninstall")))
    remove.add(window.cmd_row("pacman.remove-orphans", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    page.add(remove)

    # ---------------------------------------------------------------- rechercher
    search = common.group(T("pacman.g_search"), T("pacman.g_search_sub"))
    search.add(window.arg_row("pacman.search", placeholder=T("ph.search_term"), icon="system-search-symbolic", suggested=True, button=T("action.search"), width_chars=24))
    search.add(window.arg_row("pacman.search-installed", placeholder=T("ph.search_term"), icon="system-search-symbolic", width_chars=24))
    search.add(
        common.row(
            T("apps.tile_search_title"),
            T("apps.tile_search_sub"),
            "view-grid-symbolic",
            activatable=True,
            callback=lambda: window.select_section("apps"),
        )
    )
    search.add(window.cmd_row("pacman.list-installed", icon="view-list-symbolic"))
    search.add(window.cmd_row("pacman.explicit", icon="view-list-symbolic"))
    search.add(window.arg_row("pacman.info", placeholder=T("ph.package"), icon="dialog-information-symbolic"))
    search.add(window.arg_row("pacman.files", placeholder=T("ph.package"), icon="text-x-generic-symbolic"))
    search.add(window.arg_row("pacman.owns", placeholder=T("ph.file_path"), icon="system-search-symbolic"))
    page.add(search)

    # ----------------------------------------------------------------- nettoyage
    clean = common.group(T("pacman.g_clean"), T("pacman.g_clean_sub"))
    clean.add(window.cmd_row("pacman.clean-cache", icon="edit-clear-all-symbolic", confirm=True))
    clean.add(window.cmd_row("pacman.clean-all", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    clean.add(window.cmd_row("pacman.check-dbs", icon="emblem-system-symbolic"))
    page.add(clean)

    return common.page(window, T("section.pacman"), page, T("pacman.subtitle"))
