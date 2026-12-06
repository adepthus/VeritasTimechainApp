#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BIP-39 bez embit + wizard nie crashuje na ModuleNotFoundError."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_wordlist_2048():
    from bip39_engine import WORDLIST
    assert len(WORDLIST) == 2048
    assert WORDLIST[0] == "abandon"
    assert WORDLIST[-1] == "zoo"


def test_zero_entropy_known_vector():
    from bip39_engine import entropy_to_mnemonic, validate_mnemonic, derive_seed_from_mnemonic
    m = entropy_to_mnemonic(bytes(16))
    assert m == (
        "abandon abandon abandon abandon abandon abandon "
        "abandon abandon abandon abandon abandon about"
    )
    assert validate_mnemonic(m)
    seed = derive_seed_from_mnemonic(m)
    assert len(seed) == 64


def test_pure_python_matches_embit_when_present():
    import bip39_engine as be
    entropy = bytes.fromhex("7f7f7f7f7f7f7f7f7f7f7f7f7f7f7f7f")
    with_lib = be.entropy_to_mnemonic(entropy)
    saved = be.HAS_EMBIT, be._embit_bip39
    be.HAS_EMBIT = False
    be._embit_bip39 = None
    try:
        pure = be.entropy_to_mnemonic(entropy)
        assert pure == with_lib
        assert be.validate_mnemonic(pure)
        s1 = be.derive_seed_from_mnemonic(pure, "TREZOR")
        assert len(s1) == 64
    finally:
        be.HAS_EMBIT, be._embit_bip39 = saved


def test_invalid_checksum_rejected():
    from bip39_engine import validate_mnemonic
    bad = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon"
    assert validate_mnemonic(bad) is False


def test_wizard_does_not_import_embit_inline():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "veritas_desktop", "ui", "qt_dialogs.py"), encoding="utf-8").read()
    # jedyny import embit: złapany w try/except na poziomie modułu
    assert "from embit import bip39\n" not in src
    assert "embit_required_message" in src
    assert "_action_next_step_impl" in src


def test_shader22_renamed_noise3():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "veritas_desktop", "workbench", "shader_presets.py"), encoding="utf-8").read()
    assert "float noise3(vec3 p)" not in src
    assert "vHashNoise3" in src
