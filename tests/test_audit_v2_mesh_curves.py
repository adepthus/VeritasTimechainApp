#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_audit_v2_mesh_curves.py
============================
Mesh DH = wyłącznie X25519. secp256k1 nie wolno podstawiać.
Port mesh ≠ 8333 (Bitcoin Core RPC).
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mesh_transport import (
    MESH_DH_CURVE,
    MESH_PORT,
    NOISE_PROLOGUE,
    MeshCurveError,
    MeshNode,
    NoiseHandshake,
    _x25519_generate_keypair,
    _x25519_shared_secret,
)


def test_curve_is_x25519_not_secp256k1():
    assert MESH_DH_CURVE == "X25519"
    assert b"X25519" in NOISE_PROLOGUE
    assert b"secp256k1" not in NOISE_PROLOGUE


def test_no_secp256k1_fallback_in_helpers():
    import inspect
    import mesh_transport as mt
    src = inspect.getsource(mt._x25519_generate_keypair) + inspect.getsource(mt._x25519_shared_secret)
    assert "from embit" not in src
    assert "ec.secp256k1" not in src
    assert "ec.PrivateKey" not in src
    assert "except ImportError" not in src


def test_ecdh_symmetric():
    priv_a, pub_a = _x25519_generate_keypair()
    priv_b, pub_b = _x25519_generate_keypair()
    assert _x25519_shared_secret(priv_a, pub_b) == _x25519_shared_secret(priv_b, pub_a)


def test_wrong_length_is_fail_closed():
    priv, pub = _x25519_generate_keypair()
    try:
        _x25519_shared_secret(priv[:16], pub)
        assert False, "miało rzucić MeshCurveError"
    except MeshCurveError:
        pass
    try:
        _x25519_shared_secret(priv, pub + b"\x00")
        assert False, "miało rzucić MeshCurveError"
    except MeshCurveError:
        pass


def test_mesh_port_is_not_bitcoin_core():
    assert MESH_PORT != 8333
    assert MESH_PORT == 18333


def test_node_keypair_is_matching_x25519():
    node = MeshNode(node_id="t")
    # pub musi być parą do priv — ECDH z samym sobą przez dummy peer
    priv2, pub2 = _x25519_generate_keypair()
    s1 = _x25519_shared_secret(node.static_priv, pub2)
    s2 = _x25519_shared_secret(priv2, node.static_pub)
    assert s1 == s2


def test_handshake_keys_symmetric():
    hs_init = NoiseHandshake(is_initiator=True)
    hs_resp = NoiseHandshake(is_initiator=False)
    e = hs_init.step1_initiator_e()
    resp_eph, resp_enc_s = hs_resp.step2_responder(e)
    init_enc_s = hs_init.step3_initiator(resp_eph, resp_enc_s)
    enc_key = hs_resp._derive_key(b"enc_s")
    remote_static = hs_resp._decrypt_with_key(enc_key, init_enc_s)
    hs_resp.remote_pub = remote_static
    hs_resp._mix_hash(init_enc_s)
    se = _x25519_shared_secret(hs_resp.ephemeral_priv, remote_static)
    hs_resp._mix_key(se)
    hs_init._split()
    hs_resp._split()
    assert hs_init.send_key == hs_resp.recv_key
    assert hs_init.recv_key == hs_resp.send_key


def test_xor_fallback_gone():
    import inspect
    src = inspect.getsource(NoiseHandshake._encrypt_with_key) + inspect.getsource(NoiseHandshake._decrypt_with_key)
    assert "zip(plaintext" not in src
    assert "zip(ciphertext" not in src
    assert "AESGCM" in src
