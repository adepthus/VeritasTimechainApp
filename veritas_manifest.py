# -*- coding: utf-8 -*-
"""Thin Single-Source-of-Truth re-export shim for `veritas_lite.veritas_manifest`.

License: Apache-2.0 (see LICENSE and NOTICE).
"""
from __future__ import annotations

import sys

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.veritas_manifest import (  # noqa: E402, F401
    SCHEMA,
    SKIP_DIR_NAMES,
    build_manifest,
    compare_manifests,
    iter_manifest_files,
    load_manifest,
    main,
    manifest_bytes,
    rel_posix,
    root_sha256,
    write_manifest,
)

__all__ = [
    "SCHEMA",
    "SKIP_DIR_NAMES",
    "build_manifest",
    "compare_manifests",
    "iter_manifest_files",
    "load_manifest",
    "main",
    "manifest_bytes",
    "rel_posix",
    "root_sha256",
    "write_manifest",
]

if __name__ == "__main__":
    sys.exit(main())
