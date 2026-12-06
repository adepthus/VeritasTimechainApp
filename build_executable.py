#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Cross-Platform Build & Packaging Script
================================================================
Buduje i weryfikuje autonomiczne pakiety wykonywalne dla systemów:
- Windows 11 (x64 natywny .EXE + wygaszacz .SCR)
- Linux (x86_64 / aarch64 ELF)
- macOS (Universal Binary / App Bundle)

Obsługuje dołączanie shaderów, tłumaczeń locales, ikon i zasobów kryptograficznych.
"""

import os
import sys
import shutil
import platform
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def verify_build_environment():
    """Weryfikuje dostępność narzędzi kompilacji i zależności."""
    print("================================================================")
    print(" VERITAS TIMECHAIN SUITE — CROSS-PLATFORM BUILD ENVIRONMENT     ")
    print("================================================================")
    print(f"• System operacyjny: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"• Python Interpreter: {sys.executable} (v{sys.version.split()[0]})")
    print(f"• Katalog źródłowy:   {SCRIPT_DIR}")

    # Sprawdzenie zasobów
    required_assets = [
        "celtic_knot.png",
        "celtic_knot.ico",
        "locales/pl.json",
        "locales/en.json",
        os.path.join("src", "veritas_desktop", "workbench", "shader_presets.py"),
    ]
    missing = []
    for a in required_assets:
        p = os.path.join(SCRIPT_DIR, a)
        if not os.path.exists(p):
            missing.append(a)
    
    if missing:
        print(f"[-] BŁĄD: Brakujące zasoby: {missing}")
        return False
    print("[✓] Wszystkie kluczowe zasoby obecne.")
    return True

def run_pyinstaller_build(target_type="widget"):
    """
    Uruchamia budowanie z użyciem PyInstaller.
    target_type: 'widget' (aplikacja główna) lub 'screensaver' (wygaszacz Windows .SCR)
    """
    try:
        import PyInstaller
        print(f"[✓] Wykryto PyInstaller v{PyInstaller.__version__}")
    except ImportError:
        print("[!] PyInstaller nie jest zainstalowany w bieżącym środowisku.")
        print("    Zainstaluj go poleceniem: pip install pyinstaller")
        return False

    dist_dir = os.path.join(SCRIPT_DIR, "dist")
    build_dir = os.path.join(SCRIPT_DIR, "build")
    
    entry_point = "run.py" if target_type == "widget" else os.path.join("src", "veritas_desktop", "workbench", "screensaver.py")
    app_name = "VeritasTimechain" if target_type == "widget" else "VeritasScreensaver"

    if platform.system() == "Windows" and target_type == "widget":
        spec = os.path.join(SCRIPT_DIR, "timechain.spec")
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", spec]
        print(f"\n[EXEC] Windows widget → {spec} (onedir, zgodny z installer.iss)")
        res = subprocess.run(cmd, cwd=SCRIPT_DIR)
        if res.returncode == 0:
            print(f"[✓] Pomyślnie zbudowano {app_name} w katalogu: {dist_dir}")
            return True
        print(f"[-] Błąd podczas budowania (kod wyjścia: {res.returncode})")
        return False

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir" if platform.system() == "Linux" else "--onefile",
        "--windowed",
        "--paths", os.path.join(SCRIPT_DIR, "src"),
        "--name", app_name,
        "--icon", os.path.join(SCRIPT_DIR, "celtic_knot.ico"),
        "--add-data", f"{os.path.join(SCRIPT_DIR, 'celtic_knot.png')}{os.pathsep}.",
        "--add-data", f"{os.path.join(SCRIPT_DIR, 'locales')}{os.pathsep}locales",
        "--hidden-import", "PyQt5.QtCore",
        "--hidden-import", "PyQt5.QtGui",
        "--hidden-import", "PyQt5.QtWidgets",
        "--hidden-import", "embit",
        "--hidden-import", "veritas_desktop",
        "--hidden-import", "veritas_desktop.signing.signature_utils",
        "--hidden-import", "veritas_desktop.notary.streaming_seal_engine",
        os.path.join(SCRIPT_DIR, entry_point)
    ]

    print(f"\n[EXEC] Budowanie {target_type} ({app_name})...")
    res = subprocess.run(cmd, cwd=SCRIPT_DIR)
    if res.returncode == 0:
        print(f"[✓] Pomyślnie zbudowano {app_name} w katalogu: {dist_dir}")
        return True
    else:
        print(f"[-] Błąd podczas budowania (kod wyjścia: {res.returncode})")
        return False

if __name__ == "__main__":
    if not verify_build_environment():
        sys.exit(1)
    
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify_only"
    if mode == "--build-all":
        ok_w = run_pyinstaller_build("widget")
        ok_s = run_pyinstaller_build("screensaver")
        sys.exit(0 if (ok_w and ok_s) else 1)
    elif mode == "--build-widget":
        ok = run_pyinstaller_build("widget")
        sys.exit(0 if ok else 1)
    elif mode == "--build-screensaver":
        ok = run_pyinstaller_build("screensaver")
        sys.exit(0 if ok else 1)
    else:
        print("\nTryb weryfikacji środowiska zakończony pomyślnie.")
        print("Aby uruchomić pełną kompilację, użyj: python3 build_executable.py --build-all")
        sys.exit(0)
