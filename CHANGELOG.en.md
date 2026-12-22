# Release notes

## 0.5.9 - 2026-12-22

### Pacman removed

- **Pacman removed**: the page, its 20 commands, the unified search, the application page, the system state, the settings and the translations no longer mention Pacman.
- The application now handles **DNF** and **Flatpak** only.

## 0.5.8 - 2026-12-20

### Protection of vital Fedora RPM packages

- **Protected packages**: applications and packages Fedora needs (nautilus, gnome-control-center, gnome-shell, gdm, gnome-session, systemd, dbus, polkit, dnf, dnf5, rpm, glibc, bash, coreutils, sudo, kernel, GRUB, shim, dracut, linux-firmware, NetworkManager, firewalld, openssh, selinux-policy, pipewire, xorg, gnome-terminal, gnome-text-editor…) can no longer be uninstalled.
- **Application page**: the **Uninstall** button is replaced by the **Protected system application** row with the **Protected** pill.
- **DNF → Installed packages**: **Protected** pill instead of the trash button.
- **Guard**: `dnf remove` and `dnf group-remove` refuse any protected package, even typed by hand or with a wildcard (`nautilus*`). A message explains the refusal.

## 0.5.7 - 2026-12-20

### AppImage repositories (GitHub, GitLab, Forgejo, direct link)

- **AppImage repositories**: a group at the top of the AppImage page for **Manage my repositories** and **Check for updates**.
- **GitHub, GitLab, Forgejo / Gitea (Codeberg…) or a direct link** to an `.AppImage`: the address is recognized automatically, published releases are read through the repository API. Only real AppImages are listed.
- **Saved list** in `~/.config/ps5-system-manager/appimage_sources.json`: it survives application updates (the installer never touches the configuration folder).
- **Management**: add or remove a repository, **custom icon** (PNG, SVG, JPG, WebP) for a repository without icon, copied into `~/.config/ps5-system-manager/appimage_icons/`.
- **Install, uninstall, update** an AppImage from a repository release list. The file is checked (ELF), made executable, its icon is extracted and the link with the repository is saved.
- **Updates**: "Check" compares installed AppImages linked to a repository (by file family, without version or architecture) and offers **Update**; the old file is backed up during the download and restored on failure.
- 42 icons checked, complete FR / EN translations.

## 0.5.6 - 2026-12-20

### Complete RPM page, richer Home and visual comfort

- **RPM applications**: a menu RPM application page now shows **Launch** (no terminal), **Update**, **Uninstall**, info and files, like a Flatpak application. The RPM package is found automatically from the `.desktop` file.
- **After an install**: the page rebuilds and directly offers **Launch**.
- **Filters**: filter field on installed Flatpak applications and installed Pacman packages (in addition to DNF packages and groups).
- **Home**:
  - new **System updates** card: **Check** button (counts DNF packages and Flatpak applications to update) and **Update everything** button (DNF then Flatpak, with progress in the terminal);
  - **System state**: free disk space and used memory;
  - **Recent activity**: the last 8 successful installs, removals and updates, with date.
- **Comfort**:
  - **breadcrumb** ("DNF › Package groups") at the top of sub-pages;
  - **Density** setting (Comfortable / Compact) in the settings;
  - **Why?** button on the missing-tool notice (Pacman on Fedora), with a clear explanation.

## 0.5.5 - 2026-12-20

### Reliable light/dark theme and checked icons

- **Forced theme**: the **Light** and **Dark** modes in the settings now force the application theme, even if the desktop uses the other theme or sets `GTK_THEME=Adwaita:dark`. The **System** mode still follows the desktop.
- **Pill colours**: Installed (green), Update (orange) and error (red) pills use the theme colours: they stay readable in both light and dark.
- **Icons**: two icons missing from the standard theme were replaced (`emblem-synchronizing-symbolic`, `software-update-available-symbolic`). Every application icon exists in Adwaita.
- **README**: updated (version 0.5.5, new visual lists, application page, AppImage, theme, restart after update) with new screenshots.

## 0.5.4 - 2026-12-20

### No more blue background around icons

- **Application banner**: the banner has no blue background any more. It is a subtle grey like the cards below, and the frame around the icon is transparent.
- **Menu icons**: the category cards (DNF, Flatpak, Pacman, Repositories, System, AppImage) no longer have a blue square behind the icon. The icon is blue, directly on the card.

## 0.5.3 - 2026-12-20

### Clearer pages and polished AppImage page

- **No text selected on click**: the banner title is no longer selectable. Clicking the page no longer highlights the title or the banner.
- **Information button only**: the "Information" section is removed from the main page. The ⓘ button at the right of the header bar opens the "Information" sub-page (banner + details).
- **Redesigned AppImage page**: same tinted banner as other applications (icon, name, path, AppImage / Executable / Shortcut / size pills), one "Manage the AppImage" part, information button in the header bar for the full path, size, state and shortcut file.

## 0.5.1 - 2026-12-20

### Readable DNF groups

- **Reading `dnf group list` (dnf5)**: the real output is an `ID / Name / Installed` table. The table is parsed column by column; noise lines ("Repositories loaded.", `ID Name Installed` header, "Groups: 49 (0 installed, 49 available)" summary) are no longer shown as groups.
- **Display**: only the readable group name appears (no technical ID), sorted alphabetically, with a filter field.
- **Visual indicator**: green check + "Installed" pill + delete button for an installed group; package icon + "Not installed" pill + "Install" button for an available group.

## 0.5.2 - 2026-12-20

### Redesigned application page

- **Application banner**: large tinted card with icon, name, summary and Source / Installed (green) or Not installed / **version number** pills.
- **Real version**: the installed version is read from the system (`rpm -q` for DNF/RPM, `flatpak info` for Flatpak, `pacman -Q` for Pacman) instead of a dash.
- **Two separate parts**: "Manage the application" (install, launch, update, uninstall, info, files) and "Information" (source, identifier, remote, version, state).
- **State-aware actions**: Install button only when the application is not installed; Launch first for an installed Flatpak application.
- **Information button** in the header bar: opens an "Information" sub-page with the banner and all details, refreshable.

## 0.5.0 - 2026-12-20

### Everything without the terminal: lists, searches and visual menus

- **DNF groups**: the page now shows the groups from `dnf group list` (French or English, dnf4 or dnf5, with a fallback for unusual output). Each group has an Install button or an Installed pill + trash button.
- **DNF > Available packages**: new menu. Type a name, press Enter: repository packages are listed with version, repository and Install button.
- **DNF > Installed packages**: refresh button in the header and list updated after each uninstall.
- **Flatpak > Search an application**: visual search on Flathub with icons, Installed pill or Install button.
- **Pacman > Installed packages** and **Pacman > Search a package**: visual lists with Uninstall / Install buttons.
- **Common width**: every sub-page now uses the same width as module home pages (900 px) instead of a narrower area.
- **Automatic update**: after a successful update, the application closes and restarts by itself with the new version.

## 0.4.0 - 2026-12-20

### PS5 kernel, visual lists and progress bar

- **Card icons**: white icons on a solid colour badge (clear contrast in light and dark themes).
- **System > PS5 kernel**: the sub-menu now only offers the Fedora kernel made for the PS5 (fixed address on `PS5-Fedora_Test_Build`). It shows the current kernel, the package address and an "Install" button: download with progress, then `dnf install -y` (root rights). No other kernel/firmware command.
- **Visual lists**:
  - DNF > Installed packages: RPM package list with filter, version, summary and an Uninstall button (confirmation).
  - DNF > Package groups: DNF group list, Install or Uninstall button depending on state.
  - Flatpak > Installed applications: list with icon, version, remote, Launch button and Uninstall button (confirmation).
- **Global progress bar**: a strip at the top of the content (bar + task name) stays visible even when the terminal is collapsed; it follows download progress.

## 0.3.1 - 2026-12-20

### Clean install and uninstall

- **Minimal install**: `install.sh` copies only the files the application needs (launcher, `sysm/` code, `langs/` translations, icons, `version.txt`, `install.sh`, release notes). README, COMMANDS.md, LICENSE, `docs/` and `tools/` are no longer installed.
- **Uninstall**: also removes the vector icon (`scalable/apps/ps5-system-manager.svg`) and the menu shortcut; tells the user that settings and AppImages are kept. From the application, the window closes after uninstalling.
- **README**: robust install command (download into `/tmp`, `curl -fL`) and uninstall command `/opt/ps5-system-manager/app/install.sh --uninstall`.

## 0.3.0 - 2026-12-20

### Filters, icons, repositories and automatic updates

- **Applications**: source filters (All sources, DNF, Flatpak) now also filter installed applications. The Flatpak filter is called "Flatpak" (no longer "Flathub").
- **Menu icons**: the category card icons are centred in their badge and made larger (54 px badge, 30 px icon).
- **Repositories**: the page is now a menu of cards (RPM repositories, Add an RPM repository, Flatpak repositories, Add a Flatpak repository); each card opens its own sub-page, rebuilt after every action.
- **AppImage**: the icon inside the AppImage is extracted and used in the tiles, the application page and the menu shortcut; automatic background extraction for AppImages already installed.
- **Automatic updates**: new option (Home settings) to install the new System Manager version at startup; updates come from the `main` branch.
- **Sub-pages**: they rebuild after an action (for example enabling a repository) without going back.

## 0.2.0 - 2026-12-20

### Simpler interface and fixes

- **Important fix**: commands written as a single string (for example `flatpak list --app`, `dnf check-update`, `dnf repolist --all`, `dnf history`, `dnf group list`) were started as one program and failed. They are now split into arguments and work.
- **`dnf check-update`**: exit code 100 ("updates are available") is shown as information, not as an error.
- **Sub-menu pages**: DNF, Flatpak, Pacman and System now show large category cards (Updates, Install, Uninstall, Search, History, Cleanup…). Each card opens a simple sub-menu with one button per action.
- **Installed applications**: the Applications page also lists the system RPM applications, Flatpak applications and AppImages from the menu, with their real icon.
- **Icons**: icons are looked up in the system themes (hicolor, pixmaps) and in the Flatpak exports; a letter badge is used when no icon exists.
- **Application pages**: the real icon replaces the letter badge when available.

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
