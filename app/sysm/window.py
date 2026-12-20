"""Fenêtre principale : barre latérale, navigation, panneau terminal et tâches."""

from __future__ import annotations

import os
import subprocess
import sys
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import catalog, i18n, packages, paths, runner as runner_module, updater  # noqa: E402
from .i18n import T, _L  # noqa: E402
from .runner import Journal, Result, Runner, display_command  # noqa: E402
from .sections import SECTIONS  # noqa: E402
from .terminal import TerminalPane  # noqa: E402


def _default_window_size() -> tuple[int, int]:
    """Fenêtre 16:9 dimensionnée pour l'écran (≈ 1280×720 sur un écran 1080p)."""
    try:
        display = Gdk.Display.get_default()
        monitor = display.get_monitors().get_item(0) if display is not None else None
        if monitor is not None:
            area = monitor.get_workarea()
            width = min(max(1200, int(area.width * 0.94)), 1800, area.width)
            height = int(width * 9 / 16)
            limit = int(area.height * 0.92)
            if height > limit:
                height = limit
                width = min(int(height * 16 / 9), area.width)
            return width, height
    except (AttributeError, TypeError):
        pass
    return 1360, 780


class MainWindow(Adw.ApplicationWindow):
    def __init__(
        self,
        application,
        config: dict,
        theme,
        initial_page: str | None = None,
        query: str = "",
    ) -> None:
        width, height = _default_window_size()
        super().__init__(
            application=application,
            title=paths.APP_NAME,
            default_width=width,
            default_height=height,
        )
        self.config = config
        self.activity: list[dict[str, str]] = self._load_activity()
        self.theme = theme
        self.journal = Journal()
        self.runner = Runner(self.journal)
        self.busy = False
        self.active_section = "home"
        self.sidebar_rows: dict[str, Adw.ActionRow] = {}
        self.terminal_buttons: list[Gtk.ToggleButton] = []
        self.app_update = updater.AppUpdate()
        self._auto_update_started = False
        self.home_tab = "info"
        self.initial_query = query
        self._syncing_terminal = False
        self._placing = False
        self._settled = False
        self._last_paned_width = -1
        self._terminal_open = bool(config.get("terminal_open", True))
        self._terminal_width = int(config.get("terminal_width") or 430)
        self._terminal_width = max(280, min(900, self._terminal_width))

        self.spinner = Gtk.Spinner(valign=Gtk.Align.CENTER, visible=False)
        self.global_bar = Gtk.ProgressBar(visible=False, hexpand=True)
        self.global_label = Gtk.Label(
            label="", xalign=0, ellipsize=3, visible=False, css_classes=["caption", "dim-label"]
        )
        self.terminal_pane = TerminalPane(self)
        self.overlay = Adw.ToastOverlay()
        self.split = Adw.NavigationSplitView()
        self.split.set_min_sidebar_width(205)
        self.split.set_max_sidebar_width(265)

        breakpoint = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 720sp"))
        breakpoint.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(breakpoint)

        self.split.set_sidebar(self._build_sidebar())
        self.split.set_content(self._build_content())
        self.overlay.set_child(self.split)
        self.set_content(self.overlay)

        self.terminal_pane.set_visible(self._terminal_open)
        section = initial_page if initial_page in {item.id for item in SECTIONS} else "home"
        self._select_section(section)
        self._sync_terminal_buttons()
        GLib.timeout_add(200, self._place_paned)
        self.connect("map", self._on_map)
        self.apply_density()
        self.connect("close-request", self._on_window_close)
        if bool(config.get("check_updates", True)):
            self._check_updates_in_background()

    # ------------------------------------------------------------------ sidebar

    def _build_sidebar(self) -> Adw.NavigationPage:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Adw.HeaderBar()
        header.set_show_end_title_buttons(False)
        header.set_show_start_title_buttons(False)

        brand = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, valign=Gtk.Align.CENTER)
        logo_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
        if logo_file.is_file():
            logo = Gtk.Image.new_from_file(str(logo_file))
            logo.set_pixel_size(24)
            brand.append(logo)
        self.header_title = Gtk.Label(label=paths.APP_SHORT, css_classes=["title"])
        brand.append(self.header_title)
        header.set_title_widget(brand)
        header.pack_start(self.spinner)
        header.pack_end(self.make_terminal_button())
        box.append(header)

        self.sidebar_list = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.sidebar_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.sidebar_list.connect("row-activated", self._on_row_activated)

        previous_group = 1
        for section in SECTIONS:
            row = Adw.ActionRow(title=T(section.label_key), activatable=True)
            if section.group != previous_group:
                # Espace entre les groupes (Accueil / modules / À propos).
                row.set_margin_top(12)
                previous_group = section.group
            row.add_prefix(Gtk.Image.new_from_icon_name(section.icon))
            row.section_id = section.id  # type: ignore[attr-defined]
            row.label_key = section.label_key  # type: ignore[attr-defined]
            self.sidebar_rows[section.id] = row
            self.sidebar_list.append(row)

        scroll = Gtk.ScrolledWindow(child=self.sidebar_list, hexpand=True, vexpand=True)
        box.append(scroll)
        return Adw.NavigationPage(child=box, title=paths.APP_NAME)

    def _on_row_activated(self, _list_box, row: Gtk.ListBoxRow) -> None:
        section_id = getattr(row, "section_id", None)
        if section_id:
            self._select_section(section_id)
            self.split.set_show_content(True)

    # ------------------------------------------------------------------ content

    def _build_content(self) -> Adw.NavigationPage:
        self.nav = Adw.NavigationView()
        # Barre de progression visible en haut du contenu, même terminal fermé.
        self.global_progress = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, visible=False)
        self.global_progress.add_css_class("sysm-global-progress")
        self.global_progress.append(self.global_bar)
        self.global_progress.append(self.global_label)
        start_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, vexpand=True)
        start_box.append(self.global_progress)
        start_box.append(self.nav)
        self.nav.set_vexpand(True)
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, hexpand=True, vexpand=True)
        self.paned.set_start_child(start_box)
        self.paned.set_end_child(self.terminal_pane)
        self.paned.set_resize_start_child(True)
        self.paned.set_shrink_start_child(False)
        self.paned.set_resize_end_child(False)
        self.paned.set_shrink_end_child(False)
        self.paned.connect("notify::position", self._on_paned_position)
        return Adw.NavigationPage(child=self.paned, title=paths.APP_NAME)

    # ----------------------------------------------------------------- terminal

    def make_terminal_button(self) -> Gtk.ToggleButton:
        button = Gtk.ToggleButton(
            icon_name="utilities-terminal-symbolic",
            tooltip_text=T("terminal.toggle"),
            valign=Gtk.Align.CENTER,
        )
        button.add_css_class("flat")
        button.set_active(self._terminal_open)
        button.connect("toggled", self._on_terminal_button_toggled)
        self.terminal_buttons.append(button)
        return button

    def _on_terminal_button_toggled(self, button: Gtk.ToggleButton) -> None:
        if self._syncing_terminal:
            return
        self.set_terminal_visible(button.get_active())

    def _sync_terminal_buttons(self) -> None:
        self._syncing_terminal = True
        alive: list[Gtk.ToggleButton] = []
        for button in self.terminal_buttons:
            try:
                if button.get_parent() is not None:
                    button.set_active(self._terminal_open)
                    alive.append(button)
            except (AttributeError, TypeError):
                pass
        self.terminal_buttons = alive
        self._syncing_terminal = False

    def set_terminal_visible(self, visible: bool) -> None:
        self._terminal_open = bool(visible)
        self.terminal_pane.set_visible(self._terminal_open)
        if self._terminal_open:
            self._last_paned_width = -1
            GLib.timeout_add(120, self._place_paned)
        self.config["terminal_open"] = self._terminal_open
        paths.save_config(self.config)
        self._sync_terminal_buttons()

    def _place_paned(self) -> bool:
        """Place la poignée pour donner ``terminal_width`` au terminal.

        La méthode se rappelle (retour ``True``) tant que la largeur du panneau
        n'est pas stable : au démarrage, la barre latérale n'est pas encore
        dimensionnée."""
        width = self.paned.get_width()
        if width <= 1 or width != self._last_paned_width:
            self._last_paned_width = width
            return True
        if self._terminal_open:
            self._placing = True
            self.paned.set_position(max(320, width - self._terminal_width))
            self._placing = False
        return False

    def _on_map(self, *_args) -> None:
        """Au premier affichage : replace le terminal puis accepte les réglages."""
        self._settled = False
        self._last_paned_width = -1
        GLib.timeout_add(200, self._place_paned)
        GLib.timeout_add(1400, self._settle)

    def _settle(self) -> bool:
        """Après la première allocation, les changements de position viennent de l'utilisateur."""
        self._settled = True
        self._place_paned()
        return False

    def _on_paned_position(self, _paned, _param) -> None:
        if self._placing or not self._settled or not self._terminal_open:
            return
        width = self.paned.get_width()
        if width > 1:
            terminal = width - self.paned.get_position()
            if 240 <= terminal <= 1000:
                self._terminal_width = terminal

    def cancel_task(self) -> None:
        if not self.busy:
            return
        self.journal.emit(_L("Arrêt demandé…", "Stop requested…"), "info")
        self.runner.cancel()

    def clear_terminal(self) -> None:
        self.journal.clear()
        self.terminal_pane.clear()

    def copy_terminal(self) -> None:
        text = self.journal.text()
        display = Gdk.Display.get_default()
        if display is not None:
            display.get_clipboard().set(text)
            self.toast(T("terminal.copied"))

    # ----------------------------------------------------------------- sections

    def _build_section_page(self, section_id: str) -> Adw.NavigationPage:
        from .pages import (  # import tardif : évite les cycles
            about,
            appimage,
            apps,
            changelog,
            dnf,
            flatpak,
            home,
            pacman,
            repos,
            system,
        )

        builders = {
            "home": home.build,
            "apps": apps.build,
            "dnf": dnf.build,
            "flatpak": flatpak.build,
            "pacman": pacman.build,
            "repos": repos.build,
            "appimage": appimage.build,
            "system": system.build,
            "about": about.build,
        }
        builder = builders.get(section_id, home.build)
        return builder(self)

    def _select_section(self, section_id: str) -> None:
        self.active_section = section_id
        page = self._build_section_page(section_id)
        row = self.sidebar_rows.get(section_id)
        if row is not None:
            self.sidebar_list.select_row(row)
        self.nav.replace([page])

    def select_section(self, section_id: str) -> None:
        self._select_section(section_id)
        self.split.set_show_content(True)

    def refresh_current(self) -> None:
        """Reconstruit la page visible (ou rappelle son ``refresh_callback``)."""
        page = self.nav.get_visible_page()
        callback = getattr(page, "refresh_callback", None)
        if callback is not None:
            try:
                callback()
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
            return
        builder = getattr(page, "sub_builder", None)
        if builder is not None:
            from .pages import common

            title = getattr(page, "sub_title", "")
            subtitle = getattr(page, "sub_subtitle", "")
            self.nav.pop()
            try:
                self.nav.push(common.subpage(self, title, subtitle, builder(self), builder=builder))
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
            return
        if self.nav.get_navigation_stack().get_n_items() <= 1:
            self._select_section(self.active_section)

    def refresh_section(self) -> None:
        """Reconstruit la section active si aucune fiche n'est ouverte."""
        if self.nav.get_navigation_stack().get_n_items() <= 1:
            self._select_section(self.active_section)

    def push_subpage(self, title: str, subtitle: str, builder) -> None:
        """Ouvre une sous-page d'un module, reconstruite après chaque action."""
        from .pages import common

        self.nav.push(common.subpage(self, title, subtitle, builder(self), builder=builder))

    def open_app(self, pkg) -> None:
        from .pages import detail

        self.nav.push(detail.build(self, pkg))

    def open_appimage(self, info) -> None:
        from .pages import appimage as appimage_page

        self.nav.push(appimage_page.build_detail(self, info))

    def open_changelog(self) -> None:
        from .pages import changelog as changelog_page

        self.nav.push(changelog_page.build(self))

    def pop_to_root(self) -> None:
        while self.nav.get_navigation_stack().get_n_items() > 1:
            self.nav.pop()

    # ------------------------------------------------------------------ actions

    def _load_activity(self) -> list[dict[str, str]]:
        try:
            data = json.loads(paths.ACTIVITY_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        return [entry for entry in data if isinstance(entry, dict) and entry.get("title")][-40:]

    def _save_activity(self) -> None:
        try:
            paths.ACTIVITY_FILE.parent.mkdir(parents=True, exist_ok=True)
            paths.ACTIVITY_FILE.write_text(
                json.dumps(self.activity[-40:], ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    def _record_activity(self, title: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.activity.append({"time": stamp, "title": title})
        self.activity = self.activity[-40:]
        self._save_activity()

    def apply_density(self) -> None:
        """Densite compacte : moins d'espace autour des lignes."""
        compact = str(self.config.get("density") or "comfortable") == "compact"
        if compact:
            self.add_css_class("sysm-compact")
        else:
            self.remove_css_class("sysm-compact")

    def alert(self, title: str, body: str) -> None:
        """Boite d'information simple (sans action destructive)."""
        try:
            dialog = Adw.AlertDialog(heading=title, body=body)
            dialog.add_response("ok", T("action.ok"))
            dialog.present(self)
        except AttributeError:  # libadwaita < 1.5
            self.toast(title)

    def toast(self, message: str, timeout: int = 4) -> None:
        if not message:
            return
        self.overlay.add_toast(Adw.Toast(title=message, timeout=timeout))

    def _begin_task(self, title: str) -> None:
        self.busy = True
        if not self._terminal_open:
            self.set_terminal_visible(True)
        self.spinner.set_visible(True)
        self.spinner.start()
        # Progression visible hors du terminal : barre + titre de la tâche.
        self.global_bar.set_fraction(0.0)
        self.global_label.set_label(title)
        self.global_bar.set_visible(True)
        self.global_label.set_visible(True)
        self.global_progress.set_visible(True)
        self._pulse_global()
        self.terminal_pane.begin(title)

    def set_global_fraction(self, fraction: float | None) -> None:
        """0..1 pour un téléchargement, ``None`` = barre indéterminée."""
        if fraction is None:
            self.global_bar.pulse()
            return
        self.global_bar.set_fraction(max(0.0, min(1.0, float(fraction))))

    def _pulse_global(self) -> bool:
        if not self.busy:
            return False
        self.global_bar.pulse()
        return True

    def _end_task(self, ok: bool) -> None:
        self.busy = False
        self.spinner.stop()
        self.spinner.set_visible(False)
        self.global_progress.set_visible(False)
        self.terminal_pane.end(ok)

    def exec(
        self,
        argv: list[str] | tuple[str, ...],
        root: bool = False,
        title: str | None = None,
        on_done: Callable[[Result], None] | None = None,
        success_message: str = "",
    ) -> bool:
        """Lance une commande système en arrière-plan."""
        args = [str(item) for item in argv]
        if not args or not args[0]:
            return False
        if self.busy:
            self.toast(T("error.busy"))
            return False
        label = title or display_command(args, root)
        self._begin_task(label)

        def worker() -> None:
            result = self.runner.run(args, root=root)
            GLib.idle_add(self._finish_command, result, on_done, success_message)

        threading.Thread(target=worker, daemon=True).start()
        return True

    def _finish_command(self, result: Result, on_done, success_message: str) -> bool:
        self._end_task(result.ok)
        if result.cancelled:
            self.toast(T("toast.cancelled"))
        elif result.ok:
            self.toast(success_message or T("toast.done"))
        else:
            self.toast(result.error or T("toast.failed", code=result.code))
        if on_done is not None:
            try:
                on_done(result)
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
        return False

    def run_cmd(
        self,
        cmd_id: str,
        *,
        args: str | None = None,
        confirm: bool = False,
        refresh: bool = False,
        on_done: Callable[[Result], None] | None = None,
        success_message: str = "",
        **params: object,
    ) -> bool:
        """Lance une commande du catalogue (avec confirmation facultative)."""
        cmd = catalog.get(cmd_id)
        if cmd_id in ("dnf.remove", "dnf.group-remove"):
            target_text = args if args is not None else str(params.get("args", ""))
            blocked = packages.protected_in(target_text)
            if blocked:
                self.toast(T("error.protected_pkg", names=", ".join(blocked)))
                return False
        if cmd.need and not runner_module.has_tool(cmd.need):
            self.toast(T("error.tool_missing", tool=cmd.need))
            return False
        if args is not None:
            params["args"] = args
        try:
            argv = catalog.argv_of(cmd_id, **params)
        except KeyError as exc:
            self.toast(str(exc))
            return False
        label = cmd.title(i18n.LANG)

        def done(result: Result) -> None:
            if result.ok and _is_activity(cmd_id):
                self._record_activity(label)
            if refresh:
                self.refresh_current()
            if on_done is not None:
                on_done(result)

        def go() -> None:
            self.exec(argv, root=cmd.root, title=label, on_done=done, success_message=success_message)

        if confirm:
            preview = display_command(argv, cmd.root)
            common_confirm(
                self,
                label,
                T("confirm.command_body", command=preview),
                T("action.confirm"),
                go,
            )
            return True
        return go()

    def run_job(
        self,
        title: str,
        worker: Callable,
        on_done: Callable[[bool, str], None] | None = None,
        success_message: str = "",
    ) -> bool:
        """Lance une tâche Python (téléchargement, recherche…) en arrière-plan.

        ``worker(runner, journal, report)`` renvoie ``(ok, message)`` ;
        ``report(fraction, texte)`` met à jour la barre de progression.
        """
        if self.busy:
            self.toast(T("error.busy"))
            return False
        self._begin_task(title)

        def report(fraction: float | None, text: str | None = None) -> None:
            GLib.idle_add(self.terminal_pane.set_fraction, fraction)
            GLib.idle_add(self.set_global_fraction, fraction)
            if text:
                self.journal.emit(text, "info")

        def thread() -> None:
            try:
                ok, message = worker(self.runner, self.journal, report)
            except Exception as exc:  # noqa: BLE001
                ok, message = False, str(exc)
            GLib.idle_add(self._finish_job, ok, message, on_done, success_message)

        threading.Thread(target=thread, daemon=True).start()
        return True

    def _finish_job(self, ok: bool, message: str, on_done, success_message: str) -> bool:
        self._end_task(ok)
        if ok:
            text = success_message or message
            if text:
                self.toast(text)
        else:
            if message:
                self.journal.emit(message, "err")
            self.toast(message or T("toast.failed", code=1))
        if on_done is not None:
            try:
                on_done(ok, message)
            except Exception as exc:  # noqa: BLE001
                self.journal.emit(str(exc), "err")
        return False

    # ------------------------------------------------------- lignes de commande

    def cmd_row(
        self,
        cmd_id: str,
        *,
        icon: str | None = None,
        button: str | None = None,
        destructive: bool = False,
        suggested: bool = False,
        confirm: bool = False,
        refresh: bool = False,
        entry: Gtk.Entry | None = None,
        shared_entry: Gtk.Entry | None = None,
        param: str = "args",
        entry_tip: str = "…",
        on_done: Callable[[Result], None] | None = None,
        tooltip: str | None = None,
        fixed: dict[str, object] | None = None,
    ) -> Adw.ActionRow:
        """Ligne de réglage : titre, commande affichée, bouton d'exécution.

        ``entry`` est ajouté à la ligne ; ``shared_entry`` est seulement lu
        (même champ de saisie utilisé par plusieurs lignes).
        """
        cmd = catalog.get(cmd_id)
        available = not (cmd.need and not runner_module.has_tool(cmd.need))
        field = entry if entry is not None else shared_entry
        preview_params: dict[str, object] = dict(fixed or {})
        if field is not None:
            preview_params[param] = entry_tip
        subtitle = "$ " + catalog.preview(cmd_id, **preview_params)
        if not available:
            subtitle += "   ·   " + T("error.tool_missing_short", tool=cmd.need)
        row = Adw.ActionRow()
        row.set_use_markup(False)
        row.set_title(cmd.title(i18n.LANG))
        row.set_subtitle(subtitle)
        if icon:
            row.add_prefix(Gtk.Image.new_from_icon_name(icon))
        if entry is not None:
            row.add_suffix(entry)
        action = common_text_button(
            button or T("action.run"),
            lambda: self._cmd_row_clicked(cmd_id, confirm, refresh, field, param, on_done, fixed),
            suggested=suggested,
            destructive=destructive,
            tooltip=tooltip,
        )
        action.set_sensitive(available)
        row.add_suffix(action)
        return row

    def _cmd_row_clicked(self, cmd_id, confirm, refresh, entry, param, on_done, fixed=None) -> None:
        params: dict[str, object] = dict(fixed or {})
        if entry is not None:
            text = entry.get_text().strip()
            if not text:
                self.toast(T("error.input_required"))
                entry.grab_focus()
                return
            params[param] = text
        self.run_cmd(cmd_id, confirm=confirm, refresh=refresh, on_done=on_done, **params)

    def arg_row(
        self,
        cmd_id: str,
        *,
        placeholder: str = "",
        icon: str | None = None,
        button: str | None = None,
        destructive: bool = False,
        suggested: bool = False,
        confirm: bool = False,
        refresh: bool = False,
        param: str = "args",
        default: str = "",
        width_chars: int = 20,
        on_done: Callable[[Result], None] | None = None,
    ) -> Adw.ActionRow:
        """Ligne avec un champ de saisie et un bouton d'exécution."""
        entry = Gtk.Entry(
            placeholder_text=placeholder,
            valign=Gtk.Align.CENTER,
            width_chars=width_chars,
            max_width_chars=width_chars,
        )
        if default:
            entry.set_text(default)
        entry.connect("activate", lambda *_: self._cmd_row_clicked(cmd_id, confirm, refresh, entry, param, on_done, None))
        return self.cmd_row(
            cmd_id,
            icon=icon,
            button=button,
            destructive=destructive,
            suggested=suggested,
            confirm=confirm,
            refresh=refresh,
            entry=entry,
            param=param,
            entry_tip=f"<{placeholder}>" if placeholder else "<…>",
            on_done=on_done,
        )

    # ----------------------------------------------------------------- fichiers

    def file_row(
        self,
        cmd_id: str,
        *,
        param: str = "path",
        patterns: list[str] | None = None,
        icon: str | None = None,
        button: str | None = None,
        destructive: bool = False,
        suggested: bool = False,
        confirm: bool = True,
        refresh: bool = True,
        on_done: Callable[[Result], None] | None = None,
    ) -> Adw.ActionRow:
        """Ligne dont l'argument est choisi avec un sélecteur de fichier."""
        cmd = catalog.get(cmd_id)
        available = not (cmd.need and not runner_module.has_tool(cmd.need))
        placeholder = "<" + T("file.placeholder") + ">"
        row = Adw.ActionRow()
        row.set_use_markup(False)
        row.set_title(cmd.title(i18n.LANG))
        row.set_subtitle("$ " + catalog.preview(cmd_id, **{param: placeholder}))
        if icon:
            row.add_prefix(Gtk.Image.new_from_icon_name(icon))
        action = common_text_button(
            button or T("action.choose_file"),
            lambda: self._pick_file_for(cmd_id, param, patterns, confirm, refresh, on_done),
            suggested=suggested,
            destructive=destructive,
        )
        action.set_sensitive(available)
        row.add_suffix(action)
        return row

    def _pick_file_for(self, cmd_id, param, patterns, confirm, refresh, on_done) -> None:
        cmd = catalog.get(cmd_id)

        def chosen(path: Path) -> None:
            self.run_cmd(cmd_id, confirm=confirm, refresh=refresh, on_done=on_done, **{param: str(path)})

        self.choose_file(cmd.title(i18n.LANG), chosen, patterns)

    def choose_file(self, title: str, callback: Callable[[Path], None], patterns: list[str] | None = None) -> None:
        """Ouvre un sélecteur de fichier (Gtk.FileDialog) puis appelle ``callback``."""
        try:
            dialog = Gtk.FileDialog(title=title, modal=True)
            if patterns:
                file_filter = Gtk.FileFilter(name=T("file.filter"))
                for pattern in patterns:
                    file_filter.add_pattern(pattern)
                filters = Gio.ListStore.new(Gtk.FileFilter)
                filters.append(file_filter)
                dialog.set_filters(filters)
                dialog.set_default_filter(file_filter)
        except (AttributeError, TypeError):
            self.toast(T("error.file_dialog"))
            return

        def on_done(dialog_ref, result) -> None:
            try:
                file = dialog_ref.open_finish(result)
            except GLib.Error:
                return
            if file is None:
                return
            path = file.get_path()
            if path:
                callback(Path(path))

        try:
            dialog.open(self, None, on_done)
        except (AttributeError, TypeError, GLib.Error):
            self.toast(T("error.file_dialog"))

    # ----------------------------------------------------------- réglages / MAJ

    def set_config(self, key: str, value) -> None:
        self.config[key] = value
        paths.save_config(self.config)
        if key in ("theme", "accent", "animations"):
            self.theme.apply(self.config)
        elif key == "density":
            self.apply_density()
        elif key == "terminal_open":
            self.set_terminal_visible(bool(value))

    def set_language(self, code: str) -> None:
        code = i18n.set_language(code)
        self.config["language"] = code
        paths.save_config(self.config)
        for section_id, row in self.sidebar_rows.items():
            key = getattr(row, "label_key", "")
            if key:
                row.set_title(T(key))
        self.terminal_pane.end(True)
        stack = self.nav.get_navigation_stack()
        while stack.get_n_items() > 1:
            self.nav.pop()
        self._select_section(self.active_section)

    def _check_updates_in_background(self) -> None:
        def worker() -> None:
            update = updater.check()
            GLib.idle_add(self._apply_update_state, update)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_update_state(self, update) -> bool:
        self.app_update = update or updater.AppUpdate()
        if (
            self.app_update.available
            and bool(self.config.get("auto_update", True))
            and not self._auto_update_started
            and not self.busy
        ):
            # Mise à jour automatique demandée : on installe la nouvelle version.
            self._auto_update_started = True
            self.toast(T("updater.auto_start", version=self.app_update.version))
            self.update_app()
            return False
        # Seule la page d'accueil affiche l'état de mise à jour de l'application.
        if not self.busy and self.active_section == "home" and self.nav.get_navigation_stack().get_n_items() <= 1:
            self._select_section("home")
        return False

    def check_app_update(self) -> None:
        """Vérifie la disponibilité d'une nouvelle version de l'application."""
        holder: dict[str, object] = {}

        def worker(runner, journal, report):
            update = updater.check(journal)
            holder["update"] = update
            if update.available:
                return True, T("updater.available_msg", version=update.version)
            if update.error:
                return False, update.error
            return True, T("updater.uptodate_msg")

        def done(_ok: bool, _message: str) -> None:
            update = holder.get("update")
            if update is not None:
                self._apply_update_state(update)

        self.run_job(T("updater.checking"), worker, on_done=done)

    def update_app(self) -> None:
        """Applique la mise à jour de l'application (git ou archive)."""
        display_message = {"text": ""}

        def worker(runner, journal, report):
            def progress(done: int, total: int | None) -> None:
                label = _L(
                    f"Téléchargement… {done // 1024} Kio"
                    + (f" / {total // 1024} Kio" if total else ""),
                    f"Downloading… {done // 1024} KiB" + (f" / {total // 1024} KiB" if total else ""),
                )
                display_message["text"] = label
                report((done / total) if total else None, label)

            return updater.apply(runner, progress)

        self.run_job(T("updater.updating"), worker, on_done=self._after_update)

    def _after_update(self, ok: bool, _message: str) -> None:
        """Apres une mise a jour reussie : ferme l'application et la relance."""
        if not ok:
            self.refresh_current()
            return
        self._restart_app()

    def _restart_app(self) -> None:
        """Relance System Manager avec les fichiers mis a jour, puis ferme cette fenetre."""
        launcher = paths.APP_DIR / "ps5-system-manager"
        commands: list[list[str]] = []
        if launcher.is_file():
            commands.append([str(launcher)])
            commands.append([sys.executable, str(launcher)])
        public = Path("/usr/local/bin/ps5-system-manager")
        if public.is_file():
            commands.append([str(public)])
        for command in commands:
            try:
                subprocess.Popen(
                    command,
                    start_new_session=True,
                    cwd=str(Path.home()),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                )
                break
            except OSError:
                continue
        self.close()

    def confirm_uninstall_self(self) -> None:
        def go() -> None:
            def done(ok: bool, _message: str) -> None:
                if ok:
                    # Les fichiers sont supprimés : on ferme l'application.
                    self.close()
                else:
                    self.refresh_current()

            self.run_job(
                T("updater.uninstalling"),
                lambda runner, journal, report: updater.uninstall_self(runner),
                on_done=done,
            )

        common_confirm(
            self,
            T("home.uninstall_title"),
            T("home.uninstall_body"),
            T("action.uninstall"),
            go,
        )

    def _on_window_close(self, *_args) -> bool:
        self.config["terminal_width"] = self._terminal_width
        paths.save_config(self.config)
        return False


def common_confirm(window, heading: str, body: str, action_label: str, callback: Callable) -> None:
    """Raccourci : confirmation destructive depuis la fenêtre."""
    from .pages import common

    common.confirm(window, heading, body, action_label, callback, destructive=True)


def common_text_button(label: str, callback: Callable, **kwargs) -> Gtk.Button:
    from .pages import common

    return common.text_button(label, callback, **kwargs)


ACTIVITY_PREFIXES = (
    "dnf.install", "dnf.reinstall", "dnf.remove", "dnf.upgrade", "dnf.downgrade", "dnf.autoremove",
    "dnf.distro-sync", "dnf.group-install", "dnf.group-remove",
    "flatpak.install", "flatpak.uninstall", "flatpak.update", "flatpak.repair", "flatpak.uninstall-unused",
    "pacman.install", "pacman.remove", "pacman.sync-upgrade", "pacman.upgrade", "pacman.remove-deps",
    "appimage.remove", "appimage.chmod", "sys.kernel-install",
)


def _is_activity(cmd_id: str) -> bool:
    """Vrai pour les commandes qui modifient le systeme (journal d'activite)."""
    return cmd_id.startswith(ACTIVITY_PREFIXES)
