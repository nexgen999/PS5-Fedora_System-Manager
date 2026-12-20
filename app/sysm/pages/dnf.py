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

from .. import packages  # noqa: E402
from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402


def missing_notice(window, tool: str, what: str) -> Gtk.Widget:
    box = common.notice(
        "dialog-warning-symbolic",
        T("error.tool_missing_title") + " — " + T("error.tool_missing_body", tool=tool, what=what),
    )
    try:
        button = common.text_button(
            T("tool.why"),
            lambda: window.alert(T("tool.missing_help_title", tool=tool), T("tool.missing_help_body", tool=tool)),
            icon="dialog-information-symbolic",
        )
        button.set_valign(Gtk.Align.CENTER)
        button.set_margin_end(10)
        box.append(button)
    except Exception:  # noqa: BLE001 - notice simple si le bouton ne peut pas etre ajoute
        pass
    return box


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
    group.add(window.cmd_row("dnf.distro-sync", icon="emblem-synchronizing-symbolic", confirm=True))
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




MAX_ROWS = 400


def _search_header(group: Adw.PreferencesGroup, on_change) -> Gtk.SearchEntry:
    entry = Gtk.SearchEntry(placeholder_text=T("list.filter_placeholder"), max_width_chars=26)
    entry.connect("search-changed", lambda *_: on_change(entry.get_text().strip().lower()))
    try:
        group.set_header_suffix(entry)
    except AttributeError:  # libadwaita < 1.4
        pass
    return entry


def _installed(window) -> Adw.PreferencesPage:
    """Liste visuelle des paquets RPM installés, avec bouton Désinstaller."""
    page = common.preferences_page()
    pkgs = packages.installed_dnf_pkgs(window.runner)
    group = common.group(T("dnf.g_installed"), T("list.count", count=len(pkgs)))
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
            hay = f"{pkg.name} {pkg.summary}".lower()
            if term and term not in hay:
                continue
            if shown >= MAX_ROWS:
                break
            shown += 1
            subtitle = " · ".join(part for part in (pkg.version, pkg.summary) if part)
            protected = packages.is_protected_rpm(pkg.ident) or packages.is_protected_rpm(pkg.name)
            row = common.row(
                pkg.name, subtitle,
                "changes-prevent-symbolic" if protected else "package-x-generic-symbolic",
            )
            if protected:
                row.set_tooltip_text(T("detail.protected_sub", name=pkg.ident or pkg.name))
                row.add_suffix(common.pill(T("detail.protected_pill"), "muted"))
            else:
                row.add_suffix(
                    common.suffix_button(
                        "user-trash-symbolic",
                        T("action.uninstall"),
                        lambda target=pkg: window.run_cmd(
                            "dnf.remove", fixed={"args": target.ident}, confirm=True, refresh=True
                        ),
                    )
                )
            group.add(row)
            rows.append((row, hay))

    _search_header(group, fill)
    fill("")
    return page


def _groups(window) -> Adw.PreferencesPage:
    """Groupes DNF lisibles : nom, pastille Installé / Non installé, filtre et tri alphabetique."""
    page = common.preferences_page()
    groups = packages.dnf_groups(window.runner)
    installed_count = sum(1 for _name, installed in groups if installed)
    available_count = len(groups) - installed_count
    description = T("list.count", count=len(groups))
    if groups:
        description = T("groups.count_sub", installed=installed_count, available=available_count)
    group = common.group(T("dnf.g_groups"), description)
    page.add(group)

    if not groups:
        group.add(common.empty_state("view-list-symbolic", T("list.empty"), T("groups.empty_sub")))
        return page

    rows: list[tuple[Adw.ActionRow, str]] = []

    def fill(term: str) -> None:
        for row, _hay in rows:
            group.remove(row)
        rows.clear()
        shown = 0
        for name, installed in groups:
            hay = name.lower()
            if term and term not in hay:
                continue
            shown += 1
            row = Adw.ActionRow()
            row.set_use_markup(False)
            row.set_title(name)
            prefix = Gtk.Image.new_from_icon_name("emblem-ok-symbolic" if installed else "package-x-generic-symbolic")
            prefix.set_valign(Gtk.Align.CENTER)
            if installed:
                prefix.add_css_class("success")
                prefix.add_css_class("sysm-group-installed")
            row.add_prefix(prefix)
            row.add_suffix(common.pill(T("state.installed") if installed else T("state.not_installed"), "installed" if installed else "muted"))
            if installed:
                row.add_suffix(
                    common.suffix_button(
                        "user-trash-symbolic",
                        T("action.uninstall"),
                        lambda target=name: window.run_cmd(
                            "dnf.group-remove", fixed={"args": target}, confirm=True, refresh=True
                        ),
                    )
                )
            else:
                row.add_suffix(
                    common.text_button(
                        T("action.install"),
                        lambda target=name: window.run_cmd("dnf.group-install", fixed={"args": target}, refresh=True),
                        suggested=True,
                    )
                )
            group.add(row)
            rows.append((row, hay))
        if shown == 0:
            empty = common.row(T("search.none", term=term), "", "system-search-symbolic")
            group.add(empty)
            rows.append((empty, ""))

    _search_header(group, fill)
    fill("")
    return page


def _available(window) -> Adw.PreferencesPage:
    """Recherche visuelle dans les paquets disponibles (dnf list --available)."""
    page = common.preferences_page()
    top = common.group(T("dnf.g_available"), T("search.prompt"))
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
            subtitle = " · ".join(part for part in (pkg.version, pkg.remote) if part)
            row = common.row(pkg.name, subtitle, "system-software-install-symbolic")
            row.add_suffix(
                common.text_button(
                    T("action.install"),
                    lambda target=pkg: window.run_cmd("dnf.install", fixed={"args": target.ident}),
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
            holder["pkgs"] = packages.available_dnf(runner, term)
            return True, ""

        def done(ok: bool, _message: str) -> None:
            if ok and entry.get_text().strip() == term:
                show(holder["pkgs"], term)

        window.run_job(T("apps.searching_job", term=term), worker, on_done=done)

    entry.connect("activate", run_search)
    entry.connect("search-changed", lambda *_: None)
    return page


CATEGORIES: tuple[tuple[str, str, str, object], ...] = (
    ("software-update-available-symbolic", "dnf.g_updates", "dnf.g_updates_sub", _updates),
    ("list-add-symbolic", "dnf.g_install", "dnf.g_install_sub", _install),
    ("user-trash-symbolic", "dnf.g_remove", "dnf.g_remove_sub", _remove),
    ("system-search-symbolic", "dnf.g_search", "dnf.g_search_sub", _search),
    ("document-open-recent-symbolic", "dnf.g_history", "dnf.g_history_sub", _history),
    ("edit-clear-all-symbolic", "dnf.g_clean", "dnf.g_clean_sub", _clean),
    ("package-x-generic-symbolic", "dnf.g_installed", "dnf.g_installed_sub", _installed),
    ("view-list-symbolic", "dnf.g_groups", "dnf.g_groups_sub", _groups),
    ("dialog-information-symbolic", "dnf.g_available", "dnf.g_available_sub", _available),
)


def build(window) -> Adw.NavigationPage:
    cards = []
    for icon, title_key, sub_key, builder in CATEGORIES:
        def open_page(builder=builder, title_key=title_key, sub_key=sub_key) -> None:
            window.push_subpage(T(title_key), T("section.dnf"), builder)

        cards.append((icon, T(title_key), T(sub_key), open_page))
    notices = [] if has_tool("dnf") else [missing_notice(window, "dnf", "DNF")]
    return common.hub_page(window, T("section.dnf"), T("dnf.subtitle"), T("hub.intro"), cards, notices)
