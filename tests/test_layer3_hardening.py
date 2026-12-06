# -*- coding: utf-8 -*-
"""Regression guards for Layer 3 (veritas-notary-desktop) hardening & OpSec hygiene."""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_opsec_leaks_or_duplicates_present():
    forbidden_paths = [
        "doc/RUNWAY_24M.md",
        "doc/PROMPT_CURSOR_GROK47.md",
        "doc/PROMPT_AGENT_DEV.md",
        "doc/komunikacja",
        "doc/WHITEPAPER_OCENA_I_MONETYZACJA.md",
        "scratch",
        "README_PREVIOUS.md",
        "veritas-lite",
        "01_build_windows11.bat",
        "installer.iss",
        "RAPORT_RUST_OPTYMALIZACJE.md",
        "doc/RAPORT_RUST_OPTYMALIZACJE.md",
        "doc/RAPORT_ANALIZA_KOMPLEMENTARNOSCI_DUAL_CHAIN.md",
        "doc/README_Veritas_Timechain_Widget.md",
        "doc/RAPORT_HOLISTYCZNY_2026-10-01.md",
        "doc/STRATEGIA_SCIEZKA_2026-10-01.md",
        "doc/SZABLON_ROZWOJU.md",
        "doc/RDZEN_SZKIELETU.md",
        "doc/_Dynamiczny_Regulator_Trudności_Szablonów-T-DAA.md",
        "HIGH_PATCHES_2026-09-20.md",
        "2121RUST.code-workspace",
        "README_MAP.md",
    ]
    for rel in forbidden_paths:
        assert not (ROOT / rel).exists(), f"Scrubbed path still exists: {rel}"

    prov = (ROOT / "doc" / "CORRESPONDENCE_AND_PROVENANCE.md").read_text(encoding="utf-8")
    assert "Halem Finneyem" not in prov
    assert "Bitcoin Baltar" not in prov


def test_unified_apache2_license_and_notice():
    assert (ROOT / "NOTICE").is_file()
    assert "Apache License" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert 'license = { text = "Apache-2.0" }' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'license = "Apache-2.0"' in (ROOT / "crates" / "veritas_core" / "Cargo.toml").read_text(encoding="utf-8")
    eng_head = (ROOT / "src" / "veritas_desktop" / "notary" / "veritas_engine.py").read_text(encoding="utf-8")[:600]
    assert "Apache-2.0" in eng_head and "VSL v1.3" not in eng_head


def test_honest_airgap_qr_documentation():
    for rel in ("src/veritas_desktop/signing/airgap_qr.py", "SECURITY.md", "ARCHITECTURE.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "Luby Transform (fountain codes), enabling" not in text
        assert "Multipart BC-UR Fountain Codes" not in text


def test_notary_first_safe_config_defaults():
    from timechain_config import ConfigManager

    cfg = ConfigManager.get_default_config(ConfigManager.__new__(ConfigManager))
    assert cfg["notary_first_mode"] is True
    assert cfg["hot_wallet_opt_in"] is False
    assert cfg["dual_wallet_allow_soft_sign"] is False


def test_audit_trail_sign_and_verify_entry_digest_parity():
    from audit_trail import VeritasAuditTrail
    from embit import ec

    priv_obj = ec.PrivateKey(bytes.fromhex("33" * 32))
    pub_obj = priv_obj.get_public_key()
    trail = VeritasAuditTrail()
    digest = hashlib.sha256(b"entry-payload").digest()
    sig_hex = trail._sign_entry(digest, priv_obj)
    assert len(sig_hex) == 128
    assert trail._verify_entry({"entry_hash": digest.hex(), "schnorr_signature": sig_hex}, pub_obj) is True
    assert trail._verify_entry({"entry_hash": "00" * 32, "schnorr_signature": sig_hex}, pub_obj) is False


def test_desktop_audit_trail_append_verifies_existing_signatures_and_hashes(tmp_path):
    """Desktop append_onchain_record MUST fail closed on forged sigs, tampered hashes, or unsigned prefix."""
    import json
    import pytest
    from audit_trail import AuditTrailError, VeritasAuditTrail
    from identity_engine import VeritasSovereignIdentity

    seed = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    alice = VeritasSovereignIdentity("Alice", seed, "alice")

    # 1) Forged "00"*64 signature on existing veritas/audit-trail/v1 entry blocks append
    forged_log = tmp_path / "desktop_forged.jsonl"
    rec1 = VeritasAuditTrail.append_onchain_record(
        txid="aa" * 32,
        seal_id="VERITAS-TEST-1",
        payload_hex="6a",
        identity_signer=alice,
        log_path=str(forged_log),
    )
    tampered = dict(rec1)
    tampered["schnorr_signature"] = "00" * 64
    forged_log.write_text(json.dumps(tampered) + "\n", encoding="utf-8")

    with pytest.raises(AuditTrailError, match="invalid BIP-340 Schnorr signature"):
        VeritasAuditTrail.append_onchain_record(
            txid="bb" * 32,
            seal_id="VERITAS-TEST-2",
            payload_hex="6a",
            identity_signer=alice,
            log_path=str(forged_log),
        )

    # 2) Tampered record payload (entry_hash mismatch) blocks append
    tampered_payload = dict(rec1)
    tampered_payload["txid"] = "ff" * 32
    forged_log.write_text(json.dumps(tampered_payload) + "\n", encoding="utf-8")
    with pytest.raises(AuditTrailError, match="HASH_MISMATCH"):
        VeritasAuditTrail.append_onchain_record(
            txid="cc" * 32,
            seal_id="VERITAS-TEST-3",
            payload_hex="6a",
            identity_signer=alice,
            log_path=str(forged_log),
        )

    # 3) Signed append onto an unsigned record fails closed by default
    unsigned_log = tmp_path / "desktop_unsigned.jsonl"
    VeritasAuditTrail.append_onchain_record(
        txid="dd" * 32,
        seal_id="VERITAS-TEST-U",
        payload_hex="6a",
        identity_signer=None,
        log_path=str(unsigned_log),
    )
    with pytest.raises(AuditTrailError, match="missing required BIP-340 signature"):
        VeritasAuditTrail.append_onchain_record(
            txid="ee" * 32,
            seal_id="VERITAS-TEST-S",
            payload_hex="6a",
            identity_signer=alice,
            log_path=str(unsigned_log),
        )


def test_veritas_signing_derivation_paths_domain_separation():
    """Canonical non-payment signing paths (m/8374') stay distinct from BIP-86 bond UTXO paths."""
    from embit import bip32, bip39
    import derivation_paths as dp

    h = dp._h
    assert dp.VERITAS_SIGNING_PURPOSE == 8374
    assert dp.VERITAS_SIGNING_ACCOUNT == [h(8374), h(0), h(0)]
    assert dp.VERITAS_SIGNING_DEFAULT == [h(8374), h(0), h(0), 0, 0]
    assert dp.VERITAS_SIGNING_VERIFIER == [h(8374), h(0), h(0), 1, 0]
    assert dp.VERITAS_SIGNING_ACCOUNT_STR == "m/8374'/0'/0'"
    assert dp.VERITAS_SIGNING_STR == "m/8374'/0'/0'/0/0"
    assert dp.to_embit(dp.VERITAS_SIGNING_STR) == "m/8374h/0h/0h/0/0"

    for sym in (
        "VERITAS_SIGNING_PURPOSE",
        "VERITAS_SIGNING_ACCOUNT",
        "VERITAS_SIGNING_DEFAULT",
        "VERITAS_SIGNING_VERIFIER",
        "VERITAS_SIGNING_ACCOUNT_STR",
        "VERITAS_SIGNING_STR",
    ):
        assert sym in dp.__all__

    # Strict domain separation from BIP-86 Fidelity Bond UTXO paths
    assert dp.VERITAS_SIGNING_ACCOUNT != dp.BIP86_ACCOUNT
    assert dp.VERITAS_SIGNING_DEFAULT != dp.BIP86_RECEIVE
    assert dp.VERITAS_SIGNING_VERIFIER != dp.BIP86_CHANGE

    seed = bip39.mnemonic_to_seed(
        "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    )
    root = bip32.HDKey.from_seed(seed)
    signing_key = root.derive(dp.VERITAS_SIGNING_DEFAULT)
    verifier_key = root.derive(dp.VERITAS_SIGNING_VERIFIER)
    bond_key = root.derive(dp.BIP86_RECEIVE)
    assert root.derive(dp.to_embit(dp.VERITAS_SIGNING_STR)).get_public_key().xonly() == signing_key.get_public_key().xonly()
    assert signing_key.get_public_key().xonly() != bond_key.get_public_key().xonly()
    assert signing_key.get_public_key().xonly() != verifier_key.get_public_key().xonly()
