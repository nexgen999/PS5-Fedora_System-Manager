"""Journal des versions : lecture du fichier CHANGELOG.md du projet."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import i18n, paths  # noqa: E402
from ..changelog import date_label, parse  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    try:
        releases = parse(paths.changelog_file(i18n.LANG == "en").read_text(encoding="utf-8"))
    except OSError:
        releases = []

    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    body.set_margin_top(18)
    body.set_margin_bottom(24)
    body.set_margin_start(18)
    body.set_margin_end(18)

    if not releases:
        body.append(common.group(T("changelog.empty"), T("changelog.empty_sub")))
    for release in releases:
        body.append(_release_card(release, release["version"] == paths.APP_VERSION))

    scroller = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    scroller.set_child(common.clamp(body, 780))
    return common.page(window, T("changelog.title"), scroller, T("changelog.subtitle"))


def _release_card(release: dict, current: bool) -> Gtk.Widget:
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    card.add_css_class("card")
    card.add_css_class("sysm-release-card")
    card.set_hexpand(True)

    head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    version = Gtk.Label(label=T("changelog.release", version=release["version"]), xalign=0, hexpand=True)
    version.add_css_class("sysm-release")
    head.append(version)
    if current:
        head.append(common.pill(T("changelog.current"), "installed"))
    card.append(head)

    if release["date"]:
        date = Gtk.Label(label=T("changelog.released", date=date_label(release["date"])), xalign=0)
        date.add_css_class("caption")
        date.add_css_class("dim-label")
        card.append(date)

    for section, items in release["sections"]:
        if section:
            title = Gtk.Label(label=section, xalign=0, margin_top=6)
            title.add_css_class("heading")
            card.append(title)
        for item in items:
            label = Gtk.Label(label=f"•  {item}", xalign=0, wrap=True, selectable=True)
            card.append(label)
    return card
