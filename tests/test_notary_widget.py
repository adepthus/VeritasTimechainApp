# -*- coding: utf-8 -*-
"""Comprehensive headless + offscreen-Qt test suite for `notary_widget`.

Covers:
  1. Architectural & purity guards (zero duplicate crypto/JSON parsers, zero legacy jargon).
  2. Full directory -> manifest -> dual-layer signed bundle (`veritas/bundle-sig/v1`)
     -> Human Receipt -> verify OK -> 1-byte file tamper & ai_claim tamper -> verify FAIL.
  3. Fail-closed negative matrix: duplicate JSON keys, NaN/Infinity, SCALAR_TRUTH,
     SELF_CERTIFIED, SCORE_MISMATCH, legacy sig policy/warning, pubkey_xonly != taproot_xonly,
     m/86' rejection, unsigned chains with expected_pubkey pinned, cooperative cancellation.
  4. RFC 6962 epoch batching, leaf inclusion check, 37-byte VRT1 OP_RETURN payload
     (39-byte scriptPubKey), and optional Tier 3 RFC 3161 .tsq + imprint verification.
  5. Offscreen Qt smoke test (`QT_QPA_PLATFORM=offscreen`) for NotaryWidget,
     EpistemicMassCard, Key masking, compact/expanded switching, and TaskWorker.
"""
from __future__ import annotations

import ast
import json
import os
import stat
import sys
import threading
import time
from pathlib import Path

import pytest

DESKTOP_ROOT = Path(__file__).resolve().parent.parent
DESKTOP_SRC = DESKTOP_ROOT / "src"
for _p in (str(DESKTOP_SRC), str(DESKTOP_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import veritas_desktop  # noqa: E402
veritas_desktop.install_legacy_import_aliases()
import _veritas_lite_bridge

_veritas_lite_bridge.ensure_veritas_lite()

from notary_widget.controller import (  # noqa: E402
    KEY_DOMAIN_NOTE,
    NotaryController,
    OperationCancelledError,
    RFC3161_DISCLAIMER,
    require_veritas_lite_v113,
    require_veritas_lite_v122,
)
from veritas_lite.audit_trail import VeritasAuditTrail  # noqa: E402
from veritas_lite.veritas_iteration_loop import append_step_jsonl  # noqa: E402


def _append_flight_step(path: Path, tag: str, privkey_hex: str | None = None) -> None:
    h = ("0" * 62) + f"{abs(hash(tag)) % 90 + 10:02d}"
    append_step_jsonl(
        str(path),
        hypothesis=f"hypothesis-{tag}",
        falsifier=f"falsifier-{tag}",
        input_sha256=h,
        procedure_sha256=h,
        output_sha256=h,
        privkey=bytes.fromhex(privkey_hex) if privkey_hex else None,
    )


# ── 1. Architectural & Purity Guards ──────────────────────────────────────────

def test_architecture_and_purity_guards() -> None:
    """Verify thin GUI boundaries: no own crypto/JSON parser, no forbidden legacy jargon."""
    pkg_dir = DESKTOP_ROOT / "src" / "veritas_desktop" / "ui" / "notary_widget"
    py_files = sorted(pkg_dir.glob("*.py"))
    assert len(py_files) >= 5

    forbidden_terms = (
        "qualia",
        "markov-blanket",
        "markov blanket",
        "truth score",
        "trust score",
        "95% truth",
    )
    forbidden_imports = {"hashlib", "embit", "ecdsa", "secp256k1", "coincurve"}

    for fpath in py_files:
        src = fpath.read_text(encoding="utf-8")
        low = src.lower()
        for term in forbidden_terms:
            assert term not in low, f"Forbidden legacy/scalar-truth term {term!r} in {fpath.name}"

        tree = ast.parse(src, filename=str(fpath))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_mod = alias.name.split(".")[0]
                    assert root_mod not in forbidden_imports, (
                        f"Crypto duplication: {fpath.name} must not import {alias.name}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                root_mod = node.module.split(".")[0]
                assert root_mod not in forbidden_imports, (
                    f"Crypto duplication: {fpath.name} must not import from {node.module}"
                )
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                if node.value.id == "json" and node.attr in ("load", "loads"):
                    raise AssertionError(
                        f"Raw json.{node.attr} forbidden in {fpath.name}; use veritas_lite._json_strict"
                    )

    # Confirm engine version guard enforces >=1.2.2,<2.0.0 (and preserves legacy alias)
    ver_mod = require_veritas_lite_v122()
    assert require_veritas_lite_v113() is ver_mod
    ver = str(getattr(ver_mod, "__version__", ""))
    parts = tuple(int(p) for p in ver.split(".")[:3])
    assert (1, 2, 2) <= parts < (2, 0, 0)


# ── 2. Full Cycle: Dir -> Manifest -> Signed Bundle -> Verify -> Tamper ──────

def test_full_cycle_dir_manifest_signed_bundle_tamper_and_receipt(tmp_path: Path) -> None:
    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()

    src_dir = tmp_path / "evidence_dir"
    src_dir.mkdir()
    f1 = src_dir / "report.txt"
    f2 = src_dir / "sub" / "notes.txt"
    f2.parent.mkdir()
    f1.write_bytes(b"Veritas deterministic artifact alpha\n")
    f2.write_bytes(b"Second artifact in subdirectory\n")

    out_dir = tmp_path / "sealed_out"
    seal_res = ctrl.seal_target(
        src_dir,
        output_dir=out_dir,
        ai_claim="Author claim: directory frozen before archive",
        privkey_hex=priv_hex,
        export_receipt=True,
        overwrite=False,
    )

    assert seal_res.is_directory is True
    assert seal_res.manifest_path is not None and Path(seal_res.manifest_path).is_file()
    assert seal_res.manifest_file_count == 2
    assert len(seal_res.manifest_root_sha256) == 64
    assert seal_res.signature_scheme == "veritas/bundle-sig/v1"
    assert seal_res.signer_pubkey == key_info.pubkey_xonly
    assert len(seal_res.bundle_digest) == 64
    assert seal_res.receipt_path is not None and Path(seal_res.receipt_path).is_file()
    assert "UNVERIFIED" in seal_res.receipt_markdown

    # Refuses silent overwrite
    with pytest.raises(FileExistsError):
        ctrl.seal_target(src_dir, output_dir=out_dir, privkey_hex=priv_hex, overwrite=False)

    # Verify OK against manifest content (external-file bundle)
    ok_res = ctrl.verify_bundle(
        seal_res.bundle_path,
        content_path=seal_res.manifest_path,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
        run_check_v1=False,
    )
    assert ok_res.ok is True
    assert ok_res.verdict == "OK"
    assert ok_res.errors == ()

    # 1-byte tamper of sealed content (manifest file) -> FAIL
    manifest_p = Path(seal_res.manifest_path)
    raw_manifest = bytearray(manifest_p.read_bytes())
    raw_manifest[0] ^= 0x01
    manifest_p.write_bytes(bytes(raw_manifest))

    tampered_content_res = ctrl.verify_bundle(
        seal_res.bundle_path,
        content_path=manifest_p,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
        run_check_v1=False,
    )
    assert tampered_content_res.ok is False
    assert tampered_content_res.verdict == "FAIL"
    assert any("sha256" in e.lower() or "mismatch" in e.lower() for e in tampered_content_res.errors)

    # Also test single-file 1-byte tamper + ai_claim tamper
    single_file = tmp_path / "doc.bin"
    single_file.write_bytes(b"hello veritas single file")
    s_res = ctrl.seal_target(
        single_file,
        output_dir=tmp_path / "single_out",
        ai_claim="Original claim text",
        privkey_hex=priv_hex,
        export_receipt=False,
    )
    assert ctrl.verify_bundle(s_res.bundle_path, content_path=single_file).ok is True

    # Tamper 1 byte of single_file -> FAIL
    single_file.write_bytes(b"Hello veritas single file")
    assert ctrl.verify_bundle(s_res.bundle_path, content_path=single_file).ok is False
    single_file.write_bytes(b"hello veritas single file")

    # Tamper ai_claim inside signed bundle -> FAIL (veritas/bundle-sig/v1 protects metadata)
    bundle_p = Path(s_res.bundle_path)
    bundle_dict = json.loads(bundle_p.read_text(encoding="utf-8"))
    bundle_dict["ai_claim"] = "Tampered claim text!"
    bundle_p.write_text(json.dumps(bundle_dict, indent=2), encoding="utf-8")

    claim_tamper_res = ctrl.verify_bundle(
        bundle_p,
        content_path=single_file,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
        run_check_v1=False,
    )
    assert claim_tamper_res.ok is False
    assert claim_tamper_res.verdict == "FAIL"
    assert any("signature" in e.lower() or "digest" in e.lower() for e in claim_tamper_res.errors)


# ── 3. Fail-Closed Negative Matrix ────────────────────────────────────────────

def _make_signed_single_bundle(ctrl: NotaryController, tmp_path: Path):
    _, priv = ctrl.generate_keypair()
    f = tmp_path / "sample.txt"
    f.write_text("payload for negative tests", encoding="utf-8")
    res = ctrl.seal_target(f, output_dir=tmp_path / "out", privkey_hex=priv, export_receipt=False)
    return Path(res.bundle_path), f, priv


def test_fail_closed_duplicate_keys_and_nan_infinity(tmp_path: Path) -> None:
    ctrl = NotaryController()

    dup_file = tmp_path / "dup.bundle.json"
    dup_file.write_text('{"schema": "veritas_ai_bundle_v1", "schema": "evil"}', encoding="utf-8")
    res_dup = ctrl.verify_bundle(dup_file)
    assert res_dup.ok is False
    assert any("duplicate" in e.lower() for e in res_dup.errors)

    nan_file = tmp_path / "nan.bundle.json"
    nan_file.write_text('{"schema": "veritas_ai_bundle_v1", "score": NaN}', encoding="utf-8")
    res_nan = ctrl.verify_bundle(nan_file)
    assert res_nan.ok is False
    assert any("nan" in e.lower() or "constant" in e.lower() for e in res_nan.errors)

    inf_file = tmp_path / "inf.bundle.json"
    inf_file.write_text('{"schema": "veritas_ai_bundle_v1", "score": Infinity}', encoding="utf-8")
    res_inf = ctrl.verify_bundle(inf_file)
    assert res_inf.ok is False


def test_fail_closed_check_v1_tokens_scalar_self_certified_score_mismatch(tmp_path: Path) -> None:
    from veritas_lite.crypto_core import sign_schnorr
    from veritas_lite.veritas_ai_bundle import (
        build_ai_bundle,
        canonical_bundle_signing_bytes,
        compute_bundle_digest,
    )

    ctrl = NotaryController()
    info, priv = ctrl.generate_keypair()
    priv_bytes = bytes.fromhex(priv)
    payload_text = "payload for CHECK-V1 self-contained audit"
    content_p = tmp_path / "sample.txt"
    content_p.write_text(payload_text, encoding="utf-8")

    # Build a valid CHECK-V1 self-contained signed bundle (top-level content_utf8)
    base = build_ai_bundle(
        content_bytes=payload_text.encode("utf-8"),
        ai_claim="CHECK-V1 test claim",
        sign_privkey=priv_bytes,
    )
    base["content_utf8"] = payload_text
    # Re-sign full envelope after adding top-level content_utf8
    base["signatures"]["bundle_digest"] = compute_bundle_digest(base)
    base["signatures"]["schnorr_hex"] = sign_schnorr(
        priv_bytes, canonical_bundle_signing_bytes(base)
    ).hex()

    p_ok = tmp_path / "ok_checkv1.bundle.json"
    p_ok.write_text(json.dumps(base, indent=2), encoding="utf-8")
    r_ok = ctrl.verify_bundle(p_ok, content_path=content_p, run_check_v1=True)
    assert r_ok.ok is True
    assert r_ok.check_v1_ok is True
    assert r_ok.check_v1_reason is None

    # HASH_MISMATCH (1-byte tamper in content_utf8)
    bad_hash = json.loads(json.dumps(base))
    bad_hash["content_utf8"] = "Payload for CHECK-V1 self-contained audit"
    p_hm = tmp_path / "hash_mismatch.bundle.json"
    p_hm.write_text(json.dumps(bad_hash), encoding="utf-8")
    r_hm = ctrl.verify_bundle(p_hm, run_check_v1=True)
    assert r_hm.ok is False
    assert r_hm.check_v1_ok is False
    assert r_hm.check_v1_reason == "HASH_MISMATCH"

    # SCALAR_TRUTH (top-level scalar truth field or scalar epistemic_mass)
    scalar = json.loads(json.dumps(base))
    scalar["truth_score"] = 0.99
    p_scalar = tmp_path / "scalar.bundle.json"
    p_scalar.write_text(json.dumps(scalar), encoding="utf-8")
    r_scalar = ctrl.verify_bundle(p_scalar, content_path=content_p, run_check_v1=True)
    assert r_scalar.ok is False
    assert r_scalar.check_v1_ok is False
    assert r_scalar.check_v1_reason == "SCALAR_TRUTH"

    # SELF_CERTIFIED (author signs own SETTLED_BY_ORACLE claim)
    self_cert = json.loads(json.dumps(base))
    self_cert["epistemic_mass"]["m_verifiability"] = {
        "state": "SETTLED_BY_ORACLE",
        "mechanism": "oracle",
        "evidence_ref": "oracle:self",
        "verifier_pubkeys": [info.pubkey_xonly],
    }
    p_sc = tmp_path / "self_cert.bundle.json"
    p_sc.write_text(json.dumps(self_cert), encoding="utf-8")
    r_sc = ctrl.verify_bundle(p_sc, content_path=content_p, run_check_v1=True)
    assert r_sc.ok is False
    assert r_sc.check_v1_ok is False
    assert r_sc.check_v1_reason == "SELF_CERTIFIED"

    # SCORE_MISMATCH (tampered m_irreversibility.score)
    tampered_score = json.loads(json.dumps(base))
    tampered_score["epistemic_mass"]["m_irreversibility"]["score"] = 0.9999
    p_sm = tmp_path / "score_mismatch.bundle.json"
    p_sm.write_text(json.dumps(tampered_score), encoding="utf-8")
    r_sm = ctrl.verify_bundle(p_sm, content_path=content_p, run_check_v1=True)
    assert r_sm.ok is False
    assert r_sm.check_v1_ok is False
    assert r_sm.check_v1_reason == "SCORE_MISMATCH"


def test_fail_closed_key_domain_conflicts_and_atomic_save(tmp_path: Path) -> None:
    ctrl = NotaryController()
    info, priv = ctrl.generate_keypair()
    assert info.key_type == "bip340-untweaked-xonly"
    assert len(info.pubkey_xonly) == 64

    # Deterministic m/8374' derivation
    seed_hex = "0123456789abcdef" * 4
    d1, p1 = ctrl.derive_keypair(seed_hex, account=0, role=0, index=0)
    d2, p2 = ctrl.derive_keypair(seed_hex, account=0, role=0, index=0)
    assert d1.pubkey_xonly == d2.pubkey_xonly
    assert p1 == p2
    assert d1.derivation_path == "m/8374'/0'/0'/0/0"
    assert "m/86'" in KEY_DOMAIN_NOTE

    # Atomic save + overwrite guard + reload
    key_path = tmp_path / "signing_key.json"
    saved = ctrl.save_key_file(info, priv, key_path, overwrite=False)
    assert Path(saved).is_file()
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(saved).st_mode) == 0o600

    with pytest.raises(FileExistsError):
        ctrl.save_key_file(info, priv, key_path, overwrite=False)

    reloaded_info, reloaded_priv = ctrl.load_key_file(key_path)
    assert reloaded_info.pubkey_xonly == info.pubkey_xonly
    assert reloaded_priv == priv

    # Conflict: pubkey_xonly != taproot_xonly -> immediate failure
    conflict_path = tmp_path / "conflict_key.json"
    conflict_path.write_text(
        json.dumps(
            {
                "key_type": "bip340-untweaked-xonly",
                "pubkey_xonly": info.pubkey_xonly,
                "taproot_xonly": "a" * 64,
                "privkey_hex": priv,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        ctrl.load_key_file(conflict_path)

    # Wrong domain (m/86' Taproot wallet key) -> immediate failure
    m86_path = tmp_path / "m86_key.json"
    m86_path.write_text(
        json.dumps(
            {
                "key_type": "bip340-untweaked-xonly",
                "derivation_path": "m/86'/0'/0'/0/0",
                "pubkey_xonly": info.pubkey_xonly,
                "privkey_hex": priv,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="m/86'"):
        ctrl.load_key_file(m86_path)


def test_fail_closed_chains_expected_pubkey_pinning(tmp_path: Path) -> None:
    ctrl = NotaryController()
    info, priv = ctrl.generate_keypair()
    other_info, _ = ctrl.generate_keypair()

    # 1) Unsigned flight recorder MUST fail when expected_pubkey is pinned (v1.1.3 invariant)
    unsigned_fr = tmp_path / "unsigned_flight.jsonl"
    _append_flight_step(unsigned_fr, "u1", privkey_hex=None)
    res_unsigned_fr = ctrl.audit_flight_recorder(
        unsigned_fr,
        require_signatures=False,
        expected_pubkey=info.pubkey_xonly,
    )
    assert res_unsigned_fr.ok is False

    # Signed flight recorder: OK with right pubkey, FAIL with wrong pubkey
    signed_fr = tmp_path / "signed_flight.jsonl"
    _append_flight_step(signed_fr, "s1", privkey_hex=priv)
    _append_flight_step(signed_fr, "s2", privkey_hex=priv)
    assert ctrl.audit_flight_recorder(
        signed_fr, require_signatures=True, expected_pubkey=info.pubkey_xonly
    ).ok is True
    assert ctrl.audit_flight_recorder(
        signed_fr, require_signatures=True, expected_pubkey=other_info.pubkey_xonly
    ).ok is False

    # 2) Unsigned AuditTrail MUST fail when expected_pubkey is pinned (v1.1.3 invariant)
    unsigned_at = tmp_path / "unsigned_audit.jsonl"
    VeritasAuditTrail.append_onchain_record(
        txid="a" * 64,
        seal_id="blake2b_" + "1" * 64,
        payload_hex="6a25" + "00" * 37,
        identity_signer=None,
        log_path=str(unsigned_at),
    )
    res_unsigned_at = ctrl.audit_trail_chain(
        unsigned_at,
        require_signatures=False,
        expected_pubkey=info.pubkey_xonly,
        strict=True,
    )
    assert res_unsigned_at.ok is False

    # Signed AuditTrail: OK with matching expected_pubkey, FAIL with wrong pubkey
    signed_at = tmp_path / "signed_audit.jsonl"
    priv_bytes = bytes.fromhex(priv)
    VeritasAuditTrail.append_onchain_record(
        txid="b" * 64,
        seal_id="blake2b_" + "2" * 64,
        payload_hex="6a25" + "00" * 37,
        identity_signer=priv_bytes,
        log_path=str(signed_at),
    )
    VeritasAuditTrail.append_onchain_record(
        txid="c" * 64,
        seal_id="blake2b_" + "3" * 64,
        payload_hex="6a25" + "00" * 37,
        identity_signer=priv_bytes,
        log_path=str(signed_at),
    )
    res_signed_ok = ctrl.audit_trail_chain(
        signed_at,
        require_signatures=True,
        expected_pubkey=info.pubkey_xonly,
        strict=True,
    )
    assert res_signed_ok.ok is True
    assert res_signed_ok.count == 2
    assert ctrl.audit_trail_chain(
        signed_at,
        require_signatures=True,
        expected_pubkey=other_info.pubkey_xonly,
        strict=True,
    ).ok is False


def test_legacy_content_sha256_signature_policy_and_warning(tmp_path: Path) -> None:
    from veritas_lite.crypto_core import sign_schnorr

    ctrl = NotaryController()
    info, priv = ctrl.generate_keypair()
    f = tmp_path / "legacy_doc.txt"
    f.write_text("legacy signed payload", encoding="utf-8")
    res = ctrl.seal_target(f, output_dir=tmp_path / "out", privkey_hex=priv, export_receipt=False)

    # Downgrade signature to legacy content_sha256-only signature (no scheme / bundle_digest)
    bundle_p = Path(res.bundle_path)
    doc = json.loads(bundle_p.read_text(encoding="utf-8"))
    legacy_sig = sign_schnorr(
        bytes.fromhex(priv), str(doc["content_sha256"]).encode("utf-8")
    ).hex()
    doc["signatures"] = {"pubkey": info.pubkey_xonly, "schnorr_hex": legacy_sig}
    legacy_p = tmp_path / "legacy.bundle.json"
    legacy_p.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    # Strict default (require_envelope_signature=True) MUST reject legacy signature
    strict_res = ctrl.verify_bundle(
        legacy_p,
        content_path=f,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
    )
    assert strict_res.ok is False

    # Relaxed envelope policy accepts cryptographic sig but surfaces explicit legacy warning
    relaxed_res = ctrl.verify_bundle(
        legacy_p,
        content_path=f,
        require_signature=True,
        require_envelope_signature=False,
        require_canonical_mass=True,
    )
    assert relaxed_res.ok is True
    assert relaxed_res.signature_scheme == "legacy-content-sha256"
    assert any("LEGACY" in w and "content_sha256" in w for w in relaxed_res.warnings)


def test_cooperative_cancellation(tmp_path: Path) -> None:
    ctrl = NotaryController()
    f = tmp_path / "cancel_me.txt"
    f.write_text("data", encoding="utf-8")
    ev = threading.Event()
    ev.set()
    with pytest.raises(OperationCancelledError):
        ctrl.seal_target(f, cancel_event=ev)


# ── 4. RFC 6962 Epoch Batching + 37 B VRT1 OP_RETURN + RFC 3161 ──────────────

def test_epoch_batch_merkle_op_return_and_rfc3161(tmp_path: Path) -> None:
    ctrl = NotaryController()
    _, priv = ctrl.generate_keypair()

    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("alpha", encoding="utf-8")
    f2.write_text("beta", encoding="utf-8")

    b1 = ctrl.seal_target(f1, output_dir=tmp_path / "b1", privkey_hex=priv, export_receipt=False)
    b2 = ctrl.seal_target(f2, output_dir=tmp_path / "b2", privkey_hex=priv, export_receipt=False)

    fr_path = tmp_path / "fr.jsonl"
    _append_flight_step(fr_path, "batch1", privkey_hex=priv)

    batch_out = tmp_path / "epoch_batch.json"
    bres = ctrl.create_epoch_batch(
        chain_path=fr_path,
        bundle_paths=[b1.bundle_path, b2.bundle_path],
        epoch_label="epoch-test-01",
        require_signatures=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
        out_path=batch_out,
        overwrite=False,
    )

    assert bres.verified_ok is True
    assert bres.merkle_spec == "rfc6962-sha256-0x00-0x01"
    assert bres.leaf_count == 3
    assert len(bres.ots_target_digest_sha256) == 64

    # 39-byte scriptPubKey: OP_RETURN (6a) + push37 (25) + 37-byte VRT1 payload ("VRT1" + 0x01 + 32-byte root)
    assert bres.op_return_bytes == 39
    assert len(bres.op_return_hex) == 78
    assert bres.op_return_hex.startswith("6a255652543101")
    assert bres.op_return_hex[14:] == bres.merkle_root_sha256

    # Leaf inclusion check via verify_epoch_batch_file
    saved_batch = json.loads(batch_out.read_text(encoding="utf-8"))
    leaf0 = saved_batch["leaves"][0]["leaf_sha256"]
    v_ok = ctrl.verify_epoch_batch_file(batch_out, expected_leaf_sha256=leaf0)
    assert v_ok.verified_ok is True
    assert v_ok.checked_leaf == leaf0

    v_missing = ctrl.verify_epoch_batch_file(batch_out, expected_leaf_sha256="f" * 64)
    assert v_missing.verified_ok is False

    # Tier 3 RFC 3161 .tsq generation & imprint verification
    tsq_path = tmp_path / "a.tsq"
    tsq_res = ctrl.generate_rfc3161_request(f1, tsq_path, overwrite=False)
    assert tsq_res.ok is True
    assert tsq_path.is_file()
    assert "PKI/X.509" in RFC3161_DISCLAIMER
    assert "TSA" in RFC3161_DISCLAIMER

    # The .tsq itself carries the DER messageImprint for f1, so verify_rfc3161_digest succeeds on f1 and fails on f2
    assert ctrl.verify_rfc3161_token(tsq_path, f1).ok is True
    assert ctrl.verify_rfc3161_token(tsq_path, f2).ok is False


# ── 5. Offscreen Qt Smoke Test ────────────────────────────────────────────────

def test_notary_widget_gui_offscreen_smoke(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qt_compat import QApplication, QLineEdit, QtWidgets
    from notary_widget.widget import NotaryWidget
    from notary_widget.workers import TaskWorker

    app = QApplication.instance() or QApplication([])
    w = NotaryWidget(compact=True)
    try:
        # Compact mode visible, tabs hidden
        assert w.compact_panel.isVisibleTo(w)
        assert not w.tabs.isVisibleTo(w)

        # Toggle to expanded 5-tab mode
        w.set_compact_mode(False)
        assert not w.compact_panel.isVisibleTo(w)
        assert w.tabs.isVisibleTo(w)
        assert w.tabs.count() == 5
        tab_titles = [w.tabs.tabText(i) for i in range(w.tabs.count())]
        assert tab_titles == ["Seal", "Verify", "Batch & Anchor", "Chains", "Keys"]

        # EpistemicMassCard: two independent panels, no QProgressBar, UNVERIFIED notice shown
        from notary_widget.controller import (
            EpistemicMassView,
            IrreversibilityView,
            VerifiabilityView,
        )

        card = w.verify_mass_card
        assert card.findChildren(QtWidgets.QProgressBar) == []
        assert "NIE mierzy prawdy" in card.lbl_irrev_disclaimer.text()
        card.set_epistemic_mass(
            EpistemicMassView(
                irreversibility=IrreversibilityView(
                    score=0.0,
                    confirmations_btc=0,
                    fee_sats=0,
                    fidelity_bond_sats=0,
                    params_version="irreversibility_params_v1",
                ),
                    verifiability=VerifiabilityView(
                        state="UNVERIFIED",
                        mechanism="none",
                        evidence_ref="none",
                        verified_signers=(),
                        notice="UNVERIFIED CONTENT: PoW anchor proves commitment irreversibility only, not semantic truth.",
                    ),
            )
        )
        assert card.banner_unverified.isVisibleTo(card)
        assert "UNVERIFIED" in card.badge_state.text()

        # Route bundle -> Verify tab, jsonl -> Chains tab
        b_file = tmp_path / "x.bundle.json"
        b_file.write_text("{}", encoding="utf-8")
        j_file = tmp_path / "chain.jsonl"
        j_file.write_text("", encoding="utf-8")
        w.route_path(str(b_file))
        assert w.tabs.currentIndex() == w.TAB_VERIFY
        w.route_path(str(j_file))
        assert w.tabs.currentIndex() == w.TAB_CHAINS

        # Keys tab: generate key, privkey is masked by default
        w._action_generate_key()
        assert len(w.edit_key_pub.text()) == 64
        assert w.edit_key_type.text() == "bip340-untweaked-xonly"
        assert w.edit_key_priv.echoMode() == QLineEdit.Password

        # Policy toggles include v1.2.2 PQC anti-downgrade opt-in
        assert w.chk_req_pqc.isChecked() is False

        # Seal hybrid PQC toggle, Chains 4 types (Flight Recorder / Audit Trail / Stream / Equivocation), masked PQC key
        assert w.chk_seal_hybrid_pqc.isChecked() is False
        assert w.combo_chain_type.count() == 4
        assert w.chk_chain_req_eos.isChecked() is True
        assert w.chk_chain_req_pqc.isChecked() is False
        assert w.edit_pqc_priv.echoMode() == QLineEdit.Password

        stream_file = tmp_path / "telemetry.stream.json"
        stream_file.write_text("{}", encoding="utf-8")
        w.route_path(str(stream_file))
        assert w.tabs.currentIndex() == w.TAB_CHAINS

        if w.controller.pqc_backend_name() is not None:
            w._action_generate_pqc_key()
            assert len(w.edit_pqc_pub.text()) == 64
            assert len(w.edit_pqc_priv.text()) == 128
            assert w.edit_pqc_priv.echoMode() == QLineEdit.Password

        # Background TaskWorker smoke test (off UI thread)
        received = []
        worker = TaskWorker(lambda cancel_event=None: {"ok": True}, pass_cancel_event=True)
        worker.succeeded.connect(received.append)
        worker.start()
        deadline = time.monotonic() + 5.0
        while worker.isRunning() and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        app.processEvents()
        assert received == [{"ok": True}]
    finally:
        w.close()
        w.deleteLater()
        app.processEvents()


# ── 6. veritas-lite 1.2.2 Hybrid PQC v2 & Anti-Downgrade ─────────────────────

def test_v122_pqc_hybrid_v2_seal_and_require_pqc_anti_downgrade(tmp_path: Path) -> None:
    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()

    doc_text = "Deterministic evidence for v1.2.2 PQC compatibility\n"
    doc_file = tmp_path / "artifact.txt"
    doc_file.write_bytes(doc_text.encode("utf-8"))

    # 1) v1 bundle passes normal verification, MUST fail closed when require_pqc=True
    v1_out = tmp_path / "v1_out"
    v1_seal = ctrl.seal_target(
        doc_file,
        output_dir=v1_out,
        ai_claim="v1 baseline",
        privkey_hex=priv_hex,
    )
    assert v1_seal.signature_scheme == "veritas/bundle-sig/v1"
    assert v1_seal.pqc_pubkey is None

    v1_ok = ctrl.verify_bundle(v1_seal.bundle_path, content_path=doc_file, require_pqc=False, run_check_v1=False)
    assert v1_ok.ok is True

    v1_downgrade = ctrl.verify_bundle(
        v1_seal.bundle_path,
        content_path=doc_file,
        require_pqc=True,
        run_check_v1=False,
    )
    assert v1_downgrade.ok is False
    assert any("PQC_REQUIRED_DOWNGRADE_REJECTED" in e for e in v1_downgrade.errors)

    # Self-contained CHECK-V1 v1 document MUST also fail closed with PQC_REQUIRED_DOWNGRADE_REJECTED
    v1_check_path = tmp_path / "v1_check.bundle.json"
    v1_doc = json.loads(Path(v1_seal.bundle_path).read_text(encoding="utf-8"))
    v1_doc["profile"] = "CHECK-V1"
    v1_doc["content_utf8"] = doc_text
    v1_check_path.write_text(json.dumps(v1_doc), encoding="utf-8")
    v1_check_downgrade = ctrl.verify_bundle(
        v1_check_path,
        content_path=doc_file,
        require_pqc=True,
        run_check_v1=True,
    )
    assert v1_check_downgrade.ok is False
    assert v1_check_downgrade.check_v1_ok is False
    assert v1_check_downgrade.check_v1_reason == "PQC_REQUIRED_DOWNGRADE_REJECTED"

    # 2) Hybrid v2 seal + verify + tamper fail-closed when optional PQC backend is installed
    backend_name = ctrl.pqc_backend_name()
    if backend_name is None:
        pytest.skip("Optional PQC backend not installed")

    pqc_pub_hex, pqc_priv_hex = ctrl.generate_pqc_keypair()
    assert len(pqc_pub_hex) == 64
    assert len(pqc_priv_hex) == 128

    v2_out = tmp_path / "v2_out"
    v2_seal = ctrl.seal_target(
        doc_file,
        output_dir=v2_out,
        ai_claim="v2 hybrid BIP-340 + SLH-DSA-SHA2-128s",
        privkey_hex=priv_hex,
        pqc_privkey_hex=pqc_priv_hex,
    )
    assert v2_seal.signature_scheme == "veritas/bundle-sig/v2"
    assert v2_seal.signer_pubkey == key_info.pubkey_xonly
    assert v2_seal.pqc_pubkey == pqc_pub_hex

    v2_ok = ctrl.verify_bundle(
        v2_seal.bundle_path,
        content_path=doc_file,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
        require_pqc=True,
        run_check_v1=False,
    )
    assert v2_ok.ok is True
    assert v2_ok.signature_scheme == "veritas/bundle-sig/v2"
    assert v2_ok.pqc_pubkey == pqc_pub_hex

    # Self-contained CHECK-V1 v2 document passes both verify_bundle_dict and CHECK-V1 with require_pqc=True
    v2_check_path = tmp_path / "v2_check.bundle.json"
    v2_doc = json.loads(Path(v2_seal.bundle_path).read_text(encoding="utf-8"))
    v2_doc["profile"] = "CHECK-V1"
    v2_doc["content_utf8"] = doc_text
    v2_check_path.write_text(json.dumps(v2_doc), encoding="utf-8")
    v2_check_ok = ctrl.verify_bundle(
        v2_check_path,
        content_path=doc_file,
        require_pqc=True,
        run_check_v1=True,
    )
    assert v2_check_ok.ok is True
    assert v2_check_ok.check_v1_ok is True

    # 3) Tampering ai_claim invalidates both BIP-340 and SLH-DSA v2 envelope fail-closed
    tampered_path = tmp_path / "tampered_v2.bundle.json"
    tampered_doc = json.loads(Path(v2_seal.bundle_path).read_text(encoding="utf-8"))
    tampered_doc["ai_claim"] = "tampered after hybrid sealing"
    tampered_path.write_text(json.dumps(tampered_doc), encoding="utf-8")
    v2_tampered = ctrl.verify_bundle(
        tampered_path,
        content_path=doc_file,
        require_pqc=True,
        run_check_v1=False,
    )
    assert v2_tampered.ok is False


def test_pqc_key_file_save_load_and_fail_closed_validation(tmp_path: Path) -> None:
    from notary_widget.controller import PqcKeyInfo

    ctrl = NotaryController()
    if ctrl.pqc_backend_name() is None:
        pytest.skip("Optional PQC backend not installed")

    pqc_pub_hex, pqc_priv_hex = ctrl.generate_pqc_keypair()
    info = PqcKeyInfo(pqc_pubkey=pqc_pub_hex, backend_name=ctrl.pqc_backend_name())
    out_file = tmp_path / "curator_pqc.json"

    saved = ctrl.save_pqc_key_file(info, pqc_priv_hex, str(out_file), overwrite=False)
    assert Path(saved).is_file()
    if os.name == "posix":
        assert stat.S_IMODE(Path(saved).stat().st_mode) == 0o600

    with pytest.raises(FileExistsError):
        ctrl.save_pqc_key_file(info, pqc_priv_hex, str(out_file), overwrite=False)

    loaded_info, loaded_priv = ctrl.load_pqc_key_file(saved)
    assert loaded_info.pqc_pubkey == pqc_pub_hex
    assert loaded_info.algorithm == "SLH-DSA-SHA2-128s"
    assert loaded_priv == pqc_priv_hex

    # Tampered pqc_pubkey mismatch must fail closed
    tampered = json.loads(Path(saved).read_text(encoding="utf-8"))
    tampered["pqc_pubkey"] = ("0" if pqc_pub_hex[0] != "0" else "1") + pqc_pub_hex[1:]
    tampered_path = tmp_path / "bad_pub.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError):
        ctrl.load_pqc_key_file(str(tampered_path))

    # Unsupported algorithm must fail closed
    bad_alg = json.loads(Path(saved).read_text(encoding="utf-8"))
    bad_alg["pqc_alg"] = "SLH-DSA-FAKE"
    bad_alg_path = tmp_path / "bad_alg.json"
    bad_alg_path.write_text(json.dumps(bad_alg), encoding="utf-8")
    with pytest.raises(ValueError):
        ctrl.load_pqc_key_file(str(bad_alg_path))


def test_audit_stream_file_v1_eos_truncation_and_v2_pqc(tmp_path: Path) -> None:
    from veritas_lite.stream import VeritasStream

    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()
    priv_bytes = bytes.fromhex(priv_hex)

    # 1) Open v1 stream: passes allow-open (require_eos=False), fails require_eos=True & require_pqc=True
    w_v1 = VeritasStream("desktop-stream-01", privkey=priv_bytes, checkpoint_interval=2)
    w_v1.append(b"chunk-0")
    w_v1.append(b"chunk-1")

    open_path = tmp_path / "open.stream.json"
    open_path.write_text(json.dumps(w_v1.to_dict()), encoding="utf-8")

    res_open_ok = ctrl.audit_stream_file(
        str(open_path),
        require_eos=False,
        require_pqc=False,
        expected_pubkey=key_info.pubkey_xonly,
    )
    assert res_open_ok.ok is True
    assert res_open_ok.count == 2

    res_trunc = ctrl.audit_stream_file(str(open_path), require_eos=True)
    assert res_trunc.ok is False
    assert "TRUNCATED_STREAM" in res_trunc.message

    res_downgrade = ctrl.audit_stream_file(str(open_path), require_eos=False, require_pqc=True)
    assert res_downgrade.ok is False
    assert "PQC_REQUIRED_DOWNGRADE_REJECTED" in res_downgrade.message

    # Close v1 stream with terminal EOS checkpoint -> passes require_eos=True
    w_v1.append(b"chunk-2")
    w_v1.close()
    closed_path = tmp_path / "closed.stream.json"
    closed_path.write_text(json.dumps(w_v1.to_dict()), encoding="utf-8")
    res_closed_ok = ctrl.audit_stream_file(
        str(closed_path),
        require_eos=True,
        expected_pubkey=key_info.pubkey_xonly,
    )
    assert res_closed_ok.ok is True
    assert res_closed_ok.count == 3
    assert any("EOS" in str(r.get("verifiability")) for r in res_closed_ok.preview_rows)

    # 2) Hybrid v2 PQC stream when optional PQC backend is installed
    if ctrl.pqc_backend_name() is None:
        pytest.skip("Optional PQC backend not installed")

    pqc_pub_hex, pqc_priv_hex = ctrl.generate_pqc_keypair()
    w_v2 = VeritasStream(
        "desktop-stream-v2",
        privkey=priv_bytes,
        pqc_privkey=bytes.fromhex(pqc_priv_hex),
        checkpoint_interval=2,
    )
    w_v2.append(b"pqc-chunk-0")
    w_v2.append(b"pqc-chunk-1")
    w_v2.close()

    v2_path = tmp_path / "hybrid.stream.json"
    v2_path.write_text(json.dumps(w_v2.to_dict()), encoding="utf-8")
    res_v2_ok = ctrl.audit_stream_file(
        str(v2_path),
        require_eos=True,
        require_pqc=True,
        expected_pubkey=key_info.pubkey_xonly,
        expected_pqc_pubkey=pqc_pub_hex,
    )
    assert res_v2_ok.ok is True
    assert res_v2_ok.count == 2


def test_verify_equivocation_proof_file_inconsistent_history_and_anti_framing(tmp_path: Path) -> None:
    from veritas_lite.stream import VeritasStream, detect_equivocation

    ctrl = NotaryController()
    _key_info, priv_hex = ctrl.generate_keypair()
    priv_bytes = bytes.fromhex(priv_hex)

    # Forking curator commits two conflicting histories at seq=1 vs seq=3
    branch_a = VeritasStream("forked-curator", privkey=priv_bytes, checkpoint_interval=10)
    branch_a.append(b"shared-0")
    branch_a.append(b"honest-1")
    cp_a = branch_a.checkpoint(is_eos=False)

    branch_b = VeritasStream("forked-curator", privkey=priv_bytes, checkpoint_interval=10)
    branch_b.append(b"shared-0")
    branch_b.append(b"rewritten-1")
    branch_b.append(b"branch-b-2")
    branch_b.append(b"branch-b-3")
    cp_b = branch_b.checkpoint(is_eos=True)

    proof = detect_equivocation(cp_a, cp_b, stream_b=branch_b.to_dict())
    assert proof is not None
    assert proof["violation"] == "EQUIVOCATION_INCONSISTENT_HISTORY"

    proof_path = tmp_path / "fork.equivocation.json"
    proof_path.write_text(json.dumps(proof), encoding="utf-8")
    res_ok = ctrl.verify_equivocation_proof_file(str(proof_path))
    assert res_ok.ok is True
    assert "EQUIVOCATION_INCONSISTENT_HISTORY" in res_ok.message

    # Anti-framing guard: corrupting actual_prefix_root MUST fail closed
    tampered = dict(proof)
    tampered["actual_prefix_root"] = ("f" if proof["actual_prefix_root"][0] != "f" else "0") + proof["actual_prefix_root"][1:]
    tampered_path = tmp_path / "tampered.equivocation.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    res_fail = ctrl.verify_equivocation_proof_file(str(tampered_path))
    assert res_fail.ok is False
