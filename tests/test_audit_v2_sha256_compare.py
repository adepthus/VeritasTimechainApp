#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_audit_v2_sha256_compare.py
================================
Pełny SHA-256 (64 hex) z identycznego preimage co kanoniczny Blake2b-256.
Nie zastępuje Blake2b. Nie jest ucięty do 16 hex.
"""
import hashlib
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from veritas_engine import (
    SEAL_ID_SHA256_PREFIX,
    SEAL_ID_SHA256_FULL_LENGTH,
    SEAL_ID_BLAKE2B_PREFIX,
    generate_sha256_seal_id,
    generate_dual_sha256_seal_id,
    generate_blake2b_seal_id,
    generate_deterministic_seal_id,
    compare_seal_algorithms,
    is_full_sha256_seal_id,
    is_sha256_seal_id,
    format_seal_id_display,
    _seal_preimage,
    _sha256_hex,
)


def test_full_sha256_length():
    seal = generate_sha256_seal_id(800000, "ab" * 32, "Q", "L3")
    assert seal.startswith(SEAL_ID_SHA256_PREFIX)
    assert len(seal) == SEAL_ID_SHA256_FULL_LENGTH == 71
    assert is_full_sha256_seal_id(seal)


def test_sha256_matches_stdlib():
    h, hx, g, t = 964058, "00" * 32, "glyph", "L3"
    seal = generate_sha256_seal_id(h, hx, g, t)
    expected = hashlib.sha256(_seal_preimage(h, hx, g, t)).hexdigest()
    assert seal == SEAL_ID_SHA256_PREFIX + expected
    assert len(expected) == 64
    assert _sha256_hex(_seal_preimage(h, hx, g, t)) == expected


def test_same_preimage_different_digest():
    cmp = compare_seal_algorithms(800000, "ab" * 32, "glyph", "L3")
    assert cmp["digests_differ"] is True
    assert cmp["blake2b"].startswith(SEAL_ID_BLAKE2B_PREFIX)
    assert cmp["sha256"].startswith(SEAL_ID_SHA256_PREFIX)
    assert cmp["blake2b_hex"] != cmp["sha256_hex"]
    assert cmp["canonical"] == "blake2b"
    assert cmp["bits"] == 256


def test_legacy_0x_is_prefix_of_full_sha256():
    """Ucięty legacy 0x+16 == pierwsze 16 hex pełnego SHA-256 tego samego preimage."""
    args = (800000, "ab" * 32, "test", "tag")
    legacy = generate_deterministic_seal_id(*args)
    full = generate_sha256_seal_id(*args)
    assert legacy == "0x" + full[len(SEAL_ID_SHA256_PREFIX):][:16]


def test_dual_sha256_differs_from_single():
    single = generate_sha256_seal_id(800000, "aa" * 32, "Q", "L3")
    dual = generate_dual_sha256_seal_id(800000, "aa" * 32, 500000, "bb" * 32, "Q", "L3")
    assert is_full_sha256_seal_id(dual)
    assert single != dual
    cmp = compare_seal_algorithms(800000, "aa" * 32, "Q", "L3", h_b=500000, hash_b="bb" * 32)
    assert cmp["dual_chain"] is True
    assert cmp["sha256"] == dual
    assert cmp["digests_differ"] is True


def test_not_confused_with_blake2b():
    sha = generate_sha256_seal_id(1, "aa" * 32)
    blake = generate_blake2b_seal_id(1, "aa" * 32)
    assert is_sha256_seal_id(sha)
    assert not is_sha256_seal_id(blake)
    assert not is_sha256_seal_id("0x" + "ab" * 8)


def test_hud_compact_sha256():
    seal = generate_sha256_seal_id(1, "aa" * 32)
    compact = format_seal_id_display(seal, compact=True)
    assert compact.startswith(SEAL_ID_SHA256_PREFIX)
    assert "..." in compact
    assert compact != seal
