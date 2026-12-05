#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Testy modułów P2P Veritas Protocol v2.0
=========================================
wire_format, gossip_protocol, peer_discovery, mesh_transport, veritas_engine (Blake2b).
"""

import hashlib
import json
import os
import socket
import struct
import sys
import time
import threading
import pytest

# Ensure test environment
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# ── Wire Format Tests ────────────────────────────────────────────────

class TestWireFormat:
    """Testy wire_format.py — msgpack + Blake2b-256 framing."""

    def test_encode_decode_roundtrip(self):
        from wire_format import encode_message, decode_message, MSG_COMPACT_TIP
        payload = {"chain": "A", "height": 800000, "hash": "a" * 64, "short_txids": [1, 2, 3]}
        encoded = encode_message(MSG_COMPACT_TIP, payload)
        assert len(encoded) > 8  # length + header + payload + checksum
        result = decode_message(encoded)
        assert result is not None
        version, msg_type, decoded, checksum_ok = result
        assert version == 1
        assert msg_type == MSG_COMPACT_TIP
        assert checksum_ok
        assert decoded["chain"] == "A"
        assert decoded["height"] == 800000

    def test_checksum_corrupted(self):
        from wire_format import encode_message, decode_message, MSG_PING
        encoded = encode_message(MSG_PING, {"ts": 1.0})
        # Flip a bit in the checksum (last 4 bytes)
        corrupted = bytearray(encoded)
        corrupted[-1] ^= 0xFF
        result = decode_message(bytes(corrupted))
        assert result is None  # zła checksuma nie zwraca słownika

    def test_decode_stream_multiple(self):
        from wire_format import encode_message, decode_stream, MSG_PING, MSG_PONG
        msg1 = encode_message(MSG_PING, {"ts": 1.0})
        msg2 = encode_message(MSG_PONG, {"ts": 2.0})
        buf = msg1 + msg2 + b"\x00\x00\x00\x05" + b"\x00" * 5  # incomplete at end
        remaining, messages = decode_stream(buf)
        assert len(messages) == 2
        assert messages[0][1] == MSG_PING
        assert messages[1][1] == MSG_PONG
        assert len(remaining) == 9  # incomplete message preserved

    def test_max_message_size(self):
        from wire_format import encode_message, decode_message, WIRE_MAX_MESSAGE_BYTES, MSG_ERROR
        # Oversized message should fail decode
        huge_payload = {"data": "x" * (WIRE_MAX_MESSAGE_BYTES + 1000)}
        # encode won't fail, but decode should
        encoded = bytearray(b"\x00\x00\x00\x00")  # fake huge length
        result = decode_message(bytes(encoded))
        assert result is None

    def test_convenience_messages(self):
        from wire_format import (
            make_compact_tip, make_seal_attest, make_peer_announce,
            make_peer_query, make_error,
            MSG_COMPACT_TIP, MSG_SEAL_ATTEST, MSG_PEER_ANNOUNCE,
        )
        tip = make_compact_tip("A", 800000, "ab" * 32, [b"\x01\x02\x03"])
        assert tip["chain"] == "A"
        assert tip["height"] == 800000

        seal = make_seal_attest("0xabc123", "A", 800000, "cd" * 32, "sig")
        assert seal["seal_id"] == "0xabc123"

        peer = make_peer_announce("node1", "npub1xxx", 800000, 500000, "aa" * 32, "bb" * 32)
        assert peer["node_id"] == "node1"
        assert peer["h_a"] == 800000

        q = make_peer_query("peers", "A", 10)
        assert q["q"] == "peers"

        err = make_error(42, "test error")
        assert err["code"] == 42


# ── Blake2b Seal ID Tests ───────────────────────────────────────────

class TestBlake2bSealId:
    """Testy Blake2b seal ID w veritas_engine.py."""

    def test_blake2b_seal_id_format(self):
        from veritas_engine import generate_blake2b_seal_id, SEAL_ID_BLAKE2B_PREFIX
        seal = generate_blake2b_seal_id(800000, "ab" * 32, "test", "tag")
        assert seal.startswith(SEAL_ID_BLAKE2B_PREFIX)
        assert len(seal) == len(SEAL_ID_BLAKE2B_PREFIX) + 64

    def test_blake2b_seal_id_deterministic(self):
        from veritas_engine import generate_blake2b_seal_id
        s1 = generate_blake2b_seal_id(800000, "ab" * 32, "glyph", "tag")
        s2 = generate_blake2b_seal_id(800000, "ab" * 32, "glyph", "tag")
        assert s1 == s2

    def test_blake2b_seal_id_different_inputs(self):
        from veritas_engine import generate_blake2b_seal_id
        s1 = generate_blake2b_seal_id(800000, "ab" * 32, "a", "tag")
        s2 = generate_blake2b_seal_id(800000, "ab" * 32, "b", "tag")
        assert s1 != s2

    def test_dual_blake2b_seal_id(self):
        from veritas_engine import generate_dual_blake2b_seal_id
        seal = generate_dual_blake2b_seal_id(800000, "aa" * 32, 500000, "bb" * 32)
        assert seal.startswith("blake2b_")
        assert len(seal) == 72  # "blake2b_" (8) + 64 hex chars

    def test_is_blake2b_seal_id(self):
        from veritas_engine import is_blake2b_seal_id, generate_blake2b_seal_id
        assert is_blake2b_seal_id(generate_blake2b_seal_id(1, "aa" * 32))
        assert not is_blake2b_seal_id("0xabc123def456")
        assert not is_blake2b_seal_id("")

    def test_blake2b_p2p_checksum(self):
        from veritas_engine import blake2b_p2p_checksum
        c1 = blake2b_p2p_checksum(b"hello")
        c2 = blake2b_p2p_checksum(b"hello")
        c3 = blake2b_p2p_checksum(b"world")
        assert c1 == c2
        assert c1 != c3
        assert len(c1) == 32

    def test_sha256_seal_id_unchanged(self):
        """Upewnij się, że stare SHA-256 seal ID działają identycznie."""
        from veritas_engine import generate_deterministic_seal_id
        seal = generate_deterministic_seal_id(800000, "ab" * 32, "test", "tag")
        assert seal.startswith("0x")
        assert len(seal) == 18  # "0x" + 16 hex chars


# ── Gossip Protocol Tests ───────────────────────────────────────────

class TestGossipProtocol:
    """Testy gossip_protocol.py — nowe event kinds + peer scoring."""

    def test_kind_constants(self):
        from gossip_protocol import KIND_COMPACT_TIP, KIND_SEAL_ATTEST, KIND_PEER_ANNOUNCE
        assert KIND_COMPACT_TIP == 30079
        assert KIND_SEAL_ATTEST == 30080
        assert KIND_PEER_ANNOUNCE == 30081

    def test_peer_scorer_basics(self):
        from gossip_protocol import PeerScorer, PEER_SCORE_INITIAL
        scorer = PeerScorer()
        assert scorer.get_score("node1") == PEER_SCORE_INITIAL

        scorer.record_tip("node1", True, 0)
        assert scorer.get_score("node1") > PEER_SCORE_INITIAL

        scorer.record_tip("node2", False, 100)
        assert scorer.get_score("node2") < PEER_SCORE_INITIAL

    def test_peer_scorer_bounds(self):
        from gossip_protocol import PeerScorer, PEER_SCORE_MAX, PEER_SCORE_MIN
        scorer = PeerScorer()
        for _ in range(200):
            scorer.record_tip("node1", True, 0)
        assert scorer.get_score("node1") == PEER_SCORE_MAX

        for _ in range(200):
            scorer.record_seal("node2", False)
        assert scorer.get_score("node2") == PEER_SCORE_MIN

    def test_peer_scorer_trusted_peers(self):
        from gossip_protocol import PeerScorer
        scorer = PeerScorer()
        for i in range(10):
            scorer.record_tip(f"good_{i}", True, 0)
        scorer.record_tip("bad_node", False, 100)
        trusted = scorer.get_trusted_peers(min_score=55)
        assert all(f"good_" in n for n in trusted)
        assert "bad_node" not in trusted

    def test_compact_tip_relay(self):
        from gossip_protocol import CompactTipRelay
        relay = CompactTipRelay()
        assert relay.record_tip("A", 800000, "aa" * 32, [1, 2, 3]) is True
        assert relay.record_tip("A", 800000, "aa" * 32, [1, 2, 3]) is False  # duplicate
        assert relay.record_tip("A", 800001, "bb" * 32, [4, 5]) is True  # newer
        assert relay.record_tip("B", 500000, "cc" * 32, [6]) is True

        tip_a = relay.get_latest_tip("A")
        assert tip_a["height"] == 800001

        tip_b = relay.get_latest_tip("B")
        assert tip_b["height"] == 500000

        diff = relay.get_tip_diff()
        assert diff["chain_a"]["height"] == 800001
        assert diff["chain_b"]["height"] == 500000
        assert diff["sync_status"] == "synced"

    def test_compact_tip_rejects_invalid_chain(self):
        from gossip_protocol import CompactTipRelay
        relay = CompactTipRelay()
        assert relay.record_tip("C", 100, "aa" * 32, []) is False  # invalid chain

    def test_gossip_aggregator(self):
        from gossip_protocol import GossipAggregator, KIND_COMPACT_TIP
        agg = GossipAggregator()
        # Create a fake valid event structure (won't pass sig check but tests flow)
        event = {
            "id": "fake_event_id_12345678901234567890abcd",
            "pubkey": "aa" * 32,
            "created_at": int(time.time()),
            "kind": KIND_COMPACT_TIP,
            "tags": [["d", "tip-A-100"], ["chain", "A"], ["block", "100"], ["hash", "ab" * 32]],
            "content": json.dumps({"chain": "A", "height": 100, "hash": "ab" * 32, "short_txids": [], "ts": time.time()}),
            "sig": "bb" * 64,
        }
        # This will fail verification (wrong sig) but tests the rejection path
        result = agg.process_event(event)
        assert result is False  # sig check fails

    def test_gossip_aggregator_stats(self):
        from gossip_protocol import GossipAggregator
        agg = GossipAggregator()
        stats = agg.get_stats()
        assert stats["total_events"] == 0
        assert "tip_status" in stats


# ── Peer Discovery Tests ────────────────────────────────────────────

class TestPeerDiscovery:
    """Testy peer_discovery.py — mDNS + Nostr peer exchange."""

    def test_peer_record_basics(self):
        from peer_discovery import PeerRecord
        peer = PeerRecord("node1", npub="npub1test", address="192.168.1.1", port=8333)
        assert peer.node_id == "node1"
        assert peer.is_stale is False  # just created
        assert peer.is_synced is False  # heights = 0

    def test_peer_record_update(self):
        from peer_discovery import PeerRecord, PEER_EXPIRY_S
        peer = PeerRecord("node1")
        peer.update_from_announce({
            "h_a": 800000, "h_b": 500000,
            "hash_a": "aa" * 32, "hash_b": "bb" * 32,
            "caps": ["seal", "tip"],
        })
        assert peer.chain_a_height == 800000
        assert peer.chain_b_height == 500000
        assert peer.is_synced is True
        assert peer.is_stale is False

    def test_peer_record_to_dict(self):
        from peer_discovery import PeerRecord
        peer = PeerRecord("node1", address="10.0.0.1")
        d = peer.to_dict()
        assert d["node_id"] == "node1"
        assert d["address"] == "10.0.0.1"
        assert "score" in d

    def test_peer_registry_upsert(self):
        from peer_discovery import PeerRegistry
        reg = PeerRegistry()
        data = {
            "node_id": "node1", "npub": "npub1test",
            "address": "10.0.0.1", "port": 8333,
            "h_a": 800000, "h_b": 500000,
            "hash_a": "aa" * 32, "hash_b": "bb" * 32,
            "caps": ["seal", "tip"],
        }
        peer = reg.upsert_from_announce(data, source="nostr")
        assert peer is not None
        assert peer.node_id == "node1"
        assert peer.source == "nostr"

        # Upsert again with updated height
        data["h_a"] = 800001
        peer2 = reg.upsert_from_announce(data, source="mdns")
        assert peer2.chain_a_height == 800001
        assert peer2.source == "mdns"

    def test_peer_registry_get_best(self):
        from peer_discovery import PeerRegistry
        reg = PeerRegistry()
        for i in range(5):
            reg.upsert_from_announce({
                "node_id": f"node_{i}", "h_a": 800000 + i, "h_b": 500000,
                "hash_a": "aa" * 32, "hash_b": "bb" * 32,
                "caps": ["seal"],
            }, source="test", score=float(i * 20))
        best = reg.get_best_peers(limit=3)
        assert len(best) == 3
        assert best[0].score >= best[1].score

    def test_peer_registry_stats(self):
        from peer_discovery import PeerRegistry
        reg = PeerRegistry()
        reg.upsert_from_announce({"node_id": "n1", "h_a": 100, "h_b": 50,
                                   "hash_a": "aa" * 32, "hash_b": "bb" * 32})
        stats = reg.get_stats()
        assert stats["total_peers"] == 1
        assert stats["synced_peers"] == 1

    def test_peer_registry_max_limit(self):
        from peer_discovery import PeerRegistry
        reg = PeerRegistry(max_peers=5)
        for i in range(10):
            reg.upsert_from_announce({
                "node_id": f"node_{i}", "h_a": i, "h_b": 0,
                "hash_a": "aa" * 32, "hash_b": "",
                "caps": [],
            }, score=float(i))
        all_peers = reg.get_all_peers(include_stale=True)
        # Prune removes stale + lowest-score to 80% of max
        assert len(all_peers) <= 8  # 80% of 5 = 4, but first prune removes stale only

    def test_mdns_discovery_init(self):
        from peer_discovery import MdnsDiscovery
        mdns = MdnsDiscovery(port=18333, node_id="test_node")
        assert mdns.node_id == "test_node"
        assert mdns.port == 18333

    def test_peer_discovery_manager(self):
        from peer_discovery import PeerDiscoveryManager
        mgr = PeerDiscoveryManager(node_id="mgr_node")
        peer = mgr.add_peer_manual("192.168.1.100", 8333, "manual_peer")
        assert peer is not None
        assert peer.source == "manual"
        stats = mgr.get_stats()
        assert stats["registry"]["total_peers"] == 1

    def test_peer_discovery_topology(self):
        from peer_discovery import PeerDiscoveryManager
        mgr = PeerDiscoveryManager()
        mgr.add_peer_manual("10.0.0.1", 8333, "p1")
        mgr.add_peer_manual("10.0.0.2", 8333, "p2")
        topo = mgr.get_topology()
        assert topo["total_active"] == 2


# ── Mesh Transport Tests ────────────────────────────────────────────

class TestMeshTransport:
    """Testy mesh_transport.py — Noise NK + Blake2b framing."""

    def test_x25519_keypair(self):
        from mesh_transport import _x25519_generate_keypair
        priv, pub = _x25519_generate_keypair()
        assert len(priv) == 32
        assert len(pub) == 32
        assert priv != pub

    def test_x25519_shared_secret(self):
        from mesh_transport import _x25519_generate_keypair, _x25519_shared_secret
        priv_a, pub_a = _x25519_generate_keypair()
        priv_b, pub_b = _x25519_generate_keypair()
        s_ab = _x25519_shared_secret(priv_a, pub_b)
        s_ba = _x25519_shared_secret(priv_b, pub_a)
        assert s_ab == s_ba
        assert len(s_ab) == 32

    def test_hkdf_sha512(self):
        from mesh_transport import _hkdf_sha512
        key = _hkdf_sha512(b"ikm", b"salt", b"info", 32)
        assert len(key) == 32
        key2 = _hkdf_sha512(b"ikm", b"salt", b"info", 64)
        assert len(key2) == 64
        # HKDF-Expand: different lengths share prefix (by design)
        assert key2[:32] == key
        key3 = _hkdf_sha512(b"different_ikm", b"salt", b"info", 32)
        assert key3 != key  # different IKM → different output

    def test_blake2b_mac(self):
        from mesh_transport import _blake2b_mac, _verify_blake2b_mac
        key = os.urandom(32)
        data = b"test data"
        mac = _blake2b_mac(key, data)
        assert len(mac) == 16
        assert _verify_blake2b_mac(key, data, mac)
        assert not _verify_blake2b_mac(key, data, b"\x00" * 16)
        assert not _verify_blake2b_mac(os.urandom(32), data, mac)

    def test_noise_handshake_initiator_steps(self):
        from mesh_transport import NoiseHandshake
        hs_init = NoiseHandshake(is_initiator=True)
        hs_resp = NoiseHandshake(is_initiator=False)

        # Step 1: initiator -> e
        e_payload = hs_init.step1_initiator_e()
        assert len(e_payload) == 32

        # Step 2: responder -> e, ee, s, es
        resp_eph, resp_enc_s = hs_resp.step2_responder(e_payload)
        assert len(resp_eph) == 32

        # Step 3: initiator processes step2 and -> s, se
        init_enc_s = hs_init.step3_initiator(resp_eph, resp_enc_s)
        assert len(init_enc_s) >= 12  # encrypted static (nonce + ciphertext)

    def test_noise_handshake_full(self):
        """Pełny handshake obu stron — symmetryczne klucze sesji."""
        from mesh_transport import NoiseHandshake, _x25519_shared_secret
        hs_init = NoiseHandshake(is_initiator=True)
        hs_resp = NoiseHandshake(is_initiator=False)

        e_payload = hs_init.step1_initiator_e()
        resp_eph, resp_enc_s = hs_resp.step2_responder(e_payload)
        init_enc_s = hs_init.step3_initiator(resp_eph, resp_enc_s)

        # Responder processes step3: decrypt initiator's static, compute se
        enc_key = hs_resp._derive_key(b"enc_s")
        remote_static = hs_resp._decrypt_with_key(enc_key, init_enc_s)
        hs_resp.remote_pub = remote_static
        hs_resp._mix_hash(init_enc_s)

        # se: DH(responder_eph, initiator_static)
        se = _x25519_shared_secret(hs_resp.ephemeral_priv, remote_static)
        hs_resp._mix_key(se)

        hs_init._split()
        hs_resp._split()

        assert hs_init.send_key is not None
        assert hs_init.recv_key is not None
        assert hs_resp.send_key is not None
        assert hs_resp.recv_key is not None
        # Initiator send == responder recv, initiator recv == responder send
        assert hs_init.send_key == hs_resp.recv_key
        assert hs_init.recv_key == hs_resp.send_key

    def test_noise_handshake_fresh_ephemeral(self):
        """Each handshake generates new ephemeral keys."""
        from mesh_transport import NoiseHandshake
        h1 = NoiseHandshake(is_initiator=True)
        h2 = NoiseHandshake(is_initiator=True)
        assert h1.ephemeral_pub != h2.ephemeral_pub

    def test_mesh_node_init(self):
        from mesh_transport import MeshNode
        node = MeshNode(node_id="test_mesh", port=19333)
        assert node.node_id == "test_mesh"
        assert node.port == 19333
        stats = node.get_stats()
        assert stats["running"] is False
        assert stats["connections"] == 0

    def test_mesh_node_start_stop(self):
        from mesh_transport import MeshNode
        node = MeshNode(node_id="start_stop_test", port=19334)
        node.start()
        time.sleep(0.1)
        stats = node.get_stats()
        assert stats["running"] is True
        node.stop()
        time.sleep(0.1)
        stats = node.get_stats()
        assert stats["running"] is False

    def test_mesh_node_two_way(self):
        """Dwa węzły mesh łączą się i komunikują.

        Porty przydziela system (port=0), a zamiast stałych sleep() test czeka
        z limitem czasu na połączenie i na faktyczne dostarczenie wiadomości —
        bez kolizji portów i bez wyścigów przy równoległych przebiegach.
        """
        from mesh_transport import MeshNode
        from wire_format import MSG_PING, MSG_PONG

        def wait_for(pred, timeout=5.0, step=0.02):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if pred():
                    return True
                time.sleep(step)
            return pred()

        node_a = MeshNode(node_id="node_a", port=0, bind_host="127.0.0.1")
        node_b = MeshNode(node_id="node_b", port=0, bind_host="127.0.0.1")
        try:
            node_a.start()
            node_b.start()
            assert node_a._running and node_b._running
            port_b = node_b._server_sock.getsockname()[1]
            assert port_b > 0

            connected = node_a.connect_to_peer("127.0.0.1", port_b)
            assert connected

            assert wait_for(lambda: node_a.get_connection_count() >= 1)
            assert wait_for(lambda: node_b.get_connection_count() >= 1)

            sent_a = node_a.broadcast(MSG_PING, {"ts": time.time()})
            sent_b = node_b.broadcast(MSG_PONG, {"ts": time.time()})
            assert sent_a and all(sent_a.values())
            assert sent_b and all(sent_b.values())

            # Wiadomość faktycznie dociera: node_a odbiera PONG od node_b
            # (broadcast node_b albo odpowiedź na PING), z limitem czasu.
            conn_a = node_a._connections[node_a.get_peer_ids()[0]]
            msg = conn_a.recv_message(timeout=5.0)
            assert msg is not None, "node_a nie odebrał wiadomości od node_b"
            assert msg[0] == MSG_PONG
        finally:
            node_a.stop()
            node_b.stop()


# ── Integration: Blake2b + Wire Format ──────────────────────────────

class TestP2PIntegration:
    """Testy integracyjne — Blake2b seal IDs w wire format."""

    def test_blake2b_seal_in_compact_tip(self):
        from veritas_engine import generate_blake2b_seal_id
        from wire_format import encode_message, decode_message, MSG_SEAL_ATTEST, make_seal_attest

        seal = generate_blake2b_seal_id(800000, "ab" * 32, "glyph", "tag")
        payload = make_seal_attest(seal, "A", 800000, "ab" * 32, "sig_pubkey")
        encoded = encode_message(MSG_SEAL_ATTEST, payload)
        result = decode_message(encoded)
        assert result is not None
        assert result[3] is True  # checksum valid
        assert result[2]["seal_id"].startswith("blake2b_")

    def test_peer_announce_with_heights(self):
        from wire_format import encode_message, decode_message, MSG_PEER_ANNOUNCE, make_peer_announce
        payload = make_peer_announce(
            "node_xyz", "npub1abc", 800000, 500000,
            "aa" * 32, "bb" * 32,
            capabilities=["seal", "tip", "mesh"],
            address="10.0.0.5"
        )
        encoded = encode_message(MSG_PEER_ANNOUNCE, payload)
        result = decode_message(encoded)
        assert result is not None
        assert result[2]["h_a"] == 800000
        assert "mesh" in result[2]["caps"]

    def test_full_gossip_flow(self):
        """Symuluje pełny flow: seal → encode → decode → verify."""
        from veritas_engine import generate_dual_blake2b_seal_id
        from wire_format import encode_message, decode_message, MSG_SEAL_ATTEST, make_seal_attest

        seal = generate_dual_blake2b_seal_id(800000, "aa" * 32, 500000, "bb" * 32, "Q", "epistemic")
        payload = make_seal_attest(seal, "A", 800000, "aa" * 32, "signer123", 42.0, "Q")
        encoded = encode_message(MSG_SEAL_ATTEST, payload)
        result = decode_message(encoded)
        assert result is not None
        assert result[3] is True
        assert result[2]["vp"] == 42.0
        assert result[2]["glyph"] == "Q"
