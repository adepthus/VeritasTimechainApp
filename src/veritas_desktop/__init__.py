# -*- coding: utf-8 -*-
"""Veritas Notary Desktop — trust-bounded modular package layout."""
from __future__ import annotations

from ._compat import LEGACY_MODULE_MAP, install_legacy_import_aliases
from ._paths import repo_root, rust_core_dir

SUBPACKAGES = ("notary", "signing", "ai", "network", "ui", "workbench")

install_legacy_import_aliases()

__all__ = [
    "LEGACY_MODULE_MAP",
    "SUBPACKAGES",
    "install_legacy_import_aliases",
    "repo_root",
    "rust_core_dir",
]
