# -*- coding: utf-8 -*-
# Regresja: crash 0xC0000005 (sip.pyd) przy zamykaniu interpretera po pełnym pytest.
# Globalny I18nSignalEmitter trzymał silnie metody związane dialogów (LiveCustomizerDialog),
# więc widgety żyły do finalizacji i były niszczone po QApplication.
import gc

import i18n_engine


class _Owner:
    def __init__(self):
        self.seen = []

    def on_change(self, lang):
        self.seen.append(lang)


def test_bound_method_callback_does_not_keep_owner_alive():
    em = i18n_engine.I18nSignalEmitter()
    em._qt_signal = None
    owner = _Owner()
    em.connect(owner.on_change)
    em.emit("de")
    assert owner.seen == ["de"]
    import weakref
    ref = weakref.ref(owner)
    del owner
    gc.collect()
    assert ref() is None, "emiter i18n nie może utrzymywać właściciela callbacku przy życiu"
    em.emit("fr")  # martwy wpis jest pomijany i usuwany bez wyjątku
    assert em._callbacks == []


def test_plain_function_callback_and_disconnect():
    em = i18n_engine.I18nSignalEmitter()
    em._qt_signal = None
    got = []

    def cb(lang):
        got.append(lang)

    em.connect(cb)
    em.connect(cb)  # idempotentne
    em.emit("es")
    assert got == ["es"]
    owner = _Owner()
    em.connect(owner.on_change)
    em.connect(owner.on_change)  # idempotentne także dla metod
    assert len(em._callbacks) == 2
    em.disconnect(owner.on_change)
    em.disconnect(cb)
    em.emit("sv")
    assert got == ["es"] and owner.seen == []
