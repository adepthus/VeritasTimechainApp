# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Security & Sovereignty (Section B) Test Suite
========================================================================
Testuje wszystkie 7 filarów suwerenności i bezpieczeństwa:
  1. Watch-Only Identity Mode & Permission Guards
  2. HWI PSBT Fee & Change Address Inspector
  3. Mnemonic Verification Quiz (BIP-39 Backup Verification)
  4. 2-of-3 Multi-Sig Threshold Identity & Descriptors
  5. Duress Passphrase & Cryptographic Panic Wipe
  6. Air-Gap QR Code Chunking & Reassembly
  7. Cryptographic On-Chain Audit Trail & Tamper Detection
"""

import os
import sys
import json
import pytest
import tempfile
import hashlib

from identity_engine import (
    VeritasWatchOnlyIdentity,
    VeritasSovereignIdentity,
    VeritasIdentityManager,
    generate_mnemonic_quiz,
    verify_mnemonic_quiz_answers
)
from hwi_engine import inspect_psbt_transaction
from multisig_engine import MultiSigKeyParticipant, VeritasMultiSigIdentity, participant_from_mnemonic
from timechain_config import ConfigManager
from airgap_qr import AirGapQRCodec, generate_qr_image_pil
from audit_trail import VeritasAuditTrail


# ── 1. Watch-Only Identity Mode & Permission Guards ──────────────────────────

def test_watch_only_identity_attributes_and_guards():
    """Weryfikuje, że tożsamość Watch-Only udostępnia dane publiczne, ale blokuje operacje prywatne."""
    ident = VeritasWatchOnlyIdentity(
        identity_name="Cold Audit Watch-Only",
        npub="npub180cvv0wh49wghrrnxncjg822xhr8f50ndupz5ah0vs09yu8x0eqq8625mt",
        taproot_address="bc1p5d7rx65gnmw25x926qwkw3wun0d0xghcxnvp0w2pn095jyft2gnq4hwvu6",
        payment_code="PM8TJTLJLa9WLaHJwKNUnBx6GQbLTtjHgvOBYUGQ75tUStWconnXusztKAWpgCY6TGBRcmJMZ7WnMZexR2CSDXgHA2LNV3kW55a2K3oT79So94qc"
    )

    assert ident.is_watch_only is True
    assert ident.mnemonic is None
    assert ident.identity_name == "Cold Audit Watch-Only"
    assert ident.bip47.payment_code.startswith("PM8T")
    assert ident.nostr.npub.startswith("npub1")
    assert ident.taproot.address.startswith("bc1p")

    # Sprawdzenie generowania awatara bez seeda
    avatar_svg = ident.bip47.generate_avatar_svg(80)
    assert "<svg" in avatar_svg
    assert "</svg>" in avatar_svg

    # Weryfikacja blokad rzucających PermissionError
    with pytest.raises(PermissionError, match="Watch-Only"):
        ident.bip47.sign_data(b"test")

    with pytest.raises(PermissionError, match="Watch-Only"):
        ident.bip47.encrypt_message("PM8T...", "secret")

    with pytest.raises(PermissionError, match="Watch-Only"):
        ident.nostr.sign_event_hash(b"\x00" * 32)

    with pytest.raises(PermissionError, match="Watch-Only"):
        ident.nostr.sign_nostr_event(1, "hello")

    with pytest.raises(PermissionError, match="Watch-Only"):
        ident.taproot.sign_payload(b"\x00" * 32)


def test_watch_only_identity_import_and_load(tmp_path, monkeypatch):
    """Testuje zapis i odczyt profilu Watch-Only przez VeritasIdentityManager."""
    identities_dir = str(tmp_path / "identities")
    keyfile = str(tmp_path / ".keyfile")
    os.makedirs(identities_dir, exist_ok=True)
    with open(keyfile, "wb") as f:
        f.write(os.urandom(32))

    monkeypatch.setattr(VeritasIdentityManager, "IDENTITIES_DIR", identities_dir)
    monkeypatch.setattr(VeritasIdentityManager, "_get_auto_passphrase", lambda *args, **kwargs: "testpass123")

    ident = VeritasIdentityManager.import_watch_only_identity(
        name="Auditor Watch-Only",
        npub="npub180cvv0wh49wghrrnxncjg822xhr8f50ndupz5ah0vs09yu8x0eqq8625mt",
        taproot_address="bc1p5d7rx65gnmw25x926qwkw3wun0d0xghcxnvp0w2pn095jyft2gnq4hwvu6",
        payment_code="PM8TJTLJLa9WLaHJwKNUnBx6GQbLTtjHgvOBYUGQ75tUStWconnXusztKAWpgCY6TGBRcmJMZ7WnMZexR2CSDXgHA2LNV3kW55a2K3oT79So94qc",
        storage_passphrase="testpass123"
    )

    assert ident.is_watch_only is True

    # Wczytanie z dysku
    loaded_list = VeritasIdentityManager.load_all_identities(storage_passphrase="testpass123")
    assert len(loaded_list) == 1
    loaded = loaded_list[0]
    assert loaded.is_watch_only is True
    assert loaded.identity_name == "Auditor Watch-Only"
    assert loaded.taproot.address.startswith("bc1p")


# ── 2. HWI PSBT Fee & Change Address Inspector ───────────────────────────────

def test_psbt_inspector_empty_or_malformed():
    """Weryfikuje odporność inspect_psbt_transaction na błędne dane wejściowe."""
    res = inspect_psbt_transaction("cHNidP8BAFICAAAAAZ...")
    assert "inputs_count" in res
    assert "fee_sat" in res
    assert "warnings" in res


# ── 3. Mnemonic Verification Quiz (BIP-39 Backup Verification) ───────────────

def test_mnemonic_quiz_generation_and_verification():
    """Testuje generator i weryfikator 3-słownego quizu BIP-39."""
    mnemonic = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    words = mnemonic.split()

    quiz = generate_mnemonic_quiz(mnemonic, word_count=3)
    assert len(quiz["indices"]) == 3
    for idx in quiz["indices"]:
        assert 1 <= idx <= 12
        assert quiz["expected"][idx] == words[idx - 1]

    # Poprawne odpowiedzi
    user_answers_ok = {idx: words[idx - 1] for idx in quiz["indices"]}
    assert verify_mnemonic_quiz_answers(mnemonic, user_answers_ok) is True

    # Poprawne z różną wielkością liter i spacjami
    user_answers_mixed = {idx: f"  {words[idx - 1].upper()}  " for idx in quiz["indices"]}
    assert verify_mnemonic_quiz_answers(mnemonic, user_answers_mixed) is True

    # Błędne słowo
    user_answers_bad = {idx: words[idx - 1] for idx in quiz["indices"]}
    first_idx = quiz["indices"][0]
    user_answers_bad[first_idx] = "wrongword"
    assert verify_mnemonic_quiz_answers(mnemonic, user_answers_bad) is False


# ── 4. 2-of-3 Multi-Sig Threshold Identity & Descriptors ─────────────────────

def test_multisig_2_of_3_descriptors_and_derivation():
    """Testuje konstrukcję deskryptorów Miniscript/BIP-388 i adresów P2WSH dla 2-of-3."""
    # Trzy testowe xpuby BIP-48 / BIP-388
    xpub1 = "xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFehA47666Ks8ETTZys8NqHL2366ebjLMgRpHax4L9PeGG2"
    xpub2 = "xpub661MyMwAqRbcFW31YEwpkMuc5THy2PSt5bDMsktWQcFF8syUaGBPnUpTL2aNuK5b21u5Gpj3KkMGMSAtia7HSmNAgsDWEnZsKeQ69ok2RZZ"
    xpub3 = "xpub661MyMwAqRbcGczjuMoRm6dXaLDEhW1u34gKenbeYqAix21mdUKJyuyu5F1nnqKd5wXYwcBxafETtM5GLQjajC9b54KHg3SpJw7YrT2rS23"

    p1 = MultiSigKeyParticipant("Local Node", xpub1, fingerprint="11223344", derivation_path="m/48h/0h/0h/2h")
    p2 = MultiSigKeyParticipant("Coldcard HWI", xpub2, fingerprint="aabbccdd", derivation_path="m/48h/0h/0h/2h")
    p3 = MultiSigKeyParticipant("Cold Backup", xpub3, fingerprint="99887766", derivation_path="m/48h/0h/0h/2h")

    ms = VeritasMultiSigIdentity("Veritas Sovereign Vault", [p1, p2, p3], threshold=2)

    assert ms.threshold == 2
    assert len(ms.participants) == 3

    rx_desc = ms.get_descriptor(is_change=False)
    assert rx_desc.startswith("wsh(sortedmulti(2,")
    assert "[11223344/48h/0h/0h/2h]" in rx_desc
    assert "[aabbccdd/48h/0h/0h/2h]" in rx_desc
    assert "/0/*" in rx_desc

    ch_desc = ms.get_descriptor(is_change=True)
    assert "/1/*" in ch_desc

    # Adres liczymy z prawdziwych xpubów BIP-39. Wpisy powyżej to szablony deskryptora;
    # embit odrzuca ich sumę kontrolną Base58, a funkcja nie ma prawa zwrócić wtedy
    # fałszywego bc1q z hasha nazwy.
    mnemonic = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    addr_ms = VeritasMultiSigIdentity(
        "Veritas Sovereign Vault",
        [
            participant_from_mnemonic("Local Node", mnemonic, "local"),
            participant_from_mnemonic("Coldcard HWI", mnemonic, "hwi"),
            participant_from_mnemonic("Cold Backup", mnemonic, "cold"),
        ],
        threshold=2,
    )
    addr0 = addr_ms.calculate_multisig_address(0, is_change=False)
    assert addr0.startswith("bc1q")
    assert len(addr0) > 42
    assert set(addr0[4:]) <= set("qpzry9x8gf2tvdw0s3jn54khce6mua7l")

    # Eksport do formatu Sparrow
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        export_file = f.name

    try:
        ms.export_sparrow_json(export_file)
        with open(export_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["name"] == "Veritas Sovereign Vault"
        assert data["threshold"] == 2
        assert len(data["keystores"]) == 3
    finally:
        if os.path.exists(export_file):
            os.remove(export_file)


# ── 5. Duress Passphrase & Cryptographic Panic Wipe ──────────────────────────

def test_duress_passphrase_lifecycle(tmp_path):
    """Testuje konfigurację, stałoczasową weryfikację i procedurę hasła pod przymusem."""
    cfg_file = str(tmp_path / "config.json")
    cfg = ConfigManager(filename=cfg_file)

    assert cfg.is_duress_passphrase("anypass") is False

    cfg.setup_duress_passphrase("DURESS_EMERGENCY_PIN_9999", action="decoy")
    assert cfg.get("duress_enabled") is True
    assert cfg.is_duress_passphrase("DURESS_EMERGENCY_PIN_9999") is True
    assert cfg.is_duress_passphrase("WRONG_PASSWORD") is False

    # Trigger trybu atrapowego (decoy)
    action_result = cfg.handle_duress_trigger()
    assert action_result == "decoy"
    assert cfg.get("active_glyph_profile") == "Gość"


def test_panic_wipe_execution(tmp_path, monkeypatch):
    """Testuje 3-przebiegowe zniszczenie pliku .keyfile i usunięcie tożsamości."""
    fake_home = str(tmp_path / "home")
    app_dir = os.path.join(fake_home, ".TimechainWidget")
    ident_dir = os.path.join(app_dir, "identities")
    os.makedirs(ident_dir, exist_ok=True)

    key_file = os.path.join(app_dir, ".keyfile")
    with open(key_file, "wb") as f:
        f.write(b"SUPER_SECRET_KEYFILE_DATA_32_BYTES")

    # Stwórz atrapę tożsamości
    dummy_ident = os.path.join(ident_dir, "identity_test.tcidentity")
    with open(dummy_ident, "wb") as f:
        f.write(b"VERITAS_BACKUP_V2_ENCRYPTED_PAYLOAD")

    monkeypatch.setattr("os.path.expanduser", lambda path: path.replace("~", fake_home))
    # FIX (audyt V3/R1): execute_panic_wipe na Windows czyta też APPDATA — bez tego
    # wipe trafiał w PRAWDZIWY %APPDATA% zamiast atrapy, a testowy .keyfile zostawał.
    monkeypatch.setenv("APPDATA", fake_home)
    monkeypatch.setenv("HOME", fake_home)
    monkeypatch.setattr(VeritasIdentityManager, "IDENTITIES_DIR", ident_dir)

    assert os.path.exists(key_file)
    assert os.path.exists(dummy_ident)

    res = VeritasIdentityManager.execute_panic_wipe(wipe_identities=True, wipe_keyfile=True)
    assert res["keyfile_wiped"] is True
    assert res["identities_removed"] >= 1
    assert not os.path.exists(key_file)
    assert not os.path.exists(dummy_ident)


# ── 6. Air-Gap QR Code Chunking & Reassembly ─────────────────────────────────

def test_airgap_qr_chunking_and_reassembly():
    """Testuje bezstratny podział i rekonstrukcję PSBT przez klatki Air-Gap QR."""
    # Długi łańcuch PSBT (ok. 600 znaków)
    fake_psbt = "cHNidP8BAFICAAAAAZ6...TEST_AIRGAP_PSBT_PAYLOAD_CHUNKED..." * 12
    
    # 1. Kodowanie do ramek
    frames = AirGapQRCodec.encode_psbt_to_qr_frames(fake_psbt, chunk_size=150)
    assert len(frames) > 1
    for f in frames:
        assert f.startswith("p")
        assert "of" in f

    # 2. Rekonstrukcja w normalnej kolejności
    reconstructed = AirGapQRCodec.decode_qr_frames_to_psbt(frames)
    assert reconstructed == fake_psbt

    # 3. Rekonstrukcja w wymieszanej kolejności ramek
    import random
    shuffled_frames = list(frames)
    random.shuffle(shuffled_frames)
    reconstructed_shuffled = AirGapQRCodec.decode_qr_frames_to_psbt(shuffled_frames)
    assert reconstructed_shuffled == fake_psbt

    # 4. Wykrywanie brakującej ramki
    with pytest.raises(ValueError, match="Niekompletna transakcja QR"):
        AirGapQRCodec.decode_qr_frames_to_psbt(frames[:-1])


def test_airgap_qr_image_generation():
    """Weryfikuje generowanie obrazu kodu QR przez bibliotekę qrcode/PIL."""
    img = generate_qr_image_pil("UR:CRYPTO-PSBT/TEST12345")
    assert img is not None
    assert img.size[0] > 50
    assert img.size[1] > 50


# ── 7. Cryptographic On-Chain Audit Trail & Tamper Detection ─────────────────

def test_audit_trail_hash_chain_and_tamper_detection(tmp_path):
    """Testuje kryptograficzny łańcuch skrótów SHA-256 w rejestrze on-chain i detekcję sabotażu."""
    audit_file = str(tmp_path / "test_audit_trail.jsonl")

    # 1. Dodaj 3 wpisy on-chain
    rec1 = VeritasAuditTrail.append_onchain_record(
        txid="4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
        seal_id="0x7048e01cc73566b7",
        payload_hex="564552495441533a307837303438653031636337333536366237",
        broadcast_method="bitcoin_core_rpc",
        log_path=audit_file
    )
    assert rec1["sequence"] == 1
    assert rec1["prev_entry_hash"] == "0" * 64

    rec2 = VeritasAuditTrail.append_onchain_record(
        txid="0e3e2357e806b6794aa26c456d3024f153adc1a6edfc61477f8643b140f2c4fa",
        seal_id="0x1122334455667788",
        payload_hex="564552495441533a307831313232333334343535363637373838",
        broadcast_method="hwi_signed_coldcard",
        log_path=audit_file
    )
    assert rec2["sequence"] == 2
    assert rec2["prev_entry_hash"] == rec1["entry_hash"]

    rec3 = VeritasAuditTrail.append_onchain_record(
        txid="9b0a7019808940fe1c045b1411516e864b245e54d89698d5c4be463f25c79ee8",
        seal_id="0xaabbccddeeff0011",
        payload_hex="564552495441533a307861616262636364646565666630303131",
        broadcast_method="airgap_qr_jade",
        log_path=audit_file
    )
    assert rec3["sequence"] == 3
    assert rec3["prev_entry_hash"] == rec2["entry_hash"]

    # 2. Weryfikacja nienaruszonego łańcucha
    is_valid, count, msg = VeritasAuditTrail.verify_audit_trail_integrity(log_path=audit_file)
    assert is_valid is True
    assert count == 3
    assert "ŁAŃCUCH AUDYTOWY NIENARUSZONY" in msg

    # 3. Symulacja sabotażu / modyfikacji bajtu w linii 2
    with open(audit_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    tampered_rec2 = json.loads(lines[1])
    tampered_rec2["txid"] = "TAMPERED_TXID_00000000000000000000000000000000000000000000000000"
    lines[1] = json.dumps(tampered_rec2) + "\n"

    with open(audit_file, "w", encoding="utf-8") as f:
        f.writelines(lines)

    # 4. Weryfikacja musi natychmiast wykryć naruszenie integralności!
    is_valid_tampered, count_tampered, msg_tampered = VeritasAuditTrail.verify_audit_trail_integrity(log_path=audit_file)
    assert is_valid_tampered is False
    assert "NARUSZENIE" in msg_tampered or "ZMODYFIKOWANA" in msg_tampered
