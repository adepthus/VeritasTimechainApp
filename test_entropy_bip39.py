# -*- coding: utf-8 -*-
"""
Veritas Protocol — Unit Tests for Entropy Harvester & BIP39 Engine
===================================================================
Testy jednostkowe sprawdzające poprawnośćzbierania entropii, walidację BIP39,
obsługę własnych słów Passphrase (25. słowa) oraz tworzenia tożsamości.
"""

import os
import sys
import unittest
import shutil
import tempfile

from entropy_engine import VeritasEntropyHarvester, hkdf_sha512
from bip39_engine import (
    validate_mnemonic, derive_seed_from_mnemonic, entropy_to_mnemonic,
    get_bip39_wordlist, validate_word, get_word_suggestions
)
from identity_engine import VeritasSovereignIdentity, VeritasIdentityManager


class TestEntropyEngine(unittest.TestCase):

    def test_harvester_mouse_and_keyboard(self):
        harvester = VeritasEntropyHarvester()
        self.assertEqual(harvester.get_estimated_entropy_bits(), 0.0)

        # Dodawanie ruchów myszy
        for i in range(50):
            harvester.add_mouse_movement(10 + i * 2, 20 + i * 3)

        bits_after_mouse = harvester.get_estimated_entropy_bits()
        self.assertGreater(bits_after_mouse, 0)
        self.assertEqual(harvester.mouse_event_count, 50)

        # Dodawanie pisania na klawiaturze
        for char in "veritas_entropy_key_test_1234567890":
            harvester.add_keystroke(ord(char), char)

        bits_after_kbd = harvester.get_estimated_entropy_bits()
        self.assertGreater(bits_after_kbd, bits_after_mouse)

        # Dodawanie rzutów kością
        self.assertTrue(harvester.add_dice_roll(6))
        self.assertTrue(harvester.add_dice_roll(1))
        self.assertFalse(harvester.add_dice_roll(7))  # Nieprawidłowy rzut

        # Finalizacja entropii HKDF-SHA512
        final_bytes = harvester.finalize_entropy(32)
        self.assertEqual(len(final_bytes), 32)
        self.assertIsInstance(final_bytes, bytes)

    def test_hkdf_sha512_determinism(self):
        ikm = b"test_input_key_material_123456"
        salt = b"test_salt_654321"
        out1 = hkdf_sha512(ikm, 32, salt=salt, info=b"info1")
        out2 = hkdf_sha512(ikm, 32, salt=salt, info=b"info1")
        out3 = hkdf_sha512(ikm, 32, salt=salt, info=b"info2")

        self.assertEqual(out1, out2)
        self.assertNotEqual(out1, out3)


class TestBIP39Engine(unittest.TestCase):

    def test_bip39_wordlist_and_suggestions(self):
        wordlist = get_bip39_wordlist()
        self.assertEqual(len(wordlist), 2048)
        self.assertTrue(validate_word("abandon"))
        self.assertFalse(validate_word("nieistnieje123"))

        suggestions = get_word_suggestions("ab", 5)
        self.assertTrue(any(w.startswith("ab") for w in suggestions))

    def test_entropy_to_mnemonic_lengths(self):
        m12 = entropy_to_mnemonic(os.urandom(16))
        self.assertEqual(len(m12.split()), 12)

        m24 = entropy_to_mnemonic(os.urandom(32))
        self.assertEqual(len(m24.split()), 24)

        is_valid = validate_mnemonic(m24)
        self.assertTrue(is_valid)
        self.assertEqual(len(m24.split()), 24)

    def test_bip39_passphrase_derivation(self):
        mnemonic = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
        is_valid = validate_mnemonic(mnemonic)
        self.assertTrue(is_valid)

        seed_no_passphrase = derive_seed_from_mnemonic(mnemonic, passphrase="")
        seed_with_passphrase = derive_seed_from_mnemonic(mnemonic, passphrase="my_secret_25th_word")
        seed_different_passphrase = derive_seed_from_mnemonic(mnemonic, passphrase="another_passphrase")

        self.assertEqual(len(seed_no_passphrase), 64)
        self.assertEqual(len(seed_with_passphrase), 64)

        # Różne passphrase tworzą zupełnie inne seedy kryptograficzne!
        self.assertNotEqual(seed_no_passphrase, seed_with_passphrase)
        self.assertNotEqual(seed_with_passphrase, seed_different_passphrase)


class TestSovereignIdentityWithPassphrase(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="veritas_passphrase_test_")
        VeritasIdentityManager.IDENTITIES_DIR = self.test_dir

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_identity_with_bip39_passphrase(self):
        mnemonic = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
        passphrase = "tajne_haslo_suwerena"

        ident1 = VeritasSovereignIdentity("Test Sovereignty", mnemonic, passphrase=passphrase)
        ident2 = VeritasSovereignIdentity("Test Standard", mnemonic, passphrase="")

        self.assertTrue(ident1.to_dict(include_private=True)["has_bip39_passphrase"])
        self.assertEqual(ident1.to_dict(include_private=True)["bip39_passphrase"], passphrase)

        # Adresy i klucze różnią się z powodu passphrase!
        self.assertNotEqual(ident1.bip47.payment_code, ident2.bip47.payment_code)
        self.assertNotEqual(ident1.nostr.npub, ident2.nostr.npub)
        self.assertNotEqual(ident1.taproot.address, ident2.taproot.address)

        # Zapis i ponowny odczyt z dysku z szyfrowaniem
        storage_pw = "lokalne_haslo_dysku_123"
        VeritasIdentityManager.create_identity(
            "Test Sovereignty",
            mnemonic_phrase=mnemonic,
            passphrase=passphrase,
            storage_passphrase=storage_pw
        )

        loaded_list = VeritasIdentityManager.load_all_identities(storage_passphrase=storage_pw)
        self.assertEqual(len(loaded_list), 1)
        loaded = loaded_list[0]

        self.assertEqual(loaded.identity_name, "Test Sovereignty")
        self.assertEqual(loaded.passphrase, passphrase)
        self.assertEqual(loaded.bip47.payment_code, ident1.bip47.payment_code)


if __name__ == "__main__":
    unittest.main()
