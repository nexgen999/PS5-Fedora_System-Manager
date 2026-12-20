"""Sections de la barre latérale (groupe 1 : accueil, 2 : modules, 3 : à propos)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    id: str
    label_key: str
    icon: str
    group: int


SECTIONS: tuple[Section, ...] = (
    Section("home", "section.home", "go-home-symbolic", 1),
    Section("apps", "section.apps", "system-search-symbolic", 1),
    Section("dnf", "section.dnf", "system-software-install-symbolic", 2),
    Section("flatpak", "section.flatpak", "application-x-addon-symbolic", 2),
    Section("pacman", "section.pacman", "system-run-symbolic", 2),
    Section("repos", "section.repos", "network-server-symbolic", 2),
    Section("appimage", "section.appimage", "folder-download-symbolic", 2),
    Section("system", "section.system", "emblem-system-symbolic", 2),
    Section("about", "section.about", "help-about-symbolic", 3),
)
