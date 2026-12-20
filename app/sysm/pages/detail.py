"""Fiche d'une application (tuile) : état, actions et détails."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk, Pango  # noqa: E402

from .. import packages  # noqa: E402
from ..i18n import T  # noqa: E402
from ..packages import Pkg  # noqa: E402
from . import common  # noqa: E402


def _action_rows(window, pkg: Pkg) -> list[Adw.ActionRow]:
    """Lignes d'action adaptées à la source du paquet."""
    inst = pkg.ident or pkg.name
    rows: list[Adw.ActionRow] = []
    if pkg.source == "dnf":
        rows.append(
            window.cmd_row(
                "dnf.install", fixed={"args": inst}, icon="list-add-symbolic", suggested=True,
                button=T("action.install"), refresh=True,
            )
        )
        rows.append(window.cmd_row("dnf.upgrade-pkg", fixed={"args": inst}, icon="software-update-available-symbolic"))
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
        rows.append(
            window.cmd_row(
                "flatpak.install", fixed={"args": inst, "remote": remote}, icon="list-add-symbolic",
                suggested=True, button=T("action.install"), refresh=True,
            )
        )
        rows.append(window.cmd_row("flatpak.update-app", fixed={"args": inst}, icon="software-update-available-symbolic"))
        rows.append(window.cmd_row("flatpak.run", fixed={"args": inst}, icon="media-playback-start-symbolic", button=T("action.launch")))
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


def build(window, pkg: Pkg) -> Adw.NavigationPage:
    body = common.column(16)

    # ------------------------------------------------------------------- en-tête
    head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16, margin_top=18)
    head.append(common.app_icon(pkg.icon or pkg.ident, pkg.name, 64))
    titles = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True)
    name = Gtk.Label(label=pkg.name, xalign=0, wrap=True, selectable=True)
    name.add_css_class("title-2")
    name.set_ellipsize(Pango.EllipsizeMode.END)
    titles.append(name)
    if pkg.summary:
        summary = Gtk.Label(label=pkg.summary, xalign=0, wrap=True)
        summary.add_css_class("dim-label")
        titles.append(summary)
    head.append(titles)
    common.add(body, head, margin=18)

    chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_start=18, margin_end=18)
    chips.append(common.pill(common.source_label(pkg.source)))
    state_pill = common.pill(T("state.not_installed"), "muted")
    chips.append(state_pill)
    chips.append(Gtk.Box(hexpand=True))
    common.add(body, chips, margin=0)

    # ------------------------------------------------------------------- actions
    actions = common.group(T("detail.actions"), T("detail.actions_sub"))
    for row in _action_rows(window, pkg):
        actions.add(row)
    common.add(body, actions)

    # ------------------------------------------------------------------- détails
    details = common.group(T("detail.details"))
    details.add(common.row(T("detail.source"), common.source_label(pkg.source), "system-software-install-symbolic"))
    details.add(common.row(T("detail.identifier"), pkg.ident or pkg.name, "text-x-generic-symbolic"))
    remote_row = common.row(T("detail.remote"), pkg.remote or "flathub", "network-server-symbolic")
    if pkg.source != "flatpak":
        remote_row.set_visible(False)
    details.add(remote_row)
    version_row = common.row(T("detail.version"), pkg.version or "—", "dialog-information-symbolic")
    details.add(version_row)
    state_row = common.row(T("detail.state"), "", "emblem-ok-symbolic")
    details.add(state_row)
    common.add(body, details)

    hint = Gtk.Label(label=T("detail.terminal_hint"), wrap=True, xalign=0)
    hint.add_css_class("caption")
    hint.add_css_class("dim-label")
    hint.set_margin_start(22)
    hint.set_margin_end(22)
    hint.set_margin_bottom(24)
    body.append(hint)

    installed = packages.is_installed(window.runner, pkg)

    def set_state(is_installed: bool) -> None:
        state_pill.set_label(T("state.installed") if is_installed else T("state.not_installed"))
        for css in ("installed", "muted"):
            state_pill.remove_css_class(css)
        state_pill.add_css_class("installed" if is_installed else "muted")
        state_row.set_subtitle(T("state.installed") if is_installed else T("state.not_installed"))

    set_state(installed)

    def refresh() -> None:
        set_state(packages.is_installed(window.runner, pkg))

    return common.page(window, pkg.name, common.scroller(body), common.source_label(pkg.source), refresh=refresh)
