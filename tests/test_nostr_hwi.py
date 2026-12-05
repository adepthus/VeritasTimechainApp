# -*- coding: utf-8 -*-
"""
Veritas Protocol — Unit Tests for Nostr Gossip & Hardware Wallet Subsystem (HWI)
================================================================================
"""

import json
import unittest
from identity_engine import VeritasSovereignIdentity
from nostr_gossip import (
    NostrRelayPool,
    create_nostr_event_id,
    sign_nostr_event,
    verify_nostr_seal_event,
    KIND_VERITAS_SEAL
)
import hwi_engine

TEST_MNEMONIC = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"

class TestNostrGossipAndHWI(unittest.TestCase):

    def setUp(self):
        self.identity = VeritasSovereignIdentity("Alice", TEST_MNEMONIC)

    def test_nostr_seal_event_creation_and_schnorr_verification(self):
        """Weryfikuje tworzenie i kryptograficzną weryfikację zdarzenia Nostr kind: 30078."""
        pool = NostrRelayPool()
        event = pool.create_seal_event(
            nostr_profile=self.identity.nostr,
            seal_id="0xdeadbeef12345678",
            blockheight=850000,
            glyph="VERITAS_ANCHOR",
            commitment="0x1a2b3c4d",
            ots_proof_b64="T1RTAQ...",
            voice_power=42.5
        )
        
        self.assertEqual(event["kind"], KIND_VERITAS_SEAL)
        self.assertEqual(event["pubkey"], self.identity.nostr.pubkey_hex.lower())
        self.assertTrue(len(event["sig"]) == 128)  # 64-byte Schnorr signature in hex
        
        # Weryfikacja sygnatury Schnorra
        valid, msg = verify_nostr_seal_event(event)
        self.assertTrue(valid, f"Weryfikacja nie powiodła się: {msg}")
        
        # Próba ze sfałszowanym contentem
        tampered_event = dict(event)
        tampered_event["content"] = "Sfałszowana zawartość"
        valid_tampered, _ = verify_nostr_seal_event(tampered_event)
        self.assertFalse(valid_tampered)

    def test_hwi_engine_availability_and_fallback(self):
        """Weryfikuje, że hwi_engine poprawnie obsługuje obecność lub brak biblioteki HWI."""
        avail = hwi_engine.is_hwi_available()
        self.assertIsInstance(avail, bool)
        
        devices = hwi_engine.enumerate_hardware_devices()
        self.assertIsInstance(devices, list)

if __name__ == "__main__":
    unittest.main()
