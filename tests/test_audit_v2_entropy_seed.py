#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ceremonie seeda: BIP-39, HKDF-SHA512 mix, wipe, multi-sig xpub z mnemonika."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from entropy_engine import (
    VeritasEntropyHarvester,
    wipe_buffer,
    wipe_secret_attr,
    hkdf_sha512,
    HKDF_INFO_PRIMARY,
    HKDF_INFO_RECOVERY,
)
from bip39_engine import (
    entropy_to_mnemonic,
    validate_mnemonic,
    derive_seed_from_mnemonic,
    get_word_suggestions,
    ENTROPY_BYTES_TO_WORDS,
)


def test_bip39_lengths():
    for n, words in ENTROPY_BYTES_TO_WORDS.items():
        m = entropy_to_mnemonic(b"\x11" * n)
        assert validate_mnemonic(m)
        assert len(m.split()) == words


def test_invalid_mnemonic_rejected():
    assert not validate_mnemonic("abandon " * 12)
    assert not validate_mnemonic("")
    assert not validate_mnemonic("notaword " * 12)


def test_hkdf_domain_separation():
    ikm = b"a" * 64
    salt = b"b" * 16
    a = hkdf_sha512(ikm, 16, salt=salt, info=HKDF_INFO_PRIMARY)
    b = hkdf_sha512(ikm, 16, salt=salt, info=HKDF_INFO_RECOVERY)
    assert a != b
    assert len(a) == 16
    m1 = entropy_to_mnemonic(a)
    m2 = entropy_to_mnemonic(b)
    assert m1 != m2
    assert validate_mnemonic(m1) and validate_mnemonic(m2)


def test_harvester_mixes_csprng_not_user_only():
    h = VeritasEntropyHarvester()
    for i in range(80):
        h.add_mouse_movement(i, i * 3)
    for i in range(20):
        h.add_keystroke(65 + (i % 26), "a")
    r1 = h.finalize_entropy(16, info=HKDF_INFO_PRIMARY)
    assert len(r1) == 16
    # ten sam user-pool, inny CSPRNG → inny klucz
    r1b = h.finalize_entropy(16, info=HKDF_INFO_PRIMARY)
    assert r1 != r1b
    rec = h.finalize_entropy(16, info=HKDF_INFO_RECOVERY)
    assert rec != r1
    assert entropy_to_mnemonic(r1) != entropy_to_mnemonic(rec)


def test_csprng_only_empty_pool():
    h = VeritasEntropyHarvester()
    out = h.finalize_entropy(16)
    assert len(out) == 16
    assert validate_mnemonic(entropy_to_mnemonic(out))


def test_wipe_buffer_zeros():
    buf = bytearray(b"SECRET_SEED_MATERIAL!!")
    wipe_buffer(buf)
    assert buf == bytearray(len(buf))


def test_harvester_wipe_clears_pool():
    h = VeritasEntropyHarvester()
    h.add_mouse_movement(1, 2)
    h.add_keystroke(65, "a")
    assert len(h._raw_pool) > 0
    h.wipe()
    assert len(h._raw_pool) == 0
    assert h.mouse_event_count == 0


def test_wipe_secret_attr():
    class O:
        mnemonic = "abandon ability able about above absent absorb abstract absurd abuse access accident"
        seed = b"\x01" * 64
    o = O()
    wipe_secret_attr(o, "mnemonic")
    wipe_secret_attr(o, "seed")
    assert o.mnemonic == ""
    assert o.seed == b""


def test_word_suggestions():
    s = get_word_suggestions("ab", 5)
    assert s
    assert all(w.startswith("ab") for w in s)


def test_derive_seed_rejects_bad():
    try:
        derive_seed_from_mnemonic("hello world")
        assert False
    except ValueError:
        pass


def test_participant_from_mnemonic_xpub():
    from multisig_engine import participant_from_mnemonic, VeritasMultiSigIdentity
    m = entropy_to_mnemonic(b"\x42" * 16)
    p = participant_from_mnemonic("Local", m)
    assert p.xpub.startswith("xpub")
    assert len(p.fingerprint) == 8
    p2 = participant_from_mnemonic("Rec", entropy_to_mnemonic(b"\x43" * 16))
    ms = VeritasMultiSigIdentity("t", [p, p2], threshold=2)
    addr = ms.calculate_multisig_address(0)
    assert addr.startswith("bc1q")
    assert "type" in ms.to_dict()
    assert not all(c in "0123456789abcdef" for c in addr[4:])


def test_identity_drop_seed_material():
    from identity_engine import VeritasSovereignIdentity
    m = entropy_to_mnemonic(b"\x99" * 16)
    ident = VeritasSovereignIdentity("t", m)
    assert ident.mnemonic
    npub = ident.nostr.npub
    ident.drop_seed_material()
    assert ident.mnemonic in ("", None)
    assert ident.seed in (b"", None)
    assert ident.nostr.npub == npub


def test_finalize_rejects_wrong_length():
    h = VeritasEntropyHarvester()
    try:
        h.finalize_entropy(15)
        assert False
    except ValueError:
        pass
