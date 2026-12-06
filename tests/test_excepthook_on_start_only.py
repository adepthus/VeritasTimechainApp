# -*- coding: utf-8 -*-
"""Regresja: import timechain_app_qt nie może instalować globalnego sys.excepthook
(okno 'Błąd Krytyczny Veritas Timechain' na pulpicie podczas testów). Hook instaluje main()."""
import inspect
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_import_does_not_install_excepthook():
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONDONTWRITEBYTECODE="1")
    # Keep the host APPDATA so this fresh interpreter still sees the user-site (Pillow).
    from conftest import _HOST_APPDATA
    if _HOST_APPDATA:
        env["APPDATA"] = _HOST_APPDATA
    src_dir = os.path.join(HERE, "src")
    env["PYTHONPATH"] = src_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    code = ("import sys; import veritas_desktop.ui.timechain_app_qt as m; "
            "print('HOOK_INSTALLED' if sys.excepthook is m.global_excepthook else 'HOOK_CLEAN')")
    r = subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=180)
    assert r.returncode == 0, (r.stderr or "")[-2000:]
    assert "HOOK_CLEAN" in r.stdout
    assert "HOOK_INSTALLED" not in r.stdout


def test_main_installs_excepthook():
    import timechain_app_qt as m
    assert callable(m.install_global_excepthook)
    assert "install_global_excepthook()" in inspect.getsource(m.main)
    prev = sys.excepthook
    try:
        m.install_global_excepthook()
        assert sys.excepthook is m.global_excepthook
    finally:
        sys.excepthook = prev
