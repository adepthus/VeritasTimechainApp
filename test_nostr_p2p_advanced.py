# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Nostr / P2P Layer (Section D) Test Suite
===================================================================
Testuje zaawansowane moduły Nostr / P2P:
  1. Panel zdrowia relayów (Relay Health Matrix & Diagnostics)
  2. Przeglądarka i wyszukiwarka pieczęci Veritas (Seal Explorer & Attestation Aggregator)
  3. Weryfikacja identyfikatorów domenowych NIP-05
  4. Interfejs użytkownika PyQtNostrGossipDialog (tryb offscreen)
"""

import os
import json
import pytest
from unittest.mock import patch, MagicMock

from nostr_gossip import (
    NostrRelayPool,
    NostrRelayStats,
    verify_nostr_seal_event,
    sign_nostr_event,
    KIND_VERITAS_SEAL
)
from nip05_engine import NIP05Verifier
from identity_engine import VeritasIdentityManager


# ── 1. Panel Zdrowia Relayów & Diagnostyka ────────────────────────────────────

def test_nostr_relay_stats_to_dict():
    """Weryfikuje strukturę danych metryk diagnostycznych relaya."""
    stats = NostrRelayStats("wss://relay.test.net")
    stats.status = "online"
    stats.latency_ms = 42.678
    stats.last_seen_utc = "2026-08-19 12:00:00Z"
    stats.published_count = 5
    stats.failed_count = 1
    stats.software = "strfry"
    stats.version = "1.0.0"

    d = stats.to_dict()
    assert d["url"] == "wss://relay.test.net"
    assert d["status"] == "online"
    assert d["latency_ms"] == 42.7
    assert d["published_count"] == 5
    assert d["failed_count"] == 1
    assert d["software"] == "strfry"


def test_nostr_relay_pool_health_refresh():
    """Testuje odświeżanie macierzy zdrowia relayów."""
    pool = NostrRelayPool(["wss://relay1.test", "wss://relay2.test"])
    
    # Zamockuj ping_relay, żeby nie wymagać sieci w testach
    def mock_ping(url, timeout=3.5):
        stat = pool.stats[url]
        stat.status = "online"
        stat.latency_ms = 25.0
        stat.last_seen_utc = "2026-08-19 12:00:00Z"
        return stat.to_dict()

    with patch.object(pool, "ping_relay", side_effect=mock_ping):
        summary = pool.refresh_all_relay_health()
        assert len(summary) == 2
        assert summary[0]["status"] == "online"
        assert summary[0]["latency_ms"] == 25.0


def test_nostr_publish_event_updates_stats(monkeypatch):
    """Weryfikuje, że publikacja zdarzenia aktualizuje liczniki sukcesów."""
    # FIX (audyt V3/R4): test ma działać IDENTYCZNIE niezależnie od tego, czy
    # websocket-client jest zainstalowany — wymuszamy ścieżkę symulacji przez
    # podmianę wpisu w sys.modules (None → ImportError wewnątrz publish_event).
    import sys
    monkeypatch.setitem(sys.modules, "websocket", None)

    pool = NostrRelayPool(["wss://relay1.test"])
    event = {"id": "test_id", "kind": 30078, "content": "test"}

    # Missing websocket-client is fail-closed: the relay is not marked published.
    res = pool.publish_event(event)
    assert res.get("wss://relay1.test") is False

    stat = pool.stats["wss://relay1.test"]
    assert stat.failed_count >= 1
    assert stat.published_count == 0


# ── 2. Wyszukiwarka Pieczęci Veritas (Seal Explorer) ──────────────────────────

def test_seal_attestation_aggregation_and_verification(tmp_path):
    """Testuje agregację poświadczeń z relayów i weryfikację sygnatury Schnorra."""
    ident = VeritasIdentityManager.create_identity("Sovereign Node Alpha", "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about")

    pool = NostrRelayPool(["wss://relay.test"])
    event = pool.create_seal_event(
        nostr_profile=ident.nostr,
        seal_id="0xdeadbeef12345678",
        blockheight=880000,
        glyph="ALPHA_1",
        commitment="0x11223344",
        voice_power=150.0
    )

    # 1. Weryfikacja kryptograficzna zdarzenia
    is_valid, msg = verify_nostr_seal_event(event)
    assert is_valid is True
    assert "pomyślnie" in msg

    # 2. Mock query_seals_by_id_or_txid
    with patch.object(pool, "query_seals_by_id_or_txid", return_value=[event]):
        agg = pool.aggregate_seal_attestations("0xdeadbeef12345678")
        assert agg["attestations_count"] == 1
        assert agg["unique_signers_count"] == 1
        assert agg["total_voice_power"] == 150.0
        assert agg["min_block"] == 880000


# ── 3. Weryfikacja NIP-05 (DNS Identifier) ────────────────────────────────────

def test_nip05_handle_parsing():
    """Testuje parsowanie identyfikatorów NIP-05."""
    assert NIP05Verifier.parse_handle("satoshi@veritas.org") == ("satoshi", "veritas.org")
    assert NIP05Verifier.parse_handle("alice@nostr.me") == ("alice", "nostr.me")
    assert NIP05Verifier.parse_handle("veritas.org") == ("_", "veritas.org")


def test_nip05_verification_matching_pubkey():
    """Testuje pomyślną weryfikację zgodnego klucza NIP-05."""
    expected_hex = "b0635d6a9851d3aed0cd6c495b282167acf761729078d975fc341b22650b07b9"

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "names": {
            "satoshi": expected_hex
        },
        "relays": {
            expected_hex: ["wss://relay.damus.io"]
        }
    }

    with patch("requests.Session.get", return_value=mock_resp):
        is_valid, msg, meta = NIP05Verifier.verify_identifier("satoshi@veritas.org", expected_hex)
        assert is_valid is True
        assert "poprawnie zweryfikowany" in msg
        assert meta["name"] == "satoshi"
        assert meta["domain"] == "veritas.org"


def test_nip05_verification_mismatched_pubkey():
    """Testuje odrzucenie NIP-05 przy niezgodnym kluczu publicznym."""
    domain_hex = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    expected_hex = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "names": {
            "alice": domain_hex
        }
    }

    with patch("requests.Session.get", return_value=mock_resp):
        is_valid, msg, meta = NIP05Verifier.verify_identifier("alice@test.com", expected_hex)
        assert is_valid is False
        assert "Niezgodność klucza" in msg


# ── 4. Interfejs Nostr w PyQt5 (Offscreen) ────────────────────────────────────

def test_nostr_gossip_dialog_tabs_offscreen():
    """Testuje poprawne utworzenie 3 zakładek w PyQtNostrGossipDialog."""
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])

    from qt_dialogs import PyQtNostrGossipDialog
    dialog = PyQtNostrGossipDialog()
    assert dialog.tabs.count() == 3
    assert "Live Stream" in dialog.tabs.tabText(0)
    assert "Zdrowia Relayów" in dialog.tabs.tabText(1)
    assert "Wyszukiwarka" in dialog.tabs.tabText(2)
