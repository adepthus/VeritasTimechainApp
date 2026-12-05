# -*- coding: utf-8 -*-
"""Duress czyści pamięć okna głównego (glif, seal, referencje tożsamości) i odświeża widok
do profilu atrapowego — bez komunikatu. Wyłącznie katalogi tymczasowe (izolacja conftest + monkeypatch)."""
import pytest

import duress_lock

VAULT = "skarbiec-prawdziwy-123"
DURESS = "przymus-atrapa-456"
REAL_SEED = "prawdziwy-glif-uzytkownika"


@pytest.fixture(autouse=True)
def _session_reset():
    duress_lock.reset_session()
    saved = list(duress_lock._listeners)
    yield
    duress_lock.reset_session()
    duress_lock._listeners[:] = saved


@pytest.fixture
def widget(qapp, tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".TimechainWidget" / "identities").mkdir(parents=True)
    for var in ("APPDATA", "HOME", "USERPROFILE"):
        monkeypatch.setenv(var, str(home))
    import identity_engine
    import timechain_config
    monkeypatch.setattr(identity_engine.VeritasIdentityManager, "IDENTITIES_DIR",
                        str(home / ".TimechainWidget" / "identities"))
    monkeypatch.setitem(timechain_config._OPTIONAL_DEPENDENCIES, "keyring", False)
    from timechain_app_qt import TimechainWidgetQt
    w = TimechainWidgetQt()
    assert str(tmp_path) in w.config.config_path
    yield w
    w.deleteLater()


def test_duress_wipes_main_window_memory_and_shows_decoy(widget, monkeypatch):
    from veritas_engine import generate_glyph
    from PyQt5.QtWidgets import QMessageBox

    popups = []
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, **k: popups.append(a))

    cfg = widget.config
    cfg.set("glyph_type", "text")
    cfg.set("glyph_seed", REAL_SEED)
    cfg.set("glyph_private_key", "ab" * 32)
    widget.update_live_data()
    real_glyph = widget.current_glyph
    assert real_glyph == generate_glyph(REAL_SEED)

    secret_buf = bytearray(b"\x11" * 32)
    widget.identity_address = "bc1p-real-address"
    widget.taproot = secret_buf

    class _Mesh:
        identity = object()
    widget._mesh_runtime = _Mesh()

    duress_lock.configure_vault(cfg, VAULT, DURESS, "decoy")
    assert duress_lock.unlock(cfg, DURESS) is True

    assert secret_buf == bytearray(32), "bytearray nadpisany zerami"
    assert widget.taproot is None
    assert widget.identity_address == ""
    assert widget._mesh_runtime.identity is None
    assert widget.glyph_seed == cfg.DURESS_DECOY_SEED
    assert widget.current_glyph == generate_glyph(cfg.DURESS_DECOY_SEED) != real_glyph
    assert cfg.get("glyph_private_key") == ""
    assert popups == []


def test_real_unlock_does_not_touch_window(widget):
    cfg = widget.config
    cfg.set("glyph_seed", REAL_SEED)
    widget.update_live_data()
    before = (widget.glyph_seed, widget.current_glyph, widget.seal_id)
    duress_lock.configure_vault(cfg, VAULT, DURESS, "decoy")
    assert duress_lock.unlock(cfg, VAULT) is True
    assert (widget.glyph_seed, widget.current_glyph, widget.seal_id) == before


def test_listener_registry_is_weak(qapp):
    class _Holder:
        def __init__(self):
            self.calls = 0

        def cb(self):
            self.calls += 1

    import gc
    import weakref
    h = _Holder()
    duress_lock.register_duress_listener(h.cb)
    duress_lock._notify_listeners()
    assert h.calls == 1
    alive = weakref.ref(h)
    del h
    gc.collect()
    assert alive() is None, "rejestr nie może przedłużać życia słuchacza"
    duress_lock._notify_listeners()
