"""Dépôts : gestion visuelle des dépôts RPM (DNF) et des dépôts Flatpak.

- lister chaque dépôt dans une carte ;
- l'activer ou le désactiver avec un interrupteur ;
- ajouter un dépôt (URL d'un fichier .repo, formulaire manuel, ou remote Flatpak) ;
- supprimer un dépôt (avec confirmation).
"""

from __future__ import annotations

import re

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from .. import packages, paths, runner as runner_module  # noqa: E402
from ..i18n import T  # noqa: E402
from ..runner import has_tool  # noqa: E402
from . import common  # noqa: E402

ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
URL_PATTERN = re.compile(r"^https?://\S+$")


def build(window) -> Adw.NavigationPage:
    page = common.preferences_page()
    runner = window.runner
    dnf_ok = has_tool("dnf")
    flatpak_ok = has_tool("flatpak")
    is_dnf5 = packages.dnf5(runner) if dnf_ok else True

    # ================================================================ DNF / RPM
    dnf_group = common.group(T("repos.dnf_title"), T("repos.dnf_sub"))

    if not dnf_ok:
        dnf_group.add(
            common.row(T("error.tool_missing_row", tool="dnf"), T("repos.dnf_missing_sub"), "dialog-warning-symbolic")
        )
    else:
        add_id = "repo.dnf-add-url" if is_dnf5 else "repo.dnf-add-url4"
        dnf_group.add(
            window.arg_row(
                add_id,
                param="url",
                placeholder="https://exemple.org/mon-depot.repo",
                icon="list-add-symbolic",
                button=T("action.add"),
                confirm=True,
                refresh=True,
                width_chars=28,
            )
        )

        # ------------------------------------------- formulaire manuel (dépliant)
        manual = Adw.ExpanderRow(title=T("repos.manual_title"), subtitle=T("repos.manual_sub"))
        manual.add_prefix(Gtk.Image.new_from_icon_name("list-add-symbolic"))
        id_entry = Adw.EntryRow(title=T("repos.field_id"))
        name_entry = Adw.EntryRow(title=T("repos.field_name"))
        url_entry = Adw.EntryRow(title=T("repos.field_url"))
        gpg_row = Adw.SwitchRow(title=T("repos.field_gpg"), subtitle=T("repos.field_gpg_sub"), active=True)
        for entry in (id_entry, name_entry, url_entry):
            entry.set_show_apply_button(False)
        manual.add_row(id_entry)
        manual.add_row(name_entry)
        manual.add_row(url_entry)
        manual.add_row(gpg_row)
        manual_action = Adw.ActionRow(title=T("repos.manual_action"), subtitle=T("repos.manual_action_sub"))
        add_button = common.text_button(T("action.add"), lambda *_: add_manual(), suggested=True)
        manual_action.add_suffix(add_button)
        manual.add_row(manual_action)
        dnf_group.add(manual)

        dnf_group.add(window.cmd_row("repo.dnf-list", icon="view-list-symbolic"))
        dnf_group.add(window.cmd_row("repo.dnf-refresh", icon="view-refresh-symbolic", confirm=True))

        repos = packages.read_dnf_repos()
        if not repos:
            dnf_group.add(common.row(T("repos.none_title"), T("repos.none_sub"), "network-offline-symbolic"))
        for repo in repos:
            subtitle = f"{repo.id} · {repo.url}"
            if not repo.enabled:
                subtitle += " · " + T("repos.disabled")
            row = common.row(repo.name, subtitle, "network-server-symbolic")
            row.set_subtitle_selectable(True)

            def make_toggle(target=repo, is_five=is_dnf5):
                switch = Gtk.Switch(active=target.enabled, valign=Gtk.Align.CENTER, tooltip_text=T("repos.toggle_tip"))

                def on_toggle(widget, _param) -> None:
                    active = bool(widget.get_active())
                    if is_five:
                        cmd_id = "repo.dnf-enable" if active else "repo.dnf-disable"
                    else:
                        cmd_id = "repo.dnf-enable4" if active else "repo.dnf-disable4"
                    if not window.run_cmd(cmd_id, id=target.id, refresh=True):
                        widget.set_active(target.enabled)

                switch.connect("notify::active", on_toggle)
                return switch

            row.add_suffix(make_toggle())
            row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic", T("repos.delete_tip"), lambda target=repo: ask_delete(target)
                )
            )
            dnf_group.add(row)

    page.add(dnf_group)

    # ================================================================ Flatpak
    fp_group = common.group(T("repos.flatpak_title"), T("repos.flatpak_sub"))
    if not flatpak_ok:
        fp_group.add(
            common.row(T("error.tool_missing_row", tool="flatpak"), T("repos.flatpak_missing_sub"), "dialog-warning-symbolic")
        )
    else:
        fp_group.add(window.cmd_row("repo.flatpak-add-flathub", icon="list-add-symbolic"))

        fp_manual = Adw.ExpanderRow(title=T("repos.fp_manual_title"), subtitle=T("repos.fp_manual_sub"))
        fp_manual.add_prefix(Gtk.Image.new_from_icon_name("list-add-symbolic"))
        fp_name_entry = Adw.EntryRow(title=T("repos.fp_field_name"))
        fp_url_entry = Adw.EntryRow(title=T("repos.fp_field_url"))
        for entry in (fp_name_entry, fp_url_entry):
            entry.set_show_apply_button(False)
        fp_manual.add_row(fp_name_entry)
        fp_manual.add_row(fp_url_entry)
        fp_action = Adw.ActionRow(title=T("repos.fp_manual_action"), subtitle=T("repos.fp_manual_action_sub"))

        def add_remote(*_args) -> None:
            name = fp_name_entry.get_text().strip()
            url = fp_url_entry.get_text().strip()
            if not ID_PATTERN.match(name):
                window.toast(T("repos.invalid_name"))
                fp_name_entry.grab_focus()
                return
            if not URL_PATTERN.match(url):
                window.toast(T("repos.invalid_url"))
                fp_url_entry.grab_focus()
                return
            window.run_cmd("repo.flatpak-add", name=name, url=url, refresh=True)

        fp_action.add_suffix(common.text_button(T("action.add"), add_remote, suggested=True))
        fp_manual.add_row(fp_action)
        fp_group.add(fp_manual)

        fp_group.add(window.cmd_row("repo.flatpak-remotes", icon="view-list-symbolic"))

        remotes = packages.read_flatpak_remotes(runner)
        if not remotes:
            fp_group.add(common.row(T("repos.fp_none_title"), T("repos.fp_none_sub"), "network-offline-symbolic"))
        for remote in remotes:
            subtitle = remote.url
            if not remote.enabled:
                subtitle += " · " + T("repos.disabled")
            row = common.row(remote.name, subtitle, "network-server-symbolic")
            row.set_subtitle_selectable(True)

            def make_remote_toggle(target=remote):
                switch = Gtk.Switch(active=target.enabled, valign=Gtk.Align.CENTER, tooltip_text=T("repos.toggle_tip"))

                def on_toggle(widget, _param) -> None:
                    active = bool(widget.get_active())
                    cmd_id = "repo.flatpak-enable" if active else "repo.flatpak-disable"
                    if not window.run_cmd(cmd_id, name=target.name, refresh=True):
                        widget.set_active(target.enabled)

                switch.connect("notify::active", on_toggle)
                return switch

            row.add_suffix(make_remote_toggle())
            row.add_suffix(
                common.suffix_button(
                    "user-trash-symbolic",
                    T("repos.delete_tip"),
                    lambda target=remote: window.run_cmd(
                        "repo.flatpak-delete", name=target.name, confirm=True, refresh=True
                    ),
                )
            )
            fp_group.add(row)

    page.add(fp_group)

    # ================================================================== actions
    def add_manual() -> None:
        repo_id = id_entry.get_text().strip()
        name = name_entry.get_text().strip() or repo_id
        url = url_entry.get_text().strip()
        if not ID_PATTERN.match(repo_id):
            window.toast(T("repos.invalid_id"))
            id_entry.grab_focus()
            return
        if not URL_PATTERN.match(url):
            window.toast(T("repos.invalid_url"))
            url_entry.grab_focus()
            return
        target = paths.YUM_REPOS_DIR / f"{repo_id}.repo"
        content = packages.repo_file_content(repo_id, name, url, bool(gpg_row.get_active()))

        def worker(runner_ref, journal, report):
            result = runner_ref.write(target, content, root=True)
            if result.ok:
                return True, T("repos.added_msg", name=name, file=str(target))
            return False, result.error

        window.run_job(T("repos.adding"), worker, on_done=lambda ok, _message: window.refresh_current() if ok else None)

    def ask_delete(repo: packages.Repo) -> None:
        remaining = packages.repo_file_without(repo.file, repo.id)

        def go() -> None:
            def worker(runner_ref, journal, report):
                if remaining.strip():
                    result = runner_ref.write(repo.file, remaining, root=True)
                    return result.ok, (T("repos.deleted_msg", name=repo.name) if result.ok else result.error)
                prefix = runner_module.elevation_prefix()
                result = runner_ref.run([*prefix, "rm", "-f", str(repo.file)], root=False)
                return result.ok, (T("repos.deleted_msg", name=repo.name) if result.ok else "")

            window.run_job(
                T("repos.deleting"), worker, on_done=lambda ok, _message: window.refresh_current() if ok else None
            )

        common.confirm(
            window,
            T("repos.delete_confirm_title", name=repo.name),
            T("repos.delete_confirm_body", file=str(repo.file)),
            T("action.delete"),
            go,
        )

    return common.page(window, T("section.repos"), page, T("repos.subtitle"), refresh=window.refresh_section)
