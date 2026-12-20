# -*- coding: utf-8 -*-
"""OP_RETURN standard 83 B (Python + Rust) oraz parytet Rust ↔ Python (seal_id, masy, BIP-340)."""
import hashlib
import math
import time

import pytest

from veritas_engine import (
    OPRETURN_MAX_SCRIPT_BYTES,
    build_op_return_script,
    compute_temporal_mass,
    generate_deterministic_seal_id,
)

try:
    import veritas_core as _vc
except ImportError:
    _vc = None

needs_rust = pytest.mark.skipif(_vc is None, reason="veritas_core (Rust) nie jest skompilowany")


def _builders():
    import sign_and_broadcast
    out = [("veritas_engine", build_op_return_script), ("sign_and_broadcast", sign_and_broadcast.build_op_return_script)]
    if _vc is not None:
        out.append(("rust", lambda b: bytes(_vc.build_op_return_script(b))))
    return out


@pytest.mark.parametrize("length,prefix", [
    (1, bytes([0x6a, 1])),
    (75, bytes([0x6a, 75])),
    (76, bytes([0x6a, 0x4c, 76])),
    (80, bytes([0x6a, 0x4c, 80])),
])
def test_opreturn_valid_lengths_all_builders(length, prefix):
    payload = bytes(range(length))
    for name, build in _builders():
        script = build(payload)
        assert script == prefix + payload, name
        assert len(script) <= OPRETURN_MAX_SCRIPT_BYTES, name


def test_opreturn_empty_payload_rejected_all_builders(monkeypatch):
    import veritas_engine as _ve
    from timestamp_engine import generate_opreturn_psbt

    for name, build in _builders():
        with pytest.raises(ValueError, match="empty"):
            build(b"")

    # Force pure-Python veritas-lite fallback (exact GitHub Actions CI path without veritas_core.pyd)
    monkeypatch.setattr(_ve, "_veritas_core_rs", None)
    with pytest.raises(ValueError, match="empty"):
        _ve.build_op_return_script(b"")

    with pytest.raises(ValueError):
        generate_opreturn_psbt("")


def test_opreturn_80_bytes_is_exactly_83_byte_script():
    assert OPRETURN_MAX_SCRIPT_BYTES == 83
    for name, build in _builders():
        assert len(build(b"\xab" * 80)) == 83, name


def test_opreturn_81_bytes_rejected_no_truncation():
    for name, build in _builders():
        with pytest.raises(ValueError, match="too large"):
            build(b"\xab" * 81)


def test_opreturn_rejects_str_payload():
    with pytest.raises(TypeError):
        build_op_return_script("not-bytes")


def test_generate_opreturn_psbt_respects_83b_limit():
    from timestamp_engine import generate_opreturn_psbt
    with pytest.raises(ValueError):
        generate_opreturn_psbt("x" * 81)
    res = generate_opreturn_psbt("x" * 80)
    assert res["psbt_b64"]


@needs_rust
def test_rust_seal_id_matches_python():
    args = (850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3")
    assert _vc.generate_deterministic_seal_id(*args) == generate_deterministic_seal_id(*args)


@needs_rust
@pytest.mark.parametrize("days", [0.0, 0.5, 10.0, 365.0, 6000.0])
def test_rust_temporal_mass_matches_python(days):
    now = time.time()
    assert _vc.calculate_temporal_mass(days, None) == pytest.approx(
        compute_temporal_mass(now - days * 86400.0, now), abs=1e-9
    )


@needs_rust
@pytest.mark.parametrize("sats,age", [(0, 0), (-5, 10), (100_000_000, 0), (21_000, 144), (5_000_000, 52_560)])
def test_rust_voice_power_matches_python_fallback(sats, age):
    expected = math.log2(1.0 + max(0, sats)) * (1.0 + max(0, age) / 144.0)
    assert _vc.calculate_voice_power(sats, age) == pytest.approx(expected, rel=1e-12)


BIP340_VECTOR_1 = dict(
    sk="B7E151628AED2A6ABF7158809CF4F3C762E7160F38B4DA56A784D9045190CFEF",
    pk="DFF1D77F2A671C5F36183726DB2341BE58FEAE1DA2DECED843240F7B502BA659",
    msg="243F6A8885A308D313198A2E03707344A4093822299F31D0082EFA98EC4E6C89",
    sig="6896BD60EEAE296DB48A229FF71DFE071BDE413E6D43F917DC8DCF8C78DE33418906D11AC976ABCCB20B091292BFF4EA897EFCB639EA871CFA95F6DE339E4B0A",
)


@needs_rust
def test_rust_verifies_official_bip340_vector():
    v = BIP340_VECTOR_1
    assert _vc.py_verify_schnorr(bytes.fromhex(v["pk"]), bytes.fromhex(v["msg"]), bytes.fromhex(v["sig"]))


@needs_rust
def test_schnorr_cross_check_rust_and_embit():
    from embit import ec
    priv = ec.PrivateKey(bytes.fromhex(BIP340_VECTOR_1["sk"]))
    pub = priv.get_public_key()
    digest = hashlib.sha256(b"Veritas cross-check").digest()

    rust_sig = bytes(_vc.py_sign_schnorr(priv.secret, digest))
    assert pub.schnorr_verify(ec.SchnorrSig.parse(rust_sig), digest)

    embit_sig = priv.schnorr_sign(digest).serialize()
    assert _vc.py_verify_schnorr(pub.xonly(), digest, embit_sig)


def test_signature_utils_roundtrip_verifies_in_pure_embit():
    from embit import ec
    from signature_utils import sign_schnorr
    priv = ec.PrivateKey(bytes.fromhex(BIP340_VECTOR_1["sk"]))
    msg = b"Veritas signature_utils interop"
    sig = sign_schnorr(priv, msg)
    digest = hashlib.sha256(msg).digest()
    assert priv.get_public_key().schnorr_verify(ec.SchnorrSig.parse(sig), digest)
