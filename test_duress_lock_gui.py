# -*- coding: utf-8 -*-
"""Duress podpięty do GUI: bramka skarbca przed Menedżerem Tożsamości. Wyłącznie katalogi tymczasowe."""
import json
import os

import pytest

import duress_lock

VAULT = "skarbiec-prawdziwy-123"
DURESS = "przymus-atrapa-456"


@pytest.fixture(autouse=True)
def _session_reset():
    duress_lock.reset_session()
    yield
    duress_lock.reset_session()


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".TimechainWidget" / "identities").mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    import identity_engine
    import timechain_config
    monkeypatch.setattr(identity_engine.VeritasIdentityManager, "IDENTITIES_DIR",
                        str(home / ".TimechainWidget" / "identities"))
    monkeypatch.setitem(timechain_config._OPTIONAL_DEPENDENCIES, "keyring", False)
    c = timechain_config.ConfigManager()
    assert str(tmp_path) in c.config_path
    c.set("glyph_private_key", "real-private-key-material")
    c.save()
    return c


def test_hashes_are_scrypt_and_no_plaintext_on_disk(cfg):
    duress_lock.configure_vault(cfg, VAULT, DURESS, "decoy")
    assert cfg.get("vault_lock_hash").startswith("scrypt$")
    assert cfg.get("duress_hash").startswith("scrypt$")
    with open(cfg.config_path, encoding="utf-8") as f:
        disk = f.read()
    assert VAULT not in disk and DURESS not in disk


def test_validation_rules(cfg):
    with pytest.raises(ValueError):
        duress_lock.configure_vault(cfg, "short", "")
    with pytest.raises(ValueError):
        duress_lock.configure_vault(cfg, VAULT, VAULT)


def test_classify(cfg):
    duress_lock.configure_vault(cfg, VAULT, DURESS, "decoy")
    assert duress_lock.classify_passphrase(cfg, VAULT) == "unlock"
    assert duress_lock.classify_passphrase(cfg, DURESS) == "duress"
    assert duress_lock.classify_passphrase(cfg, "zle-haslo") == "invalid"
    assert cfg.is_duress_passphrase(DURESS) is True


def test_legacy_pbkdf2_duress_hash_still_verifies(cfg):
    import hashlib
    salt = os.urandom(16)
    cfg.set("duress_enabled", True)
    cfg.set("duress_salt", salt.hex())
    cfg.set("duress_hash", hashlib.pbkdf2_hmac("sha256", b"legacy-pin-1", salt, 100_000, dklen=32).hex())
    assert cfg.is_duress_passphrase("legacy-pin-1") is True


def test_duress_unlock_is_indistinguishable_and_masks_identities(cfg, caplog):
    from identity_engine import VeritasIdentityManager
    ident = os.path.join(VeritasIdentityManager.IDENTITIES_DIR, "real.tcidentity")
    with open(ident, "wb") as f:
        f.write(b"VERITAS_BACKUP_V2...")
    duress_lock.configure_vault(cfg, VAULT, DURESS, "decoy")

    assert duress_lock.unlock(cfg, VAULT) is True
    assert not duress_lock.identities_masked()

    with caplog.at_level("DEBUG"):
        assert duress_lock.unlock(cfg, DURESS) is True
    assert "duress" not in caplog.text.lower()
    assert duress_lock.identities_masked()
    assert VeritasIdentityManager.load_all_identities() == []
    assert os.path.exists(ident), "decoy zostawia pliki tożsamości"
    assert "real-private-key-material" not in json.dumps(cfg.config)
    assert duress_lock.vault_lock_enabled(cfg), "skarbiec nadal działa po duress"
    assert duress_lock.unlock(cfg, "zle-haslo") is False


def test_panic_wipe_mode_destroys_identity_files(cfg):
    from identity_engine import VeritasIdentityManager
    ident = os.path.join(VeritasIdentityManager.IDENTITIES_DIR, "real.tcidentity")
    with open(ident, "wb") as f:
        f.write(b"VERITAS_BACKUP_V2...")
    duress_lock.configure_vault(cfg, VAULT, DURESS, "panic_wipe")
    assert duress_lock.unlock(cfg, DURESS) is True
    assert not os.path.exists(ident)


def test_identity_manager_dialog_gate(qapp, cfg, monkeypatch):
    from PyQt5.QtWidgets import QDialog, QInputDialog, QMessageBox
    import qt_dialogs
    duress_lock.configure_vault(cfg, VAULT, DURESS, "decoy")
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a))

    answers = iter([("zle-haslo", True), (DURESS, True), ("", False)])
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: next(answers))

    denied = qt_dialogs.VeritasIdentityManagerDialog(None, cfg)
    assert denied._vault_denied and denied.exec_() == QDialog.Rejected
    assert len(warnings) == 1

    opened = qt_dialogs.VeritasIdentityManagerDialog(None, cfg)
    assert not opened._vault_denied
    assert opened.identities == []
    assert len(warnings) == 1, "duress nie pokazuje żadnego komunikatu"

    cancelled = qt_dialogs.VeritasIdentityManagerDialog(None, cfg)
    assert cancelled._vault_denied
    for d in (denied, opened, cancelled):
        d.deleteLater()


def test_audio_reactive_default_off_but_user_value_kept(cfg):
    from timechain_config import ConfigManager
    assert cfg.get_default_config()["audio_reactive_enabled"] is False
    cfg.set("audio_reactive_enabled", True)
    cfg.save()
    assert ConfigManager().get("audio_reactive_enabled") is True
