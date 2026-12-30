# -*- coding: utf-8 -*-
"""Exhaustive cryptographic & adversarial tests for Executable Signatures.

Covers:
  1. Native `libsecp256k1` BIP-340 Schnorr Adaptor Signatures across 20 random key/witness pairs:
     presign -> verify -> adapt (verified by libsecp256k1 AND veritas_lite.verify_schnorr) -> extract exact t.
  2. Exact BIP-341 Taproot MAST (1, 2, 3, 5 leaves): TapLeaf / TapBranch / TapTweak Q + tamper matrix.
  3. `veritas_capability_v1`: non-Turing AST validation (depth/nodes/no-eval/no-NaN/no-bool),
     unified Capability + Adaptor + Taproot MAST + Hybrid PQC (`ML-DSA-87` / `SLH-DSA`),
     fail-closed `CapabilityEnforcer` (expiry, replay, quarantine, missing witness, wrong action,
     PQC anti-downgrade), and atomic witness extraction from execution receipt.
  4. Offscreen Qt smoke test for `ExecutableSignatureDialog` (all 3 tabs).
"""
from __future__ import annotations

import copy
import hashlib
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
for _p in (str(SRC), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import veritas_desktop  # noqa: E402

veritas_desktop.install_legacy_import_aliases()

import _veritas_lite_bridge  # noqa: E402

_vl = _veritas_lite_bridge.ensure_veritas_lite()

from notary_widget.controller import NotaryController  # noqa: E402
from veritas_desktop.signing.adaptor_schnorr import (  # noqa: E402
    AdaptorPreSignature,
    adaptor_adapt,
    adaptor_extract,
    adaptor_extract_message,
    adaptor_presign_digest,
    adaptor_presign_message,
    adaptor_verify_digest,
    adaptor_verify_message,
    generate_adaptor_secret,
)
from veritas_desktop.signing.executable_capability import (  # noqa: E402
    CAPABILITY_SIG_SCHEME_V2,
    CapabilityEnforcer,
    build_executable_capability,
    validate_predicate_ast,
    verify_executable_capability,
)
from veritas_desktop.signing.taproot_mast import (  # noqa: E402
    TaprootMastCommitment,
    build_taproot_mast,
    compile_policy_tapleaf,
    verify_taproot_mast_commitment,
)
from veritas_lite.crypto_core import generate_signing_keypair, verify_schnorr  # noqa: E402


def _vl_version_tuple() -> tuple[int, int, int]:
    parts = str(getattr(_vl, "__version__", "0.0.0")).split(".")[:3]
    return int(parts[0]), int(parts[1]), int(parts[2])


# ── 1. BIP-340 Schnorr Adaptor Signatures ────────────────────────────────────

def test_bip340_adaptor_presign_verify_adapt_extract_20_random_trials() -> None:
    for i in range(20):
        kp = generate_signing_keypair()
        priv = bytes.fromhex(kp["privkey_hex"])
        pub_x = bytes.fromhex(kp["pubkey_xonly"])
        secret_t, point_T = generate_adaptor_secret()
        msg = f"veritas-adaptor-trial-{i}".encode("utf-8")
        digest = hashlib.sha256(msg).digest()

        presig = adaptor_presign_digest(priv, digest, point_T)
        assert adaptor_verify_digest(pub_x, digest, presig) is True
        assert adaptor_verify_message(pub_x, msg, presig) is True

        # Wrong message or wrong pubkey MUST fail verification
        assert adaptor_verify_digest(pub_x, hashlib.sha256(b"other").digest(), presig) is False
        other_pub = bytes.fromhex(generate_signing_keypair()["pubkey_xonly"])
        assert adaptor_verify_digest(other_pub, digest, presig) is False

        # Adapt produces a standard 64 B BIP-340 signature verified by veritas_lite.verify_schnorr
        sig64 = adaptor_adapt(presig, secret_t)
        assert len(sig64) == 64
        assert verify_schnorr(pub_x, msg, sig64) is True

        # Atomic extraction recovers exact 32-byte secret t
        recovered_t = adaptor_extract(presig, sig64, pubkey_xonly=pub_x, msg32=digest)
        assert recovered_t == secret_t
        assert adaptor_extract_message(presig, sig64, pubkey_xonly=pub_x, message=msg) == secret_t


def test_bip340_adaptor_fail_closed_tamper_and_wrong_secret() -> None:
    kp = generate_signing_keypair()
    priv = bytes.fromhex(kp["privkey_hex"])
    pub_x = bytes.fromhex(kp["pubkey_xonly"])
    secret_t, point_T = generate_adaptor_secret()
    wrong_t, _ = generate_adaptor_secret()
    msg = b"fidelity-bond-slashing-clause"

    presig = adaptor_presign_message(priv, msg, point_T)

    # Wrong secret t MUST be rejected fail-closed
    with pytest.raises(ValueError, match="does not match"):
        adaptor_adapt(presig, wrong_t)

    # Tampered s_tilde MUST fail verify and adapt
    bad_d = presig.to_dict()
    s_bytes = bytearray(bytes.fromhex(bad_d["s_tilde_hex"]))
    s_bytes[0] ^= 0x01
    bad_d["s_tilde_hex"] = s_bytes.hex()
    bad_presig = AdaptorPreSignature.from_dict(bad_d)
    assert adaptor_verify_message(pub_x, msg, bad_presig) is False
    with pytest.raises(ValueError):
        adaptor_adapt(bad_presig, secret_t)

    # Tampered completed signature MUST fail extraction
    sig64 = bytearray(adaptor_adapt(presig, secret_t))
    sig64[40] ^= 0xFF
    with pytest.raises(ValueError):
        adaptor_extract_message(presig, bytes(sig64), pubkey_xonly=pub_x, message=msg)


# ── 2. BIP-341 Taproot MAST ──────────────────────────────────────────────────

@pytest.mark.parametrize("leaf_count", [1, 2, 3, 5])
def test_taproot_mast_balanced_and_unbalanced_trees_and_tamper_matrix(leaf_count: int) -> None:
    kp = generate_signing_keypair()
    pk_hex = kp["pubkey_xonly"]

    leaves = []
    for idx in range(leaf_count):
        script = compile_policy_tapleaf(
            pk_hex,
            csv_delay_blocks=(144 * idx) if idx > 0 else None,
            hashlock_sha256_hex=hashlib.sha256(f"clause-{idx}".encode()).hexdigest() if idx % 2 == 1 else None,
        )
        leaves.append((f"clause_{idx}", script))

    mast = build_taproot_mast(pk_hex, leaves)
    ok, errs = verify_taproot_mast_commitment(mast)
    assert ok is True and errs == []
    assert len(mast.output_pubkey_xonly_hex) == 64
    assert mast.output_parity in (0, 1)

    # Round-trip JSON serialization
    mast2 = TaprootMastCommitment.from_dict(mast.to_dict())
    assert verify_taproot_mast_commitment(mast2)[0] is True

    # Tamper 1: flip 1 byte in leaf script -> FAIL
    d_bad_script = mast.to_dict()
    sb = bytearray(bytes.fromhex(d_bad_script["leaves"][0]["script_hex"]))
    sb[-1] ^= 0x01
    d_bad_script["leaves"][0]["script_hex"] = sb.hex()
    assert verify_taproot_mast_commitment(TaprootMastCommitment.from_dict(d_bad_script))[0] is False

    # Tamper 2: flip tweaked output key Q -> FAIL
    d_bad_q = mast.to_dict()
    qb = bytearray(bytes.fromhex(d_bad_q["output_pubkey_xonly_hex"]))
    qb[0] ^= 0x01
    d_bad_q["output_pubkey_xonly_hex"] = qb.hex()
    assert verify_taproot_mast_commitment(TaprootMastCommitment.from_dict(d_bad_q))[0] is False

    # Tamper 3: flip parity -> FAIL
    d_bad_par = mast.to_dict()
    d_bad_par["output_parity"] = 1 - d_bad_par["output_parity"]
    assert verify_taproot_mast_commitment(TaprootMastCommitment.from_dict(d_bad_par))[0] is False


# ── 3. veritas_capability_v1 (Non-Turing DSL + L1 Bindings + Fail-Closed) ───

def test_predicate_ast_static_safety_bounds() -> None:
    # Arbitrary code / unknown ops rejected
    assert validate_predicate_ast({"op": "eval", "code": "__import__('os').system('id')"}) != []
    # NaN / bool numeric rejected
    assert validate_predicate_ast({"op": "lte", "field": "x", "value": float("nan")}) != []
    assert validate_predicate_ast({"op": "lte", "field": "x", "value": True}) != []

    # Excessive nesting depth (> 16) rejected
    deep = {"op": "eq", "field": "a", "value": 1}
    for _ in range(20):
        deep = {"op": "not", "arg": deep}
    assert any("depth" in e.lower() for e in validate_predicate_ast(deep))

    # Excessive node count (> 128) rejected
    wide = {"op": "and", "args": [{"op": "eq", "field": "x", "value": i} for i in range(140)]}
    assert any("node count" in e.lower() for e in validate_predicate_ast(wide))


def test_unified_executable_capability_adaptor_mast_and_fail_closed_enforcer() -> None:
    issuer = generate_signing_keypair()
    reviewer_1 = generate_signing_keypair()
    reviewer_2 = generate_signing_keypair()
    issuer_sk = bytes.fromhex(issuer["privkey_hex"])
    issuer_pk = issuer["pubkey_xonly"]

    # L1 Adaptor Signature binding
    witness_t, point_T = generate_adaptor_secret()
    bond_msg = b"veritas/fidelity-bond/release-v1.3"
    presig = adaptor_presign_message(issuer_sk, bond_msg, point_T)

    # L1 Taproot MAST binding
    mast = build_taproot_mast(
        issuer_pk,
        [
            ("coop_exec", compile_policy_tapleaf(issuer_pk)),
            ("timeout_144", compile_policy_tapleaf(issuer_pk, csv_delay_blocks=144)),
        ],
    )

    payload_hash = hashlib.sha256(b"verified-firmware-image-v1.3").hexdigest()
    predicate = {
        "op": "and",
        "args": [
            {"op": "lte", "field": "amount_sats", "value": 50000},
            {"op": "height_between", "min_height": 900000, "max_height": 950000},
            {"op": "sha256_eq", "field": "artifact_sha256", "value": payload_hash},
            {
                "op": "quorum_signed",
                "min_signers": 2,
                "allowed_pubkeys": [reviewer_1["pubkey_xonly"], reviewer_2["pubkey_xonly"]],
            },
            {"op": "not_quarantined", "peer_id": "robot-alpha"},
            {"op": "adaptor_secret_matches", "adaptor_point_hex": point_T.hex()},
        ],
    }

    cap = build_executable_capability(
        action="robot:deploy_firmware",
        intent="Deploy signed firmware only when 2 reviewers approve, peer is healthy, and oracle releases t",
        predicate=predicate,
        issuer_privkey=issuer_sk,
        expires_at_height=950000,
        max_uses=1,
        adaptor_presig=presig,
        adaptor_required=True,
        taproot_mast=mast,
    )
    ok_static, static_errs = verify_executable_capability(cap, expected_issuer_pubkeys=[issuer_pk])
    assert ok_static is True and static_errs == []

    enforcer = CapabilityEnforcer(trusted_issuer_pubkeys=[issuer_pk])
    calls = []

    def _side_effect_handler(ctx):
        calls.append(ctx["artifact_sha256"])
        return {"deployed": True}

    good_ctx = {
        "amount_sats": 10000,
        "current_height": 910000,
        "artifact_sha256": payload_hash,
        "verified_co_signers": [reviewer_1["pubkey_xonly"], reviewer_2["pubkey_xonly"]],
        "isolated_peers": [],
    }

    # Negative 1: wrong action -> BLOCKED
    r_act = enforcer.execute(cap, expected_action="robot:self_destruct", context=good_ctx, handler=_side_effect_handler, witness_adaptor_secret=witness_t)
    assert r_act.executed is False and len(calls) == 0

    # Negative 2: expired block height -> BLOCKED
    r_exp = enforcer.execute(cap, expected_action="robot:deploy_firmware", context={**good_ctx, "current_height": 950001}, handler=_side_effect_handler, witness_adaptor_secret=witness_t)
    assert r_exp.executed is False and any("EXPIRED" in e for e in r_exp.errors) and len(calls) == 0

    # Negative 3: peer quarantined -> BLOCKED
    r_q = enforcer.execute(cap, expected_action="robot:deploy_firmware", context={**good_ctx, "isolated_peers": ["robot-alpha"]}, handler=_side_effect_handler, witness_adaptor_secret=witness_t)
    assert r_q.executed is False and len(calls) == 0

    # Negative 4: missing adaptor witness secret -> BLOCKED
    r_nw = enforcer.execute(cap, expected_action="robot:deploy_firmware", context=good_ctx, handler=_side_effect_handler, witness_adaptor_secret=None)
    assert r_nw.executed is False and len(calls) == 0

    # Negative 5: tampered intent after signing -> BLOCKED
    tampered = copy.deepcopy(cap)
    tampered["intent"] = "Tampered unauthorized meaning"
    r_tmp = enforcer.execute(tampered, expected_action="robot:deploy_firmware", context=good_ctx, handler=_side_effect_handler, witness_adaptor_secret=witness_t)
    assert r_tmp.executed is False and len(calls) == 0

    # Negative 6: require_pqc rejects v1 capability (anti-downgrade)
    pqc_enf = CapabilityEnforcer(require_pqc=True)
    r_dg = pqc_enf.execute(cap, expected_action="robot:deploy_firmware", context=good_ctx, handler=_side_effect_handler, witness_adaptor_secret=witness_t)
    assert r_dg.executed is False and any("PQC_REQUIRED_DOWNGRADE_REJECTED" in e for e in r_dg.errors) and len(calls) == 0

    # Positive: all conditions + witness secret t satisfied -> EXECUTED & completed BIP-340 sig emitted!
    r_ok = enforcer.execute(
        cap,
        expected_action="robot:deploy_firmware",
        context=good_ctx,
        handler=_side_effect_handler,
        witness_adaptor_secret=witness_t,
    )
    assert r_ok.executed is True
    assert len(calls) == 1
    assert r_ok.handler_output == {"deployed": True}
    assert r_ok.taproot_output_pubkey_hex == mast.output_pubkey_xonly_hex
    assert r_ok.completed_adaptor_sig_hex is not None
    sig64 = bytes.fromhex(r_ok.completed_adaptor_sig_hex)
    assert verify_schnorr(bytes.fromhex(issuer_pk), bond_msg, sig64) is True
    assert adaptor_extract_message(presig, sig64, pubkey_xonly=bytes.fromhex(issuer_pk), message=bond_msg) == witness_t

    # Anti-replay: second execution of max_uses=1 capability MUST be BLOCKED!
    r_rep = enforcer.execute(
        cap,
        expected_action="robot:deploy_firmware",
        context=good_ctx,
        handler=_side_effect_handler,
        witness_adaptor_secret=witness_t,
    )
    assert r_rep.executed is False
    assert any("CAPABILITY_REPLAY_BLOCKED" in e for e in r_rep.errors)
    assert len(calls) == 1


def test_hybrid_pqc_executable_capability_when_backend_available() -> None:
    ctrl = NotaryController()
    target_alg = "ML-DSA-87" if _vl_version_tuple() >= (1, 3, 0) else "SLH-DSA-SHA2-128s"
    if ctrl.pqc_backend_name(alg=target_alg) is None:
        pytest.skip(f"Optional {target_alg} backend not installed")

    k_info, priv_hex = ctrl.generate_keypair()
    pqc_pub, pqc_priv = ctrl.generate_pqc_keypair(alg=target_alg)
    fp = ctrl.pqc_pubkey_fingerprint(pqc_pub, alg=target_alg)

    cap = ctrl.issue_executable_capability(
        action="treasury:approve",
        intent="Hybrid PQC CNSA-ready capability mandate",
        predicate={"op": "lte", "field": "amount_sats", "value": 25000},
        privkey_hex=priv_hex,
        pqc_privkey_hex=pqc_priv,
        pqc_pubkey=pqc_pub,
        pqc_alg=target_alg,
    )
    assert cap["signature"]["scheme"] == CAPABILITY_SIG_SCHEME_V2
    assert cap["issuer_pqc_alg"] == target_alg

    pin_to_check = fp if _vl_version_tuple() >= (1, 3, 0) else pqc_pub
    res = ctrl.verify_and_execute_capability(
        cap,
        expected_action="treasury:approve",
        context={"amount_sats": 1000},
        require_pqc=True,
        trusted_issuer_pubkeys=[k_info.pubkey_xonly],
        trusted_issuer_pqc_pubkeys=[pin_to_check],
    )
    assert res.executed is True


# ── 4. Offscreen Qt Smoke Test for ExecutableSignatureDialog ─────────────────

def test_executable_signature_dialog_and_widget_offscreen_smoke() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qt_compat import QApplication
    from notary_widget.capability_dialog import ExecutableSignatureDialog
    from notary_widget.widget import NotaryWidget

    app = QApplication.instance() or QApplication([])
    w = NotaryWidget(compact=False)
    try:
        assert w.tabs.count() == 5
        assert hasattr(w, "btn_seal_capability")

        k_info, priv_hex = w.controller.generate_keypair()
        dlg = ExecutableSignatureDialog(
            w.controller,
            privkey_hex=priv_hex,
            pubkey_xonly=k_info.pubkey_xonly,
            parent=w,
        )
        try:
            assert dlg.tabs.count() == 3
            # Exercise Tab 2: Adaptor witness -> presign -> adapt+extract
            dlg._action_gen_adaptor_witness()
            dlg._action_create_presig()
            assert dlg._last_presig is not None
            dlg._action_adapt_and_extract()
            assert "OK" in dlg.txt_adp_out.toPlainText()

            # Exercise Tab 3: Taproot MAST compile + verify
            dlg._action_build_mast()
            assert dlg._last_mast is not None
            assert "OK" in dlg.txt_mast_out.toPlainText()

            # Exercise Tab 1: Unified Capability binding L1 Adaptor + MAST -> issue -> execute
            dlg.chk_cap_bind_l1.setChecked(True)
            dlg._action_issue_capability()
            assert dlg._last_capability is not None
            dlg._action_execute_capability()
            assert "EXECUTED (OK)" in dlg.txt_cap_out.toPlainText()
        finally:
            dlg.close()
            dlg.deleteLater()
    finally:
        w.close()
        w.deleteLater()
        app.processEvents()
