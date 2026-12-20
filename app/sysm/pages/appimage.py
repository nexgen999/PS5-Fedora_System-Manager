"""AppImages : installer (fichier local ou lien), lancer, raccourci, supprimer.

Les AppImages sont stockées dans « ~/Applications » (configurable). Chaque
AppImage installée devient une tuile ; un clic ouvre sa page dédiée.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk, Pango  # noqa: E402

from .. import appimage, appimage_sources, net, paths  # noqa: E402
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

    # ------------------------------------------- dépôts d'AppImages (carte)
    sources_group = common.group(T("appimage.sources_title"), T("appimage.sources_sub"))
    sources_group.set_margin_start(18)
    sources_group.set_margin_end(18)
    manage_row = common.row(T("appimage.sources_manage"), T("appimage.sources_manage_sub"), "folder-download-symbolic")
    manage_row.add_suffix(
        common.text_button(
            T("appimage.source_manage"),
            lambda: window.push_subpage(T("appimage.sources_title"), T("section.appimage"), _sources),
        )
    )
    sources_group.add(manage_row)
    updates_row = common.row(T("appimage.updates_title"), T("appimage.updates_sub"), "software-update-available-symbolic")
    updates_row.add_suffix(
        common.text_button(
            T("action.check"),
            lambda: window.push_subpage(T("appimage.updates_title"), T("section.appimage"), _updates),
        )
    )
    sources_group.add(updates_row)
    sources_holder = Gtk.Box()
    sources_holder.set_margin_start(18)
    sources_holder.set_margin_end(18)
    sources_holder.append(sources_group)
    body.append(sources_holder)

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
    top.append(common.app_icon(info.icon or appimage_sources.custom_icon_for(info.path.name), info.name, 44))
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
    holder.append(common.app_icon(info.icon or appimage_sources.custom_icon_for(info.path.name), info.name, 72))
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


# ============================================================ dépôts d'AppImages


def _safe_asset_name(name: str) -> str:
    clean = appimage.SAFE_NAME.sub("_", (name or "").strip()) or "application.AppImage"
    if not clean.lower().endswith(".appimage"):
        clean = f"{clean}.AppImage"
    return clean


def _source_icon(source, size: int = 40) -> Gtk.Widget:
    if source.icon and Path(source.icon).is_file():
        return common.app_icon(source.icon, source.display_name(), size)
    image = Gtk.Image.new_from_icon_name("folder-download-symbolic")
    image.set_pixel_size(size)
    image.set_valign(Gtk.Align.CENTER)
    return image


def _download_asset(window, source, asset, dest: Path, replace: bool, done_cb=None) -> None:
    """Télécharge une AppImage depuis un dépôt (installation ou mise à jour)."""
    target_dir = paths.appimage_dir(window.config)

    def worker(runner, journal, report):
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return False, str(exc)
        journal.emit(f"$ curl -L -o {shlex.quote(str(dest))} {shlex.quote(asset.url)}", "cmd")
        total = asset.size or None

        def progress(written: int, size: int | None) -> None:
            size = size or total
            if size:
                report(written / size, f"{_fmt_kib(written)} / {_fmt_kib(size)}")
            else:
                report(None, _fmt_kib(written))

        backup: Path | None = None
        if replace and dest.is_file():
            try:
                backup = dest.with_name(dest.name + ".bak")
                shutil.copyfile(dest, backup)
            except OSError:
                backup = None
        try:
            net.download(asset.url, dest, progress=progress)
        except net.NetError as exc:
            if backup is not None:
                try:
                    shutil.copyfile(backup, dest)
                except OSError:
                    pass
            return False, T("appimage.download_failed", error=str(exc))
        finally:
            if backup is not None:
                try:
                    backup.unlink(missing_ok=True)
                except OSError:
                    pass
        if not appimage.is_elf(dest):
            if not replace:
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
        appimage_sources.set_installed(dest.name, source, asset)
        return (
            True,
            T("appimage.asset_updated_msg", name=dest.name) if replace else T("appimage.installed_msg", name=dest.name),
        )

    def finished(ok: bool, message: str) -> None:
        if done_cb is not None:
            done_cb(ok, message)

    window.run_job(T("appimage.updating") if replace else T("appimage.installing"), worker, on_done=finished)


def _sources(window):
    """Gestion des dépôts : ajouter, retirer, icône personnalisée, ouvrir les versions."""
    box = common.preferences_page()

    add_group = common.group(T("appimage.sources_add_title"), T("appimage.sources_add_sub"))
    entry = Gtk.Entry(
        placeholder_text=T("appimage.source_url_field"),
        hexpand=True,
        valign=Gtk.Align.CENTER,
        max_width_chars=42,
    )
    add_row = common.row(T("appimage.source_add_row"), T("appimage.source_add_row_sub"), "list-add-symbolic")
    add_row.add_suffix(entry)

    def add() -> None:
        try:
            appimage_sources.add_source(entry.get_text())
        except FileExistsError:
            window.toast(T("appimage.source_exists"))
            return
        except ValueError:
            window.toast(T("appimage.source_invalid_url"))
            entry.grab_focus()
            return
        window.toast(T("appimage.source_added"))
        window.refresh_current()

    entry.connect("activate", lambda *_: add())
    add_row.add_suffix(common.text_button(T("appimage.source_add"), add, suggested=True))
    add_group.add(add_row)
    box.add(add_group)

    sources = appimage_sources.list_sources()
    description = T("appimage.sources_list_sub", count=len(sources)) if sources else ""
    group = common.group(T("appimage.sources_list"), description)
    box.add(group)
    if not sources:
        group.add(
            common.empty_state("folder-download-symbolic", T("appimage.sources_empty"), T("appimage.sources_empty_sub"))
        )
        return box

    for source in sources:
        row = Adw.ActionRow()
        row.set_use_markup(False)
        row.set_title(source.display_name())
        provider = appimage_sources.PROVIDER_LABELS.get(source.provider, source.provider)
        row.set_subtitle(f"{provider} · {source.url}")
        row.add_prefix(_source_icon(source, 40))

        def open_assets(src=source) -> None:
            window.push_subpage(
                src.display_name(), T("section.appimage"), lambda w, item=src: _source_assets(w, item)
            )

        row.add_suffix(common.text_button(T("appimage.source_open"), open_assets))

        def choose_icon(src=source) -> None:
            def chosen(path: Path) -> None:
                if path.suffix.lower() not in (".png", ".svg", ".jpg", ".jpeg", ".webp"):
                    window.toast(T("appimage.icon_invalid"))
                    return
                if appimage_sources.set_source_icon(src.url, path):
                    window.toast(T("appimage.source_icon_done"))
                    window.refresh_current()

            window.choose_file(
                T("appimage.source_choose_icon"), chosen, ["*.png", "*.svg", "*.jpg", "*.jpeg", "*.webp"]
            )

        row.add_suffix(common.suffix_button("image-x-generic-symbolic", T("appimage.source_choose_icon"), choose_icon))

        def remove(src=source) -> None:
            def go() -> None:
                appimage_sources.remove_source(src.url)
                window.refresh_current()

            common.confirm(
                window,
                T("appimage.source_remove"),
                T("appimage.source_remove_body", name=src.display_name()),
                T("action.delete"),
                go,
                destructive=True,
            )

        row.add_suffix(common.suffix_button("user-trash-symbolic", T("appimage.source_remove"), remove, destructive=True))
        group.add(row)
    return box


def _source_assets(window, source):
    """AppImages publiées par un dépôt : installer, mettre à jour ou désinstaller."""
    box = common.preferences_page()
    group = common.group(source.display_name(), source.url)
    box.add(group)
    loading = common.row(T("appimage.source_loading"), "", "view-refresh-symbolic")
    group.add(loading)

    def fill(assets, error: str) -> bool:
        group.remove(loading)
        if error:
            group.add(
                common.empty_state("dialog-warning-symbolic", T("appimage.source_error", error=error), source.url)
            )
            return False
        if not assets:
            group.add(
                common.empty_state(
                    "folder-download-symbolic", T("appimage.source_no_versions"), T("appimage.source_no_versions_sub")
                )
            )
            return False
        directory = paths.appimage_dir(window.config)
        entries = appimage_sources.installed_entries()
        linked = {name: entry for name, entry in entries.items() if entry.get("source") == source.key()}
        for index, asset in enumerate(assets[:40]):
            row = Adw.ActionRow()
            row.set_use_markup(False)
            row.set_title(asset.name)
            meta = [part for part in (asset.tag, appimage.human_size(asset.size) if asset.size else "", asset.date[:10]) if part]
            row.set_subtitle(" · ".join(meta) or T("appimage.source_from"))
            row.add_prefix(_source_icon(source, 32))

            installed_name = ""
            installed_entry: dict = {}
            for name, entry in linked.items():
                if entry.get("asset") == asset.name:
                    installed_name, installed_entry = name, entry
                    break
            if not installed_name:
                candidate = directory / _safe_asset_name(asset.name)
                if candidate.is_file() and any(entry.get("asset") == asset.name for entry in linked.values()):
                    installed_name = candidate.name

            if installed_name and (directory / installed_name).is_file():
                if installed_entry.get("url") == asset.url:
                    row.add_suffix(common.pill(T("appimage.asset_installed"), "installed"))
                    target_file = installed_name

                    def uninstall(filename=target_file) -> None:
                        def go() -> None:
                            appimage_sources.remove_installed(filename)
                            window.run_cmd(
                                "appimage.remove",
                                path=str(paths.appimage_dir(window.config) / filename),
                                refresh=True,
                            )

                        common.confirm(
                            window,
                            T("appimage.source_uninstall"),
                            T("appimage.source_uninstall_body", name=filename),
                            T("action.uninstall"),
                            go,
                            destructive=True,
                        )

                    row.add_suffix(
                        common.suffix_button("user-trash-symbolic", T("action.uninstall"), uninstall, destructive=True)
                    )
                elif index == 0:
                    target_file = installed_name

                    def update(filename=target_file, item=asset) -> None:
                        _download_asset(
                            window, source, item, paths.appimage_dir(window.config) / filename, True,
                            done_cb=lambda ok, msg: window.refresh_current() if ok else None,
                        )

                    row.add_suffix(common.pill(T("appimage.asset_update_available"), "update"))
                    row.add_suffix(common.text_button(T("appimage.asset_update"), update, suggested=True))
                else:
                    row.add_suffix(common.pill(T("appimage.asset_older"), "muted"))
            else:
                def install(item=asset) -> None:
                    directory_now = paths.appimage_dir(window.config)
                    dest = appimage.unique_path(directory_now, _safe_asset_name(item.name))
                    _download_asset(
                        window, source, item, dest, False,
                        done_cb=lambda ok, msg: window.refresh_current() if ok else None,
                    )

                row.add_suffix(common.text_button(T("appimage.asset_install"), install, suggested=True))
            group.add(row)
        return False

    def worker() -> None:
        try:
            assets = appimage_sources.fetch_assets(source)
            error = ""
        except appimage_sources.SourceError as exc:
            assets, error = [], str(exc)
        GLib.idle_add(fill, assets, error)

    threading.Thread(target=worker, daemon=True).start()
    return box


def _updates(window):
    """Mises à jour des AppImages liées à un dépôt."""
    box = common.preferences_page()
    group = common.group(T("appimage.updates_title"), T("appimage.updates_checking"))
    box.add(group)
    loading = common.row(T("appimage.updates_checking"), "", "view-refresh-symbolic")
    group.add(loading)

    def fill(results) -> bool:
        group.remove(loading)
        if not results:
            group.set_description(T("appimage.updates_none_sub"))
            group.add(common.empty_state("emblem-ok-symbolic", T("appimage.updates_none"), T("appimage.updates_none_sub")))
            return False
        group.set_description(T("appimage.updates_found_sub", count=len(results)))
        for filename, entry, latest, source in results:
            row = Adw.ActionRow()
            row.set_use_markup(False)
            row.set_title(appimage.pretty_name(Path(filename).stem))
            row.set_subtitle(f"{entry.get('tag') or '—'}  →  {latest.tag or latest.name}")
            row.add_prefix(_source_icon(source, 32))

            def update(target=filename, item=latest, src=source) -> None:
                _download_asset(
                    window, src, item, paths.appimage_dir(window.config) / target, True,
                    done_cb=lambda ok, msg: window.refresh_current() if ok else None,
                )

            row.add_suffix(common.text_button(T("appimage.asset_update"), update, suggested=True))
            group.add(row)
        return False

    def worker() -> None:
        results = []
        directory = paths.appimage_dir(window.config)
        for filename, entry in appimage_sources.installed_entries().items():
            if not (directory / filename).is_file():
                continue
            source = appimage_sources.source_for(str(entry.get("source") or ""))
            if source is None:
                continue
            try:
                assets = appimage_sources.fetch_assets(source)
            except appimage_sources.SourceError:
                continue
            latest = appimage_sources.pick_asset(assets, str(entry.get("asset") or filename))
            if latest is None:
                continue
            changed = (latest.tag and latest.tag != entry.get("tag")) or latest.url != entry.get("url")
            if changed:
                results.append((filename, entry, latest, source))
        GLib.idle_add(fill, results)

    threading.Thread(target=worker, daemon=True).start()
    return box
