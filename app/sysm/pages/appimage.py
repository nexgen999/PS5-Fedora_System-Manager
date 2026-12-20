"""AppImages : installer (fichier local ou lien), lancer, raccourci, supprimer.

Les AppImages sont stockées dans « ~/Applications » (configurable). Chaque
AppImage installée devient une tuile ; un clic ouvre sa page dédiée.
"""

from __future__ import annotations

import os
import re
import shlex
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk, Pango  # noqa: E402

from .. import appimage, net, paths  # noqa: E402
from ..i18n import T  # noqa: E402
from . import common  # noqa: E402

URL_PATTERN = re.compile(r"^https?://\S+$")


def _fmt_kib(value: int) -> str:
    return f"{value // 1024} Kio"


# ==================================================================== page liste


def build(window) -> Adw.NavigationPage:
    directory = paths.appimage_dir(window.config)
    items = appimage.scan(directory)

    # Icônes manquantes : on essaie de les extraire de l'AppImage en arrière-plan.
    missing_icons = [item for item in items if not item.icon and item.executable]
    if missing_icons:
        def _extract_icons(all_items=missing_icons) -> None:
            for item in all_items:
                try:
                    appimage.extract_icon(item.path)
                except Exception:  # noqa: BLE001 - extraction facultative
                    pass
            GLib.idle_add(window.refresh_section)

        threading.Thread(target=_extract_icons, daemon=True).start()

    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    body.set_margin_top(12)
    body.set_margin_bottom(24)

    # ----------------------------------------------------------- ajout (carte)
    add_group = common.group(T("appimage.add_title"), T("appimage.add_sub"))
    add_group.set_margin_start(18)
    add_group.set_margin_end(18)

    file_row = common.row(T("appimage.add_file_title"), T("appimage.add_file_sub"), "document-open-symbolic")
    file_row.add_suffix(
        common.text_button(T("action.choose_file"), lambda: choose_local(), icon="document-open-symbolic")
    )
    add_group.add(file_row)

    link_row = Adw.ExpanderRow(title=T("appimage.add_url_title"), subtitle=T("appimage.add_url_sub"))
    link_row.add_prefix(Gtk.Image.new_from_icon_name("folder-download-symbolic"))
    url_entry = Adw.EntryRow(title=T("appimage.url_field"))
    name_entry = Adw.EntryRow(title=T("appimage.name_field"))
    for entry in (url_entry, name_entry):
        entry.set_show_apply_button(False)
    link_row.add_row(url_entry)
    link_row.add_row(name_entry)
    download_action = Adw.ActionRow(title=T("appimage.download_row"), subtitle=T("appimage.download_row_sub"))

    def start_download(*_args) -> None:
        url = url_entry.get_text().strip()
        custom = name_entry.get_text().strip()
        if not URL_PATTERN.match(url):
            window.toast(T("appimage.invalid_url"))
            url_entry.grab_focus()
            return
        install_from_url(url, custom)

    download_button = common.text_button(T("appimage.download_button"), start_download, suggested=True)
    download_action.add_suffix(download_button)
    link_row.add_row(download_action)
    url_entry.connect("entry-activated", lambda *_: start_download())
    add_group.add(link_row)

    holder = Gtk.Box()
    holder.set_margin_start(18)
    holder.set_margin_end(18)
    holder.append(add_group)
    body.append(holder)

    # ----------------------------------------------------------- tuiles
    heading = Gtk.Label(label=T("appimage.installed_title", count=len(items)), xalign=0)
    heading.add_css_class("heading")
    heading.set_margin_start(22)
    heading.set_margin_top(14)
    body.append(heading)

    if items:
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
        flow.set_margin_start(18)
        flow.set_margin_end(18)

        def on_activated(_flow, child) -> None:
            info = getattr(child, "info", None)
            _flow.unselect_all()
            if info is not None:
                window.open_appimage(info)

        flow.connect("child-activated", on_activated)
        for info in items:
            flow.append(_tile(info))
        body.append(flow)
    else:
        body.append(
            common.empty_state(
                "folder-download-symbolic", T("appimage.empty_title"), T("appimage.empty_sub", folder=str(directory))
            )
        )

    # ----------------------------------------------------------- worker commun
    def install_local(path) -> None:
        if not path.name.lower().endswith(".appimage"):
            window.toast(T("appimage.invalid_file"))
            return
        target_dir = paths.appimage_dir(window.config)

        def worker(runner, journal, report):
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                return False, str(exc)
            same = path.parent.resolve() == target_dir.resolve()
            dest = path if same else appimage.unique_path(target_dir, path.name)
            if not same:
                journal.emit(f"$ cp {shlex.quote(str(path))} {shlex.quote(str(dest))}", "cmd")
                try:
                    total = path.stat().st_size or 1
                    copied = 0
                    with path.open("rb") as source, dest.open("wb") as target:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            target.write(chunk)
                            copied += len(chunk)
                            report(copied / total, f"{_fmt_kib(copied)} / {_fmt_kib(total)}")
                except OSError as exc:
                    return False, str(exc)
            else:
                journal.emit(f"$ chmod +x {shlex.quote(str(dest))}", "cmd")
            if not appimage.is_elf(dest):
                if not same:
                    try:
                        dest.unlink(missing_ok=True)
                    except OSError:
                        pass
                return False, T("appimage.not_elf")
            try:
                os.chmod(dest, 0o755)
            except OSError as exc:
                return False, str(exc)
            appimage.extract_icon(dest)
            return True, T("appimage.installed_msg", name=dest.name)

        window.run_job(T("appimage.installing"), worker, on_done=lambda _ok, _message: window.refresh_current())

    def install_from_url(url: str, custom: str) -> None:
        target_dir = paths.appimage_dir(window.config)
        filename = appimage.filename_from_url(url, custom)

        def worker(runner, journal, report):
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                return False, str(exc)
            dest = appimage.unique_path(target_dir, filename)
            journal.emit(f"$ curl -L -o {shlex.quote(str(dest))} {shlex.quote(url)}", "cmd")
            journal.emit(T("appimage.downloading", name=dest.name), "info")

            def progress(done: int, total: int | None) -> None:
                if total:
                    report(done / total, f"{_fmt_kib(done)} / {_fmt_kib(total)}")
                else:
                    report(None, _fmt_kib(done))

            try:
                written = net.download(url, dest, progress=progress)
            except net.NetError as exc:
                return False, T("appimage.download_failed", error=str(exc))
            if written <= 0:
                return False, T("appimage.download_failed", error=T("appimage.empty_file"))
            if not appimage.is_elf(dest):
                try:
                    dest.unlink(missing_ok=True)
                except OSError:
                    pass
                return False, T("appimage.not_elf")
            try:
                os.chmod(dest, 0o755)
            except OSError as exc:
                return False, str(exc)
            appimage.extract_icon(dest)
            return True, T("appimage.installed_msg", name=dest.name)

        window.run_job(
            T("appimage.installing"), worker, on_done=lambda ok, _message: window.refresh_current() if ok else None
        )

    def choose_local() -> None:
        window.choose_file(T("appimage.add_file_title"), install_local, ["*.AppImage", "*.appimage"])

    return common.page(window, T("section.appimage"), common.scroller(body, 1040), T("appimage.subtitle"), refresh=window.refresh_section)


def _tile(info: appimage.AppImageInfo) -> Gtk.FlowBoxChild:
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
    top.append(common.app_icon(info.icon, info.name, 44))
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
    name = Gtk.Label(label=info.name, xalign=0)
    name.add_css_class("heading")
    name.set_ellipsize(Pango.EllipsizeMode.END)
    text.append(name)
    meta = Gtk.Label(label=f"{appimage.human_size(info.size)} · {info.path.name}", xalign=0)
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
    if info.executable:
        chips.append(common.pill(T("appimage.executable"), "ok"))
    else:
        chips.append(common.pill(T("appimage.not_executable"), "error"))
    if info.shortcut:
        chips.append(common.pill(T("appimage.shortcut_pill")))
    chips.append(Gtk.Box(hexpand=True))
    hint = Gtk.Label(label=T("apps.tile_hint"))
    hint.add_css_class("sysm-tile-hint")
    chips.append(hint)
    box.append(chips)

    child = Gtk.FlowBoxChild()
    child.set_child(box)
    child.info = info  # type: ignore[attr-defined]
    return child


# ================================================================== page détail


def _hero(info: appimage.AppImageInfo) -> tuple[Gtk.Widget, Gtk.Label, Gtk.Label, Gtk.Label]:
    """Bandeau AppImage : icone, nom, chemin et pastilles source / etat / raccourci."""
    card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
    card.add_css_class("sysm-hero-card")

    holder = Gtk.Box(valign=Gtk.Align.CENTER)
    holder.add_css_class("sysm-hero-icon")
    holder.append(common.app_icon(info.icon, info.name, 72))
    card.append(holder)

    texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True, valign=Gtk.Align.CENTER)
    title = Gtk.Label(label=info.name, xalign=0, wrap=True, lines=2)
    title.add_css_class("sysm-hero-title")
    texts.append(title)
    path_label = Gtk.Label(label=str(info.path), xalign=0)
    path_label.add_css_class("dim-label")
    path_label.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    path_label.set_tooltip_text(str(info.path))
    texts.append(path_label)

    chips = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=4)
    chips.append(common.pill(T("source.appimage")))
    exec_pill = common.pill("", "ok")
    chips.append(exec_pill)
    shortcut_pill = common.pill("")
    chips.append(shortcut_pill)
    size_pill = common.pill(appimage.human_size(info.size))
    chips.append(size_pill)
    texts.append(chips)
    card.append(texts)
    return card, exec_pill, shortcut_pill, size_pill


def _apply_hero_state(exec_pill: Gtk.Label, shortcut_pill: Gtk.Label, current: appimage.AppImageInfo) -> None:
    exec_pill.set_label(T("appimage.executable") if current.executable else T("appimage.not_executable"))
    for css in ("ok", "error"):
        exec_pill.remove_css_class(css)
    exec_pill.add_css_class("ok" if current.executable else "error")
    shortcut_pill.set_label(T("appimage.shortcut_pill") if current.shortcut else T("appimage.no_shortcut_pill"))
    shortcut_pill.remove_css_class("installed")
    if current.shortcut:
        shortcut_pill.add_css_class("installed")


def _info_rows(info: appimage.AppImageInfo) -> list[Adw.ActionRow]:
    rows: list[Adw.ActionRow] = []
    rows.append(common.row(T("detail.source"), T("source.appimage"), "system-software-install-symbolic"))
    rows.append(common.row(T("appimage.file_name"), info.path.name, "text-x-generic-symbolic"))
    rows.append(common.row(T("appimage.path_label"), str(info.path), "folder-symbolic"))
    rows.append(common.row(T("appimage.size"), appimage.human_size(info.size), "drive-harddisk-symbolic"))
    rows.append(
        common.row(
            T("appimage.state_label"),
            T("appimage.executable") if info.executable else T("appimage.not_executable"),
            "emblem-ok-symbolic" if info.executable else "dialog-warning-symbolic",
        )
    )
    rows.append(
        common.row(
            T("appimage.shortcut_file"),
            str(appimage.shortcut_file(info.path)) if info.shortcut else T("appimage.no_shortcut_pill"),
            "emblem-ok-symbolic" if info.shortcut else "text-x-generic-symbolic",
        )
    )
    return rows


def build_detail_info(window, info: appimage.AppImageInfo):
    """Contenu de la sous-page Informations d'une AppImage."""
    box = common.preferences_page()
    card, exec_pill, shortcut_pill, _size_pill = _hero(info)
    box.add(card)
    _apply_hero_state(exec_pill, shortcut_pill, info)
    group = common.group(T("detail.info_sub"), T("appimage.info_sub"))
    for row in _info_rows(info):
        group.add(row)
    box.add(group)
    return box


def build_detail(window, info: appimage.AppImageInfo) -> Adw.NavigationPage:
    directory = paths.appimage_dir(window.config)
    body = common.column(16)

    # ------------------------------------------------------------------- bandeau
    card, exec_pill, shortcut_pill, _size_pill = _hero(info)
    common.add(body, card, margin=6)

    # ------------------------------------------------------------------- gestion
    actions = common.group(T("appimage.manage"), T("appimage.manage_sub"))
    path_value = {"path": str(info.path)}

    actions.add(
        window.cmd_row(
            "appimage.run", fixed=path_value, icon="media-playback-start-symbolic", suggested=True,
            button=T("action.launch"),
        )
    )
    actions.add(
        window.cmd_row(
            "appimage.chmod", fixed=path_value, icon="emblem-system-symbolic", button=T("appimage.make_exec"),
            refresh=True,
        )
    )

    shortcut_row = common.row(T("appimage.shortcut_title"), T("appimage.shortcut_sub"), "emblem-ok-symbolic")
    shortcut_button = common.text_button("", lambda *_: toggle_shortcut(), suggested=False)
    shortcut_row.add_suffix(shortcut_button)
    actions.add(shortcut_row)

    actions.add(
        common.row(
            T("appimage.open_folder"),
            str(directory),
            "folder-symbolic",
            activatable=True,
            callback=lambda: common.open_folder(directory),
        )
    )
    actions.add(
        window.cmd_row(
            "appimage.remove", fixed=path_value, icon="user-trash-symbolic", destructive=True, confirm=True,
            button=T("action.delete"), on_done=lambda _result: leave(),
        )
    )
    common.add(body, actions)

    hint = Gtk.Label(label=T("detail.terminal_hint"), wrap=True, xalign=0)
    hint.add_css_class("caption")
    hint.add_css_class("dim-label")
    hint.set_margin_start(6)
    hint.set_margin_end(6)
    hint.set_margin_top(4)
    body.append(hint)

    state = {"info": info}

    def refresh() -> None:
        fresh = next((item for item in appimage.scan(directory) if item.path == info.path), None)
        if fresh is None:
            leave()
            return
        state["info"] = fresh
        apply_state(fresh)

    def apply_state(current: appimage.AppImageInfo) -> None:
        _apply_hero_state(exec_pill, shortcut_pill, current)
        shortcut_button.set_label(T("appimage.shortcut_remove") if current.shortcut else T("appimage.shortcut_create"))

    def toggle_shortcut() -> None:
        current = state["info"]
        try:
            if current.shortcut:
                appimage.remove_shortcut(current.path)
                window.toast(T("appimage.shortcut_removed"))
            else:
                icon = appimage.extract_icon(current.path) or "application-x-executable"
                target = appimage.write_shortcut(current.path, current.name, icon)
                window.toast(T("appimage.shortcut_created", file=target.name))
        except OSError as exc:
            window.toast(str(exc))
        refresh()

    def leave() -> None:
        window.pop_to_root()
        window.refresh_current()

    def open_info(*_args) -> None:
        current = state["info"]
        window.nav.push(
            common.subpage(
                window, T("detail.info_title"), current.name, build_detail_info(window, current),
                builder=lambda w, it=current: build_detail_info(w, it),
            )
        )

    info_button = Gtk.Button(
        icon_name="dialog-information-symbolic",
        tooltip_text=T("detail.info_button"),
        valign=Gtk.Align.CENTER,
    )
    info_button.connect("clicked", open_info)

    apply_state(info)
    return common.page(
        window, info.name, common.scroller(body, 900), T("section.appimage"),
        end_widgets=[info_button], refresh=refresh,
    )
