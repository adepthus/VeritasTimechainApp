#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kropki połączone: paths, mesh port, gossip full-ID, audit fingerprint."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_derivation_paths_canonical():
    from derivation_paths import (
        BIP86_RECEIVE_STR, BIP47_PATH_STR, NOSTR_STR,
        BIP48_MULTISIG_ACCOUNT_STR, to_embit,
    )
    assert BIP86_RECEIVE_STR == "m/86'/0'/0'/0/0"
    assert to_embit(BIP86_RECEIVE_STR) == "m/86h/0h/0h/0/0"
    assert to_embit(NOSTR_STR) == "m/44h/1237h/0h/0/0"
    assert to_embit(BIP47_PATH_STR) == "m/47h/0h/0h"
    assert to_embit(BIP48_MULTISIG_ACCOUNT_STR) == "m/48h/0h/0h/2h"


def test_identity_uses_derivation_paths():
    import inspect
    import identity_engine as ie
    src = inspect.getsource(ie)
    assert "to_embit(BIP47_PATH_STR)" in src
    assert "to_embit(NOSTR_STR)" in src
    assert "to_embit(BIP86_RECEIVE_STR)" in src
    assert "drop_seed_material" in src


def test_multisig_path_from_derivation_paths():
    from multisig_engine import MULTISIG_ACCOUNT_PATH
    from derivation_paths import BIP48_MULTISIG_ACCOUNT_STR, to_embit
    assert MULTISIG_ACCOUNT_PATH == to_embit(BIP48_MULTISIG_ACCOUNT_STR)


def test_mesh_port_not_bitcoin_rpc():
    from mesh_transport import MESH_PORT
    from peer_discovery import VERITAS_DEFAULT_PORT
    from timechain_config import ConfigManager
    assert MESH_PORT == 18333
    assert VERITAS_DEFAULT_PORT == 18333
    # default seed
    cm = ConfigManager.__new__(ConfigManager)
    defaults = None
    # ConfigManager stores defaults in get_defaults / _defaults — read source constant
    import timechain_config as tc
    src = open(tc.__file__, encoding="utf-8").read()
    assert '"mesh_port": 18333' in src
    assert MESH_PORT != 8333


def test_gossip_full_blake2b_tag():
    from gossip_protocol import create_seal_attest_event
    from veritas_engine import generate_blake2b_seal_id, is_full_blake2b_seal_id, seal_id_fingerprint_hex

    class _Fake:
        pubkey_hex = "aa" * 32
        def sign_event_hash(self, h):
            return "00" * 64

    seal = generate_blake2b_seal_id(800000, "ab" * 32, "Q", "L3")
    assert is_full_blake2b_seal_id(seal)
    ev = create_seal_attest_event(_Fake(), seal, "A", 800000, "ab" * 32)
    tags = {t[0]: t[1] for t in ev["tags"] if len(t) >= 2}
    assert tags.get("hash_alg") == "blake2b-256"
    assert tags.get("fp") == seal_id_fingerprint_hex(seal)
    assert tags.get("seal_bits") == "256"


def test_audit_trail_fingerprint_not_in_integrity_hash(tmp_path):
    from audit_trail import VeritasAuditTrail
    from veritas_engine import generate_blake2b_seal_id, seal_id_fingerprint_hex
    path = str(tmp_path / "audit.jsonl")
    seal = generate_blake2b_seal_id(1, "aa" * 32)
    rec = VeritasAuditTrail.append_onchain_record(
        txid="ab" * 32, seal_id=seal, payload_hex="6a", log_path=path
    )
    assert rec["seal_fingerprint"] == seal_id_fingerprint_hex(seal)
    ok, n, msg = VeritasAuditTrail.verify_audit_trail_integrity(path)
    assert ok and n == 1, msg
