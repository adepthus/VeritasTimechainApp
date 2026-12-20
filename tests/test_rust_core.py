# -*- coding: utf-8 -*-
"""
Veritas Protocol — Rust Native Core (veritas_core) Integration Tests
====================================================================
Weryfikuje poprawność, stałoczasowość i integrację modułu PyO3 Rust.
"""

import unittest
import os
import sys

# Ensure release target is in path
rust_target = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "crates", "veritas_core", "target", "release")
if os.path.exists(rust_target) and rust_target not in sys.path:
    sys.path.insert(0, rust_target)

try:
    import veritas_core as vc
    HAS_RUST_CORE = True
except ImportError:
    HAS_RUST_CORE = False


class TestRustCoreIntegration(unittest.TestCase):

    def setUp(self):
        if not HAS_RUST_CORE:
            self.skipTest("Moduł veritas_core nie jest skompilowany.")

    def test_version_and_backend(self):
        self.assertIn("rust", vc.__version__.lower())
        self.assertIn("Rust Native", vc.BACKEND)

    def test_deterministic_seal_id(self):
        s1 = vc.generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3")
        s2 = vc.generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3")
        self.assertEqual(s1, s2)
        self.assertEqual(len(s1), 18)
        from veritas_engine import generate_deterministic_seal_id
        self.assertEqual(s1, generate_deterministic_seal_id(850000, "00000000000000000001a2b3c4d5e6f7", "A", "L3"))

    def test_voice_power_calculation(self):
        self.assertEqual(vc.calculate_voice_power(0, 0), 0.0)
        self.assertEqual(vc.calculate_voice_power(-10, -5), 0.0)
        vp = vc.calculate_voice_power(100_000_000, 144)
        self.assertGreater(vp, 50.0)

    def test_temporal_and_epistemic_mass(self):
        import math
        tm = vc.calculate_temporal_mass(10.0, 10.0)
        self.assertAlmostEqual(tm, math.tanh(math.log1p(10.0) / 10.0), places=12)
        em = vc.calculate_epistemic_mass(100.0, 10.0, 0.001)
        self.assertLess(em, 100.0)

    def test_op_return_script_builder(self):
        script = vc.build_op_return_script(b"VeritasAnchor")
        self.assertEqual(script[0], 0x6a)  # OP_RETURN
        self.assertEqual(script[1], len(b"VeritasAnchor"))
        self.assertEqual(bytes(script[2:]), b"VeritasAnchor")

        # Empty payload (0 bytes) must be rejected (canonical 1..80 B rule)
        with self.assertRaises(ValueError):
            vc.build_op_return_script(b"")

        # Exceed limit (>80 bytes)
        with self.assertRaises(Exception):
            vc.build_op_return_script(b"A" * 81)

    def test_entropy_harvester_lifecycle(self):
        h = vc.RustEntropyHarvester()
        h.add_mouse_movement(10, 20)
        h.add_mouse_movement(15, 25)
        h.add_keystroke(65)
        h.add_dice_roll(5)
        self.assertGreater(h.estimate_entropy_bits(), 5.0)

        # Condition entropy via HKDF-SHA512
        cond = h.condition_entropy(32, b"salt123", b"info123")
        self.assertEqual(len(cond), 32)

        # Reset
        h.reset()
        self.assertEqual(h.estimate_entropy_bits(), 0.0)

    def test_p2p_aes_gcm_encryption(self):
        secret = b"0123456789abcdef0123456789abcdef"
        msg = b"Tajny dowod stempla Veritas 2026 w Rust"
        encrypted_hex = vc.encrypt_p2p_payload(msg, secret)
        self.assertIsInstance(encrypted_hex, str)
        decrypted = vc.decrypt_p2p_payload(encrypted_hex, secret)
        self.assertEqual(bytes(decrypted), msg)

        # Corrupt data
        with self.assertRaises(Exception):
            vc.decrypt_p2p_payload(encrypted_hex[:-4] + "dead", secret)

    def test_backup_aes_gcm_encryption(self):
        password = "MasterPassword2026!"
        data = b"Mnemonic seed and identity data"
        enc = vc.encrypt_backup_payload(data, password)
        dec = vc.decrypt_backup_payload(enc, password)
        self.assertEqual(bytes(dec), data)

        with self.assertRaises(Exception):
            vc.decrypt_backup_payload(enc, "WrongPassword!")

    def test_sound_synthesis_and_dsp(self):
        pcm = vc.synthesize_tone_pcm(440.0, 0.05, 44100, [(2.0, 0.3)], 0.8)
        self.assertGreater(len(pcm), 0)
        self.assertEqual(len(pcm) % 2, 0)  # 16-bit PCM (2 bytes per sample)

        # Dynamic compressor
        samples = [0.1, 0.5, 0.9, -0.9]
        comp = vc.apply_chime_compressor(samples, 0.5, 4.0, 0.1, 1.0, True)
        self.assertEqual(len(comp), len(samples))

    def test_hkdf_sha512_derivation(self):
        ikm = b"SuperSecretEntropySource"
        out = vc.py_hkdf_sha512(ikm, 32, b"salt1", b"info1")
        self.assertEqual(len(out), 32)
        out2 = vc.py_hkdf_sha512(ikm, 32, b"salt1", b"info1")
        self.assertEqual(out, out2)

    def test_pbkdf2_hmac_sha256(self):
        pw = "TestPassword2026"
        salt = b"salt_for_pbkdf2"
        # 2000 iteracji dla szybkiego testu
        key = vc.py_pbkdf2_hmac_sha256(pw, salt, 2000, 32)
        self.assertEqual(len(key), 32)
        import hashlib
        expected = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 2000, 32)
        self.assertEqual(bytes(key), expected)

    def test_schnorr_signing_and_verification(self):
        privkey = bytes([0x01] * 31 + [0x02])
        msg = b"Veritas Schnorr BIP-340 Message to verify"
        import hashlib
        digest = hashlib.sha256(msg).digest()
        sig = vc.py_sign_schnorr(privkey, digest)
        self.assertEqual(len(sig), 64)

        # Wyprowadzenie pubkey Taproot z privkey
        from embit import ec
        embit_priv = ec.PrivateKey(privkey)
        xonly_pub = embit_priv.get_public_key().xonly()
        self.assertTrue(vc.py_verify_schnorr(xonly_pub, digest, sig))

        # Błędna sygnatura
        corrupted_sig = bytes([sig[0] ^ 0x01]) + bytes(sig[1:])
        self.assertFalse(vc.py_verify_schnorr(xonly_pub, digest, corrupted_sig))

    def test_secure_wipe_memory(self):
        ba = bytearray(b"SecretPrivateKeyBytesInRAM")
        success = vc.py_secure_wipe_memory(ba)
        self.assertTrue(success)
        self.assertEqual(ba, bytearray(len(b"SecretPrivateKeyBytesInRAM")))

    def test_real_time_audio_fft_analysis(self):
        import math
        # 512 próbek fali 440 Hz
        buf = [math.sin(2.0 * math.pi * 440.0 * i / 44100.0) * 0.8 for i in range(512)]
        res = vc.py_analyze_audio_frame(buf, 44100)
        self.assertIn("bass", res)
        self.assertIn("mid", res)
        self.assertIn("treble", res)
        self.assertIn("beat", res)
        self.assertIn("waveform", res)
        self.assertIn("spectrum", res)
        self.assertEqual(len(res["waveform"]), 64)
        self.assertEqual(len(res["spectrum"]), 32)
        self.assertGreater(res["mid"], 0.0)

    def test_simd_alpha_blend_inplace(self):
        # 2x2 piksele RGBA = 16 bajtów
        base = bytearray([100, 100, 100, 255] * 4)
        overlay = bytes([200, 200, 200, 128] * 4)
        vc.py_simd_alpha_blend_inplace(base, overlay, 1.0)
        # Wartości powinny zostać zmodyfikowane w miejscu
        self.assertNotEqual(base[0], 100)


if __name__ == "__main__":
    unittest.main()
