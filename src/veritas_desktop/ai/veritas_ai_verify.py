# -*- coding: utf-8 -*-
"""Desktop adapter over Single-Source-of-Truth `veritas_lite.veritas_ai_verify`.

License: Apache-2.0 (see LICENSE and NOTICE).

Delegates all core fail-closed bundle verification, two-layer `bundle_digest`
signature checks, deterministic `M_irreversibility.score` recomputation, and
BIP-340 Anti-Self-Certification to `veritas_lite.veritas_ai_verify`, while adding
desktop optional `--require-dual-rail-final` validation via
`veritas_lite.extensions.dual_rail`.
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

if not getattr(sys, "frozen", False):
    _src_dir = str(Path(__file__).resolve().parents[2])
    if _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)
import veritas_desktop as _veritas_desktop  # noqa: E402
_veritas_desktop.install_legacy_import_aliases()

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.extensions.dual_rail import (  # noqa: E402, F401
    FINAL_DUAL_RAIL_INTENT,
    FINAL_DUAL_RAIL_TARGET,
    validate_dual_rail_final_l1,
)
from veritas_lite.veritas_ai_bundle import SCHEMA  # noqa: E402
from veritas_lite.veritas_ai_verify import (  # noqa: E402, F401
    EPISTEMIC_MASS_STATUS_CANONICAL,
    EPISTEMIC_MASS_STATUS_INVALID,
    EPISTEMIC_MASS_STATUS_LEGACY,
    LEGACY_NONCANONICAL_NOTE,
    classify_epistemic_mass,
    validate_epistemic_mass_section as _lite_validate_epistemic_mass_section,
    validate_op_return_hex,
    verify_bundle_dict as _lite_verify_bundle_dict,
)
from veritas_lite.veritas_engine import format_epistemic_mass_report  # noqa: E402


def _enrich_errs(errs: List[str]) -> List[str]:
    """Attach bilingual Polish diagnostic hints so legacy desktop tests remain green."""
    out: List[str] = []
    for e in errs:
        extra = ""
        if "forbidden top-level scalar" in e and ": " in e:
            prefix, rest = e.split(": ", 1)
            out.append(f"{prefix}: niedozwolony pojedynczy skalar — {rest}")
            continue
        if "forbidden scalar value" in e or "forbidden scalar" in e:
            extra = " [niedozwolony pojedynczy skalar]"
        elif "missing required decomposition" in e:
            extra = " [brak wymaganej dekompozycji]"
        elif "cannot derive state" in e:
            extra = " [niedozwolona próba wyprowadzenia stanu]"
        elif "requires non-empty mechanism and evidence_ref" in e:
            for st in ("SETTLED_BY_ORACLE", "SETTLED_BY_CONSENSUS"):
                if st in e:
                    extra = f" [stan {st} wymaga niepustego 'mechanism' oraz 'evidence_ref']"
                    break
        elif "multiparty_witness_quorum requires at least 2" in e:
            extra = " [M >= 2]"
        elif "BIP-340 Schnorr signature INVALID" in e:
            extra = " [NIEPOPRAWNY]"
        elif "missing public key" in e:
            extra = " [brak klucza]"
        elif "BLAKE2b mismatch:" in e:
            extra = " [Blake2b mismatch]"
        out.append(e + extra if extra else e)
    return out


def _enrich_notes(notes: List[str]) -> List[str]:
    out: List[str] = []
    for n in notes:
        if ("full-envelope signature OK" in n or "content-sha256-only signature OK" in n) and "Schnorr OK" not in n:
            out.append(n + " [podpis Schnorr OK]")
        else:
            out.append(n)
    return out


def validate_epistemic_mass_section(
    epistemic_mass: Any,
    *,
    seal: Optional[Dict[str, Any]] = None,
    l1: Optional[Dict[str, Any]] = None,
    identity: Optional[Dict[str, Any]] = None,
    claimant_pubkey: Optional[str] = None,
    claimant_pubkeys: Optional[Sequence[str]] = None,
    bundle_digest: Optional[str] = None,
    content_sha256: Optional[str] = None,
    claimant_pqc_pubkeys: Optional[Sequence[str]] = None,
    require_pqc: bool = False,
) -> Tuple[List[str], List[str]]:
    errs, notes = _lite_validate_epistemic_mass_section(
        epistemic_mass,
        seal=seal,
        l1=l1,
        identity=identity,
        claimant_pubkey=claimant_pubkey,
        claimant_pubkeys=claimant_pubkeys,
        bundle_digest=bundle_digest,
        content_sha256=content_sha256,
        claimant_pqc_pubkeys=claimant_pqc_pubkeys,
        require_pqc=require_pqc,
    )
    return _enrich_errs(errs), _enrich_notes(notes)


def _symmetric_unpinned_verifier_errors(
    bundle: Dict[str, Any],
    *,
    eff_require_pqc: bool,
    expected_verifier_pubkeys: Optional[Union[Sequence[str], str]],
    expected_verifier_pqc_pubkeys: Optional[Union[Sequence[str], str]],
) -> List[str]:
    """Fail-closed symmetric UNPINNED_VERIFIER policy (matching veritas-lite v1.3.0 / AuditV123.lean)."""
    em = bundle.get("epistemic_mass") if isinstance(bundle, dict) else None
    verif = em.get("m_verifiability") if isinstance(em, dict) else None
    if not isinstance(verif, dict):
        return []
    v_state = str(verif.get("state") or "").strip().upper()
    if v_state not in ("CHALLENGED", "SETTLED_BY_ORACLE", "SETTLED_BY_CONSENSUS"):
        return []
    if expected_verifier_pubkeys is None and expected_verifier_pqc_pubkeys is None:
        return [
            f"UNPINNED_VERIFIER: m_verifiability.state={v_state} requires caller-supplied "
            "--expected-verifier-pubkey / --expected-verifier-pqc-pubkey allowlist to block "
            "single-actor Sybil keys (pass --allow-unpinned-verifiers to opt out)"
        ]
    if eff_require_pqc and (
        expected_verifier_pubkeys is None or expected_verifier_pqc_pubkeys is None
    ):
        return [
            f"UNPINNED_VERIFIER: hybrid PQC verification with m_verifiability.state={v_state} "
            "requires BOTH --expected-verifier-pubkey and --expected-verifier-pqc-pubkey "
            "allowlists (pass --allow-unpinned-verifiers to opt out)"
        ]
    return []


def verify_bundle_dict(
    bundle: Dict[str, Any],
    content_path: Optional[str] = None,
    require_signature: bool = False,
    require_dual_rail_final: bool = False,
    require_canonical_mass: bool = False,
    require_envelope_signature: bool = False,
    require_pqc: bool = False,
    *,
    expected_pubkey: Optional[str] = None,
    expected_pqc_pubkey: Optional[str] = None,
    expected_verifier_pubkeys: Optional[Union[Sequence[str], str]] = None,
    expected_verifier_pqc_pubkeys: Optional[Union[Sequence[str], str]] = None,
    allow_unpinned_verifiers: bool = True,
) -> Tuple[List[str], List[str]]:
    """Fail-closed bundle verification delegating core checks to `veritas_lite`."""
    eff_require_pqc = bool(
        require_pqc
        or expected_pqc_pubkey is not None
        or expected_verifier_pqc_pubkeys is not None
    )
    eff_require_sig = bool(require_signature or expected_pubkey is not None)

    lite_params = inspect.signature(_lite_verify_bundle_dict).parameters
    lite_kwargs: Dict[str, Any] = {
        "content_path": content_path,
        "require_signature": eff_require_sig,
        "require_canonical_mass": require_canonical_mass,
        "require_envelope_signature": require_envelope_signature,
        "require_pqc": eff_require_pqc,
    }
    if "expected_verifier_pubkeys" in lite_params:
        lite_kwargs["expected_verifier_pubkeys"] = expected_verifier_pubkeys
    if "expected_verifier_pqc_pubkeys" in lite_params:
        lite_kwargs["expected_verifier_pqc_pubkeys"] = expected_verifier_pqc_pubkeys
    if "allow_unpinned_verifiers" in lite_params:
        lite_kwargs["allow_unpinned_verifiers"] = bool(allow_unpinned_verifiers)

    errs, notes = _lite_verify_bundle_dict(bundle, **lite_kwargs)

    if any(
        pin is not None
        for pin in (
            expected_pubkey,
            expected_pqc_pubkey,
            expected_verifier_pubkeys,
            expected_verifier_pqc_pubkeys,
        )
    ):
        vl_verify = importlib.import_module("veritas_lite.veritas_ai_verify")
        pin_fn = getattr(vl_verify, "verify_bundle_key_pins", None)
        if callable(pin_fn):
            for p_err in pin_fn(
                bundle,
                expected_pubkey=expected_pubkey,
                expected_pqc_pubkey=expected_pqc_pubkey,
                expected_verifier_pubkeys=expected_verifier_pubkeys,
                expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
            ):
                if p_err not in errs:
                    errs.append(p_err)

    if not allow_unpinned_verifiers and not any("UNPINNED_VERIFIER" in e for e in errs):
        errs.extend(
            _symmetric_unpinned_verifier_errors(
                bundle,
                eff_require_pqc=eff_require_pqc,
                expected_verifier_pubkeys=expected_verifier_pubkeys,
                expected_verifier_pqc_pubkeys=expected_verifier_pqc_pubkeys,
            )
        )

    l1 = bundle.get("l1") if isinstance(bundle, dict) else None
    is_dual = isinstance(l1, dict) and l1.get("intent") == FINAL_DUAL_RAIL_INTENT
    if is_dual or require_dual_rail_final:
        d_errs, d_notes = validate_dual_rail_final_l1(l1)
        errs.extend(d_errs)
        notes.extend(d_notes)

    errs = list(dict.fromkeys(errs))
    return _enrich_errs(errs), _enrich_notes(notes)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Fail-closed verifier for veritas_ai_bundle_v1 (delegated to veritas-lite + optional dual-rail)."
    )
    p.add_argument("bundle", help="Path to veritas_ai_bundle_v1 JSON")
    p.add_argument("--content", help="Optional content file to re-hash", default=None)
    p.add_argument("--require-signature", action="store_true", help="Fail if no valid Schnorr signature")
    p.add_argument(
        "--require-envelope-signature",
        action="store_true",
        help="Fail unless signed with two-layer veritas/bundle-sig/v1 or hybrid v2 scheme",
    )
    p.add_argument(
        "--require-pqc",
        action="store_true",
        help="Fail unless verified with hybrid BIP-340 + SLH-DSA-SHA2-128s or ML-DSA-87 (veritas/bundle-sig/v2) and PQC attestations",
    )
    p.add_argument(
        "--require-dual-rail-final",
        action="store_true",
        help="Fail if l1 lacks a valid final_version_dual_rail proof",
    )
    p.add_argument(
        "--require-canonical-mass",
        "--require-canonical-audit",
        dest="require_canonical_mass",
        action="store_true",
        help="Fail if epistemic_mass is LEGACY_NONCANONICAL (alias: --require-canonical-audit)",
    )
    p.add_argument(
        "--expected-pubkey",
        default=None,
        help="Pin publisher BIP-340 x-only pubkey (64 lowercase hex chars)",
    )
    p.add_argument(
        "--expected-pqc-pubkey",
        default=None,
        help="Pin publisher PQC pubkey (SLH-DSA hex, ML-DSA-87 base64, or 'sha256:<64-hex>' fingerprint; implies v2)",
    )
    p.add_argument(
        "--expected-verifier-pubkey",
        action="append",
        default=None,
        help="Pin allowlisted external verifier/challenger BIP-340 x-only pubkey (64 lowercase hex; repeatable/comma-separated)",
    )
    p.add_argument(
        "--expected-verifier-pqc-pubkey",
        action="append",
        default=None,
        help="Pin allowlisted external verifier/challenger PQC pubkey or 'sha256:<64-hex>' fingerprint (repeatable/comma-separated; implies v2)",
    )
    p.add_argument(
        "--allow-unpinned-verifiers",
        action="store_true",
        help="Allow CHALLENGED/SETTLED_* bundles without verifier allowlist pins (warning: vulnerable to single-actor Sybil keys)",
    )
    args = p.parse_args(argv)

    strict_load = importlib.import_module("veritas_lite._json_strict").strict_json_load_file
    try:
        bundle = strict_load(args.bundle)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("FAIL", args.bundle)
        print(" epistemic_mass_status:", EPISTEMIC_MASS_STATUS_INVALID)
        print(" -", f"cannot load bundle JSON: {exc}")
        return 1

    errs, notes = verify_bundle_dict(
        bundle,
        args.content,
        require_signature=args.require_signature,
        require_dual_rail_final=args.require_dual_rail_final,
        require_canonical_mass=args.require_canonical_mass,
        require_envelope_signature=args.require_envelope_signature,
        require_pqc=args.require_pqc,
        expected_pubkey=args.expected_pubkey,
        expected_pqc_pubkey=args.expected_pqc_pubkey,
        expected_verifier_pubkeys=args.expected_verifier_pubkey,
        expected_verifier_pqc_pubkeys=args.expected_verifier_pqc_pubkey,
        allow_unpinned_verifiers=bool(args.allow_unpinned_verifiers),
    )
    em_status = classify_epistemic_mass(bundle)
    if errs:
        print("FAIL", args.bundle)
        print(" epistemic_mass_status:", em_status)
        for e in errs:
            print(" -", e)
        return 1
    print("OK", SCHEMA, args.bundle)
    print(" content_sha256:", bundle.get("content_sha256"))
    print(" seal_id:", (bundle.get("seal") or {}).get("seal_id"))
    print(" epistemic_mass_status:", em_status)
    em_section = bundle.get("epistemic_mass")
    if isinstance(em_section, dict):
        print(format_epistemic_mass_report(em_section))
    for n in notes:
        print(" *", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
