"""Page Système : informations visuelles, services, journal, pare-feu, heure,
nettoyage, noyau/micrologiciel et paquets RPM."""

from __future__ import annotations

import platform
import shutil
import socket

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from ..i18n import T  # noqa: E402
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


def build(window) -> Adw.NavigationPage:
    page = common.preferences_page()

    # ============================================================ informations
    info = common.group(T("system.g_info"), T("system.g_info_sub"))
    info.add(common.row(T("home.os"), _os_name(), "computer-symbolic"))
    info.add(common.row(T("home.kernel"), platform.release(), "application-x-firmware-symbolic"))
    info.add(common.row(T("system.hostname"), socket.gethostname(), "network-server-symbolic"))
    info.add(_disk_row())
    info.add(_memory_row())
    info.add(window.cmd_row("sys.hostnamectl", icon="dialog-information-symbolic"))
    info.add(window.cmd_row("sys.uname", icon="dialog-information-symbolic"))
    info.add(window.cmd_row("sys.disk", icon="drive-harddisk-symbolic"))
    info.add(window.cmd_row("sys.memory", icon="drive-harddisk-symbolic"))
    info.add(window.cmd_row("sys.uptime", icon="document-open-recent-symbolic"))
    page.add(info)

    # ================================================================ services
    services = common.group(T("system.g_services"), T("system.g_services_sub"))
    service_entry = Gtk.Entry(
        placeholder_text=T("ph.service"), valign=Gtk.Align.CENTER, width_chars=18, max_width_chars=24
    )
    name_row = common.row(T("system.service_name"), T("system.service_name_sub"), "emblem-system-symbolic")
    name_row.add_suffix(service_entry)
    services.add(name_row)
    services.add(
        window.cmd_row("sys.service-status", icon="dialog-information-symbolic", shared_entry=service_entry, param="service", entry_tip="<service>")
    )
    services.add(
        window.cmd_row("sys.service-start", icon="media-playback-start-symbolic", shared_entry=service_entry, param="service", entry_tip="<service>")
    )
    services.add(
        window.cmd_row("sys.service-restart", icon="view-refresh-symbolic", shared_entry=service_entry, param="service", entry_tip="<service>")
    )
    services.add(
        window.cmd_row(
            "sys.service-stop", icon="media-playback-stop-symbolic", shared_entry=service_entry, param="service",
            entry_tip="<service>", destructive=True, confirm=True,
        )
    )
    services.add(
        window.cmd_row("sys.service-enable", icon="emblem-ok-symbolic", shared_entry=service_entry, param="service", entry_tip="<service>")
    )
    services.add(
        window.cmd_row(
            "sys.service-disable", icon="process-stop-symbolic", shared_entry=service_entry, param="service",
            entry_tip="<service>", destructive=True, confirm=True,
        )
    )
    services.add(window.cmd_row("sys.services-running", icon="view-list-symbolic"))
    services.add(window.cmd_row("sys.failed-units", icon="dialog-warning-symbolic"))
    page.add(services)

    # =========================================================== journal / erreurs
    journal_group = common.group(T("system.g_journal"), T("system.g_journal_sub"))
    journal_group.add(window.cmd_row("sys.failed-units", icon="dialog-warning-symbolic"))
    journal_group.add(window.cmd_row("sys.errors-boot", icon="dialog-warning-symbolic"))
    journal_group.add(window.cmd_row("sys.boot-log", icon="document-open-recent-symbolic"))
    page.add(journal_group)

    # ================================================================== pare-feu
    firewall = common.group(T("system.g_firewall"), T("system.g_firewall_sub"))
    firewall.add(window.cmd_row("sys.fw-state", icon="security-high-symbolic"))
    firewall.add(window.cmd_row("sys.fw-list", icon="view-list-symbolic"))
    firewall.add(window.cmd_row("sys.fw-reload", icon="view-refresh-symbolic", confirm=True))
    firewall.add(
        window.arg_row(
            "sys.fw-open-port", placeholder="8080/tcp", icon="list-add-symbolic", param="args",
            confirm=True, width_chars=14,
        )
    )
    page.add(firewall)

    # ============================================================== date et heure
    clock = common.group(T("system.g_clock"), T("system.g_clock_sub"))
    clock.add(window.cmd_row("sys.timedatectl", icon="document-open-recent-symbolic"))
    clock.add(window.cmd_row("sys.ntp-on", icon="view-synchronize-symbolic", confirm=True))
    clock.add(window.arg_row("sys.timezone", placeholder="Europe/Paris", icon="network-server-symbolic", confirm=True))
    page.add(clock)

    # ================================================================= nettoyage
    clean = common.group(T("system.g_clean"), T("system.g_clean_sub"))
    clean.add(
        window.cmd_row("sys.cache-thumbnails", icon="edit-clear-all-symbolic", confirm=True)
    )
    clean.add(
        window.arg_row(
            "sys.journal-vacuum", placeholder="100M", default="100M", icon="edit-clear-all-symbolic",
            confirm=True, width_chars=8,
        )
    )
    clean.add(window.cmd_row("dnf.clean-all", icon="edit-clear-all-symbolic", confirm=True))
    clean.add(window.cmd_row("flatpak.uninstall-unused", icon="edit-clear-all-symbolic", confirm=True))
    page.add(clean)

    # ========================================================= noyau / micrologiciel
    kernel = common.group(T("system.g_kernel"), T("system.g_kernel_sub"))
    kernel.add(common.row(T("home.kernel"), platform.release(), "application-x-firmware-symbolic"))
    kernel.add(window.cmd_row("sys.firmware-refresh", icon="view-refresh-symbolic"))
    kernel.add(window.cmd_row("sys.firmware-updates", icon="software-update-available-symbolic"))
    kernel.add(window.cmd_row("sys.firmware-update", icon="folder-download-symbolic", confirm=True))
    kernel.add(window.cmd_row("sys.initramfs", icon="emblem-system-symbolic", destructive=True, confirm=True))
    page.add(kernel)

    # ====================================================================== RPM
    rpm = common.group(T("system.g_rpm"), T("system.g_rpm_sub"))
    rpm.add(window.cmd_row("rpm.list-all", icon="view-list-symbolic"))
    rpm.add(window.arg_row("rpm.query", placeholder=T("ph.package"), icon="system-search-symbolic"))
    rpm.add(window.arg_row("rpm.info", placeholder=T("ph.package"), icon="dialog-information-symbolic"))
    rpm.add(window.arg_row("rpm.files", placeholder=T("ph.package"), icon="text-x-generic-symbolic"))
    rpm.add(window.arg_row("rpm.owner", placeholder=T("ph.file_path"), icon="system-search-symbolic"))
    rpm.add(window.arg_row("rpm.verify-pkg", placeholder=T("ph.package"), icon="security-high-symbolic"))
    rpm.add(window.cmd_row("rpm.verify-all", icon="security-high-symbolic", confirm=True))
    page.add(rpm)

    return common.page(window, T("section.system"), page, T("system.subtitle"))
