# -*- coding: utf-8 -*-
"""Desktop CHECK-V1 adapter over Single-Source-of-Truth `veritas_lite.veritas_check`.

License: Apache-2.0 (see LICENSE and NOTICE).

Delegates all core CHECK-V1 verification (`SCHEMA`, `SCALAR_TRUTH`,
`LEGACY_NONCANONICAL`, `SELF_CERTIFIED`, `SCORE_MISMATCH`, `HASH_MISMATCH`,
`SEAL`, `SIGNATURE`) to `veritas_lite.veritas_check.check_document`, appends the
optional desktop dual-rail L1 check (`_final_l1`), and preserves the desktop CLI
contract (`zgodne`/`niezgodne` stdout, exit code 2 on missing usage args).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

if not getattr(sys, "frozen", False):
    _src_dir = str(Path(__file__).resolve().parents[2])
    if _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)
import veritas_desktop as _veritas_desktop  # noqa: E402
_veritas_desktop.install_legacy_import_aliases()

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.extensions.dual_rail import (  # noqa: E402
    FINAL_DUAL_RAIL_INTENT as FINAL_INTENT,
    FINAL_DUAL_RAIL_TARGET as FINAL_RAIL,
    validate_dual_rail_final_l1,
)
from veritas_lite.veritas_check import (  # noqa: E402, F401
    PARAMS_VERSION,
    PROFILE,
    SCHEMA,
    UNVERIFIED_NOTICE,
    check_document as _lite_check_document,
)

Doc = Dict[str, Any]
Reason = Optional[str]


def _out(data: bytes) -> None:
    buf = getattr(sys.stdout, "buffer", None)
    if buf is not None:
        buf.write(data)
        buf.flush()
    else:
        sys.stdout.write(data.decode("ascii"))
        sys.stdout.flush()


def _err(token: str) -> None:
    data = (token + "\n").encode("ascii")
    buf = getattr(sys.stderr, "buffer", None)
    if buf is not None:
        buf.write(data)
        buf.flush()
    else:
        sys.stderr.write(token + "\n")
        sys.stderr.flush()


def _final_l1(doc: Doc) -> Reason:
    l1 = doc.get("l1")
    if l1 is None:
        return None
    if not isinstance(l1, dict):
        return "SCHEMA"
    if l1.get("intent") != FINAL_INTENT:
        return None
    if l1.get("rail") != FINAL_RAIL:
        return "SCHEMA"
    try:
        errs, _notes = validate_dual_rail_final_l1(l1)
    except Exception:
        return "SCHEMA"
    return "SCHEMA" if errs else None


def check_document(doc: Any, *, require_pqc: bool = False) -> Reason:
    """Return None when compliant, else one machine-readable failure token."""
    ok, reason = _lite_check_document(doc, require_pqc=require_pqc)
    if not ok:
        return reason or "SCHEMA"
    return _final_l1(doc)


def check_path(path: str, *, require_pqc: bool = False) -> Reason:
    try:
        raw = open(path, "rb").read()
    except OSError:
        return "USAGE"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "SCHEMA"
    if text.startswith("\ufeff"):
        return "SCHEMA"
    try:
        doc = json.loads(text)
    except json.JSONDecodeError:
        return "SCHEMA"
    return check_document(doc, require_pqc=require_pqc)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    require_pqc = False
    if "--require-pqc" in args:
        require_pqc = True
        args.remove("--require-pqc")
    if len(args) != 1 or not args[0] or args[0].startswith("-") or not os.path.isfile(args[0]):
        _err("USAGE")
        return 2
    reason = check_path(args[0], require_pqc=require_pqc)
    if reason == "USAGE":
        _err("USAGE")
        return 2
    if reason:
        _out(b"niezgodne\n")
        _err(reason)
        return 1
    _out(b"zgodne\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
