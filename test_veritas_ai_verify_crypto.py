# -*- coding: utf-8 -*-
"""P1-3: veritas_ai_verify sprawdza content_blake2b, seal_id i podpisy Schnorr (fail-closed)."""
import hashlib
import json

import pytest
from embit import ec

from signature_utils import sign_schnorr
from veritas_ai_bundle import build_ai_bundle
from veritas_ai_verify import main as verify_main, verify_bundle_dict

PRIV = bytes.fromhex("B7E151628AED2A6ABF7158809CF4F3C762E7160F38B4DA56A784D9045190CFEF")


@pytest.fixture
def content(tmp_path):
    p = tmp_path / "doc.txt"
    p.write_bytes(b"Veritas notarized content\n")
    return p


def _signed_bundle(content_path, seal_id=None):
    data = content_path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    sig = sign_schnorr(ec.PrivateKey(PRIV), sha.encode("utf-8")).hex()
    xonly = ec.PrivateKey(PRIV).get_public_key().xonly().hex()
    return build_ai_bundle(
        content_path=str(content_path),
        identity={"name": "t", "taproot_xonly": xonly},
        seal={"seal_id": seal_id or f"VERITAS-{sha[:8].upper()}-1760000000",
              "height_a": 0, "height_b": 0, "hash_a": "", "hash_b": ""},
        signatures={"schnorr_hex": sig},
    )


def test_valid_signed_bundle_passes(content):
    errs, notes = verify_bundle_dict(_signed_bundle(content), str(content), require_signature=True)
    assert errs == []
    assert any("Schnorr OK" in n for n in notes)


def test_forged_signature_fails(content):
    b = _signed_bundle(content)
    sig = bytearray(bytes.fromhex(b["signatures"]["schnorr_hex"]))
    sig[5] ^= 1
    b["signatures"]["schnorr_hex"] = sig.hex()
    errs, _ = verify_bundle_dict(b, str(content))
    assert any("NIEPOPRAWNY" in e for e in errs)


def test_random_signature_string_fails(content):
    b = _signed_bundle(content)
    b["signatures"]["schnorr_hex"] = "zz-not-hex"
    errs, _ = verify_bundle_dict(b, str(content))
    assert any("signatures[0]" in e for e in errs)


def test_signature_without_pubkey_fails_closed(content):
    b = _signed_bundle(content)
    b["identity"]["taproot_xonly"] = ""
    errs, _ = verify_bundle_dict(b, str(content))
    assert any("brak klucza" in e for e in errs)


def test_tampered_blake2b_fails(content):
    b = _signed_bundle(content)
    b["content_blake2b"] = "00" * 32
    errs, _ = verify_bundle_dict(b, str(content))
    assert any("Blake2b mismatch" in e for e in errs)


def test_tampered_notary_seal_id_fails(content):
    b = _signed_bundle(content, seal_id="VERITAS-DEADBEEF-1760000000")
    errs, _ = verify_bundle_dict(b, str(content))
    assert any("seal_id mismatch" in e for e in errs)


def test_deterministic_seal_id_recomputed(content):
    from veritas_engine import generate_deterministic_seal_id
    b = _signed_bundle(content)
    good = generate_deterministic_seal_id(850000, "ab" * 32, "glyph", "L3")
    b["seal"] = {"seal_id": good, "height_a": 850000, "hash_a": "ab" * 32, "height_b": 0,
                 "hash_b": "", "glyph": "glyph", "epistemic_tag": "L3"}
    assert verify_bundle_dict(b, str(content))[0] == []
    b["seal"]["seal_id"] = "0x" + "0" * 16
    assert any("seal_id mismatch" in e for e in verify_bundle_dict(b, str(content))[0])


def test_require_signature_flag(content, tmp_path):
    b = build_ai_bundle(content_path=str(content), seal={"seal_id": "local-smoke"})
    path = tmp_path / "b.json"
    path.write_text(json.dumps(b), encoding="utf-8")
    assert verify_main([str(path), "--content", str(content)]) == 0
    assert verify_main([str(path), "--content", str(content), "--require-signature"]) == 1
