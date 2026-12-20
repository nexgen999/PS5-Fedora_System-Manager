"""Page DNF : mises à jour, installation, désinstallation, recherche, historique."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402


def missing_group(tool: str, what: str) -> Adw.PreferencesGroup:
    group = common.group(T("error.tool_missing_title"), T("error.tool_missing_body", tool=tool, what=what))
    group.add(common.row(T("error.tool_missing_row", tool=tool), T("error.tool_missing_row_sub"), "dialog-warning-symbolic"))
    return group


def build(window) -> Adw.NavigationPage:
    page = common.preferences_page()
    if not has_tool("dnf"):
        page.add(missing_group("dnf", "DNF"))

    # ------------------------------------------------------------ mises à jour
    updates = common.group(T("dnf.g_updates"), T("dnf.g_updates_sub"))
    updates.add(window.cmd_row("dnf.check-update", icon="software-update-available-symbolic"))
    updates.add(
        window.cmd_row(
            "dnf.upgrade",
            icon="folder-download-symbolic",
            suggested=True,
            confirm=True,
            button=T("action.update_all"),
        )
    )
    updates.add(window.cmd_row("dnf.upgrade-refresh", icon="view-refresh-symbolic", confirm=True))
    updates.add(window.cmd_row("dnf.upgrade-security", icon="security-high-symbolic", confirm=True))
    updates.add(
        window.arg_row("dnf.upgrade-pkg", placeholder=T("ph.package"), icon="software-update-available-symbolic")
    )
    updates.add(window.cmd_row("dnf.distro-sync", icon="view-synchronize-symbolic", confirm=True))
    updates.add(window.arg_row("dnf.downgrade", placeholder=T("ph.package"), icon="go-down-symbolic", confirm=True))
    page.add(updates)

    # ---------------------------------------------------------------- installer
    install = common.group(T("dnf.g_install"), T("dnf.g_install_sub"))
    install.add(
        window.arg_row(
            "dnf.install",
            placeholder=T("ph.packages"),
            icon="list-add-symbolic",
            suggested=True,
            button=T("action.install"),
        )
    )
    install.add(window.arg_row("dnf.reinstall", placeholder=T("ph.package"), icon="view-refresh-symbolic"))
    install.add(
        window.file_row(
            "dnf.install-local",
            param="path",
            patterns=["*.rpm"],
            icon="software-update-available-symbolic",
            button=T("action.choose_file"),
        )
    )
    install.add(window.cmd_row("dnf.group-list", icon="view-list-symbolic"))
    install.add(window.arg_row("dnf.group-install", placeholder=T("ph.group"), icon="list-add-symbolic"))
    page.add(install)

    # ------------------------------------------------------------- désinstaller
    remove = common.group(T("dnf.g_remove"), T("dnf.g_remove_sub"))
    remove.add(
        window.arg_row(
            "dnf.remove",
            placeholder=T("ph.packages"),
            icon="user-trash-symbolic",
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    remove.add(
        window.arg_row(
            "dnf.group-remove",
            placeholder=T("ph.group"),
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    remove.add(window.cmd_row("dnf.autoremove", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    page.add(remove)

    # ---------------------------------------------------------------- rechercher
    search = common.group(T("dnf.g_search"), T("dnf.g_search_sub"))
    search.add(
        window.arg_row(
            "dnf.search",
            placeholder=T("ph.search_term"),
            icon="system-search-symbolic",
            suggested=True,
            button=T("action.search"),
            width_chars=24,
        )
    )
    search.add(
        common.row(
            T("apps.tile_search_title"),
            T("apps.tile_search_sub"),
            "view-grid-symbolic",
            activatable=True,
            callback=lambda: window.select_section("apps"),
        )
    )
    search.add(window.arg_row("dnf.info", placeholder=T("ph.package"), icon="dialog-information-symbolic"))
    search.add(window.cmd_row("dnf.list-installed", icon="view-list-symbolic"))
    search.add(window.cmd_row("dnf.list-available", icon="view-list-symbolic"))
    search.add(window.arg_row("dnf.provides", placeholder=T("ph.file_or_command"), icon="system-search-symbolic"))
    search.add(window.arg_row("dnf.repoquery-files", placeholder=T("ph.package"), icon="text-x-generic-symbolic"))
    page.add(search)

    # ---------------------------------------------------------------- historique
    history = common.group(T("dnf.g_history"), T("dnf.g_history_sub"))
    history.add(window.cmd_row("dnf.history", icon="document-open-recent-symbolic"))
    history.add(
        window.arg_row("dnf.history-info", placeholder=T("ph.transaction_id"), width_chars=6, icon="dialog-information-symbolic")
    )
    history.add(
        window.arg_row(
            "dnf.history-undo",
            placeholder=T("ph.transaction_id"),
            width_chars=6,
            destructive=True,
            confirm=True,
        )
    )
    history.add(
        window.arg_row(
            "dnf.history-rollback",
            placeholder=T("ph.transaction_id"),
            width_chars=6,
            destructive=True,
            confirm=True,
        )
    )
    page.add(history)

    # ----------------------------------------------------------------- nettoyage
    clean = common.group(T("dnf.g_clean"), T("dnf.g_clean_sub"))
    clean.add(window.cmd_row("dnf.clean-all", icon="edit-clear-all-symbolic", confirm=True))
    clean.add(window.cmd_row("dnf.makecache", icon="view-refresh-symbolic"))
    page.add(clean)

    return common.page(window, T("section.dnf"), page, T("dnf.subtitle"))
