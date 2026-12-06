# -*- coding: utf-8 -*-
"""Resolve the Single-Source-of-Truth Layer 1 `veritas_lite` package.

License: Apache-2.0 (see LICENSE and NOTICE).

Resolution order:
  1. Standard installed package (`pip install veritas-lite>=1.1.0,<2.0.0` or
     `pip install -e ../veritas-lite-clean`) — also used inside PyInstaller bundles.
  2. Local developer sibling checkout (`VERITAS_LITE_PATH`, `../veritas-lite-clean`,
     or `../veritas-lite`) when running directly from a source tree without editable install.
  3. Fail-closed `ImportError` with explicit install instructions.
"""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from types import ModuleType


def ensure_veritas_lite() -> ModuleType:
    """Import and return `veritas_lite`, adding a sibling dev checkout to sys.path only if needed."""
    try:
        return importlib.import_module("veritas_lite")
    except ImportError:
        pass

    try:
        from veritas_desktop._paths import repo_root as _pkg_repo_root
        repo_root = _pkg_repo_root()
    except ImportError:
        repo_root = Path(__file__).resolve().parents[3]
    candidates = []
    env_path = os.environ.get("VERITAS_LITE_PATH")
    if env_path:
        candidates.append(Path(env_path))
    candidates.extend([
        repo_root.parent / "veritas-lite-clean",
        repo_root.parent / "veritas-lite",
    ])
    for cand in candidates:
        if (cand / "veritas_lite" / "__init__.py").is_file():
            cand_str = str(cand)
            if cand_str not in sys.path:
                sys.path.insert(0, cand_str)
            return importlib.import_module("veritas_lite")

    raise ImportError(
        "Required Layer 1 dependency 'veritas-lite>=1.1.0,<2.0.0' is not installed. "
        "Install it with `pip install 'veritas-lite>=1.1.0,<2.0.0'` or for local dev: "
        "`pip install -e ../veritas-lite-clean` (or set VERITAS_LITE_PATH)."
    )
