"""Page Flatpak : mises à jour, installation, désinstallation, infos, entretien."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import catalog, i18n  # noqa: E402
from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402
from .dnf import missing_group  # noqa: E402


def _install_row(window) -> Adw.ActionRow:
    """Ligne d'installation : dépôt (flathub par défaut) + identifiant de l'app."""
    remote_entry = Gtk.Entry(
        text="flathub", placeholder_text=T("ph.remote"), valign=Gtk.Align.CENTER,
        width_chars=8, max_width_chars=10,
    )
    app_entry = Gtk.Entry(
        placeholder_text=T("ph.app_id"), valign=Gtk.Align.CENTER,
        width_chars=20, max_width_chars=24,
    )
    row = Adw.ActionRow()
    row.set_use_markup(False)
    row.set_title(catalog.title("flatpak.install", i18n.LANG))
    row.set_subtitle(
        "$ " + catalog.preview("flatpak.install", remote="<" + T("ph.remote") + ">", args="<" + T("ph.app_id") + ">")
    )
    row.add_prefix(Gtk.Image.new_from_icon_name("list-add-symbolic"))
    row.add_suffix(remote_entry)
    row.add_suffix(app_entry)

    def clicked(*_args) -> None:
        remote = remote_entry.get_text().strip() or "flathub"
        app_id = app_entry.get_text().strip()
        if not app_id:
            window.toast(T("error.input_required"))
            app_entry.grab_focus()
            return
        window.run_cmd("flatpak.install", remote=remote, args=app_id, refresh=False)

    button = common.text_button(T("action.install"), clicked, suggested=True)
    button.set_sensitive(has_tool("flatpak"))
    app_entry.connect("activate", clicked)
    row.add_suffix(button)
    return row


def build(window) -> Adw.NavigationPage:
    page = common.preferences_page()
    if not has_tool("flatpak"):
        page.add(missing_group("flatpak", "Flatpak"))

    # ------------------------------------------------------------ mises à jour
    updates = common.group(T("flatpak.g_updates"), T("flatpak.g_updates_sub"))
    updates.add(window.cmd_row("flatpak.update-all", icon="folder-download-symbolic", suggested=True, button=T("action.update_all")))
    updates.add(window.arg_row("flatpak.update-app", placeholder=T("ph.app_id"), icon="software-update-available-symbolic"))
    page.add(updates)

    # ---------------------------------------------------------------- installer
    install = common.group(T("flatpak.g_install"), T("flatpak.g_install_sub"))
    install.add(_install_row(window))
    install.add(window.file_row("flatpak.install-file", param="path", patterns=["*.flatpak", "*.flatpakref"], icon="document-open-symbolic"))
    install.add(window.cmd_row("repo.flatpak-add-flathub", icon="network-server-symbolic", refresh=False))
    page.add(install)

    # ------------------------------------------------------------- désinstaller
    remove = common.group(T("flatpak.g_remove"), T("flatpak.g_remove_sub"))
    remove.add(
        window.arg_row(
            "flatpak.uninstall",
            placeholder=T("ph.app_id"),
            icon="user-trash-symbolic",
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    remove.add(
        window.arg_row(
            "flatpak.uninstall-data",
            placeholder=T("ph.app_id"),
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    remove.add(window.cmd_row("flatpak.uninstall-unused", icon="edit-clear-all-symbolic", confirm=True))
    remove.add(window.cmd_row("flatpak.uninstall-all", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    page.add(remove)

    # ------------------------------------------------------------ lister / infos
    listing = common.group(T("flatpak.g_list"), T("flatpak.g_list_sub"))
    listing.add(window.cmd_row("flatpak.list-apps", icon="view-list-symbolic"))
    listing.add(window.cmd_row("flatpak.list-all", icon="view-list-symbolic"))
    listing.add(window.arg_row("flatpak.info", placeholder=T("ph.app_id"), icon="dialog-information-symbolic"))
    listing.add(window.arg_row("flatpak.info-permissions", placeholder=T("ph.app_id"), icon="security-high-symbolic"))
    listing.add(
        window.arg_row(
            "flatpak.run",
            placeholder=T("ph.app_id"),
            icon="media-playback-start-symbolic",
            suggested=True,
            button=T("action.launch"),
        )
    )
    listing.add(window.arg_row("flatpak.kill", placeholder=T("ph.app_id"), icon="process-stop-symbolic"))
    page.add(listing)

    # ---------------------------------------------------------------- rechercher
    search = common.group(T("flatpak.g_search"), T("flatpak.g_search_sub"))
    search.add(
        window.arg_row(
            "flatpak.search",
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
    page.add(search)

    # ------------------------------------------------------------------ entretien
    maintenance = common.group(T("flatpak.g_maintenance"), T("flatpak.g_maintenance_sub"))
    maintenance.add(window.cmd_row("flatpak.repair-user", icon="emblem-system-symbolic"))
    maintenance.add(window.cmd_row("flatpak.repair-system", icon="emblem-system-symbolic", confirm=True))
    maintenance.add(window.cmd_row("flatpak.update-appstream", icon="view-refresh-symbolic"))
    maintenance.add(window.cmd_row("flatpak.history", icon="document-open-recent-symbolic"))
    page.add(maintenance)

    return common.page(window, T("section.flatpak"), page, T("flatpak.subtitle"))
