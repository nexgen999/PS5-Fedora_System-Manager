"""Lecture de CHANGELOG.md, sans dépendance GTK (testable seule)."""

from __future__ import annotations

import datetime as dt
import re

LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
CODE = re.compile(r"`([^`]+)`")


def _clean(text: str) -> str:
    """Retire le balisage Markdown le plus courant."""
    text = LINK.sub(r"\1", text)
    text = text.replace("**", "").replace("__", "")
    return CODE.sub(r"\1", text).strip()


def _split_title(title: str) -> tuple[str, str]:
    parts = title.split(" - ", 1)
    version = parts[0].strip().strip("[]").lstrip("vV")
    date = parts[1].strip() if len(parts) > 1 else ""
    return version, date


def parse(text: str) -> list[dict]:
    """Transforme le Markdown en [{version, date, sections: [(titre, [lignes])]}]."""
    releases: list[dict] = []
    current: dict | None = None
    heading = ""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            version, date = _split_title(_clean(line[3:]))
            current = {"version": version, "date": date, "sections": []}
            releases.append(current)
            heading = ""
        elif line.startswith("### ") and current is not None:
            heading = _clean(line[4:])
        elif line.startswith(("- ", "* ")) and current is not None:
            item = _clean(line[2:])
            if not item:
                continue
            if current["sections"] and current["sections"][-1][0] == heading:
                current["sections"][-1][1].append(item)
            else:
                current["sections"].append((heading, [item]))
    return releases


def date_label(value: str) -> str:
    try:
        return dt.date.fromisoformat(value).strftime("%d/%m/%Y")
    except ValueError:
        return value
