"""Composants d'interface partagés par les pages (Libadwaita)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from .. import appicons  # noqa: E402
from ..i18n import T  # noqa: E402

SOURCE_KEYS = {
    "dnf": "source.dnf",
    "rpm": "source.rpm",
    "flatpak": "source.flatpak",
    "pacman": "source.pacman",
    "appimage": "source.appimage",
}


def source_label(source: str) -> str:
    key = SOURCE_KEYS.get(source)
    return T(key) if key else source.capitalize()


# --------------------------------------------------------------------- pages


def page(
    window,
    title: str,
    content: Gtk.Widget,
    subtitle: str = "",
    end_widgets: list[Gtk.Widget] | None = None,
    refresh: Callable | None = None,
    on_refresh: Callable | None = None,
) -> Adw.NavigationPage:
    """Page de navigation avec barre de titre : retour, boutons de fenêtre, terminal."""
    toolbar = Adw.ToolbarView()
    header = Adw.HeaderBar()
    controls = getattr(Gtk, "WindowControls", None)
    if controls is not None:
        header.set_show_start_title_buttons(False)
        header.set_show_end_title_buttons(False)
        header.pack_end(controls(side=Gtk.PackType.END))
    if subtitle:
        header.set_title_widget(Adw.WindowTitle(title=title, subtitle=subtitle))
    else:
        label = Gtk.Label(label=title)
        label.add_css_class("title")
        header.set_title_widget(label)
    if window is not None:
        header.pack_end(window.make_terminal_button())
    header_refresh = on_refresh or refresh
    if header_refresh is not None:
        refresh_button = Gtk.Button(
            icon_name="view-refresh-symbolic", tooltip_text=T("action.refresh"), valign=Gtk.Align.CENTER
        )
        refresh_button.connect("clicked", lambda *_: header_refresh())
        header.pack_end(refresh_button)
    for widget in end_widgets or []:
        header.pack_end(widget)
    toolbar.add_top_bar(header)
    toolbar.set_content(content)
    nav_page = Adw.NavigationPage(child=toolbar, title=title)
    if refresh is not None:
        nav_page.refresh_callback = refresh  # type: ignore[attr-defined]
    return nav_page


class _PrefsBox(Gtk.Box):
    """Conteneur des sous-pages : groupes de reglages dans une largeur commune (900 px)."""

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.set_margin_top(18)
        self.set_margin_bottom(28)
        self.set_margin_start(18)
        self.set_margin_end(18)

    def add(self, group: Gtk.Widget) -> None:
        self.append(group)


def preferences_page() -> _PrefsBox:
    return _PrefsBox()


def search_header(group: Adw.PreferencesGroup, on_change: Callable[[str], None]) -> Gtk.SearchEntry:
    """Champ de filtre place a droite du titre d'un groupe."""
    entry = Gtk.SearchEntry(placeholder_text=T("list.filter_placeholder"), max_width_chars=26)
    entry.connect("search-changed", lambda *_: on_change(entry.get_text().strip().lower()))
    try:
        group.set_header_suffix(entry)
    except AttributeError:  # libadwaita < 1.4
        pass
    return entry


def group(title: str | None = None, description: str | None = None) -> Adw.PreferencesGroup:
    kwargs: dict[str, str] = {}
    if title:
        kwargs["title"] = title
    if description:
        kwargs["description"] = description
    return Adw.PreferencesGroup(**kwargs)


def row(
    title: str,
    subtitle: str = "",
    icon: str | None = None,
    *,
    activatable: bool = False,
    callback: Callable | None = None,
) -> Adw.ActionRow:
    # Les titres et sous-titres sont du texte brut (URL avec &, <…) : pas de markup.
    action_row = Adw.ActionRow()
    action_row.set_use_markup(False)
    action_row.set_title(title)
    action_row.set_subtitle(subtitle)
    if icon:
        action_row.add_prefix(Gtk.Image.new_from_icon_name(icon))
    if activatable:
        action_row.set_activatable(True)
        if callback:
            action_row.connect("activated", lambda *_: callback())
    return action_row


def suffix_button(
    icon: str,
    tooltip: str,
    callback: Callable,
    *,
    suggested: bool = False,
    destructive: bool = False,
) -> Gtk.Button:
    button = Gtk.Button(icon_name=icon, tooltip_text=tooltip, valign=Gtk.Align.CENTER)
    button.add_css_class("flat")
    if suggested:
        button.add_css_class("suggested-action")
    if destructive:
        button.add_css_class("destructive-action")
    button.connect("clicked", lambda *_: callback())
    return button


def text_button(
    label: str,
    callback: Callable,
    *,
    suggested: bool = False,
    destructive: bool = False,
    tooltip: str | None = None,
    icon: str | None = None,
) -> Gtk.Button:
    button = Gtk.Button(valign=Gtk.Align.CENTER, tooltip_text=tooltip)
    if icon:
        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        content.append(Gtk.Image.new_from_icon_name(icon))
        content.append(Gtk.Label(label=label))
        button.set_child(content)
        button.set_tooltip_text(tooltip or label)
    else:
        button.set_label(label)
    if suggested:
        button.add_css_class("suggested-action")
    if destructive:
        button.add_css_class("destructive-action")
    button.connect("clicked", lambda *_: callback())
    return button


def pill(text: str, *classes: str) -> Gtk.Label:
    """Pastille arrondie pour un état ou une source."""
    label = Gtk.Label(label=text, valign=Gtk.Align.CENTER)
    label.add_css_class("sysm-pill")
    for css in classes:
        if css:
            label.add_css_class(css)
    return label


def dropdown(options: list[str], active: int, on_select: Callable[[int], None]) -> Gtk.DropDown:
    widget = Gtk.DropDown.new_from_strings(options)
    try:
        widget.set_selected(active if 0 <= active < len(options) else 0)
    except (AttributeError, TypeError):
        pass
    widget.set_valign(Gtk.Align.CENTER)
    widget.connect("notify::selected", lambda drop, _param: on_select(int(drop.get_selected())))
    return widget


def switch(active: bool, on_change: Callable[[bool], None]) -> Gtk.Switch:
    widget = Gtk.Switch(active=active, valign=Gtk.Align.CENTER)
    widget.connect("notify::active", lambda sw, _param: on_change(bool(sw.get_active())))
    return widget


def avatar(name: str, size: int = 44, small: bool = False) -> Gtk.Label:
    """Pastille colorée avec l'initiale du nom (remplace une icône absente)."""
    letter = next((char for char in name if char.isalnum()), "?")
    index = sum(ord(char) for char in name) % 8
    label = Gtk.Label(label=letter.upper(), halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    label.add_css_class("sysm-avatar")
    label.add_css_class(f"av{index}")
    if small:
        label.add_css_class("sysm-avatar-small")
    label.set_size_request(size, size)
    return label


def clamp(content: Gtk.Widget, maximum: int = 820) -> Adw.Clamp:
    widget = Adw.Clamp(maximum_size=maximum, tightening_threshold=600)
    widget.set_child(content)
    return widget


def scroller(content: Gtk.Widget, maximum: int = 900) -> Gtk.ScrolledWindow:
    scrolled = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    scrolled.set_child(clamp(content, maximum))
    return scrolled


def column(spacing: int = 18) -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    box.set_margin_top(6)
    box.set_margin_bottom(24)
    return box


def add(box: Gtk.Box, widget: Gtk.Widget, margin: int = 18) -> None:
    widget.set_margin_start(margin)
    widget.set_margin_end(margin)
    box.append(widget)


def empty_state(icon: str, title: str, subtitle: str = "") -> Gtk.Widget:
    """Bloc centré affiché quand une liste est vide."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
    box.set_margin_top(36)
    box.set_margin_bottom(36)
    box.set_margin_start(24)
    box.set_margin_end(24)
    image = Gtk.Image.new_from_icon_name(icon)
    image.set_pixel_size(56)
    image.add_css_class("dim-label")
    box.append(image)
    heading = Gtk.Label(label=title, justify=Gtk.Justification.CENTER, wrap=True)
    heading.add_css_class("title-4")
    box.append(heading)
    if subtitle:
        text = Gtk.Label(label=subtitle, justify=Gtk.Justification.CENTER, wrap=True, max_width_chars=60)
        text.add_css_class("dim-label")
        box.append(text)
    return box


def notice(icon: str, text: str) -> Gtk.Widget:
    """Bandeau d'information (outil absent, remarque importante)."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    box.add_css_class("card")
    box.set_margin_start(18)
    box.set_margin_end(18)
    box.set_margin_top(6)
    image = Gtk.Image.new_from_icon_name(icon)
    image.set_margin_start(12)
    image.set_margin_top(10)
    image.set_margin_bottom(10)
    image.set_valign(Gtk.Align.CENTER)
    box.append(image)
    label = Gtk.Label(label=text, xalign=0, wrap=True, hexpand=True, margin_top=10, margin_bottom=10, margin_end=12)
    box.append(label)
    return box


# -------------------------------------------------------------------- actions


def confirm(
    window,
    heading: str,
    body: str,
    action_label: str,
    callback: Callable,
    *,
    destructive: bool = True,
) -> None:
    """Boîte de dialogue de confirmation (Adw.AlertDialog)."""
    dialog = Adw.AlertDialog(heading=heading, body=body)
    dialog.add_response("cancel", T("action.cancel"))
    dialog.add_response("confirm", action_label)
    appearance = Adw.ResponseAppearance.DESTRUCTIVE if destructive else Adw.ResponseAppearance.SUGGESTED
    dialog.set_response_appearance("confirm", appearance)
    dialog.set_default_response("cancel")
    dialog.set_close_response("cancel")

    def on_response(_dialog, response: str) -> None:
        if response == "confirm":
            callback()

    dialog.connect("response", on_response)
    dialog.present(window)


def open_url(url: str) -> None:
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except (GLib.Error, TypeError):
        try:
            subprocess.Popen(["xdg-open", url])
        except OSError:
            pass


def open_folder(path: Path) -> None:
    open_url(path.as_uri())


def app_icon(icon_name: str, name: str, size: int = 48) -> Gtk.Widget:
    """Icône réelle de l'application si elle existe, sinon pastille d'initiale."""
    path = appicons.find(icon_name) if icon_name else None
    if path is not None:
        try:
            image = Gtk.Image.new_from_file(str(path))
            image.set_pixel_size(size)
            image.add_css_class("sysm-app-icon")
            image.set_valign(Gtk.Align.CENTER)
            return image
        except Exception:  # noqa: BLE001 - image illisible : pastille
            pass
    if icon_name and "/" not in icon_name:
        try:
            display = Gdk.Display.get_default()
            theme = Gtk.IconTheme.get_for_display(display) if display is not None else None
            if theme is not None and theme.has_icon(icon_name):
                image = Gtk.Image.new_from_icon_name(icon_name)
                image.set_pixel_size(size)
                image.add_css_class("sysm-app-icon")
                image.set_valign(Gtk.Align.CENTER)
                return image
        except Exception:  # noqa: BLE001
            pass
    return avatar(name, size)


# ------------------------------------------------------------------ menus hub

def hub_card(icon: str, title: str, subtitle: str, callback: Callable) -> Gtk.FlowBoxChild:
    """Grande carte cliquable : icône, titre, courte description."""
    button = Gtk.Button()
    button.add_css_class("sysm-hub-card")
    button.set_hexpand(True)
    button.set_vexpand(True)
    button.set_valign(Gtk.Align.FILL)

    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    holder = Gtk.Box(halign=Gtk.Align.START, valign=Gtk.Align.CENTER)
    holder.add_css_class("sysm-hub-icon")
    holder.set_size_request(54, 54)
    image = Gtk.Image.new_from_icon_name(icon)
    image.set_pixel_size(30)
    image.set_halign(Gtk.Align.CENTER)
    image.set_valign(Gtk.Align.CENTER)
    image.set_hexpand(True)
    image.set_vexpand(True)
    holder.append(image)
    content.append(holder)

    heading = Gtk.Label(label=title, xalign=0, wrap=True, hexpand=True)
    heading.add_css_class("heading")
    content.append(heading)

    text = Gtk.Label(label=subtitle, xalign=0, wrap=True, lines=3, max_width_chars=34, hexpand=True, vexpand=True)
    text.add_css_class("caption")
    text.add_css_class("dim-label")
    content.append(text)
    button.set_child(content)
    button.set_tooltip_text(title)
    button.connect("clicked", lambda *_: callback())

    child = Gtk.FlowBoxChild()
    child.set_child(button)
    child.set_focusable(False)
    return child


def hub_grid(cards: list[tuple[str, str, str, Callable]], max_columns: int = 3) -> Gtk.FlowBox:
    """Grille de cartes : (icône, titre, sous-titre, action)."""
    flow = Gtk.FlowBox()
    flow.set_selection_mode(Gtk.SelectionMode.NONE)
    flow.set_homogeneous(True)
    flow.set_valign(Gtk.Align.START)
    flow.set_max_children_per_line(max_columns)
    flow.set_min_children_per_line(1)
    flow.set_column_spacing(12)
    flow.set_row_spacing(12)
    for icon, title, subtitle, callback in cards:
        flow.append(hub_card(icon, title, subtitle, callback))
    return flow


def hub_page(
    window,
    title: str,
    subtitle: str,
    intro: str,
    cards: list[tuple[str, str, str, Callable]],
    notices: list[Gtk.Widget] | None = None,
    maximum: int = 900,
) -> Adw.NavigationPage:
    """Page d'accueil d'un module : un texte court et des cartes de catégories."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    box.set_margin_top(18)
    box.set_margin_bottom(28)
    box.set_margin_start(18)
    box.set_margin_end(18)
    heading = Gtk.Label(label=intro, xalign=0, wrap=True)
    heading.add_css_class("title-4")
    box.append(heading)
    for widget in notices or []:
        widget.set_margin_start(0)
        widget.set_margin_end(0)
        box.append(widget)
    box.append(hub_grid(cards))
    return page(window, title, scroller(box, maximum), subtitle, refresh=window.refresh_section)


def subpage(
    window,
    title: str,
    subtitle: str,
    content: Gtk.Widget,
    refresh: Callable | None = None,
    builder: Callable | None = None,
) -> Adw.NavigationPage:
    """Sous-page d'un module, ouverte par le bouton retour de la barre de titre.

    Avec ``builder``, la fenêtre peut reconstruire la sous-page après une action
    (``window.refresh_current()``).
    """
    if isinstance(content, _PrefsBox):
        # Fil d'Ariane (module › page) puis contenu, meme largeur que les pages d'accueil.
        crumb = Gtk.Label(label=f"{subtitle}   ›   {title}", xalign=0)
        crumb.add_css_class("caption")
        crumb.add_css_class("dim-label")
        crumb.set_margin_top(14)
        crumb.set_margin_bottom(2)
        crumb.set_margin_start(24)
        crumb.set_margin_end(24)
        content.set_margin_top(6)
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        wrapper.append(crumb)
        wrapper.append(content)
        content = scroller(wrapper, 900)
    nav_page = page(
        window,
        title,
        content,
        subtitle,
        refresh=refresh,
        on_refresh=(lambda: window.refresh_current()) if builder is not None else None,
    )
    nav_page.sub_title = title  # type: ignore[attr-defined]
    nav_page.sub_subtitle = subtitle  # type: ignore[attr-defined]
    nav_page.sub_builder = builder  # type: ignore[attr-defined]
    return nav_page
