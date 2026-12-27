# -*- coding: utf-8 -*-
"""Testy jednostkowe mechaniki „Ostatniej Wersji” (Dual-Rail Finality / WalletIntent.FINAL).

Sprawdza:
1. Preflight WalletIntent.FINAL / preflight_final_version / validate_intent_preflight:
   - odrzucenie przy braku salda na jednej z szyn (BTC lub XTB),
   - odrzucenie gdy UTXO mają ten sam outpoint (txid:vout) zamiast osobnych wyjść po rozdziale,
   - odrzucenie gdy klucze/adresy na szynach się różnią (wymóg jednego klucza BIP-86 m/86'/0'/0'),
   - odrzucenie payloadu pustego lub > 80 B (oraz OP_RETURN na XTB przy datacarrier=0),
   - odrzucenie bez słowa potwierdzenia (OSTATNIA / FINAL),
   - sukces gdy oba po-podziałowe salda są dostępne, klucz BIP-86 jest wspólny i payload <= 80 B.
2. Budowanie i weryfikację paczki veritas_ai_bundle / veritas_ai_verify:
   - sekcja l1 w trybie 'final_version_dual_rail' ('rail': 'both_independent_utxo'),
   - odrzucenie gdy btc_notary.txid == xtb_protect.txid,
   - odrzucenie gdy xtb_protect narusza sighash 0x21 lub datacarrier=0,
   - odrzucenie gdy btc_notary.op_return_hex narusza standard 83 B,
   - flaga CLI --require-dual-rail-final.
"""
from __future__ import annotations

import hashlib
import json
import os

import pytest
from embit import ec

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from dual_chain_wallet import (
    DualChainIntent,
    IntentPreflightRequest,
    RailTarget,
    SighashMode,
    WalletIntent,
    preflight_final_version,
    run_preflight,
    validate_intent_preflight,
)
from signature_utils import sign_schnorr
from veritas_ai_bundle import (
    FINAL_DUAL_RAIL_INTENT,
    FINAL_DUAL_RAIL_TARGET,
    build_ai_bundle,
    build_dual_rail_final_l1,
)
from veritas_ai_verify import (
    main as verify_main,
    validate_dual_rail_final_l1,
    verify_bundle_dict,
)
from wallet_utxo import UtxoCoin

BIP86_ADDR = "bc1p5cyxnuxmeuwuvkwfem96lqzszd02n6xdcjrs20cac6yqjjwudpxqkedrcr"
OTHER_BIP86_ADDR = "bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0"
PRIV = bytes.fromhex("B7E151628AED2A6ABF7158809CF4F3C762E7160F38B4DA56A784D9045190CFEF")

TXID_BTC = "8ac1d82192257e534e98340106f71b54c3398228796acc3db62de5c95840fc8e"
TXID_XTB = "b2b1111192257e534e98340106f71b54c3398228796acc3db62de5c95840f999"
CANONICAL_PAYLOAD = "VERITAS:200c4cb3aa24289d:7a76A10f:a0a95fa1"


def _post_split_utxo_btc(amount_sats: int = 15_000) -> UtxoCoin:
    return UtxoCoin(
        txid="11" * 32,
        vout=0,
        amount_sats=amount_sats,
        confirmations=6,
        address=BIP86_ADDR,
    )


def _post_split_utxo_xtb(amount_sats: int = 25_000) -> UtxoCoin:
    return UtxoCoin(
        txid="22" * 32,
        vout=1,
        amount_sats=amount_sats,
        confirmations=6,
        address=BIP86_ADDR,
    )


def test_wallet_intent_final_enum_and_rail_target():
    assert WalletIntent.FINAL == DualChainIntent.FINAL
    assert WalletIntent.FINAL.value == "final"
    assert RailTarget.DUAL_INDEPENDENT.value == "dual_independent"


def test_preflight_final_rejects_missing_balance_on_either_rail():
    # Brak salda na XBT (L1-A)
    rep_no_xbt = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xbt_sats=2121,
        utxos_btc=[_post_split_utxo_btc(10_000)],
        utxos_xbt=[],
        confirm_word="OSTATNIA",
    )
    assert rep_no_xbt.ok is False
    assert any(i.key == "xbt_protect_balance" and not i.ok for i in rep_no_xbt.items)

    # Brak salda na BTC (L1-B)
    rep_no_btc = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc(500)],  # za mało na fee 2121 sat
        utxos_xtb=[_post_split_utxo_xtb(10_000)],
        confirm_word="OSTATNIA",
    )
    assert rep_no_btc.ok is False
    assert any(i.key == "btc_notary_balance" and not i.ok for i in rep_no_btc.items)


def test_preflight_final_rejects_shared_pre_split_outpoint():
    shared = UtxoCoin(
        txid="aa" * 32,
        vout=0,
        amount_sats=50_000,
        confirmations=100,
        address=BIP86_ADDR,
    )
    rep = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[shared],
        utxos_xtb=[shared],
        confirm_word="OSTATNIA",
    )
    assert rep.ok is False
    assert any(i.key == "post_split_utxo" and not i.ok for i in rep.items)


def test_preflight_final_rejects_payload_over_80_bytes_or_empty():
    rep_big = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload="V" * 81,
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc()],
        utxos_xtb=[_post_split_utxo_xtb()],
        confirm_word="OSTATNIA",
    )
    assert rep_big.ok is False
    assert any(i.key == "op_return" and not i.ok for i in rep_big.items)

    rep_empty = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload="",
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc()],
        utxos_xtb=[_post_split_utxo_xtb()],
        confirm_word="OSTATNIA",
    )
    assert rep_empty.ok is False
    assert any(i.key == "op_return" and not i.ok for i in rep_empty.items)


def test_preflight_final_rejects_different_keys_or_missing_word():
    rep_diff_key = preflight_final_version(
        btc_address=BIP86_ADDR,
        xtb_address=OTHER_BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc()],
        utxos_xtb=[_post_split_utxo_xtb()],
        confirm_word="OSTATNIA",
    )
    assert rep_diff_key.ok is False
    assert any(i.key == "bip86_same_key" and not i.ok for i in rep_diff_key.items)

    rep_bad_word = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc()],
        utxos_xtb=[_post_split_utxo_xtb()],
        confirm_word="NIE",
    )
    assert rep_bad_word.ok is False
    assert any(i.key == "final_confirm_word" and not i.ok for i in rep_bad_word.items)


def test_preflight_final_passes_when_both_post_split_utxos_and_80b_payload():
    req = IntentPreflightRequest(
        intent=WalletIntent.FINAL,
        address=BIP86_ADDR,
        op_return_payload="A" * 80,  # dokładnie 80 B → skrypt 83 B (OP_PUSHDATA1)
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc(10_000)],
        utxos_xtb=[_post_split_utxo_xtb(10_000)],
        final_confirm_word="FINAL",
        tip_a=962_100,
        tip_b=952_038,
    )
    rep = validate_intent_preflight(req)
    assert rep.ok is True, rep.blocking_errors()
    assert rep.rail_target == RailTarget.DUAL_INDEPENDENT
    assert rep.sighash == SighashMode.DUAL_FINAL

    rep2 = run_preflight(
        WalletIntent.FINAL,
        address=BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xtb_sats=2121,
        utxos_btc=[_post_split_utxo_btc()],
        utxos_xtb=[_post_split_utxo_xtb()],
        final_confirm_word="OSTATNIA",
    )
    assert rep2.ok is True


def test_ai_bundle_and_verify_dual_rail_final(tmp_path):
    content_file = tmp_path / "canonical_release.txt"
    content_bytes = b"Veritas Timechain Canonical Final Release Artifact\n"
    content_file.write_bytes(content_bytes)
    sha = hashlib.sha256(content_bytes).hexdigest()

    priv = ec.PrivateKey(PRIV)
    sig = sign_schnorr(priv, sha.encode("utf-8")).hex()
    xonly = priv.get_public_key().xonly().hex()

    l1_section = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xbt_txid=TXID_XTB,
        op_return_payload=CANONICAL_PAYLOAD,
        btc_fee_sats=2121,
        xbt_fee_sats=2121,
    )
    assert l1_section["intent"] == FINAL_DUAL_RAIL_INTENT
    assert l1_section["rail"] == FINAL_DUAL_RAIL_TARGET
    assert l1_section["btc_notary"]["sighash"] == "0x00"
    assert l1_section["btc_notary"]["op_return_hex"].startswith("6a")
    assert len(l1_section["btc_notary"]["op_return_hex"]) <= 166
    assert l1_section["xbt_protect"]["sighash"] == "0x21"
    assert l1_section["xbt_protect"]["datacarrier"] == 0
    assert "op_return_hex" not in l1_section["xbt_protect"]

    bundle = build_ai_bundle(
        content_path=str(content_file),
        identity={"name": "curator", "taproot_xonly": xonly},
        seal={
            "seal_id": f"VERITAS-{sha[:8].upper()}-1760000000",
            "height_a": 962100,
            "hash_a": "aa" * 32,
            "height_b": 952038,
            "hash_b": "bb" * 32,
        },
        l1=l1_section,
        signatures={"schnorr_hex": sig},
    )

    bundle_path = tmp_path / "final_bundle.json"
    bundle_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

    errs, notes = verify_bundle_dict(
        bundle,
        str(content_file),
        require_signature=True,
        require_dual_rail_final=True,
    )
    assert errs == []
    assert any("optional dual-rail OK" in n for n in notes)

    # CLI z --require-dual-rail-final powinno zwrócić 0
    rc = verify_main([
        str(bundle_path),
        "--content",
        str(content_file),
        "--require-signature",
        "--require-dual-rail-final",
    ])
    assert rc == 0


def test_ai_verify_rejects_invalid_dual_rail_final_bundles(tmp_path):
    content_file = tmp_path / "doc.txt"
    content_file.write_bytes(b"test artifact\n")

    # 1. Zwykła paczka notarialna odrzucana przy --require-dual-rail-final
    plain_bundle = build_ai_bundle(content_path=str(content_file))
    plain_path = tmp_path / "plain.json"
    plain_path.write_text(json.dumps(plain_bundle), encoding="utf-8")
    assert verify_main([str(plain_path), "--content", str(content_file)]) == 0
    assert verify_main([str(plain_path), "--content", str(content_file), "--require-dual-rail-final"]) == 1

    # 2. Ten sam txid na obu szynach → błąd
    same_tx_l1 = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xbt_txid=TXID_BTC,
        op_return_payload=CANONICAL_PAYLOAD,
    )
    errs_same, _ = validate_dual_rail_final_l1(same_tx_l1)
    assert any("btc_notary.txid == l1.xbt_protect.txid" in e for e in errs_same)

    # 3. XBT z datacarrier != 0 lub sighash != 0x21 lub z op_return_hex → błąd
    bad_xbt = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xbt_txid=TXID_XTB,
        op_return_payload=CANONICAL_PAYLOAD,
    )
    bad_xbt["xbt_protect"]["sighash"] = "0x00"
    bad_xbt["xbt_protect"]["datacarrier"] = 1
    bad_xbt["xbt_protect"]["op_return_hex"] = "6a04deadbeef"
    errs_xbt, _ = validate_dual_rail_final_l1(bad_xbt)
    assert len(errs_xbt) >= 3

    # 4. BTC z op_return_hex > 83 B (> 166 hex) → błąd
    bad_btc = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xbt_txid=TXID_XTB,
        op_return_hex="6a4c51" + ("aa" * 81),  # 84 B skryptu = 168 hex
    )
    errs_btc, _ = validate_dual_rail_final_l1(bad_btc)
    assert any("83-byte standard limit" in e for e in errs_btc)


def test_xbt_p2c_v1_taproot_silent_commitment_desktop_integration(tmp_path):
    """XBT-P2C-v1: BIP-341 Taproot Silent Commitment (0 B on-chain data) in PSBT export & dual-rail bundle."""
    from dual_chain_wallet import (
        build_psbt_export_meta,
        build_xbt_p2c_commit_meta,
        verify_xbt_p2c_commit_meta,
    )

    priv = ec.PrivateKey(PRIV)
    xonly = priv.get_public_key().xonly().hex()
    bundle_digest = hashlib.sha256(b"veritas-desktop-final-manifest-root").hexdigest()

    p2c = build_xbt_p2c_commit_meta(xonly, bundle_digest)
    assert p2c["schema"] == "veritas_xbt_p2c_v1"
    assert p2c["datacarrier"] == 0
    assert p2c["onchain_data_bytes"] == 0
    assert p2c["output_script_hex"].startswith("5120")
    assert p2c["bech32m_address"].startswith("bc1p")
    assert p2c["psbt_in_tap_merkle_root_keytype"] == "0x18"
    ok_p2c, errs = verify_xbt_p2c_commit_meta(
        p2c,
        bundle_digest=bundle_digest,
        expected_internal_pubkey_xonly=xonly,
    )
    assert ok_p2c is True
    assert errs == []

    # Wrong bundle_digest fails closed
    ok_bad, errs_bad = verify_xbt_p2c_commit_meta(
        p2c,
        bundle_digest="00" * 32,
        expected_internal_pubkey_xonly=xonly,
    )
    assert ok_bad is False and errs_bad

    # PSBT export attaches xbt_p2c for FINAL and PROTECT without OP_RETURN on XBT
    rep = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload=CANONICAL_PAYLOAD,
        fee_btc_sats=2121,
        fee_xbt_sats=2121,
        utxos_btc=[_post_split_utxo_btc()],
        utxos_xbt=[_post_split_utxo_xtb()],
        confirm_word="OSTATNIA",
    )
    assert rep.ok is True
    meta = build_psbt_export_meta(
        WalletIntent.FINAL,
        rep,
        address=BIP86_ADDR,
        fee_sats=2121,
        op_return_payload=CANONICAL_PAYLOAD,
        xbt_p2c_internal_pubkey=xonly,
        xbt_p2c_bundle_digest=bundle_digest,
    )
    assert meta["xbt_p2c"]["output_script_hex"] == p2c["output_script_hex"]

    # Dual-rail bundle with embedded XBT-P2C-v1 verifies cleanly offline
    l1 = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xbt_txid=TXID_XTB,
        op_return_payload=CANONICAL_PAYLOAD,
        btc_fee_sats=2121,
        xbt_fee_sats=2121,
        xbt_p2c=p2c,
    )
    errs_l1, notes_l1 = validate_dual_rail_final_l1(l1)
    assert errs_l1 == []
    assert any("XBT-P2C-v1" in n for n in notes_l1)

    # Legacy `xtb_protect` bundle still verifies (backward compatibility)
    legacy_l1 = dict(l1)
    legacy_l1["xtb_protect"] = legacy_l1.pop("xbt_protect")
    errs_legacy, _ = validate_dual_rail_final_l1(legacy_l1)
    assert errs_legacy == []
