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

import importlib
import inspect
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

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


def check_document(
    doc: Any,
    *,
    require_pqc: bool = False,
    expected_pubkey: Optional[str] = None,
    expected_pqc_pubkey: Optional[str] = None,
    expected_verifier_pubkeys: Optional[Union[Sequence[str], str]] = None,
    expected_verifier_pqc_pubkeys: Optional[Union[Sequence[str], str]] = None,
    allow_unpinned_verifiers: bool = True,
) -> Reason:
    """Return None when compliant, else one machine-readable failure token."""
    lite_params = inspect.signature(_lite_check_document).parameters
    lite_kwargs: Dict[str, Any] = {"require_pqc": require_pqc}
    if "expected_pubkey" in lite_params:
        lite_kwargs["expected_pubkey"] = expected_pubkey
    if "expected_pqc_pubkey" in lite_params:
        lite_kwargs["expected_pqc_pubkey"] = expected_pqc_pubkey
    if "expected_verifier_pubkeys" in lite_params:
        lite_kwargs["expected_verifier_pubkeys"] = expected_verifier_pubkeys
    if "expected_verifier_pqc_pubkeys" in lite_params:
        lite_kwargs["expected_verifier_pqc_pubkeys"] = expected_verifier_pqc_pubkeys
    if "allow_unpinned_verifiers" in lite_params:
        lite_kwargs["allow_unpinned_verifiers"] = bool(allow_unpinned_verifiers)

    ok, reason = _lite_check_document(doc, **lite_kwargs)
    if not ok:
        return reason or "SCHEMA"

    if not allow_unpinned_verifiers:
        eff_require_pqc = bool(
            require_pqc
            or expected_pqc_pubkey is not None
            or expected_verifier_pqc_pubkeys is not None
        )
        em = doc.get("epistemic_mass") if isinstance(doc, dict) else None
        verif = em.get("m_verifiability") if isinstance(em, dict) else None
        if isinstance(verif, dict):
            v_state = str(verif.get("state") or "").strip().upper()
            if v_state in ("CHALLENGED", "SETTLED_BY_ORACLE", "SETTLED_BY_CONSENSUS"):
                if expected_verifier_pubkeys is None and expected_verifier_pqc_pubkeys is None:
                    return "UNPINNED_VERIFIER"
                if eff_require_pqc and (
                    expected_verifier_pubkeys is None or expected_verifier_pqc_pubkeys is None
                ):
                    return "UNPINNED_VERIFIER"

    return _final_l1(doc)


def check_path(
    path: str,
    *,
    require_pqc: bool = False,
    expected_pubkey: Optional[str] = None,
    expected_pqc_pubkey: Optional[str] = None,
    expected_verifier_pubkeys: Optional[Union[Sequence[str], str]] = None,
    expected_verifier_pqc_pubkeys: Optional[Union[Sequence[str], str]] = None,
    allow_unpinned_verifiers: bool = True,
) -> Reason:
    if not os.path.isfile(path):
        return "USAGE"
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return "USAGE"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "SCHEMA"
    if text.startswith("\ufeff"):
        return "SCHEMA"
    strict_loads = importlib.import_module("veritas_lite._json_strict").strict_json_loads
    try:
        doc = strict_loads(text)
    except (json.JSONDecodeError, ValueError):
        return "SCHEMA"
    return check_document(
        doc,
        require_pqc=require_pqc,
        expected_pubkey=expected_pubkey,
        expected_pqc_pubkey=expected_pqc_pubkey,
        expected_verifier_pubkeys=expected_verifier_pubkeys,
        expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
        allow_unpinned_verifiers=allow_unpinned_verifiers,
    )


def main(argv=None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    require_pqc = False
    allow_unpinned_verifiers = False
    expected_pubkey: Optional[str] = None
    expected_pqc_pubkey: Optional[str] = None
    expected_verifier_pubkeys: Optional[List[str]] = None
    expected_verifier_pqc_pubkeys: Optional[List[str]] = None
    seen_expected_pubkey = False
    seen_expected_pqc_pubkey = False
    usage_error = False
    positional: List[str] = []

    i = 0
    while i < len(raw_args):
        tok = raw_args[i]
        if tok == "--require-pqc":
            require_pqc = True
        elif tok == "--allow-unpinned-verifiers":
            allow_unpinned_verifiers = True
        elif tok == "--expected-pubkey":
            if seen_expected_pubkey or i + 1 >= len(raw_args):
                usage_error = True
                if i + 1 < len(raw_args) and not raw_args[i + 1].startswith("-"):
                    i += 1
            else:
                seen_expected_pubkey = True
                i += 1
                expected_pubkey = raw_args[i]
        elif tok.startswith("--expected-pubkey="):
            if seen_expected_pubkey:
                usage_error = True
            else:
                seen_expected_pubkey = True
                expected_pubkey = tok.split("=", 1)[1]
        elif tok == "--expected-pqc-pubkey":
            if seen_expected_pqc_pubkey or i + 1 >= len(raw_args):
                usage_error = True
                if i + 1 < len(raw_args) and not raw_args[i + 1].startswith("-"):
                    i += 1
            else:
                seen_expected_pqc_pubkey = True
                i += 1
                expected_pqc_pubkey = raw_args[i]
        elif tok.startswith("--expected-pqc-pubkey="):
            if seen_expected_pqc_pubkey:
                usage_error = True
            else:
                seen_expected_pqc_pubkey = True
                expected_pqc_pubkey = tok.split("=", 1)[1]
        elif tok == "--expected-verifier-pubkey":
            if i + 1 >= len(raw_args):
                usage_error = True
            else:
                i += 1
                if expected_verifier_pubkeys is None:
                    expected_verifier_pubkeys = []
                expected_verifier_pubkeys.append(raw_args[i])
        elif tok.startswith("--expected-verifier-pubkey="):
            if expected_verifier_pubkeys is None:
                expected_verifier_pubkeys = []
            expected_verifier_pubkeys.append(tok.split("=", 1)[1])
        elif tok == "--expected-verifier-pqc-pubkey":
            if i + 1 >= len(raw_args):
                usage_error = True
            else:
                i += 1
                if expected_verifier_pqc_pubkeys is None:
                    expected_verifier_pqc_pubkeys = []
                expected_verifier_pqc_pubkeys.append(raw_args[i])
        elif tok.startswith("--expected-verifier-pqc-pubkey="):
            if expected_verifier_pqc_pubkeys is None:
                expected_verifier_pqc_pubkeys = []
            expected_verifier_pqc_pubkeys.append(tok.split("=", 1)[1])
        else:
            positional.append(tok)
        i += 1

    if (
        usage_error
        or len(positional) != 1
        or not positional[0]
        or positional[0].startswith("-")
        or not os.path.isfile(positional[0])
    ):
        _err("USAGE")
        return 2
    reason = check_path(
        positional[0],
        require_pqc=require_pqc,
        expected_pubkey=expected_pubkey,
        expected_pqc_pubkey=expected_pqc_pubkey,
        expected_verifier_pubkeys=expected_verifier_pubkeys,
        expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
        allow_unpinned_verifiers=allow_unpinned_verifiers,
    )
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
