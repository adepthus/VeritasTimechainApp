#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_audit_v2_blake2b_full_id.py
================================
Regresja: L3 Seal ID to PEŁNY Blake2b-256 (64 hex), nie ucięty 16-hex.
Odcisk OP_RETURN (16 hex) jest fingerprintem, nie pieczęcią.
"""
import hashlib
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from veritas_engine import (
    SEAL_ID_BLAKE2B_PREFIX,
    SEAL_ID_BLAKE2B_HEX_LENGTH,
    SEAL_ID_BLAKE2B_FULL_LENGTH,
    SEAL_ID_HEX_LENGTH,
    generate_blake2b_seal_id,
    generate_dual_blake2b_seal_id,
    generate_deterministic_seal_id,
    is_blake2b_seal_id,
    is_full_blake2b_seal_id,
    seal_id_fingerprint_hex,
    format_seal_id_display,
    build_veritas_anchor_payload,
)


def test_full_length_is_72():
    seal = generate_blake2b_seal_id(800000, "ab" * 32, "Q", "L3")
    assert seal.startswith(SEAL_ID_BLAKE2B_PREFIX)
    assert len(seal) == SEAL_ID_BLAKE2B_FULL_LENGTH == 72
    assert len(seal) == 8 + SEAL_ID_BLAKE2B_HEX_LENGTH


def test_digest_equals_stdlib_blake2b256():
    h, hx, g, t = 964058, "00" * 32, "glyph", "L3"
    seal = generate_blake2b_seal_id(h, hx, g, t)
    raw = f"{h}:{hx}:{g}:{t}".encode("utf-8")
    expected = hashlib.blake2b(raw, digest_size=32).hexdigest()
    assert seal == SEAL_ID_BLAKE2B_PREFIX + expected
    assert len(expected) == 64


def test_dual_full_length_and_differs_from_single():
    a = generate_blake2b_seal_id(800000, "aa" * 32, "Q", "L3")
    d = generate_dual_blake2b_seal_id(800000, "aa" * 32, 500000, "bb" * 32, "Q", "L3")
    assert is_full_blake2b_seal_id(d)
    assert len(d) == 72
    assert a != d


def test_deterministic():
    s1 = generate_dual_blake2b_seal_id(1, "aa" * 32, 2, "bb" * 32, "g", "t")
    s2 = generate_dual_blake2b_seal_id(1, "aa" * 32, 2, "bb" * 32, "g", "t")
    s3 = generate_dual_blake2b_seal_id(1, "aa" * 32, 3, "bb" * 32, "g", "t")
    assert s1 == s2
    assert s1 != s3


def test_legacy_sha256_untouched():
    old = generate_deterministic_seal_id(800000, "ab" * 32, "test", "tag")
    assert old.startswith("0x")
    assert len(old) == 18
    assert not is_blake2b_seal_id(old)


def test_legacy_truncated_blake2b_still_recognized():
    truncated = SEAL_ID_BLAKE2B_PREFIX + "ab" * 8
    assert is_blake2b_seal_id(truncated)
    assert not is_full_blake2b_seal_id(truncated)


def test_fingerprint_is_first_16_not_the_id():
    seal = generate_blake2b_seal_id(42, "cd" * 32, "g", "t")
    fp = seal_id_fingerprint_hex(seal)
    assert len(fp) == SEAL_ID_HEX_LENGTH == 16
    assert fp == seal[len(SEAL_ID_BLAKE2B_PREFIX):][:16]
    assert fp not in ("", seal)
    assert not fp.startswith("blake2b_")


def test_fingerprint_strips_legacy_0x():
    assert seal_id_fingerprint_hex("0xDEADBEEFCAFEF00D") == "deadbeefcafef00d"


def test_opreturn_uses_fingerprint_not_full_ascii_id():
    seal = generate_blake2b_seal_id(800000, "ab" * 32, "Q", "L3")
    file_hash = "ab" * 32
    result = build_veritas_anchor_payload("VERITAS:", seal, file_hash, glyph="Q")
    assert result["ok"] is True
    payload = result["payload"]
    assert SEAL_ID_BLAKE2B_PREFIX not in payload
    assert seal_id_fingerprint_hex(seal) in payload
    assert len(payload.encode("utf-8")) <= 80


def test_hud_compact_does_not_look_complete():
    seal = generate_blake2b_seal_id(1, "aa" * 32)
    compact = format_seal_id_display(seal, compact=True)
    assert compact.startswith(SEAL_ID_BLAKE2B_PREFIX)
    assert "..." in compact
    assert compact != seal
    assert format_seal_id_display(seal, compact=False) == seal
    assert format_seal_id_display("", compact=True) == "—"
