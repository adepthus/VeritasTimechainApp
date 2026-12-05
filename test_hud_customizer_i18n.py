# -*- coding: utf-8 -*-
"""HUD płytki i Live Customizer korzystają z i18n_engine (7 języków)."""
import pytest
from i18n_engine import I18nEngine, _t, set_language, SUPPORTED_LANGUAGES
from timechain_app_qt import _hud_t
from qt_customizer import _ct, LiveCustomizerDialog


PLATE_KEYS = [
    "hud.plate_title", "hud.led_sync", "hud.plate_block", "hud.plate_glyph",
    "hud.plate_sov_locked", "hud.plate_weather", "customizer.title",
    "customizer.tab_hud", "customizer.tpl.3d_glass_plate", "mesh.title",
]


def test_new_keys_exist_in_all_seven_languages():
    eng = I18nEngine.get_instance()
    eng.reload()
    for lang in SUPPORTED_LANGUAGES:
        d = eng._dictionaries[lang]
        for key in PLATE_KEYS:
            assert key in d, f"{lang} brak {key}"


def test_hud_t_switches_with_language():
    set_language("pl")
    pl = _hud_t("hud.plate_sov_locked", "🔒 SUWERENNOŚĆ: WYMAGANY WŁASNY WĘZEŁ")
    set_language("en")
    en = _hud_t("hud.plate_sov_locked", "🔒 SUWERENNOŚĆ: WYMAGANY WŁASNY WĘZEŁ")
    assert "SUWERENNOŚĆ" in pl
    assert "SOVEREIGNTY" in en
    set_language("de")
    de = _hud_t("hud.plate_weather", "WEATHER: {city}", city="Berlin")
    assert "Berlin" in de
    set_language("pl")


def test_customizer_retranslate_changes_title(qapp):
    from PyQt5.QtWidgets import QWidget
    class _Cfg:
        def get(self, k, d=None):
            return d
        def set(self, k, v):
            pass
        def save(self):
            pass
    class _Fake(QWidget):
        def __init__(self):
            super().__init__()
            self.config = _Cfg()
            self.canvas_widget = type("W", (), {"update": staticmethod(lambda: None)})()
            self.adjust_window_size = lambda: None
            self.set_widget_scale = lambda s: None
            self.set_widget_template = lambda t: None
    dlg = LiveCustomizerDialog(_Fake())
    set_language("pl")
    dlg.retranslate_ui()
    pl_tab = dlg.tabs.tabText(1)
    set_language("en")
    dlg.retranslate_ui()
    en_tab = dlg.tabs.tabText(1)
    assert "HUD" in en_tab or pl_tab != en_tab
    set_language("pl")
    dlg.close()


def test_ct_helper_uses_locale():
    set_language("en")
    assert "Themes" in _ct("customizer.tab_themes", "🎨 Motywy")
    set_language("pl")
    assert "Motywy" in _ct("customizer.tab_themes", "🎨 Motywy")
