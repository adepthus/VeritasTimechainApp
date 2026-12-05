# -*- coding: utf-8 -*-
"""Regression tests for the 2026-08 security patches (defensive only)."""
import json
import os
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from identity_engine import VeritasIdentityManager, VeritasSovereignIdentity
from timestamp_engine import (
    public_chain_apis_allowed,
    resolve_bitcoin_rpc_credentials,
    fetch_chain_tip_via_rpc,
    validate_rpc_transport_security,
)
from sign_and_broadcast import (
    DEFAULT_SRC_PUB,
    HWIChangeError,
    resolve_hwi_change_pubkey,
    build_hwi_psbt,
    DEFAULT_TXID_HEX,
    DEFAULT_VOUT,
    DEFAULT_UTXO_VALUE,
    DEFAULT_FEE,
    DEFAULT_PAYLOAD,
)

TEST_MNEMONIC = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
BIP86_ACCOUNT_XPUB = (
    "xpub6BgBgsespWvERF3LHQu6CnqdvfEvtMcQjYrcRzx53QJjSxarj2afYWcLteoGVky7D3UKDP9QyrLprQ3VCECoY49yfdDEHGCtMMj92pReUsQ"
)


class TestPublicApiPolicy(unittest.TestCase):
    def test_custom_node_blocks_public_apis(self):
        """Po cutoverze mempoole L1-A/L1-B zostają jako telemetria (edukacja, nie lock)."""
        # Przed cutoverem: public OK. Po cutoverze: OFF, chyba że opt-in.
        self.assertTrue(public_chain_apis_allowed(True, False))
        self.assertFalse(public_chain_apis_allowed(True, True))
        self.assertFalse(public_chain_apis_allowed(False, True))
        self.assertTrue(public_chain_apis_allowed(False, False))
        self.assertTrue(public_chain_apis_allowed(False, True, True))

    def test_credentials_fall_back_to_core_rpc(self):
        url, user, pw = resolve_bitcoin_rpc_credentials({
            "custom_node_url": "",
            "custom_node_user": "",
            "custom_node_pass": "",
            "bitcoin_core_rpc_url": "http://127.0.0.1:8332",
            "bitcoin_core_rpc_user": "alice",
            "bitcoin_core_rpc_pass": "secret",
        })
        self.assertEqual(url, "http://127.0.0.1:8332")
        self.assertEqual(user, "alice")
        self.assertEqual(pw, "secret")

    def test_rpc_tip_never_calls_mempool(self):
        gets = []

        def fake_get(url, **kwargs):
            gets.append(url)
            raise AssertionError("public GET must not run for custom-node RPC")

        def fake_post(url, **kwargs):
            method = (kwargs.get("json") or {}).get("method")
            class RR:
                status_code = 200
                def raise_for_status(self):
                    return None
                def json(self_inner):
                    if method == "getblockcount":
                        return {"result": 900000, "error": None}
                    if method == "getbestblockhash":
                        return {"result": "ab" * 32, "error": None}
                    if method == "estimatesmartfee":
                        return {"result": {"feerate": 0.00015}, "error": None}
                    return {"result": None, "error": None}
            return RR()

        with patch("requests.get", fake_get), patch("requests.post", fake_post), \
                patch("requests.Session.get", lambda self, url, **kw: fake_get(url, **kw)), \
                patch("requests.Session.post", lambda self, url, **kw: fake_post(url, **kw)):
            tip = fetch_chain_tip_via_rpc("http://127.0.0.1:8332", "u", "p")
        self.assertEqual(tip["height"], 900000)
        self.assertEqual(len(gets), 0)
        self.assertTrue(validate_rpc_transport_security("http://127.0.0.1:8332"))
        self.assertFalse(validate_rpc_transport_security("http://example.com:8332"))


class TestPlaintextIdentityRejected(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="veritas_plain_ident_")
        self.original_dir = VeritasIdentityManager.IDENTITIES_DIR
        VeritasIdentityManager.IDENTITIES_DIR = self.test_dir

    def tearDown(self):
        VeritasIdentityManager.IDENTITIES_DIR = self.original_dir
        import shutil
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_plaintext_json_with_mnemonic_is_not_loaded(self):
        path = os.path.join(self.test_dir, "leaky.tcidentity")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"name": "Leaked", "mnemonic": TEST_MNEMONIC}, f)
        loaded = VeritasIdentityManager.load_all_identities()
        self.assertEqual(loaded, [])

    def test_nsec_is_derived_not_stored(self):
        ident = VeritasSovereignIdentity("Alice", TEST_MNEMONIC)
        self.assertNotIn("nsec", ident.nostr.__dict__)
        self.assertTrue(ident.nostr.nsec.startswith("nsec1"))
        exported = ident.to_dict(include_private=True)
        self.assertTrue(exported["nostr"]["nsec"].startswith("nsec1"))
        public = ident.to_dict(include_private=False)
        self.assertNotIn("nsec", public["nostr"])


class TestTimeImportSmoke(unittest.TestCase):
    def test_module_exports_time(self):
        import timechain_config
        self.assertTrue(hasattr(timechain_config, "time"))
        self.assertTrue(callable(timechain_config.time.sleep))

    def test_save_does_not_nameerror(self):
        import timechain_config
        cm = timechain_config.ConfigManager.__new__(timechain_config.ConfigManager)
        cm.config_path = os.path.join(tempfile.mkdtemp(), "cfg.json")
        cm._config_lock = threading.Lock()
        cm.config = {"version": "test", "glyph_profiles": []}
        cm.save({"version": "test", "glyph_profiles": []})
        self.assertTrue(os.path.exists(cm.config_path))


class TestHWIChangeRefusesDefault(unittest.TestCase):
    def test_empty_xpub_refuses_without_default(self):
        with self.assertRaises(HWIChangeError):
            resolve_hwi_change_pubkey("")
        with self.assertRaises(HWIChangeError):
            build_hwi_psbt(
                DEFAULT_PAYLOAD, "", "deadbeef",
                DEFAULT_TXID_HEX, DEFAULT_VOUT, DEFAULT_UTXO_VALUE, DEFAULT_FEE,
            )

    def test_derived_change_is_not_test_vector(self):
        change = resolve_hwi_change_pubkey(BIP86_ACCOUNT_XPUB)
        self.assertEqual(len(change), 64)
        self.assertNotEqual(change.lower(), DEFAULT_SRC_PUB.lower())
        psbt_obj, b64, change_hex = build_hwi_psbt(
            DEFAULT_PAYLOAD, BIP86_ACCOUNT_XPUB, "a7bea80d",
            DEFAULT_TXID_HEX, DEFAULT_VOUT, DEFAULT_UTXO_VALUE, DEFAULT_FEE,
        )
        self.assertNotEqual(change_hex.lower(), DEFAULT_SRC_PUB.lower())
        self.assertIsNotNone(psbt_obj.inputs[0].witness_utxo)
        self.assertTrue(len(b64) > 20)


class TestNewKekFailsClosed(unittest.TestCase):
    def test_create_identity_does_not_use_legacy_when_keyfile_blocked(self):
        test_dir = tempfile.mkdtemp(prefix="veritas_kek_")
        original = VeritasIdentityManager.IDENTITIES_DIR
        VeritasIdentityManager.IDENTITIES_DIR = test_dir
        try:
            def boom(*args, **kwargs):
                raise OSError("simulated keyfile denial")
            with patch.object(VeritasIdentityManager, "_get_auto_passphrase", side_effect=RuntimeError("fail-closed")):
                with self.assertRaises(RuntimeError):
                    VeritasIdentityManager.create_identity("Blocked", TEST_MNEMONIC)
            self.assertEqual(os.listdir(test_dir), [])
        finally:
            VeritasIdentityManager.IDENTITIES_DIR = original
            import shutil
            shutil.rmtree(test_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
