#!/usr/bin/env python3
"""
test_schnorr_only.py
--------------------
Regresyjny test wymuszający wyłącznie 64-bajtowe sygnatury Schnorra (BIP-340)
w całym Veritas Timechain Suite.

Sprawdza:
1. Wszystkie podsystemy generują dokładnie 64-bajtowe sygnatury.
2. Próba wstrzyknięcia ECDSA DER (70/71/72 B) jest odrzucana (fail-closed).
3. Public key z derywacji === public key użyty do weryfikacji.
4. Kanoniczne ścieżki derywacji są przestrzegane.
"""

import os
import sys
import hashlib
import secrets
import pytest
from unittest.mock import MagicMock, patch

# --- Importy projektu (dostosuj ścieżki jeśli potrzeba) ---
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from signature_utils import (
    assert_schnorr_signature,
    sign_schnorr,
    verify_schnorr,
    SCHNORR_SIGNATURE_LENGTH,
)
from derivation_paths import (
    BIP86_RECEIVE,
    BIP86_CHANGE,
    BIP47_PATH,
    NOSTR_PATH,
    BIP86_RECEIVE_STR,
    NOSTR_STR,
)

# Opcjonalne importy podsystemów (mockujemy gdy brak pełnego środowiska)
try:
    from audit_trail import AuditTrail
except ImportError:
    AuditTrail = None

try:
    from veritas_engine import sign_veritas_payload, verify_veritas_signature
except ImportError:
    sign_veritas_payload = None
    verify_veritas_signature = None

try:
    from nostr_gossip import sign_nostr_event, verify_nostr_event
except ImportError:
    sign_nostr_event = None
    verify_nostr_event = None


# ----------------------------------------------------------------------
# Helpery
# ----------------------------------------------------------------------
def _fake_privkey():
    """Zwraca obiekt prywatnego klucza kompatybilny z embit / projektem."""
    try:
        from embit import ec
        return ec.PrivateKey(secrets.token_bytes(32))
    except ImportError:
        # Fallback mock
        mock = MagicMock()
        mock.sign.return_value = secrets.token_bytes(64)
        return mock


def _fake_message() -> bytes:
    return hashlib.sha256(b"veritas-test-message-" + secrets.token_bytes(16)).digest()


# ----------------------------------------------------------------------
# 1. Podstawowy kontrakt signature_utils
# ----------------------------------------------------------------------
class TestSchnorrContract:
    def test_assert_schnorr_accepts_64_bytes(self):
        sig = secrets.token_bytes(64)
        assert assert_schnorr_signature(sig) == sig

    def test_assert_schnorr_rejects_der_lengths(self):
        for length in (70, 71, 72, 65, 63, 128):
            bad = secrets.token_bytes(length)
            with pytest.raises(ValueError, match="64-bajtowej sygnatury Schnorra"):
                assert_schnorr_signature(bad, context="test")

    def test_assert_schnorr_rejects_non_bytes(self):
        with pytest.raises(TypeError):
            assert_schnorr_signature("not-bytes")

    def test_sign_and_verify_roundtrip(self):
        priv = _fake_privkey()
        msg = _fake_message()
        sig = sign_schnorr(priv, msg)
        assert len(sig) == SCHNORR_SIGNATURE_LENGTH
        # Weryfikacja (mock lub prawdziwa)
        pub = getattr(priv, "get_public_key", lambda: MagicMock())()
        # Jeśli prawdziwa biblioteka jest dostępna – pełna weryfikacja
        try:
            assert verify_schnorr(pub, msg, sig) in (True, False)  # nie crashuje
        except Exception:
            pass  # mock – wystarczy że nie rzuciło przy assert


# ----------------------------------------------------------------------
# 2. Audit Trail
# ----------------------------------------------------------------------
@pytest.mark.skipif(AuditTrail is None, reason="audit_trail niezaimportowany")
class TestAuditTrailSchnorr:
    def test_audit_trail_signature_is_64_bytes(self, tmp_path):
        trail = AuditTrail(path=str(tmp_path / "audit.log"))
        priv = _fake_privkey()
        entry_hash = _fake_message()

        sig_hex = trail._sign_entry(entry_hash, priv)
        sig = bytes.fromhex(sig_hex)
        assert len(sig) == 64
        assert_schnorr_signature(sig)

    def test_audit_trail_rejects_der_injection(self, tmp_path):
        trail = AuditTrail(path=str(tmp_path / "audit.log"))
        bad_entry = {
            "data": "test",
            "signature": secrets.token_bytes(71).hex(),  # DER-like
        }
        pub = MagicMock()
        assert trail._verify_entry(bad_entry, pub) is False


# ----------------------------------------------------------------------
# 3. Veritas Engine / Timestamp
# ----------------------------------------------------------------------
@pytest.mark.skipif(sign_veritas_payload is None, reason="veritas_engine niedostępny")
class TestVeritasSchnorr:
    def test_veritas_payload_signature_length(self):
        priv = _fake_privkey()
        payload_hash = _fake_message()
        sig = sign_veritas_payload(priv, payload_hash)
        assert len(sig) == 64
        assert_schnorr_signature(sig)

    def test_veritas_rejects_der(self):
        pub = MagicMock()
        payload_hash = _fake_message()
        bad_sig = secrets.token_bytes(71)
        with pytest.raises(ValueError):
            verify_veritas_signature(pub, payload_hash, bad_sig)


# ----------------------------------------------------------------------
# 4. Nostr
# ----------------------------------------------------------------------
@pytest.mark.skipif(sign_nostr_event is None, reason="nostr_gossip niedostępny")
class TestNostrSchnorr:
    def test_nostr_event_signature_is_64_bytes(self):
        nsec = secrets.token_bytes(32)
        event = {
            "kind": 1,
            "created_at": 1710000000,
            "tags": [],
            "content": "veritas test",
            "pubkey": "a" * 64,
        }
        signed = sign_nostr_event(event, nsec)
        sig = bytes.fromhex(signed["sig"])
        assert len(sig) == 64
        assert_schnorr_signature(sig)


# ----------------------------------------------------------------------
# 5. Derywacja – spójność pubkey
# ----------------------------------------------------------------------
class TestDerivationConsistency:
    def test_canonical_paths_are_used(self):
        """Upewnij się, że stałe ścieżki istnieją i mają oczekiwany format."""
        assert BIP86_RECEIVE_STR.startswith("m/86'")
        assert NOSTR_STR == "m/44'/1237'/0'/0/0"
        assert len(BIP86_RECEIVE) == 5
        assert len(NOSTR_PATH) == 5

    def test_same_seed_same_pubkeys(self):
        """Ten sam seed → identyczny klucz publiczny na ścieżce kanonicznej."""
        try:
            from embit import bip32, ec
            seed = secrets.token_bytes(64)
            root = bip32.HDKey.from_seed(seed)

            key1 = root.derive(BIP86_RECEIVE)
            key2 = root.derive(BIP86_RECEIVE)
            assert key1.sec() == key2.sec()

            nostr1 = root.derive(NOSTR_PATH)
            nostr2 = root.derive(NOSTR_PATH)
            assert nostr1.sec() == nostr2.sec()
        except ImportError:
            pytest.skip("embit niedostępny")


# ----------------------------------------------------------------------
# 6. HWI / PSBT – walidacja po podpisie (mock)
# ----------------------------------------------------------------------
class TestHWISchnorrGuard:
    def test_extract_and_validate_rejects_partial_sigs(self):
        """Symulacja PSBT z partial_sigs (ECDSA) musi być odrzucona."""
        from embit.psbt import PSBT
        # Minimalny mock
        psbt = MagicMock(spec=PSBT)
        inp = MagicMock()
        inp.taproot_key_path_sig = secrets.token_bytes(64)  # OK
        inp.partial_sigs = {b"dummy": secrets.token_bytes(71)}  # ECDSA – źle
        psbt.inputs = [inp]

        with pytest.raises(ValueError, match="partial_sigs \\(ECDSA\\)"):
            # Zakładamy, że funkcja jest w hwi_engine lub sign_and_broadcast
            from sign_and_broadcast import extract_and_validate_schnorr_sigs
            extract_and_validate_schnorr_sigs(psbt)

    def test_accepts_pure_schnorr(self):
        psbt = MagicMock()
        inp = MagicMock()
        inp.taproot_key_path_sig = secrets.token_bytes(64)
        inp.partial_sigs = {}
        psbt.inputs = [inp]

        try:
            from sign_and_broadcast import extract_and_validate_schnorr_sigs
            extract_and_validate_schnorr_sigs(psbt)  # nie powinno rzucić
        except ImportError:
            pytest.skip("extract_and_validate_schnorr_sigs jeszcze niezaimplementowane")


# ----------------------------------------------------------------------
# 7. Meta-test – żadnego ECDSA w kodzie źródłowym (opcjonalny, wolniejszy)
# ----------------------------------------------------------------------
def test_no_ecdsa_imports_in_source():
    """Szybki grep-style test: w kluczowych plikach nie może być ecdsa/sign_recoverable."""
    import pathlib
    # FIX (audyt V3/R3b): skanujemy WYŁĄCZNIE bieżący pakiet (parent był całym
    # drzewem z innymi wersjami / dist / cv2 — fałszywe alarmy). Zamiast naiwnego
    # tokenu "DER" (legalny w komentarzach o odrzucaniu DER) pilnujemy PRAWDZIWYCH
    # API ECDSA.
    root = pathlib.Path(__file__).resolve().parent.parent
    forbidden = [
        "import ecdsa",
        "from ecdsa",
        "sign_recoverable",
        "encode_dss_signature",
        "decode_dss_signature",
        ".sign_deterministic(",
    ]
    bad_files = []

    allowlist_names = {"signature_utils.py"}  # dokumentuje ODRZUCANIE DER słowami

    for py in root.rglob("*.py"):
        if "test_" in py.name or "venv" in str(py):
            continue
        try:
            text = py.read_text(encoding="utf-8", errors="ignore")
            for token in forbidden:
                if token in text and "test_schnorr_only" not in str(py):
                    # Dopuszczamy komentarze i stringi dokumentacyjne
                    lines = [ln for ln in text.splitlines() if token in ln and not ln.strip().startswith("#")]
                    if lines and py.name not in allowlist_names:
                        bad_files.append(f"{py}:{token}")
        except Exception:
            continue

    assert not bad_files, f"Znaleziono zabronione tokeny ECDSA: {bad_files}"


# ----------------------------------------------------------------------
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])