#!/usr/bin/env python3
# Regresja (2026-08-26): chain A tip — atomowa para height+hash + walidacja hasha.
# Dowód buga: UI pokazało 964058 z hashem innego bloku (dwa osobne GET-y = race).
import pytest
from unittest.mock import MagicMock

import timechain_app_qt as app

REAL_TIP_HASH = "00000000000000000001f26d9ce7de6638807b98bad509cd7ef514d98e809a75"


def test_valid_block_hash_accepts_real_tip():
    assert app._is_valid_block_hash(REAL_TIP_HASH)


def test_valid_block_hash_rejects_placeholder_zeros():
    assert not app._is_valid_block_hash("0" * 64)


def test_valid_block_hash_rejects_garbage():
    assert not app._is_valid_block_hash("")
    assert not app._is_valid_block_hash(None)
    assert not app._is_valid_block_hash("abc123")
    assert not app._is_valid_block_hash("xyz" * 21 + "a")
    assert not app._is_valid_block_hash("12345")


def _session_returning(payload, status=200):
    s = MagicMock()
    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = payload
    s.get.return_value = resp
    return s


def test_atomic_tip_returns_consistent_pair():
    payload = [{"height": 964058, "id": REAL_TIP_HASH}]
    h, hv = app._fetch_mempool_tip_atomic(_session_returning(payload), "https://mempool.example")
    assert h == 964058
    assert hv == REAL_TIP_HASH


def test_atomic_tip_rejects_zero_hash_pair():
    payload = [{"height": 964058, "id": "0" * 64}]
    assert app._fetch_mempool_tip_atomic(_session_returning(payload), "https://mempool.example") == (0, "")


def test_atomic_tip_rejects_bad_height():
    payload = [{"height": "964058", "id": REAL_TIP_HASH}]
    assert app._fetch_mempool_tip_atomic(_session_returning(payload), "https://mempool.example") == (0, "")


def test_atomic_tip_survives_exception():
    s = MagicMock()
    s.get.side_effect = RuntimeError("boom")
    assert app._fetch_mempool_tip_atomic(s, "https://mempool.example") == (0, "")


def test_atomic_tip_rejects_non_list_payload():
    assert app._fetch_mempool_tip_atomic(_session_returning({"error": "boom"}), "https://x") == (0, "")


def test_atomic_tip_rejects_http_error():
    assert app._fetch_mempool_tip_atomic(_session_returning([], status=500), "https://x") == (0, "")
