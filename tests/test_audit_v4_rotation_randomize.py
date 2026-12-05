# -*- coding: utf-8 -*-
"""
Audyt V4 / sesja /8888 — rotacja + randomize knoby i krosownica.
"""
import pytest
from timechain_app_qt import TimechainWidgetQt
from shader_visualizer import ShaderOpenGLWidget


def test_v4_rotation_randomize_config_default(qapp):
    w = TimechainWidgetQt()
    assert w.config.get("rotation_randomize_knobs") is False  # opt-in


def test_v4_rotation_randomize_method_exists():
    from shader_visualizer import ShaderOpenGLWidget
    assert hasattr(ShaderOpenGLWidget, "_randomize_on_rotation")


def test_v4_rotation_randomize_updates_config(qapp):
    """Wywołanie _randomize_on_rotation zmienia shader_cube_settings."""
    w = TimechainWidgetQt()
    w.blockheight = 900000
    w.blockhash = "0" * 64

    # Lekki stub z metodą bound z klasy produkcyjnej
    class _GLStub:
        canonical_sources = ["LFO 1 (Sinus)", "LFO 2 (Piła/Sawtooth)", "Audio: Całość"]
        MODULATION_DESTINATIONS = [("morph", "M"), ("hue", "H"), ("glow", "G")]
        parent_dialog = None
        parent_window = None
        gl_widget = None
        def update(self): pass
        def _resolve_main_app(self): return w

        def _resolve_main_app(self):
            return w

    gl = _GLStub()
    gl._randomize_on_rotation = ShaderOpenGLWidget._randomize_on_rotation.__get__(gl)
    gl._randomize_on_rotation(w)

    new_settings = w.config.get("shader_cube_settings", {})
    patches = w.config.get("shader_cube_matrix_patches", [])
    assert len(new_settings) > 0, "randomize nie zapisał settings"
    assert isinstance(patches, list), "patches nie są listą"


def test_v4_rotation_randomize_deterministic():
    import random as _r
    from shader_visualizer import random_knob_real
    kd = {"min": 0, "max": 100, "scale": 100.0, "decimals": 0}
    v1 = random_knob_real(kd, _r.Random(42))
    v2 = random_knob_real(kd, _r.Random(42))
    assert v1 == v2
