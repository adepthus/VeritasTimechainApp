# -*- coding: utf-8 -*-
"""Test weryfikujący zakładkę sterowania wygaszaczem w Szybkim Menu (Live Preview Customizer)."""
import pytest
from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtCore import Qt
from i18n_engine import set_language
from qt_customizer import LiveCustomizerDialog


class FakeConfig:
    def __init__(self):
        self.data = {
            "screensaver_enabled": True,
            "screensaver_idle_minutes": 10,
            "screensaver_preset_mode": "specific",
            "screensaver_specific_preset": "56. Gyroid Liquid Iridescence 3D",
            "screensaver_cycle_interval_sec": 45,
            "screensaver_show_hud": False,
            "screensaver_audio_reactive": True,
        }

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, val):
        self.data[key] = val

    def save(self):
        pass


class FakeMainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.config = FakeConfig()
        self.canvas_widget = type("W", (), {"update": staticmethod(lambda: None)})()
        self.adjust_window_size = lambda: None
        self.set_widget_scale = lambda s: None
        self.set_widget_template = lambda t: None
        self.screensaver_toggled = False

    def toggle_screensaver(self):
        self.screensaver_toggled = True


def test_screensaver_tab_exists_and_is_fifth(qapp):
    win = FakeMainWindow()
    dlg = LiveCustomizerDialog(win)

    # Weryfikacja: dokładnie 5 zakładek
    assert dlg.tabs.count() == 5, f"Oczekiwano 5 zakładek, otrzymano {dlg.tabs.count()}"

    # Zakładka 4 (indeks 4, czyli piąta)
    set_language("pl")
    dlg.retranslate_ui()
    assert "Wygaszacz" in dlg.tabs.tabText(4)

    set_language("en")
    dlg.retranslate_ui()
    assert "Screensaver" in dlg.tabs.tabText(4)

    set_language("de")
    dlg.retranslate_ui()
    assert "Bildschirmschoner" in dlg.tabs.tabText(4)

    set_language("pl")
    dlg.close()


def test_screensaver_tab_controls_and_sync(qapp):
    win = FakeMainWindow()
    dlg = LiveCustomizerDialog(win)

    # 1. Sprawdzenie załadowania początkowych wartości z config
    assert dlg.cb_ss_enabled.isChecked() is True
    assert dlg.combo_ss_idle.currentData() == 10
    assert dlg.radio_ss_specific.isChecked() is True
    assert dlg.radio_ss_cycle.isChecked() is False
    assert dlg.combo_ss_preset.isEnabled() is True
    assert dlg.combo_ss_preset.currentData() == "56. Gyroid Liquid Iridescence 3D"
    assert dlg.combo_ss_interval.currentData() == 45
    assert dlg.cb_ss_hud.isChecked() is False
    assert dlg.cb_ss_audio.isChecked() is True

    # 2. Sprawdzenie, czy combo presetów odzwierciedla cały bank MASTER_BANK_COUNT (70)
    from shader_presets import MASTER_BANK_COUNT
    assert dlg.combo_ss_preset.count() >= MASTER_BANK_COUNT

    # 3. Test kliknięcia przycisku uruchomienia wygaszacza (Hero Button)
    dlg.btn_launch_ss.click()
    assert win.screensaver_toggled is True

    # 4. Test zmiany trybu na cycle
    dlg.radio_ss_cycle.setChecked(True)
    assert win.config.get("screensaver_preset_mode") == "cycle"
    assert dlg.combo_ss_preset.isEnabled() is False

    # 5. Test zmiany interwału i idle
    dlg.combo_ss_idle.setCurrentIndex(dlg.combo_ss_idle.findData(5))
    assert win.config.get("screensaver_idle_minutes") == 5

    dlg.combo_ss_interval.setCurrentIndex(dlg.combo_ss_interval.findData(20))
    assert win.config.get("screensaver_cycle_interval_sec") == 20

    # 6. Test zmiany checkboxów HUD i audio
    dlg.cb_ss_hud.setChecked(True)
    assert win.config.get("screensaver_show_hud") is True

    dlg.cb_ss_audio.setChecked(False)
    assert win.config.get("screensaver_audio_reactive") is False

    dlg.close()
