#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Entry point — źródło (python run.py) i zamrożony EXE (PyInstaller).
"""
from __future__ import annotations

import multiprocessing
import os
import sys


def _ensure_std_streams() -> None:
    """Bind None stdout/stderr to os.devnull in consoleless (windowed) Windows EXEs."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _prepare_environment() -> None:
    _ensure_std_streams()
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
        os.chdir(base)
        meipass = getattr(sys, "_MEIPASS", base)
        for candidate in (
            os.path.join(meipass, "PyQt5", "Qt5", "plugins"),
            os.path.join(meipass, "PyQt5", "Qt", "plugins"),
            os.path.join(base, "_internal", "PyQt5", "Qt5", "plugins"),
        ):
            if os.path.isdir(candidate):
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = candidate
                break
        # OpenCV potrafi nadpisać plugin path — zdejmujemy, jeśli wskazuje na cv2
        qpa = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", "")
        if "cv2" in qpa.lower():
            os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        os.chdir(here)
        src_dir = os.path.join(here, "src")
        for path_entry in (here, src_dir):
            if os.path.isdir(path_entry) and path_entry not in sys.path:
                sys.path.insert(0, path_entry)

    import veritas_desktop
    veritas_desktop.install_legacy_import_aliases()

    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "veritas.timechain.widget.21.5"
            )
        except Exception:
            pass


def _run_selftest() -> int:
    from veritas_desktop.ui.dependency_probe import run_selftest
    ok, report = run_selftest()
    stream = sys.stdout
    if stream is not None:
        try:
            stream.write(report)
            stream.flush()
        except OSError:
            pass
    return 0 if ok else 1


def main() -> None:
    if "--selftest" in sys.argv:
        _prepare_environment()
        raise SystemExit(_run_selftest())
    if "--notary-widget" in sys.argv:
        _prepare_environment()
        from veritas_desktop.ui.notary_widget import run_notary_widget
        compact = "--compact" in sys.argv
        extra = [a for a in sys.argv[1:] if not a.startswith("-")]
        raise SystemExit(run_notary_widget(initial_path=extra[0] if extra else None, compact=compact))
    _prepare_environment()
    try:
        from veritas_desktop.ui.timechain_app_qt import main as qt_main
        qt_main()
    except Exception as err:
        import logging
        logging.critical(f"Krytyczny błąd startu aplikacji: {err}", exc_info=True)
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"Nie udało się uruchomić aplikacji Veritas Timechain:\n\n{err}\n\nUruchom: check_deps.py lub scripts\\04_install_python_deps.bat aby zainstalować wymagane biblioteki.",
                    "Błąd Startu — Veritas Timechain",
                    0x10 | 0x10000
                )
            except Exception:
                pass
        raise


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
