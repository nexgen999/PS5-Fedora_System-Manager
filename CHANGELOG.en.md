# Release notes

## 0.1.0 - 2026-12-20

### First release

- **Home** modelled on PS5 Fedora - Gaming Center: hero (Fedora logo, name, version) and three tabs: "Information", "Updates" and "Settings".
- **Application updates**: checks the published version, update button (git repository or `main` archive), release notes (changelog) and uninstall.
- **Applications**: unified tile search (DNF, Flatpak, Pacman) with source filters, "Installed" state and a dedicated page for each application (install, update, uninstall, launch, details, files).
- **DNF**: updates (full, security, single package, distro-sync, downgrade), install (package, group, local .rpm file), remove and orphans, search, details, history (info, undo, rollback), cleanup.
- **Flatpak**: updates, install (remote + ID, .flatpak / .flatpakref file, add Flathub), uninstall (application, data, unused runtimes, all), lists, details, permissions, run, kill, search, maintenance (repair, appstream, history).
- **Pacman**: sync and upgrade, install, remove, orphans, search, details, cache cleanup, database check.
- **Repositories**: visual list of RPM repositories (`/etc/yum.repos.d`) and Flatpak remotes; switches to enable/disable, add (.repo URL, manual form, Flatpak remote, Flathub) and delete with confirmation.
- **AppImage**: install from a local file or from a download link (progress bar, format check), tiles for installed AppImages, dedicated page (launch, make executable, menu shortcut, delete).
- **System**: visual information (disk, memory), systemd services, journal and errors, firewall, date and time, cleanup, kernel and firmware (fwupd, dracut), RPM packages.
- **Built-in terminal** on the right, collapsible, with live coloured output, progress bar, stop, copy and clear.
- **Interface** in French and English, light / dark / desktop theme, accent colour, Fedora logo icon.
- **Documentation**: `README.md`, `instructions.md` and `COMMANDS.md` generated from the catalogue (118 commands listed by module and group).
