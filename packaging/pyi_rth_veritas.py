# PyInstaller runtime hook — MUSI być przed importem PyQt5.
import os
import sys

if getattr(sys, "frozen", False):
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    meipass = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    for sub in (
        os.path.join("PyQt5", "Qt5", "plugins"),
        os.path.join("PyQt5", "Qt", "plugins"),
        os.path.join("qt5_plugins"),
    ):
        p = os.path.join(meipass, sub)
        if os.path.isdir(p):
            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = p
            break
    qpa = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", "")
    if "cv2" in qpa.lower():
        os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
    try:
        import veritas_desktop
        veritas_desktop.install_legacy_import_aliases()
    except Exception:
        pass
