# -*- coding: utf-8 -*-
"""Parity test suite verifying desktop alignment with `veritas-lite v1.3.0` (and `v1.2.2` fallback).

Covers:
  1. Symmetric fail-closed `UNPINNED_VERIFIER` across `veritas_ai_verify`, `veritas_check`,
     and `NotaryController.verify_bundle` (classical + hybrid PQC asymmetric-pin bypass blocked).
  2. Strict JSON parsing (`NaN`, `-0.0`, duplicate keys) in `veritas_ai_verify` and `veritas_check`.
  3. Base64 case preservation for `ML-DSA-87` pubkeys & compact `sha256:` fingerprints.
  4. Full `ML-DSA-87` (FIPS 204 CNSA 2.0) key save/load/seal/verify/stream cycle on `veritas-lite>=1.3.0`
     and clean fail-closed error guard on `veritas-lite 1.2.2`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import _HOST_APPDATA

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
for _p in (str(SRC), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import veritas_desktop  # noqa: E402

veritas_desktop.install_legacy_import_aliases()

import _veritas_lite_bridge  # noqa: E402

_vl = _veritas_lite_bridge.ensure_veritas_lite()

from notary_widget.controller import (  # noqa: E402
    NotaryController,
    PqcKeyInfo,
    _normalize_pqc_key_or_pin,
)
from veritas_desktop.ai.veritas_ai_bundle import build_ai_bundle, write_ai_bundle  # noqa: E402
from veritas_desktop.ai.veritas_ai_verify import (  # noqa: E402
    main as verify_main,
    verify_bundle_dict,
)
from veritas_desktop.ai.veritas_check import (  # noqa: E402
    check_document,
    check_path,
)
from veritas_lite.crypto_core import generate_signing_keypair, sign_schnorr  # noqa: E402
from veritas_lite.pqc_core import get_pqc_backend  # noqa: E402
from veritas_lite.veritas_ai_bundle import (  # noqa: E402
    canonical_bundle_signing_bytes,
    compute_bundle_digest,
)
from veritas_lite.veritas_engine import sign_settlement_evidence  # noqa: E402


def _vl_version_tuple() -> tuple[int, int, int]:
    parts = str(getattr(_vl, "__version__", "0.0.0")).split(".")[:3]
    return int(parts[0]), int(parts[1]), int(parts[2])


def _run_check_cli(args: list[str]) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    host_appdata = os.environ.get("VERITAS_HOST_APPDATA") or _HOST_APPDATA
    if host_appdata:
        env["APPDATA"] = host_appdata
    py_entries = [str(SRC)]
    if env.get("PYTHONPATH"):
        py_entries.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(py_entries)
    return subprocess.run(
        [sys.executable, "-m", "veritas_desktop.ai.veritas_check", *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        check=False,
    )


def _make_settled_v1_bundle(tmp_path: Path):
    """Build a cryptographically valid CHECK-V1 SETTLED_BY_ORACLE bundle with an independent verifier."""
    author = generate_signing_keypair()
    verifier = generate_signing_keypair()
    author_sk = bytes.fromhex(author["privkey_hex"])
    verifier_sk = bytes.fromhex(verifier["privkey_hex"])
    text = "Veritas desktop parity test settled payload\n"
    content_file = tmp_path / "settled_v1.txt"
    content_file.write_bytes(text.encode("utf-8"))

    # First build base bundle with inline content_utf8 so bundle_digest includes CHECK-V1 fields
    base = build_ai_bundle(
        content_bytes=text.encode("utf-8"),
        ai_claim="Settled v1 parity claim",
        sign_privkey=author_sk,
    )
    base["profile"] = "CHECK-V1"
    base["content_utf8"] = text
    b_digest = compute_bundle_digest(base)

    ev = sign_settlement_evidence(
        "SETTLED_BY_ORACLE",
        bundle_digest=b_digest,
        mechanism="bitvm_fraud_proof",
        evidence_ref="a" * 64,
        resolution_hash="b" * 64,
        signer_privkeys=[verifier_sk],
    )
    bundle = build_ai_bundle(
        content_bytes=text.encode("utf-8"),
        ai_claim="Settled v1 parity claim",
        verifiability_state="SETTLED_BY_ORACLE",
        verifiability_evidence=ev,
        sign_privkey=author_sk,
    )
    bundle["profile"] = "CHECK-V1"
    bundle["content_utf8"] = text
    # Recompute exact bundle_digest with profile + content_utf8 and re-sign both settlement and envelope
    final_digest = compute_bundle_digest(bundle)
    ev2 = sign_settlement_evidence(
        "SETTLED_BY_ORACLE",
        bundle_digest=final_digest,
        mechanism="bitvm_fraud_proof",
        evidence_ref="a" * 64,
        resolution_hash="b" * 64,
        signer_privkeys=[verifier_sk],
    )
    bundle["epistemic_mass"]["m_verifiability"] = {
        "state": "SETTLED_BY_ORACLE",
        **ev2,
        "trust_boundary": (
            "EXTERNAL TRUST: settlement depends on external mechanism bitvm_fraud_proof."
        ),
    }
    bundle["signatures"]["bundle_digest"] = final_digest
    bundle["signatures"]["schnorr_hex"] = sign_schnorr(
        author_sk, canonical_bundle_signing_bytes(bundle)
    ).hex()

    bundle_path = tmp_path / "settled_v1.bundle.json"
    write_ai_bundle(bundle, str(bundle_path))
    return bundle, bundle_path, content_file, author["pubkey_xonly"], verifier["pubkey_xonly"]


def _make_settled_v2_bundle(tmp_path: Path):
    """Build a cryptographically valid hybrid v2 SETTLED_BY_ORACLE bundle (SLH-DSA-SHA2-128s)."""
    from veritas_lite.pqc_core import (
        canonical_bundle_signing_bytes_v2_from_digest,
        encode_pqc_sig_b64,
        sign_settlement_evidence_v2,
        sign_slh_dsa,
    )

    backend = get_pqc_backend()
    if backend is None:
        pytest.skip("Optional PQC backend not installed")

    author = generate_signing_keypair()
    verifier = generate_signing_keypair()
    author_sk = bytes.fromhex(author["privkey_hex"])
    verifier_sk = bytes.fromhex(verifier["privkey_hex"])
    a_pqc_pk_b, a_pqc_sk = backend.keygen()
    v_pqc_pk_b, v_pqc_sk = backend.keygen()
    a_pqc_pk = a_pqc_pk_b.hex()
    v_pqc_pk = v_pqc_pk_b.hex()

    text = "Veritas desktop parity test settled hybrid v2 payload\n"
    content_file = tmp_path / "settled_v2.txt"
    content_file.write_bytes(text.encode("utf-8"))

    bundle = build_ai_bundle(
        content_bytes=text.encode("utf-8"),
        ai_claim="Settled v2 hybrid parity claim",
        sign_privkey=author_sk,
        sign_pqc_privkey=a_pqc_sk,
        pqc_pubkey=a_pqc_pk,
    )
    bundle["profile"] = "CHECK-V1"
    bundle["content_utf8"] = text
    final_digest = compute_bundle_digest(bundle)

    ev2 = sign_settlement_evidence_v2(
        "SETTLED_BY_ORACLE",
        bundle_digest=final_digest,
        mechanism="bitvm_fraud_proof",
        evidence_ref="c" * 64,
        resolution_hash="d" * 64,
        signer_privkeys=[verifier_sk],
        pqc_signer_privkeys=[v_pqc_sk],
    )
    bundle["epistemic_mass"]["m_verifiability"] = {
        "state": "SETTLED_BY_ORACLE",
        **ev2,
        "trust_boundary": (
            "EXTERNAL TRUST: settlement depends on external mechanism bitvm_fraud_proof."
        ),
    }
    msg_v2 = canonical_bundle_signing_bytes_v2_from_digest(final_digest)
    bundle["signatures"]["bundle_digest"] = final_digest
    bundle["signatures"]["schnorr_hex"] = sign_schnorr(author_sk, msg_v2).hex()
    bundle["signatures"]["pqc_sig"] = encode_pqc_sig_b64(sign_slh_dsa(a_pqc_sk, msg_v2))

    bundle_path = tmp_path / "settled_v2.bundle.json"
    write_ai_bundle(bundle, str(bundle_path))
    return (
        bundle,
        bundle_path,
        content_file,
        author["pubkey_xonly"],
        a_pqc_pk,
        verifier["pubkey_xonly"],
        v_pqc_pk,
    )


# ── 1. Base64 Case Preservation & Pin Normalization ──────────────────────────

def test_normalize_pqc_key_or_pin_preserves_base64_case() -> None:
    # 64-hex SLH-DSA pubkey lowercased
    assert _normalize_pqc_key_or_pin("  " + "AB" * 32 + "  ") == "ab" * 32
    # Compact sha256: fingerprint lowercased
    assert _normalize_pqc_key_or_pin("SHA256:" + "CD" * 32) == "sha256:" + "cd" * 32
    # Case-sensitive Base64 ML-DSA-87 pubkey MUST preserve exact case
    mixed_b64 = "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789+/" * 10 + "=="
    assert _normalize_pqc_key_or_pin(" " + mixed_b64 + "\n") == mixed_b64
    assert _normalize_pqc_key_or_pin("   ") is None
    assert _normalize_pqc_key_or_pin(None) is None


# ── 2. Strict JSON Parsing in Desktop Verifier & CHECK-V1 CLIs ───────────────

def test_strict_json_rejects_duplicate_keys_nan_and_neg_zero(tmp_path: Path) -> None:
    cases = [
        ("dup.json", '{"schema": "veritas_ai_bundle_v1", "schema": "evil"}'),
        ("nan.json", '{"schema": "veritas_ai_bundle_v1", "x": NaN}'),
        ("negzero.json", '{"schema": "veritas_ai_bundle_v1", "x": -0.0}'),
    ]
    for fname, raw in cases:
        p = tmp_path / fname
        p.write_text(raw, encoding="utf-8")

        assert verify_main([str(p)]) == 1
        assert check_path(str(p)) == "SCHEMA"

        proc = _run_check_cli([str(p)])
        assert proc.returncode == 1
        assert proc.stdout == b"niezgodne\n"
        assert proc.stderr == b"SCHEMA\n"


# ── 3. Symmetric UNPINNED_VERIFIER (Classical & Hybrid PQC) ──────────────────

def test_classical_settled_bundle_fail_closed_unpinned_verifier_parity(tmp_path: Path) -> None:
    bundle, bundle_path, content_file, author_pk, verifier_pk = _make_settled_v1_bundle(tmp_path)

    # API default remains backward compatible (allow_unpinned_verifiers=True)
    errs_compat, _ = verify_bundle_dict(bundle, str(content_file), require_signature=True)
    assert errs_compat == []
    assert check_document(bundle) is None

    # Explicit allow_unpinned_verifiers=False fails closed without verifier allowlist
    errs_unpin, _ = verify_bundle_dict(
        bundle,
        str(content_file),
        require_signature=True,
        allow_unpinned_verifiers=False,
    )
    assert any("UNPINNED_VERIFIER" in e for e in errs_unpin)
    assert check_document(bundle, allow_unpinned_verifiers=False) == "UNPINNED_VERIFIER"

    # CLI defaults to fail-closed UNPINNED_VERIFIER
    assert verify_main([str(bundle_path), "--content", str(content_file)]) == 1
    proc_unpin = _run_check_cli([str(bundle_path)])
    assert proc_unpin.returncode == 1
    assert proc_unpin.stdout == b"niezgodne\n"
    assert proc_unpin.stderr == b"UNPINNED_VERIFIER\n"

    # Pinning verifier allowlist passes CLI & API
    assert (
        verify_main(
            [
                str(bundle_path),
                "--content",
                str(content_file),
                "--expected-pubkey",
                author_pk,
                "--expected-verifier-pubkey",
                verifier_pk,
            ]
        )
        == 0
    )
    proc_pin = _run_check_cli(
        [
            "--expected-pubkey",
            author_pk,
            "--expected-verifier-pubkey",
            verifier_pk,
            str(bundle_path),
        ]
    )
    assert proc_pin.returncode == 0
    assert proc_pin.stdout == b"zgodne\n"
    assert proc_pin.stderr == b""

    # Explicit --allow-unpinned-verifiers opts out on CLI
    assert (
        verify_main([str(bundle_path), "--content", str(content_file), "--allow-unpinned-verifiers"])
        == 0
    )
    proc_optout = _run_check_cli(["--allow-unpinned-verifiers", str(bundle_path)])
    assert proc_optout.returncode == 0
    assert proc_optout.stdout == b"zgodne\n"

    # NotaryController.verify_bundle enforces the same policy
    ctrl = NotaryController()
    r_fail = ctrl.verify_bundle(
        str(bundle_path),
        content_path=str(content_file),
        allow_unpinned_verifiers=False,
        run_check_v1=True,
    )
    assert r_fail.ok is False
    assert any("UNPINNED_VERIFIER" in e for e in r_fail.errors)
    assert r_fail.check_v1_reason == "UNPINNED_VERIFIER"

    r_ok = ctrl.verify_bundle(
        str(bundle_path),
        content_path=str(content_file),
        expected_pubkey=author_pk,
        expected_verifier_pubkeys=[verifier_pk],
        allow_unpinned_verifiers=False,
        run_check_v1=True,
    )
    assert r_ok.ok is True
    assert r_ok.check_v1_ok is True


def test_hybrid_pqc_settled_bundle_requires_symmetric_both_verifier_pins(tmp_path: Path) -> None:
    (
        bundle,
        bundle_path,
        content_file,
        author_pk,
        author_pqc_pk,
        verifier_pk,
        verifier_pqc_pk,
    ) = _make_settled_v2_bundle(tmp_path)

    # Asymmetric bypass 1: BIP-340 pinned, PQC missing under require_pqc=True -> MUST FAIL
    errs_no_pqc, _ = verify_bundle_dict(
        bundle,
        str(content_file),
        require_pqc=True,
        expected_verifier_pubkeys=[verifier_pk],
        allow_unpinned_verifiers=False,
    )
    assert any("UNPINNED_VERIFIER" in e for e in errs_no_pqc)
    assert (
        check_document(
            bundle,
            require_pqc=True,
            expected_verifier_pubkeys=[verifier_pk],
            allow_unpinned_verifiers=False,
        )
        == "UNPINNED_VERIFIER"
    )

    # Asymmetric bypass 2 (Red-Team P1 fix): PQC pinned, BIP-340 missing -> MUST FAIL
    errs_no_bip, _ = verify_bundle_dict(
        bundle,
        str(content_file),
        require_pqc=True,
        expected_verifier_pqc_pubkeys=[verifier_pqc_pk],
        allow_unpinned_verifiers=False,
    )
    assert any("UNPINNED_VERIFIER" in e for e in errs_no_bip)
    assert (
        check_document(
            bundle,
            require_pqc=True,
            expected_verifier_pqc_pubkeys=[verifier_pqc_pk],
            allow_unpinned_verifiers=False,
        )
        == "UNPINNED_VERIFIER"
    )

    # CLI check for asymmetric PQC-only pin -> MUST FAIL with UNPINNED_VERIFIER
    assert (
        verify_main(
            [
                str(bundle_path),
                "--content",
                str(content_file),
                "--require-pqc",
                "--expected-verifier-pqc-pubkey",
                verifier_pqc_pk,
            ]
        )
        == 1
    )
    proc_asym = _run_check_cli(
        [
            "--require-pqc",
            "--expected-verifier-pqc-pubkey",
            verifier_pqc_pk,
            str(bundle_path),
        ]
    )
    assert proc_asym.returncode == 1
    assert proc_asym.stdout == b"niezgodne\n"
    assert proc_asym.stderr == b"UNPINNED_VERIFIER\n"

    # Symmetric BOTH pins -> PASSES across verify_bundle_dict, CLI, veritas_check, and NotaryController
    errs_both, _ = verify_bundle_dict(
        bundle,
        str(content_file),
        require_pqc=True,
        expected_pubkey=author_pk,
        expected_pqc_pubkey=author_pqc_pk,
        expected_verifier_pubkeys=[verifier_pk],
        expected_verifier_pqc_pubkeys=[verifier_pqc_pk],
        allow_unpinned_verifiers=False,
    )
    assert errs_both == []
    assert (
        verify_main(
            [
                str(bundle_path),
                "--content",
                str(content_file),
                "--require-pqc",
                "--expected-pubkey",
                author_pk,
                "--expected-pqc-pubkey",
                author_pqc_pk,
                "--expected-verifier-pubkey",
                verifier_pk,
                "--expected-verifier-pqc-pubkey",
                verifier_pqc_pk,
            ]
        )
        == 0
    )
    proc_both = _run_check_cli(
        [
            "--require-pqc",
            "--expected-pubkey",
            author_pk,
            "--expected-pqc-pubkey",
            author_pqc_pk,
            "--expected-verifier-pubkey",
            verifier_pk,
            "--expected-verifier-pqc-pubkey",
            verifier_pqc_pk,
            str(bundle_path),
        ]
    )
    assert proc_both.returncode == 0
    assert proc_both.stdout == b"zgodne\n"

    ctrl = NotaryController()
    r_asym = ctrl.verify_bundle(
        str(bundle_path),
        content_path=str(content_file),
        require_pqc=True,
        expected_verifier_pqc_pubkeys=[verifier_pqc_pk],
        allow_unpinned_verifiers=False,
        run_check_v1=True,
    )
    assert r_asym.ok is False
    assert any("UNPINNED_VERIFIER" in e for e in r_asym.errors)
    assert r_asym.check_v1_reason == "UNPINNED_VERIFIER"

    r_sym = ctrl.verify_bundle(
        str(bundle_path),
        content_path=str(content_file),
        require_pqc=True,
        expected_pubkey=author_pk,
        expected_pqc_pubkey=author_pqc_pk,
        expected_verifier_pubkeys=[verifier_pk],
        expected_verifier_pqc_pubkeys=[verifier_pqc_pk],
        allow_unpinned_verifiers=False,
        run_check_v1=True,
    )
    assert r_sym.ok is True
    assert r_sym.check_v1_ok is True


# ── 4. ML-DSA-87 (FIPS 204 CNSA 2.0) End-to-End Parity & v1.2.2 Guard ───────

def test_ml_dsa_87_full_lifecycle_or_v122_guard(tmp_path: Path) -> None:
    ctrl = NotaryController()

    if _vl_version_tuple() < (1, 3, 0):
        assert ctrl.supported_pqc_algorithms() == ("SLH-DSA-SHA2-128s",)
        assert ctrl.pqc_backend_name(alg="ML-DSA-87") is None
        with pytest.raises(ValueError, match="1.3.0"):
            ctrl.generate_pqc_keypair(alg="ML-DSA-87")
        with pytest.raises(ValueError, match="1.3.0"):
            build_ai_bundle(content_bytes=b"abc", pqc_alg="ML-DSA-87")
        return

    assert "ML-DSA-87" in ctrl.supported_pqc_algorithms()
    if ctrl.pqc_backend_name(alg="ML-DSA-87") is None:
        pytest.skip("Optional ML-DSA-87 backend not installed")

    from veritas_lite.pqc_core import pqc_pubkey_fingerprint
    from veritas_lite.stream import VeritasStream

    bip_info, bip_priv = ctrl.generate_keypair()
    ml_pub_b64, ml_priv_hex = ctrl.generate_pqc_keypair(alg="ML-DSA-87")
    assert len(ml_pub_b64) == 3456
    assert len(ml_priv_hex) == 4896 * 2
    assert any(ch.isupper() for ch in ml_pub_b64) and any(ch.islower() for ch in ml_pub_b64)
    fp = pqc_pubkey_fingerprint(ml_pub_b64, alg="ML-DSA-87")
    assert fp.startswith("sha256:") and len(fp) == 71

    # Key save/load round-trip + tampered key fail-closed check
    ml_info = PqcKeyInfo(
        pqc_pubkey=ml_pub_b64,
        algorithm="ML-DSA-87",
        backend_name=ctrl.pqc_backend_name(alg="ML-DSA-87"),
    )
    key_file = tmp_path / "ml_dsa_87_key.json"
    saved_key = ctrl.save_pqc_key_file(ml_info, ml_priv_hex, str(key_file))
    loaded_info, loaded_priv = ctrl.load_pqc_key_file(saved_key)
    assert loaded_info.algorithm == "ML-DSA-87"
    assert loaded_info.pqc_pubkey == ml_pub_b64
    assert loaded_priv == ml_priv_hex

    # Tampered ML-DSA-87 pubkey (mismatched valid keypair) MUST fail closed on load
    other_pub_b64, _ = ctrl.generate_pqc_keypair(alg="ML-DSA-87")
    bad_key_doc = json.loads(Path(saved_key).read_text(encoding="utf-8"))
    bad_key_doc["pqc_pubkey"] = other_pub_b64
    bad_key_file = tmp_path / "bad_ml_dsa_87_key.json"
    bad_key_file.write_text(json.dumps(bad_key_doc), encoding="utf-8")
    with pytest.raises(ValueError):
        ctrl.load_pqc_key_file(str(bad_key_file))

    # Seal + verify with exact Base64 pubkey preserved AND compact sha256: pin
    doc_text = "ML-DSA-87 FIPS 204 CNSA 2.0 desktop parity artifact\n"
    doc_file = tmp_path / "cnsa2.txt"
    doc_file.write_bytes(doc_text.encode("utf-8"))

    seal_res = ctrl.seal_target(
        str(doc_file),
        output_dir=str(tmp_path / "out_ml"),
        ai_claim="CNSA 2.0 ML-DSA-87 hybrid bundle",
        privkey_hex=bip_priv,
        pqc_privkey_hex=ml_priv_hex,
        pqc_pubkey=ml_pub_b64,
        pqc_alg="ML-DSA-87",
    )
    assert seal_res.signature_scheme == "veritas/bundle-sig/v2"
    assert seal_res.pqc_alg == "ML-DSA-87"
    assert seal_res.pqc_pubkey == ml_pub_b64  # exact Base64 case preserved!

    vr_full = ctrl.verify_bundle(
        seal_res.bundle_path,
        content_path=str(doc_file),
        require_pqc=True,
        expected_pubkey=bip_info.pubkey_xonly,
        expected_pqc_pubkey=ml_pub_b64,
    )
    assert vr_full.ok is True
    assert vr_full.pqc_alg == "ML-DSA-87"
    assert vr_full.pqc_pubkey == ml_pub_b64

    vr_fp = ctrl.verify_bundle(
        seal_res.bundle_path,
        content_path=str(doc_file),
        require_pqc=True,
        expected_pubkey=bip_info.pubkey_xonly,
        expected_pqc_pubkey=fp,
    )
    assert vr_fp.ok is True

    # Lowercased (corrupted) Base64 pin MUST fail closed
    vr_corrupted = ctrl.verify_bundle(
        seal_res.bundle_path,
        content_path=str(doc_file),
        require_pqc=True,
        expected_pqc_pubkey=ml_pub_b64.lower(),
    )
    assert vr_corrupted.ok is False

    # Desktop adapter build_ai_bundle + veritas_ai_verify + veritas_check CLI with ML-DSA-87 & sha256: pin
    b_adapter = build_ai_bundle(
        content_bytes=doc_text.encode("utf-8"),
        ai_claim="Adapter ML-DSA-87 test",
        sign_privkey=bytes.fromhex(bip_priv),
        sign_pqc_privkey=bytes.fromhex(ml_priv_hex),
        pqc_pubkey=ml_pub_b64,
        pqc_alg="ML-DSA-87",
    )
    b_adapter["profile"] = "CHECK-V1"
    b_adapter["content_utf8"] = doc_text
    # Re-sign after adding profile/content_utf8 using veritas_lite directly via fresh build_ai_bundle?
    # Note: profile and content_utf8 are outside AUTHOR_COMMITMENT_FIELDS, so v2 bundle_digest stays identical!
    b_adapter_path = tmp_path / "adapter_ml.bundle.json"
    write_ai_bundle(b_adapter, str(b_adapter_path))

    assert (
        verify_main(
            [
                str(b_adapter_path),
                "--content",
                str(doc_file),
                "--require-pqc",
                "--expected-pubkey",
                bip_info.pubkey_xonly,
                "--expected-pqc-pubkey",
                fp,
            ]
        )
        == 0
    )
    proc_ml = _run_check_cli(
        [
            "--require-pqc",
            "--expected-pubkey",
            bip_info.pubkey_xonly,
            "--expected-pqc-pubkey",
            fp,
            str(b_adapter_path),
        ]
    )
    assert proc_ml.returncode == 0
    assert proc_ml.stdout == b"zgodne\n"

    # VERITAS-STREAM-V1 with ML-DSA-87 + case-sensitive Base64 expected_pqc_pubkey & sha256: pin
    stream = VeritasStream(
        "desktop-ml-dsa-87-stream",
        privkey=bytes.fromhex(bip_priv),
        pqc_privkey=bytes.fromhex(ml_priv_hex),
        pqc_pubkey=ml_pub_b64,
        pqc_alg="ML-DSA-87",
        checkpoint_interval=2,
    )
    stream.append(b"cnsa-chunk-0")
    stream.append(b"cnsa-chunk-1")
    stream.close()
    stream_path = tmp_path / "ml_dsa_87.stream.json"
    stream_path.write_text(json.dumps(stream.to_dict()), encoding="utf-8")

    s_res_full = ctrl.audit_stream_file(
        str(stream_path),
        require_eos=True,
        require_pqc=True,
        expected_pubkey=bip_info.pubkey_xonly,
        expected_pqc_pubkey=ml_pub_b64,
    )
    assert s_res_full.ok is True

    s_res_fp = ctrl.audit_stream_file(
        str(stream_path),
        require_eos=True,
        require_pqc=True,
        expected_pubkey=bip_info.pubkey_xonly,
        expected_pqc_pubkey=fp,
    )
    assert s_res_fp.ok is True
