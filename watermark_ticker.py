# -*- coding: utf-8 -*-
"""Przesunięcie linii znaku wodnego jak pasek notowań."""


def marquee_phase(unit_px: float, elapsed_s: float, px_per_sec: float = 42.0) -> float:
    """Piksele w lewo w obrębie jednego powtórzenia napisu. 0 gdy brak szerokości."""
    try:
        unit = float(unit_px)
        speed = float(px_per_sec)
        elapsed = float(elapsed_s)
    except (TypeError, ValueError):
        return 0.0
    if unit <= 0 or speed <= 0:
        return 0.0
    if elapsed < 0:
        elapsed = 0.0
    return (elapsed * speed) % unit
