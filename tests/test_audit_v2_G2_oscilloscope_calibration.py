#!/usr/bin/env python3
import math
import numpy as np
import pytest
from timechain_app_qt import (
    WAVE_HALF_AMP_PX,
    WAVE_BASE_INSET_PX,
    WAVE_SLOT_H,
    WAVE_MIN_PTS,
    WAVE_MAX_PTS,
    compute_wave_geometry,
    compute_symmetrical_wave_ribbon,
)

def test_audit_v2_G2_oscilloscope_constants():
    """G2: Oscilloscope constants are single source of truth and respect bounding requirements."""
    assert WAVE_HALF_AMP_PX == 14.0
    assert WAVE_BASE_INSET_PX == 4.0
    assert WAVE_SLOT_H == 40
    assert WAVE_MIN_PTS == 64
    assert WAVE_MAX_PTS == 160

def test_audit_v2_G2_idle_waveform_geometry():
    """G2: Idle waveform produces valid bounded points without audio data."""
    pts, new_gain, new_mix, peak, env_max = compute_wave_geometry(
        wave_data=None,
        current_gain=1.0,
        current_mix=0.0,
        wave_w=300.0,
        wave_h=WAVE_HALF_AMP_PX * 2.0,
        anim_frame=10
    )
    assert len(pts) >= WAVE_MIN_PTS
    assert new_mix == 0.0
    assert peak == 0.0
    assert env_max <= WAVE_HALF_AMP_PX
    
    # Check all points are bounded in [0, 2 * WAVE_HALF_AMP_PX]
    for pt in pts:
        assert 0.0 <= pt.y() <= 2.0 * WAVE_HALF_AMP_PX

def test_audit_v2_G2_dc_offset_removal_and_agc():
    """G2: compute_wave_geometry removes DC offset and bounds extreme amplitudes with AGC."""
    # Synthetic signal with heavy DC offset (e.g. +5.0 constant bias) + sine wave
    t = np.linspace(0, 1, 256)
    dirty_samples = (5.0 + np.sin(2 * np.pi * 10 * t) * 0.5).tolist()
    
    pts, new_gain, new_mix, peak, env_max = compute_wave_geometry(
        wave_data=dirty_samples,
        current_gain=1.0,
        current_mix=0.0,
        wave_w=300.0,
        wave_h=WAVE_HALF_AMP_PX * 2.0,
        anim_frame=0
    )
    
    # Peak must reflect AC component (~0.5), not the DC offset (~5.5)
    assert 0.45 <= peak <= 0.55
    assert new_mix > 0.0  # Hysteresis triggered
    assert env_max <= WAVE_HALF_AMP_PX
    
    for pt in pts:
        assert 0.0 <= pt.y() <= 2.0 * WAVE_HALF_AMP_PX

def test_audit_v2_G2_hysteresis_and_attack_release():
    """G2: Signal below 0.008 decays mix to 0; loud signal attacks gain down to prevent clipping."""
    # 1. Loud burst
    loud_samples = (np.sin(np.linspace(0, 10, 200)) * 20.0).tolist()
    pts, gain_attenuated, mix_on, peak_loud, _ = compute_wave_geometry(
        loud_samples, current_gain=5.0, current_mix=0.5, wave_w=300.0, wave_h=28.0, anim_frame=0
    )
    assert mix_on > 0.5
    assert gain_attenuated <= 5.0  # Attack dampened the gain
    
    # 2. Silence below threshold
    quiet_samples = [0.002] * 200
    _, _, mix_off, peak_quiet, _ = compute_wave_geometry(
        quiet_samples, current_gain=1.0, current_mix=0.5, wave_w=300.0, wave_h=28.0, anim_frame=0
    )
    assert mix_off < 0.5  # Mix decaying toward idle


def test_symmetrical_wave_ribbon_bilateral_symmetry_and_odd_harmonics():
    """3D oscilloscope ribbon guarantees exact L↔R symmetry, bounded amplitude, and preserves odd harmonics."""
    t = np.linspace(0, 1, 256)
    # Odd-harmonic signal (sin(2*pi*3*t)): naive (raw[i] + raw[n-1-i])/2 would cancel it to 0
    odd_samples = (0.75 * np.sin(2.0 * np.pi * 3.0 * t)).tolist()
    pts, _, _, _, _ = compute_wave_geometry(
        wave_data=odd_samples,
        current_gain=1.0,
        current_mix=1.0,
        wave_w=300.0,
        wave_h=WAVE_HALF_AMP_PX * 2.0,
        anim_frame=24,
    )
    amp_lim = 24.0
    ribbon = compute_symmetrical_wave_ribbon(
        pts,
        wave_w=300.0,
        wave_h=WAVE_HALF_AMP_PX * 2.0,
        anim_frame=24,
        amp_limit=amp_lim,
    )
    n = len(ribbon["xs"])
    assert n == len(pts)
    assert ribbon["energy"] > 0.25, "Odd harmonic audio energy should not be cancelled"

    for key in ("primary", "mirror", "back_upper", "back_lower"):
        arr = ribbon[key]
        assert len(arr) == n
        for i in range(n):
            assert abs(arr[i]) <= amp_lim + 1e-6
            assert math.isclose(arr[i], arr[n - 1 - i], abs_tol=1e-9), (
                f"{key}[{i}] != {key}[{n - 1 - i}]: {arr[i]} vs {arr[n - 1 - i]}"
            )
        # Tapered ascetic endpoints at 0
        assert abs(arr[0]) < 1e-6
        assert abs(arr[-1]) < 1e-6


def test_symmetrical_3d_oscilloscope_renders_cleanly_offscreen():
    """3d_glass_plate wave mode renders ribbons, kaleidoscope, and symmetrical sparks cleanly."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtGui import QImage, QPainter
    import timechain_app_qt as app_mod

    app = QApplication.instance() or QApplication([])
    w = app_mod.TimechainWidgetQt()
    try:
        w.config.set("widget_template", "3d_glass_plate")
        w.config.set("spectrum_visual_mode", "wave")
        w.config.set("audio_reactive_enabled", True)
        w.config.set("glass_data_waveform_enabled", True)
        w.adjust_window_size()
        c = w.canvas_widget
        c.resize(w.width(), w.height())
        c.anim_timer.stop()

        class _StubAudio:
            def __init__(self):
                tt = np.linspace(0, 1, 256)
                self.u_waveform = (0.6 * np.sin(2 * np.pi * 4 * tt)).astype(np.float32)
            def get_raw_spectrum(self):
                return None
            def is_alive(self):
                return False
            def stop(self):
                pass

        w.audio_engine = _StubAudio()
        img = QImage(c.width(), c.height(), QImage.Format_ARGB32_Premultiplied)
        for _ in range(15):
            c.on_anim_tick(1.0 / 60.0)
            img.fill(0)
            p = QPainter(img)
            c._render_canvas(p, w, "3d_glass_plate")
            p.end()

        assert len(c._wave_sparks) > 0, "Expected symmetrical micro-sparks to spawn during wave playback"
        assert len(c._wave_history) >= 2
    finally:
        w.close()
        app.processEvents()

