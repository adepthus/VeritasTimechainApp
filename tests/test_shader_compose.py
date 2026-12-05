# -*- coding: utf-8 -*-
"""Lab GLSL wrap must not redeclare uniforms — that ACCESS_VIOLATION'd the GL driver."""
import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shader_presets import PRESETS
from shader_visualizer import (
    collect_glsl_decl_names,
    parse_injected_decl_names,
    strip_injected_glsl_decls,
)

# Mirrors the Lab inject list (subset that collided with comma-grouped 129-256 headers).
_LAB_INJECT = """
uniform float u_time;
uniform vec3 u_color_neon;
uniform vec2 u_resolution;
uniform vec3 u_rotation;
uniform float u_scale;
varying vec2 v_uv;
uniform float u_bass;
uniform float u_mid;
uniform float u_treble;
uniform float u_beat;
uniform float u_waveform[64];
uniform float u_spectrum[64];
uniform float u_warp_freq;
uniform float u_deform_amp;
uniform float u_glitch_val;
uniform float u_hue_shift;
uniform float u_bump_strength;
uniform float u_roughness;
uniform float u_crystal_refraction;
uniform float u_internal_fractures;
uniform float u_price;
uniform float u_txs;
uniform float u_fee;
uniform float u_weight;
uniform float u_ecm;
uniform float u_halving_pct;
uniform float u_ots_levels;
uniform float u_speed_mult;
uniform float u_show_texture;
uniform sampler2D u_texture;
uniform float u_lock_geometry;
uniform float u_lock_texture;
uniform float u_freeze_rotation;
uniform float u_glow_intensity;
uniform float u_emboss_direction;
uniform float u_blockheight;
uniform float u_swatch_beat;
"""


class TestShaderCompose(unittest.TestCase):
    def test_strip_comma_grouped_uniforms(self):
        src = """#version 120
uniform float u_price, u_txs, u_fee, u_weight;
uniform float u_speed_mult, u_warp_freq;
uniform float u_only_preset;
"""
        declared = parse_injected_decl_names(_LAB_INJECT)
        out = strip_injected_glsl_decls(src, declared)
        names = collect_glsl_decl_names(out)
        self.assertEqual(names, ["u_only_preset"])
        self.assertNotIn("u_price", out)
        self.assertIn("u_only_preset", out)

    def test_bitcoin_new_preset_no_duplicate_uniforms_after_lab_strip(self):
        src = PRESETS["8. Sovereign ₿ Coin PBR 3D"]
        declared = parse_injected_decl_names(_LAB_INJECT)
        stripped = strip_injected_glsl_decls(src, declared)
        leftover = collect_glsl_decl_names(stripped)
        overlap = set(leftover) & declared
        self.assertEqual(overlap, set(), f"Lab wrap would redeclare: {sorted(overlap)}")
        composed = list(declared) + leftover
        dups = [n for n, c in Counter(composed).items() if c > 1]
        self.assertEqual(dups, [])

    def test_new_presets_uniforms_are_one_per_line(self):
        from shader_presets import NEW_PRESET_NAMES
        bad = []
        for name in NEW_PRESET_NAMES:
            src = PRESETS[name]
            for line in src.splitlines():
                s = line.strip()
                if s.startswith("uniform ") or s.startswith("varying "):
                    if "," in s:
                        bad.append(f"{name}: {s}")
        self.assertEqual(bad, [], "comma-grouped uniforms crash Windows GL on Lab inject")

    def test_all_presets_strip_clean_against_lab_inject(self):
        declared = parse_injected_decl_names(_LAB_INJECT)
        collisions = []
        for name, src in PRESETS.items():
            leftover = collect_glsl_decl_names(strip_injected_glsl_decls(src, declared))
            overlap = sorted(set(leftover) & declared)
            if overlap:
                collisions.append(f"{name}: {overlap}")
        self.assertEqual(collisions, [])


if __name__ == "__main__":
    unittest.main()
