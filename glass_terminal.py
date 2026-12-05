# -*- coding: utf-8 -*-
"""
Veritas Timechain — 3D Glass Terminal + Mining Work-Mode Controller
===================================================================
Elegancki, bezramkowy terminal glassmorphism do uruchamiania PyBlock
oraz PyBlockMiner. Integruje się z płytką 3D i wygaszaczem ekranu:

  - tryb interactive  → użytkownik steruje procesami z terminala
  - tryb work         → wygaszacz przełącza kopanie w tło (autostart minera)
  - tryb paused       → procesy zatrzymane (opcjonalnie po wybudzeniu)

Procesy żyją w VeritasMiningController (singleton na okno główne),
dzięki czemu zamykanie UI terminala nie zabija sesji kopania.
"""
from __future__ import annotations
from ui_theme import configure_unclipped_tabs

import logging
import os
import shlex
import subprocess
import sys
import time
from typing import Any, Dict, Optional

from PyQt5.QtCore import (
    Qt, QProcess, QTimer, QPoint, pyqtSignal, QObject, QByteArray, QProcessEnvironment,
)
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton,
    QPlainTextEdit, QLineEdit, QTabWidget, QSizeGrip, QApplication,
)
from PyQt5.QtGui import QColor, QTextCharFormat, QTextCursor, QMouseEvent, QWheelEvent

from qt_compat import create_font

SLOT_PYBLOCK = "pyblock"
SLOT_MINER = "miner"
MODE_INTERACTIVE = "interactive"
MODE_WORK = "work"
MODE_PAUSED = "paused"

_MAX_LOG_CHARS = 180_000

INSTALL_HELP_PYBLOCK = """
┌─ INSTALACJA PyBlock (curly60e / GaltRanch) ─────────────────────
│ Repo: https://github.com/curly60e/pyblock
│ Pakiet pip: pybitblock    Moduł: python -m pybitblock
│ (GaltRanch współtworzy ekosystem PyBLØCK / pool / miner)
│
│ Ten terminal wykonuje komendy po Enter (jak cmd), gdy nic nie
│ działa. Gdy proces ON — Enter = stdin do PyBlock.
│
│ Windows — wpisz tutaj i naciśnij Enter albo START:
│   pip install pybitblock
│   pyblock
│
│ ZŁE:  python -m pyblock      → nie ma takiego modułu
│ ZŁE:  python -m pybitblock   → pakiet nie ma __main__.py
│ DOBRE:  puste pole i ▶ START  (otwiera okno konsoli Windows — curses TUI)
│ Na Windows PyBlock potrzebuje pakietu windows-curses (instalowany automatycznie).
│
│ Ręcznie (git):
│   git clone https://github.com/curly60e/pyblock.git
│   cd pyblock
│   pip install -r requirements.txt
│   cd pybitblock
│   python PyBlock.py
│
│ Upgrade:
│   pip install -U pybitblock
│
│ Ustawienia → PyBlock:  pyblock
│ Katalog roboczy:  %USERPROFILE%\\VeritasPyBlock
└────────────────────────────────────────────────────────────────
"""

INSTALL_HELP_MINER = """
┌─ INSTALACJA PyBlockMiner (GaltRanch) ───────────────────────────
│ Repo: https://github.com/GaltRanch/pyblock-miner
│ GPU miner · PyBLØCK LOTTO BLAKE2b · OpenCL/Metal · CPU fallback
│
│ Ten terminal: Enter = komenda (git, cargo, cd). START = miner.
│
│ Clone & build:
│   git clone https://github.com/GaltRanch/pyblock-miner
│   cd pyblock-miner
│   # Linux / macOS:
│   ./build.sh
│   ./target/release/pyblockMiner
│
│   # Windows (PowerShell / Rust toolchain):
│   cargo build --release
│   .\\target\\release\\pyblockMiner.exe
│
│ Uruchomienie:
│   1) Wybierz pool: PyBLØCK · LOTTO (lub CHIRP / CAROUSEL)
│   2) Wklej adres Bech32m (bc1p...) — BIP-86
│   3) Pool Stratum: stratum+tcp://pool.pyblock.xyz:30110
│
│ W Ustawieniach Veritas ustaw komendę PyBlockMiner na pełną
│ ścieżkę do binarki, np.:
│   C:\\path\\pyblock-miner\\target\\release\\pyblockMiner.exe
│ Następnie ▶ START na tej zakładce.
│
│ Docs / pool hub: https://b.pyblock.xyz:8443/
└────────────────────────────────────────────────────────────────
"""

BOOT_BANNER = """
╔══════════════════════════════════════════════════════════════╗
║  VERITAS GLASS TERMINAL — PyBlock / PyBlockMiner bridge     ║
╚══════════════════════════════════════════════════════════════╝
Enter = komenda powłoki (pip / git / cd).  START = PyBlock.
Gdy proces działa, Enter = stdin.  STOP = zabicie procesu.
Screensaver → WORK MODE.  Chip TERM na płytce otwiera ten terminal.
📖 HELP — instalacja z GitHub (curly60e / GaltRanch).
"""


def install_help_for(slot: str) -> str:
    if slot == SLOT_MINER:
        return INSTALL_HELP_MINER.strip() + "\n"
    return INSTALL_HELP_PYBLOCK.strip() + "\n"


def default_shell_workdir() -> str:
    d = os.path.join(os.path.expanduser("~"), "VeritasPyBlock")
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except OSError:
        return os.path.expanduser("~") or os.getcwd()


def python_exe() -> str:
    return sys.executable or "python"


def locate_pyblock_script() -> str:
    """Ścieżka do PyBlock.py w site-packages — omija pyblock.exe, który woła python3 z PATH."""
    try:
        import pybitblock
        path = os.path.join(os.path.dirname(os.path.abspath(pybitblock.__file__)), "PyBlock.py")
        if os.path.isfile(path):
            return path
    except Exception:
        pass
    rel = os.path.normpath(
        os.path.join(os.path.dirname(python_exe()), "..", "Lib", "site-packages", "pybitblock", "PyBlock.py")
    )
    if os.path.isfile(rel):
        return rel
    return ""


def pyblock_entry_command() -> str:
    """Uruchom PyBlock.py interpreterem Timechain. `pyblock` na Windows robi os.system('python3 …')."""
    script = locate_pyblock_script()
    if script:
        return join_cli([python_exe(), script])
    scripts = os.path.join(os.path.dirname(python_exe()), "Scripts")
    for name in ("pyblock.exe", "pyblock.cmd", "pyblock"):
        path = os.path.join(scripts, name)
        if os.path.isfile(path):
            return _quote_win(path) if os.name == "nt" else shlex.quote(path)
    return "pyblock"


def pip_install_pybitblock_command() -> str:
    extra = ["windows-curses"] if os.name == "nt" else []
    return join_cli([python_exe(), "-m", "pip", "install", "pybitblock", *extra])


def pip_install_windows_curses_command() -> str:
    return join_cli([python_exe(), "-m", "pip", "install", "windows-curses"])


def is_pyblock_tui_command(command: str) -> bool:
    low = (command or "").lower().replace("/", "\\")
    return "pyblock.py" in low


def _quote_win(arg: str) -> str:
    if not arg:
        return '""'
    if any(c in arg for c in ' \t&|<>^()'):
        return '"' + arg.replace('"', '\\"') + '"'
    return arg


def join_cli(parts: list) -> str:
    if os.name == "nt":
        return " ".join(_quote_win(p) for p in parts)
    return " ".join(shlex.quote(p) for p in parts)


def rewrite_cli_line(line: str) -> tuple:
    """Dopasuj pip/python do interpretera Timechain; popraw python -m pyblock."""
    raw = (line or "").strip()
    if not raw:
        return "", ""
    try:
        parts = shlex.split(raw, posix=(os.name != "nt"))
    except ValueError:
        parts = raw.split()
    if not parts:
        return raw, ""
    cmd0 = parts[0].lower()
    hint = ""
    py = python_exe()

    if cmd0 in ("python", "python3", "py") and len(parts) >= 3 and parts[1] == "-m":
        if parts[2] in ("pyblock", "PyBlock", "pybitblock"):
            return pyblock_entry_command(), "PyBlock uruchamia się komendą pyblock (nie python -m …)"
        parts[0] = py
        return join_cli(parts), hint

    if cmd0 in ("python", "python3"):
        parts[0] = py
        return join_cli(parts), hint

    if cmd0 in ("pip", "pip3"):
        return join_cli([py, "-m", "pip", *parts[1:]]), "pip → python -m pip (ten sam interpreter co Timechain)"

    if cmd0 == "pyblock" and len(parts) == 1:
        return pyblock_entry_command(), "pyblock.exe woła python3 z PATH — odpalam PyBlock.py z .venv"

    return raw, hint


def resolve_launch_command(command: str, slot: str) -> tuple:
    """Komenda przycisku START. Domyślny pyblock → python PyBlock.py z .venv."""
    raw = (command or "").strip()
    if slot != SLOT_PYBLOCK:
        return raw, ""
    collapsed = " ".join(raw.split()).lower()
    if collapsed in ("", "pyblock"):
        cmd = pyblock_entry_command()
        return cmd, ""
    rewritten, hint = rewrite_cli_line(raw)
    return rewritten or raw, hint


def parse_cd_target(line: str):
    try:
        parts = shlex.split((line or "").strip(), posix=(os.name != "nt"))
    except ValueError:
        parts = (line or "").split()
    if not parts or parts[0].lower() not in ("cd", "chdir"):
        return None
    args = [p for p in parts[1:] if p.lower() != "/d"]
    if not args:
        return os.path.expanduser("~")
    return " ".join(args) if os.name == "nt" and len(args) > 1 else args[0]


def resolve_cd_path(cwd: str, target: str) -> str:
    dest = os.path.expandvars(os.path.expanduser(target or ""))
    if not os.path.isabs(dest):
        dest = os.path.normpath(os.path.join(cwd or os.getcwd(), dest))
    return os.path.abspath(dest)


def _split_command(command: str) -> list:
    cmd = (command or "").strip()
    if not cmd:
        return []
    try:
        return [a.strip('"').strip("'") for a in shlex.split(cmd, posix=(os.name != "nt"))]
    except ValueError:
        return cmd.split()


class ProcessSession(QObject):
    """Jeden slot QProcess z buforem logów i sygnałami stanu."""

    output_received = pyqtSignal(str, str)  # slot, text
    state_changed = pyqtSignal(str, str)    # slot, running|stopped|error

    def __init__(self, slot: str, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.slot = slot
        self.process = QProcess(self)
        self.log = ""
        self.last_error = ""
        self.started_at: Optional[float] = None
        self._command_display = ""
        self.workdir = default_shell_workdir()
        self._last_hint = ""
        self._auto_pip_tries = 0
        self._installing_pybitblock = False
        self._resume_after_pip = ""
        self._entry_relaunch_done = False
        self._popen = None
        self._popen_timer = QTimer(self)
        self._popen_timer.setInterval(400)
        self._popen_timer.timeout.connect(self._poll_popen)

        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self._on_ready_read)
        self.process.readyReadStandardError.connect(self._on_ready_read)
        self.process.started.connect(self._on_started)
        self.process.finished.connect(self._on_finished)
        self.process.errorOccurred.connect(self._on_error)

    def is_running(self) -> bool:
        if self._popen is not None:
            return self._popen.poll() is None
        return self.process.state() != QProcess.NotRunning

    def _prep_process(self) -> None:
        env = QProcessEnvironment.systemEnvironment()
        scripts = os.path.join(os.path.dirname(python_exe()), "Scripts")
        path = env.value("PATH") or os.environ.get("PATH", "")
        extras = [scripts, os.path.dirname(python_exe())]
        for extra in extras:
            if extra and extra not in path:
                path = extra + os.pathsep + path
        env.insert("PATH", path)
        env.insert("PYTHONUNBUFFERED", "1")
        env.insert("PYTHONIOENCODING", "utf-8")
        # pyblock.exe robi os.system("python3 …") — PYTHON z .venv musi być pierwszy
        env.insert("PYTHONDONTWRITEBYTECODE", "1")
        venv_root = os.path.dirname(os.path.dirname(python_exe()))
        pyvenv = os.path.join(venv_root, "pyvenv.cfg")
        if os.path.isfile(pyvenv):
            env.insert("VIRTUAL_ENV", venv_root)
        self.process.setProcessEnvironment(env)
        wd = self.workdir if os.path.isdir(self.workdir) else default_shell_workdir()
        self.workdir = wd
        self.process.setWorkingDirectory(wd)

    def _popen_env(self) -> dict:
        env = os.environ.copy()
        scripts = os.path.join(os.path.dirname(python_exe()), "Scripts")
        extras = [scripts, os.path.dirname(python_exe())]
        path = env.get("PATH", "")
        for extra in extras:
            if extra and extra not in path:
                path = extra + os.pathsep + path
        env["PATH"] = path
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        venv_root = os.path.dirname(os.path.dirname(python_exe()))
        if os.path.isfile(os.path.join(venv_root, "pyvenv.cfg")):
            env["VIRTUAL_ENV"] = venv_root
        return env

    def _poll_popen(self) -> None:
        if self._popen is None:
            self._popen_timer.stop()
            return
        code = self._popen.poll()
        if code is None:
            return
        self._popen = None
        self._popen_timer.stop()
        self._on_finished(int(code), None)

    def _start_pyblock_tui(self, args_line: str) -> bool:
        script = locate_pyblock_script()
        if not script:
            return False
        self._command_display = args_line
        boot = (
            f"\n╔══════════════════════════════════════════════╗\n"
            f"║  VERITAS GLASS TERMINAL // {self.slot.upper():<16} ║\n"
            f"╚══════════════════════════════════════════════╝\n"
            f"[cwd] {self.workdir}\n"
            f"$ {python_exe()} {script}\n"
            f"[INFO] PyBlock to TUI (curses) — otwieram osobne okno konsoli Windows.\n"
            f"       STOP zamyka to okno. Glass Terminal nie emuluje curses.\n"
        )
        self._append(boot)
        flags = 0
        if os.name == "nt":
            flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010)
        try:
            self._popen = subprocess.Popen(
                [python_exe(), script],
                cwd=self.workdir,
                env=self._popen_env(),
                creationflags=flags,
            )
        except Exception as exc:
            self._popen = None
            self.last_error = str(exc)
            self._append(f"[ERROR] {self.last_error}\n")
            self.state_changed.emit(self.slot, "error")
            return False
        self._on_started()
        self._popen_timer.start()
        return True

    def start(self, command: str, workdir: Optional[str] = None) -> bool:
        args_line = (command or "").strip()
        if not args_line:
            self.last_error = "Pusta komenda"
            self.state_changed.emit(self.slot, "error")
            return False
        if self.is_running():
            return True

        if workdir and os.path.isdir(workdir):
            self.workdir = workdir

        self._command_display = args_line
        self._prep_process()

        if os.name == "nt" and is_pyblock_tui_command(args_line):
            if self._start_pyblock_tui(args_line):
                return True

        boot = (
            f"\n╔══════════════════════════════════════════════╗\n"
            f"║  VERITAS GLASS TERMINAL // {self.slot.upper():<16} ║\n"
            f"╚══════════════════════════════════════════════╝\n"
            f"[cwd] {self.workdir}\n"
            f"$ {args_line}\n"
        )
        self._append(boot)
        if os.name == "nt":
            self.process.start("cmd.exe", ["/d", "/s", "/c", args_line])
        else:
            self.process.start("/bin/sh", ["-c", args_line])
        if not self.process.waitForStarted(3500):
            self.last_error = self.process.errorString() or "Nie udało się uruchomić procesu"
            self._append(f"[ERROR] {self.last_error}\n")
            self._append(
                f"[HINT] Komenda nie wystartowała. Sprawdź PATH / Ustawienia.\n"
                f"{install_help_for(self.slot)}"
            )
            self.state_changed.emit(self.slot, "error")
            return False
        return True

    def run_user_line(self, line: str) -> bool:
        """Enter w terminalu: komenda powłoki (idle) albo stdin (proces ON)."""
        text = (line or "").strip()
        if not text:
            return False
        if self.is_running():
            self.write_line(text)
            return True
        low = text.lower()
        if low in ("cls", "clear"):
            self.log = self.log[:0]
            self._append("[cleared]\n")
            return True
        target = parse_cd_target(text)
        if target is not None:
            dest = resolve_cd_path(self.workdir, target)
            if os.path.isdir(dest):
                self.workdir = dest
                self._append(f"$ cd {dest}\n[cwd] {dest}\n")
                return True
            self._append(f"$ cd {target}\n[ERROR] brak katalogu: {dest}\n")
            return False
        cmd, hint = rewrite_cli_line(text)
        if hint and hint != self._last_hint:
            self._last_hint = hint
            self._append(f"[HINT] {hint}\n")
        return self.start(cmd or text)

    def stop(self, force: bool = False) -> None:
        if self._popen is not None:
            try:
                if force:
                    self._popen.kill()
                else:
                    self._popen.terminate()
            except Exception:
                try:
                    self._popen.kill()
                except Exception:
                    pass
            return
        if not self.is_running():
            return
        if force:
            self.process.kill()
        else:
            self.process.terminate()
            if not self.process.waitForFinished(2500):
                self.process.kill()

    def write_line(self, line: str) -> None:
        if self._popen is not None:
            return
        if not self.is_running():
            return
        data = (line.rstrip("\n") + "\n").encode("utf-8", errors="replace")
        self.process.write(QByteArray(data))

    def status_dict(self) -> Dict[str, Any]:
        running = self.is_running()
        uptime = (time.time() - self.started_at) if (running and self.started_at) else 0.0
        return {
            "slot": self.slot,
            "running": running,
            "uptime_sec": int(uptime),
            "command": self._command_display,
            "last_error": self.last_error,
            "cwd": self.workdir,
        }

    def _append(self, text: str) -> None:
        self.log += text
        if len(self.log) > _MAX_LOG_CHARS:
            self.log = self.log[-_MAX_LOG_CHARS:]
        self.output_received.emit(self.slot, text)

    def _on_ready_read(self) -> None:
        raw = bytes(self.process.readAllStandardOutput())
        if not raw:
            raw = bytes(self.process.readAllStandardError())
        if not raw:
            return
        try:
            text = raw.decode("utf-8", errors="replace")
        except Exception:
            text = raw.decode("latin-1", errors="replace")
        self._append(text)

    def _on_started(self) -> None:
        self.started_at = time.time()
        self.last_error = ""
        self.state_changed.emit(self.slot, "running")

    def _on_finished(self, code: int, _status) -> None:
        self.started_at = None
        self._append(f"\n[exit] code={code}\n")
        tail = self.log[-3500:] if self.log else ""
        if self._installing_pybitblock:
            self._installing_pybitblock = False
            if code == 0:
                launch = self._resume_after_pip or pyblock_entry_command()
                self._resume_after_pip = ""
                self._append("[AUTO] Zależność zainstalowana — startuję PyBlock...\n")
                QTimer.singleShot(80, lambda cmd=launch: self.start(cmd))
            else:
                self._append(
                    "[ERROR] pip install pybitblock nie powiódł się.\n"
                    "      Wpisz w polu (Enter lub START):\n"
                    "      git clone https://github.com/curly60e/pyblock.git\n"
                )
            self.state_changed.emit(self.slot, "stopped")
            return
        no_main = (
            "cannot be directly executed" in tail
            or "pybitblock.__main__" in tail
            or "No module named pybitblock.__main__" in tail
        )
        if self.slot == SLOT_PYBLOCK and code not in (0, None) and no_main:
            entry = pyblock_entry_command()
            if not self._entry_relaunch_done and "-m pybitblock" not in entry:
                self._entry_relaunch_done = True
                self._append("[AUTO] python -m pybitblock nie działa — startuję pyblock\n")
                QTimer.singleShot(80, lambda cmd=entry: self.start(cmd))
                self.state_changed.emit(self.slot, "stopped")
                return
        missing_curses = "No module named '_curses'" in tail or 'No module named "_curses"' in tail
        if (
            self.slot == SLOT_PYBLOCK
            and os.name == "nt"
            and code not in (0, None)
            and missing_curses
            and self._auto_pip_tries < 2
        ):
            self._auto_pip_tries += 1
            self._installing_pybitblock = True
            self._resume_after_pip = pyblock_entry_command()
            self._append("[AUTO] Brak _curses na Windows — instaluję windows-curses...\n")
            QTimer.singleShot(80, lambda: self.start(pip_install_windows_curses_command()))
            self.state_changed.emit(self.slot, "stopped")
            return
        missing_pkg = (
            "No module named pybitblock" in tail
            or "No module named 'pybitblock'" in tail
        )
        if (
            self.slot == SLOT_PYBLOCK
            and code not in (0, None)
            and missing_pkg
            and self._auto_pip_tries < 1
        ):
            self._auto_pip_tries += 1
            self._installing_pybitblock = True
            self._resume_after_pip = pyblock_entry_command()
            self._append("[AUTO] Brak pakietu w .venv — instaluję pybitblock...\n")
            QTimer.singleShot(80, lambda: self.start(pip_install_pybitblock_command()))
            self.state_changed.emit(self.slot, "stopped")
            return
        self.state_changed.emit(self.slot, "stopped")

    def _on_error(self, _err) -> None:
        self.last_error = self.process.errorString()
        self._append(f"[QProcess error] {self.last_error}\n")
        self.state_changed.emit(self.slot, "error")


class VeritasMiningController(QObject):
    """
    Centralny kontroler sesji PyBlock / PyBlockMiner.
    Przeżywa zamknięcie okna terminala; reaguje na wygaszacz (work mode).
    """

    mode_changed = pyqtSignal(str)
    status_changed = pyqtSignal(dict)
    output_received = pyqtSignal(str, str)

    def __init__(self, main_window):
        parent = main_window if isinstance(main_window, QObject) else None
        super().__init__(parent)
        self.main_window = main_window
        self.mode = MODE_INTERACTIVE
        self.sessions = {
            SLOT_PYBLOCK: ProcessSession(SLOT_PYBLOCK, self),
            SLOT_MINER: ProcessSession(SLOT_MINER, self),
        }
        for s in self.sessions.values():
            s.output_received.connect(self.output_received.emit)
            s.state_changed.connect(self._on_slot_state)

        self._ss_hooked = False
        self._hook_screensaver()
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._emit_status)
        self._status_timer.start(1500)

    def _cfg(self):
        return getattr(self.main_window, "config", None)

    def _hook_screensaver(self) -> None:
        if self._ss_hooked:
            return
        mgr = getattr(self.main_window, "screensaver_manager", None)
        if mgr is None:
            return
        try:
            mgr.screensaver_started.connect(self.enter_work_mode)
            mgr.screensaver_stopped.connect(self.exit_work_mode)
            self._ss_hooked = True
            logging.info("[MiningController] Podpięto sygnały wygaszacza (work mode).")
        except Exception as e:
            logging.warning(f"[MiningController] Hook screensaver: {e}")

    def ensure_screensaver_hooks(self) -> None:
        self._hook_screensaver()

    def command_for(self, slot: str) -> str:
        cfg = self._cfg()
        if slot == SLOT_MINER:
            default = "pyblockMiner"
            key = "pyblock_miner_command"
        else:
            default = "pyblock"
            key = "pyblock_command"
        if cfg is None:
            return default
        return str(cfg.get(key, default) or default)

    def start_slot(self, slot: str, command: Optional[str] = None) -> bool:
        sess = self.sessions.get(slot)
        if not sess:
            return False
        cmd = command or self.command_for(slot)
        resolved, hint = resolve_launch_command(cmd, slot)
        if hint and hint != getattr(sess, "_last_hint", None):
            sess._last_hint = hint
            sess._append(f"[HINT] {hint}\n")
        ok = sess.start(resolved)
        self._emit_status()
        return ok

    def run_line(self, slot: str, line: str) -> bool:
        sess = self.sessions.get(slot)
        if not sess:
            return False
        ok = sess.run_user_line(line)
        self._emit_status()
        return ok

    def stop_slot(self, slot: str, force: bool = False) -> None:
        sess = self.sessions.get(slot)
        if sess:
            sess.stop(force=force)
            self._emit_status()

    def write_to(self, slot: str, line: str) -> None:
        sess = self.sessions.get(slot)
        if sess:
            sess.write_line(line)

    def enter_work_mode(self) -> None:
        """Wygaszacz ON → tryb pracy (kopanie w tle)."""
        cfg = self._cfg()
        enabled = True if cfg is None else bool(cfg.get("screensaver_mining_work_mode", True))
        if not enabled:
            return

        prev = self.mode
        self.mode = MODE_WORK
        if cfg is not None:
            try:
                cfg.set("mining_work_mode_active", True)
            except Exception:
                pass

        autostart_miner = True if cfg is None else bool(cfg.get("screensaver_mining_autostart_miner", True))
        autostart_pyb = False if cfg is None else bool(cfg.get("screensaver_mining_autostart_pyblock", False))

        if autostart_miner and not self.sessions[SLOT_MINER].is_running():
            self.start_slot(SLOT_MINER)
        if autostart_pyb and not self.sessions[SLOT_PYBLOCK].is_running():
            self.start_slot(SLOT_PYBLOCK)

        # Terminal chowa się w trybie pracy — procesy zostają
        term = getattr(self.main_window, "glass_terminal", None)
        if term is not None:
            try:
                term._work_mode_hidden = True
                term.hide()
            except Exception:
                pass

        if prev != MODE_WORK:
            self.mode_changed.emit(MODE_WORK)
            logging.info("[MiningController] → WORK MODE (screensaver mining)")
        self._emit_status()

    def exit_work_mode(self) -> None:
        """Wygaszacz OFF → powrót do trybu interaktywnego."""
        cfg = self._cfg()
        if self.mode != MODE_WORK and not (cfg and cfg.get("mining_work_mode_active", False)):
            return

        pause_on_wake = False if cfg is None else bool(cfg.get("screensaver_mining_pause_on_wake", False))
        if pause_on_wake:
            for slot in (SLOT_MINER, SLOT_PYBLOCK):
                self.stop_slot(slot)
            self.mode = MODE_PAUSED
        else:
            self.mode = MODE_INTERACTIVE

        if cfg is not None:
            try:
                cfg.set("mining_work_mode_active", False)
            except Exception:
                pass

        term = getattr(self.main_window, "glass_terminal", None)
        if term is not None and getattr(term, "_work_mode_hidden", False):
            try:
                term._work_mode_hidden = False
                if cfg is None or cfg.get("glass_terminal_open", False):
                    term.show()
                    term.raise_()
            except Exception:
                pass

        self.mode_changed.emit(self.mode)
        logging.info(f"[MiningController] ← exit work mode → {self.mode}")
        self._emit_status()

    def snapshot(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "pyblock": self.sessions[SLOT_PYBLOCK].status_dict(),
            "miner": self.sessions[SLOT_MINER].status_dict(),
        }

    def _on_slot_state(self, slot: str, state: str) -> None:
        logging.debug(f"[MiningController] {slot} → {state}")
        self._emit_status()

    def _emit_status(self) -> None:
        self.status_changed.emit(self.snapshot())


class _TerminalPane(QWidget):
    """Jedna zakładka: log + linia wejścia + Start/Stop."""

    def __init__(self, slot: str, controller: VeritasMiningController, parent=None):
        super().__init__(parent)
        self.slot = slot
        self.controller = controller

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 6)
        lay.setSpacing(4)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(8000)
        self.output.setStyleSheet("""
            QPlainTextEdit {
                background-color: rgba(6, 10, 18, 230);
                color: #7dffa3;
                border: 1px solid rgba(0, 212, 255, 55);
                border-radius: 6px;
                font-family: Consolas, 'Cascadia Mono', monospace;
                font-size: 11px;
                padding: 6px;
            }
        """)
        lay.addWidget(self.output, stretch=1)

        row = QHBoxLayout()
        row.setSpacing(4)
        self.input = QLineEdit()
        self.input.setPlaceholderText("komenda › Enter   (gdy proces ON = stdin)")
        self.input.setToolTip(
            "Gdy nic nie działa: Enter / START uruchamia komendę z pola (pip, git, pyblock).\n"
            "Puste pole + START = pyblock. Gdy proces ON: Enter = stdin."
        )
        self.input.setStyleSheet("""
            QLineEdit {
                background: rgba(12, 18, 28, 220);
                color: #e6f7ff;
                border: 1px solid #00d4ff;
                border-radius: 4px;
                padding: 4px 8px;
                font-family: Consolas, monospace;
                font-size: 11px;
            }
        """)
        self.input.returnPressed.connect(self._send_input)
        row.addWidget(self.input, stretch=1)

        self.btn_start = QPushButton("▶ START")
        self.btn_start.setToolTip("Puste pole = start PyBlock. Tekst w polu = uruchom tę komendę (jak Enter).")
        self.btn_stop = QPushButton("■ STOP")
        for b, col in ((self.btn_start, "#50fa7b"), (self.btn_stop, "#ff5555")):
            b.setFixedHeight(26)
            b.setStyleSheet(f"""
                QPushButton {{
                    background: #121826; color: {col}; border: 1px solid {col};
                    border-radius: 4px; font-weight: bold; font-size: 10px;
                    font-family: Consolas; padding: 0 10px;
                }}
                QPushButton:hover {{ background: {col}; color: #000; }}
            """)
        self.btn_start.clicked.connect(self._start)
        self.btn_stop.clicked.connect(self._stop)
        row.addWidget(self.btn_start)
        row.addWidget(self.btn_stop)
        lay.addLayout(row)

        sess = controller.sessions[slot]
        if sess.log:
            self.output.setPlainText(sess.log)
            self.output.moveCursor(QTextCursor.End)
        controller.output_received.connect(self._on_output)
        controller.status_changed.connect(self._on_status)

    def _start(self) -> None:
        typed = (self.input.text() or "").strip()
        sess = self.controller.sessions.get(self.slot)
        if typed and sess is not None and not sess.is_running():
            self.input.clear()
            self.controller.run_line(self.slot, typed)
            return
        self.controller.start_slot(self.slot)

    def _stop(self) -> None:
        self.controller.stop_slot(self.slot)

    def _send_input(self) -> None:
        text = self.input.text()
        if not text:
            return
        self.input.clear()
        sess = self.controller.sessions.get(self.slot)
        if sess is not None and sess.is_running():
            self.controller.write_to(self.slot, text)
            self.output.appendPlainText(f"› {text}")
            return
        self.controller.run_line(self.slot, text)

    def _on_output(self, slot: str, text: str) -> None:
        if slot != self.slot:
            return
        self.output.moveCursor(QTextCursor.End)
        self.output.insertPlainText(text)
        self.output.moveCursor(QTextCursor.End)

    def _on_status(self, snap: dict) -> None:
        key = "miner" if self.slot == SLOT_MINER else "pyblock"
        running = bool(snap.get(key, {}).get("running"))
        self.btn_start.setEnabled(not running)
        self.btn_stop.setEnabled(running)


class VeritasGlassTerminal(QWidget):
    """
    Nowoczesny, elegancki 3D glass terminal — pływające okno companion-style.
    Uruchamiany z płytki 3D (chip TERM) lub menu kontekstowego.
    """

    closed_by_user = pyqtSignal()

    def __init__(self, parent_widget=None, controller: Optional[VeritasMiningController] = None):
        super().__init__(None)
        self.parent_widget = parent_widget
        self.controller = controller
        self._drag_pos: Optional[QPoint] = None
        self._work_mode_hidden = False

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(520, 320)

        cfg = parent_widget.config if (parent_widget and hasattr(parent_widget, "config")) else None
        w = int(cfg.get("glass_terminal_w", 740) if cfg else 740)
        h = int(cfg.get("glass_terminal_h", 440) if cfg else 440)
        self.resize(max(520, w), max(320, h))

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(0)

        self.frame = QFrame()
        self.frame.setObjectName("glass_term_frame")
        self.frame.setStyleSheet("""
            QFrame#glass_term_frame {
                background-color: rgba(8, 12, 22, 248);
                border: 1.5px solid #00d4ff;
                border-radius: 10px;
            }
        """)
        fl = QVBoxLayout(self.frame)
        fl.setContentsMargins(8, 6, 8, 8)
        fl.setSpacing(4)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        self.lbl_title = QLabel("⬡ VERITAS GLASS TERMINAL")
        self.lbl_title.setFont(create_font("Consolas", 9, bold=True))
        self.lbl_title.setStyleSheet("color: #00d4ff; background: transparent;")
        hdr.addWidget(self.lbl_title)

        self.lbl_mode = QLabel("INTERACTIVE")
        self.lbl_mode.setFont(create_font("Consolas", 8, bold=True))
        self.lbl_mode.setStyleSheet(
            "color: #50fa7b; background: rgba(16,24,36,200); border: 1px solid #50fa7b;"
            "border-radius: 3px; padding: 1px 6px;"
        )
        hdr.addWidget(self.lbl_mode)
        hdr.addStretch()

        self.btn_work = QPushButton("⚙ WORK")
        self.btn_work.setToolTip("Ręcznie przełącz tryb pracy (jak wygaszacz)")
        self.btn_work.setFixedSize(58, 18)
        self.btn_work.setStyleSheet(self._chip_qss("#f1fa8c"))
        self.btn_work.clicked.connect(self._toggle_work_manual)

        self.btn_help = QPushButton("📖 HELP")
        self.btn_help.setToolTip("Instrukcja instalacji PyBlock / PyBlockMiner (GaltRanch / GitHub)")
        self.btn_help.setFixedSize(58, 18)
        self.btn_help.setStyleSheet(self._chip_qss("#00d4ff"))
        self.btn_help.clicked.connect(self._show_install_help)

        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(20, 18)
        self.btn_close.setStyleSheet(self._chip_qss("#ff5555"))
        self.btn_close.clicked.connect(self._close_terminal)

        hdr.addWidget(self.btn_work)
        hdr.addWidget(self.btn_help)
        hdr.addWidget(self.btn_close)
        fl.addLayout(hdr)

        self.tabs = QTabWidget()
        configure_unclipped_tabs(self.tabs)
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(0, 212, 255, 60);
                border-radius: 6px;
                background: rgba(6, 10, 18, 180);
            }
            QTabBar::tab {
                background: #121826; color: #8ab4c8; padding: 5px 14px;
                border: 1px solid #1e2a3a; border-top-left-radius: 4px;
                border-top-right-radius: 4px; margin-right: 2px;
                font-family: Consolas; font-size: 10px; font-weight: bold;
            }
            QTabBar::tab:selected {
                background: #0d1520; color: #00d4ff; border-color: #00d4ff;
            }
        """)
        if self.controller:
            self.tabs.addTab(_TerminalPane(SLOT_PYBLOCK, self.controller), "PyBlock")
            self.tabs.addTab(_TerminalPane(SLOT_MINER, self.controller), "PyBlockMiner")
        fl.addWidget(self.tabs, stretch=1)

        # Status + grip
        foot = QHBoxLayout()
        self.lbl_status = QLabel("ready")
        self.lbl_status.setFont(create_font("Consolas", 8))
        self.lbl_status.setStyleSheet("color: #7a90a8; background: transparent;")
        foot.addWidget(self.lbl_status, stretch=1)
        grip = QSizeGrip(self.frame)
        foot.addWidget(grip, 0, Qt.AlignBottom | Qt.AlignRight)
        fl.addLayout(foot)

        root.addWidget(self.frame)

        if self.controller:
            self.controller.mode_changed.connect(self._on_mode)
            self.controller.status_changed.connect(self._on_status)
            self._on_mode(self.controller.mode)
            self._on_status(self.controller.snapshot())

        # Boot banner
        QTimer.singleShot(50, self._boot_banner)

    @staticmethod
    def _chip_qss(color: str) -> str:
        return f"""
            QPushButton {{
                background: #121826; color: {color}; border: 1px solid {color};
                border-radius: 3px; font-size: 9px; font-weight: bold; font-family: Consolas;
            }}
            QPushButton:hover {{ background: {color}; color: #000; }}
        """

    def _boot_banner(self) -> None:
        if not self.controller:
            return
        for slot in (SLOT_PYBLOCK, SLOT_MINER):
            sess = self.controller.sessions[slot]
            if not sess.log:
                sess._append(BOOT_BANNER.strip() + "\n\n")
                sess._append(install_help_for(slot))

    def _show_install_help(self) -> None:
        if not self.controller:
            return
        idx = self.tabs.currentIndex() if self.tabs else 0
        slot = SLOT_MINER if idx == 1 else SLOT_PYBLOCK
        sess = self.controller.sessions[slot]
        sess._append("\n" + install_help_for(slot))
        pane = self.tabs.currentWidget()
        if pane is not None and hasattr(pane, "output"):
            pane.output.moveCursor(QTextCursor.End)

    def _on_mode(self, mode: str) -> None:
        colors = {
            MODE_WORK: ("#f1fa8c", "WORK MODE"),
            MODE_PAUSED: ("#ff79c6", "PAUSED"),
            MODE_INTERACTIVE: ("#50fa7b", "INTERACTIVE"),
        }
        col, label = colors.get(mode, ("#50fa7b", mode.upper()))
        self.lbl_mode.setText(label)
        self.lbl_mode.setStyleSheet(
            f"color: {col}; background: rgba(16,24,36,200); border: 1px solid {col};"
            f"border-radius: 3px; padding: 1px 6px;"
        )

    def _on_status(self, snap: dict) -> None:
        pb = snap.get("pyblock", {})
        mn = snap.get("miner", {})
        parts = [
            f"mode={snap.get('mode', '?')}",
            f"pyblock={'ON' if pb.get('running') else 'off'}",
            f"miner={'ON' if mn.get('running') else 'off'}",
        ]
        if mn.get("running") and mn.get("uptime_sec"):
            parts.append(f"miner↑{mn['uptime_sec']}s")
        idx = self.tabs.currentIndex() if self.tabs else 0
        tab_cwd = (mn if idx == 1 else pb).get("cwd") or ""
        if tab_cwd:
            short = tab_cwd if len(tab_cwd) <= 48 else "…" + tab_cwd[-47:]
            parts.append(short)
        self.lbl_status.setText(" · ".join(parts))

    def _toggle_work_manual(self) -> None:
        if not self.controller:
            return
        if self.controller.mode == MODE_WORK:
            self.controller.exit_work_mode()
        else:
            self.controller.enter_work_mode()

    def _close_terminal(self) -> None:
        cfg = getattr(self.parent_widget, "config", None) if self.parent_widget else None
        if cfg is not None:
            try:
                cfg.set("glass_terminal_open", False)
                geo = self.geometry()
                cfg.set("glass_terminal_x", geo.x())
                cfg.set("glass_terminal_y", geo.y())
                cfg.set("glass_terminal_w", geo.width())
                cfg.set("glass_terminal_h", geo.height())
                cfg.save()
            except Exception:
                pass
        self.hide()
        self.closed_by_user.emit()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and event.y() < 36:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        factor = 1.06 if delta > 0 else (1 / 1.06)
        nw = max(480, min(1400, int(self.width() * factor)))
        nh = max(300, min(1000, int(self.height() * factor)))
        self.resize(nw, nh)
        event.accept()


def get_or_create_mining_controller(main_window) -> VeritasMiningController:
    ctrl = getattr(main_window, "mining_controller", None)
    if ctrl is None:
        ctrl = VeritasMiningController(main_window)
        main_window.mining_controller = ctrl
    else:
        ctrl.ensure_screensaver_hooks()
    return ctrl
