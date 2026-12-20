"""Page Système : menu de catégories (infos, services, journal, pare-feu,
heure, nettoyage, noyau et micrologiciel, paquets RPM)."""

from __future__ import annotations

import platform
import shlex
import shutil
import socket

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import net, paths  # noqa: E402
from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402


def _os_name() -> str:
    try:
        with open("/etc/os-release", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system() or "Linux"


def _gib(value: float) -> str:
    return f"{value / (1024 ** 3):.1f} Gio"


def _disk_row() -> Adw.ActionRow:
    try:
        usage = shutil.disk_usage("/")
        used, total = usage.used, usage.total
        fraction = used / total if total else 0.0
        text = T("system.disk_row_sub", free=_gib(usage.free), total=_gib(total), percent=int(fraction * 100))
    except OSError:
        fraction, text = 0.0, "—"
    row = common.row(T("system.disk_row"), text, "drive-harddisk-symbolic")
    bar = Gtk.ProgressBar(fraction=max(0.0, min(1.0, fraction)), valign=Gtk.Align.CENTER, width_request=150)
    row.add_suffix(bar)
    return row


def _memory_row() -> Adw.ActionRow:
    total_kb = available_kb = 0
    try:
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemTotal:"):
                    total_kb = int(line.split()[1])
                elif line.startswith("MemAvailable:"):
                    available_kb = int(line.split()[1])
    except (OSError, ValueError):
        pass
    if total_kb:
        used_kb = max(0, total_kb - available_kb)
        fraction = used_kb / total_kb
        used_gb, total_gb = used_kb / (1024 ** 2), total_kb / (1024 ** 2)
        text = T("system.mem_row_sub", used=f"{used_gb:.1f}", total=f"{total_gb:.1f}", percent=int(fraction * 100))
    else:
        fraction, text = 0.0, "—"
    row = common.row(T("system.mem_row"), text, "media-floppy-symbolic")
    bar = Gtk.ProgressBar(fraction=max(0.0, min(1.0, fraction)), valign=Gtk.Align.CENTER, width_request=150)
    row.add_suffix(bar)
    return row


def _info(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_info"), T("system.g_info_sub"))
    group.add(common.row(T("home.os"), _os_name(), "computer-symbolic"))
    group.add(common.row(T("home.kernel"), platform.release(), "application-x-firmware-symbolic"))
    group.add(common.row(T("system.hostname"), socket.gethostname(), "network-server-symbolic"))
    group.add(_disk_row())
    group.add(_memory_row())
    group.add(window.cmd_row("sys.hostnamectl", icon="dialog-information-symbolic"))
    group.add(window.cmd_row("sys.uname", icon="dialog-information-symbolic"))
    group.add(window.cmd_row("sys.disk", icon="drive-harddisk-symbolic"))
    group.add(window.cmd_row("sys.memory", icon="drive-harddisk-symbolic"))
    group.add(window.cmd_row("sys.uptime", icon="document-open-recent-symbolic"))
    page.add(group)
    return page


def _services(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_services"), T("system.g_services_sub"))
    service_entry = Gtk.Entry(
        placeholder_text=T("ph.service"), valign=Gtk.Align.CENTER, width_chars=18, max_width_chars=24
    )
    name_row = common.row(T("system.service_name"), T("system.service_name_sub"), "emblem-system-symbolic")
    name_row.add_suffix(service_entry)
    group.add(name_row)
    for cmd_id, icon, destructive in (
        ("sys.service-status", "dialog-information-symbolic", False),
        ("sys.service-start", "media-playback-start-symbolic", False),
        ("sys.service-restart", "view-refresh-symbolic", False),
        ("sys.service-stop", "media-playback-stop-symbolic", True),
        ("sys.service-enable", "emblem-ok-symbolic", False),
        ("sys.service-disable", "process-stop-symbolic", True),
    ):
        group.add(
            window.cmd_row(
                cmd_id, icon=icon, shared_entry=service_entry, param="service",
                entry_tip="<service>", destructive=destructive, confirm=destructive,
            )
        )
    group.add(window.cmd_row("sys.services-running", icon="view-list-symbolic"))
    group.add(window.cmd_row("sys.failed-units", icon="dialog-warning-symbolic"))
    page.add(group)
    return page


def _journal(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_journal"), T("system.g_journal_sub"))
    group.add(window.cmd_row("sys.failed-units", icon="dialog-warning-symbolic"))
    group.add(window.cmd_row("sys.errors-boot", icon="dialog-warning-symbolic"))
    group.add(window.cmd_row("sys.boot-log", icon="document-open-recent-symbolic"))
    page.add(group)
    return page


def _firewall(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_firewall"), T("system.g_firewall_sub"))
    group.add(window.cmd_row("sys.fw-state", icon="security-high-symbolic"))
    group.add(window.cmd_row("sys.fw-list", icon="view-list-symbolic"))
    group.add(window.cmd_row("sys.fw-reload", icon="view-refresh-symbolic", confirm=True))
    group.add(
        window.arg_row(
            "sys.fw-open-port", placeholder="8080/tcp", icon="list-add-symbolic", param="args",
            confirm=True, width_chars=14,
        )
    )
    page.add(group)
    return page


def _clock(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_clock"), T("system.g_clock_sub"))
    group.add(window.cmd_row("sys.timedatectl", icon="document-open-recent-symbolic"))
    group.add(window.cmd_row("sys.ntp-on", icon="emblem-synchronizing-symbolic", confirm=True))
    group.add(window.arg_row("sys.timezone", placeholder="Europe/Paris", icon="network-server-symbolic", confirm=True))
    page.add(group)
    return page


def _clean(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_clean"), T("system.g_clean_sub"))
    group.add(window.cmd_row("sys.cache-thumbnails", icon="edit-clear-all-symbolic", confirm=True))
    group.add(
        window.arg_row(
            "sys.journal-vacuum", placeholder="100M", default="100M", icon="edit-clear-all-symbolic",
            confirm=True, width_chars=8,
        )
    )
    group.add(window.cmd_row("dnf.clean-all", icon="edit-clear-all-symbolic", confirm=True))
    group.add(window.cmd_row("flatpak.uninstall-unused", icon="edit-clear-all-symbolic", confirm=True))
    page.add(group)
    return page


# Noyau Fedora adapté à la PlayStation 5 : adresse fixe, seul ce paquet est proposé.
KERNEL_URL = (
    "https://github.com/nexgen999/PS5-Fedora_Test_Build/releases/download/"
    "ps5-fedora-kernel-custom/ps5-fedora-kernel-custom.rpm"
)
KERNEL_NAME = "ps5-fedora-kernel-custom.rpm"


def _install_kernel(window) -> None:
    """Télécharge le noyau PS5 puis l'installe avec DNF (avec barre de progression)."""

    def worker(runner, journal, report):
        target_dir = paths.DOWNLOADS_DIR
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return False, str(exc)
        target = target_dir / KERNEL_NAME
        journal.emit(f"$ curl -L -o {shlex.quote(str(target))} {shlex.quote(KERNEL_URL)}", "cmd")
        journal.emit(T("system.kernel_downloading"), "info")

        def progress(done: int, total: int | None) -> None:
            if total:
                report(done / total, f"{done // 1024} Kio / {total // 1024} Kio")
            else:
                report(None, f"{done // 1024} Kio")

        try:
            written = net.download(KERNEL_URL, target, progress=progress)
        except net.NetError as exc:
            return False, str(exc)
        if written <= 0:
            return False, T("appimage.empty_file")
        journal.emit(T("system.kernel_installing"), "info")
        result = runner.run(["dnf", "install", "-y", str(target)], root=True)
        if not result.ok:
            return False, result.error or T("toast.failed", code=result.code)
        return True, T("system.kernel_done")

    window.run_job(T("system.kernel_installing"), worker)


def _kernel(window) -> Adw.PreferencesPage:
    """Noyau PS5 : version actuelle et installation du noyau adapté, uniquement."""
    page = common.preferences_page()
    group = common.group(T("system.g_kernel"), T("system.g_kernel_sub"))

    group.add(
        common.row(
            T("system.kernel_current"),
            T("system.kernel_current_sub", version=platform.release()),
            "application-x-firmware-symbolic",
        )
    )

    install_row = Adw.ActionRow()
    install_row.set_use_markup(False)
    install_row.set_title(T("system.kernel_install"))
    install_row.set_subtitle(T("system.kernel_install_sub"))
    install_row.add_prefix(Gtk.Image.new_from_icon_name("folder-download-symbolic"))
    button = common.text_button(T("action.install"), lambda: _ask_kernel(window), suggested=True)
    button.set_sensitive(has_tool("dnf"))
    install_row.add_suffix(button)
    group.add(install_row)

    url_row = common.row(T("system.kernel_url"), KERNEL_URL, "network-server-symbolic")
    url_row.set_subtitle_selectable(True)
    group.add(url_row)
    page.add(group)

    if not has_tool("dnf"):
        page.add(common.notice("dialog-warning-symbolic", T("error.tool_missing_body", tool="dnf", what="DNF")))
    return page


def _ask_kernel(window) -> None:
    common.confirm(
        window,
        T("system.kernel_confirm_title"),
        T("system.kernel_confirm_body", name=KERNEL_NAME),
        T("action.install"),
        lambda: _install_kernel(window),
        destructive=False,
    )


def _rpm(window) -> Adw.PreferencesPage:
    page = common.preferences_page()
    group = common.group(T("system.g_rpm"), T("system.g_rpm_sub"))
    group.add(window.cmd_row("rpm.list-all", icon="view-list-symbolic"))
    group.add(window.arg_row("rpm.query", placeholder=T("ph.package"), icon="system-search-symbolic"))
    group.add(window.arg_row("rpm.info", placeholder=T("ph.package"), icon="dialog-information-symbolic"))
    group.add(window.arg_row("rpm.files", placeholder=T("ph.package"), icon="text-x-generic-symbolic"))
    group.add(window.arg_row("rpm.owner", placeholder=T("ph.file_path"), icon="system-search-symbolic"))
    group.add(window.arg_row("rpm.verify-pkg", placeholder=T("ph.package"), icon="security-high-symbolic"))
    group.add(window.cmd_row("rpm.verify-all", icon="security-high-symbolic", confirm=True))
    page.add(group)
    return page


CATEGORIES: tuple[tuple[str, str, str, object], ...] = (
    ("dialog-information-symbolic", "system.g_info", "system.g_info_sub", _info),
    ("emblem-system-symbolic", "system.g_services", "system.g_services_sub", _services),
    ("dialog-warning-symbolic", "system.g_journal", "system.g_journal_sub", _journal),
    ("security-high-symbolic", "system.g_firewall", "system.g_firewall_sub", _firewall),
    ("document-open-recent-symbolic", "system.g_clock", "system.g_clock_sub", _clock),
    ("edit-clear-all-symbolic", "system.g_clean", "system.g_clean_sub", _clean),
    ("application-x-firmware-symbolic", "system.g_kernel", "system.g_kernel_sub", _kernel),
    ("system-software-install-symbolic", "system.g_rpm", "system.g_rpm_sub", _rpm),
)


def build(window) -> Adw.NavigationPage:
    cards = []
    for icon, title_key, sub_key, builder in CATEGORIES:
        def open_page(builder=builder, title_key=title_key, sub_key=sub_key) -> None:
            window.push_subpage(T(title_key), T("section.system"), builder)

        cards.append((icon, T(title_key), T(sub_key), open_page))
    return common.hub_page(window, T("section.system"), T("system.subtitle"), T("hub.intro"), cards)
