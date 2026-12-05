# -*- coding: utf-8 -*-
"""
Testy regresyjne dla hwi_engine.py — weryfikacja poprawności API.
Używa mock-obiektów imitujących rzeczywiste hwilib.key.ExtendedKey i hwilib.psbt.PSBT.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hwi_engine import derive_bip86_taproot_xpub, sign_psbt_with_hardware_wallet


class MockExtendedKey:
    """Mock hwilib.key.ExtendedKey — NIE ma __str__ w __dict__ (jak prawdziwy)."""

    def __init__(self, xpub_str):
        self._xpub = xpub_str

    def to_string(self):
        return self._xpub

    # Celowo NIE definiujemy __str__, żeby test złapał użycie str() zamiast to_string()


class MockPSBTInput:
    """Mock hwilib.psbt.PSBTInput."""

    def __init__(self, final_script_witness=None, final_script_sig=None):
        self.final_script_witness = final_script_witness
        self.final_script_sig = final_script_sig


class MockPSBT:
    """Mock hwilib.psbt.PSBT."""

    def __init__(self):
        self.inputs = []
        self._serialized = None

    def deserialize(self, b64_str):
        self._serialized = b64_str

    def serialize(self):
        return self._serialized or "signed_psbt_base64"


class MockHWIClient:
    """Mock klienta HWI zwracający obiekty o kształcie zgodnym z prawdziwym API."""

    def __init__(self, xpub_str="xpub6CUGRUo...", signed_psbt_b64="signed_base64",
                 complete_inputs=True):
        self._xpub_str = xpub_str
        self._signed_psbt_b64 = signed_psbt_b64
        self._complete_inputs = complete_inputs
        self._sign_tx_received_type = None

    def get_pubkey_at_path(self, path):
        """Zwraca MockExtendedKey (nie dict, nie string)."""
        return MockExtendedKey(self._xpub_str)

    def get_master_fingerprint(self):
        return bytes.fromhex("deadbeef")

    def sign_tx(self, psbt_obj):
        """Rejestruje typ otrzymanego argumentu i zwraca MockPSBT."""
        self._sign_tx_received_type = type(psbt_obj).__name__
        result = MockPSBT()
        result._serialized = self._signed_psbt_b64
        if self._complete_inputs:
            result.inputs = [MockPSBTInput(final_script_witness=b'\x01\x02')]
        else:
            result.inputs = [MockPSBTInput()]
        return result


class TestHWIEngineRegression(unittest.TestCase):
    """Testy regresyjne dla hwi_engine.py — empirycznie zweryfikowane mechanizmy."""

    def test_derive_xpub_uses_to_string_not_str(self):
        """
        🔴 REGRESJA: get_pubkey_at_path() zwraca ExtendedKey bez __str__.
        Kod MUSI użyć .to_string(), nie str().
        str(MockExtendedKey) dałby '<MockExtendedKey object at 0x...>'.
        """
        expected_xpub = "xpub6CUGRUonZSQ4TWtTMmzXdrXDtypWKiKrhko4egpiMZbpiaQL2jkwSB1icqYh2cfDfVxdx4df189oLKnC5fSwqPfgyP3hooxujYzAu3fDVmz"
        client = MockHWIClient(xpub_str=expected_xpub)

        result = derive_bip86_taproot_xpub(client, "m/86h/0h/0h")

        self.assertEqual(result["xpub"], expected_xpub,
                         f"REGRESJA: xpub powinien być '{expected_xpub}', "
                         f"a jest '{result['xpub']}'. "
                         f"Prawdopodobnie użyto str() zamiast to_string().")
        self.assertEqual(result["path"], "m/86h/0h/0h")
        self.assertEqual(result["master_fingerprint"], "deadbeef")

    def test_derive_xpub_handles_dict_response(self):
        """Weryfikuje że dict response (starsze API) też działa."""

        class DictClient(MockHWIClient):
            def get_pubkey_at_path(self, path):
                return {"xpub": "xpub_from_dict"}

        client = DictClient()
        result = derive_bip86_taproot_xpub(client, "m/86h/0h/0h")
        self.assertEqual(result["xpub"], "xpub_from_dict")

    def test_derive_xpub_rejects_unknown_type(self):
        """Weryfikuje że nieznany typ rzuca TypeError (nie ciche '<object at 0x>')."""

        class BadClient(MockHWIClient):
            def get_pubkey_at_path(self, path):
                return 42  # int — nie dict, nie ExtendedKey

        client = BadClient()
        with self.assertRaises(TypeError):
            derive_bip86_taproot_xpub(client, "m/86h/0h/0h")

    def test_sign_psbt_complete_with_witnesses(self):
        """
        🔴 REGRESJA: sign_tx() zwraca PSBT object, nie dict.
        complete=True tylko gdy WSZYSTKIE inputy mają final_script_witness.
        """
        client = MockHWIClient(
            signed_psbt_b64="signed_complete_psbt",
            complete_inputs=True
        )

        # Patch HWI_PSBT to use our mock
        import hwi_engine
        original_psbt = hwi_engine.HWI_PSBT
        hwi_engine.HWI_PSBT = MockPSBT
        try:
            result = sign_psbt_with_hardware_wallet(client, "raw_psbt_base64", inspection_approved=True)
        finally:
            hwi_engine.HWI_PSBT = original_psbt

        self.assertEqual(result["signed_psbt"], "signed_complete_psbt")
        self.assertTrue(result["complete"],
                        "REGRESJA: complete powinno być True gdy final_script_witness jest obecny")

    def test_sign_psbt_incomplete_without_witnesses(self):
        """complete=False gdy brak final_script_witness na wejściach."""
        client = MockHWIClient(
            signed_psbt_b64="signed_incomplete_psbt",
            complete_inputs=False
        )

        import hwi_engine
        original_psbt = hwi_engine.HWI_PSBT
        hwi_engine.HWI_PSBT = MockPSBT
        try:
            result = sign_psbt_with_hardware_wallet(client, "raw_psbt_base64", inspection_approved=True)
        finally:
            hwi_engine.HWI_PSBT = original_psbt

        self.assertFalse(result["complete"],
                         "REGRESJA: complete powinno być False gdy brak final_script_witness")

    def test_sign_psbt_incomplete_with_empty_witness_object(self):
        """complete=False gdy final_script_witness to obiekt z is_null() == True."""
        class MockEmptyWitness:
            def is_null(self):
                return True

        class MockEmptyWitnessClient(MockHWIClient):
            def sign_tx(self, psbt_obj):
                result = MockPSBT()
                result._serialized = "signed_incomplete_b64"
                result.inputs = [MockPSBTInput(final_script_witness=MockEmptyWitness())]
                return result

        client = MockEmptyWitnessClient()
        import hwi_engine
        original_psbt = hwi_engine.HWI_PSBT
        hwi_engine.HWI_PSBT = MockPSBT
        try:
            result = sign_psbt_with_hardware_wallet(client, "raw_psbt_base64", inspection_approved=True)
        finally:
            hwi_engine.HWI_PSBT = original_psbt

        self.assertFalse(result["complete"],
                         "REGRESJA: complete powinno być False gdy witness.is_null() == True")


if __name__ == "__main__":
    unittest.main()

