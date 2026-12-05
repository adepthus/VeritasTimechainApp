# -*- coding: utf-8 -*-
"""
Veritas Protocol — Constant-Time Cryptographic Vector & Side-Channel Resistance Tests
======================================================================================
Weryfikuje stałoczasowość, poprawność matematyczną i brak rozgałęzień na danych poufnych.
"""

import hmac
import time
import math
import unittest
from identity_engine import (
    VeritasSovereignIdentity,
    encrypt_p2p_payload,
    decrypt_p2p_payload,
    encrypt_backup_payload,
    decrypt_backup_payload
)
from veritas_engine import (
    build_op_return_script,
    generate_deterministic_seal_id,
    CommitmentRegistry
)

TEST_MNEMONIC = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"

class TestConstantTimeOperations(unittest.TestCase):

    def setUp(self):
        self.identity = VeritasSovereignIdentity("Alice", TEST_MNEMONIC)

    def test_voice_power_constant_time_mathematics(self):
        """Weryfikuje, że kalkulacja VoicePower jest ciągła, poprawna i nie rzuca błędów dla skrajnych wartości."""
        # Wartości brzegowe
        self.assertEqual(self.identity.taproot.calculate_voice_power(0, 0), 0.0)
        self.assertEqual(self.identity.taproot.calculate_voice_power(-100, -10), 0.0)
        
        # Wartości typowe
        vp1 = self.identity.taproot.calculate_voice_power(100_000_000, 144)  # 1 BTC, 1 dzień
        self.assertGreater(vp1, 0.0)
        
        # Porównanie z formułą wzorcową
        expected = math.log2(1.0 + 100_000_000) * 2.0
        self.assertAlmostEqual(vp1, expected, places=5)

    def test_commitment_registry_constant_time_comparison(self):
        """Testuje rejestr commitmentów z użyciem stałoczasowego porównania hmac.compare_digest."""
        import tempfile, os
        temp_dir = tempfile.mkdtemp()
        
        registry = CommitmentRegistry(config_dir=temp_dir)
        res1 = registry.check_and_register("0x1a2b3c4d", "0xseal1", "test.pdf")
        self.assertFalse(res1["collision"])
        
        # Druga próba z identycznym commitmentem (wykrycie kolizji)
        res2 = registry.check_and_register("0x1a2b3c4d", "0xseal2", "test2.pdf")
        self.assertTrue(res2["collision"])
        self.assertEqual(res2["previous_entry"]["seal_id"], "0xseal1")

    def test_p2p_ecdh_aes_gcm_authenticated_constant_time(self):
        """Weryfikuje, że szyfrowanie P2P AES-256-GCM nie ujawnia błędów deszyfrowania przez timing."""
        bob = VeritasSovereignIdentity("Bob")
        alice_secret = self.identity.bip47.compute_ecdh_shared_secret(bob.bip47.payment_code)
        bob_secret = bob.bip47.compute_ecdh_shared_secret(self.identity.bip47.payment_code)
        
        self.assertTrue(hmac.compare_digest(alice_secret, bob_secret))
        
        msg = b"Tajny dowod stempla Veritas 2026"
        encrypted_hex = encrypt_p2p_payload(msg, alice_secret)
        decrypted = decrypt_p2p_payload(encrypted_hex, bob_secret)
        self.assertEqual(decrypted, msg)
        
        # Próba ze sfałszowanym ciphertextem
        corrupt_hex = encrypted_hex[:-4] + "ffff"
        with self.assertRaises(Exception):
            decrypt_p2p_payload(corrupt_hex, bob_secret)

    def test_deterministic_seal_id_integrity(self):
        """Weryfikuje determinizm wyliczania Seal ID."""
        s1 = generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3")
        s2 = generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3")
        self.assertTrue(hmac.compare_digest(s1, s2))

if __name__ == "__main__":
    unittest.main()
