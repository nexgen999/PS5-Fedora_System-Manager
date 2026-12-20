"""Page Flatpak : menu de catégories, chaque carte ouvre un sous-menu simple."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import catalog, i18n, packages  # noqa: E402
from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402
from .dnf import missing_notice  # noqa: E402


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


def _updates(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("flatpak.g_updates"), T("flatpak.g_updates_sub"))
    group.add(window.cmd_row("flatpak.update-all", icon="folder-download-symbolic", suggested=True, button=T("action.update_all")))
    group.add(window.arg_row("flatpak.update-app", placeholder=T("ph.app_id"), icon="software-update-available-symbolic"))
    page.add(group)
    return page


def _install(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("flatpak.g_install"), T("flatpak.g_install_sub"))
    group.add(_install_row(window))
    group.add(window.file_row("flatpak.install-file", param="path", patterns=["*.flatpak", "*.flatpakref"], icon="document-open-symbolic"))
    group.add(window.cmd_row("repo.flatpak-add-flathub", icon="network-server-symbolic", refresh=False))
    page.add(group)
    return page


def _remove(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("flatpak.g_remove"), T("flatpak.g_remove_sub"))
    group.add(
        window.arg_row(
            "flatpak.uninstall",
            placeholder=T("ph.app_id"),
            icon="user-trash-symbolic",
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    group.add(
        window.arg_row(
            "flatpak.uninstall-data",
            placeholder=T("ph.app_id"),
            destructive=True,
            confirm=True,
            button=T("action.uninstall"),
        )
    )
    group.add(window.cmd_row("flatpak.uninstall-unused", icon="edit-clear-all-symbolic", confirm=True))
    group.add(window.cmd_row("flatpak.uninstall-all", icon="edit-clear-all-symbolic", destructive=True, confirm=True))
    page.add(group)
    return page


def _listing(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("flatpak.g_list"), T("flatpak.g_list_sub"))
    group.add(window.cmd_row("flatpak.list-apps", icon="view-list-symbolic"))
    group.add(window.cmd_row("flatpak.list-all", icon="view-list-symbolic"))
    group.add(window.arg_row("flatpak.info", placeholder=T("ph.app_id"), icon="dialog-information-symbolic"))
    group.add(window.arg_row("flatpak.info-permissions", placeholder=T("ph.app_id"), icon="security-high-symbolic"))
    group.add(
        window.arg_row(
            "flatpak.run",
            placeholder=T("ph.app_id"),
            icon="media-playback-start-symbolic",
            suggested=True,
            button=T("action.launch"),
        )
    )
    group.add(window.arg_row("flatpak.kill", placeholder=T("ph.app_id"), icon="process-stop-symbolic"))
    page.add(group)
    return page


def _search(window) -> Adw.PreferencesPage:
    """Recherche visuelle sur Flathub : liste + bouton Installer."""
    page = common.preferences_page()
    top = common.group(T("flatpak.g_search"), T("search.prompt"))
    entry = Gtk.SearchEntry(placeholder_text=T("search.term_placeholder"), hexpand=True)
    button = common.text_button(T("action.search"), lambda *_: run_search(), suggested=True, icon="system-search-symbolic")
    line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    line.append(entry)
    line.append(button)
    holder_row = Adw.PreferencesRow()
    holder_row.set_activatable(False)
    holder_row.set_child(line)
    top.add(holder_row)
    page.add(top)

    results_group = common.group(None)
    page.add(results_group)

    def show(pkgs: list, term: str) -> None:
        for row in list(getattr(results_group, "_sysm_rows", [])):
            results_group.remove(row)
        results_group._sysm_rows = []  # type: ignore[attr-defined]
        if not pkgs:
            row = common.row(T("search.none", term=term), "", "system-search-symbolic")
            results_group.add(row)
            results_group._sysm_rows.append(row)  # type: ignore[attr-defined]
            results_group.set_title(T("search.none", term=term))
            results_group.set_description(None)
            return
        results_group.set_title(T("search.results", count=len(pkgs), term=term))
        results_group.set_description(None)
        for pkg in pkgs[:200]:
            row = Adw.ActionRow()
            row.set_use_markup(False)
            row.set_title(pkg.name)
            row.set_subtitle(pkg.summary or pkg.ident)
            row.add_prefix(common.app_icon(pkg.icon or pkg.ident, pkg.name, 40))
            if pkg.installed:
                row.add_suffix(common.pill(T("search.installed_pill"), "installed"))
            else:
                row.add_suffix(
                    common.text_button(
                        T("action.install"),
                        lambda target=pkg: window.run_cmd(
                            "flatpak.install",
                            fixed={"args": target.ident, "remote": target.remote or "flathub"},
                        ),
                        suggested=True,
                    )
                )
            results_group.add(row)
            results_group._sysm_rows.append(row)  # type: ignore[attr-defined]

    def run_search(*_args) -> None:
        term = entry.get_text().strip()
        if not term:
            entry.grab_focus()
            return
        holder: dict[str, list] = {"pkgs": []}

        def worker(runner, journal, report):
            holder["pkgs"] = packages.search_flatpak(runner, term)
            return True, ""

        def done(ok: bool, _message: str) -> None:
            if ok and entry.get_text().strip() == term:
                show(holder["pkgs"], term)

        window.run_job(T("apps.searching_job", term=term), worker, on_done=done)

    entry.connect("activate", run_search)
    return page


def _maintenance(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("flatpak.g_maintenance"), T("flatpak.g_maintenance_sub"))
    group.add(window.cmd_row("flatpak.repair-user", icon="emblem-system-symbolic"))
    group.add(window.cmd_row("flatpak.repair-system", icon="emblem-system-symbolic", confirm=True))
    group.add(window.cmd_row("flatpak.update-appstream", icon="view-refresh-symbolic"))
    group.add(window.cmd_row("flatpak.history", icon="document-open-recent-symbolic"))
    page.add(group)
    return page




def _installed(window) -> Adw.PreferencesPage:
    """Liste visuelle des applications Flatpak installées : lancer ou désinstaller."""
    page = common.preferences_page()
    installed = packages.flatpak_installed(window.runner)
    group = common.group(T("flatpak.g_installed"), T("list.count", count=len(installed)))
    page.add(group)
    if not installed:
        group.add(common.row(T("list.empty"), "", "application-x-addon-symbolic"))
        return page

    rows: list[tuple[Adw.ActionRow, str]] = []
    ordered = sorted(installed.items(), key=lambda item: (item[1].get("name") or item[0]).lower())

    def fill(term: str) -> None:
        for row, _hay in rows:
            group.remove(row)
        rows.clear()
        shown = 0
        for app_id, meta in ordered:
            name = meta.get("name") or app_id
            hay = f"{name} {app_id}".lower()
            if term and term not in hay:
                continue
            shown += 1
            subtitle = " · ".join(part for part in (meta.get("version", ""), meta.get("origin", "")) if part)
            row = Adw.ActionRow()
            row.set_use_markup(False)
            row.set_title(name)
            row.set_subtitle(subtitle or app_id)
            row.set_activatable(True)
            row.add_prefix(common.app_icon(app_id, name, 40))
            row.add_suffix(
                common.suffix_button(
                    "media-playback-start-symbolic",
                    T("action.launch"),
                    lambda target=app_id: window.run_cmd("flatpak.run", fixed={"args": target}),
                )
            )
            row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic",
                    T("action.uninstall"),
                    lambda target=app_id: window.run_cmd(
                        "flatpak.uninstall", fixed={"args": target}, confirm=True, refresh=True
                    ),
                )
            )
            group.add(row)
            rows.append((row, hay))
        if shown == 0:
            empty = common.row(T("search.none", term=term), "", "system-search-symbolic")
            group.add(empty)
            rows.append((empty, ""))

    common.search_header(group, fill)
    fill("")
    return page


CATEGORIES: tuple[tuple[str, str, str, object], ...] = (
    ("software-update-available-symbolic", "flatpak.g_updates", "flatpak.g_updates_sub", _updates),
    ("list-add-symbolic", "flatpak.g_install", "flatpak.g_install_sub", _install),
    ("user-trash-symbolic", "flatpak.g_remove", "flatpak.g_remove_sub", _remove),
    ("view-list-symbolic", "flatpak.g_list", "flatpak.g_list_sub", _listing),
    ("system-search-symbolic", "flatpak.g_search", "flatpak.g_search_sub", _search),
    ("emblem-system-symbolic", "flatpak.g_maintenance", "flatpak.g_maintenance_sub", _maintenance),
    ("view-grid-symbolic", "flatpak.g_installed", "flatpak.g_installed_sub", _installed),
)


def build(window) -> Adw.NavigationPage:
    cards = []
    for icon, title_key, sub_key, builder in CATEGORIES:
        def open_page(builder=builder, title_key=title_key, sub_key=sub_key) -> None:
            window.push_subpage(T(title_key), T("section.flatpak"), builder)

        cards.append((icon, T(title_key), T(sub_key), open_page))
    notices = [] if has_tool("flatpak") else [missing_notice(window, "flatpak", "Flatpak")]
    return common.hub_page(window, T("section.flatpak"), T("flatpak.subtitle"), T("hub.intro"), cards, notices)
