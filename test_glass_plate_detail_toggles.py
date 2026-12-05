# -*- coding: utf-8 -*-
"""Skalowanie płytki 3D w ustawieniach oraz niezależny wybór detali CLK_IN / L3_DATA / SECURE_OTS."""
import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap

from timechain_app_qt import TimechainWidgetQt
from timechain_config import ConfigManager
from qt_customizer import LiveCustomizerDialog
from qt_dialogs import PyQtSettingsDialog


@pytest.fixture
def widget(qapp):
    w = TimechainWidgetQt()
    w.config.set("widget_template", "3d_glass_plate")
    w.config.set("widget_scale_factor", 1.0)
    w.adjust_window_size()
    return w


def test_default_plate_detail_flags_are_on():
    cfg = ConfigManager()
    assert cfg.get("hud_show_clk_in", False) is True
    assert cfg.get("hud_show_l3_data", False) is True
    assert cfg.get("hud_show_secure_ots", False) is True
    assert cfg.get("glass_atmosphere_mist_enabled", False) is True


def test_settings_exposes_plate_scale_and_detail_toggles(widget):
    dlg = PyQtSettingsDialog(widget.config, widget)
    dlg.setAttribute(Qt.WA_DeleteOnClose, False)
    assert hasattr(dlg, "slider_plate_scale")
    assert dlg.slider_plate_scale.minimum() == 50
    assert dlg.slider_plate_scale.maximum() == 350
    assert dlg.slider_plate_scale.value() == 100
    assert dlg.chk_clk_in.isChecked()
    assert dlg.chk_l3_data.isChecked()
    assert dlg.chk_secure_ots.isChecked()

    dlg.chk_clk_in.setChecked(False)
    dlg.chk_l3_data.setChecked(False)
    dlg.chk_secure_ots.setChecked(False)
    assert widget.config.get("hud_show_clk_in") is False
    assert widget.config.get("hud_show_l3_data") is False
    assert widget.config.get("hud_show_secure_ots") is False

    dlg.slider_plate_scale.setValue(150)
    assert float(widget.config.get("widget_scale_factor")) == pytest.approx(1.5)
    dlg.close()


def test_customizer_exposes_plate_scale_and_hud_details(widget):
    dlg = LiveCustomizerDialog(widget)
    dlg.setAttribute(Qt.WA_DeleteOnClose, False)
    assert "hud_show_clk_in" in dlg.hud_checkboxes
    assert "hud_show_l3_data" in dlg.hud_checkboxes
    assert "hud_show_secure_ots" in dlg.hud_checkboxes
    assert "glass_atmosphere_mist_enabled" in dlg.fx_checkboxes
    assert hasattr(dlg, "slider_plate_scale")
    assert hasattr(dlg, "slider_lower_height")
    dlg.hud_checkboxes["hud_show_l3_data"].setChecked(False)
    assert widget.config.get("hud_show_l3_data") is False
    dlg.slider_plate_scale.setValue(125)
    assert float(widget.config.get("widget_scale_factor")) == pytest.approx(1.25)
    dlg.close()


@pytest.mark.parametrize("clk,l3,ots", [
    (True, True, True),
    (False, False, False),
    (True, False, True),
    (False, True, False),
])
def test_plate_renders_with_detail_combinations(widget, clk, l3, ots):
    widget.config.set("hud_show_clk_in", clk)
    widget.config.set("hud_show_l3_data", l3)
    widget.config.set("hud_show_secure_ots", ots)
    pixmap = QPixmap(480, 360)
    pixmap.fill(Qt.transparent)
    widget.canvas_widget.render(pixmap)
