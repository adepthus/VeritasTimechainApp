# -*- coding: utf-8 -*-
"""Desktop adapter over Single-Source-of-Truth `veritas_lite.veritas_ai_bundle`.

License: Apache-2.0 (see LICENSE and NOTICE).

Delegates canonical bundle building, two-layer `bundle_digest` signing, and structural
validation to `veritas_lite.veritas_ai_bundle` + `veritas_lite.extensions.dual_rail`,
retaining only desktop config/proof helpers (`identity_from_config`, `seal_from_proof_dict`)
and optional dual-rail (`confirmations_xbt`) mass parameters (plus BIP-341 `XBT-P2C-v1`).
"""
from __future__ import annotations

import importlib
import inspect
from typing import Any, Dict, List, Optional, Sequence

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.extensions.dual_rail import (  # noqa: E402, F401
    FINAL_DUAL_RAIL_INTENT,
    FINAL_DUAL_RAIL_TARGET,
    PSBT_IN_TAP_MERKLE_ROOT_TYPE,
    XBT_P2C_COMMIT_DOMAIN,
    XBT_P2C_SCHEMA,
    build_dual_rail_final_l1,
    compute_xbt_p2c_commitment,
    compute_xbt_p2c_output,
    tweak_xbt_p2c_privkey,
    tweak_xbt_p2c_privkey_from_commitment,
    verify_xbt_p2c_output,
)
from veritas_lite.veritas_ai_bundle import (  # noqa: E402, F401
    AUTHOR_COMMITMENT_FIELDS,
    BUNDLE_SIG_SCHEME_V1,
    SCHEMA,
    build_ai_bundle as _lite_build_ai_bundle,
    canonical_bundle_signing_bytes,
    compute_bundle_digest,
    validate_ai_bundle_structure,
    write_ai_bundle,
)
from veritas_lite.veritas_engine import compute_epistemic_mass  # noqa: E402


def _resolve_xbt_alias(xbt_val: Any, xtb_val: Any, name: str) -> Any:
    if xbt_val is not None and xtb_val is not None:
        if xbt_val != xtb_val:
            raise ValueError(f"conflicting {name}_xbt and legacy {name}_xtb values")
        return xbt_val
    return xbt_val if xbt_val is not None else xtb_val


def build_epistemic_mass_section(
    *,
    seal: Optional[Dict[str, Any]] = None,
    l1: Optional[Dict[str, Any]] = None,
    confirmations_btc: Optional[int] = None,
    confirmations_xbt: Optional[int] = None,
    confirmations_xtb: Optional[int] = None,
    tip_height_btc: Optional[int] = None,
    tip_height_xbt: Optional[int] = None,
    tip_height_xtb: Optional[int] = None,
    fidelity_bond_sats: int = 0,
    verifiability_state: Optional[str] = None,
    verifiability_evidence: Optional[Dict[str, Any]] = None,
    claimant_pubkey: Optional[str] = None,
    bundle_digest: Optional[str] = None,
    content_sha256: Optional[str] = None,
) -> Dict[str, Any]:
    """Build canonical two-component `epistemic_mass` delegating math to `veritas_lite`."""
    seal_d = seal if isinstance(seal, dict) else {}
    l1_d = l1 if isinstance(l1, dict) else {}

    eff_confirmations_xbt = _resolve_xbt_alias(confirmations_xbt, confirmations_xtb, "confirmations")
    eff_tip_height_xbt = _resolve_xbt_alias(tip_height_xbt, tip_height_xtb, "tip_height")

    is_dual_final = (
        l1_d.get("intent") == FINAL_DUAL_RAIL_INTENT
        and l1_d.get("rail") == FINAL_DUAL_RAIL_TARGET
    )

    fee_sats = 0
    if is_dual_final:
        btc_n = l1_d.get("btc_notary") if isinstance(l1_d.get("btc_notary"), dict) else {}
        if isinstance(l1_d.get("xbt_protect"), dict):
            xbt_p = l1_d["xbt_protect"]
        elif isinstance(l1_d.get("xtb_protect"), dict):
            xbt_p = l1_d["xtb_protect"]
        else:
            xbt_p = {}
        try:
            fee_sats = int(btc_n.get("fee_sats") or 0) + int(xbt_p.get("fee_sats") or 0)
        except (TypeError, ValueError):
            fee_sats = 0
    else:
        try:
            fee_sats = int(l1_d.get("fee_sats") or 0)
        except (TypeError, ValueError):
            fee_sats = 0

    if confirmations_btc is None:
        if "confirmations_btc" in l1_d:
            confirmations_btc = int(l1_d.get("confirmations_btc") or 0)
        elif "confirmations" in l1_d:
            confirmations_btc = max(0, int(l1_d.get("confirmations") or 0) - 1)
        else:
            confirmations_btc = 0

    if eff_confirmations_xbt is None:
        if "confirmations_xbt" in l1_d:
            eff_confirmations_xbt = int(l1_d.get("confirmations_xbt") or 0)
        else:
            eff_confirmations_xbt = int(l1_d.get("confirmations_xtb") or 0)

    bond_sats = int(fidelity_bond_sats or l1_d.get("fidelity_bond_sats") or 0)

    em = compute_epistemic_mass(
        confirmations_btc=int(confirmations_btc or 0),
        confirmations_xbt=int(eff_confirmations_xbt or 0),
        anchor_height_btc=int(seal_d.get("height_b") or 0) or None,
        tip_height_btc=tip_height_btc,
        anchor_height_xbt=(int(seal_d.get("height_a") or 0) or None) if is_dual_final else None,
        tip_height_xbt=eff_tip_height_xbt if is_dual_final else None,
        dual_rail_final=is_dual_final,
        fee_sats=fee_sats,
        fidelity_bond_sats=bond_sats,
        verifiability_state=verifiability_state,
        verifiability_evidence=verifiability_evidence,
        claimant_pubkey=claimant_pubkey,
        bundle_digest=bundle_digest,
        content_sha256=content_sha256,
    )
    return em.to_dict()


def build_ai_bundle(
    *,
    content_path: Optional[str] = None,
    content_bytes: Optional[bytes] = None,
    content_sha256: Optional[str] = None,
    content_blake2b: Optional[str] = None,
    created_at: Optional[str] = None,
    identity: Optional[Dict[str, Any]] = None,
    seal: Optional[Dict[str, Any]] = None,
    l2: Optional[Dict[str, Any]] = None,
    l1: Optional[Dict[str, Any]] = None,
    dual_rail_final: Optional[Dict[str, Any]] = None,
    signatures: Optional[Dict[str, Any]] = None,
    ai_claim: str = "",
    epistemic_mass: Optional[Dict[str, Any]] = None,
    confirmations_btc: Optional[int] = None,
    confirmations_xbt: Optional[int] = None,
    confirmations_xtb: Optional[int] = None,
    fidelity_bond_sats: int = 0,
    verifiability_state: Optional[str] = None,
    verifiability_evidence: Optional[Dict[str, Any]] = None,
    sign_privkey: Optional[bytes] = None,
    extra: Optional[Dict[str, Any]] = None,
    sign_pqc_privkey: Optional[bytes] = None,
    pqc_pubkey: Optional[str] = None,
    pqc_alg: Optional[str] = None,
) -> Dict[str, Any]:
    """Build `veritas_ai_bundle_v1` via `veritas_lite`, supporting v2 hybrid PQC (SLH-DSA / ML-DSA-87) and desktop `dual_rail_final`."""
    eff_confirmations_xbt = _resolve_xbt_alias(confirmations_xbt, confirmations_xtb, "confirmations")

    if l1 is None and dual_rail_final is not None:
        if dual_rail_final.get("intent") == FINAL_DUAL_RAIL_INTENT:
            l1 = dict(dual_rail_final)
        else:
            l1 = build_dual_rail_final_l1(**dual_rail_final)

    lite_kwargs: Dict[str, Any] = {
        "content_path": content_path,
        "content_bytes": content_bytes,
        "content_sha256": content_sha256,
        "content_blake2b": content_blake2b,
        "created_at": created_at,
        "identity": identity,
        "seal": seal,
        "l2": l2,
        "l1": l1,
        "signatures": signatures,
        "ai_claim": ai_claim,
        "epistemic_mass": epistemic_mass,
        "confirmations_btc": confirmations_btc,
        "fidelity_bond_sats": fidelity_bond_sats,
        "verifiability_state": verifiability_state,
        "verifiability_evidence": verifiability_evidence,
        "sign_privkey": sign_privkey,
        "extra": extra,
        "sign_pqc_privkey": sign_pqc_privkey,
        "pqc_pubkey": pqc_pubkey,
    }
    if pqc_alg is not None:
        if "pqc_alg" in inspect.signature(_lite_build_ai_bundle).parameters:
            lite_kwargs["pqc_alg"] = pqc_alg
        elif pqc_alg != "SLH-DSA-SHA2-128s":
            raise ValueError(
                f"Unsupported pqc_alg={pqc_alg!r} on installed veritas-lite (requires veritas-lite>=1.3.0)"
            )

    bundle = _lite_build_ai_bundle(**lite_kwargs)

    eff_l1 = bundle.get("l1") if isinstance(bundle.get("l1"), dict) else {}
    is_dual = (
        eff_l1.get("intent") == FINAL_DUAL_RAIL_INTENT
        and eff_l1.get("rail") == FINAL_DUAL_RAIL_TARGET
    )
    if epistemic_mass is None and (is_dual or eff_confirmations_xbt is not None):
        ident_d = bundle.get("identity") if isinstance(bundle.get("identity"), dict) else {}
        bundle["epistemic_mass"] = build_epistemic_mass_section(
            seal=bundle.get("seal"),
            l1=eff_l1,
            confirmations_btc=confirmations_btc,
            confirmations_xbt=eff_confirmations_xbt,
            fidelity_bond_sats=fidelity_bond_sats,
            verifiability_state=verifiability_state,
            verifiability_evidence=verifiability_evidence,
            claimant_pubkey=str(ident_d.get("taproot_xonly") or "").strip() or None,
            bundle_digest=compute_bundle_digest(bundle),
            content_sha256=bundle.get("content_sha256") or None,
        )
    return bundle


def identity_from_config(config) -> Dict[str, Any]:
    """Best-effort identity slice from Timechain config / glyph profile."""
    if config is None:
        return {}
    get = config.get if hasattr(config, "get") else (lambda k, d=None: (config or {}).get(k, d))
    return {
        "name": str(get("active_glyph_profile", "") or get("identity_name", "") or ""),
        "taproot_xonly": str(get("glyph_public_key", "") or ""),
        "npub": str(get("nostr_npub", "") or ""),
        "paynym": str(get("bip47_payment_code", "") or get("paynym", "") or ""),
    }


def seal_from_proof_dict(proof: Dict[str, Any], tip_a: int = 0, tip_b: int = 0) -> Dict[str, Any]:
    return {
        "seal_id": str(proof.get("seal_id") or ""),
        "height_a": int(proof.get("height_a") or tip_a or 0),
        "height_b": int(proof.get("height_b") or tip_b or 0),
        "hash_a": str(proof.get("hash_a") or ""),
        "hash_b": str(proof.get("hash_b") or ""),
    }


def __getattr__(name: str) -> Any:
    """Lazy PEP 562 pass-through for v1.2.x `veritas_lite.veritas_ai_bundle` symbols (e.g. `BUNDLE_SIG_SCHEME_V2`)."""
    if name in ("BUNDLE_SIG_SCHEME_V2", "canonical_bundle_signing_bytes_v2"):
        return getattr(importlib.import_module("veritas_lite.veritas_ai_bundle"), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
