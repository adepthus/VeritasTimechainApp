# -*- coding: utf-8 -*-
"""Foolproof preflight tests for Dual-Chain Intent Wallet."""
from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import hashlib

from dual_chain_wallet import (
    DualChainIntent,
    IntentPreflightRequest,
    SighashMode,
    RailTarget,
    validate_bech32m_taproot_address,
    run_preflight,
    preflight_final_version,
    validate_intent_preflight,
    build_psbt_export_meta,
    intent_lesson,
    format_preflight_human,
    dual_chain_primer_html,
    rail_plain_legend,
    PROTECT_CONFIRM_WORD_DEFAULT,
)


# Official BIP-86 test vector P2TR address (embit / BIP-86)
BIP86_ADDR = "bc1p5cyxnuxmeuwuvkwfem96lqzszd02n6xdcjrs20cac6yqjjwudpxqkedrcr"


def test_reject_bc1q_segwit_v0():
    ok, msg = validate_bech32m_taproot_address("bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")
    assert ok is False
    assert "bc1q" in msg.lower() or "SegWit" in msg


def test_reject_legacy():
    ok, msg = validate_bech32m_taproot_address("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
    assert ok is False


def test_accept_bc1p_taproot():
    ok, msg = validate_bech32m_taproot_address(BIP86_ADDR)
    assert ok is True, msg


def test_money_blocks_op_return():
    report = run_preflight(
        DualChainIntent.MONEY,
        address=BIP86_ADDR,
        amount_sats=10_000,
        fee_sats=500,
        op_return_payload="VERITAS:test",
        replay_ack=True,
        tip_a=900_000,
        tip_b=900_100,
    )
    assert report.ok is False
    assert report.rail_target == RailTarget.BOTH
    assert report.sighash == SighashMode.DEFAULT
    assert any(i.key == "op_return" and not i.ok for i in report.items)


def test_money_requires_replay_ack():
    report = run_preflight(
        DualChainIntent.MONEY,
        address=BIP86_ADDR,
        amount_sats=10_000,
        fee_sats=500,
        op_return_payload="",
        replay_ack=False,
        tip_a=1,
        tip_b=1,
    )
    assert report.ok is False
    assert any(i.key == "replay_ack" and not i.ok for i in report.items)


def test_money_pass():
    report = run_preflight(
        DualChainIntent.MONEY,
        address=BIP86_ADDR,
        amount_sats=10_000,
        fee_sats=500,
        op_return_payload="",
        replay_ack=True,
        tip_a=961_640,
        tip_b=900_000,
    )
    assert report.ok is True
    assert report.rail_target == RailTarget.BOTH


def test_notary_core_only_and_requires_payload():
    empty = run_preflight(
        DualChainIntent.NOTARY,
        address=BIP86_ADDR,
        amount_sats=5_000,
        fee_sats=400,
        op_return_payload="",
        tip_a=1,
        tip_b=1,
    )
    assert empty.ok is False
    assert empty.rail_target == RailTarget.CORE_ONLY

    ok_rep = run_preflight(
        DualChainIntent.NOTARY,
        address=BIP86_ADDR,
        amount_sats=5_000,
        fee_sats=400,
        op_return_payload="VERITAS:seal:demo",
        tip_a=1,
        tip_b=1,
    )
    assert ok_rep.ok is True
    assert any(i.key == "blake2b_block" and i.ok for i in ok_rep.items)


def test_protect_requires_confirm_word():
    blocked = run_preflight(
        DualChainIntent.PROTECT,
        amount_sats=20_000,
        fee_sats=600,
        protect_confirm_word="nope",
        tip_a=961_640,
        tip_b=900_000,
    )
    assert blocked.ok is False
    assert blocked.sighash == SighashMode.UNIFIED
    assert blocked.rail_target == RailTarget.BLAKE2B_ONLY

    unlocked = run_preflight(
        DualChainIntent.PROTECT,
        amount_sats=20_000,
        fee_sats=600,
        protect_confirm_word=PROTECT_CONFIRM_WORD_DEFAULT,
        tip_a=961_640,
        tip_b=900_000,
    )
    assert unlocked.ok is True


def test_psbt_meta_notary_broadcast_core_only():
    report = run_preflight(
        DualChainIntent.NOTARY,
        address=BIP86_ADDR,
        amount_sats=1000,
        fee_sats=300,
        op_return_payload="x",
        tip_a=1,
        tip_b=1,
    )
    meta = build_psbt_export_meta(
        DualChainIntent.NOTARY, report, address=BIP86_ADDR, amount_sats=1000, fee_sats=300, op_return_payload="x"
    )
    assert meta["broadcast"] == ["core"]
    assert meta["sighash_mode"] == SighashMode.DEFAULT.value


def test_dialog_constructs():
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    from dual_chain_wallet_dialog import VeritasDualChainWalletDialog

    class _Cfg:
        def get(self, k, default=None):
            return {
                "dual_wallet_allow_soft_sign": False,
                "dual_wallet_protect_confirm_word": "CHRONIE",
            }.get(k, default)

        def set(self, *a, **k):
            pass

    dlg = VeritasDualChainWalletDialog(None, _Cfg())
    assert dlg.windowTitle()
    dlg._on_intent_changed(DualChainIntent.NOTARY)
    assert dlg.btn_bcast_a.isEnabled() is False  # dead-man
    dlg.close()


def test_lessons_cover_all_intents_in_plain_language():
    for intent in DualChainIntent:
        les = intent_lesson(intent)
        assert les.title
        assert les.in_plain
        assert les.do and les.dont
        assert "bc1p" in (les.in_plain + les.meaning + " ".join(les.do + les.dont)).lower() or intent != DualChainIntent.RECEIVE


def test_primer_teaches_two_rails_and_no_mandatory_replay():
    html = dual_chain_primer_html().lower()
    assert "blake2b" in html
    assert "core" in html
    assert "replay" in html or "forkid" in html
    assert "hwi" in html
    assert "op_return" in html
    legend = rail_plain_legend().lower()
    assert "datacarrier" in legend
    assert "intencję" in legend or "intencja" in legend


def test_soft_sign_requires_ack():
    """Soft-sign bez ack → preflight czerwony; z ack → OK (nadal warning)."""

    blocked = run_preflight(
        DualChainIntent.MONEY,
        address=BIP86_ADDR,
        amount_sats=10_000,
        fee_sats=500,
        replay_ack=True,
        soft_sign_enabled=True,
        soft_sign_ack=False,
        tip_a=961_640,
        tip_b=900_000,
    )
    assert blocked.ok is False
    assert any(i.key == "soft_sign" and i.ok is False for i in blocked.items)

    unlocked = run_preflight(
        DualChainIntent.MONEY,
        address=BIP86_ADDR,
        amount_sats=10_000,
        fee_sats=500,
        replay_ack=True,
        soft_sign_enabled=True,
        soft_sign_ack=True,
        tip_a=961_640,
        tip_b=900_000,
    )
    assert unlocked.ok is True
    assert any(i.key == "soft_sign" and i.ok is True for i in unlocked.items)
    assert unlocked.warnings


def test_soft_sign_default_off_in_config_defaults():
    """Config default must keep soft-sign OFF."""
    from timechain_config import ConfigManager

    cfg = ConfigManager()
    assert cfg.get("dual_wallet_allow_soft_sign", True) is False


def test_human_preflight_explains_blocked_state():
    report = run_preflight(
        DualChainIntent.MONEY,
        address=BIP86_ADDR,
        amount_sats=10_000,
        fee_sats=500,
        replay_ack=False,
        tip_a=1,
        tip_b=1,
    )
    text = format_preflight_human(report)
    assert "ZATRZYMANE" in text
    assert "Checklista" in text
    assert "BRAK" in text


def test_dialog_has_lesson_tab_and_card():
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    from dual_chain_wallet_dialog import VeritasDualChainWalletDialog

    class _Cfg:
        def get(self, k, default=None):
            return {
                "dual_wallet_allow_soft_sign": False,
                "dual_wallet_protect_confirm_word": "CHRONIE",
            }.get(k, default)

        def set(self, *a, **k):
            pass

    dlg = VeritasDualChainWalletDialog(None, _Cfg())
    assert dlg.tabs.count() == 5
    assert dlg.tabs.tabText(4) == "Lekcja"
    title = dlg.lesson_title.text().lower()
    assert "dowód" in title and "blake2b" in title
    dlg._on_intent_changed(DualChainIntent.NOTARY)
    assert "Notariat" in dlg.lesson_title.text()
    assert dlg.btn_bcast_a.isEnabled() is False
    dlg.close()


def _coin(txid: str, vout: int = 0, amount: int = 20_000) -> dict:
    return {
        "txid": txid,
        "vout": vout,
        "amount_sats": amount,
        "address": BIP86_ADDR,
        "spendable": True,
    }


def test_final_rejects_shared_outpoint_missing_word_and_xtb_payload():
    shared = _coin("ab" * 32, 0)
    shared_rep = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload="VTS",
        utxos_btc=[shared],
        utxos_xtb=[shared],
        confirm_word="OSTATNIA",
    )
    assert shared_rep.ok is False
    assert any(item.key == "post_split_utxo" and not item.ok for item in shared_rep.items)

    quiet = preflight_final_version(
        address=BIP86_ADDR,
        op_return_payload="VTS",
        utxos_btc=[_coin("11" * 32, 0)],
        utxos_xtb=[_coin("22" * 32, 1)],
        confirm_word="",
    )
    assert quiet.ok is False
    assert any(item.key == "final_confirm_word" and not item.ok for item in quiet.items)

    dirty = validate_intent_preflight(IntentPreflightRequest(
        intent=DualChainIntent.FINAL,
        address=BIP86_ADDR,
        op_return_payload="VTS",
        xtb_op_return_payload="nie",
        utxos_btc=[_coin("11" * 32, 0)],
        utxos_xtb=[_coin("22" * 32, 1)],
        final_confirm_word="OSTATNIA",
    ))
    assert dirty.ok is False
    assert any(item.key == "xtb_datacarrier_zero" and not item.ok for item in dirty.items)


def test_final_preflight_passes_on_two_outpoints():
    report = validate_intent_preflight(IntentPreflightRequest(
        intent=DualChainIntent.FINAL,
        address=BIP86_ADDR,
        op_return_payload="VTS",
        utxos_btc=[_coin("11" * 32, 0)],
        utxos_xtb=[_coin("22" * 32, 1)],
        final_confirm_word="OSTATNIA",
    ))
    assert report.ok is True, report.errors
    assert report.rail_target == RailTarget.DUAL_INDEPENDENT


def test_schnorr_digest_is_not_hashed_twice():
    import pytest
    pytest.importorskip("embit")
    from embit import ec
    from signature_utils import sign_schnorr_digest, verify_schnorr, verify_schnorr_digest

    priv = ec.PrivateKey(bytes.fromhex("B7E151628AED2A6ABF7158809CF4F3C762E7160F38B4DA56A784D9045190CFEF"))
    digest = hashlib.sha256(b"veritas-seal-v1").digest()
    sig = sign_schnorr_digest(priv, digest)
    pub = priv.get_public_key()
    assert verify_schnorr_digest(pub, digest, sig) is True
    assert verify_schnorr(pub, digest, sig) is False
    with pytest.raises(ValueError):
        sign_schnorr_digest(priv, b"short")
