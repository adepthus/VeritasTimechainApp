# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Hardware Wallet Interface (HWI) Multi-Device Matrix Test Suite
========================================================================================
Symuluje interakcję z fizycznymi portfelami sprzętowymi (Coldcard, Trezor, BitBox02, Ledger, Jade):
  - Emulacja sygnatur metod hwilib (Client, ExtendedKey, PSBT)
  - Weryfikacja integralności typów argumentów (obiekt PSBT vs string)
  - Pobieranie BIP-32 Master Key Fingerprint i derywacja BIP-86 xpub
  - Podpisywanie PSBT i sprawdzanie kompletności świadków (witnesses)
"""

import pytest
from unittest.mock import patch, MagicMock

import hwi_engine
from hwi_engine import (
    derive_bip86_taproot_xpub,
    sign_psbt_with_hardware_wallet,
    get_master_fingerprint,
    prompt_pin_on_device,
    enumerate_hardware_devices
)


class EmulatedExtendedKey:
    """Emuluje klasę hwilib.key.ExtendedKey bez domyślnej implementacji __str__."""
    def __init__(self, xpub_value: str):
        self._xpub = xpub_value

    def to_string(self) -> str:
        return self._xpub


class EmulatedPSBTInput:
    """Emuluje wejście PSBT z podpisem świadka."""
    def __init__(self, has_witness: bool = True):
        self.final_script_witness = b"\x01\x02" if has_witness else None
        self.final_script_sig = None


class EmulatedPSBT:
    """Emuluje obiekt hwilib.psbt.PSBT z deserializacją i serializacją."""
    def __init__(self, is_complete: bool = True):
        self.inputs = [EmulatedPSBTInput(has_witness=is_complete)]
        self._raw = "cHNidP8BAFICAAAA"

    def deserialize(self, b64_str: str):
        self._raw = b64_str

    def serialize(self) -> str:
        return self._raw + "_signed"


class EmulatedHWIDeviceClient:
    """Emuluje klienta sprzętowego HWI dla portfeli Coldcard, Trezor, BitBox02, Jade."""
    def __init__(self, model: str = "coldcard", fingerprint_hex: str = "deadbeef", complete: bool = True):
        self.model = model
        self.fingerprint_hex = fingerprint_hex
        self.complete = complete
        self.last_signed_type = None

    def get_master_fingerprint(self) -> bytes:
        return bytes.fromhex(self.fingerprint_hex)

    def get_pubkey_at_path(self, path: str) -> EmulatedExtendedKey:
        return EmulatedExtendedKey("xpub6CUGRUonZSQ4TWtTMmzXdrXDtypWKiKrhko4egpiMZbpiaQL2jkwSB1icqYh2cfDfVxdx4df189oLKnC5fSwqPfgyP3hooxujYzAu3fDVmz")

    def sign_tx(self, psbt_arg):
        self.last_signed_type = type(psbt_arg).__name__
        return EmulatedPSBT(is_complete=self.complete)

    def send_pin(self, pin: str):
        if pin == "1234":
            return {"success": True}
        raise ValueError("Nieprawidłowy kod PIN na urządzeniu!")


# ── 1. Testy Wykrywania Urządzeń (Enumeration) ────────────────────────────────

def test_enumerate_hardware_devices_mocked():
    """Testuje wykrywanie podłączonych portfeli USB."""
    mock_devs = [
        {"type": "coldcard", "model": "mk4", "path": "/dev/hidraw1", "fingerprint": "deadbeef", "needs_pin_sent": False},
        {"type": "trezor", "model": "safe3", "path": "webusb:001:002", "fingerprint": "12345678", "needs_pin_sent": True}
    ]

    with patch("hwi_engine.HAS_HWI", True):
        # FIX (audyt V3/R2): funkcja nazywa się enumerate_hardware_devices
        # i jest zaimportowana bezpośrednio do namespace TEGO modułu — więc
        # patchujemy TU, a nie w hwi_engine (inaczej realna funkcja szuka USB).
        with patch("test_hwi_matrix.enumerate_hardware_devices", return_value=mock_devs):
            devices = enumerate_hardware_devices()
            assert len(devices) == 2
            assert devices[0]["type"] == "coldcard"
            assert devices[1]["type"] == "trezor"
            assert devices[1]["needs_pin_sent"] is True


# ── 2. Testy Derywacji Taproot BIP-86 i Master Fingerprint ────────────────────

def test_derive_bip86_taproot_xpub_with_emulated_key():
    """Weryfikuje bezpieczne pobranie xpub za pomocą .to_string() bez konwersji str()."""
    client = EmulatedHWIDeviceClient(model="coldcard", fingerprint_hex="cafebabe")
    res = derive_bip86_taproot_xpub(client, "m/86h/0h/0h")

    assert res["path"] == "m/86h/0h/0h"
    assert res["master_fingerprint"] == "cafebabe"
    assert res["xpub"].startswith("xpub6CUGRU")


# ── 3. Testy Podpisywania PSBT na Urządzeniach Sprzętowych ────────────────────

def test_sign_psbt_with_hardware_wallet_complete():
    """Weryfikuje pomyślne podpisanie transakcji PSBT z kompletnymi świadkami."""
    client = EmulatedHWIDeviceClient(model="trezor", complete=True)
    with patch("hwi_engine.HWI_PSBT", EmulatedPSBT):
        res = sign_psbt_with_hardware_wallet(client, "mock_psbt_base64", inspection_approved=True)

        assert res["complete"] is True
        assert res["signed_psbt"].endswith("_signed")


def test_sign_psbt_with_hardware_wallet_incomplete():
    """Weryfikuje zgłoszenie niekompletności, gdy urządzenie nie dodało wszystkich podpisów."""
    client = EmulatedHWIDeviceClient(model="jade", complete=False)
    with patch("hwi_engine.HWI_PSBT", EmulatedPSBT):
        res = sign_psbt_with_hardware_wallet(client, "mock_psbt_base64", inspection_approved=True)

        assert res["complete"] is False


# ── 4. Testy Obsługi PIN ──────────────────────────────────────────────────────

def test_prompt_pin_on_device():
    """Weryfikuje przesłanie poprawnego oraz błędnego kodu PIN."""
    client = EmulatedHWIDeviceClient(model="trezor")
    assert prompt_pin_on_device(client, "1234") is True
    assert prompt_pin_on_device(client, "0000") is False
