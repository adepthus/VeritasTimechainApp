# -*- coding: utf-8 -*-
from watermark_ticker import marquee_phase


def test_marquee_phase_wraps_inside_one_copy():
    assert marquee_phase(100, 0) == 0
    assert marquee_phase(100, 1, 42) == 42
    assert abs(marquee_phase(100, 3, 42) - 26) < 1e-9


def test_marquee_phase_rejects_bad_width():
    assert marquee_phase(0, 10) == 0
    assert marquee_phase(-5, 10) == 0
    assert marquee_phase("x", 1) == 0
