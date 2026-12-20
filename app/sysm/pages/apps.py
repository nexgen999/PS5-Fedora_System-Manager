"""Applications : recherche unifiée (DNF, Flatpak, Pacman) en tuiles.

La recherche lance les vraies commandes (``dnf search``, ``flatpak search``,
``pacman -Ss``) dans le terminal, analyse la sortie et affiche les résultats
sous forme de tuiles. Un clic sur une tuile ouvre la fiche de l'application.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk, Pango  # noqa: E402

from .. import packages  # noqa: E402
from ..i18n import T  # noqa: E402
from ..packages import Pkg  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402

SOURCE_ORDER = ("dnf", "flatpak", "pacman")
SOURCE_ICONS = {
    "dnf": "system-software-install-symbolic",
    "flatpak": "application-x-addon-symbolic",
    "pacman": "system-run-symbolic",
}


class AppsView:
    def __init__(self, window) -> None:
        self.window = window
        self.sources = [source for source in SOURCE_ORDER if has_tool(source)]
        self.filter = "all"
        self._typing_source = 0
        self._suppress_change = False
        self._last_term = ""

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # ------------------------------------------------------- barre de recherche
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        top.set_margin_top(14)
        top.set_margin_bottom(6)
        top.set_margin_start(18)
        top.set_margin_end(18)
        search_line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry = Gtk.SearchEntry(
            placeholder_text=T("apps.search_placeholder"), hexpand=True, valign=Gtk.Align.CENTER
        )
        self.entry.connect("search-changed", self._on_changed)
        self.entry.connect("activate", self._on_activate)
        search_line.append(self.entry)
        self.search_button = common.text_button(
            T("action.search"), self.search_now, suggested=True, icon="system-search-symbolic"
        )
        search_line.append(self.search_button)
        top.append(search_line)

        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0, halign=Gtk.Align.START)
        chips.add_css_class("linked")
        self.chips: dict[str, Gtk.ToggleButton] = {}
        first: Gtk.ToggleButton | None = None
        for key in ("all", *self.sources):
            label = T("apps.filter_all") if key == "all" else common.source_label(key)
            button = Gtk.ToggleButton(label=label)
            if first is None:
                first = button
                button.set_active(True)
            else:
                button.set_group(first)
            button.connect("toggled", self._on_filter_toggled, key)
            self.chips[key] = button
            chips.append(button)
        top.append(chips)
        self.root.append(top)

        # ------------------------------------------------------------- état / résultats
        self.status = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.status.set_margin_start(20)
        self.status.set_margin_end(18)
        self.status.set_margin_top(4)
        self.status.set_margin_bottom(4)
        self.status_spinner = Gtk.Spinner(valign=Gtk.Align.CENTER)
        self.status.append(self.status_spinner)
        self.status_label = Gtk.Label(label="", xalign=0, hexpand=True)
        self.status_label.add_css_class("dim-label")
        self.status.append(self.status_label)
        self.status.set_visible(False)
        self.root.append(self.status)

        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scroller = Gtk.ScrolledWindow(vexpand=True, hexpand=True, child=self.content)
        self.root.append(scroller)

        # Affichage initial : applications installées ou état vide.
        if self.sources and window.initial_query:
            self._suppress_change = True
            self.entry.set_text(window.initial_query)
            self._suppress_change = False
            self.search_now()
        else:
            self.show_idle()

    # ------------------------------------------------------------------ filtres
    def _on_filter_toggled(self, button: Gtk.ToggleButton, key: str) -> None:
        if not button.get_active():
            return
        self.filter = key
        if self.entry.get_text().strip():
            self.search_now(force=True)
        else:
            self.show_idle()

    def _matches_filter(self, source: str) -> bool:
        """Vrai si une application de cette source correspond à l'onglet choisi."""
        if self.filter == "all":
            return True
        bucket = "dnf" if source in ("dnf", "rpm") else source
        return bucket == self.filter

    def selected_sources(self) -> list[str]:
        if self.filter == "all":
            return list(self.sources)
        return [self.filter] if self.filter in self.sources else list(self.sources)

    # ---------------------------------------------------------------- recherche
    def _on_changed(self, _entry) -> None:
        if self._supress_change_guard():
            return
        if self._typing_source:
            GLib.source_remove(self._typing_source)
            self._typing_source = 0
        if not self.entry.get_text().strip():
            self._last_term = ""
            self._set_status(False)
            self.show_idle()
            return
        self._typing_source = GLib.timeout_add(450, self._debounced)

    def _supress_change_guard(self) -> bool:
        return self._suppress_change

    def _debounced(self) -> bool:
        self._typing_source = 0
        self.search_now()
        return False

    def _on_activate(self, _entry) -> None:
        if self._typing_source:
            GLib.source_remove(self._typing_source)
            self._typing_source = 0
        self.search_now(force=True)

    def search_now(self, force: bool = False) -> None:
        term = self.entry.get_text().strip()
        if not term:
            self.entry.grab_focus()
            return
        if not force and term == self._last_term:
            return
        self._last_term = term
        sources = tuple(self.selected_sources())
        if not sources:
            self._set_status(False)
            self._clear()
            self.content.append(common.empty_state("dialog-warning-symbolic", T("apps.no_tool_title"), T("apps.no_tool_sub")))
            return
        self._set_status(True, T("apps.searching", term=term))
        holder: dict[str, list[Pkg]] = {"pkgs": []}

        def worker(runner, journal, report):
            report(None)
            holder["pkgs"] = packages.search(runner, term, sources, journal)
            return True, ""

        def done(_ok: bool, _message: str) -> None:
            self._set_status(False)
            if self.entry.get_text().strip() == term:
                self.show_results(holder["pkgs"], term)

        if not self.window.run_job(T("apps.searching_job", term=term), worker, on_done=done):
            self._set_status(False)

    def _set_status(self, active: bool, text: str = "") -> None:
        self.status.set_visible(active)
        self.status_label.set_label(text)
        if active:
            self.status_spinner.start()
        else:
            self.status_spinner.stop()

    # ---------------------------------------------------------------- affichage
    def _clear(self) -> None:
        while self.content.get_first_child() is not None:
            self.content.remove(self.content.get_first_child())

    def _heading(self, text: str) -> Gtk.Label:
        label = Gtk.Label(label=text, xalign=0)
        label.add_css_class("heading")
        label.set_margin_start(20)
        label.set_margin_end(18)
        label.set_margin_top(10)
        return label

    def show_idle(self) -> None:
        self._clear()
        installed: list[Pkg] = packages.installed_desktop_pkgs()
        if "flatpak" in self.sources:
            known = {pkg.ident for pkg in installed if pkg.source == "flatpak"}
            for pkg in packages.installed_flatpak_pkgs(self.window.runner):
                if pkg.ident not in known:
                    installed.append(pkg)
        installed = [pkg for pkg in installed if self._matches_filter(pkg.source)]
        if installed:
            self.content.append(self._heading(T("apps.installed_title", count=len(installed))))
            hint = Gtk.Label(label=T("apps.installed_desc"), xalign=0, wrap=True)
            hint.add_css_class("caption")
            hint.add_css_class("dim-label")
            hint.set_margin_start(20)
            hint.set_margin_end(18)
            hint.set_margin_bottom(6)
            self.content.append(hint)
            self.content.append(self._flow(installed))
        elif self.filter != "all":
            self.content.append(
                common.empty_state("view-grid-symbolic", T("apps.idle_title"), T("apps.installed_empty_filter"))
            )
        else:
            self.content.append(
                common.empty_state("view-grid-symbolic", T("apps.idle_title"), T("apps.idle_sub"))
            )
        note = Gtk.Label(label=T("apps.hint_search"), xalign=0, wrap=True)
        note.add_css_class("caption")
        note.add_css_class("dim-label")
        note.set_margin_start(20)
        note.set_margin_end(18)
        note.set_margin_top(6)
        note.set_margin_bottom(18)
        self.content.append(note)

    def show_results(self, pkgs: list[Pkg], term: str) -> None:
        self._clear()
        if not pkgs:
            self.content.append(
                common.empty_state(
                    "system-search-symbolic", T("apps.no_results_title", term=term), T("apps.no_results_sub")
                )
            )
            return
        for source in SOURCE_ORDER:
            group = [pkg for pkg in pkgs if pkg.source == source]
            if not group:
                continue
            self.content.append(
                self._heading(T("apps.results_heading", source=common.source_label(source), count=len(group)))
            )
            self.content.append(self._flow(group))
        spacer = Gtk.Box()
        spacer.set_margin_bottom(18)
        self.content.append(spacer)

    # ------------------------------------------------------------------- tuiles
    def _flow(self, pkgs: list[Pkg]) -> Gtk.FlowBox:
        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.SINGLE)
        flow.set_activate_on_single_click(True)
        flow.set_homogeneous(True)
        flow.set_valign(Gtk.Align.START)
        flow.set_max_children_per_line(4)
        flow.set_min_children_per_line(2)
        flow.set_column_spacing(12)
        flow.set_row_spacing(12)
        flow.set_margin_top(6)
        flow.set_margin_bottom(12)
        flow.set_margin_start(18)
        flow.set_margin_end(18)
        flow.connect("child-activated", self._on_tile_activated)
        for pkg in pkgs:
            flow.append(self._tile(pkg))
        return flow

    def _tile(self, pkg: Pkg) -> Gtk.FlowBoxChild:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.add_css_class("card")
        box.set_margin_top(2)
        box.set_margin_bottom(2)
        box.set_margin_start(2)
        box.set_margin_end(2)
        box.set_size_request(250, -1)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        top.set_margin_top(14)
        top.set_margin_start(14)
        top.set_margin_end(14)
        top.append(common.app_icon(pkg.icon or pkg.ident, pkg.name, 44))

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
        name = Gtk.Label(label=pkg.name, xalign=0)
        name.add_css_class("heading")
        name.set_ellipsize(Pango.EllipsizeMode.END)
        text.append(name)
        # Résumé : la description si elle existe, sinon rien (l'identifiant est
        # déjà affiché en dessous pour Flatpak et Pacman).
        summary_text = pkg.summary if pkg.summary and pkg.summary != pkg.ident else ""
        if not summary_text and pkg.source == "dnf":
            summary_text = pkg.ident
        if summary_text:
            summary = Gtk.Label(label=summary_text, xalign=0, wrap=True, lines=2)
            summary.add_css_class("caption")
            summary.add_css_class("dim-label")
            summary.set_ellipsize(Pango.EllipsizeMode.END)
            text.append(summary)
        meta_text = ""
        if pkg.source == "flatpak":
            meta_text = pkg.ident
        elif pkg.source == "pacman":
            meta_text = f"{pkg.ident} · {pkg.version}" if pkg.version else pkg.ident
        if meta_text:
            meta = Gtk.Label(label=meta_text, xalign=0)
            meta.add_css_class("caption")
            meta.add_css_class("dim-label")
            meta.set_ellipsize(Pango.EllipsizeMode.END)
            text.append(meta)
        top.append(text)
        box.append(top)

        chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        chips.set_margin_start(14)
        chips.set_margin_end(14)
        chips.set_margin_bottom(12)
        chips.append(common.pill(common.source_label(pkg.source)))
        if pkg.installed:
            chips.append(common.pill(T("state.installed"), "installed"))
        chips.append(Gtk.Box(hexpand=True))
        hint = Gtk.Label(label=T("apps.tile_hint"))
        hint.add_css_class("sysm-tile-hint")
        chips.append(hint)
        box.append(chips)

        child = Gtk.FlowBoxChild()
        child.set_child(box)
        child.pkg = pkg  # type: ignore[attr-defined]
        return child

    def _on_tile_activated(self, flow: Gtk.FlowBox, child: Gtk.FlowBoxChild) -> None:
        pkg = getattr(child, "pkg", None)
        flow.unselect_all()
        if pkg is not None:
            self.window.open_app(pkg)


def build(window) -> Adw.NavigationPage:
    view = AppsView(window)
    page = common.page(window, T("section.apps"), view.root, T("apps.subtitle"), refresh=window.refresh_section)
    return page
