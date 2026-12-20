"""Dépôts d'AppImages : GitHub, GitLab, Forgejo/Gitea et liens directs.

La liste des dépôts et les AppImages qui en viennent sont enregistrées dans
``~/.config/ps5-system-manager/appimage_sources.json``. Ce dossier est
conservé lors des mises à jour de l'application : rien n'est perdu.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

from . import paths

SOURCES_FILE = paths.CONFIG_HOME / "appimage_sources.json"
ICONS_DIR = paths.CONFIG_HOME / "appimage_icons"
USER_AGENT = "PS5-Fedora-System-Manager"

PROVIDER_LABELS = {
    "github": "GitHub",
    "gitlab": "GitLab",
    "forgejo": "Forgejo / Gitea",
    "direct": "Lien direct",
}

APPIMAGE_SUFFIXES = (".appimage", ".appimage.zsync")


class SourceError(Exception):
    """Erreur lisible : dépôt injoignable, réponse illisible, limite d'API…"""


@dataclass
class Source:
    url: str
    provider: str = "direct"
    name: str = ""
    icon: str = ""

    def key(self) -> str:
        return self.url.rstrip("/")

    def display_name(self) -> str:
        if self.name:
            return self.name
        parsed = urllib.parse.urlparse(self.url)
        parts = [part for part in parsed.path.split("/") if part]
        if self.provider == "direct":
            return parts[-1] if parts else self.url
        if len(parts) >= 2:
            return f"{parts[-2]}/{parts[-1]}"
        return parsed.netloc or self.url


@dataclass
class Asset:
    name: str
    tag: str
    url: str
    size: int = 0
    date: str = ""


# ------------------------------------------------------------------ stockage


def _empty() -> dict:
    return {"sources": [], "installed": {}}


def load() -> dict:
    try:
        data = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _empty()
    if not isinstance(data, dict):
        return _empty()
    data.setdefault("sources", [])
    data.setdefault("installed", {})
    if not isinstance(data["sources"], list):
        data["sources"] = []
    if not isinstance(data["installed"], dict):
        data["installed"] = {}
    return data


def save(data: dict) -> None:
    try:
        SOURCES_FILE.parent.mkdir(parents=True, exist_ok=True)
        SOURCES_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def list_sources() -> list[Source]:
    sources: list[Source] = []
    for item in load().get("sources", []):
        if not isinstance(item, dict) or not item.get("url"):
            continue
        sources.append(
            Source(
                url=str(item.get("url", "")),
                provider=str(item.get("provider") or "direct"),
                name=str(item.get("name") or ""),
                icon=str(item.get("icon") or ""),
            )
        )
    return sources


def _store_sources(sources: list[Source]) -> None:
    data = load()
    data["sources"] = [asdict(source) for source in sources]
    save(data)


# ------------------------------------------------------------------- analyse


def parse_url(url: str) -> tuple[str, str]:
    """Reconnaît le type de dépôt. Renvoie ``(provider, url_normalisee)``."""
    value = (url or "").strip()
    if not value:
        raise ValueError("empty")
    if "://" not in value:
        value = "https://" + value
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("invalid")
    host = parsed.netloc.lower()
    path = parsed.path.strip("/")
    if path.lower().endswith(APPIMAGE_SUFFIXES):
        if path.lower().endswith(".zsync"):
            path = path[: -len(".zsync")]
        return "direct", urllib.parse.urlunparse((parsed.scheme, parsed.netloc, "/" + path, "", "", ""))
    parts = [part for part in path.split("/") if part]
    if host.startswith("www."):
        host = host[4:]
    if host == "github.com" or host.endswith(".github.com"):
        if len(parts) < 2:
            raise ValueError("github")
        owner, repo = parts[0], parts[1]
        if repo.endswith(".git"):
            repo = repo[:-4]
        return "github", f"https://github.com/{owner}/{repo}"
    if "gitlab" in host:
        if len(parts) < 2:
            raise ValueError("gitlab")
        if parts[-1].endswith(".git"):
            parts[-1] = parts[-1][:-4]
        if "-" in parts:
            parts = parts[: parts.index("-")]
        if len(parts) < 2:
            raise ValueError("gitlab")
        return "gitlab", f"{parsed.scheme}://{parsed.netloc}/" + "/".join(parts)
    if len(parts) >= 2:
        owner, repo = parts[0], parts[1]
        if repo.endswith(".git"):
            repo = repo[:-4]
        return "forgejo", f"{parsed.scheme}://{parsed.netloc}/{owner}/{repo}"
    raise ValueError("unknown")


def _repo_parts(url: str) -> tuple[str, str, list[str]]:
    parsed = urllib.parse.urlparse(url)
    parts = [part for part in parsed.path.split("/") if part]
    return parsed.netloc, parsed.scheme, parts


def api_url(source: Source) -> str:
    host, scheme, parts = _repo_parts(source.url)
    if source.provider == "github":
        owner, repo = parts[0], parts[1]
        return f"https://api.github.com/repos/{owner}/{repo}/releases?per_page=20"
    if source.provider == "gitlab":
        project = urllib.parse.quote("/".join(parts), safe="")
        return f"{scheme}://{host}/api/v4/projects/{project}/releases?per_page=20"
    if source.provider == "forgejo":
        owner, repo = parts[0], parts[1]
        return f"{scheme}://{host}/api/v1/repos/{owner}/{repo}/releases?limit=20"
    return ""


def _http_json(url: str, timeout: int = 20):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json, application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            payload = response.read().decode(charset, errors="replace")
    except urllib.error.HTTPError as exc:
        raise SourceError(f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        reason = getattr(exc, "reason", exc)
        raise SourceError(str(reason)) from exc
    try:
        return json.loads(payload)
    except ValueError as exc:
        raise SourceError("réponse illisible") from exc


def _is_appimage(name: str) -> bool:
    return name.lower().endswith(".appimage")


def _basename(url: str) -> str:
    path = urllib.parse.urlparse(url).path
    return urllib.parse.unquote(path.rsplit("/", 1)[-1])


def fetch_assets(source: Source) -> list[Asset]:
    """Liste des AppImages publiées par un dépôt (les plus récentes d'abord)."""
    if source.provider == "direct":
        name = _basename(source.url)
        return [Asset(name=name or "application.AppImage", tag="", url=source.url)]

    url = api_url(source)
    payload = _http_json(url)
    if isinstance(payload, dict):
        message = payload.get("message") or payload.get("error") or "réponse inattendue"
        raise SourceError(str(message))
    if not isinstance(payload, list):
        raise SourceError("réponse inattendue")

    assets: list[Asset] = []
    seen: set[str] = set()
    for release in payload:
        if not isinstance(release, dict):
            continue
        tag = str(release.get("tag_name") or release.get("name") or "").strip()
        date = str(
            release.get("published_at") or release.get("released_at") or release.get("created_at") or ""
        )

        def push(name: str, link: str, size: int = 0, when: str = "") -> None:
            if not name or not link or not _is_appimage(name):
                return
            key = f"{name}|{link}"
            if key in seen:
                return
            seen.add(key)
            assets.append(Asset(name=name, tag=tag, url=link, size=int(size or 0), date=when or date))

        if source.provider == "github":
            for item in release.get("assets") or []:
                if isinstance(item, dict):
                    push(
                        str(item.get("name") or ""),
                        str(item.get("browser_download_url") or ""),
                        int(item.get("size") or 0),
                        str(item.get("updated_at") or date),
                    )
        elif source.provider == "gitlab":
            links = (release.get("assets") or {}).get("links") or []
            for item in links:
                if not isinstance(item, dict):
                    continue
                link = str(item.get("direct_asset_url") or item.get("url") or "")
                name = str(item.get("name") or "") or _basename(link)
                push(name, link)
            for item in (release.get("assets") or {}).get("sources") or []:
                if isinstance(item, dict):
                    link = str(item.get("url") or "")
                    push(_basename(link), link)
        else:  # forgejo / gitea
            for item in release.get("assets") or []:
                if isinstance(item, dict):
                    push(
                        str(item.get("name") or ""),
                        str(item.get("browser_download_url") or ""),
                        int(item.get("size") or 0),
                        str(item.get("created_at") or item.get("updated_at") or date),
                    )

    def sort_key(asset: Asset):
        return (asset.date or "", asset.tag or "", asset.name.lower())

    assets.sort(key=sort_key, reverse=True)
    return assets


# ------------------------------------------------------------ actions liste


def add_source(url: str, name: str = "") -> Source:
    provider, normalized = parse_url(url)
    sources = list_sources()
    if any(source.key() == normalized.rstrip("/") for source in sources):
        raise FileExistsError(normalized)
    source = Source(url=normalized, provider=provider, name=name.strip())
    sources.append(source)
    _store_sources(sources)
    return source


def remove_source(url: str) -> None:
    key = url.rstrip("/")
    _store_sources([source for source in list_sources() if source.key() != key])
    data = load()
    installed = {name: entry for name, entry in data["installed"].items() if entry.get("source") != key}
    data["installed"] = installed
    save(data)


def set_source_icon(url: str, image_path: Path) -> str:
    """Copie l'image choisie dans le dossier de configuration et l'associe au dépôt."""
    key = url.rstrip("/")
    try:
        ICONS_DIR.mkdir(parents=True, exist_ok=True)
        suffix = image_path.suffix.lower() or ".png"
        digest = hashlib.sha1(f"{key}|{image_path}".encode("utf-8")).hexdigest()[:10]
        target = ICONS_DIR / f"{digest}{suffix}"
        shutil.copyfile(image_path, target)
    except OSError:
        return ""
    sources = list_sources()
    for source in sources:
        if source.key() == key:
            source.icon = str(target)
    _store_sources(sources)
    return str(target)


def source_for(url: str) -> Source | None:
    key = url.rstrip("/")
    for source in list_sources():
        if source.key() == key:
            return source
    return None


# --------------------------------------------------- AppImages liees a un depot


def set_installed(filename: str, source: Source, asset: Asset) -> None:
    data = load()
    data["installed"][filename] = {
        "source": source.key(),
        "asset": asset.name,
        "tag": asset.tag or "",
        "url": asset.url,
    }
    save(data)


def remove_installed(filename: str) -> None:
    data = load()
    if filename in data["installed"]:
        del data["installed"][filename]
        save(data)


def installed_entries() -> dict[str, dict]:
    data = load()
    return {name: entry for name, entry in data["installed"].items() if isinstance(entry, dict)}


def custom_icon_for(filename: str) -> str:
    """Icône personnalisée du dépôt d'origine d'une AppImage installée."""
    entry = installed_entries().get(filename)
    if not entry:
        return ""
    source = source_for(str(entry.get("source") or ""))
    if source is None:
        return ""
    if source.icon and Path(source.icon).is_file():
        return source.icon
    return ""


def _family(name: str) -> str:
    """Nom de famille d'une AppImage : sans version, sans architecture, sans extension."""
    base = name.lower()
    for suffix in (".appimage", ".appimage.zsync", ".zsync"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
    base = re.sub(r"(x86[_-]?64|amd64|aarch64|arm64|armhf|i386|i686)", "", base)
    return re.sub(r"[^a-z]+", "", base)


def pick_asset(assets: list[Asset], filename: str = "") -> Asset | None:
    """Meilleure AppImage pour une AppImage installée : même famille, sinon la plus récente."""
    if not assets:
        return None
    if filename:
        lowered = filename.lower()
        family = _family(lowered)
        if family:
            for asset in assets:
                if _family(asset.name) == family:
                    return asset
        for asset in assets:
            if asset.name.lower() == lowered:
                return asset
    return assets[0]
