# -*- coding: utf-8 -*-
"""Contrast + chrome remapping for neon dialog themes (no GUI)."""
from ui_theme import (
    NEON_THEME_MAP,
    contrast_ratio,
    rewrite_chrome_hexes,
    ui_theme_tokens,
)


class _Cfg:
    def __init__(self, theme="veritas", template="glass_shadow"):
        self._d = {"glass_neon_theme": theme, "widget_template": template}

    def get(self, key, default=None):
        return self._d.get(key, default)


def test_each_neon_theme_meets_wcag_aa():
    for theme in NEON_THEME_MAP:
        tokens = ui_theme_tokens(_Cfg(theme))
        ratio = contrast_ratio(tokens["fg_text"], tokens["bg_pane"])
        sec = contrast_ratio(tokens["fg_sec"], tokens["bg_pane"])
        assert ratio >= 4.5, f"{theme} fg_text vs bg_pane contrast {ratio:.2f} < 4.5"
        assert sec >= 4.5, f"{theme} fg_sec vs bg_pane contrast {sec:.2f} < 4.5"
        assert tokens["accent_fg"] in ("#000000", "#ffffff")


def test_minimalist_template_meets_wcag_aa():
    tokens = ui_theme_tokens(_Cfg("veritas", "minimalist"))
    assert contrast_ratio(tokens["fg_text"], tokens["bg_pane"]) >= 4.5
    assert contrast_ratio(tokens["fg_sec"], tokens["bg_pane"]) >= 4.5


def test_remap_replaces_e0e0e0():
    tokens = ui_theme_tokens(_Cfg("bitcoin"))
    out = rewrite_chrome_hexes("color: #E0E0E0; font-size: 11px;", tokens)
    assert "#E0E0E0" not in out
    assert "#e0e0e0" not in out.lower() or tokens["fg_text"].lower() == "#e0e0e0"
    assert tokens["fg_text"].lower() in out.lower()


def test_remap_preserves_status_colors():
    tokens = ui_theme_tokens(_Cfg("toxic"))
    err = rewrite_chrome_hexes("color: #E74C3C; font-weight: bold;", tokens)
    ok = rewrite_chrome_hexes("color: #2ECC71;", tokens)
    assert "#E74C3C" in err
    assert "#2ECC71" in ok


def test_hud_text_color_not_in_tokens():
    cfg = _Cfg("veritas")
    cfg._d["text_color"] = "#ff00aa"
    tokens = ui_theme_tokens(cfg)
    assert "#ff00aa" not in tokens.values()


def test_accent_button_fg_follows_luminance():
    tokens = ui_theme_tokens(_Cfg("outrun"))
    # hot pink accent should pick the higher-contrast of black/white
    assert contrast_ratio(tokens["accent_fg"], tokens["accent"]) >= contrast_ratio(
        "#000000" if tokens["accent_fg"] == "#ffffff" else "#ffffff",
        tokens["accent"],
    )
