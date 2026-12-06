# -*- coding: utf-8 -*-
"""Regression suite for OP_RETURN pushdata encoding (75/76/80/81 B) and BIP-174/BIP-370 PSBT hygiene."""
from __future__ import annotations

import base64
import struct

import pytest
from embit.psbt import PSBT
from embit.script import Script
from embit.transaction import Transaction, TransactionInput, TransactionOutput

from hwi_engine import inspect_psbt_transaction
from sign_and_broadcast import (
    build_final_tx,
    build_op_return_script as sab_build_op_return_script,
    build_unsigned_tx,
)
from timestamp_engine import generate_opreturn_psbt
from veritas_engine import OPRETURN_MAX_SCRIPT_BYTES, build_op_return_script

try:
    import veritas_core as _vc
except ImportError:
    _vc = None


_VALID_TXID = "11" * 32
_SAMPLE_XONLY_PUB = "a60869f0dbcf1dc659c9cecbaf8050135ea9e8cdc487053f1dc6880949dc684c"


def _all_script_builders():
    builders = [
        ("veritas_engine", build_op_return_script),
        ("sign_and_broadcast", sab_build_op_return_script),
    ]
    if _vc is not None and hasattr(_vc, "build_op_return_script"):
        builders.append(("rust_veritas_core", lambda b: bytes(_vc.build_op_return_script(b))))
    return builders


@pytest.mark.parametrize(
    "payload_len,expected_prefix,expected_script_len",
    [
        (75, bytes([0x6A, 75]), 77),
        (76, bytes([0x6A, 0x4C, 76]), 79),
        (80, bytes([0x6A, 0x4C, 80]), 83),
    ],
)
def test_opreturn_pushdata_exact_boundaries(payload_len, expected_prefix, expected_script_len):
    payload = b"A" * payload_len
    for name, fn in _all_script_builders():
        script = fn(payload)
        assert script == expected_prefix + payload, name
        assert len(script) == expected_script_len, name
        assert len(script) <= OPRETURN_MAX_SCRIPT_BYTES, name


def test_opreturn_81_bytes_rejected_everywhere():
    payload_81 = b"B" * 81
    for name, fn in _all_script_builders():
        with pytest.raises(ValueError):
            fn(payload_81)
    with pytest.raises(ValueError):
        generate_opreturn_psbt("B" * 81)
    with pytest.raises(ValueError):
        generate_opreturn_psbt("B" * 81, max_bytes=83)


@pytest.mark.parametrize("length", [75, 76, 80])
def test_unfunded_psbt_template_uses_bip370_v2_with_zero_inputs(length):
    payload = "V" * length
    res = generate_opreturn_psbt(payload, fee_rate=10)
    assert res["funded"] is False
    assert res["unfunded_template"] is True
    assert res["psbt_version"] == 2
    assert res["inputs_count"] == 0
    assert res["psbt_b64"]

    raw = base64.b64decode(res["psbt_b64"])
    # No dummy coinbase outpoint anywhere in raw PSBT bytes
    assert (b"\x00" * 32 + b"\xff\xff\xff\xff") not in raw

    parsed = PSBT.parse(raw)
    assert parsed.version == 2
    assert len(parsed.inputs) == 0
    assert len(parsed.outputs) == 1
    assert len(parsed.tx.vin) == 0
    assert len(parsed.tx.vout) == 1
    assert parsed.tx.vout[0].value == 0

    expected_script = build_op_return_script(payload.encode("utf-8"))
    assert parsed.tx.vout[0].script_pubkey.data == expected_script

    inspected = inspect_psbt_transaction(res["psbt_b64"])
    assert inspected["parse_ok"] is False  # fail-closed until inputs/UTXOs are added
    assert inspected["inputs_count"] == 0
    assert inspected["outputs_count"] == 1
    assert inspected["op_return_payload"] == payload
    assert inspected["has_coinbase_input"] is False


def test_offline_utxo_builds_valid_bip174_v0_psbt():
    cfg = {"offline_utxo_txid": _VALID_TXID, "offline_utxo_vout": 2}
    res = generate_opreturn_psbt("X" * 76, fee_rate=12, config=cfg)
    assert res["funded"] is False
    assert res["unfunded_template"] is False
    assert res["psbt_version"] == 0
    assert res["inputs_count"] == 1
    assert res["txid_expected"]

    raw = base64.b64decode(res["psbt_b64"])
    assert (b"\x00" * 32 + b"\xff\xff\xff\xff") not in raw

    parsed = PSBT.parse(raw)
    assert parsed.version in (None, 0)
    assert len(parsed.inputs) == 1
    assert len(parsed.outputs) == 1
    assert parsed.tx.vin[0].txid == bytes.fromhex(_VALID_TXID)[::-1]
    assert parsed.tx.vin[0].vout == 2
    assert parsed.tx.vout[0].script_pubkey.data == build_op_return_script(b"X" * 76)


@pytest.mark.parametrize(
    "bad_cfg",
    [
        {"offline_utxo_txid": "00" * 32, "offline_utxo_vout": 0},
        {"offline_utxo_txid": "00" * 32, "offline_utxo_vout": 0xFFFFFFFF},
        {"offline_utxo_txid": "abcd", "offline_utxo_vout": 0},
        {"offline_utxo_txid": "zz" * 32, "offline_utxo_vout": 0},
        {"offline_utxo_txid": _VALID_TXID, "offline_utxo_vout": 0xFFFFFFFF},
        {"offline_utxo_txid": _VALID_TXID, "offline_utxo_vout": -1},
        {"offline_utxo_txid": _VALID_TXID, "offline_utxo_vout": True},
    ],
)
def test_generate_opreturn_psbt_rejects_invalid_or_coinbase_offline_utxo(bad_cfg):
    with pytest.raises(ValueError):
        generate_opreturn_psbt("VERITAS:test", config=bad_cfg)


def test_sign_and_broadcast_rejects_coinbase_vout():
    with pytest.raises(ValueError):
        build_unsigned_tx("VERITAS:test", _SAMPLE_XONLY_PUB, _VALID_TXID, 0xFFFFFFFF, 10000, 500)
    with pytest.raises(ValueError):
        build_final_tx(b"\x01" * 64, _SAMPLE_XONLY_PUB, _VALID_TXID, 0xFFFFFFFF, 10000, 500, "VERITAS:test")
    with pytest.raises(ValueError):
        build_unsigned_tx("VERITAS:test", _SAMPLE_XONLY_PUB, _VALID_TXID, -1, 10000, 500)


def test_psbt_inspector_rejects_dummy_coinbase_input():
    script = Script(build_op_return_script(b"VERITAS:coinbase-guard"))
    coinbase_tx = Transaction(
        version=2,
        vin=[TransactionInput(b"\x00" * 32, 0xFFFFFFFF, sequence=struct.unpack("<I", b"\xff\xff\xff\xff")[0])],
        vout=[TransactionOutput(0, script)],
        locktime=0,
    )
    psbt = PSBT(coinbase_tx)
    # Even if someone attaches a witness_utxo to trick fee math, coinbase outpoint must fail closed
    psbt.inputs[0].witness_utxo = TransactionOutput(10000, Script(bytes([0x51, 0x20]) + b"\x02" * 32))
    b64 = base64.b64encode(psbt.serialize()).decode("ascii")

    inspected = inspect_psbt_transaction(b64)
    assert inspected["has_coinbase_input"] is True
    assert inspected["parse_ok"] is False
    assert any("coinbase" in w.lower() for w in inspected["warnings"])
