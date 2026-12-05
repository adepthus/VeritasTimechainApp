# -*- coding: utf-8 -*-
"""Wspólna sonda zależności: prawdziwy import, wersja, tekst wyjątku.

find_spec nie zastępuje importu. Uszkodzona biblioteka (zły wheel, mieszanka
buildów w _internal) przechodzi find_spec i wybucha dopiero przy imporcie.
"""
from __future__ import annotations

import importlib
import importlib.metadata
import os
import sys
import traceback
from datetime import datetime, timezone


# Moduły, bez których zamrożony program nie ma prawa udawać, że wystartował.
SELFTEST_MODULES = (
    ("veritas_lite", "veritas-lite"),
    ("requests", "requests"),
    ("urllib3", "urllib3"),
    ("certifi", "certifi"),
    ("idna", "idna"),
    ("charset_normalizer", "charset_normalizer"),
    ("PyQt5", "PyQt5"),
    ("PIL", "Pillow"),
    ("embit", "embit"),
    ("numpy", "numpy"),
    ("qrcode", "qrcode"),
    ("cryptography", "cryptography"),
)


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def startup_error_log_path() -> str:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "VeritasTimechain")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "startup_error.log")


def write_startup_error(heading: str, body: str) -> str:
    path = startup_error_log_path()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"\n===== {stamp} {heading} =====\n")
        handle.write(format_runtime_context() + "\n")
        handle.write(body.rstrip() + "\n")
    return path


def format_runtime_context() -> str:
    return (
        f"Python: {sys.version.split()[0]} ({sys.executable})\n"
        f"frozen: {is_frozen()}\n"
        f"_MEIPASS: {getattr(sys, '_MEIPASS', '')}"
    )


def probe_import(import_name: str, dist_name: str | None = None) -> dict:
    """Importuje moduł. Zwraca ok, wersję albo typ i tekst wyjątku."""
    result = {
        "module": import_name,
        "ok": False,
        "version": None,
        "error_type": None,
        "error": None,
        "traceback": None,
    }
    try:
        if import_name == "veritas_lite" or import_name.startswith("veritas_lite."):
            from _veritas_lite_bridge import ensure_veritas_lite
            ensure_veritas_lite()
        module = importlib.import_module(import_name)
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)
        result["traceback"] = traceback.format_exc()
        return result

    result["ok"] = True
    version = getattr(module, "__version__", None) or getattr(module, "version", None)
    if not version:
        for candidate in (dist_name, import_name.split(".")[0]):
            if not candidate:
                continue
            try:
                version = importlib.metadata.version(candidate)
                break
            except Exception:
                version = None
    result["version"] = str(version) if version else None
    return result


def missing_dependency_message(module_name: str, probe: dict) -> str:
    """Komunikat dla dialogu. W trybie zamrożonym nie proponuje pip."""
    body = probe.get("traceback") or f"{probe.get('error_type')}: {probe.get('error')}"
    log_path = write_startup_error(module_name, body)
    err = f"{probe.get('error_type')}: {probe.get('error')}"
    ctx = format_runtime_context()
    if is_frozen():
        return (
            f"Uszkodzona instalacja — moduł '{module_name}' nie daje się zaimportować.\n\n"
            f"{err}\n\n"
            f"{ctx}\n\n"
            "Zainstaluj aplikację ponownie. W zamrożonym programie nie ma środowiska pakietów.\n"
            f"Log: {log_path}"
        )
    cmd = f"{sys.executable} -m pip install {module_name}"
    return (
        f"Brak lub uszkodzenie modułu '{module_name}'.\n\n"
        f"{err}\n\n"
        f"{ctx}\n\n"
        f"Zainstaluj w terminalu:\n    {cmd}\n\n"
        f"Log: {log_path}"
    )


def run_selftest() -> tuple[bool, str]:
    """Importuje krytyczne moduły. Niezerowy wynik oznacza uszkodzone środowisko."""
    lines = [format_runtime_context(), ""]
    failed = []
    for import_name, dist_name in SELFTEST_MODULES:
        probed = probe_import(import_name, dist_name)
        if probed["ok"]:
            lines.append(f"OK   {import_name} {probed.get('version') or ''}".rstrip())
        else:
            failed.append(import_name)
            lines.append(f"FAIL {import_name}: {probed.get('error_type')}: {probed.get('error')}")
            if probed.get("traceback"):
                lines.append(probed["traceback"].rstrip())
    if failed:
        report = "\n".join(lines)
        log_path = write_startup_error("selftest", report)
        report += f"\n\nSelftest nie powiódł się: {', '.join(failed)}\nLog: {log_path}\n"
        return False, report
    lines.append("")
    lines.append(f"Selftest OK ({len(SELFTEST_MODULES)} modułów).")
    return True, "\n".join(lines) + "\n"
