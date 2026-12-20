"""Page Pacman (systèmes Arch) : menu de catégories avec sous-menus simples."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import packages  # noqa: E402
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


def _installed(window) -> Adw.PreferencesPage:
    """Liste visuelle des paquets installes, avec filtre et bouton Desinstaller."""
    page = common.preferences_page()
    pkgs = packages.pacman_installed_pkgs(window.runner)
    group = common.group(T("pacman.g_installed"), T("list.count", count=len(pkgs)))
    page.add(group)
    if not pkgs:
        group.add(common.row(T("list.empty"), "", "package-x-generic-symbolic"))
        return page

    rows: list[tuple[Adw.ActionRow, str]] = []

    def fill(term: str) -> None:
        for row, _hay in rows:
            group.remove(row)
        rows.clear()
        shown = 0
        for pkg in pkgs:
            hay = pkg.name.lower()
            if term and term not in hay:
                continue
            if shown >= 400:
                break
            shown += 1
            row = common.row(pkg.name, pkg.version, "package-x-generic-symbolic")
            row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic",
                    T("action.uninstall"),
                    lambda target=pkg: window.run_cmd(
                        "pacman.remove", fixed={"args": target.ident}, confirm=True, refresh=True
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


def _search(window) -> Adw.PreferencesPage:
    """Recherche visuelle : liste des paquets Arch avec bouton Installer."""
    page = common.preferences_page()
    top = common.group(T("pacman.g_search"), T("search.prompt"))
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
            subtitle = " · ".join(part for part in (pkg.version, pkg.summary) if part)
            row = common.row(pkg.name, subtitle, "system-software-install-symbolic")
            if pkg.installed:
                row.add_suffix(common.pill(T("search.installed_pill"), "installed"))
            else:
                row.add_suffix(
                    common.text_button(
                        T("action.install"),
                        lambda target=pkg: window.run_cmd("pacman.install", fixed={"args": target.ident}),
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
            holder["pkgs"] = packages.search_pacman(runner, term)
            return True, ""

        def done(ok: bool, _message: str) -> None:
            if ok and entry.get_text().strip() == term:
                show(holder["pkgs"], term)

        window.run_job(T("apps.searching_job", term=term), worker, on_done=done)

    entry.connect("activate", run_search)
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
    ("package-x-generic-symbolic", "pacman.g_installed", "pacman.g_installed_sub", _installed),
)


def build(window) -> Adw.NavigationPage:
    cards = []
    for icon, title_key, sub_key, builder in CATEGORIES:
        def open_page(builder=builder, title_key=title_key, sub_key=sub_key) -> None:
            window.push_subpage(T(title_key), T("section.pacman"), builder)

        cards.append((icon, T(title_key), T(sub_key), open_page))
    notices = []
    if not has_tool("pacman"):
        notices.append(missing_notice(window, "pacman", "Pacman"))
        notices.append(common.notice("dialog-information-symbolic", T("pacman.fedora_note_title") + " — " + T("pacman.fedora_note")))
    return common.hub_page(window, T("section.pacman"), T("pacman.subtitle"), T("hub.intro"), cards, notices)
