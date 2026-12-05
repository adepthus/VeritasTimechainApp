# -*- coding: utf-8 -*-
"""P1-5: eksport PSBT/meta dołącza wybrane UTXO; jedno źródło prawdy dla SIGHASH_UNIFIED."""
from dual_chain_wallet import (
    SIGHASH_ALL,
    SIGHASH_DEFAULT,
    SIGHASH_UNIFIED_ALL,
    SIGHASH_UNIFIED_BIT,
    DualChainIntent,
    build_psbt_export_meta,
    run_preflight,
)
from wallet_utxo import UtxoCoin

BIP86_ADDR = "bc1p5cyxnuxmeuwuvkwfem96lqzszd02n6xdcjrs20cac6yqjjwudpxqkedrcr"


def _coins():
    return [
        UtxoCoin(txid="aa" * 32, vout=0, amount_sats=5_000, confirmations=3, address=BIP86_ADDR),
        UtxoCoin(txid="bb" * 32, vout=1, amount_sats=20_000, confirmations=10, address=BIP86_ADDR),
        UtxoCoin(txid="cc" * 32, vout=2, amount_sats=1_000, confirmations=1, address=BIP86_ADDR, spendable=False),
    ]


def test_sighash_constants_single_source():
    assert SIGHASH_UNIFIED_BIT == 0x20
    assert SIGHASH_UNIFIED_ALL == 0x21 == SIGHASH_ALL | SIGHASH_UNIFIED_BIT
    assert SIGHASH_DEFAULT == 0x00


def test_money_export_selects_inputs_and_change():
    report = run_preflight(DualChainIntent.MONEY, address=BIP86_ADDR, amount_sats=12_000, fee_sats=500,
                           replay_ack=True, tip_a=1, tip_b=1)
    meta = build_psbt_export_meta(DualChainIntent.MONEY, report, address=BIP86_ADDR,
                                  amount_sats=12_000, fee_sats=500, coins=_coins())
    assert meta["coin_selection"] == "ok"
    assert [i["txid"] for i in meta["selected_inputs"]] == ["bb" * 32]
    assert meta["inputs_total_sats"] == 20_000
    assert meta["change_sats"] == 20_000 - 12_500
    assert meta["sighash_type"] == SIGHASH_DEFAULT


def test_insufficient_funds_reported():
    report = run_preflight(DualChainIntent.MONEY, address=BIP86_ADDR, amount_sats=100_000, fee_sats=500,
                           replay_ack=True, tip_a=1, tip_b=1)
    meta = build_psbt_export_meta(DualChainIntent.MONEY, report, address=BIP86_ADDR,
                                  amount_sats=100_000, fee_sats=500, coins=_coins())
    assert meta["coin_selection"] == "insufficient_funds"
    assert meta["selected_inputs"] == []


def test_notary_spends_only_fee_and_protect_uses_unified_type():
    rep_n = run_preflight(DualChainIntent.NOTARY, address=BIP86_ADDR, amount_sats=0, fee_sats=300,
                          op_return_payload="x", tip_a=1, tip_b=1)
    meta_n = build_psbt_export_meta(DualChainIntent.NOTARY, rep_n, fee_sats=300, op_return_payload="x",
                                    coins=_coins())
    assert meta_n["coin_selection"] == "ok" and meta_n["change_sats"] == 20_000 - 300

    rep_p = run_preflight(DualChainIntent.PROTECT, address=BIP86_ADDR, amount_sats=4_000, fee_sats=200,
                          protect_confirm_word="CHRONIE", tip_a=1, tip_b=1)
    meta_p = build_psbt_export_meta(DualChainIntent.PROTECT, rep_p, address=BIP86_ADDR,
                                    amount_sats=4_000, fee_sats=200, coins=_coins())
    assert meta_p["sighash_type"] == 0x21
    assert meta_p["sighash_unified_bit"] == 0x20


def test_no_coins_marks_not_loaded():
    report = run_preflight(DualChainIntent.MONEY, address=BIP86_ADDR, amount_sats=1_000, fee_sats=100,
                           replay_ack=True, tip_a=1, tip_b=1)
    meta = build_psbt_export_meta(DualChainIntent.MONEY, report, address=BIP86_ADDR,
                                  amount_sats=1_000, fee_sats=100)
    assert meta["coin_selection"] == "not_loaded"
