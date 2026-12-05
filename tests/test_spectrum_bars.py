# -*- coding: utf-8 -*-
"""Geometria słupków spektrometru (BARS) — bez mikrofonu."""
from timechain_app_qt import layout_spectrum_bars, spectrum_slot_inside


def test_bars_span_full_width_with_many_bins():
    rects = layout_spectrum_bars(10.0, 310.0, 200.0, 25.0, 32, 2, [1.0] * 32)
    assert len(rects) == 32
    assert rects[0][0] == 10.0
    right = rects[-1][0] + rects[-1][2]
    assert abs(right - 310.0) < 0.05
    widths = {round(r[2], 4) for r in rects}
    assert len(widths) == 1
    assert min(widths) > 4.0
    # pełna wysokość, dół slotu wspólny
    assert all(abs((r[1] + r[3]) - 200.0) < 1e-6 for r in rects)
    assert all(abs(r[3] - 25.0) < 1e-6 for r in rects)


def test_narrow_span_does_not_collapse_into_a_cluster():
    """Za duży gap nie może zwinąć pasm w kępkę jednopikselowych słupków."""
    rects = layout_spectrum_bars(0.0, 40.0, 80.0, 20.0, 32, 2, [0.5] * 32)
    assert len(rects) == 32
    assert rects[0][0] == 0.0
    right = rects[-1][0] + rects[-1][2]
    assert abs(right - 40.0) < 0.05
    # słupki idą przez cały odcinek, nie zostają w pierwszych ~20 px
    assert rects[16][0] > 15.0


def test_amplitudes_scale_height_and_cap_at_slot():
    rects = layout_spectrum_bars(0.0, 90.0, 50.0, 20.0, 3, 2, [0.0, 0.5, 3.0])
    assert rects[0][3] == 0.0
    assert abs(rects[1][3] - 10.0) < 1e-6
    assert abs(rects[2][3] - 20.0) < 1e-6
    assert abs(rects[1][1] - 40.0) < 1e-6


def test_slot_is_pulled_inside_display_when_content_overflows():
    # treść schodzi pod dół panelu (252), slot 25 px ma zostać w całości nad clipem
    top, bottom = spectrum_slot_inside(22.0, 252.0, 243.0, 25.0, pad=5.0)
    assert bottom <= 252.0 - 5.0 + 1e-6
    assert abs((bottom - top) - 25.0) < 1e-6
    assert top >= 22.0


def test_slot_stays_under_content_when_it_fits():
    top, bottom = spectrum_slot_inside(0.0, 400.0, 100.0, 25.0, pad=5.0)
    assert abs(top - 100.0) < 1e-6
    assert abs(bottom - 125.0) < 1e-6
