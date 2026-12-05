#!/usr/bin/env python3
import pytest
from PyQt5.QtWidgets import QApplication
from timechain_app_qt import TimechainWidgetQt, WAVE_SLOT_H

def test_audit_v2_F1_glass_plate_deterministic_scaling():
    """F1: 3D Glass Plate size is calculated deterministically from active modules without magic +104 constant."""
    app = QApplication.instance() or QApplication([])
    widget = TimechainWidgetQt()
    cfg = widget.config
    cfg.set("widget_template", "3d_glass_plate")
    cfg.set("widget_scale_factor", 1.0)
    cfg.set("glass_plate_lower_height_pct", 100)
    
    # 1. Full configuration (all modules enabled, bars spectrum)
    cfg.set("hud_show_dual_chain", True)
    cfg.set("hud_show_glyph", True)
    cfg.set("hud_show_seal", True)
    cfg.set("hud_show_pyblock_price", True)
    cfg.set("hud_show_pyblock_fees", True)
    cfg.set("hud_show_pyblock_halving", True)
    cfg.set("hud_show_pyblock_mempool", True)
    cfg.set("hud_show_sovereignty_countdown", True)
    cfg.set("hud_show_weather", True)
    cfg.set("hud_show_watermark", True)
    cfg.set("spectrum_visual_mode", "bars")
    cfg.set("glass_data_waveform_enabled", True)
    cfg.set("spectrum_bar_height", 25)
    
    widget.adjust_window_size()
    h_full = widget.height()
    w_full = widget.width()
    
    assert w_full == 438
    assert 240 <= h_full <= 420
    
    # 2. Toggle wave visualizer -> height adapts using WAVE_SLOT_H
    cfg.set("spectrum_visual_mode", "wave")
    widget.adjust_window_size()
    h_wave = widget.height()
    
    # 3. Disable watermark -> height decreases deterministically
    cfg.set("hud_show_watermark", False)
    widget.adjust_window_size()
    h_no_wm = widget.height()
    assert h_no_wm < h_wave
    
    # 4. Disable weather -> height decreases deterministically
    cfg.set("hud_show_weather", False)
    widget.adjust_window_size()
    h_minimal = widget.height()
    assert h_minimal < h_no_wm


def test_glass_plate_proportional_lower_height_adjustment():
    """Lower visual section of 3d_glass_plate scales proportionally while keeping width constant."""
    from PyQt5.QtCore import QPoint

    app = QApplication.instance() or QApplication([])
    widget = TimechainWidgetQt()
    cfg = widget.config
    cfg.set("widget_template", "3d_glass_plate")
    cfg.set("widget_scale_factor", 1.0)
    cfg.set("audio_reactive_enabled", True)
    cfg.set("spectrum_visual_mode", "wave")
    cfg.set("glass_data_waveform_enabled", True)

    widget.set_glass_plate_lower_height_pct(100, save=False)
    w_100, h_100 = widget.width(), widget.height()

    widget.set_glass_plate_lower_height_pct(60, save=False)
    w_60, h_60 = widget.width(), widget.height()

    widget.set_glass_plate_lower_height_pct(180, save=False)
    w_180, h_180 = widget.width(), widget.height()

    widget.set_glass_plate_lower_height_pct(260, save=False)
    w_260, h_260 = widget.width(), widget.height()

    assert w_60 == w_100 == w_180 == w_260 == 438
    assert h_60 < h_100 < h_180 < h_260

    # Clamping to [40, 300]
    widget.set_glass_plate_lower_height_pct(10, save=False)
    assert cfg.get("glass_plate_lower_height_pct") == 40
    widget.set_glass_plate_lower_height_pct(999, save=False)
    assert cfg.get("glass_plate_lower_height_pct") == 300

    # Proportional interaction with widget_scale_factor
    widget.set_glass_plate_lower_height_pct(180, save=False)
    cfg.set("widget_scale_factor", 1.5)
    widget.adjust_window_size()
    assert widget.width() == int(round(w_180 * 1.5))
    assert abs(widget.height() - int(round(h_180 * 1.5))) <= 1

    # Bottom-bezel drag hit-zone detection
    cfg.set("widget_scale_factor", 1.0)
    widget.adjust_window_size()
    canvas = widget.canvas_widget
    canvas.resize(widget.size())
    plate_bottom = canvas.height() - 72
    assert canvas._is_plate_bottom_resize_zone(QPoint(canvas.width() // 2, plate_bottom - 4), 1.0)
    assert not canvas._is_plate_bottom_resize_zone(QPoint(canvas.width() // 2, 40), 1.0)

