# -*- coding: utf-8 -*-
"""Thin Single-Source-of-Truth re-export shim for `veritas_lite.veritas_ai_receipt`.

License: Apache-2.0 (see LICENSE and NOTICE).
"""
from __future__ import annotations

import sys

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.veritas_ai_receipt import (  # noqa: E402, F401
    build_receipt_markdown,
    main,
    write_receipt,
)

__all__ = [
    "build_receipt_markdown",
    "main",
    "write_receipt",
]

if __name__ == "__main__":
    sys.exit(main())
