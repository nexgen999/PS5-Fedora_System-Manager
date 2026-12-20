"""Accueil : identité de l'application, mises à jour et réglages en onglets.

Même mise en page que PS5 Fedora - Gaming Center : bandeau (logo, nom,
version), puis trois onglets « Informations », « Mises à jour » et « Réglages ».
"""

from __future__ import annotations

import os
import platform
import shutil
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk  # noqa: E402

from .. import i18n, packages, paths, runner as runner_module  # noqa: E402
from ..i18n import T  # noqa: E402
from ..theme import ACCENT_ORDER, ThemeSync  # noqa: E402
from . import common  # noqa: E402

THEME_MODES = ("system", "light", "dark")
DENSITIES = ("comfortable", "compact")
TOOLS = ("dnf", "flatpak", "pacman")


def _fmt_size(value: float) -> str:
    """Taille lisible : Go, Mo, Ko."""
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if value < 1024 or unit == "To":
            return f"{value:.0f} {unit}" if unit == "o" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} To"


def _memory_text() -> str:
    try:
        info: dict[str, int] = {}
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 2:
                info[parts[0].rstrip(":")] = int(parts[1])
        total = info.get("MemTotal", 0) * 1024
        available = info.get("MemAvailable", info.get("MemFree", 0)) * 1024
        used = max(0, total - available)
        if total <= 0:
            return "—"
        return T("home.memory_value", used=_fmt_size(used), total=_fmt_size(total))
    except (OSError, ValueError):
        return "—"


def _disk_text() -> str:
    try:
        usage = shutil.disk_usage("/")
        return T("home.disk_value", free=_fmt_size(usage.free), total=_fmt_size(usage.total))
    except OSError:
        return "—"


def _os_name() -> str:
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system() or "Linux"


def build(window) -> Adw.NavigationPage:
    stack = Adw.ViewStack()
    pages = (
        ("info", "home.tab.info", "dialog-information-symbolic", _information(window)),
        ("updates", "home.tab.updates", "software-update-available-symbolic", _updates(window)),
        ("settings", "home.tab.settings", "emblem-system-symbolic", _settings(window)),
    )
    for name, label_key, icon, content in pages:
        page = stack.add_titled(common.scroller(content), name, T(label_key))
        try:
            page.set_icon_name(icon)
        except AttributeError:  # Libadwaita < 1.2
            pass
    try:
        stack.set_visible_child_name(os.environ.get("PS5SM_HOME_TAB") or window.home_tab or "info")
    except (AttributeError, TypeError):
        pass

    def on_tab(_stack, _param) -> None:
        name = stack.get_visible_child_name()
        if name:
            window.home_tab = name

    stack.connect("notify::visible-child", on_tab)

    switcher = Adw.ViewSwitcher(stack=stack)
    switcher.set_policy(Adw.ViewSwitcherPolicy.WIDE)
    switcher.set_halign(Gtk.Align.CENTER)
    bar = Gtk.Box(halign=Gtk.Align.CENTER)
    bar.set_margin_bottom(10)
    bar.append(switcher)

    top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    top.append(_hero())
    top.append(bar)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    outer.append(common.clamp(top))
    outer.append(stack)
    return common.page(window, T("section.home"), outer)


# ---------------------------------------------------------------------- bandeau


def _hero() -> Gtk.Widget:
    """Logo, nom et version centrés."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.set_halign(Gtk.Align.CENTER)
    box.set_margin_top(18)
    box.set_margin_bottom(10)

    icon_file = paths.ICONS_DIR / "128" / f"{paths.APP_SLUG}.png"
    if icon_file.is_file():
        image = Gtk.Image.new_from_file(str(icon_file))
        image.set_pixel_size(72)
        image.set_halign(Gtk.Align.CENTER)
        box.append(image)

    title = Gtk.Label(label=paths.APP_NAME, halign=Gtk.Align.CENTER, justify=Gtk.Justification.CENTER)
    title.add_css_class("sysm-hero-title")
    box.append(title)

    subtitle = Gtk.Label(
        label=T("home.hero_sub", version=paths.APP_VERSION),
        halign=Gtk.Align.CENTER,
        justify=Gtk.Justification.CENTER,
        wrap=True,
    )
    subtitle.add_css_class("caption")
    subtitle.add_css_class("dim-label")
    box.append(subtitle)
    return box


# ----------------------------------------------------------------- informations


def _information(window) -> Gtk.Widget:
    box = common.column()

    about = common.group(T("home.app"), T("home.app_sub"))
    about.add(common.row(T("manager.version"), paths.APP_VERSION, "software-update-available-symbolic"))
    update = window.app_update
    about.add(
        common.row(
            T("manager.available"),
            T("manager.update_found", version=update.version)
            if update and update.available
            else T("manager.up_to_date"),
            "software-update-available-symbolic",
        )
    )
    about.add(
        common.row(
            T("home.changelog_title"),
            T("home.changelog_row_sub", version=paths.APP_VERSION),
            "document-open-recent-symbolic",
            activatable=True,
            callback=window.open_changelog,
        )
    )
    about.add(
        common.row(
            T("home.repo_row"),
            T("home.repo_row_sub"),
            "web-browser-symbolic",
            activatable=True,
            callback=lambda: common.open_url(paths.REPO_URL),
        )
    )
    common.add(box, about)

    common.add(box, _system_updates_group(window))

    state = common.group(T("home.state"), T("home.state_sub"))
    state.add(common.row(T("home.os"), _os_name(), "computer-symbolic"))
    state.add(common.row(T("home.kernel"), platform.release(), "application-x-firmware-symbolic"))
    state.add(common.row(T("home.disk"), _disk_text(), "drive-harddisk-symbolic"))
    state.add(common.row(T("home.memory"), _memory_text(), "computer-symbolic"))
    tool_icons = ("system-software-install-symbolic", "application-x-addon-symbolic", "system-run-symbolic")
    for tool, key, icon in zip(TOOLS, ("tool.dnf", "tool.flatpak", "tool.pacman"), tool_icons):
        installed = runner_module.has_tool(tool)
        row = common.row(T(key), T("tool.present") if installed else T("tool.absent"), icon)
        row.add_suffix(
            common.pill(T("state.installed") if installed else T("state.absent"), "ok" if installed else "muted")
        )
        state.add(row)
    common.add(box, state)

    quick = common.group(T("home.quick"), T("home.quick_sub"))
    quick.add(
        common.row(
            T("home.quick_search"),
            T("home.quick_search_sub"),
            "system-search-symbolic",
            activatable=True,
            callback=lambda: window.select_section("apps"),
        )
    )
    quick.add(window.cmd_row("dnf.check-update", icon="software-update-available-symbolic"))
    quick.add(
        window.cmd_row(
            "dnf.upgrade", icon="folder-download-symbolic", suggested=True, button=T("action.update_all")
        )
    )
    quick.add(
        window.cmd_row(
            "flatpak.update-all",
            icon="application-x-addon-symbolic",
            button=T("action.update_all"),
        )
    )
    common.add(box, quick)

    common.add(box, _activity_group(window))

    maintenance = common.group(T("home.maintenance"), T("home.maintenance_sub"))
    uninstall_row = common.row(T("manager.uninstall_app"), T("manager.uninstall_app_sub"), "user-trash-symbolic")
    uninstall_row.add_suffix(
        common.suffix_button(
            "user-trash-symbolic",
            T("action.uninstall"),
            window.confirm_uninstall_self,
            destructive=True,
        )
    )
    maintenance.add(uninstall_row)
    common.add(box, maintenance)
    return box


def _system_updates_group(window) -> Adw.PreferencesGroup:
    """Tableau de bord des mises a jour systeme : compter puis tout installer."""
    group = common.group(T("home.sys_updates"), T("home.sys_updates_sub"))
    cached = getattr(window, "system_updates_result", None)

    avail_row = common.row(T("home.sys_available"), "", "software-update-available-symbolic")
    check_button = common.text_button(T("action.check"), lambda: check())
    avail_row.add_suffix(check_button)
    group.add(avail_row)

    all_row = common.row(T("home.sys_update_all"), T("home.sys_update_all_sub"), "folder-download-symbolic")
    all_row.add_suffix(common.text_button(T("action.update_all"), lambda: update_all(), suggested=True))
    group.add(all_row)

    def show_counts(dnf_count: int, flatpak_count: int) -> None:
        total = dnf_count + flatpak_count
        if total == 0:
            avail_row.set_subtitle(T("home.sys_up_to_date"))
        elif dnf_count and flatpak_count:
            avail_row.set_subtitle(T("home.sys_counts_both", dnf=dnf_count, flatpak=flatpak_count))
        elif dnf_count:
            avail_row.set_subtitle(T("home.sys_counts_dnf", dnf=dnf_count))
        else:
            avail_row.set_subtitle(T("home.sys_counts_flatpak", flatpak=flatpak_count))

    if cached is not None:
        show_counts(*cached)
    else:
        avail_row.set_subtitle(T("home.sys_not_checked"))

    def check() -> None:
        avail_row.set_subtitle(T("home.sys_checking"))
        check_button.set_sensitive(False)

        def worker() -> None:
            try:
                counts = packages.system_updates(window.runner)
            except Exception:  # noqa: BLE001 - outil absent ou sortie illisible
                counts = None
            GLib.idle_add(done, counts)

        def done(counts) -> bool:
            check_button.set_sensitive(True)
            if counts is None:
                avail_row.set_subtitle(T("home.sys_check_failed"))
            else:
                window.system_updates_result = counts
                show_counts(*counts)
            return False

        threading.Thread(target=worker, daemon=True).start()

    def update_all() -> None:
        def worker(runner, journal, report):
            steps = []
            if runner_module.has_tool("dnf"):
                steps.append((["dnf", "upgrade", "-y"], True, "DNF"))
            if runner_module.has_tool("flatpak"):
                steps.append((["flatpak", "update", "-y"], False, "Flatpak"))
            if not steps:
                return False, T("error.tool_missing", tool="dnf")
            failed: list[str] = []
            for index, (argv, root, name) in enumerate(steps):
                report(index / len(steps), name)
                result = runner.run(argv, root=root)
                if not result.ok and not result.cancelled:
                    failed.append(name)
            if failed:
                return False, T("home.sys_update_failed", tools=", ".join(failed))
            return True, T("home.sys_updated")

        def finished(ok: bool, message: str) -> None:
            if ok:
                window._record_activity(T("home.sys_update_all"))
                window.system_updates_result = (0, 0)
            window.refresh_current()

        window.run_job(T("home.sys_updating"), worker, on_done=finished)

    return group


def _activity_group(window) -> Adw.PreferencesGroup:
    """Journal des dernieres actions reussies (installer, desinstaller, mettre a jour)."""
    group = common.group(T("home.activity"), T("home.activity_sub"))
    entries = list(reversed(getattr(window, "activity", [])[-8:]))
    if not entries:
        group.add(common.row(T("home.activity_empty"), T("home.activity_empty_sub"), "document-open-recent-symbolic"))
        return group
    for entry in entries:
        group.add(common.row(str(entry.get("title", "")), str(entry.get("time", "")), "emblem-ok-symbolic"))
    return group


# ------------------------------------------------------------------ mises à jour


def _updates(window) -> Gtk.Widget:
    box = common.column()

    app_group = common.group(T("home.updates"), T("home.updates_app_sub"))
    app_group.add(common.row(T("manager.version"), paths.APP_VERSION, "software-update-available-symbolic"))
    update = window.app_update
    app_group.add(
        common.row(
            T("manager.available"),
            T("manager.update_found", version=update.version)
            if update and update.available
            else T("manager.up_to_date"),
            "software-update-available-symbolic",
        )
    )
    check_row = common.row(T("manager.check"), T("manager.check_sub"), "view-refresh-symbolic")
    check_row.add_suffix(common.text_button(T("action.check"), window.check_app_update, suggested=True))
    app_group.add(check_row)
    update_row = common.row(T("manager.update_app"), T("manager.update_app_sub"), "folder-download-symbolic")
    update_row.add_suffix(common.text_button(T("action.update"), window.update_app, suggested=True))
    app_group.add(update_row)
    common.add(box, app_group)

    system_group = common.group(T("home.updates_system"), T("home.updates_system_sub"))
    system_group.add(window.cmd_row("dnf.check-update", icon="software-update-available-symbolic"))
    system_group.add(
        window.cmd_row("dnf.upgrade", icon="folder-download-symbolic", suggested=True, button=T("action.update_all"))
    )
    system_group.add(window.cmd_row("dnf.upgrade-security", icon="security-high-symbolic"))
    system_group.add(window.cmd_row("dnf.upgrade-refresh", icon="view-refresh-symbolic"))
    system_group.add(window.cmd_row("flatpak.update-all", icon="application-x-addon-symbolic"))
    system_group.add(window.cmd_row("pacman.sync-upgrade", icon="system-run-symbolic"))
    common.add(box, system_group)
    return box


# ----------------------------------------------------------------------- réglages


def _index(codes: tuple[str, ...], value: str) -> int:
    return codes.index(value) if value in codes else 0


def _settings(window) -> Gtk.Widget:
    box = common.column()
    common.add(box, _appearance_group(window))
    common.add(box, _general_group(window))
    return box


def _appearance_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("home.appearance"), T("home.appearance_sub"))

    theme_row = common.row(T("home.theme"), T("home.theme_sub"))
    theme_row.add_suffix(
        common.dropdown(
            [T(f"theme.{mode}") for mode in THEME_MODES],
            _index(THEME_MODES, str(window.config.get("theme") or "system")),
            lambda index: window.set_config("theme", THEME_MODES[index]),
        )
    )
    group.add(theme_row)

    accents = ("system", *ACCENT_ORDER)
    accent_row = common.row(T("home.accent"), T("home.accent_sub"))
    accent_row.add_suffix(
        common.dropdown(
            [T(f"accent.{name}") for name in accents],
            _index(accents, str(window.config.get("accent") or "system")),
            lambda index: window.set_config("accent", accents[index]),
        )
    )
    group.add(accent_row)

    animations_row = common.row(T("home.animations"), T("home.animations_sub"))
    animations_row.add_suffix(
        common.switch(
            bool(window.config.get("animations", True)),
            lambda active: window.set_config("animations", active),
        )
    )
    group.add(animations_row)

    density_row = common.row(T("home.density"), T("home.density_sub"))
    density_row.add_suffix(
        common.dropdown(
            [T(f"density.{name}") for name in DENSITIES],
            _index(DENSITIES, str(window.config.get("density") or "comfortable")),
            lambda index: window.set_config("density", DENSITIES[index]),
        )
    )
    group.add(density_row)
    return group


def _general_group(window) -> Adw.PreferencesGroup:
    group = common.group(T("home.settings"))

    languages = i18n.available_languages()
    codes = list(languages)
    current = str(window.config.get("language", "fr"))
    language_row = common.row(T("manager.language"), T("manager.language_sub"))
    language_row.add_suffix(
        common.dropdown(
            [languages[code] for code in codes],
            _index(tuple(codes), current),
            lambda index: window.set_language(codes[index]),
        )
    )
    group.add(language_row)

    terminal_row = common.row(T("manager.terminal"), T("manager.terminal_sub"))
    terminal_row.add_suffix(
        common.switch(
            bool(window.config.get("terminal_open", True)),
            lambda active: window.set_config("terminal_open", active),
        )
    )
    group.add(terminal_row)

    check_row = common.row(T("manager.auto_check"), T("manager.auto_check_sub"))
    check_row.add_suffix(
        common.switch(
            bool(window.config.get("check_updates", True)),
            lambda active: window.set_config("check_updates", active),
        )
    )
    group.add(check_row)

    auto_row = common.row(T("home.auto_update"), T("home.auto_update_sub"))
    auto_row.add_suffix(
        common.switch(
            bool(window.config.get("auto_update", True)),
            lambda active: window.set_config("auto_update", active),
        )
    )
    group.add(auto_row)
    return group


# Le thème global est aussi accessible ici pour les pages qui en ont besoin.
__all__ = ["build", "ThemeSync"]
