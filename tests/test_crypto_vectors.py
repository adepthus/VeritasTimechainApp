# -*- coding: utf-8 -*-
"""
test_crypto_vectors.py — Golden-vector regression tests for Veritas cryptography
=================================================================================
Tests BIP-86 key derivation, Taproot sighash (BIP-341), Schnorr signatures (BIP-340),
and OP_RETURN script encoding against hardcoded, pre-verified reference values.

All test vectors use the official BIP-86 test mnemonic (public, not secret).
"""

import struct
import pytest


# ── Golden Vectors ───────────────────────────────────────────────────────────
# Official BIP-86 test mnemonic (public, not secret)
TEST_MNEMONIC = (
    "abandon abandon abandon abandon abandon abandon "
    "abandon abandon abandon abandon abandon about"
)

# x-only internal pubkey derived via m/86'/0'/0'/0/0
EXPECTED_INTERNAL_PUBKEY = (
    "cc8a4bc64d897bddc5fbc2f670f7a8ba0b386779106cf1223c6fc5d7cd6fc115"
)

# Tweaked pubkey (BIP-341 taproot_tweak with empty script tree)
EXPECTED_TWEAKED_PUBKEY = (
    "a60869f0dbcf1dc659c9cecbaf8050135ea9e8cdc487053f1dc6880949dc684c"
)

# Cross-verified with embit.Transaction.sighash_taproot for placeholder transaction:
# txid=00*32, vout=0, value=10000, fee=500, placeholder payload,
# sequence=0xfffffffd, utxo_scriptpubkey from DEFAULT_SRC_PUB (public test vector)
EXPECTED_SIGHASH = (
    "7455712ad6515e693e65c16c41fc74835c3508f12f03e338e05c7fc26a0562db"
)


# ── Test 1: Internal pubkey derivation ───────────────────────────────────────

def test_derive_internal_pubkey():
    """derive_pubkey_from_seed() must return the BIP-86 x-only internal pubkey."""
    from veritas_engine import derive_pubkey_from_seed
    result = derive_pubkey_from_seed(TEST_MNEMONIC)
    assert result == EXPECTED_INTERNAL_PUBKEY, (
        f"Internal pubkey mismatch:\n"
        f"  expected: {EXPECTED_INTERNAL_PUBKEY}\n"
        f"  got:      {result}"
    )


# ── Test 2: Tweaked pubkey ───────────────────────────────────────────────────

def test_tweaked_pubkey():
    """Tweaked pubkey (BIP-341, empty script tree) must match golden vector."""
    from veritas_engine import derive_privkey_from_seed
    privkey = derive_privkey_from_seed(TEST_MNEMONIC)
    assert privkey is not None, "derive_privkey_from_seed returned None"
    pubkey = privkey.get_public_key()
    tweaked_pubkey = pubkey.taproot_tweak(b"")
    result = tweaked_pubkey.xonly().hex()
    assert result == EXPECTED_TWEAKED_PUBKEY, (
        f"Tweaked pubkey mismatch:\n"
        f"  expected: {EXPECTED_TWEAKED_PUBKEY}\n"
        f"  got:      {result}"
    )


# ── Test 3: taproot_sighash matches embit reference ─────────────────────────

def test_taproot_sighash():
    """taproot_sighash() on test transaction must match embit reference value."""
    from sign_and_broadcast import (
        build_unsigned_tx, taproot_sighash,
        DEFAULT_TXID_HEX, DEFAULT_VOUT, DEFAULT_UTXO_VALUE,
        DEFAULT_FEE, DEFAULT_PAYLOAD, DEFAULT_SRC_PUB,
    )

    change_pubkey_hex = EXPECTED_TWEAKED_PUBKEY
    unsigned_tx = build_unsigned_tx(
        DEFAULT_PAYLOAD, change_pubkey_hex,
        DEFAULT_TXID_HEX, DEFAULT_VOUT, DEFAULT_UTXO_VALUE, DEFAULT_FEE,
    )
    utxo_scriptpubkey = bytes([0x51, 0x20]) + bytes.fromhex(DEFAULT_SRC_PUB)
    sighash = taproot_sighash(unsigned_tx, 0, DEFAULT_UTXO_VALUE, utxo_scriptpubkey)

    assert sighash.hex() == EXPECTED_SIGHASH, (
        f"Sighash mismatch:\n"
        f"  expected: {EXPECTED_SIGHASH}\n"
        f"  got:      {sighash.hex()}"
    )


# ── Test 4: Sign → Verify round-trip ────────────────────────────────────────

def test_sign_verify_roundtrip():
    """sign(msg) then verify(sig, msg) must return True."""
    from veritas_engine import (
        derive_privkey_from_seed, derive_pubkey_from_seed,
        create_proof_signature, verify_proof_signature,
    )

    message = b"Veritas golden-vector round-trip test"
    privkey = derive_privkey_from_seed(TEST_MNEMONIC)
    pubkey_hex = derive_pubkey_from_seed(TEST_MNEMONIC)

    sig = create_proof_signature(privkey, message)
    assert isinstance(sig, bytes) and len(sig) == 64, (
        f"Schnorr signature must be 64 bytes, got {len(sig)}"
    )
    assert verify_proof_signature(pubkey_hex, sig, message) is True, (
        "verify_proof_signature returned False on valid signature"
    )


# ── Test 5: Tamper message → verify fails ────────────────────────────────────

def test_tamper_message_fails_verify():
    """Changing 1 byte in the message must make verify return False."""
    from veritas_engine import (
        derive_privkey_from_seed, derive_pubkey_from_seed,
        create_proof_signature, verify_proof_signature,
    )

    message = b"Veritas tamper test original"
    privkey = derive_privkey_from_seed(TEST_MNEMONIC)
    pubkey_hex = derive_pubkey_from_seed(TEST_MNEMONIC)
    sig = create_proof_signature(privkey, message)

    # Flip first byte
    tampered = bytes([message[0] ^ 0xFF]) + message[1:]
    assert tampered != message
    assert verify_proof_signature(pubkey_hex, sig, tampered) is False, (
        "verify_proof_signature returned True on tampered message"
    )


# ── Test 6: Wrong pubkey → verify fails ─────────────────────────────────────

def test_wrong_pubkey_fails_verify():
    """Using a different pubkey must make verify return False."""
    from veritas_engine import (
        derive_privkey_from_seed, derive_pubkey_from_seed,
        create_proof_signature, verify_proof_signature,
    )

    message = b"Veritas wrong-key test"
    privkey = derive_privkey_from_seed(TEST_MNEMONIC)
    sig = create_proof_signature(privkey, message)

    # Use a different (but valid) x-only pubkey — BIP-340 test vector 0 (3·G)
    wrong_pubkey = "f9308a019258c31049344f85f89d5229b531c845836f99b08601f113bce036f9"
    real_pubkey = derive_pubkey_from_seed(TEST_MNEMONIC)
    assert wrong_pubkey != real_pubkey, "Test setup error: wrong_pubkey == real_pubkey"

    assert verify_proof_signature(wrong_pubkey, sig, message) is False, (
        "verify_proof_signature returned True with wrong pubkey"
    )


# ── Test 7: OP_RETURN script — 75 bytes → direct push ───────────────────────

def test_op_return_75_bytes_direct_push():
    """Payload of exactly 75 bytes must use direct push (opcode == length)."""
    from sign_and_broadcast import build_op_return_script

    payload = b"A" * 75
    script = build_op_return_script(payload)

    # Expected: OP_RETURN(0x6a) || length(75=0x4b) || payload
    assert script[0] == 0x6A, f"First byte must be OP_RETURN (0x6a), got 0x{script[0]:02x}"
    assert script[1] == 75, f"Second byte must be length 75, got {script[1]}"
    assert script[2:] == payload
    assert len(script) == 2 + 75


# ── Test 8: OP_RETURN script — 76 and 80 bytes → OP_PUSHDATA1 ───────────────

@pytest.mark.parametrize("size", [76, 80])
def test_op_return_pushdata1(size):
    """Payloads of 76-80 bytes must use OP_PUSHDATA1 (0x4c) prefix."""
    from sign_and_broadcast import build_op_return_script

    payload = b"B" * size
    script = build_op_return_script(payload)

    # Expected: OP_RETURN(0x6a) || OP_PUSHDATA1(0x4c) || length || payload
    assert script[0] == 0x6A, f"First byte must be OP_RETURN (0x6a), got 0x{script[0]:02x}"
    assert script[1] == 0x4C, (
        f"Second byte must be OP_PUSHDATA1 (0x4c) for {size}-byte payload, "
        f"got 0x{script[1]:02x}"
    )
    assert script[2] == size, f"Third byte must be length {size}, got {script[2]}"
    assert script[3:] == payload
    assert len(script) == 3 + size


# ── Test 9: OP_RETURN script — 81 bytes → raises ValueError ─────────────────

def test_op_return_81_bytes_raises():
    """Payload exceeding 80 bytes must raise ValueError, not silently corrupt."""
    from sign_and_broadcast import build_op_return_script

    payload = b"C" * 81
    with pytest.raises(ValueError, match="too large"):
        build_op_return_script(payload)
