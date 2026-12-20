"""Exécution des commandes système et journal partagé.

Toutes les commandes passent par ici :
- les commandes qui demandent les droits root sont lancées avec ``pkexec``
  (boîte de dialogue d'autorisation graphique) ; la variable
  ``PS5SM_ELEVATE`` permet de remplacer ce préfixe (tests, développement) ;
- la sortie est envoyée ligne par ligne au journal, affiché dans le terminal ;
- une seule commande tourne à la fois (l'interface affiche un indicateur).
"""

from __future__ import annotations

import os
import shlex
import shutil
import signal
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .i18n import _L

# Mots qui font penser à une erreur : la ligne est affichée en rouge.
ERROR_HINTS = (
    "error",
    "erreur",
    "failed",
    "échec",
    "echec",
    "no match",
    "introuvable",
    "not found",
    "permission denied",
    "no such file",
    "command not found",
    "nothing to do",
    "cannot ",
    "impossible",
    "dependencies could not be resolved",
    "conflicting",
)

Listener = Callable[[str, str], None]


def has_tool(name: str) -> bool:
    """Vrai si l'outil est installé sur le système."""
    return shutil.which(name) is not None


def elevation_prefix() -> list[str]:
    """Préfixe d'élévation : pkexec, sinon sudo, sinon rien."""
    override = os.environ.get("PS5SM_ELEVATE")
    if override is not None:
        return shlex.split(override)
    if shutil.which("pkexec"):
        return ["pkexec"]
    if shutil.which("sudo"):
        return ["sudo"]
    return []


def display_command(argv: list[str] | tuple[str, ...], root: bool = False) -> str:
    """Commande telle qu'elle est montrée à l'utilisateur (avec ``sudo``)."""
    return ("sudo " if root else "") + shlex.join([str(item) for item in argv])


def is_error_line(line: str) -> bool:
    lowered = line.lower()
    return any(hint in lowered for hint in ERROR_HINTS)


@dataclass
class Result:
    ok: bool
    code: int
    output: str = ""
    cancelled: bool = False
    error: str = ""


class Journal:
    """Journal texte partagé entre le moteur de commandes et le terminal."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._chunks: list[str] = []
        self._lines: list[str] = []
        self._listeners: list[Listener] = []

    def add_listener(self, callback: Listener) -> None:
        self._listeners.append(callback)

    def emit(self, text: str, tag: str = "out") -> None:
        line = str(text).rstrip("\n")
        with self._lock:
            self._chunks.append(line + "\n")
            self._lines.append(line)
            if len(self._lines) > 4000:
                del self._lines[: len(self._lines) - 4000]
        for callback in list(self._listeners):
            try:
                callback(line, tag)
            except Exception:  # noqa: BLE001 - un auditeur ne doit jamais bloquer
                pass

    def history(self) -> list[str]:
        with self._lock:
            return list(self._lines)

    def text(self) -> str:
        with self._lock:
            return "".join(self._chunks)

    def clear(self) -> None:
        with self._lock:
            self._chunks.clear()
            self._lines.clear()


class Runner:
    """Lance les commandes, une à la fois, et copie leur sortie dans le journal."""

    def __init__(self, journal: Journal) -> None:
        self.journal = journal
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[str] | None = None
        self._cancelled = False

    # -------------------------------------------------------------- commandes

    def run(
        self,
        argv: list[str] | tuple[str, ...],
        root: bool = False,
        quiet: bool = False,
        cwd: str | None = None,
        env_extra: dict[str, str] | None = None,
    ) -> Result:
        """Exécute la commande et renvoie son résultat (bloquant)."""
        args = [str(item) for item in argv]
        full = (elevation_prefix() + args) if root else args
        shown = display_command(args, root)
        if not quiet:
            self.journal.emit(f"$ {shown}", "cmd")
        env = os.environ.copy()
        env.update({"LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "PYTHONUNBUFFERED": "1", "NO_COLOR": "1"})
        if env_extra:
            env.update(env_extra)
        self._cancelled = False
        lines: list[str] = []
        try:
            with self._lock:
                proc = subprocess.Popen(
                    full,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    errors="replace",
                    bufsize=1,
                    cwd=cwd,
                    env=env,
                    start_new_session=True,
                )
                self._proc = proc
        except OSError as exc:
            message = _L(
                f"Impossible de lancer « {args[0]} » : {exc}",
                f"Cannot start \"{args[0]}\": {exc}",
            )
            if not quiet:
                self.journal.emit(message, "err")
            return Result(False, 127, error=message)
        try:
            if proc.stdout is not None:
                for raw in proc.stdout:
                    line = raw.rstrip("\n")
                    lines.append(line)
                    if not quiet:
                        self.journal.emit(line, "err" if is_error_line(line) else "out")
            code = proc.wait()
        finally:
            with self._lock:
                self._proc = None
        output = "\n".join(lines)
        if self._cancelled:
            if not quiet:
                self.journal.emit(_L("Commande interrompue.", "Command stopped."), "info")
            return Result(False, code, output, cancelled=True)
        if code != 0 and root and code in (126, 127):
            message = _L(
                "Autorisation refusée ou annulée (polkit).",
                "Authorization refused or cancelled (polkit).",
            )
            if not quiet:
                self.journal.emit(message, "err")
            return Result(False, code, output, error=message)
        if code == 100 and len(args) >= 2 and args[0] == "dnf" and args[1] == "check-update":
            # dnf check-update sort avec le code 100 quand des mises à jour existent.
            if not quiet:
                self.journal.emit(_L("Des mises à jour sont disponibles.", "Updates are available."), "info")
            return Result(True, code, output)
        if code == 0:
            if not quiet:
                self.journal.emit(_L("Terminé avec succès.", "Completed successfully."), "ok")
        else:
            if not quiet:
                self.journal.emit(
                    _L(f"Échec de la commande (code {code}).", f"Command failed (exit code {code})."),
                    "err",
                )
        return Result(code == 0, code, output)

    def cancel(self) -> None:
        """Demande l'arrêt de la commande en cours."""
        self._cancelled = True
        with self._lock:
            proc = self._proc
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except (OSError, ProcessLookupError):
                try:
                    proc.terminate()
                except OSError:
                    pass

    # ------------------------------------------------------------- silencieux

    def capture(
        self,
        argv: list[str] | tuple[str, ...],
        root: bool = False,
        timeout: int | None = 120,
    ) -> tuple[bool, str]:
        """Exécute sans écrire dans le terminal et renvoie (ok, sortie)."""
        args = [str(item) for item in argv]
        full = (elevation_prefix() + args) if root else args
        env = os.environ.copy()
        env.update({"LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "NO_COLOR": "1"})
        try:
            proc = subprocess.run(
                full,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                errors="replace",
                env=env,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False, ""
        return proc.returncode == 0, proc.stdout or ""

    # ---------------------------------------------------------- fichier root

    def write(self, path: Path | str, content: str, root: bool = True) -> Result:
        """Écrit un fichier (avec élévation si ``root``), en le montrant au journal."""
        target = Path(path)
        if not root:
            self.journal.emit(f"$ tee {target}", "cmd")
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            except OSError as exc:
                self.journal.emit(str(exc), "err")
                return Result(False, 1, error=str(exc))
            self.journal.emit(_L(f"Fichier écrit : {target}", f"File written: {target}"), "ok")
            return Result(True, 0)
        self.journal.emit(f"$ sudo tee {target}", "cmd")
        command = [*elevation_prefix(), "sh", "-c", 'cat > "$1" && chmod 644 "$1"', "sh", str(target)]
        try:
            proc = subprocess.run(
                command,
                input=content,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            message = _L(f"Écriture impossible : {exc}", f"Write failed: {exc}")
            self.journal.emit(message, "err")
            return Result(False, 1, error=message)
        if proc.returncode != 0:
            output = (proc.stdout or "").strip()
            if proc.returncode in (126, 127):
                message = _L(
                    "Autorisation refusée ou annulée (polkit).",
                    "Authorization refused or cancelled (polkit).",
                )
            else:
                message = output or _L(
                    f"Écriture impossible (code {proc.returncode}).",
                    f"Write failed (exit code {proc.returncode}).",
                )
            if output:
                for line in output.splitlines():
                    self.journal.emit(line, "err")
            self.journal.emit(message, "err")
            return Result(False, proc.returncode, error=message)
        self.journal.emit(_L(f"Fichier écrit : {target}", f"File written: {target}"), "ok")
        return Result(True, 0)
