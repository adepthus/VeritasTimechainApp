#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Powierzchnia builda: run.py, capture_engine, spec, installer."""
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_run_py_exists_and_entry():
    src = open(os.path.join(HERE, "run.py"), encoding="utf-8").read()
    assert "from veritas_desktop.ui.timechain_app_qt import main" in src
    assert "freeze_support" in src
    assert "SetCurrentProcessExplicitAppUserModelID" in src


def test_capture_engine_constructs_without_qt_callbacks():
    from capture_engine import CaptureManager

    hits = []

    class Cfg(dict):
        def get(self, k, default=None):
            return dict.get(self, k, default)

    cm = CaptureManager(
        config=Cfg(),
        get_watermark_text_func=lambda: "TEST",
        get_data_snapshot_func=lambda: {},
        get_current_glyph_func=lambda: "",
        get_current_seal_id_func=lambda: "blake2b_ab",
        on_success_func=lambda p, k: hits.append(("ok", p, k)),
        on_error_func=lambda m: hits.append(("err", m)),
        on_progress_func=lambda a, b, c: None,
        on_pre_capture_func=lambda: None,
        on_post_capture_func=lambda: None,
    )
    assert callable(cm.capture_screenshot)
    assert callable(cm._stamp_batch_mixed)


def test_spec_no_upx_no_removed_kwargs():
    src = open(os.path.join(HERE, "timechain.spec"), encoding="utf-8").read()
    assert "upx=False" in src
    assert "win_no_prefer_redirects" not in src
    assert "win_private_assemblies" not in src
    assert "capture_engine" in src
    assert "bip39_engine" in src
    assert '["run.py"]' in src or "['run.py']" in src


def test_installer_valid_guid():
    src = open(os.path.join(HERE, "scripts", "06_installer.iss"), encoding="utf-8").read()
    m = re.search(r"AppId=\{\{([0-9A-Fa-f-]{36})\}\}", src)
    assert m, "AppId musi być hex GUID"
    assert "ArchitecturesInstallIn64BitMode" in src


def test_core_requirements_has_embit_pyqt():
    src = open(os.path.join(HERE, "requirements-core.txt"), encoding="utf-8").read()
    assert "embit" in src
    assert "PyQt5" in src
    assert "Pillow" in src


def test_run_selftest_survives_windowed_none_stdout_stderr(monkeypatch):
    """Regression: PyInstaller console=False EXEs launched by Inno Setup have sys.stdout/sys.stderr == None."""
    import sys
    import run as run_mod
    import veritas_desktop.ui.dependency_probe as probe_mod

    monkeypatch.setattr(probe_mod, "run_selftest", lambda: (True, "Selftest OK (12 modułów).\n"))
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)

    assert run_mod._run_selftest() == 0

    run_mod._ensure_std_streams()
    assert sys.stdout is not None and sys.stderr is not None
    sys.stdout.write("noop\n")
    sys.stderr.write("noop\n")
    sys.stdout.close()
    sys.stderr.close()
