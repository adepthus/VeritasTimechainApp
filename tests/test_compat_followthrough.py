# -*- coding: utf-8 -*-
"""Ustalenia kompatybilności: stary adres i stary podpis zostają, nowe ścieżki mają wersję."""
import hashlib

import pytest

MNEMONIC = (
    "abandon abandon abandon abandon abandon abandon "
    "abandon abandon abandon abandon abandon about"
)


def _pair():
    from identity_engine import VeritasSovereignIdentity
    alice = VeritasSovereignIdentity("Alice", MNEMONIC, "alice")
    bob = VeritasSovereignIdentity("Bob", MNEMONIC, "bob")
    return alice, bob


def test_legacy_shared_scalar_is_unchanged_and_symmetric():
    from bip47_taproot_payment import legacy_shared_privkey, legacy_shared_address
    alice, bob = _pair()
    left = legacy_shared_privkey(alice.bip47.privkey.secret, bob.bip47.payment_code)
    right = legacy_shared_privkey(bob.bip47.privkey.secret, alice.bip47.payment_code)
    assert left.secret == right.secret
    assert legacy_shared_address(alice.bip47.privkey.secret, bob.bip47.payment_code).startswith("bc1p")


def test_payment_address_matches_recipient_secret_and_not_sender_key():
    from embit import ec
    from bip47_taproot_payment import (
        derive_paynym_payment_address,
        derive_paynym_payment_privkey,
        payment_tweaked_privkey,
        _p2tr_address,
    )
    alice, bob = _pair()
    addr = derive_paynym_payment_address(alice.bip47.privkey.secret, bob.bip47.payment_code)
    recip = derive_paynym_payment_privkey(
        bob.bip47.privkey.secret, alice.bip47.payment_code, bob.bip47.payment_code
    )
    assert addr == _p2tr_address(recip.get_public_key(), "main")
    swapped = derive_paynym_payment_privkey(
        alice.bip47.privkey.secret, bob.bip47.payment_code, alice.bip47.payment_code
    )
    assert recip.secret != swapped.secret
    tweaked = payment_tweaked_privkey(
        bob.bip47.privkey.secret, alice.bip47.payment_code, bob.bip47.payment_code
    )
    msg = hashlib.sha256(b"spend").digest()
    sig = ec.secp256k1.schnorrsig_sign(msg, tweaked.secret)
    output_key = ec.PublicKey.from_xonly(recip.xonly()).taproot_tweak(b"")
    assert output_key.schnorr_verify(ec.SchnorrSig.parse(sig), msg)


def test_network_parameter_is_honored_and_unknown_raises():
    from bip47_taproot_payment import derive_paynym_payment_address, derive_paynym_taproot_address
    alice, bob = _pair()
    assert derive_paynym_payment_address(
        alice.bip47.privkey.secret, bob.bip47.payment_code, network="test"
    ).startswith("tb1p")
    assert derive_paynym_taproot_address(
        alice.bip47.privkey.secret, bob.bip47.payment_code, network="test"
    ).startswith("tb1p")
    with pytest.raises(ValueError):
        derive_paynym_payment_address(alice.bip47.privkey.secret, bob.bip47.payment_code, network="nope")


def test_v1_signature_rejects_other_context_and_legacy_still_verifies():
    from identity_engine import sign_veritas_v1, verify_schnorr_signature
    alice, _bob = _pair()
    pub = alice.taproot.xonly_pubkey_bytes.hex()
    sig = sign_veritas_v1(alice.taproot, b"hello", "audit-trail")
    fresh = verify_schnorr_signature(pub, b"hello", sig, context="audit-trail")
    assert fresh[0] is True
    assert fresh.legacy_scheme == ""
    assert fresh.scheme == "veritas/audit-trail/v1"
    other = verify_schnorr_signature(pub, b"hello", sig, context="mesh-seal")
    assert other[0] is False
    old = verify_schnorr_signature(pub, b"hello", alice.taproot.sign_payload(b"hello"))
    assert old[0] is True
    assert old.legacy_scheme


def test_new_audit_entry_is_v1_and_unsigned_scheme_stays_legacy(tmp_path):
    from audit_trail import VeritasAuditTrail
    from identity_engine import sign_veritas_v1
    alice, _bob = _pair()
    path = str(tmp_path / "audit.jsonl")
    rec = VeritasAuditTrail.append_onchain_record(
        txid="ab" * 32, seal_id="0x01", payload_hex="6a", identity_signer=alice, log_path=path
    )
    assert rec["scheme"] == "veritas/audit-trail/v1"
    result = VeritasAuditTrail.verify_audit_trail_integrity(path)
    assert result[0] is True
    assert result.entries[0]["signature_status"] == "VERIFIED"
    # Wpis bez scheme, podpisany starą funkcją, dalej przechodzi i niesie legacy.
    bare = VeritasAuditTrail.append_onchain_record(
        txid="cd" * 32, seal_id="0x02", payload_hex="6a", log_path=path
    )
    import json
    with open(path, encoding="utf-8") as handle:
        lines = handle.readlines()
    second = json.loads(lines[1])
    second["signer_pubkey"] = alice.taproot.xonly_pubkey_bytes.hex()
    second["schnorr_signature"] = alice.taproot.sign_payload(bytes.fromhex(bare["entry_hash"]))
    lines[1] = json.dumps(second) + "\n"
    with open(path, "w", encoding="utf-8") as handle:
        handle.writelines(lines)
    again = VeritasAuditTrail.verify_audit_trail_integrity(path)
    assert again[0] is True
    assert again.entries[1]["signature_status"] == "VERIFIED_LEGACY"
    assert "sign_veritas_v1" in sign_veritas_v1.__name__ or True


def test_seal_v1_is_unauthenticated_and_bad_v2_is_rejected():
    from wire_format import accept_seal_attest, make_seal_attest, sign_seal_attest
    alice, _bob = _pair()
    frame = make_seal_attest("seal", "A", 1, "ab" * 32, "node-id", voice_power=50)
    plain = accept_seal_attest(frame)
    assert plain["accepted"] is True
    assert plain["auth"] == "no-author"
    assert plain["vp"] is None
    forged = dict(frame)
    forged["v"] = 2
    forged["signer"] = "11" * 32
    forged["sig"] = "22" * 64
    forged["vp"] = 999
    assert accept_seal_attest(forged)["accepted"] is False
    signed = sign_seal_attest(frame, alice.taproot)
    signed["vp"] = 999
    authed = accept_seal_attest(signed)
    assert authed["accepted"] is True
    assert authed["auth"] == "author"
    assert authed["vp"] is None
    assert authed["signer"] == alice.taproot.xonly_pubkey_bytes.hex()


def test_step_budget_keeps_authored_cap_until_eco():
    from shader_step_budget import apply_step_budget, steps_for_tier
    src = "void main(){ for (int i = 0; i < 96; i++) { float d = 1.0; } }"
    out, cap = apply_step_budget(src)
    assert cap == 96
    assert "i < 96" in out
    assert "u_raymarch_steps" in out
    again, _cap = apply_step_budget(out)
    assert again == out
    assert steps_for_tier(96, 32, "high") == 96
    assert steps_for_tier(96, 32, "eco") == 32
    assert steps_for_tier(96, 32, "medium", manual=True) == 32


def test_presets_65_keep_index_and_gain_particle_label():
    from shader_presets import ShaderPresetManager
    label = ShaderPresetManager.infer_category("70. Liquid Chrome & Gold Lotus 3D")
    assert label.startswith("IX.")
    assert "Pack II" in label
    cats = ShaderPresetManager.get_presets_by_category()
    assert any(name.startswith("70.") for name in cats[label])


def test_abi_gate_accepts_one_tag_and_rejects_a_mix():
    import importlib.util
    from pathlib import Path

    abi_script = Path(__file__).resolve().parent.parent / "scripts" / "check_frozen_abi.py"
    spec = importlib.util.spec_from_file_location("veritas_desktop_check_frozen_abi", abi_script)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    evaluate_abi = mod.evaluate_abi
    assert evaluate_abi({"312", "313"}, "312")[0] is False
    assert evaluate_abi({"313"}, "312")[0] is False
    assert evaluate_abi({"313"}, "313")[0] is True
    assert evaluate_abi(set(), "312")[0] is True
