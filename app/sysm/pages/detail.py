"""Fiche d'une application (tuile) : bandeau, gestion et informations."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk  # noqa: E402

from .. import packages  # noqa: E402
from ..i18n import T  # noqa: E402
from ..packages import Pkg  # noqa: E402
from . import common  # noqa: E402

UNKNOWN_VERSION = "—"


def _hero(pkg: Pkg, version: str, installed: bool) -> tuple[Gtk.Widget, Gtk.Label, Gtk.Label]:
    """Grand bandeau : icône, nom, résumé et pastilles (source, état, version)."""
    card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
    card.add_css_class("sysm-hero-card")

    holder = Gtk.Box(valign=Gtk.Align.CENTER)
    holder.add_css_class("sysm-hero-icon")
    holder.append(common.app_icon(pkg.icon or pkg.ident, pkg.name, 72))
    card.append(holder)

    texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True, valign=Gtk.Align.CENTER)
    title = Gtk.Label(label=pkg.name, xalign=0, wrap=True)
    title.add_css_class("sysm-hero-title")
    texts.append(title)
    if pkg.summary:
        summary = Gtk.Label(label=pkg.summary, xalign=0, wrap=True, max_width_chars=70)
        summary.add_css_class("dim-label")
        texts.append(summary)

    chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=4)
    source_pill = common.pill(common.source_label(pkg.source), "sysm-hero-pill")
    chips.append(source_pill)
    state_pill = common.pill("", "sysm-hero-pill")
    chips.append(state_pill)
    version_pill = common.pill("", "sysm-hero-pill")
    chips.append(version_pill)
    texts.append(chips)
    card.append(texts)

    def update(is_installed: bool, current_version: str) -> None:
        state_pill.set_label(T("state.installed") if is_installed else T("state.not_installed"))
        for css in ("ok", "muted"):
            state_pill.remove_css_class(css)
        state_pill.add_css_class("ok" if is_installed else "muted")
        version_pill.set_label(T("detail.version_value", version=current_version or UNKNOWN_VERSION))
        version_pill.set_visible(bool(current_version))

    update(installed, version)
    return card, state_pill, version_pill


def _launch_desktop(window, desktop_id: str) -> None:
    """Lance une application du menu via son fichier .desktop (sans terminal)."""
    try:
        info = Gio.DesktopAppInfo.new(f"{desktop_id}.desktop")
        if info is None:
            raise OSError(desktop_id)
        info.launch([], None)
        window.journal.emit(f"$ gtk-launch {desktop_id}", "cmd")
    except Exception as exc:  # noqa: BLE001 - application introuvable ou lancement refuse
        window.toast(T("error.launch_failed", error=str(exc)))


def _launch_row(window, pkg: Pkg) -> Adw.ActionRow:
    row = common.row(
        T("detail.launch_app"),
        f"$ gtk-launch {pkg.desktop}",
        "media-playback-start-symbolic",
    )
    row.add_suffix(
        common.text_button(T("action.launch"), lambda: _launch_desktop(window, pkg.desktop), suggested=True)
    )
    return row


def _protected_row(package: str) -> Adw.ActionRow:
    """Ligne affichée à la place de Désinstaller pour un paquet vital de Fedora."""
    row = common.row(
        T("detail.protected_title"),
        T("detail.protected_sub", name=package),
        "changes-prevent-symbolic",
    )
    row.add_suffix(common.pill(T("detail.protected_pill"), "muted"))
    return row


def _action_rows(window, pkg: Pkg, installed: bool) -> list[Adw.ActionRow]:
    """Lignes d'action adaptées à la source du paquet et à son état."""
    inst = pkg.ident or pkg.name
    rows: list[Adw.ActionRow] = []
    if pkg.source in ("rpm", "dnf"):
        package = packages.owner_rpm(window.runner, pkg) if pkg.source == "rpm" else inst
        target = package or inst
        if pkg.source == "rpm":
            if pkg.desktop:
                rows.append(_launch_row(window, pkg))
            if installed:
                rows.append(
                    window.cmd_row(
                        "dnf.upgrade-pkg", fixed={"args": target}, icon="software-update-available-symbolic",
                        button=T("action.update"),
                    )
                )
                if packages.is_protected_rpm(target):
                    rows.append(_protected_row(target))
                else:
                    rows.append(
                        window.cmd_row(
                            "dnf.remove", fixed={"args": target}, icon="user-trash-symbolic", destructive=True,
                            confirm=True, button=T("action.uninstall"), refresh=True,
                        )
                    )
            rows.append(window.cmd_row("dnf.info", fixed={"args": target}, icon="dialog-information-symbolic"))
            rows.append(window.cmd_row("dnf.repoquery-files", fixed={"args": target}, icon="text-x-generic-symbolic"))
            return rows
    if pkg.source == "dnf":
        if not installed:
            rows.append(
                window.cmd_row(
                    "dnf.install", fixed={"args": inst}, icon="list-add-symbolic", suggested=True,
                    button=T("action.install"), refresh=True,
                )
            )
        if installed:
            rows.append(window.cmd_row("dnf.upgrade-pkg", fixed={"args": inst}, icon="software-update-available-symbolic"))
            if packages.is_protected_rpm(inst) or packages.is_protected_rpm(pkg.name):
                rows.append(_protected_row(inst))
            else:
                rows.append(
                    window.cmd_row(
                        "dnf.remove", fixed={"args": inst}, icon="user-trash-symbolic", destructive=True,
                        confirm=True, button=T("action.uninstall"), refresh=True,
                    )
                )
        rows.append(window.cmd_row("dnf.info", fixed={"args": inst}, icon="dialog-information-symbolic"))
        rows.append(window.cmd_row("dnf.repoquery-files", fixed={"args": inst}, icon="text-x-generic-symbolic"))
    elif pkg.source == "flatpak":
        remote = pkg.remote or "flathub"
        if installed:
            rows.append(
                window.cmd_row(
                    "flatpak.run", fixed={"args": inst}, icon="media-playback-start-symbolic",
                    button=T("action.launch"), suggested=True,
                )
            )
            rows.append(window.cmd_row("flatpak.update-app", fixed={"args": inst}, icon="software-update-available-symbolic"))
        else:
            rows.append(
                window.cmd_row(
                    "flatpak.install", fixed={"args": inst, "remote": remote}, icon="list-add-symbolic",
                    suggested=True, button=T("action.install"), refresh=True,
                )
            )
            rows.append(window.cmd_row("flatpak.update-app", fixed={"args": inst}, icon="software-update-available-symbolic"))
        rows.append(
            window.cmd_row(
                "flatpak.uninstall", fixed={"args": inst}, icon="user-trash-symbolic", destructive=True,
                confirm=True, button=T("action.uninstall"), refresh=True,
            )
        )
        rows.append(
            window.cmd_row(
                "flatpak.uninstall-data", fixed={"args": inst}, destructive=True, confirm=True,
                button=T("action.uninstall"), refresh=True,
                icon="edit-clear-all-symbolic",
            )
        )
        rows.append(window.cmd_row("flatpak.info", fixed={"args": inst}, icon="dialog-information-symbolic"))
        rows.append(window.cmd_row("flatpak.info-permissions", fixed={"args": inst}, icon="security-high-symbolic"))
    elif pkg.source == "pacman":
        if not installed:
            rows.append(
                window.cmd_row(
                    "pacman.install", fixed={"args": inst}, icon="list-add-symbolic", suggested=True,
                    button=T("action.install"), refresh=True,
                )
            )
        rows.append(
            window.cmd_row(
                "pacman.remove-deps", fixed={"args": inst}, icon="user-trash-symbolic", destructive=True,
                confirm=True, button=T("action.uninstall"), refresh=True,
            )
        )
        rows.append(window.cmd_row("pacman.info", fixed={"args": inst}, icon="dialog-information-symbolic"))
        rows.append(window.cmd_row("pacman.files", fixed={"args": inst}, icon="text-x-generic-symbolic"))
    return rows


def _info_rows(pkg: Pkg, version: str, installed: bool) -> list[Adw.ActionRow]:
    """Lignes de la section Informations : source, identifiant, dépôt, version, état."""
    rows: list[Adw.ActionRow] = []
    rows.append(common.row(T("detail.source"), common.source_label(pkg.source), "system-software-install-symbolic"))
    rows.append(common.row(T("detail.identifier"), pkg.ident or pkg.name, "text-x-generic-symbolic"))
    if pkg.source == "flatpak":
        rows.append(common.row(T("detail.remote"), pkg.remote or "flathub", "network-server-symbolic"))
    rows.append(common.row(T("detail.version"), version or UNKNOWN_VERSION, "dialog-information-symbolic"))
    rows.append(
        common.row(
            T("detail.state"),
            T("state.installed") if installed else T("state.not_installed"),
            "emblem-ok-symbolic" if installed else "package-x-generic-symbolic",
        )
    )
    return rows


def _hint() -> Gtk.Label:
    hint = Gtk.Label(label=T("detail.terminal_hint"), wrap=True, xalign=0)
    hint.add_css_class("caption")
    hint.add_css_class("dim-label")
    hint.set_margin_start(6)
    hint.set_margin_end(6)
    hint.set_margin_top(4)
    return hint


def _info_content(window, pkg: Pkg):
    """Contenu de la sous-page Informations (reconstruit par Actualiser)."""
    installed = packages.is_installed(window.runner, pkg)
    version = packages.installed_version(window.runner, pkg) if installed else pkg.version
    box = common.preferences_page()

    hero, _state, _version = _hero(pkg, version if installed else (pkg.version or ""), installed)
    box.add(hero)

    group = common.group(T("detail.info_sub"), T("detail.info_section_sub"))
    if pkg.summary:
        group.add(common.row(T("detail.summary"), pkg.summary, "text-x-generic-symbolic"))
    for row in _info_rows(pkg, version, installed):
        group.add(row)
    box.add(group)
    box.add(_hint())

    return box


def build_info(window, pkg: Pkg) -> Adw.NavigationPage:
    """Sous-page Informations, ouverte par le bouton information du bandeau."""
    return common.subpage(
        window, T("detail.info_title"), pkg.name, _info_content(window, pkg),
        builder=lambda w: _info_content(w, pkg),
    )


def build(window, pkg: Pkg) -> Adw.NavigationPage:
    installed = packages.is_installed(window.runner, pkg)
    version = packages.installed_version(window.runner, pkg) if installed else pkg.version
    body = common.column(16)

    # ------------------------------------------------------------------- bandeau
    hero, _state, _version = _hero(pkg, version, installed)
    common.add(body, hero, margin=6)

    # ------------------------------------------------------------------- gestion
    manage = common.group(T("detail.manage"), T("detail.manage_sub"))
    for row in _action_rows(window, pkg, installed):
        manage.add(row)
    common.add(body, manage)

    body.append(_hint())

    holder: dict[str, Adw.NavigationPage] = {}

    def rebuild() -> None:
        current = holder.get("page")
        if current is not None and window.nav.get_visible_page() is current:
            window.nav.replace([build(window, pkg)])

    info_button = Gtk.Button(
        icon_name="dialog-information-symbolic",
        tooltip_text=T("detail.info_button"),
        valign=Gtk.Align.CENTER,
    )
    info_button.connect("clicked", lambda *_: window.nav.push(build_info(window, pkg)))

    nav_page = common.page(
        window,
        pkg.name,
        common.scroller(body),
        common.source_label(pkg.source),
        end_widgets=[info_button],
        refresh=rebuild,
    )
    holder["page"] = nav_page
    return nav_page
