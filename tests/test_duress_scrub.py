# -*- coding: utf-8 -*-
"""P0-4: decoy nie trzyma realnych sekretów w RAM/JSON; panic_wipe niszczy config, backupy,
.tcidentity i .keyfile w obu lokalizacjach (APPDATA i katalog domowy). Tylko katalogi tymczasowe."""
import json
import os

import pytest

REAL_PRIV = "L1RealPrivateKeyMaterialThatMustNeverSurvive"
REAL_RPC = "real-rpc-password-xyz"


@pytest.fixture
def isolated_dirs(tmp_path, monkeypatch):
    appdata = tmp_path / "appdata"
    home = tmp_path / "home"
    for base in (appdata, home):
        (base / ".TimechainWidget" / "identities").mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    import identity_engine
    monkeypatch.setattr(identity_engine.VeritasIdentityManager, "IDENTITIES_DIR",
                        str(home / ".TimechainWidget" / "identities"))
    import timechain_config
    monkeypatch.setitem(timechain_config._OPTIONAL_DEPENDENCIES, "keyring", False)
    return appdata, home


def _make_cfg(action):
    from timechain_config import ConfigManager
    cfg = ConfigManager()
    cfg.set("glyph_private_key", REAL_PRIV)
    cfg.set("custom_node_pass", REAL_RPC)
    cfg.set("glyph_profiles", [{"name": "Real", "glyph_type": "crypto", "glyph_seed": "real-seed",
                                "glyph_private_key": REAL_PRIV, "glyph_public_key": "02ab"}])
    cfg.set("active_glyph_profile", "Real")
    cfg.save()
    cfg.setup_duress_passphrase("DURESS-1234", action=action)
    return cfg


def test_decoy_scrubs_ram_and_json(isolated_dirs):
    appdata, home = isolated_dirs
    cfg = _make_cfg("decoy")
    backup = cfg.config_path + ".backup_0.0.1"
    with open(backup, "w", encoding="utf-8") as f:
        json.dump({"glyph_private_key": REAL_PRIV}, f)
    ident = home / ".TimechainWidget" / "identities" / "me.tcidentity"
    ident.write_bytes(b"VERITAS_BACKUP_V2...")

    assert cfg.is_duress_passphrase("DURESS-1234")
    assert cfg.handle_duress_trigger() == "decoy"

    dumped = json.dumps(cfg.config)
    assert REAL_PRIV not in dumped and REAL_RPC not in dumped and "real-seed" not in dumped
    assert cfg.get("active_glyph_profile") == "Gość"
    assert [p["name"] for p in cfg.get("glyph_profiles")] == ["Gość"]

    with open(cfg.config_path, "r", encoding="utf-8") as f:
        on_disk = f.read()
    assert REAL_PRIV not in on_disk and REAL_RPC not in on_disk and "real-seed" not in on_disk
    assert not os.path.exists(backup)
    assert ident.exists(), "decoy nie niszczy plików tożsamości"
    assert cfg.get("duress_enabled") is True


def test_panic_wipe_destroys_config_identities_and_keyfiles(isolated_dirs):
    appdata, home = isolated_dirs
    cfg = _make_cfg("panic_wipe")
    targets = []
    for base in (appdata, home):
        app = base / ".TimechainWidget"
        for p in (app / ".keyfile", app / "identities" / "a.tcidentity", app / "old.tcidentity",
                  app / "timechain_config_v15.json.backup_21.0", app / "timechain_config_v15.json"):
            p.write_bytes(b"SECRET" * 8)
            targets.append(p)
    unrelated = home / ".TimechainWidget" / "audit_log.jsonl"
    unrelated.write_text("keep", encoding="utf-8")

    assert cfg.handle_duress_trigger() == "wiped"
    for p in targets:
        assert not p.exists(), p
    assert unrelated.exists()
    assert REAL_PRIV not in json.dumps(cfg.config)


def test_secure_delete_overwrites_before_unlink(isolated_dirs, tmp_path, monkeypatch):
    from timechain_config import ConfigManager
    path = tmp_path / "victim.tcidentity"
    path.write_bytes(b"A" * 128)
    seen = {}
    real_remove = os.remove

    def spy_remove(p):
        with open(p, "rb") as f:
            seen["content"] = f.read()
        real_remove(p)

    monkeypatch.setattr(os, "remove", spy_remove)
    assert ConfigManager._secure_delete_file(str(path)) is True
    assert seen["content"] != b"A" * 128 and len(seen["content"]) == 128
