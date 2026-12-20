"""Panneau terminal (partie droite) : sortie des commandes en direct.

Repliable : il s'ouvre au lancement d'une commande et se ferme avec le bouton
de la barre de titre. La barre de progression est indéterminée (elle avance
seule) pour les commandes, et déterminée pour les téléchargements.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk, Pango  # noqa: E402

from .i18n import T  # noqa: E402

# Couleurs des lignes du terminal, adaptées au thème clair ou sombre.
COLORS = {
    False: {"out": "#241f31", "cmd": "#1c71d8", "err": "#c01c28", "ok": "#1a7f37",
            "info": "#6a6a6a", "warning": "#9c6e00"},
    True: {"out": "#e8e8e8", "cmd": "#78aeed", "err": "#ff7b72", "ok": "#57d98a",
           "info": "#9a9a9a", "warning": "#e5c07b"},
}

MAX_CHARS = 250_000


class TerminalPane(Gtk.Box):
    def __init__(self, window) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.window = window
        self.add_css_class("sysm-terminal")
        self.set_size_request(330, -1)
        self._dark = Adw.StyleManager.get_default().get_dark()
        self._pulsing = False
        self._pulse_source = 0
        self._scroller: Gtk.ScrolledWindow | None = None

        # ------------------------------------------------------------ en-tête
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.add_css_class("sysm-term-header")
        header.append(Gtk.Image.new_from_icon_name("utilities-terminal-symbolic"))
        self.title = Gtk.Label(
            label=T("terminal.title"),
            xalign=0,
            hexpand=True,
            ellipsize=Pango.EllipsizeMode.END,
            css_classes=["sysm-term-title"],
        )
        header.append(self.title)

        self.spinner = Gtk.Spinner(visible=False, valign=Gtk.Align.CENTER)
        header.append(self.spinner)

        self.stop_button = self._icon_button(
            "process-stop-symbolic", T("terminal.stop"), window.cancel_task
        )
        self.stop_button.add_css_class("destructive-action")
        self.stop_button.set_sensitive(False)
        header.append(self.stop_button)
        header.append(self._icon_button("edit-copy-symbolic", T("terminal.copy"), window.copy_terminal))
        header.append(self._icon_button("user-trash-symbolic", T("terminal.clear"), window.clear_terminal))
        header.append(
            self._icon_button(
                "window-close-symbolic", T("terminal.close"), lambda: window.set_terminal_visible(False)
            )
        )
        self.append(header)

        # ---------------------------------------------------------- progression
        self.progress = Gtk.ProgressBar(
            visible=False, margin_start=10, margin_end=10, margin_top=6, margin_bottom=2
        )
        self.append(self.progress)

        # ------------------------------------------------------------- texte
        self.view = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            left_margin=12,
            right_margin=10,
            top_margin=8,
            bottom_margin=10,
        )
        self.view.set_monospace(True)
        self.buffer = self.view.get_buffer()
        self.tags = {
            name: self.buffer.create_tag(name) for name in ("out", "cmd", "err", "ok", "info", "warning")
        }
        self._apply_colors()
        Adw.StyleManager.get_default().connect("notify::dark", self._on_dark_changed)

        self._scroller = Gtk.ScrolledWindow(
            vexpand=True,
            hexpand=True,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            child=self.view,
        )
        self.append(self._scroller)
        self.window.journal.add_listener(self._on_journal)
        self._append(T("terminal.hint"), "info")

    # ------------------------------------------------------------- fabrique
    @staticmethod
    def _icon_button(icon: str, tooltip: str, callback) -> Gtk.Button:
        button = Gtk.Button(
            icon_name=icon, tooltip_text=tooltip, valign=Gtk.Align.CENTER, css_classes=["flat"]
        )
        button.connect("clicked", lambda *_: callback())
        return button

    # -------------------------------------------------------------- couleurs
    def _on_dark_changed(self, *_args) -> None:
        self._dark = Adw.StyleManager.get_default().get_dark()
        self._apply_colors()

    def _apply_colors(self) -> None:
        palette = COLORS[bool(self._dark)]
        for name, color in palette.items():
            tag = self.tags.get(name)
            if tag is not None:
                tag.set_property("foreground", color)
                tag.set_property("weight", 700 if name == "cmd" else 400)

    # --------------------------------------------------------------- journal
    def _on_journal(self, line: str, tag: str) -> None:
        """Appelé depuis un thread de travail : on repasse sur le thread GTK."""
        GLib.idle_add(self._append, line, tag)

    def _append(self, line: str, tag: str = "out") -> bool:
        text_tag = self.tags.get(tag) or self.tags["out"]
        end = self.buffer.get_end_iter()
        if self.buffer.get_char_count() > 0:
            self.buffer.insert(end, "\n")
        self.buffer.insert_with_tags(self.buffer.get_end_iter(), line, text_tag)
        if self.buffer.get_char_count() > MAX_CHARS:
            start = self.buffer.get_start_iter()
            cut = self.buffer.get_iter_at_offset(self.buffer.get_char_count() - MAX_CHARS + 20_000)
            self.buffer.delete(start, cut)
        GLib.idle_add(self._scroll_to_end)
        return False

    def _scroll_to_end(self) -> bool:
        if self._scroller is not None:
            adjustment = self._scroller.get_vadjustment()
            adjustment.set_value(max(0.0, adjustment.get_upper() - adjustment.get_page_size()))
        return False

    def clear(self) -> None:
        self.buffer.set_text("")
        self._append(T("terminal.hint"), "info")

    # ------------------------------------------------------------- état tâche
    def begin(self, title: str) -> None:
        self.title.set_label(title)
        self.title.set_tooltip_text(title)
        self.spinner.set_visible(True)
        self.spinner.start()
        self.stop_button.set_sensitive(True)
        self.progress.set_visible(True)
        self._start_pulse()

    def set_fraction(self, fraction: float | None) -> bool:
        """Fraction 0..1 pour un téléchargement ; ``None`` = barre indéterminée."""
        if fraction is None:
            self._start_pulse()
            return False
        self._stop_pulse()
        self.progress.pulse()
        self.progress.set_fraction(max(0.0, min(1.0, float(fraction))))
        return False

    def end(self, ok: bool = True) -> None:
        self._stop_pulse()
        self.spinner.stop()
        self.spinner.set_visible(False)
        self.stop_button.set_sensitive(False)
        self.progress.set_visible(False)
        self.progress.set_fraction(0.0)
        self.title.set_label(T("terminal.title"))
        self.title.set_tooltip_text(None)

    def _start_pulse(self) -> None:
        if self._pulsing:
            return
        self._pulsing = True
        if not self._pulse_source:
            self._pulse_source = GLib.timeout_add(120, self._pulse_tick)

    def _stop_pulse(self) -> None:
        self._pulsing = False
        if self._pulse_source:
            GLib.source_remove(self._pulse_source)
            self._pulse_source = 0

    def _pulse_tick(self) -> bool:
        if not self._pulsing:
            self._pulse_source = 0
            return False
        self.progress.pulse()
        try:
            self.window.global_bar.pulse()
        except AttributeError:
            pass
        return True
