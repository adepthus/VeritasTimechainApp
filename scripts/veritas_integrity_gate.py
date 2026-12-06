# -*- coding: utf-8 -*-
"""Veritas Integrity Gate — thin delegating wrapper over `veritas_lite.veritas_integrity_gate`.

License: Apache-2.0 (see LICENSE and NOTICE).

Exit 0 only when the AI bundle verifies fail-closed against the given content bytes.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"
for _p in (str(_SRC), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import veritas_desktop  # noqa: E402
veritas_desktop.install_legacy_import_aliases()

from _veritas_lite_bridge import ensure_veritas_lite  # noqa: E402

ensure_veritas_lite()

from veritas_lite.veritas_integrity_gate import (  # noqa: E402
    _BANNER_FAIL,
    _BANNER_OK,
    main as _lite_gate_main,
)


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    # Pure single-rail path delegates straight to Layer 1 `veritas_lite.veritas_integrity_gate`.
    if "--require-dual-rail-final" not in raw_argv:
        return _lite_gate_main(raw_argv)

    p = argparse.ArgumentParser(description="Integrity gate over veritas_ai_verify (with optional dual-rail).")
    p.add_argument("--bundle", required=True)
    p.add_argument("--content", required=True)
    p.add_argument("--require-signature", action="store_true")
    p.add_argument("--require-envelope-signature", action="store_true")
    p.add_argument("--require-canonical-mass", action="store_true")
    p.add_argument("--require-dual-rail-final", action="store_true")
    args = p.parse_args(raw_argv)

    bundle = Path(args.bundle)
    content = Path(args.content)
    if not bundle.is_file() or not content.is_file():
        print(_BANNER_FAIL)
        return 2

    from veritas_ai_verify import main as desktop_verify_main

    vargs = [str(bundle), "--content", str(content)]
    if args.require_signature:
        vargs.append("--require-signature")
    if args.require_envelope_signature:
        vargs.append("--require-envelope-signature")
    if args.require_canonical_mass:
        vargs.append("--require-canonical-mass")
    if args.require_dual_rail_final:
        vargs.append("--require-dual-rail-final")

    code = desktop_verify_main(vargs)
    if code == 0:
        print(_BANNER_OK)
        return 0
    print(_BANNER_FAIL)
    return code if code else 1


if __name__ == "__main__":
    sys.exit(main())
