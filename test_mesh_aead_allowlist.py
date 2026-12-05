# -*- coding: utf-8 -*-
"""P0-2: ramki transportowe Mesh są szyfrowane AEAD, licznik chroni przed replay, allowlista PeerRegistry."""
import os
import socket
import struct
import threading
import time

import pytest

import mesh_transport as mt
from peer_discovery import PeerRegistry


def test_transport_frame_hides_plaintext_and_roundtrips():
    key = os.urandom(32)
    secret = b"VERITAS-SECRET-SEAL-PAYLOAD-0123456789"
    body = mt.seal_transport_frame(key, 0, secret)
    assert body[0] == mt.MESH_FRAME_VERSION
    assert secret not in body
    assert mt.open_transport_frame(key, 0, body) == secret


def test_transport_frame_rejects_tamper_replay_and_wrong_version():
    key = os.urandom(32)
    body = mt.seal_transport_frame(key, 5, b"hello mesh")
    tampered = bytearray(body)
    tampered[-1] ^= 0x01
    assert mt.open_transport_frame(key, 5, bytes(tampered)) is None
    assert mt.open_transport_frame(key, 6, body) is None  # replay / reorder
    assert mt.open_transport_frame(os.urandom(32), 5, body) is None
    wrong_ver = bytes([mt.MESH_FRAME_VERSION + 1]) + body[1:]
    assert mt.open_transport_frame(key, 5, wrong_ver) is None
    header_swap = body[:1] + struct.pack("<Q", 6) + body[9:]
    assert mt.open_transport_frame(key, 6, header_swap) is None  # licznik jest w AAD


def _socketpair():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    cli = socket.create_connection(srv.getsockname())
    peer, _ = srv.accept()
    srv.close()
    return cli, peer


def _handshake_pair(pinned_remote=None, responder_static=None):
    a_sock, b_sock = _socketpair()
    a = mt.MeshConnection(a_sock, is_initiator=True, remote_pub=pinned_remote)
    b = mt.MeshConnection(b_sock, is_initiator=False)
    if responder_static is not None:
        b.handshake.static_priv, b.handshake.static_pub = responder_static
    res = {}
    t = threading.Thread(target=lambda: res.setdefault("b", b.do_handshake()))
    t.start()
    res["a"] = a.do_handshake()
    t.join(5)
    return a, b, res


def test_messages_are_encrypted_end_to_end():
    from wire_format import MSG_PING
    a, b, res = _handshake_pair()
    try:
        assert res["a"] and res["b"]
        assert a.send_message(MSG_PING, {"note": "tajny-ladunek"})
        msg = b.recv_message(timeout=5)
        assert msg is not None and msg[0] == MSG_PING
        assert msg[1].get("note") == "tajny-ladunek"
    finally:
        a.close()
        b.close()


def test_pinned_responder_key_mismatch_aborts_handshake():
    wrong_pin = mt._x25519_generate_keypair()[1]
    a, b, res = _handshake_pair(pinned_remote=wrong_pin)
    try:
        assert res["a"] is False
    finally:
        a.close()
        b.close()


def test_pinned_responder_key_match_succeeds():
    static = mt._x25519_generate_keypair()
    a, b, res = _handshake_pair(pinned_remote=static[1], responder_static=static)
    try:
        assert res["a"] and res["b"]
    finally:
        a.close()
        b.close()


def test_allowlist_uses_peer_registry():
    reg = PeerRegistry()
    node = mt.MeshNode(node_id="allow", port=0, bind_host="127.0.0.1", registry=reg)
    assert node.is_incoming_allowed("127.0.0.1")
    assert node.is_incoming_allowed("::ffff:127.0.0.1")
    assert not node.is_incoming_allowed("10.1.2.3")
    reg.upsert_from_announce({"node_id": "peer-x", "addr": "10.1.2.3", "port": 18333}, source="manual")
    assert node.is_incoming_allowed("10.1.2.3")
    assert not node.is_incoming_allowed("10.9.9.9")

    no_loop = mt.MeshNode(node_id="noloop", port=0, bind_host="127.0.0.1", allow_loopback=False)
    assert not no_loop.is_incoming_allowed("127.0.0.1")
    open_node = mt.MeshNode(node_id="open", port=0, strict_allowlist=False)
    assert open_node.is_incoming_allowed("203.0.113.7")


def test_unknown_peer_connection_is_dropped_before_handshake():
    node = mt.MeshNode(node_id="srv", port=0, bind_host="127.0.0.1", allow_loopback=False)
    node.start()
    try:
        port = node._server_sock.getsockname()[1]
        client = mt.MeshNode(node_id="cli", port=0, bind_host="127.0.0.1")
        assert client.connect_to_peer("127.0.0.1", port) is False
        deadline = time.monotonic() + 3
        while node.rejected_incoming == 0 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert node.rejected_incoming >= 1
        assert node.get_connection_count() == 0
    finally:
        node.stop()


def test_prologue_versioned():
    assert b"v3" in mt.NOISE_PROLOGUE and b"X25519" in mt.NOISE_PROLOGUE
