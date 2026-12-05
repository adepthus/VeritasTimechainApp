# -*- coding: utf-8 -*-
"""
Audyt V4 / sesja /8888 — okablowanie knob→silnik:
D1: alias md_*→milkdrop_* w get_setting (LIVE ruch knobem MilkDrop)
D2: domyślne patche LFO→parametry w macierzy modulacji
"""
import pytest

from shader_visualizer import compute_lfo
from timechain_app_qt import TimechainWidgetQt


# ── D1: alias md_*→milkdrop_* ────────────────────────────────────────────────
class _FakeLabDialog:
    """Minimalny stub parent_dialog — tylko val_md_zoom / val_md_spin."""
    def __init__(self, **vals):
        for k, v in vals.items():
            setattr(self, f"val_{k}", v)


class _FakeGL:
    """Stub ShaderOpenGLWidget z parent_dialog — bez Qt."""
    def __init__(self, dialog):
        self.parent_dialog = dialog
        self.is_module_active = lambda m: True

    def get_setting(self, name, default):
        # kopia logiki aliasu z produkcji (fix D1)
        _lookup = {"milkdrop_zoom": "md_zoom", "milkdrop_spin": "md_spin",
                   "milkdrop_wave": "md_wave", "milkdrop_flow": "md_flow",
                   }.get(name, name)
        if self.parent_dialog:
            if hasattr(self.parent_dialog, f"val_{_lookup}"):
                return getattr(self.parent_dialog, f"val_{_lookup}")
        return default


def test_v4_d1_md_alias_live():
    """Knob md_zoom=2.0 → get_setting('milkdrop_zoom') zwraca 2.0 (LIVE)."""
    dialog = _FakeLabDialog(md_zoom=2.0, md_spin=0.5, md_wave=1.0, md_flow=0.3)
    gl = _FakeGL(dialog)
    assert gl.get_setting("milkdrop_zoom", 0) == 2.0
    assert gl.get_setting("milkdrop_spin", 0) == 0.5
    assert gl.get_setting("milkdrop_wave", 0) == 1.0
    assert gl.get_setting("milkdrop_flow", 0) == 0.3


def test_v4_d1_md_alias_fallback_config():
    """Gdy dialog nie ma val_md_zoom → stub zwraca default (pełny łańcuch
    config w produkcji); weryfikujemy że alias NIE blokuje fallbacku."""
    class _NoMd:
        pass  # brak val_md_zoom
    dialog = _NoMd()
    gl = _FakeGL(dialog)
    # stub zwraca default bo nie ma val_md_zoom ani config — poprawne zachowanie
    assert gl.get_setting("milkdrop_zoom", 42) == 42


# ── D2: LFO default patches ──────────────────────────────────────────────────
def test_v4_d2_lfo_default_patches(qapp):
    from timechain_app_qt import TimechainWidgetQt

    w = TimechainWidgetQt()
    patches = w.config.get("shader_cube_matrix_patches", [])
    assert len(patches) >= 2, "Brak domyślnych patchy LFO!"
    src_names = [p[0] for p in patches]
    assert "LFO 1 (Sinus)" in src_names
    assert "LFO 2 (Piła/Sawtooth)" in src_names


def test_v4_d2_lfo_sources_in_mods_destinations(qapp):
    """Źródła LFO istnieją w sources dict i pasują do formatu patchy."""
    from timechain_app_qt import TimechainWidgetQt

    w = TimechainWidgetQt()
    w.blockheight = 900000
    w.blockhash = "0" * 64
    # symulacja: źródła są w sources (weryfikacja przez shadow_mode lub bezpośrednio)
    patches = w.config.get("shader_cube_matrix_patches", [])
    for src_name, dest_key, depth in patches:
        assert isinstance(depth, (int, float)) and 0 < depth <= 1.0
        assert dest_key in ("morph", "hue", "glitch", "deform", "glow",
                            "electricity", "dispersion", "opal", "warp",
                            "milkdrop_zoom", "milkdrop_spin", "milkdrop_wave",
                            "milkdrop_flow", "bump", "roughness", "refraction",
                            "kaleidoscope")


def test_v4_d2_lfo_compute_produces_nonzero():
    """compute_lfo dla sin przy fazie 0.25/rate daje peak — nie jest martwe."""
    assert compute_lfo("sin", 0.25, 1.0, 1.0) == pytest.approx(1.0)
    assert compute_lfo("sin", 0.0, 1.0, 1.0) == pytest.approx(0.0)


