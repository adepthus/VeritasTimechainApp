# -*- coding: utf-8 -*-
"""Hash nagłówka: BTC 80 B SHA-256d, XTB header v2 164 B BLAKE2b (Knots CBlockHeader::GetHash).

Wektory v2: test_vectors/knots_block_header_v2.json — kopia src/test/data/block_header_v2.json
z bitcoinknots/bitcoin (gałąź 29.x-knots, licencja MIT).
"""
import json
import os

import pytest

import electrum_client as ec

VECTORS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_vectors", "knots_block_header_v2.json")
GENESIS_HEADER = (
    "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc8"
    "1bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
)
GENESIS_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def _vectors():
    with open(VECTORS, encoding="utf-8") as f:
        return json.load(f)["headers"]


@pytest.mark.parametrize("vec", _vectors(), ids=lambda v: v["name"])
def test_knots_v2_official_vectors(vec):
    header = bytes.fromhex(vec["serialized"])
    assert len(header) == ec.HEADER_V2_LEN
    assert ec.block_header_hash_hex(header) == vec["block_hash"]


def test_vectors_cover_all_asic_profiles_and_xor_key():
    vecs = _vectors()
    assert {v["fields"]["m_flags"] & 3 for v in vecs} == {0, 1, 2, 3}
    assert any(int(v["fields"]["m_xor_key"], 16) for v in vecs)


def test_btc_genesis_sha256d():
    assert ec.block_header_hash_hex(bytes.fromhex(GENESIS_HEADER)) == GENESIS_HASH


@pytest.mark.parametrize("n", [0, 79, 81, 100, 160, 163, 165, 200])
def test_unknown_header_lengths_rejected(n):
    with pytest.raises(ValueError, match="długość"):
        ec.block_header_hash_hex(bytes(n))


def test_inconsistent_v2_flag_rejected():
    v1_with_flag = bytearray(bytes.fromhex(GENESIS_HEADER))
    v1_with_flag[3] |= 0x80
    with pytest.raises(ValueError):
        ec.block_header_hash_hex(bytes(v1_with_flag))
    v2_without_flag = bytearray(bytes.fromhex(_vectors()[0]["serialized"]))
    v2_without_flag[3] &= 0x7F
    with pytest.raises(ValueError):
        ec.block_header_hash_hex(bytes(v2_without_flag))


def _client_with_tip(hex_header):
    client = ec.ElectrumStratumClient.__new__(ec.ElectrumStratumClient)
    client.request = lambda method, *a, **k: {"height": 961700, "hex": hex_header}
    return client


def test_get_tip_header_uses_blake2b_for_v2():
    vec = _vectors()[0]
    tip = _client_with_tip(vec["serialized"]).get_tip_header()
    assert tip["hash"] == vec["block_hash"]


def test_get_tip_header_btc_and_rejects_truncated_v2():
    assert _client_with_tip(GENESIS_HEADER).get_tip_header()["hash"] == GENESIS_HASH
    with pytest.raises(ValueError):
        _client_with_tip(_vectors()[0]["serialized"][:200]).get_tip_header()
