# -*- coding: utf-8 -*-
"""Regression suite verifying trust-bounded src/veritas_desktop package layout and single-identity aliases."""
from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

import veritas_desktop


ROOT = Path(__file__).resolve().parent.parent


def test_six_trust_bounded_subpackages_exist():
    assert veritas_desktop.SUBPACKAGES == ("notary", "signing", "ai", "network", "ui", "workbench")
    for zone in veritas_desktop.SUBPACKAGES:
        mod = importlib.import_module(f"veritas_desktop.{zone}")
        assert mod.__name__ == f"veritas_desktop.{zone}"


def test_repo_root_and_rust_core_paths():
    root = veritas_desktop.repo_root()
    assert root.resolve() == ROOT.resolve()
    assert (root / "pyproject.toml").is_file()
    assert (root / "run.py").is_file()
    assert (root / "locales").is_dir()
    assert veritas_desktop.rust_core_dir() == root / "crates" / "veritas_core" / "target" / "release"


def test_single_identity_canonical_vs_legacy_imports():
    pairs = [
        ("veritas_desktop.notary.veritas_engine", "veritas_engine"),
        ("veritas_desktop.signing.hwi_engine", "hwi_engine"),
        ("veritas_desktop.ai.veritas_check", "veritas_check"),
        ("veritas_desktop.network.node_engine", "node_engine"),
        ("veritas_desktop.ui.timechain_config", "timechain_config"),
        ("veritas_desktop.ui.notary_widget", "notary_widget"),
        ("veritas_desktop.ui.notary_widget.controller", "notary_widget.controller"),
        ("veritas_desktop.workbench.shader_step_budget", "shader_step_budget"),
    ]
    for canonical, legacy in pairs:
        canon_mod = importlib.import_module(canonical)
        leg_mod = importlib.import_module(legacy)
        assert canon_mod is leg_mod, f"Identity split for {canonical} vs {legacy}"
        assert canon_mod.__name__ == canonical


def test_single_identity_legacy_then_canonical_in_fresh_process():
    from conftest import _HOST_APPDATA

    env = os.environ.copy()
    host_appdata = os.environ.get("VERITAS_HOST_APPDATA") or _HOST_APPDATA
    if host_appdata:
        env["APPDATA"] = host_appdata
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    code = (
        "import veritas_desktop, importlib;"
        "a = importlib.import_module('veritas_engine');"
        "b = importlib.import_module('veritas_desktop.notary.veritas_engine');"
        "assert a is b, 'identity mismatch';"
        "assert b.__name__ == 'veritas_desktop.notary.veritas_engine';"
        "nw1 = importlib.import_module('notary_widget.controller');"
        "nw2 = importlib.import_module('veritas_desktop.ui.notary_widget.controller');"
        "assert nw1 is nw2;"
        "print('OK')"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.stdout.strip() == "OK"


def test_minimal_tracked_root_python_files():
    res = subprocess.run(
        ["git", "ls-files", "*.py"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    root_py = [line for line in res.stdout.splitlines() if line and "/" not in line]
    assert set(root_py) == {"build_executable.py", "check_deps.py", "conftest.py", "run.py"}
    assert len(root_py) <= 5
