# -*- coding: utf-8 -*-
"""`veritas_capability_v1` — Signed Executable Mandate (Meaning + Non-Turing Predicate + Execution Enforcer).

License: Apache-2.0 (see LICENSE and NOTICE).

Unifies three layers into a single verifiable, fail-closed executable cryptographic artifact:
  1. **Meaning & Intent (`veritas_capability_v1`):**
     Canonical JCS-committed action, semantic intent, pre-execution `hypothesis`/`falsifier`
     commitment hook, expiry block height, anti-replay `capability_id` + `max_uses`, and a
     **strictly non-Turing, terminating deterministic predicate AST** (ZERO `eval`, bounded
     depth <= 16, bounded nodes <= 128).
  2. **Hybrid Authenticity:**
     Signed by BIP-340 (`veritas/capability-sig/v1`) or hybrid BIP-340 + PQC (`SLH-DSA-SHA2-128s`
     or `ML-DSA-87`, `veritas/capability-sig/v2`) with optional publisher key pinning.
  3. **Optional L1 Atomic Execution Bindings:**
     - **BIP-340 Schnorr Adaptor Signature (`adaptor_binding`):** locks execution/settlement to
       an external witness secret `t` (`t*G == T`) and atomically outputs the completed BIP-340
       settlement signature on execution.
     - **BIP-341 Taproot MAST (`taproot_mast_binding`):** commits multi-clause Tapscript
       execution/slashing paths into a `0 B`-on-chain tweaked Taproot key `Q`.

Epistemic boundary:
  Proves key-bound intent authorization and deterministic predicate satisfaction over caller-supplied
  runtime context/witnesses — NEVER guarantees external empirical truth without verified witnesses
  (`dM_verifiability / dM_irreversibility = 0`).
"""
from __future__ import annotations

import hashlib
import hmac
import inspect
import json
import math
import re
import secrets
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from _veritas_lite_bridge import ensure_veritas_lite

ensure_veritas_lite()

from veritas_lite.crypto_core import sign_schnorr, verify_schnorr, xonly_pubkey_from_privkey  # noqa: E402

from .adaptor_schnorr import (  # noqa: E402
    AdaptorPreSignature,
    adaptor_adapt,
    adaptor_point_from_secret,
    adaptor_verify_digest,
)
from .taproot_mast import TaprootMastCommitment, verify_taproot_mast_commitment  # noqa: E402

CAPABILITY_SCHEMA_V1 = "veritas_capability_v1"
CAPABILITY_SIG_SCHEME_V1 = "veritas/capability-sig/v1"
CAPABILITY_SIG_SCHEME_V2 = "veritas/capability-sig/v2"
CAPABILITY_COMMIT_DOMAIN = "veritas/capability/v1\n"

CAPABILITY_EPISTEMIC_NOTICE = (
    "EXECUTABLE_CAPABILITY_BOUNDARY: veritas_capability_v1 binds key-authorized intent, "
    "deterministic non-Turing execution predicates, and optional BIP-340 adaptor / Taproot MAST "
    "settlement hooks. External world facts still depend on verified witnesses or external protocols "
    "(dM_verifiability / dM_irreversibility = 0)."
)

MAX_PREDICATE_DEPTH = 16
MAX_PREDICATE_NODES = 128
_LOWER_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_LOWER_HEX66_POINT_RE = re.compile(r"^0[23][0-9a-f]{64}$")
_ALLOWED_OPS = frozenset({
    "and",
    "or",
    "not",
    "threshold",
    "eq",
    "in",
    "lt",
    "lte",
    "gt",
    "gte",
    "height_between",
    "sha256_eq",
    "quorum_signed",
    "not_quarantined",
    "adaptor_secret_matches",
})


def _canonical_json_bytes(obj: Any) -> bytes:
    try:
        from veritas_lite._json_strict import jcs_bytes

        return jcs_bytes(obj)
    except ImportError:
        return json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")


def _is_finite_number(val: Any) -> bool:
    return not isinstance(val, bool) and isinstance(val, (int, float)) and math.isfinite(float(val))


# ── Deterministic Non-Turing Predicate DSL Validator & Evaluator ─────────────

def validate_predicate_ast(node: Any, *, _depth: int = 0, _counter: Optional[List[int]] = None) -> List[str]:
    """Validate predicate AST statically: bounded depth, bounded nodes, zero arbitrary code."""
    errs: List[str] = []
    if _counter is None:
        _counter = [0]
    _counter[0] += 1
    if _counter[0] > MAX_PREDICATE_NODES:
        return [f"Predicate AST exceeds maximum node count ({MAX_PREDICATE_NODES})."]
    if _depth > MAX_PREDICATE_DEPTH:
        return [f"Predicate AST exceeds maximum depth ({MAX_PREDICATE_DEPTH})."]
    if not isinstance(node, Mapping):
        return ["Predicate node must be a JSON object."]

    op = node.get("op")
    if not isinstance(op, str) or op not in _ALLOWED_OPS:
        return [f"Unsupported predicate op={op!r} (allowed: {sorted(_ALLOWED_OPS)})."]

    if op in ("and", "or"):
        args = node.get("args")
        if not isinstance(args, list) or not args:
            return [f"op={op!r} requires non-empty 'args' list."]
        for child in args:
            errs.extend(validate_predicate_ast(child, _depth=_depth + 1, _counter=_counter))
    elif op == "not":
        if "arg" not in node:
            return ["op='not' requires 'arg' predicate node."]
        errs.extend(validate_predicate_ast(node["arg"], _depth=_depth + 1, _counter=_counter))
    elif op == "threshold":
        m = node.get("m")
        args = node.get("args")
        if isinstance(m, bool) or not isinstance(m, int) or m < 1:
            errs.append("op='threshold' requires integer m >= 1.")
        if not isinstance(args, list) or not args:
            errs.append("op='threshold' requires non-empty 'args' list.")
        elif isinstance(m, int) and m > len(args):
            errs.append(f"op='threshold' requires m <= len(args) ({m} > {len(args)}).")
        if isinstance(args, list):
            for child in args:
                errs.extend(validate_predicate_ast(child, _depth=_depth + 1, _counter=_counter))
    elif op == "eq":
        if not isinstance(node.get("field"), str) or not node["field"].strip():
            errs.append("op='eq' requires non-empty 'field' string.")
        if "value" not in node:
            errs.append("op='eq' requires 'value'.")
    elif op == "in":
        if not isinstance(node.get("field"), str) or not node["field"].strip():
            errs.append("op='in' requires non-empty 'field' string.")
        vals = node.get("values")
        if not isinstance(vals, list) or not vals:
            errs.append("op='in' requires non-empty 'values' list.")
    elif op in ("lt", "lte", "gt", "gte"):
        if not isinstance(node.get("field"), str) or not node["field"].strip():
            errs.append(f"op={op!r} requires non-empty 'field' string.")
        if not _is_finite_number(node.get("value")):
            errs.append(f"op={op!r} requires finite numeric 'value'.")
    elif op == "height_between":
        lo, hi = node.get("min_height"), node.get("max_height")
        if isinstance(lo, bool) or not isinstance(lo, int) or lo < 0:
            errs.append("op='height_between' requires integer min_height >= 0.")
        if isinstance(hi, bool) or not isinstance(hi, int) or hi < 0:
            errs.append("op='height_between' requires integer max_height >= 0.")
        if isinstance(lo, int) and isinstance(hi, int) and lo > hi:
            errs.append("op='height_between' requires min_height <= max_height.")
    elif op == "sha256_eq":
        if not isinstance(node.get("field"), str) or not node["field"].strip():
            errs.append("op='sha256_eq' requires non-empty 'field' string.")
        val = node.get("value")
        if not isinstance(val, str) or not _LOWER_HEX64_RE.fullmatch(val):
            errs.append("op='sha256_eq' requires 64-char lowercase hex 'value'.")
    elif op == "quorum_signed":
        ms = node.get("min_signers")
        allowed = node.get("allowed_pubkeys")
        if isinstance(ms, bool) or not isinstance(ms, int) or ms < 1:
            errs.append("op='quorum_signed' requires integer min_signers >= 1.")
        if not isinstance(allowed, list) or not allowed:
            errs.append("op='quorum_signed' requires non-empty 'allowed_pubkeys' list.")
        else:
            for pk in allowed:
                if not isinstance(pk, str) or not _LOWER_HEX64_RE.fullmatch(pk):
                    errs.append(f"op='quorum_signed': invalid 64-lower-hex pubkey {pk!r}.")
            if isinstance(ms, int) and ms > len(set(allowed)):
                errs.append("op='quorum_signed': min_signers exceeds unique allowed_pubkeys.")
    elif op == "not_quarantined":
        if not isinstance(node.get("peer_id"), str) or not node["peer_id"].strip():
            errs.append("op='not_quarantined' requires non-empty 'peer_id'.")
    elif op == "adaptor_secret_matches":
        pt = node.get("adaptor_point_hex")
        if not isinstance(pt, str) or not _LOWER_HEX66_POINT_RE.fullmatch(pt):
            errs.append("op='adaptor_secret_matches' requires 66-char lowercase compressed secp256k1 point.")
    return errs


def evaluate_predicate_ast(
    node: Mapping[str, Any],
    context: Mapping[str, Any],
    *,
    trace: Optional[List[str]] = None,
) -> bool:
    """Evaluate a validated deterministic predicate AST against explicit runtime `context`."""
    op = str(node["op"])
    t = trace if trace is not None else []

    if op == "and":
        res = True
        for child in node["args"]:
            if not evaluate_predicate_ast(child, context, trace=t):
                res = False
                break
        t.append(f"and -> {res}")
        return res

    if op == "or":
        res = False
        for child in node["args"]:
            if evaluate_predicate_ast(child, context, trace=t):
                res = True
                break
        t.append(f"or -> {res}")
        return res

    if op == "not":
        inner = evaluate_predicate_ast(node["arg"], context, trace=t)
        res = not inner
        t.append(f"not({inner}) -> {res}")
        return res

    if op == "threshold":
        m = int(node["m"])
        passed = sum(1 for child in node["args"] if evaluate_predicate_ast(child, context, trace=t))
        res = passed >= m
        t.append(f"threshold({passed}/{len(node['args'])} >= {m}) -> {res}")
        return res

    if op == "eq":
        f = node["field"]
        actual = context.get(f)
        res = (type(actual) is type(node["value"]) or (_is_finite_number(actual) and _is_finite_number(node["value"]))) and (actual == node["value"])
        t.append(f"eq({f}={actual!r} == {node['value']!r}) -> {res}")
        return res

    if op == "in":
        f = node["field"]
        actual = context.get(f)
        res = any(
            (type(actual) is type(v) or (_is_finite_number(actual) and _is_finite_number(v))) and actual == v
            for v in node["values"]
        )
        t.append(f"in({f}={actual!r}) -> {res}")
        return res

    if op in ("lt", "lte", "gt", "gte"):
        f = node["field"]
        actual = context.get(f)
        if not _is_finite_number(actual):
            t.append(f"{op}({f}={actual!r}) -> False (non-numeric)")
            return False
        a_f, b_f = float(actual), float(node["value"])
        if op == "lt":
            res = a_f < b_f
        elif op == "lte":
            res = a_f <= b_f
        elif op == "gt":
            res = a_f > b_f
        else:
            res = a_f >= b_f
        t.append(f"{op}({f}={a_f} vs {b_f}) -> {res}")
        return res

    if op == "height_between":
        cur_h = context.get("current_height")
        if isinstance(cur_h, bool) or not isinstance(cur_h, int):
            t.append(f"height_between(current_height={cur_h!r}) -> False")
            return False
        res = int(node["min_height"]) <= cur_h <= int(node["max_height"])
        t.append(f"height_between({node['min_height']} <= {cur_h} <= {node['max_height']}) -> {res}")
        return res

    if op == "sha256_eq":
        f = node["field"]
        actual = context.get(f)
        res = isinstance(actual, str) and hmac.compare_digest(actual.strip().lower(), node["value"])
        t.append(f"sha256_eq({f}) -> {res}")
        return res

    if op == "quorum_signed":
        min_s = int(node["min_signers"])
        allowed = set(node["allowed_pubkeys"])
        verified_signers = context.get("verified_co_signers")
        if not isinstance(verified_signers, (list, tuple, set, frozenset)):
            t.append("quorum_signed -> False (no verified_co_signers)")
            return False
        matched = {
            str(pk).strip().lower()
            for pk in verified_signers
            if isinstance(pk, str) and str(pk).strip().lower() in allowed
        }
        res = len(matched) >= min_s
        t.append(f"quorum_signed({len(matched)} >= {min_s}) -> {res}")
        return res

    if op == "not_quarantined":
        peer = node["peer_id"]
        isolated = context.get("isolated_peers")
        if isolated is None:
            isolated_set = set()
        elif isinstance(isolated, (list, tuple, set, frozenset)):
            isolated_set = {str(p) for p in isolated}
        else:
            t.append("not_quarantined -> False (invalid isolated_peers)")
            return False
        res = peer not in isolated_set
        t.append(f"not_quarantined({peer}) -> {res}")
        return res

    if op == "adaptor_secret_matches":
        secret_hex = context.get("witness_adaptor_secret_hex")
        if not isinstance(secret_hex, str) or not _LOWER_HEX64_RE.fullmatch(secret_hex.strip().lower()):
            t.append("adaptor_secret_matches -> False (missing witness_adaptor_secret_hex)")
            return False
        try:
            got_pt = adaptor_point_from_secret(bytes.fromhex(secret_hex.strip().lower())).hex()
            res = hmac.compare_digest(got_pt, node["adaptor_point_hex"])
        except Exception:
            res = False
        t.append(f"adaptor_secret_matches -> {res}")
        return res

    t.append(f"unknown_op({op}) -> False")
    return False


# ── Signed Executable Capability Builder & Verifier ──────────────────────────

_COMMITMENT_FIELDS = (
    "schema",
    "capability_id",
    "issuer_pubkey",
    "issuer_pqc_alg",
    "issuer_pqc_pubkey",
    "action",
    "intent",
    "hypothesis",
    "falsifier",
    "predicate",
    "expires_at_height",
    "max_uses",
    "adaptor_binding",
    "taproot_mast_binding",
)


def compute_capability_digest(doc: Mapping[str, Any]) -> str:
    """Compute canonical SHA-256 digest over all author-committed capability fields."""
    core = {k: doc.get(k) for k in _COMMITMENT_FIELDS}
    raw = CAPABILITY_COMMIT_DOMAIN.encode("ascii") + _canonical_json_bytes(core)
    return hashlib.sha256(raw).hexdigest()


def _capability_signing_bytes(capability_digest: str, *, scheme: str) -> bytes:
    return scheme.encode("ascii") + bytes.fromhex(capability_digest)


def build_executable_capability(
    *,
    action: str,
    intent: str,
    predicate: Mapping[str, Any],
    issuer_privkey: bytes,
    hypothesis: str = "Execution preconditions satisfied deterministically",
    falsifier: str = "Any predicate clause, signature, expiry, replay, or L1 witness mismatch fails closed",
    capability_id: Optional[str] = None,
    expires_at_height: Optional[int] = None,
    max_uses: int = 1,
    issuer_pqc_privkey: Optional[bytes] = None,
    issuer_pqc_pubkey: Optional[str] = None,
    issuer_pqc_alg: Optional[str] = None,
    adaptor_presig: Optional[AdaptorPreSignature] = None,
    adaptor_required: bool = True,
    taproot_mast: Optional[TaprootMastCommitment] = None,
) -> Dict[str, Any]:
    """Build and sign a fail-closed `veritas_capability_v1` executable mandate."""
    clean_action = str(action or "").strip()
    clean_intent = str(intent or "").strip()
    clean_hyp = str(hypothesis or "").strip()
    clean_fal = str(falsifier or "").strip()
    if not clean_action or not clean_intent or not clean_hyp or not clean_fal:
        raise ValueError("action, intent, hypothesis, and falsifier must all be non-empty strings.")
    if isinstance(max_uses, bool) or not isinstance(max_uses, int) or max_uses < 1:
        raise ValueError("max_uses must be an integer >= 1.")
    if expires_at_height is not None and (isinstance(expires_at_height, bool) or not isinstance(expires_at_height, int) or expires_at_height < 0):
        raise ValueError("expires_at_height must be None or integer >= 0.")

    pred_errs = validate_predicate_ast(predicate)
    if pred_errs:
        raise ValueError("Invalid predicate AST: " + "; ".join(pred_errs))

    issuer_pub = xonly_pubkey_from_privkey(bytes(issuer_privkey)).hex()
    cap_id = str(capability_id or "").strip() or f"cap_{secrets.token_hex(16)}"

    adaptor_binding: Optional[Dict[str, Any]] = None
    if adaptor_presig is not None:
        if not adaptor_verify_digest(
            bytes.fromhex(adaptor_presig.pubkey_xonly_hex),
            bytes.fromhex(adaptor_presig.msg_digest_hex),
            adaptor_presig,
        ):
            raise ValueError("Refusing to bind an invalid BIP-340 adaptor pre-signature.")
        adaptor_binding = {
            "required": bool(adaptor_required),
            "presig": adaptor_presig.to_dict(),
        }

    mast_binding: Optional[Dict[str, Any]] = None
    if taproot_mast is not None:
        ok_mast, mast_errs = verify_taproot_mast_commitment(taproot_mast)
        if not ok_mast:
            raise ValueError("Refusing to bind invalid Taproot MAST: " + "; ".join(mast_errs))
        mast_binding = taproot_mast.to_dict()

    # Optional Hybrid PQC v2
    eff_pqc_alg: Optional[str] = None
    eff_pqc_pub: Optional[str] = None
    if issuer_pqc_privkey is not None:
        from veritas_lite import pqc_core

        eff_pqc_alg = issuer_pqc_alg or ("ML-DSA-87" if len(issuer_pqc_privkey) == 4896 else "SLH-DSA-SHA2-128s")
        alg_err = pqc_core.validate_pqc_alg(eff_pqc_alg)
        if alg_err:
            raise ValueError(alg_err)
        if issuer_pqc_pubkey is not None:
            eff_pqc_pub = str(issuer_pqc_pubkey).strip()
        elif eff_pqc_alg == "SLH-DSA-SHA2-128s":
            eff_pqc_pub = bytes(issuer_pqc_privkey)[32:].hex()
        else:
            derive_fn = getattr(pqc_core, "derive_pqc_pubkey_from_privkey", None)
            raw_pk = derive_fn(bytes(issuer_pqc_privkey), alg=eff_pqc_alg) if callable(derive_fn) else None
            if raw_pk is None:
                raise ValueError(f"issuer_pqc_pubkey is required for {eff_pqc_alg}.")
            eff_pqc_pub = pqc_core.encode_pqc_pubkey(raw_pk, alg=eff_pqc_alg)

    doc: Dict[str, Any] = {
        "schema": CAPABILITY_SCHEMA_V1,
        "capability_id": cap_id,
        "issuer_pubkey": issuer_pub,
        "issuer_pqc_alg": eff_pqc_alg,
        "issuer_pqc_pubkey": eff_pqc_pub,
        "action": clean_action,
        "intent": clean_intent,
        "hypothesis": clean_hyp,
        "falsifier": clean_fal,
        "predicate": dict(predicate),
        "expires_at_height": expires_at_height,
        "max_uses": int(max_uses),
        "adaptor_binding": adaptor_binding,
        "taproot_mast_binding": mast_binding,
        "epistemic_notice": CAPABILITY_EPISTEMIC_NOTICE,
    }
    cap_digest = compute_capability_digest(doc)

    if issuer_pqc_privkey is not None and eff_pqc_alg is not None:
        from veritas_lite import pqc_core

        msg = _capability_signing_bytes(cap_digest, scheme=CAPABILITY_SIG_SCHEME_V2)
        bip_sig = sign_schnorr(bytes(issuer_privkey), msg).hex()
        sign_fn = getattr(pqc_core, "sign_pqc", None)
        if callable(sign_fn):
            pqc_raw_sig = sign_fn(bytes(issuer_pqc_privkey), msg, alg=eff_pqc_alg)
            pqc_sig_b64 = pqc_core.encode_pqc_sig_b64(pqc_raw_sig, alg=eff_pqc_alg)
        else:
            pqc_raw_sig = pqc_core.sign_slh_dsa(bytes(issuer_pqc_privkey), msg)
            pqc_sig_b64 = pqc_core.encode_pqc_sig_b64(pqc_raw_sig)
        doc["signature"] = {
            "scheme": CAPABILITY_SIG_SCHEME_V2,
            "capability_digest": cap_digest,
            "pubkey": issuer_pub,
            "schnorr_hex": bip_sig,
            "pqc_alg": eff_pqc_alg,
            "pqc_pubkey": eff_pqc_pub,
            "pqc_sig": pqc_sig_b64,
        }
    else:
        msg = _capability_signing_bytes(cap_digest, scheme=CAPABILITY_SIG_SCHEME_V1)
        bip_sig = sign_schnorr(bytes(issuer_privkey), msg).hex()
        doc["signature"] = {
            "scheme": CAPABILITY_SIG_SCHEME_V1,
            "capability_digest": cap_digest,
            "pubkey": issuer_pub,
            "schnorr_hex": bip_sig,
        }
    return doc


def verify_executable_capability(
    doc: Mapping[str, Any],
    *,
    require_pqc: bool = False,
    expected_issuer_pubkeys: Optional[Sequence[str]] = None,
    expected_issuer_pqc_pubkeys: Optional[Sequence[str]] = None,
) -> Tuple[bool, List[str]]:
    """Fail-closed static cryptographic & structural verification of a `veritas_capability_v1`."""
    errs: List[str] = []
    if not isinstance(doc, Mapping) or doc.get("schema") != CAPABILITY_SCHEMA_V1:
        return False, [f"Invalid schema (expected {CAPABILITY_SCHEMA_V1!r})."]

    for req_str in ("capability_id", "action", "intent", "hypothesis", "falsifier"):
        if not isinstance(doc.get(req_str), str) or not doc[req_str].strip():
            errs.append(f"Missing or empty required field {req_str!r}.")

    issuer_pk = doc.get("issuer_pubkey")
    if not isinstance(issuer_pk, str) or not _LOWER_HEX64_RE.fullmatch(issuer_pk):
        errs.append("issuer_pubkey must be 64-char lowercase hex.")

    max_uses = doc.get("max_uses")
    if isinstance(max_uses, bool) or not isinstance(max_uses, int) or max_uses < 1:
        errs.append("max_uses must be an integer >= 1.")

    exp_h = doc.get("expires_at_height")
    if exp_h is not None and (isinstance(exp_h, bool) or not isinstance(exp_h, int) or exp_h < 0):
        errs.append("expires_at_height must be None or integer >= 0.")

    errs.extend(validate_predicate_ast(doc.get("predicate")))

    # Verify optional L1 adaptor & Taproot MAST bindings
    ab = doc.get("adaptor_binding")
    if ab is not None:
        if not isinstance(ab, Mapping) or not isinstance(ab.get("presig"), Mapping):
            errs.append("Malformed adaptor_binding.")
        else:
            try:
                ps = AdaptorPreSignature.from_dict(ab["presig"])
                if not adaptor_verify_digest(
                    bytes.fromhex(ps.pubkey_xonly_hex),
                    bytes.fromhex(ps.msg_digest_hex),
                    ps,
                ):
                    errs.append("adaptor_binding pre-signature INVALID.")
            except Exception as exc:
                errs.append(f"adaptor_binding invalid: {exc}")

    mb = doc.get("taproot_mast_binding")
    if mb is not None:
        try:
            mast = TaprootMastCommitment.from_dict(mb)
            ok_m, m_errs = verify_taproot_mast_commitment(mast)
            if not ok_m:
                errs.extend(f"taproot_mast_binding: {e}" for e in m_errs)
        except Exception as exc:
            errs.append(f"taproot_mast_binding invalid: {exc}")

    if errs:
        return False, errs

    cap_digest = compute_capability_digest(doc)
    sig = doc.get("signature")
    if not isinstance(sig, Mapping):
        return False, ["Missing signature object."]
    if str(sig.get("capability_digest") or "").strip().lower() != cap_digest:
        errs.append("signature.capability_digest mismatch.")
    if str(sig.get("pubkey") or "").strip().lower() != issuer_pk:
        errs.append("signature.pubkey does not match issuer_pubkey.")

    eff_require_pqc = bool(require_pqc or expected_issuer_pqc_pubkeys is not None)
    scheme = str(sig.get("scheme") or "")
    sig_hex = str(sig.get("schnorr_hex") or "")
    if len(sig_hex) != 128 or not re.fullmatch(r"[0-9a-fA-F]{128}", sig_hex):
        errs.append("Invalid BIP-340 schnorr_hex format.")
        return False, errs

    if scheme == CAPABILITY_SIG_SCHEME_V1:
        if eff_require_pqc:
            errs.append("PQC_REQUIRED_DOWNGRADE_REJECTED: v1 capability rejected under require_pqc.")
        else:
            msg = _capability_signing_bytes(cap_digest, scheme=CAPABILITY_SIG_SCHEME_V1)
            if not verify_schnorr(bytes.fromhex(issuer_pk), msg, bytes.fromhex(sig_hex)):
                errs.append("BIP-340 capability signature INVALID.")
    elif scheme == CAPABILITY_SIG_SCHEME_V2:
        from veritas_lite import pqc_core

        msg = _capability_signing_bytes(cap_digest, scheme=CAPABILITY_SIG_SCHEME_V2)
        if not verify_schnorr(bytes.fromhex(issuer_pk), msg, bytes.fromhex(sig_hex)):
            errs.append("BIP-340 hybrid capability signature INVALID.")

        alg = sig.get("pqc_alg")
        pqc_pk = sig.get("pqc_pubkey")
        pqc_sig = sig.get("pqc_sig")
        if alg != doc.get("issuer_pqc_alg") or pqc_pk != doc.get("issuer_pqc_pubkey"):
            errs.append("Hybrid signature pqc_alg/pqc_pubkey mismatch with committed issuer fields.")
        else:
            alg_err = pqc_core.validate_pqc_alg(alg)
            if alg_err:
                errs.append(alg_err)
            else:
                val_pk_fn = getattr(pqc_core, "validate_pqc_pubkey", None)
                if callable(val_pk_fn):
                    pk_b, pk_err = val_pk_fn(pqc_pk, alg=str(alg))
                    sig_b, sig_err = pqc_core.validate_pqc_sig_b64(pqc_sig, alg=str(alg))
                else:
                    pk_b, pk_err = pqc_core.validate_pqc_pubkey_hex(pqc_pk)
                    sig_b, sig_err = pqc_core.validate_pqc_sig_b64(pqc_sig)
                if pk_err or sig_err or pk_b is None or sig_b is None:
                    errs.append(f"Invalid PQC capability signature fields: {pk_err or sig_err}")
                else:
                    get_bk = pqc_core.get_pqc_backend
                    backend = (
                        get_bk(alg=str(alg))
                        if "alg" in inspect.signature(get_bk).parameters
                        else get_bk()
                    )
                    if backend is None:
                        errs.append(f"PQC_BACKEND_UNAVAILABLE: missing backend for {alg}")
                    elif not backend.verify(pk_b, msg, sig_b):
                        errs.append(f"{alg} hybrid capability signature INVALID.")
    else:
        errs.append(f"Unsupported capability signature scheme: {scheme!r}")

    # Optional issuer key pins (supports compact `sha256:` pins on veritas-lite>=1.3.0)
    if expected_issuer_pubkeys is not None:
        allow_bip = {str(k).strip().lower() for k in expected_issuer_pubkeys}
        if issuer_pk not in allow_bip:
            errs.append("expected_issuer_pubkeys pin mismatch.")
    if expected_issuer_pqc_pubkeys is not None:
        from veritas_lite import pqc_core

        match_fn = getattr(pqc_core, "pqc_pubkey_matches_pin", None)
        actual_pqc = str(doc.get("issuer_pqc_pubkey") or "")
        actual_alg = str(doc.get("issuer_pqc_alg") or "") or None
        if callable(match_fn):
            matched = any(match_fn(actual_pqc, str(pin), alg=actual_alg) for pin in expected_issuer_pqc_pubkeys)
        else:
            matched = actual_pqc in {str(p).strip() for p in expected_issuer_pqc_pubkeys}
        if not matched:
            errs.append("expected_issuer_pqc_pubkeys pin mismatch.")

    return len(errs) == 0, errs


@dataclass(frozen=True)
class CapabilityExecutionResult:
    """Auditable verdict & receipt of attempting to execute an action under `veritas_capability_v1`."""

    executed: bool
    capability_id: str
    capability_digest: str
    action: str
    intent: str
    errors: Tuple[str, ...]
    predicate_trace: Tuple[str, ...]
    handler_output: Any = None
    completed_adaptor_sig_hex: Optional[str] = None
    taproot_output_pubkey_hex: Optional[str] = None
    use_number: int = 0
    epistemic_notice: str = CAPABILITY_EPISTEMIC_NOTICE


class CapabilityEnforcer:
    """Fail-closed execution gate: an action executes ONLY when signature + predicate + L1 witness pass."""

    def __init__(
        self,
        *,
        require_pqc: bool = False,
        trusted_issuer_pubkeys: Optional[Sequence[str]] = None,
        trusted_issuer_pqc_pubkeys: Optional[Sequence[str]] = None,
    ) -> None:
        self.require_pqc = bool(require_pqc)
        self.trusted_issuer_pubkeys = tuple(trusted_issuer_pubkeys) if trusted_issuer_pubkeys is not None else None
        self.trusted_issuer_pqc_pubkeys = (
            tuple(trusted_issuer_pqc_pubkeys) if trusted_issuer_pqc_pubkeys is not None else None
        )
        self._usage_counts: Dict[str, int] = {}

    def usage_count(self, capability_id: str) -> int:
        return self._usage_counts.get(capability_id, 0)

    def execute(
        self,
        capability: Mapping[str, Any],
        *,
        expected_action: str,
        context: Mapping[str, Any],
        handler: Callable[[Mapping[str, Any]], Any],
        current_height: Optional[int] = None,
        witness_adaptor_secret: Optional[bytes] = None,
    ) -> CapabilityExecutionResult:
        """Verify mandate, evaluate predicate AST, adapt L1 witness if bound, and execute `handler`."""
        ok_sig, errs = verify_executable_capability(
            capability,
            require_pqc=self.require_pqc,
            expected_issuer_pubkeys=self.trusted_issuer_pubkeys,
            expected_issuer_pqc_pubkeys=self.trusted_issuer_pqc_pubkeys,
        )
        cap_id = str(capability.get("capability_id") or "") if isinstance(capability, Mapping) else ""
        action = str(capability.get("action") or "") if isinstance(capability, Mapping) else ""
        intent = str(capability.get("intent") or "") if isinstance(capability, Mapping) else ""
        try:
            cap_digest = compute_capability_digest(capability) if isinstance(capability, Mapping) else ""
        except Exception:
            cap_digest = ""

        if not ok_sig:
            return CapabilityExecutionResult(
                executed=False,
                capability_id=cap_id,
                capability_digest=cap_digest,
                action=action,
                intent=intent,
                errors=tuple(errs),
                predicate_trace=(),
            )

        if action != expected_action:
            return CapabilityExecutionResult(
                executed=False,
                capability_id=cap_id,
                capability_digest=cap_digest,
                action=action,
                intent=intent,
                errors=(f"Action mismatch: capability authorizes {action!r}, requested {expected_action!r}.",),
                predicate_trace=(),
            )

        # Anti-replay check (max_uses)
        used = self._usage_counts.get(cap_id, 0)
        max_uses = int(capability["max_uses"])
        if used >= max_uses:
            return CapabilityExecutionResult(
                executed=False,
                capability_id=cap_id,
                capability_digest=cap_digest,
                action=action,
                intent=intent,
                errors=(f"CAPABILITY_REPLAY_BLOCKED: {cap_id} already consumed ({used}/{max_uses} uses).",),
                predicate_trace=(),
                use_number=used,
            )

        # Expiry block height check
        eff_height = current_height if current_height is not None else context.get("current_height")
        exp_h = capability.get("expires_at_height")
        if exp_h is not None:
            if isinstance(eff_height, bool) or not isinstance(eff_height, int):
                return CapabilityExecutionResult(
                    executed=False,
                    capability_id=cap_id,
                    capability_digest=cap_digest,
                    action=action,
                    intent=intent,
                    errors=(f"CAPABILITY_EXPIRY_UNVERIFIABLE: expires_at_height={exp_h} requires integer current_height.",),
                    predicate_trace=(),
                )
            if eff_height > int(exp_h):
                return CapabilityExecutionResult(
                    executed=False,
                    capability_id=cap_id,
                    capability_digest=cap_digest,
                    action=action,
                    intent=intent,
                    errors=(f"CAPABILITY_EXPIRED: current_height={eff_height} > expires_at_height={exp_h}.",),
                    predicate_trace=(),
                )

        # Evaluate deterministic non-Turing predicate AST
        eval_ctx = dict(context)
        if eff_height is not None and "current_height" not in eval_ctx:
            eval_ctx["current_height"] = eff_height
        if witness_adaptor_secret is not None and "witness_adaptor_secret_hex" not in eval_ctx:
            eval_ctx["witness_adaptor_secret_hex"] = bytes(witness_adaptor_secret).hex()

        trace: List[str] = []
        pred_ok = evaluate_predicate_ast(capability["predicate"], eval_ctx, trace=trace)
        if not pred_ok:
            return CapabilityExecutionResult(
                executed=False,
                capability_id=cap_id,
                capability_digest=cap_digest,
                action=action,
                intent=intent,
                errors=("PREDICATE_DENIED: deterministic execution predicate evaluated to False.",),
                predicate_trace=tuple(trace),
            )

        # Optional L1 Adaptor Signature atomic completion
        completed_sig_hex: Optional[str] = None
        ab = capability.get("adaptor_binding")
        if isinstance(ab, Mapping):
            presig = AdaptorPreSignature.from_dict(ab["presig"])
            required = bool(ab.get("required", True))
            raw_secret = witness_adaptor_secret
            if raw_secret is None and isinstance(eval_ctx.get("witness_adaptor_secret_hex"), str):
                try:
                    raw_secret = bytes.fromhex(eval_ctx["witness_adaptor_secret_hex"].strip())
                except ValueError:
                    raw_secret = None
            if raw_secret is None:
                if required:
                    return CapabilityExecutionResult(
                        executed=False,
                        capability_id=cap_id,
                        capability_digest=cap_digest,
                        action=action,
                        intent=intent,
                        errors=("ADAPTOR_WITNESS_REQUIRED: missing witness secret t to unlock adaptor pre-signature.",),
                        predicate_trace=tuple(trace),
                    )
            else:
                try:
                    completed_sig_hex = adaptor_adapt(presig, raw_secret).hex()
                except Exception as exc:
                    return CapabilityExecutionResult(
                        executed=False,
                        capability_id=cap_id,
                        capability_digest=cap_digest,
                        action=action,
                        intent=intent,
                        errors=(f"ADAPTOR_ADAPT_FAILED: {exc}",),
                        predicate_trace=tuple(trace),
                    )

        taproot_q: Optional[str] = None
        mb = capability.get("taproot_mast_binding")
        if isinstance(mb, Mapping):
            taproot_q = str(mb.get("output_pubkey_xonly_hex") or "") or None

        # Reserve use slot BEFORE invoking handler (fail-closed anti-reentrancy / replay)
        self._usage_counts[cap_id] = used + 1
        handler_output = handler(eval_ctx)

        return CapabilityExecutionResult(
            executed=True,
            capability_id=cap_id,
            capability_digest=cap_digest,
            action=action,
            intent=intent,
            errors=(),
            predicate_trace=tuple(trace),
            handler_output=handler_output,
            completed_adaptor_sig_hex=completed_sig_hex,
            taproot_output_pubkey_hex=taproot_q,
            use_number=used + 1,
        )
