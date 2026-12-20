"""Page DNF : menu de catégories, chaque carte ouvre un sous-menu simple.

Le menu DNF affiche quatre grandes cartes (Mises à jour, Installer, Désinstaller,
Rechercher, Historique, Nettoyage). Chaque carte ouvre une sous-page avec les
boutons utiles, décrits en langage simple.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402


def missing_notice(tool: str, what: str) -> Gtk.Widget:
    return common.notice(
        "dialog-warning-symbolic",
        T("error.tool_missing_title") + " — " + T("error.tool_missing_body", tool=tool, what=what),
    )


def _updates(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("dnf.g_updates"), T("dnf.g_updates_sub"))
    group.add(window.cmd_row("dnf.check-update", icon="software-update-available-symbolic"))
    group.add(
        window.cmd_row(
            "dnf.upgrade",
            icon="folder-download-symbolic",
            suggested=True,
            confirm=True,
            button=T("action.update_all"),
        )
    )
    group.add(window.cmd_row("dnf.upgrade-refresh", icon="view-refresh-symbolic", confirm=True))
    group.add(window.cmd_row("dnf.upgrade-security", icon="security-high-symbolic", confirm=True))
    group.add(
        window.arg_row("dnf.upgrade-pkg", placeholder=T("ph.package"), icon="software-update-available-symbolic")
    )
    group.add(window.cmd_row("dnf.distro-sync", icon="view-synchronize-symbolic", confirm=True))
    group.add(window.arg_row("dnf.downgrade", placeholder=T("ph.package"), icon="go-down-symbolic", confirm=True))
    page.add(group)
    return page


def _install(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("dnf.g_install"), T("dnf.g_install_sub"))
    group.add(
        window.arg_row(
            "dnf.install",
            placeholder=T("ph.packages"),
            icon="list-add-symbolic",
            suggested=True,
            button=T("action.install"),
        )
    )
    group.add(window.arg_row("dnf.reinstall", placeholder=T("ph.package"), icon="view-refresh-symbolic"))
    group.add(
        window.file_row(
            "dnf.install-local",
            param="path",
            patterns=["*.rpm"],
            icon="software-update-available-symbolic",
            button=T("action.choose_file"),
        )
    )
    group.add(window.cmd_row("dnf.group-list", icon="view-list-symbolic"))
    group.add(window.arg_row("dnf.group-install", placeholder=T("ph.group"), icon="list-add-symbolic"))
    page.add(group)
    return page


def _remove(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("dnf.g_remove"), T("dnf.g_remove_sub"))
    group.add(
        window.arg_row(
            "dnf.remove",
            placeholder=T("ph.packages"),
            icon="user-trash-symbolic",
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    group.add(
        window.arg_row(
            "dnf.group-remove",
            placeholder=T("ph.group"),
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    group.add(window.cmd_row("dnf.autoremove", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    page.add(group)
    return page


def _search(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("dnf.g_search"), T("dnf.g_search_sub"))
    group.add(
        window.arg_row(
            "dnf.search",
            placeholder=T("ph.search_term"),
            icon="system-search-symbolic",
            suggested=True,
            button=T("action.search"),
            width_chars=24,
        )
    )
    group.add(
        common.row(
            T("apps.tile_search_title"),
            T("apps.tile_search_sub"),
            "view-grid-symbolic",
            activatable=True,
            callback=lambda: window.select_section("apps"),
        )
    )
    group.add(window.arg_row("dnf.info", placeholder=T("ph.package"), icon="dialog-information-symbolic"))
    group.add(window.cmd_row("dnf.list-installed", icon="view-list-symbolic"))
    group.add(window.cmd_row("dnf.list-available", icon="view-list-symbolic"))
    group.add(window.arg_row("dnf.provides", placeholder=T("ph.file_or_command"), icon="system-search-symbolic"))
    group.add(window.arg_row("dnf.repoquery-files", placeholder=T("ph.package"), icon="text-x-generic-symbolic"))
    page.add(group)
    return page


def _history(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("dnf.g_history"), T("dnf.g_history_sub"))
    group.add(window.cmd_row("dnf.history", icon="document-open-recent-symbolic"))
    group.add(
        window.arg_row("dnf.history-info", placeholder=T("ph.transaction_id"), width_chars=6, icon="dialog-information-symbolic")
    )
    group.add(
        window.arg_row(
            "dnf.history-undo",
            placeholder=T("ph.transaction_id"),
            width_chars=6,
            destructive=True,
            confirm=True,
        )
    )
    group.add(
        window.arg_row(
            "dnf.history-rollback",
            placeholder=T("ph.transaction_id"),
            width_chars=6,
            destructive=True,
            confirm=True,
        )
    )
    page.add(group)
    return page


def _clean(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("dnf.g_clean"), T("dnf.g_clean_sub"))
    group.add(window.cmd_row("dnf.clean-all", icon="edit-clear-all-symbolic", confirm=True))
    group.add(window.cmd_row("dnf.makecache", icon="view-refresh-symbolic"))
    page.add(group)
    return page


CATEGORIES: tuple[tuple[str, str, str, object], ...] = (
    ("software-update-available-symbolic", "dnf.g_updates", "dnf.g_updates_sub", _updates),
    ("list-add-symbolic", "dnf.g_install", "dnf.g_install_sub", _install),
    ("user-trash-symbolic", "dnf.g_remove", "dnf.g_remove_sub", _remove),
    ("system-search-symbolic", "dnf.g_search", "dnf.g_search_sub", _search),
    ("document-open-recent-symbolic", "dnf.g_history", "dnf.g_history_sub", _history),
    ("edit-clear-all-symbolic", "dnf.g_clean", "dnf.g_clean_sub", _clean),
)


def build(window) -> Adw.NavigationPage:
    cards = []
    for icon, title_key, sub_key, builder in CATEGORIES:
        def open_page(builder=builder, title_key=title_key, sub_key=sub_key) -> None:
            window.nav.push(common.subpage(window, T(title_key), T("section.dnf"), builder(window)))

        cards.append((icon, T(title_key), T(sub_key), open_page))
    notices = [] if has_tool("dnf") else [missing_notice("dnf", "DNF")]
    return common.hub_page(window, T("section.dnf"), T("dnf.subtitle"), T("hub.intro"), cards, notices)
