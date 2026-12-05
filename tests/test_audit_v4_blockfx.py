# -*- coding: utf-8 -*-
"""
Audyt V4 / sesja /7777 — Block FX Engine + integracja (efekty per łańcuch,
cień HUD, hover scale). Silnik czysty (bez Qt) — testowalny headless.
"""
import math

import pytest

import block_fx_engine as bfx


# ── Biblioteka motywów ───────────────────────────────────────────────────────
def test_v4_theme_palettes_complete():
    assert set(bfx.THEME_PALETTES.keys()) == {"lightning", "fire", "water", "wind", "granite"}
    for key, pal in bfx.THEME_PALETTES.items():
        assert {"label", "core", "glow", "particles"} <= set(pal.keys())
        for ch in ("core", "glow", "particles"):
            assert len(pal[ch]) == 3 and all(0 <= v <= 255 for v in pal[ch])
    assert bfx.theme_palette("nieznany") == bfx.THEME_PALETTES["lightning"]


def test_v4_granite_variants_distinct():
    bases = {v: bfx.GRANITE_VARIANTS[v]["base"] for v in bfx.GRANITE_VARIANTS}
    assert len(set(bases.values())) == len(bases)  # każdy wariant inny
    assert bfx.granite_palette("nieznany") == bfx.GRANITE_VARIANTS["grey"]


def test_v4_generate_granite_returns_pil_image():
    pil = bfx.generate_granite(120, 80, "black", cell=3)
    assert pil.size == (120, 80)
    assert pil.mode == "RGBA"


# ── Wyładowania: złożoność + losowość ścieżek ───────────────────────────────
def test_v4_discharge_complexity_scales_segments():
    import random
    lo = bfx.generate_discharge(400, 300, 1, rng=random.Random(7))
    hi = bfx.generate_discharge(400, 300, 5, rng=random.Random(7))
    lo_pts = sum(len(p) for p in lo["paths"])
    hi_pts = sum(len(p) for p in hi["paths"])
    assert hi_pts > lo_pts * 2
    assert len(lo["paths"]) >= 1
    assert len(hi["particles"]) > len(lo["particles"])
    assert len(hi.get("cracks", [])) >= 4  # pęknięcia granitowe


def test_v4_discharge_paths_differ_every_time():
    """Każde zdarzenie bloku = INNE ścieżki wyładowań."""
    import random
    a = bfx.generate_discharge(400, 300, 3, rng=random.Random(1))
    b = bfx.generate_discharge(400, 300, 3, rng=random.Random(2))
    fa = [tuple(round(c, 2) for pt in p for c in pt) for p in a["paths"]]
    fb = [tuple(round(c, 2) for pt in p for c in pt) for p in b["paths"]]
    assert fa != fb


def test_v4_discharge_complexity_clamped():
    import random
    d = bfx.generate_discharge(400, 300, 99, rng=random.Random(3))
    assert d["preset"] == bfx.COMPLEXITY_PRESETS[5]


# ── Grawerowanie: offsety światła/cienia ─────────────────────────────────────
def test_v4_engrave_offsets_directions():
    # kąt 0°: cień w prawo → ciemny (+d,0), jasny po przeciwnej (-d,0)
    dxl, dyl, dxd, dyd = bfx.engrave_offsets(0, 2)
    assert (dxd, dyd) == (2, 0) and (dxl, dyl) == (-2, 0)
    # kąt 90°: cień w dół
    dxl, dyl, dxd, dyd = bfx.engrave_offsets(90, 2)
    assert (dxd, dyd) == pytest.approx((0, 2), abs=1e-9)
    assert (dxl, dyl) == pytest.approx((0, -2), abs=1e-9)


# ── Hover scale ──────────────────────────────────────────────────────────────
def test_v4_hover_scale_interpolates_and_snaps():
    v = bfx.next_hover_scale(1.0, 1.2, 0.5)
    assert 1.0 < v < 1.2
    v = bfx.next_hover_scale(v, 1.2, 0.5)
    assert v <= 1.2
    # snap przy zbliżeniu
    assert bfx.next_hover_scale(1.1999, 1.2, 0.1) == 1.2


def test_v4_fx_progress_bounds():
    assert bfx.fx_progress(1000, 0, 2000) == 0.5
    assert bfx.fx_progress(5000, 0, 2000) == 1.0
    assert bfx.fx_progress(0, 1000, 2000) == 0.0
    assert bfx.fx_progress(1000, 0, 0) == 1.0


# ── Integracja z widgetem ────────────────────────────────────────────────────
def test_v4_widget_triggers_blockfx_per_chain(qapp):
    from timechain_app_qt import TimechainWidgetQt

    w = TimechainWidgetQt()
    w.blockheight = 900000
    w.blockhash = "0" * 64
    # "pierwszy" odczyt — ustawia prev bez triggera
    w._maybe_trigger_blockfx(900000, 900000)
    assert w.blockfx["a"]["active"] is False

    # wzrost L1-A → efekt A aktywny, L1-B nieaktywny
    w._maybe_trigger_blockfx(900001, 900000)
    assert w.blockfx["a"]["active"] is True
    assert w.blockfx["b"]["active"] is False
    assert w.blockfx["a"]["data"] is not None
    assert len(w.blockfx["a"]["data"]["paths"]) >= 1


def test_v4_widget_blockfx_disabled_no_trigger(qapp):
    from timechain_app_qt import TimechainWidgetQt

    w = TimechainWidgetQt()
    w.blockheight = 900000
    w.config.set("blockfx_a_enabled", False)
    w._maybe_trigger_blockfx(900000, 0)
    w._maybe_trigger_blockfx(900001, 0)
    assert w.blockfx["a"]["active"] is False


def test_v4_config_defaults_present(qapp):
    from timechain_app_qt import TimechainWidgetQt

    w = TimechainWidgetQt()
    keys = [
        "blockfx_a_enabled", "blockfx_a_theme", "blockfx_a_complexity",
        "blockfx_a_duration_ms", "blockfx_a_color_mode",
        "blockfx_b_enabled", "blockfx_b_theme", "blockfx_b_complexity",
        "granite_variant", "granite_hold_ms", "granite_engrave_text",
        "hud_text_shadow_enabled", "hud_text_shadow_style",
        "hud_text_shadow_angle", "hud_text_shadow_distance",
        "hud_text_shadow_sync_watermark",
        "hover_scale_enabled", "hover_scale_min", "hover_scale_max",
        "hover_scale_speed",
    ]
    for k in keys:
        assert w.config.get(k) is not None, f"brak defaultu: {k}"
