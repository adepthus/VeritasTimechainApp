# -*- coding: utf-8 -*-
"""Smoke tests: Glass Terminal + Mining Work Mode ↔ Screensaver integration."""
from __future__ import annotations

import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication

app = QApplication.instance() or QApplication(sys.argv)


def test_mining_controller_work_mode_cycle(tmp_path, monkeypatch):
    from glass_terminal import (
        VeritasMiningController,
        MODE_INTERACTIVE,
        MODE_WORK,
        MODE_PAUSED,
        SLOT_MINER,
    )

    class _Cfg:
        def __init__(self):
            self._d = {
                "screensaver_mining_work_mode": True,
                "screensaver_mining_autostart_miner": False,  # don't spawn real process
                "screensaver_mining_autostart_pyblock": False,
                "screensaver_mining_pause_on_wake": False,
                "pyblock_command": "python -c \"print('ok')\"",
                "pyblock_miner_command": "python -c \"print('miner')\"",
                "glass_terminal_open": False,
                "mining_work_mode_active": False,
            }

        def get(self, k, default=None):
            return self._d.get(k, default)

        def set(self, k, v):
            self._d[k] = v

        def save(self):
            pass

    class _Win:
        def __init__(self):
            self.config = _Cfg()
            self.screensaver_manager = None
            self.glass_terminal = None

    win = _Win()
    ctrl = VeritasMiningController(win)
    assert ctrl.mode == MODE_INTERACTIVE

    ctrl.enter_work_mode()
    assert ctrl.mode == MODE_WORK
    assert win.config.get("mining_work_mode_active") is True

    ctrl.exit_work_mode()
    assert ctrl.mode == MODE_INTERACTIVE
    assert win.config.get("mining_work_mode_active") is False

    win.config.set("screensaver_mining_pause_on_wake", True)
    ctrl.enter_work_mode()
    ctrl.exit_work_mode()
    assert ctrl.mode == MODE_PAUSED


def test_glass_terminal_constructs():
    from glass_terminal import VeritasGlassTerminal, VeritasMiningController

    class _Cfg:
        def get(self, k, default=None):
            defaults = {
                "glass_terminal_w": 640,
                "glass_terminal_h": 400,
                "pyblock_command": "python -c pass",
                "pyblock_miner_command": "python -c pass",
            }
            return defaults.get(k, default)

        def set(self, *a, **k):
            pass

        def save(self):
            pass

    class _Win:
        config = _Cfg()
        screensaver_manager = None
        glass_terminal = None

    win = _Win()
    ctrl = VeritasMiningController(win)
    term = VeritasGlassTerminal(win, controller=ctrl)
    assert term.tabs.count() == 2
    assert "GLASS TERMINAL" in term.lbl_title.text().upper()
    snap = ctrl.snapshot()
    assert "pyblock" in snap and "miner" in snap
    term.close()


def test_plate_terminal_hit_rect_registered():
    """Hit-rect TERM/MESH muszą być w rejestrze i uwzględniać pad płytki 28/24."""
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QPoint
    from timechain_app_qt import TimechainWidgetQt

    app = QApplication.instance() or QApplication([])
    win = TimechainWidgetQt()
    win.config.set("widget_template", "3d_glass_plate")
    win.config.set("widget_scale_factor", 1.0)
    win.config.set("hud_show_mesh_telemetry", True)
    win.config.set("glass_plate_visual_mode", "classic")
    win.adjust_window_size()

    target = win.canvas_widget
    rects = target.get_buttons_rects()
    assert "mesh_toggle" in rects
    assert "terminal_toggle" in rects
    mesh = rects["mesh_toggle"]
    term = rects["terminal_toggle"]
    # Pad 28/24 + display inset 18/22 → header Y ≈ 52
    assert mesh.y() >= 48, f"mesh.y={mesh.y()} — brak offsetu pad_t"
    assert term.x() > mesh.x(), "TERM musi być na prawo od MESH"
    assert target.get_hovered_button(QPoint(mesh.center().x(), mesh.center().y())) == "mesh_toggle"
    assert target.get_hovered_button(QPoint(term.center().x(), term.center().y())) == "terminal_toggle"
    win.close()


def test_install_help_mentions_galtranch():
    from glass_terminal import install_help_for, SLOT_PYBLOCK, SLOT_MINER, INSTALL_HELP_MINER
    pyb = install_help_for(SLOT_PYBLOCK)
    mn = install_help_for(SLOT_MINER)
    assert "curly60e/pyblock" in pyb
    assert "pybitblock" in pyb
    assert "GaltRanch/pyblock-miner" in mn
    assert "build.sh" in mn or "cargo build" in mn
    assert "GaltRanch" in INSTALL_HELP_MINER


def test_glass_terminal_boot_contains_install_help():
    from glass_terminal import VeritasGlassTerminal, VeritasMiningController, INSTALL_HELP_PYBLOCK

    class _Cfg:
        def get(self, k, default=None):
            return {"glass_terminal_w": 640, "glass_terminal_h": 400}.get(k, default)

        def set(self, *a, **k):
            pass

        def save(self):
            pass

    class _Win:
        config = _Cfg()
        screensaver_manager = None
        glass_terminal = None

    win = _Win()
    ctrl = VeritasMiningController(win)
    term = VeritasGlassTerminal(win, controller=ctrl)
    term._boot_banner()
    assert "pybitblock" in ctrl.sessions["pyblock"].log
    assert "GaltRanch/pyblock-miner" in ctrl.sessions["miner"].log
    assert hasattr(term, "btn_help")
    term.close()


def test_rewrite_cli_line_pip_and_wrong_module():
    from glass_terminal import rewrite_cli_line, resolve_launch_command, python_exe

    cmd, hint = rewrite_cli_line("pip install pybitblock")
    assert "-m" in cmd and "pip" in cmd
    assert "pybitblock" in cmd
    assert python_exe() in cmd or "python" in cmd.lower()
    assert hint

    cmd, hint = rewrite_cli_line("python -m pyblock")
    assert "-m pybitblock" not in cmd
    assert "pyblock" in cmd.lower()

    cmd, hint = rewrite_cli_line("python -m pybitblock")
    assert "-m pybitblock" not in cmd
    assert "pyblock" in cmd.lower()


def test_resolve_launch_command_defaults_to_pybitblock_module():
    from glass_terminal import resolve_launch_command, python_exe

    cmd, hint = resolve_launch_command("pyblock", "pyblock")
    assert "pyblock" in cmd.lower()

    cmd, _ = resolve_launch_command("python -m pyblock", "pyblock")
    assert "-m pybitblock" not in cmd
    assert "pyblock" in cmd.lower()

    miner, _ = resolve_launch_command("pyblockMiner", "miner")
    assert miner == "pyblockMiner"


def test_pyblock_entry_uses_same_interpreter_not_python3():
    from glass_terminal import pyblock_entry_command, python_exe, rewrite_cli_line

    cmd = pyblock_entry_command()
    assert "python3" not in cmd.lower().split()
    assert python_exe() in cmd or cmd.strip() == "pyblock" or "PyBlock.py" in cmd
    rewritten, _ = rewrite_cli_line("pyblock")
    assert "python3" not in rewritten.lower().split()


def test_is_pyblock_tui_command():
    from glass_terminal import is_pyblock_tui_command

    assert is_pyblock_tui_command(r"C:\venv\python.exe C:\venv\Lib\site-packages\pybitblock\PyBlock.py")
    assert not is_pyblock_tui_command("pip install pybitblock")


def test_rewrite_does_not_touch_git_clone():
    from glass_terminal import rewrite_cli_line

    cmd, hint = rewrite_cli_line("git clone https://github.com/curly60e/pyblock.git")
    assert cmd.startswith("git clone")
    assert "github.com/curly60e/pyblock.git" in cmd
    assert hint == ""


def test_parse_cd_and_run_user_line_cd(tmp_path):
    from glass_terminal import (
        parse_cd_target,
        resolve_cd_path,
        ProcessSession,
        SLOT_PYBLOCK,
    )

    assert parse_cd_target("cd") is not None
    assert parse_cd_target("pip install x") is None
    dest = resolve_cd_path(str(tmp_path), ".")
    assert os.path.isdir(dest)

    nested = tmp_path / "lab"
    nested.mkdir()
    sess = ProcessSession(SLOT_PYBLOCK)
    sess.workdir = str(tmp_path)
    assert sess.run_user_line("cd lab") is True
    assert sess.workdir == str(nested)
    assert "[cwd]" in sess.log
    assert sess.run_user_line("cd missing_dir_xyz") is False

