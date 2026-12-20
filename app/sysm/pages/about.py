"""Page « À propos » : version, licence, liens du projet."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import paths  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402


def build(window) -> Adw.NavigationPage:
    box = common.column()

    hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, halign=Gtk.Align.CENTER)
    hero.set_margin_top(24)
    hero.set_margin_bottom(12)
    icon_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
    if icon_file.is_file():
        image = Gtk.Image.new_from_file(str(icon_file))
        image.set_pixel_size(96)
        hero.append(image)
    name = Gtk.Label(label=paths.APP_NAME)
    name.add_css_class("title-1")
    hero.append(name)
    version = Gtk.Label(label=T("about.version", version=paths.APP_VERSION))
    version.add_css_class("dim-label")
    hero.append(version)
    common.add(box, hero)

    links = common.group(T("about.links"))
    links.add(
        common.row(
            T("about.repo"),
            paths.REPO_URL,
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(paths.REPO_URL),
        )
    )
    links.add(
        common.row(
            T("about.changelog"),
            T("about.changelog_sub"),
            "document-open-recent-symbolic",
            activatable=True,
            callback=window.open_changelog,
        )
    )
    common.add(box, links)

    info = common.group(T("about.info"))
    info.add(common.row(T("about.license"), "GPL-3.0-or-later", "text-x-generic-symbolic"))
    info.add(common.row(T("about.tech"), "Python · GTK 4 · Libadwaita", "application-x-executable-symbolic"))
    info.add(
        common.row(
            T("about.tools_title"),
            T("about.tools_sub"),
            "system-software-install-symbolic",
        )
    )
    common.add(box, info)

    credits = common.group(T("about.credits"), T("about.credits_sub"))
    credits.add(common.row(T("about.author"), "nexgen999", "avatar-default-symbolic"))
    common.add(box, credits)

    return common.page(window, T("section.about"), common.scroller(box), T("about.subtitle"))
