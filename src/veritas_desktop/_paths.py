# -*- coding: utf-8 -*-
"""Path resolution helpers for `veritas_desktop` (source checkout and frozen bundles)."""
from __future__ import annotations

import sys
from pathlib import Path


def repo_root() -> Path:
    """Return the workspace repository root (or PyInstaller ``_MEIPASS`` when frozen)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parents[2]


def rust_core_dir() -> Path:
    """Return the release target directory for the optional ``veritas_core`` Rust extension."""
    return repo_root() / "crates" / "veritas_core" / "target" / "release"
