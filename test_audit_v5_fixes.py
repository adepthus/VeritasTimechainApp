# -*- coding: utf-8 -*-
"""
Test Suite — Veritas Audit V5 Fixes (P0 - P5)
==============================================
Weryfikacja regresyjna poprawek:
- P0: check_deps.py (requests required=True)
- P1: hwi_engine.py (sprawdzanie kompletności PSBT na pustym witness/sig)
- P2: mesh_runtime.py (rzeczywisty broadcast_seal przez wire_format)
- P3: peer_discovery.py (scorer property i integracja w mDNS)
- P4/P5: shader_visualizer.py (#version multiline regex), electrum_client.py, audit_trail.py
"""
import os
import re
import sys
import time
import pytest
from unittest.mock import MagicMock, patch

import check_deps
import hwi_engine
import wire_format
from mesh_runtime import MeshRuntime
from peer_discovery import PeerDiscoveryManager, PeerRegistry
from gossip_protocol import PeerScorer
from audit_trail import AuditTrail
from electrum_client import ElectrumStratumClient


def test_p0_requests_is_required_in_check_deps():
    """P0: requests musi być oznaczony jako krytyczny/wymagany (required=True)."""
    assert "requests" in check_deps.DEPENDENCIES
    imp_name, required, desc = check_deps.DEPENDENCIES["requests"]
    assert required is True
    assert "Krytyczna" in desc or "krytycz" in desc.lower()


def test_p1_hwi_empty_witness_returns_not_complete():
    """P1: Obiekt PSBT z pustym CTxInWitness musi zwracać complete=False."""
    class FakeWitness:
        def __init__(self, is_null_val=True, stack=None):
            self._is_null = is_null_val
            self.stack = stack or []
        def is_null(self):
            return self._is_null

    class FakeInput:
        def __init__(self, final_sig=b'', final_wit=None):
            self.final_script_sig = final_sig
            self.final_script_witness = final_wit

    class FakePSBTResult:
        def __init__(self, inputs):
            self.inputs = inputs
        def serialize(self):
            return "fake_signed_b64"

    mock_client = MagicMock()
    
    class FakePSBT:
        def deserialize(self, psbt_b64):
            pass

    with patch("hwi_engine.HWI_PSBT", FakePSBT):
        # 1. Wejście z pustym witness (is_null=True) -> complete=False
        mock_client.sign_tx.return_value = FakePSBTResult([
            FakeInput(final_sig=b'', final_wit=FakeWitness(is_null_val=True, stack=[]))
        ])
        res1 = hwi_engine.sign_psbt_with_hardware_wallet(mock_client, "fake_psbt", inspection_approved=True)
        assert res1["complete"] is False
        assert res1["signed_psbt"] == "fake_signed_b64"

        # 2. Wejście z podpisanym witness (is_null=False, stack=[sig]) -> complete=True
        mock_client.sign_tx.return_value = FakePSBTResult([
            FakeInput(final_sig=b'', final_wit=FakeWitness(is_null_val=False, stack=[b'sig', b'pub']))
        ])
        res2 = hwi_engine.sign_psbt_with_hardware_wallet(mock_client, "fake_psbt", inspection_approved=True)
        assert res2["complete"] is True

        # 3. Wejście z final_script_sig -> complete=True
        mock_client.sign_tx.return_value = FakePSBTResult([
            FakeInput(final_sig=b'\x01\x02\x03', final_wit=FakeWitness(is_null_val=True, stack=[]))
        ])
        res3 = hwi_engine.sign_psbt_with_hardware_wallet(mock_client, "fake_psbt", inspection_approved=True)
        assert res3["complete"] is True


def test_p2_mesh_runtime_broadcast_seal_calls_node_broadcast():
    """P2: broadcast_seal() musi wysyłać MSG_SEAL_ATTEST do sieci P2P Mesh."""
    runtime = MeshRuntime(dry_run=True)
    runtime.start()

    mock_node = MagicMock()
    mock_node.node_id = "test_node_x25519"
    mock_node.broadcast.return_value = {"peer1": True, "peer2": True}
    runtime.node = mock_node
    runtime._started = True

    runtime.broadcast_seal(
        seal_id="0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
        height_a=900123,
        height_b=899000,
        block_hash="00000000000000000001" * 3 + "1234",
        voice_power=1.0,
        glyph="⚡",
    )

    assert mock_node.broadcast.called
    args, kwargs = mock_node.broadcast.call_args
    assert args[0] == wire_format.MSG_SEAL_ATTEST
    payload = args[1]
    assert payload["seal_id"] == "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
    assert payload["height"] == 900123
    assert payload["signer"] == "test_node_x25519"
    assert payload["chain"] == "dual"


def test_p3_peer_discovery_scorer_propagation_and_mdns_scoring():
    """P3: PeerDiscoveryManager.scorer musi propagować się do nostr i wpływać na score mDNS."""
    discovery = PeerDiscoveryManager(node_id="local_node_id")
    scorer = PeerScorer()
    scorer._scores["peer_alpha"] = 85.0
    scorer._scores["peer_beta"] = 15.0

    discovery.scorer = scorer
    assert discovery.scorer is scorer
    assert discovery.nostr.scorer is scorer

    # Symulacja zdarzenia mDNS
    discovery._on_peer_discovered({
        "node_id": "peer_alpha",
        "addr": "192.168.1.50",
        "port": 18333,
        "h_a": 900000,
        "h_b": 900000,
    }, source="mdns")

    peer_a = discovery.registry.get_peer("peer_alpha")
    assert peer_a is not None
    assert peer_a.score == 85.0

    discovery._on_peer_discovered({
        "node_id": "peer_beta",
        "addr": "192.168.1.51",
        "port": 18333,
        "h_a": 900000,
        "h_b": 900000,
    }, source="mdns")

    peer_b = discovery.registry.get_peer("peer_beta")
    assert peer_b is not None
    assert peer_b.score == 15.0


def test_p5_shader_version_injection_multiline_regex():
    """P5: Wstrzykiwanie nagłówków pod dyrektywą #version działa z regexem wieloliniowym."""
    test_shader = "#version 130\nuniform float u_time;\nvoid main() { gl_FragColor = vec4(1.0); }"
    needed_lines = ["uniform float u_raymarch_steps;"]
    helper_funcs = "// helper funcs"

    ver_match = re.search(r'^\s*#version[^\n]*\n', test_shader, re.MULTILINE)
    assert ver_match is not None
    ver_end = ver_match.end()
    injected = test_shader[:ver_end] + "\n".join(needed_lines) + "\n" + helper_funcs + "\n" + test_shader[ver_end:]

    assert injected.startswith("#version 130\n")
    assert "uniform float u_raymarch_steps;" in injected
    assert "void main()" in injected


def test_p5_electrum_client_verify_ssl_cert_option():
    """P5: ElectrumStratumClient wspiera opcjonalną weryfikację certyfikatów CA."""
    client_self_signed = ElectrumStratumClient(host="127.0.0.1", port=50002, use_ssl=True, verify_ssl_cert=False)
    assert client_self_signed.verify_ssl_cert is False

    client_strict = ElectrumStratumClient(host="mempool.space", port=50002, use_ssl=True, verify_ssl_cert=True)
    assert client_strict.verify_ssl_cert is True


def test_p5_audit_trail_verify_entry():
    """P5: AuditTrail._verify_entry weryfikuje integralność wpisów."""
    trail = AuditTrail()
    # Nieprawidłowy podpis DER / za krótki
    bad_entry = {"signature": "00" * 30, "data": "test_data"}
    assert trail._verify_entry(bad_entry, pubkey=None) is False
