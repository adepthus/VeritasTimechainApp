#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Veritas Timechain App — GPU Shader Visualizer Lab (Winamp GFX Module)
=====================================================================
Umożliwia real-time kompilację i edycję shaderów fragmentacyjnych (GLSL)
na sześcianie 3D. Zawiera bibliotekę spektakularnych matematycznych presetów
sprzężonych bezpośrednio z telemetrią sieci Bitcoin.
"""
from ui_theme import configure_unclipped_tabs

import sys
import os
import math
import time
import logging
import json
import random
import re

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QComboBox, 
    QSlider, QLabel, QPlainTextEdit, QPushButton, QSpinBox, QDoubleSpinBox,
    QTabWidget, QWidget, QFrame, QSizePolicy, QCheckBox, QGroupBox, QListWidget, QListWidgetItem, QScrollArea,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter, QFileDialog, QMessageBox, QTextEdit, QLineEdit,
    QRadioButton, QButtonGroup, QOpenGLWidget, QStyledItemDelegate, QStyle, QGraphicsDropShadowEffect,
    QShortcut, QSizeGrip, QMenu
)
from PyQt5.QtCore import Qt, QTimer, QPoint, QPointF, QRect, QRectF, QSize
from PyQt5.QtGui import (
    QColor, QFont, QMouseEvent, QVector2D, QVector3D, QPainter, QImage, QPixmap,
    QOpenGLShader, QOpenGLShaderProgram, QOpenGLContext, QSurfaceFormat,
    QPen, QBrush, QRadialGradient, QLinearGradient, QSyntaxHighlighter, QTextCharFormat, QTextLayout,
    QKeySequence
)

from qt_compat import create_font
from timechain_config import WIDGET_SHAPES, get_asset_path


# ==========================================
# DEFINICJE PRESETÓW SHADERÓW (GLSL ES 2.0)
# ==========================================

from shader_presets import (
    PRESETS,
    ShaderPresetManager,
    CYBER_HOLOGRAM_SHADER,
    NEON_PLASMA_SHADER,
    QUANTUM_CORE_SHADER,
    MATRIX_CODE_SHADER,
    OUTRUN_GRID_SHADER,
    TRANSPARENT_GEL_SHADER,
    LIQUID_MERCURY_SHADER,
    LIGHT_MARBLE_SHADER,
    GOLDEN_AMBER_SHADER,
    DARK_OBSIDIAN_RIFT_SHADER,
    MANDELBOX_FRACTAL_SHADER,
    NEON_VOXEL_SHADER,
    BITCOIN_ORANGE_SHADER,
    ENTROPY_FIELD_SHADER,
    HALVING_SPIRAL_SHADER,
    MERKLE_BLOOM_SHADER,
    OSCILLOSCOPE_RING_SHADER,
    SPECTRUM_RADIAL_BARS_SHADER,
    SUPERSCOPE_ORBIT_SHADER,
    PLASMA_TUNNEL_SHADER,
    QUANTUM_WORMHOLE_SHADER,
    COSMIC_NEBULA_SHADER,
    CYBER_CIRCUIT_SHADER,
    MERKLE_CASCADE_SHADER,
    BIO_RESONANCE_SHADER,
    HALVING_STAR_SHADER,
    SOUND_WAVE_SHADER,
    BLOCK_CELESTIAL_SHADER,
    MOEBIUS_WARP_SHADER,
    MENGER_SPONGE_SHADER,
    REACTION_DIFFUSION_SHADER,
    LORENZ_ATTRACTOR_SHADER,
    VS_QUAD_SOURCE
)

THEME_PALETTES = {
    "veritas": {
        "primary": "#00ffcc",
        "secondary": "#a855f7",
        "accent": "#38bdf8",
        "bg_dark": "#060a14",
        "bg_panel": "#0a1122",
        "bg_sub": "#0f172a",
        "border": "#1e293b",
        "border_glow": "#00ffcc",
        "text": "#e2e8f0",
        "text_dim": "#94a3b8",
        "tab_active_bg": "#152035",
        "slider_groove": "#1e293b"
    },
    "matrix": {
        "primary": "#00ff41",
        "secondary": "#008f11",
        "accent": "#39ff14",
        "bg_dark": "#020b05",
        "bg_panel": "#051a0b",
        "bg_sub": "#082611",
        "border": "#0f3d1b",
        "border_glow": "#00ff41",
        "text": "#dcfce7",
        "text_dim": "#86efac",
        "tab_active_bg": "#0c3016",
        "slider_groove": "#0f3d1b"
    },
    "icefire": {
        "primary": "#38bdf8",
        "secondary": "#f97316",
        "accent": "#00e5ff",
        "bg_dark": "#070d18",
        "bg_panel": "#101c30",
        "bg_sub": "#182844",
        "border": "#1e3a5f",
        "border_glow": "#38bdf8",
        "text": "#f0f9ff",
        "text_dim": "#93c5fd",
        "tab_active_bg": "#1c3254",
        "slider_groove": "#1e3a5f"
    },
    "outrun": {
        "primary": "#ff007f",
        "secondary": "#00f0ff",
        "accent": "#f43f5e",
        "bg_dark": "#11081f",
        "bg_panel": "#1e0e35",
        "bg_sub": "#2d154f",
        "border": "#4c1d95",
        "border_glow": "#ff007f",
        "text": "#fdf2f8",
        "text_dim": "#f472b6",
        "tab_active_bg": "#381a64",
        "slider_groove": "#4c1d95"
    },
    "cyberpunk": {
        "primary": "#ffe600",
        "secondary": "#06b6d4",
        "accent": "#facc15",
        "bg_dark": "#0f0f17",
        "bg_panel": "#1a1a2e",
        "bg_sub": "#252542",
        "border": "#3f3f6e",
        "border_glow": "#ffe600",
        "text": "#fef9c3",
        "text_dim": "#fde047",
        "tab_active_bg": "#323258",
        "slider_groove": "#3f3f6e"
    },
    "toxic": {
        "primary": "#a3e635",
        "secondary": "#c084fc",
        "accent": "#22c55e",
        "bg_dark": "#091206",
        "bg_panel": "#11220c",
        "bg_sub": "#193312",
        "border": "#28521c",
        "border_glow": "#a3e635",
        "text": "#f7fee7",
        "text_dim": "#bef264",
        "tab_active_bg": "#214218",
        "slider_groove": "#28521c"
    },
    "bitcoin": {
        "primary": "#f7931a",
        "secondary": "#eab308",
        "accent": "#ff9900",
        "bg_dark": "#140d04",
        "bg_panel": "#241808",
        "bg_sub": "#36240d",
        "border": "#543714",
        "border_glow": "#f7931a",
        "text": "#fffbeb",
        "text_dim": "#fde68a",
        "tab_active_bg": "#452d11",
        "slider_groove": "#543714"
    }
}

def get_theme_palette(parent_window=None):
    theme = "veritas"
    if parent_window:
        if hasattr(parent_window, "config"):
            theme = str(parent_window.config.get("glass_neon_theme", "veritas")).lower()
        elif hasattr(parent_window, "parent_window") and hasattr(parent_window.parent_window, "config"):
            theme = str(parent_window.parent_window.config.get("glass_neon_theme", "veritas")).lower()
    return THEME_PALETTES.get(theme, THEME_PALETTES["veritas"])

# ==========================================
# OPENGL WIDGET RENDERUJĄCY SHADERY GLSL
# ==========================================

def compute_lfo(shape: str, t: float, rate_hz: float, depth: float = 1.0) -> float:
    """
    Czysty oscylator LFO (V3): kształt × czas × częstotliwość [Hz] × głębokość.
    Zwraca wartość w [-depth, +depth]. Testowalny bez Qt/OpenGL.

    shape: 'sin' | 'saw' | 'tri' | 'square'
    """
    rate_hz = max(0.0, float(rate_hz))
    depth = max(0.0, min(2.0, float(depth)))
    phase = (max(0.0, float(t)) * rate_hz) % 1.0
    if shape == "sin":
        val = math.sin(phase * 2.0 * math.pi)
    elif shape == "saw":
        val = phase * 2.0 - 1.0
    elif shape == "tri":
        val = abs(phase * 2.0 - 1.0) * 2.0 - 1.0
    elif shape == "square":
        val = 1.0 if phase < 0.5 else -1.0
    else:
        val = 0.0
    return val * depth


def random_knob_real(knob_def: dict, rng=None) -> float:
    """
    Czysta funkcja losowania wartości knob-a (V3).
    Zwraca wartość REAL w granicach [min/scale, max/scale], zaokrągloną do decimals.
    """
    import random as _random_mod
    rng = rng if rng is not None else _random_mod
    sc = float(knob_def.get("scale", 100.0))
    dec = int(knob_def.get("decimals", 0))
    raw = rng.randint(int(knob_def["min"]), int(knob_def["max"]))
    return round(raw / sc, dec)


_GLSL_DECL_LINE_RE = re.compile(
    r"^([ \t]*)(uniform|varying)([ \t]+)([\w\d_]+)([ \t]+)([^\n;]+);([ \t]*\r?\n?)",
    re.MULTILINE,
)


def parse_injected_decl_names(decls_raw: str) -> set:
    """Nazwy uniform/varying z bloku wstrzykiwanego przez Lab (jedna lub lista przecinkowa)."""
    names = set()
    for line in decls_raw.strip().splitlines():
        line_str = line.strip()
        if not line_str or line_str.startswith("//"):
            continue
        parts = line_str.rstrip(";").split()
        if len(parts) >= 3 and parts[0] in ("uniform", "varying"):
            for token in " ".join(parts[2:]).split(","):
                base = token.strip().split("[")[0].strip()
                if base:
                    names.add(base)
    return names


def strip_injected_glsl_decls(fs_code: str, declared_names: set) -> str:
    """Usuwa z presetu nazwy, które Lab wstrzyknie sam — także z `uniform float a, b, c;`."""
    def _rewrite(m):
        indent, kind, sp1, typ, sp2, names_blob, tail = m.groups()
        kept = []
        for part in names_blob.split(","):
            part = part.strip()
            if not part:
                continue
            base = part.split("[")[0].strip()
            if base not in declared_names:
                kept.append(part)
        if not kept:
            return ""
        return f"{indent}{kind}{sp1}{typ}{sp2}{', '.join(kept)};{tail}"
    return _GLSL_DECL_LINE_RE.sub(_rewrite, fs_code)


def collect_glsl_decl_names(fs_code: str) -> list:
    """Wszystkie nazwy uniform/varying w źródle (do testów duplikatów)."""
    names = []
    for m in _GLSL_DECL_LINE_RE.finditer(fs_code):
        for part in m.group(6).split(","):
            part = part.strip()
            if not part:
                continue
            names.append(part.split("[")[0].strip())
    return names


class ShaderOpenGLWidget(QOpenGLWidget):
    def __init__(self, parent=None):
        parent_name = parent.__class__.__name__ if parent else ""
        self.is_companion = "Companion" in parent_name
        # Przezroczysty bufor na płótnie HUD. W oknie Companion AMD zostawia czerń,
        # gdy powierzchnia ma kanał alpha i leży na warstwowym oknie.
        fmt = QSurfaceFormat()
        fmt.setAlphaBufferSize(0 if self.is_companion else 8)
        # MSAA + przezroczyste AlwaysStackOnTop = Access Violation na sterownikach AMD
        fmt.setSamples(0)
        
        super().__init__(parent)
        self.setFormat(fmt)
        if self.is_companion:
            self.setAttribute(Qt.WA_AlwaysStackOnTop, False)
            self.setAttribute(Qt.WA_TranslucentBackground, False)
        else:
            self.setAttribute(Qt.WA_AlwaysStackOnTop, True)
            self.setAttribute(Qt.WA_TranslucentBackground, True)
        
        self.parent_dialog = parent
        self.program = None
        self.gl = None
        self.time = 0.0
        # FIX (audyt V3/SYNC-1): stałe += 0.016 dryfowało względem zegara
        # ściennego pod obciążeniem (timery Qt się kumulują) → BPM-envelopes
        # i telemetria rozjeżdżały się z HUD/audio. Od teraz prawdziwy dt.
        self._last_tick = None
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)  # ~60 FPS target
        
        # Mouse rotation vars
        self.user_rot_x = 0.5
        self.user_rot_y = 0.5
        self.last_pos = QPoint()
        
        self.scale_factor = 1.0
        self.active_preset_name = None
        self.current_fs_code = PRESETS["1. Cyber Hologram"]
        self._gl_lite_compose = False
        self._gl_paused = False
        self._compile_queued = False
        self._pending_preset = None
        self._program_cache = {}
        self._amd_compile_count = 0
        self._amd_last_force_compile = 0.0
        self.gl_texture = None
        
        # Sprawdzamy czy rodzicem jest widget głównego pulpitu (TimechainCanvasWidget)
        parent_class_name = self.parent().__class__.__name__ if self.parent() else ""
        self.is_desktop = "Canvas" in parent_class_name
        # GFX Lab musi móc kompilować na kliknięcie; freeze dotyczy rotacji pulpitu/wygaszacza
        self._amd_interactive = "LabDialog" in parent_class_name or "ShaderLab" in parent_class_name

    def tick(self):
        if getattr(self, "_gl_paused", False):
            self._last_tick = None
            return
        if not self.isVisible():
            # Resetujemy kotwicę czasu, aby po powrocie widoczności nie zrobić
            # gigantycznego skoku dt (clamp poniżej i tak by go ograniczył).
            self._last_tick = None
            return
        from time import perf_counter
        now = perf_counter()
        if self._last_tick is None:
            dt = 0.016
        else:
            dt = max(0.0, min(0.05, now - self._last_tick))  # clamp 50 ms (V3/SYNC-1)
        self._last_tick = now
        self.time += dt
        if getattr(self, "_plate_capture_only", False):
            return
        self.update()

    def set_gl_paused(self, paused: bool):
        """Zatrzymuje timer i kompilację GLSL (dialogi / wygaszacz) — AMD AV przy drugim kontekście."""
        self._gl_paused = bool(paused)
        if paused:
            if self.timer.isActive():
                self.timer.stop()
        else:
            if not self.timer.isActive():
                self.timer.start(16)
            self.update()

    def _defer_preset_compile(self, preset_name: str):
        """Kompilacja poza paintGL — w klatce rysowania AMD Adrenalin pada native AV."""
        if not preset_name:
            return
        plate_cycle = bool(getattr(self, "_plate_opaque_window", False))
        if getattr(self, "_gl_lite_compose", False) and getattr(self, "_amd_compile_count", 0) >= 1:
            if not getattr(self, "_amd_interactive", False) and not plate_cycle:
                self.active_preset_name = preset_name
                self._pending_preset = None
                return
        self._pending_preset = preset_name
        if getattr(self, "_gl_paused", False):
            return
        if getattr(self, "_compile_queued", False):
            return
        self._compile_queued = True
        QTimer.singleShot(0, self._flush_pending_compile)

    def _flush_pending_compile(self):
        self._compile_queued = False
        if getattr(self, "_gl_paused", False):
            return
        name = getattr(self, "_pending_preset", None)
        if not name or name == self.active_preset_name:
            return
        cache = getattr(self, "_program_cache", None) or {}
        if name in cache:
            self.program = cache[name]
            self.active_preset_name = name
            self.current_fs_code = PRESETS.get(name, CYBER_HOLOGRAM_SHADER)
            self.update()
            return
        plate_cycle = bool(getattr(self, "_plate_opaque_window", False))
        if getattr(self, "_gl_lite_compose", False) and getattr(self, "_amd_compile_count", 0) >= 1:
            if not getattr(self, "_amd_interactive", False) and not plate_cycle:
                logging.debug("[ShaderOpenGLWidget] AMD: skip compile of %s (driver compile budget)", name)
                self.active_preset_name = name
                self._pending_preset = None
                return
        ctx = self.context()
        if not ctx or not ctx.isValid():
            return
        try:
            self.makeCurrent()
            self.current_fs_code = PRESETS.get(name, CYBER_HOLOGRAM_SHADER)
            err = self.compile_current_shader()
            if err == "deferred":
                self._pending_preset = name
                QTimer.singleShot(1600, self._flush_pending_compile)
                return
            self.active_preset_name = name
            if err:
                logging.error("[ShaderOpenGLWidget] compile %s failed: %s", name, str(err)[:400])
            else:
                logging.info("[ShaderOpenGLWidget] GLSL compile OK: %s", name)
        except Exception:
            logging.exception("[ShaderOpenGLWidget] compile %s", name)
            self.active_preset_name = name
        finally:
            try:
                self.doneCurrent()
            except Exception:
                pass
            self.update()

    def is_module_active(self, module_name):
        """Sprawdza czy dany moduł efektów GFX jest aktywny (brak bypassu)."""
        if self.parent_dialog and hasattr(self.parent_dialog, f"module_{module_name}_active"):
            return getattr(self.parent_dialog, f"module_{module_name}_active")
        
        main_win = self._resolve_main_app()
        if main_win and hasattr(main_win, "config"):
            return main_win.config.get(f"module_{module_name}_active", True)
        return True

    def _resolve_main_app(self):
        """Zwraca instancję TimechainWidgetQt z obiektem .config bez względu na hierarchię okien."""
        if hasattr(self, "parent_window") and self.parent_window and hasattr(self.parent_window, "config"):
            return self.parent_window
        if hasattr(self, "parent_dialog") and self.parent_dialog:
            pd = self.parent_dialog
            if hasattr(pd, "config"):
                return pd
            if hasattr(pd, "parent_widget") and pd.parent_widget and hasattr(pd.parent_widget, "config"):
                return pd.parent_widget
            if hasattr(pd, "window") and pd.window() and hasattr(pd.window(), "config"):
                return pd.window()
        p = self.parent()
        while p is not None:
            if hasattr(p, "config"):
                return p
            if hasattr(p, "parent_widget") and p.parent_widget and hasattr(p.parent_widget, "config"):
                return p.parent_widget
            if hasattr(p, "window") and p.window() and hasattr(p.window(), "config"):
                return p.window()
            p = p.parent()
        return None

    def get_setting(self, name, default):
        """Pomocnicza metoda pobierająca konfigurację z dialogu LAB lub z głównej aplikacji."""
        if hasattr(self, "settings") and name in self.settings:
            return self.settings[name]

        # Jeśli dany moduł jest wyłączony, zwracamy neutralne wartości domyślne (bypass)
        if name in ["speed", "warp", "deform", "glitch", "hue"]:
            if not self.is_module_active("warp"):
                return 0.0
                
        if name in ["bump", "roughness", "opal", "dispersion"]:
            if not self.is_module_active("optics"):
                return 0.0
        if name == "refraction":
            if not self.is_module_active("optics"):
                return 1.0  # współczynnik załamania powietrza/próżni
                
        if name in ["glow", "fractures", "morph", "electricity", "kaleidoscope"]:
            if not self.is_module_active("fx"):
                return 0.0
                
        if name in ["milkdrop_zoom", "milkdrop_spin", "milkdrop_wave", "milkdrop_flow"]:
            if not self.is_module_active("milkdrop"):
                return 0.0
        # Sytuacja A: Uruchomione w oknie dialogowym VeritasShaderLabDialog (odczyt z kontrolek UI)
        if self.parent_dialog:
            # FIX (sesja /8888 D1): aliasy kluczy knob→silnik — knoby RACK D piszą
            # val_md_zoom, silnik czyta milkdrop_zoom; bez aliasu LIVE ruch knobem
            # był martwy (efekt dopiero po Zastosuj).
            _lookup = {"milkdrop_zoom": "md_zoom", "milkdrop_spin": "md_spin",
                       "milkdrop_wave": "md_wave", "milkdrop_flow": "md_flow",
                       "lfo1_rate": "lfo1_rate", "lfo1_depth": "lfo1_depth",
                       "lfo2_rate": "lfo2_rate", "lfo2_depth": "lfo2_depth",
                       }.get(name, name)
            if hasattr(self.parent_dialog, f"val_{_lookup}"):
                return getattr(self.parent_dialog, f"val_{_lookup}")
            if hasattr(self.parent_dialog, f"chk_{_lookup}"):
                chk = getattr(self.parent_dialog, f"chk_{_lookup}")
                if hasattr(chk, "isChecked"): return chk.isChecked()
            if hasattr(self.parent_dialog, f"spin_{_lookup}"):
                spn = getattr(self.parent_dialog, f"spin_{_lookup}")
                if hasattr(spn, "value"): return spn.value()
            if hasattr(self.parent_dialog, f"slider_{_lookup}"):
                sld = getattr(self.parent_dialog, f"slider_{_lookup}")
                if hasattr(sld, "value"): return sld.value()
                
            if hasattr(self.parent_dialog, "combo_presets"):
                if name == "preset": return self.parent_dialog.combo_presets.currentText()
                if name == "font_bold": return self.parent_dialog.chk_font_bold.isChecked()
                if name == "font_italic": return self.parent_dialog.chk_font_italic.isChecked()
                if name == "font_color": return self.parent_dialog.combo_font_color.currentText()
                if name == "emboss_direction": return self.parent_dialog.combo_emboss_direction.currentText()
                if name == "show_texture": return self.parent_dialog.chk_show_texture.isChecked()
                if name == "lock_geometry": return self.parent_dialog.chk_lock_geometry.isChecked()
                if name == "lock_texture": return self.parent_dialog.chk_lock_texture.isChecked()
                if name == "freeze_rotation": return self.parent_dialog.chk_freeze_rotation.isChecked()
                if name == "axis_x": return self.parent_dialog.chk_axis_x.isChecked()
                if name == "axis_y": return self.parent_dialog.chk_axis_y.isChecked()
                if name == "axis_z": return self.parent_dialog.chk_axis_z.isChecked()
                if name == "material_mode": return self.parent_dialog.combo_material.currentIndex()
                if name == "kalejdoskop_active":
                    if hasattr(self.parent_dialog, "chk_kalejdo_active"): return self.parent_dialog.chk_kalejdo_active.isChecked()
                    if hasattr(self.parent_dialog, "val_kalejdoskop_active"): return bool(self.parent_dialog.val_kalejdoskop_active)
                if name == "kalejdoskop_sides":
                    if hasattr(self.parent_dialog, "spin_k_sides"): return self.parent_dialog.spin_k_sides.value()
                    if hasattr(self.parent_dialog, "val_kalejdoskop_sides"): return self.parent_dialog.val_kalejdoskop_sides
                if name == "kalejdoskop_mirrors":
                    if hasattr(self.parent_dialog, "chk_k_mirrors"): return self.parent_dialog.chk_k_mirrors.isChecked()
                    if hasattr(self.parent_dialog, "val_kalejdoskop_mirrors"): return bool(self.parent_dialog.val_kalejdoskop_mirrors)
                if name == "kalejdoskop_prisms":
                    if hasattr(self.parent_dialog, "slider_k_prisms"): return self.parent_dialog.slider_k_prisms.value() / 100.0
                    if hasattr(self.parent_dialog, "val_kalejdoskop_prisms"): return self.parent_dialog.val_kalejdoskop_prisms
                if name == "kalejdoskop_transition_dur":
                    if hasattr(self.parent_dialog, "spin_k_trans"): return self.parent_dialog.spin_k_trans.value()
                    if hasattr(self.parent_dialog, "val_kalejdoskop_transition_dur"): return self.parent_dialog.val_kalejdoskop_transition_dur
            
            # Sytuacja B: Uruchomione w głównym TimechainCanvasWidget / VeritasFloatingCompanion3D (odczyt z config)
            main_app = self._resolve_main_app()
            if main_app and hasattr(main_app, "config"):
                if name in ["preset", "kalejdoskop_active", "kalejdoskop_sides", "kalejdoskop_mirrors", "kalejdoskop_prisms", "kalejdoskop_speed", "kalejdoskop_transition_dur", "preset_transition_type", "preset_transition_duration"]:
                    return main_app.config.get(name, default)
                cfg = main_app.config.get("shader_cube_settings", {})
                return cfg.get(name, default)
                    
        else:
            # Sytuacja C: Uruchomione bez parent_dialog (np. w testach lub w osobnym widżecie)
            main_app = self._resolve_main_app()
            if main_app and hasattr(main_app, "config"):
                if name in ["preset", "kalejdoskop_active", "kalejdoskop_sides", "kalejdoskop_mirrors", "kalejdoskop_prisms", "kalejdoskop_speed", "kalejdoskop_transition_dur", "preset_transition_type", "preset_transition_duration"]:
                    return main_app.config.get(name, default)
                cfg = main_app.config.get("shader_cube_settings", {})
                return cfg.get(name, default)
                
        return default

    def _randomize_on_rotation(self, main_win, next_preset=None):
        """Sesja /8888: losuje knoby + krosownicę przy każdej rotacji presetu.
        Zwiększa liczbę unikalnych permutacji wizualnych bez ingerencji użytkownika."""
        import random as _r
        if not hasattr(main_win, "config"):
            return
        cfg = main_win.config

        # 1. Losuj knoby (RACK_CONFIG + FX3D_RACK_CONFIG → shader_cube_settings)
        settings = cfg.get("shader_cube_settings", {})
        for rack in list(getattr(self, "RACK_CONFIG", [])) + list(getattr(self, "FX3D_RACK_CONFIG", [])):
            for knob_def in rack.get("knobs", []):
                k = knob_def["key"]
                sc = float(knob_def.get("scale", 100.0))
                raw = _r.randint(int(knob_def["min"]), int(knob_def["max"]))
                settings[k] = round(raw / sc, 3)
        # LFO rate/depth też losowane
        settings["lfo1_rate"] = round(_r.uniform(0.2, 3.0), 2)
        settings["lfo1_depth"] = round(_r.uniform(0.2, 1.0), 2)
        settings["lfo2_rate"] = round(_r.uniform(0.5, 5.0), 2)
        settings["lfo2_depth"] = round(_r.uniform(0.1, 0.8), 2)
        cfg.set("shader_cube_settings", settings)

        # 2. Losuj krosownicę (matrix patches) — 15% komórek
        all_srcs = list(self.canonical_sources) if hasattr(self, "canonical_sources") else []
        all_dests = [dk for dk, _dl in (self.MODULATION_DESTINATIONS if hasattr(self, "MODULATION_DESTINATIONS") else [])]
        patches = []
        for src in all_srcs:
            for dst in all_dests:
                if _r.random() < 0.08:
                    depth = round(_r.uniform(0.05, 0.5), 2)
                    patches.append((src, dst, depth))
        cfg.set("shader_cube_matrix_patches", patches)
        cfg.save()

        # 3. Odśwież Lab (jeśli otwarty)
        if self.parent_dialog and hasattr(self.parent_dialog, "matrix_table"):
            try:
                saved_patches = cfg.get("shader_cube_matrix_patches", [])
                dest_keys = [dk for dk, _dl in self.parent_dialog.MODULATION_DESTINATIONS]
                for r in range(self.parent_dialog.matrix_table.rowCount()):
                    for c in range(self.parent_dialog.matrix_table.columnCount()):
                        item = self.parent_dialog.matrix_table.item(r, c)
                        if item:
                            item.setText("")
                for src_name, dst_key, depth in saved_patches:
                    if dst_key in dest_keys and src_name in self.parent_dialog.canonical_sources:
                        r_idx = dest_keys.index(dst_key)
                        c_idx = self.parent_dialog.canonical_sources.index(src_name)
                        cell = self.parent_dialog.matrix_table.item(r_idx, c_idx)
                        if cell:
                            cell.setText(f"{int(depth * 100)}%")
            except Exception:
                pass

        self.update()
        active_p = next_preset or (cfg.get("preset") if hasattr(cfg, "get") else "?")
        print(f"[Rotacja] 🎲 Knoby + krosownica wylosowane (preset: {active_p})")

    def _get_main_window(self):
        """Wyszukuje instancję głównego okna TimechainWidgetQt."""
        if hasattr(self, "parent_window") and self.parent_window:
            return self.parent_window
        if self.parent_dialog:
            if hasattr(self.parent_dialog, "parent_window") and self.parent_dialog.parent_window:
                return self.parent_dialog.parent_window
            if hasattr(self.parent_dialog, "parent") and self.parent_dialog.parent():
                p = self.parent_dialog.parent()
                if hasattr(p, "window") and p.window():
                    return p.window()
            if hasattr(self.parent_dialog, "window") and self.parent_dialog.window():
                return self.parent_dialog.window()
        if self.parent():
            p = self.parent()
            if hasattr(p, "window") and p.window():
                return p.window()
            return p
        return None

    def _collect_stamp_telemetry(self) -> dict:
        """Collect live dual-chain telemetry from the main window or Lab net_data."""
        data = {
            "price": 0.0,
            "price_xtb": 0.0,
            "sats_per_usd": 0,
            "txs": 0,
            "fee": 0.0,
            "fee_estimate_ok": True,
            "weight": 0.0,
            "blockheight": 0,
            "blockheight_b": 0,
            "blockhash": "",
            "blockhash_b": "",
            "seal_id": "",
            "current_glyph": "",
            "swatch_str": "",
            "watermark_lines": [],
        }

        main_win = self._get_main_window()
        if main_win is not None:
            try:
                data["blockheight"] = int(getattr(main_win, "blockheight", 0) or 0)
            except (TypeError, ValueError):
                data["blockheight"] = 0
            try:
                data["blockheight_b"] = int(getattr(main_win, "blockheight_b", 0) or 0)
            except (TypeError, ValueError):
                data["blockheight_b"] = 0
            data["blockhash"] = str(getattr(main_win, "blockhash", "") or "").strip()
            data["blockhash_b"] = str(getattr(main_win, "blockhash_b", "") or "").strip()
            data["seal_id"] = str(getattr(main_win, "seal_id", "") or "").strip()
            data["current_glyph"] = str(getattr(main_win, "current_glyph", "") or "").strip()
            if hasattr(main_win, "_get_swatch_time"):
                try:
                    data["swatch_str"] = str(main_win._get_swatch_time() or "").strip()
                except (RuntimeError, ValueError, TypeError, AttributeError) as err:
                    logging.debug("Unable to read swatch time from main window: %s", err)
            if hasattr(main_win, "render_watermark_text"):
                try:
                    w_raw = main_win.render_watermark_text()
                    if w_raw:
                        data["watermark_lines"] = [line.strip() for line in str(w_raw).splitlines() if line.strip()]
                except (RuntimeError, ValueError, TypeError, AttributeError) as err:
                    logging.debug("Unable to render watermark lines from main window: %s", err)

            py_data = getattr(main_win, "pyblock_data", None)
            if isinstance(py_data, dict):
                try:
                    data["price"] = float(py_data.get("price_usd_core") or py_data.get("price_usd") or 0.0)
                except (TypeError, ValueError):
                    data["price"] = 0.0
                try:
                    data["price_xtb"] = float(py_data.get("price_usd_xtb") or 0.0)
                except (TypeError, ValueError):
                    data["price_xtb"] = 0.0
                try:
                    sats_raw = int(py_data.get("sats_per_usd_core") or py_data.get("sats_per_usd") or 0)
                except (TypeError, ValueError):
                    sats_raw = 0
                if sats_raw > 0:
                    data["sats_per_usd"] = sats_raw
                elif data["price"] > 0.0:
                    data["sats_per_usd"] = int(100_000_000 / data["price"])
                try:
                    data["txs"] = int(py_data.get("mempool_tx_count") or 0)
                except (TypeError, ValueError):
                    data["txs"] = 0
                data["fee_estimate_ok"] = py_data.get("fee_estimate_ok", True) is not False
                if data["fee_estimate_ok"]:
                    try:
                        data["fee"] = float(py_data.get("fee_fastest") or 0.0)
                    except (TypeError, ValueError):
                        data["fee"] = 0.0
                try:
                    data["weight"] = float(py_data.get("mempool_vsize_mb") or 0.0)
                except (TypeError, ValueError):
                    data["weight"] = 0.0

        # Fall back to Shader Lab / Screensaver net_data only when live pyblock_data is absent
        has_live_pyblock = isinstance(getattr(main_win, "pyblock_data", None), dict) if main_win is not None else False
        net_data = None
        if self.parent_dialog and hasattr(self.parent_dialog, "net_data"):
            net_data = self.parent_dialog.net_data
        elif main_win is not None and hasattr(main_win, "net_data"):
            net_data = main_win.net_data
        if isinstance(net_data, dict) and not has_live_pyblock:
            try:
                data["price"] = float(net_data.get("price") or 0.0)
            except (TypeError, ValueError):
                data["price"] = 0.0
            try:
                data["price_xtb"] = float(net_data.get("price_xtb") or 0.0)
            except (TypeError, ValueError):
                data["price_xtb"] = 0.0
            try:
                sats_raw = int(net_data.get("sats_per_usd") or 0)
            except (TypeError, ValueError):
                sats_raw = 0
            if sats_raw > 0:
                data["sats_per_usd"] = sats_raw
            elif data["price"] > 0.0:
                data["sats_per_usd"] = int(100_000_000 / data["price"])
            try:
                data["txs"] = int(net_data.get("txs") or 0)
            except (TypeError, ValueError):
                data["txs"] = 0
            try:
                data["fee"] = float(net_data.get("fee") or 0.0)
            except (TypeError, ValueError):
                data["fee"] = 0.0
            try:
                data["weight"] = float(net_data.get("weight") or 0.0)
            except (TypeError, ValueError):
                data["weight"] = 0.0
            if data["blockheight"] <= 0:
                try:
                    data["blockheight"] = int(net_data.get("blockheight") or 0)
                except (TypeError, ValueError):
                    data["blockheight"] = 0
            if data["blockheight_b"] <= 0:
                try:
                    data["blockheight_b"] = int(net_data.get("blockheight_b") or 0)
                except (TypeError, ValueError):
                    data["blockheight_b"] = 0
            if not data["blockhash"]:
                data["blockhash"] = str(net_data.get("hash", "") or "").strip()
            if not data["blockhash_b"]:
                data["blockhash_b"] = str(net_data.get("hash_b", "") or "").strip()
            if not data["seal_id"]:
                data["seal_id"] = str(net_data.get("seal_id", "") or "").strip()
            if not data["current_glyph"]:
                data["current_glyph"] = str(net_data.get("glyph", "") or "").strip()

        self._last_stamp_telemetry = data
        return data

    def _build_stamp_lines(self, data: dict, now_utc) -> tuple:
        """Build deterministic stamp subtitle and telemetry lines without stale placeholders."""
        bh_a = int(data.get("blockheight", 0) or 0)
        bh_b = int(data.get("blockheight_b", 0) or 0)
        swatch_disp = str(data.get("swatch_str", "") or "").strip() or "—"
        now_time_str = now_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

        if bh_b > 0 and bh_a > 0:
            subtitle = f"BTC #{bh_b:,} • XTB #{bh_a:,} • {swatch_disp} • {now_time_str}"
        elif bh_b > 0:
            subtitle = f"BTC #{bh_b:,} • {swatch_disp} • {now_time_str}"
        elif bh_a > 0:
            subtitle = f"XTB #{bh_a:,} • {swatch_disp} • {now_time_str}"
        else:
            subtitle = f"SYNCING • {swatch_disp} • {now_time_str}"

        seal_raw = str(data.get("seal_id", "") or "").strip()
        seal_short = seal_raw[:18] if seal_raw else "—"

        hash_src = str(data.get("blockhash_b", "") or "").strip() or str(data.get("blockhash", "") or "").strip()
        if len(hash_src) >= 20:
            hash_short = f"{hash_src[:12]}...{hash_src[-8:]}"
        else:
            hash_short = hash_src or "—"

        price = float(data.get("price", 0.0) or 0.0)
        sats = int(data.get("sats_per_usd", 0) or 0)
        price_xtb = float(data.get("price_xtb", 0.0) or 0.0)
        if price_xtb > 0.0:
            if price > 0.0:
                price_line = f"PRICE:    ${price:,.0f} ({sats:,} s/$) • XTB ${price_xtb:,.2f}"
            else:
                price_line = f"PRICE:    — • XTB ${price_xtb:,.2f}"
        elif price > 0.0:
            price_line = f"PRICE:    ${price:,.0f} USD ({sats:,} SATS/$)"
        else:
            price_line = "PRICE:    —"

        txs = int(data.get("txs", 0) or 0)
        fee = float(data.get("fee", 0.0) or 0.0)
        fee_ok = bool(data.get("fee_estimate_ok", True))
        if txs > 0:
            fee_str = f"{fee:.1f} sat/vB" if (fee_ok and fee > 0.0) else "— sat/vB"
            mempool_str = f"{txs:,} TXS • {fee_str}"
        elif fee_ok and fee > 0.0:
            mempool_str = f"— • {fee:.1f} sat/vB"
        else:
            mempool_str = "—"

        if bh_b > 0 and bh_a > 0:
            anchor_str = f"DUAL L1: BTC #{bh_b:,} | XTB #{bh_a:,}"
        elif bh_b > 0:
            anchor_str = f"BTC L1 (SHA-256d) #{bh_b:,}"
        elif bh_a > 0:
            anchor_str = f"XTB L1 (Blake2b) #{bh_a:,}"
        else:
            anchor_str = "L1 SYNCING"

        items = [
            f"SEAL:     {seal_short}",
            f"HASH:     {hash_short}",
            price_line,
            f"MEMPOOL:  {mempool_str}",
            f"TIME:     {swatch_disp} ({now_utc.strftime('%H:%M:%S UTC')})",
            f"ANCHOR:   {anchor_str}",
        ]

        watermark_lines = list(data.get("watermark_lines") or [])
        if len(watermark_lines) >= 2:
            items[0] = f"STAMP L1: {watermark_lines[0][:32]}"
            items[1] = f"STAMP L2: {watermark_lines[1][:32]}"
            if len(watermark_lines) >= 3:
                items[5] = f"STAMP L3: {watermark_lines[2][:32]}"

        return subtitle, items

    def _compute_stamp_signature(self) -> tuple:
        """Compute full cache invalidation signature for the 3D cube face texture."""
        data = self._collect_stamp_telemetry()
        return (
            data["blockheight"],
            data["blockheight_b"],
            data["blockhash"],
            data["blockhash_b"],
            data["swatch_str"],
            data["current_glyph"],
            data["seal_id"],
            round(data["price"], 1),
            round(data["price_xtb"], 2),
            data["txs"],
            round(data["fee"], 2),
            int(self.time),
            self.get_setting("font_color", "Neon Motywu"),
            self.get_setting("font_bold", True),
            self.get_setting("font_italic", False),
        )

    def update_stamp_texture(self):
        """Render live dual-chain Veritas Timechain Stamp texture for cube faces."""
        from PyQt5.QtGui import QImage, QPainter, QPen, QFont, QColor, QBrush, QLinearGradient
        from PyQt5.QtCore import Qt, QRectF
        import datetime

        main_win = self._get_main_window()

        # 1. Resolve neon theme palette
        c_neon = QColor(0, 212, 255)
        c_accent = QColor(245, 166, 35)

        if main_win and hasattr(main_win, "get_theme_palette"):
            pal = main_win.get_theme_palette()
            c_neon = pal["c_neon"]
            c_accent = pal["c_accent"]
        elif main_win and hasattr(main_win, "config"):
            theme = main_win.config.get("glass_neon_theme", "veritas")
            theme_colors = {
                "veritas": (QColor(0, 212, 255), QColor(245, 166, 35)),
                "matrix": (QColor(0, 255, 65), QColor(51, 255, 178)),
                "icefire": (QColor(0, 212, 255), QColor(255, 106, 0)),
                "outrun": (QColor(255, 0, 127), QColor(0, 240, 255)),
                "cyberpunk": (QColor(255, 0, 127), QColor(0, 240, 255)),
                "toxic": (QColor(57, 255, 20), QColor(204, 255, 0)),
                "bitcoin": (QColor(247, 147, 26), QColor(255, 184, 77))
            }
            c_neon, c_accent = theme_colors.get(theme, (QColor(0, 212, 255), QColor(245, 166, 35)))
        elif self.parent_dialog and hasattr(self.parent_dialog, "net_data"):
            c_neon = self.parent_dialog.net_data.get("color_neon", QColor(0, 212, 255))
            c_accent = QColor(245, 166, 35)

        col_text = self.get_setting("font_color", "Neon Motywu")
        if col_text == "Złoty (Gold)":
            font_color = QColor(255, 198, 30)
        elif col_text == "Biały (White)":
            font_color = QColor(255, 255, 255)
        elif col_text == "Czarny (Black)":
            font_color = QColor(0, 0, 0)
        elif col_text == "Czerwony (Red)":
            font_color = QColor(255, 50, 50)
        else:
            font_color = c_neon

        # 2. Collect canonical live telemetry (zero stale placeholder fallbacks)
        data = self._collect_stamp_telemetry()
        current_glyph = data["current_glyph"] or "◈"
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        subtitle_str, items = self._build_stamp_lines(data, now_utc)
        self._last_stamp_subtitle = subtitle_str
        self._last_stamp_items = list(items)

        font_bold = self.get_setting("font_bold", True)
        font_italic = self.get_setting("font_italic", False)

        # 3. Draw 512x512 face texture
        img = QImage(512, 512, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)

        painter = QPainter(img)
        try:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.TextAntialiasing)

            # Subtle dark panel backdrop
            bg_brush = QBrush(QColor(10, 14, 22, 220))
            painter.setBrush(bg_brush)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(QRectF(15, 15, 482, 482), 24, 24)

            # Neon outer border
            pen_outer = QPen(font_color, 4)
            painter.setPen(pen_outer)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(18, 18, 476, 476), 22, 22)

            # Thin inner frame
            pen_inner = QPen(QColor(font_color.red(), font_color.green(), font_color.blue(), 120), 1.5)
            painter.setPen(pen_inner)
            painter.drawRect(QRectF(32, 32, 448, 448))

            # Celtic knot background geometry
            try:
                if not hasattr(ShaderOpenGLWidget, "_cached_celtic_pix"):
                    celtic_path = get_asset_path("celtic_knot.png")
                    if os.path.exists(celtic_path):
                        ShaderOpenGLWidget._cached_celtic_pix = QPixmap(celtic_path)
                    else:
                        ShaderOpenGLWidget._cached_celtic_pix = None
                celtic_pix = ShaderOpenGLWidget._cached_celtic_pix
                if celtic_pix and not celtic_pix.isNull():
                    painter.setOpacity(0.16)
                    painter.drawPixmap(QRectF(106, 106, 300, 300), celtic_pix, QRectF(celtic_pix.rect()))
                    painter.setOpacity(1.0)
            except Exception as e_celtic:
                logging.debug(f"Nie udało się wyrenderować węzła celtyckiego na teksturze: {e_celtic}")

            # Corner reticles
            painter.drawLine(8, 256, 28, 256)
            painter.drawLine(484, 256, 504, 256)
            painter.drawLine(256, 8, 256, 28)
            painter.drawLine(256, 484, 256, 504)

            # Header title with active glyph
            font_title = create_font("Consolas", 15, bold=True)
            painter.setFont(font_title)
            painter.setPen(font_color)
            painter.drawText(QRectF(40, 42, 432, 30), Qt.AlignCenter, f"{current_glyph} VERITAS TIMECHAIN STAMP")

            # Subtitle with dual-chain heights and Swatch time
            font_sub = create_font("Consolas", 9.5)
            painter.setFont(font_sub)
            painter.setPen(c_accent)
            painter.drawText(QRectF(36, 72, 440, 22), Qt.AlignCenter, subtitle_str)

            # Neon divider
            grad = QLinearGradient(40, 98, 472, 98)
            grad.setColorAt(0.0, QColor(font_color.red(), font_color.green(), font_color.blue(), 40))
            grad.setColorAt(0.5, font_color)
            grad.setColorAt(1.0, QColor(font_color.red(), font_color.green(), font_color.blue(), 40))
            painter.setPen(QPen(grad, 1.8))
            painter.drawLine(45, 98, 467, 98)

            # Real-time telemetry rows
            font_item = create_font("Consolas", 10.5, bold=font_bold, italic=font_italic)
            painter.setFont(font_item)
            painter.setPen(font_color)

            y = 112
            for item in items:
                painter.drawText(QRectF(52, y, 408, 30), Qt.AlignLeft | Qt.AlignVCenter, f"• {item}")
                y += 34

            # Bottom reticle emblem
            painter.setPen(QPen(c_accent, 1.5))
            painter.drawEllipse(QRectF(256 - 22, 420 - 22, 44, 44))
            painter.setPen(QPen(font_color, 1.0))
            painter.drawEllipse(QRectF(256 - 14, 420 - 14, 28, 28))
            painter.setFont(create_font("Consolas", 12, bold=True))
            painter.setPen(c_accent)
            painter.drawText(QRectF(256 - 15, 420 - 15, 30, 30), Qt.AlignCenter, current_glyph)
        finally:
            if painter.isActive():
                painter.end()

        self.texture_image = img
        return True

    def update_telemetry_texture(self):
        """Zgodność wsteczna: przekierowuje do update_stamp_texture."""
        return self.update_stamp_texture()

    def initializeGL(self):
        ctx = self.context()
        if ctx:
            from PyQt5.QtGui import QOpenGLVersionProfile
            profile = QOpenGLVersionProfile()
            profile.setVersion(2, 0)
            self.gl = ctx.versionFunctions(profile)
            if not self.gl:
                profile.setVersion(2, 1)
                self.gl = ctx.versionFunctions(profile)
            if not self.gl:
                self.gl = ctx.versionFunctions()
                
            if self.gl:
                self.gl.initializeOpenGLFunctions()
                if getattr(self, "is_companion", False) or getattr(self, "_plate_opaque_window", False):
                    self.gl.glClearColor(0.03, 0.05, 0.09, 1.0)
                else:
                    self.gl.glClearColor(0.0, 0.0, 0.0, 0.0)
                self.gl.glEnable(self.gl.GL_BLEND)
                self.gl.glBlendFunc(self.gl.GL_SRC_ALPHA, self.gl.GL_ONE_MINUS_SRC_ALPHA)
                
                try:
                    from gpu_engine import GPUPerformanceOptimizer, FPSMonitor
                    r_str = ""
                    v_str = ""
                    if hasattr(self.gl, "glGetString"):
                        r_raw = self.gl.glGetString(self.gl.GL_RENDERER)
                        r_str = r_raw.decode('utf-8', errors='ignore') if isinstance(r_raw, bytes) else str(r_raw or "")
                        v_raw = self.gl.glGetString(self.gl.GL_VENDOR)
                        v_str = v_raw.decode('utf-8', errors='ignore') if isinstance(v_raw, bytes) else str(v_raw or "")
                    self.gpu_tier = GPUPerformanceOptimizer.detect_tier(r_str, v_str)
                    self.is_software_gpu = GPUPerformanceOptimizer.is_integrated_or_software_gpu(r_str)
                    self.fps_monitor = FPSMonitor(window_size=45)
                    self.current_fps = 60.0
                    r_clean = r_str.replace("Mesa Intel(R)", "Intel").replace("NVIDIA Corporation", "NVIDIA").replace("GeForce", "").replace("(SKL GT2)", "").strip()
                    self.gpu_renderer_short = r_clean if r_clean else "OpenGL 2.1"
                    logging.info(f"[ShaderOpenGLWidget] Profil GPU: {self.gpu_tier} (is_software: {self.is_software_gpu}, renderer: {r_str})")
                    r_low = (r_str or "").lower()
                    v_low = (v_str or "").lower()
                    # Catalyst/Adrenalin GLSL 120 pada native AV na wstrzykniętym tle/kalejdoskopie/voxelach
                    self._gl_lite_compose = ("radeon" in r_low) or ("amd" in v_low) or r_low.startswith("ati ")
                    if self._gl_lite_compose:
                        logging.info("[ShaderOpenGLWidget] AMD OpenGL: lite GLSL compose (bez helperów Lab)")
                        try:
                            from sound_engine import KurantSoundResonator
                            KurantSoundResonator.suspend_gl = True
                            logging.info("[ShaderOpenGLWidget] AMD: kurant/winsound zawieszony (kolizja ze sterownikiem GL)")
                        except Exception:
                            pass
                except Exception as e_gpu:
                    self.gpu_tier = "medium"
                    self.is_software_gpu = False
                    self.fps_monitor = None
                    self.current_fps = 60.0
                    self.gpu_renderer_short = "GPU GLSL 120"
                    self._gl_lite_compose = True
        try:
            saved = self.get_setting("preset", "1. Cyber Hologram")
            if saved in PRESETS:
                self.current_fs_code = PRESETS[saved]
                self.active_preset_name = saved
        except Exception:
            pass
        logging.info(
            "[ShaderOpenGLWidget] GLSL compile start: %s lite=%s",
            getattr(self, "active_preset_name", None) or "1. Cyber Hologram",
            getattr(self, "_gl_lite_compose", False),
        )
        for _h in logging.getLogger().handlers:
            try:
                _h.flush()
            except Exception:
                pass
        err = self.compile_current_shader()
        if err:
            logging.error("[ShaderOpenGLWidget] GLSL compile failed: %s", err[:500])
        else:
            logging.info("[ShaderOpenGLWidget] GLSL compile OK")

    def _get_gl_size(self):
        """Zwraca fizyczne wymiary bufora OpenGL (z uwzględnieniem High-DPI na Windows/macOS)."""
        dpr = self.devicePixelRatioF() if hasattr(self, "devicePixelRatioF") else (self.devicePixelRatio() if hasattr(self, "devicePixelRatio") else 1.0)
        phys_w = max(1, int(round(self.width() * dpr)))
        phys_h = max(1, int(round(self.height() * dpr)))
        return phys_w, phys_h, dpr

    def resizeGL(self, w, h):
        if self.gl:
            phys_w, phys_h, _ = self._get_gl_size()
            self.gl.glViewport(0, 0, phys_w, phys_h)

    def paintGL(self):
        if getattr(self, "_paint_gl_depth", 0):
            return
        self._paint_gl_depth = 1
        try:
            self._paintGL_body()
        finally:
            self._paint_gl_depth = 0

    def render_plate_frame(self):
        """Na RX 480 osobny FBO i grabFramebuffer kończą się kodem 0xC0000005. Nie ruszać."""
        return None

    def _paintGL_body(self):
        if hasattr(self, "fps_monitor") and self.fps_monitor:
            self.current_fps = self.fps_monitor.record_frame()
            
        # Rotacja presetów muzyczna / czasowa
        main_win = self._resolve_main_app()
        plate_cycle = bool(getattr(self, "_plate_opaque_window", False))
        lite = bool(getattr(self, "_gl_lite_compose", False))
        wants_rotation = bool(main_win and (main_win.config.get("audio_rotation_enabled", False) or plate_cycle))
        if wants_rotation and not getattr(self, "_gl_paused", False) and (not lite or plate_cycle):
            import time as pytime
            now = pytime.time()
            if not hasattr(self, "_last_preset_rotation_time"):
                self._last_preset_rotation_time = now
            if not hasattr(self, "_last_rotation_blockheight"):
                self._last_rotation_blockheight = getattr(main_win, "blockheight", 0)
            if not hasattr(self, "_last_rotation_ecm"):
                self._last_rotation_ecm = getattr(main_win, "ecm_bar", None).value() if getattr(main_win, "ecm_bar", None) else 50
            
            rot_mode = main_win.config.get("preset_rotation_mode", "sequential")
            rot_interval = float(main_win.config.get("preset_rotation_interval", 4.0))
            rot_interval = max(1.0, rot_interval)
            
            has_big_beat = False
            if getattr(main_win, "audio_engine", None) is not None:
                try:
                    with main_win.audio_engine.lock:
                        engine_bass = main_win.audio_engine.u_bass
                        engine_avg = main_win.audio_engine.bass_avg
                    if engine_bass > max(0.15, engine_avg * 1.5):
                        has_big_beat = True
                except Exception:
                    pass
            
            curr_block = getattr(main_win, "blockheight", 0)
            curr_ecm = getattr(main_win, "ecm_bar", None).value() if getattr(main_win, "ecm_bar", None) else 50
            ecm_changed = (curr_block != self._last_rotation_blockheight) or (abs(curr_ecm - self._last_rotation_ecm) >= 10)
            
            elapsed = now - self._last_preset_rotation_time
            should_rotate = False
            
            if rot_mode == "beat_sync":
                # Zmiana w rytm mocnego uderzenia basu z asekuracją cooldownu i timeoutu
                if (has_big_beat and elapsed >= min(2.5, rot_interval * 0.4)) or (elapsed >= rot_interval):
                    should_rotate = True
            elif rot_mode == "epistemic_ecm":
                if (ecm_changed and elapsed >= 2.0) or (elapsed >= rot_interval):
                    should_rotate = True
                    self._last_rotation_blockheight = curr_block
                    self._last_rotation_ecm = curr_ecm
            elif rot_mode == "random":
                if (has_big_beat and elapsed >= min(2.5, rot_interval * 0.4)) or (elapsed >= rot_interval):
                    should_rotate = True
            else: # sequential
                if (has_big_beat and elapsed >= min(2.5, rot_interval * 0.4)) or (elapsed >= rot_interval):
                    should_rotate = True
            
            if should_rotate:
                self._last_preset_rotation_time = now
                presets_keys = list(PRESETS.keys())
                current_preset = self.get_setting("preset", "1. Cyber Hologram")
                
                chain = main_win.config.get("preset_rotation_chain", [])
                if not isinstance(chain, list):
                    chain = []
                chain = [k for k in chain if k in presets_keys]
                
                next_preset = None
                if rot_mode == "sequential":
                    pool = chain if chain else presets_keys
                    if current_preset in pool:
                        idx = pool.index(current_preset)
                        next_preset = pool[(idx + 1) % len(pool)]
                    else:
                        next_preset = pool[0]
                elif rot_mode == "random":
                    choices = chain if chain else presets_keys
                    choices = [k for k in choices if k != current_preset]
                    if choices:
                        import random
                        next_preset = random.choice(choices)
                    else:
                        next_preset = current_preset
                else: # beat_sync / other
                    pool = chain if chain else presets_keys
                    if current_preset in pool:
                        idx = pool.index(current_preset)
                        next_preset = pool[(idx + 1) % len(pool)]
                    else:
                        next_preset = pool[0]
                        
                if next_preset:
                    main_win.config.set("preset", next_preset)
                    main_win.config.save()
                    if hasattr(self, "settings"):
                        self.settings["preset"] = next_preset
                    if self.parent_dialog and hasattr(self.parent_dialog, "combo_presets"):
                        try:
                            self.parent_dialog.combo_presets.blockSignals(True)
                            self.parent_dialog.combo_presets.setCurrentText(next_preset)
                            self.parent_dialog.combo_presets.blockSignals(False)
                        except Exception:
                            pass

                # ── Rotacja: losuj knoby + krosownicę (sesja /8888) ──
                if main_win.config.get("rotation_randomize_knobs", False):
                    self._randomize_on_rotation(main_win, next_preset=next_preset)

        if not self.gl:
            ctx = self.context()
            if ctx:
                from PyQt5.QtGui import QOpenGLVersionProfile
                profile = QOpenGLVersionProfile()
                profile.setVersion(2, 0)
                self.gl = ctx.versionFunctions(profile)
                if not self.gl:
                    profile.setVersion(2, 1)
                    self.gl = ctx.versionFunctions(profile)
                if not self.gl:
                    self.gl = ctx.versionFunctions()
                if self.gl:
                    self.gl.initializeOpenGLFunctions()
            if not self.gl:
                return
            
        # Sprawdzenie przejścia (dissolve transition)
        is_transitioning = False
        progress = 0.0
        import time as pytime
        
        phys_w, phys_h, dpr = self._get_gl_size()
        
        # Jeśli nastąpiła zmiana presetu, przygotuj przejście i zrób zrzut starego do _fbo_old
        # GFX Lab kompiluje z combo (force); paintGL nie może nadpisać podglądu freeze'em pulpitu
        active_preset = self.get_setting("preset", "1. Cyber Hologram")
        if self.active_preset_name != active_preset and not getattr(self, "_amd_interactive", False):
            has_old = False
            lite = bool(getattr(self, "_gl_lite_compose", False))
            if (not lite) and self.active_preset_name and self.program:
                w_fbo = phys_w
                h_fbo = phys_h
                from PyQt5.QtGui import QOpenGLFramebufferObject
                if not hasattr(self, "_fbo_old") or self._fbo_old is None or self._fbo_old.width() != w_fbo or self._fbo_old.height() != h_fbo:
                    self._fbo_old = QOpenGLFramebufferObject(w_fbo, h_fbo)
                
                self._fbo_old.bind()
                if self.gl:
                    self.gl.glViewport(0, 0, w_fbo, h_fbo)
                    self.gl.glClear(self.gl.GL_COLOR_BUFFER_BIT | self.gl.GL_DEPTH_BUFFER_BIT)
                    vertices_fbo = [
                        QVector2D(-1.0, -1.0),
                        QVector2D( 1.0, -1.0),
                        QVector2D(-1.0,  1.0),
                        QVector2D(-1.0,  1.0),
                        QVector2D( 1.0, -1.0),
                        QVector2D( 1.0,  1.0)
                    ]
                    self.program.bind()
                    self.program.enableAttributeArray(0)
                    self.program.setAttributeArray(0, vertices_fbo)
                    self.gl.glDrawArrays(self.gl.GL_TRIANGLES, 0, 6)
                    self.program.disableAttributeArray(0)
                    self.program.release()
                self._fbo_old.release()
                has_old = True
            
            self._defer_preset_compile(active_preset)
            if hasattr(self, "_lowres_fbo") and self._lowres_fbo is not None:
                self._lowres_fbo = None
                
            if has_old:
                self._transition_active = True
                self._transition_start = pytime.time()
                
                trans_type = "cycle_all"
                if main_win and hasattr(main_win, "config"):
                    trans_type = main_win.config.get("preset_transition_type", "cycle_all")
                
                trans_map = {
                    "vortex": 0,
                    "glitch": 1,
                    "iris_radial": 2,
                    "zoom_pulse": 3,
                    "wave_ripple": 4,
                    "noise_dissolve": 5,
                    "crossfade": 6,
                    "wipe_left": 7,
                    "wipe_right": 8,
                    "wipe_up": 9,
                    "wipe_down": 10,
                    "light_bloom": 11,
                    "mosaic_pixel": 12,
                    "spiral_galaxy": 13,
                    "instant": 14,
                }
                if trans_type in ("random_all", "random"):
                    import random
                    self._current_morph_mode = random.randint(0, 13)
                elif trans_type in trans_map:
                    self._current_morph_mode = trans_map[trans_type]
                else:
                    self._current_morph_mode = (getattr(self, "_current_morph_mode", 0) + 1) % 14
            
        if getattr(self, "_transition_active", False) and hasattr(self, "_fbo_old") and self._fbo_old is not None:
            trans_dur = 1.5
            if main_win and hasattr(main_win, "config"):
                trans_dur = float(main_win.config.get("preset_transition_duration", 1.5))
            trans_dur = max(0.05, trans_dur)
            
            if getattr(self, "_current_morph_mode", 0) == 14: # instant cut
                progress = 1.0
                self._transition_active = False
            else:
                progress = (pytime.time() - self._transition_start) / trans_dur
                if progress >= 1.0:
                    self._transition_active = False
                else:
                    is_transitioning = True


        if not self.program:
            return
            
        w = phys_w
        h = phys_h
        
        # Przekierowanie renderowania do self._fbo_new, jeśli trwa przejście
        clear_mask = self.gl.GL_COLOR_BUFFER_BIT
        if not getattr(self, "_plate_capture_active", False):
            clear_mask |= self.gl.GL_DEPTH_BUFFER_BIT
        if is_transitioning:
            from PyQt5.QtGui import QOpenGLFramebufferObject
            if not hasattr(self, "_fbo_new") or self._fbo_new is None or self._fbo_new.width() != w or self._fbo_new.height() != h:
                self._fbo_new = QOpenGLFramebufferObject(w, h)
            self._fbo_new.bind()
            if self.gl:
                self.gl.glViewport(0, 0, w, h)
            self.gl.glClear(clear_mask)
        else:
            self.gl.glClear(clear_mask)
        if not is_transitioning and self.gl:
            self.gl.glViewport(0, 0, w, h)
            
        self.program.bind()
        
        # Inicjalizacja/Aktualizacja tekstury
        from PyQt5.QtGui import QOpenGLContext, QOpenGLTexture
        if self.context() and self.context().isValid():
            try:
                self.makeCurrent()
            except Exception:
                pass
            if getattr(self, "_plate_capture_active", False) and self.gl is not None:
                cap = getattr(self, "_plate_capture_fbo", None)
                if cap is not None:
                    cap.bind()
                    self.gl.glViewport(0, 0, cap.width(), cap.height())
                    self.gl.glClearColor(0.0, 0.0, 0.0, 1.0)
                    self.gl.glClear(self.gl.GL_COLOR_BUFFER_BIT)

        curr_ctx = QOpenGLContext.currentContext()
        swatch_sig = ""
        block_sig = 0
        block_b_sig = 0
        if curr_ctx is not None and curr_ctx.isValid():
            try:
                current_sig = self._compute_stamp_signature()
                block_sig = current_sig[0]
                block_b_sig = current_sig[1]
                swatch_sig = current_sig[4]

                if current_sig != getattr(self, "_last_stamp_signature", None) or self.gl_texture is None:
                    self.update_stamp_texture()
                    self._last_stamp_signature = current_sig
                    
                    if self.texture_image is not None and not self.texture_image.isNull():
                        if self.gl_texture is not None:
                            try:
                                self.gl_texture.destroy()
                            except Exception:
                                pass
                        tex = QOpenGLTexture(self.texture_image, QOpenGLTexture.DontGenerateMipMaps)
                        if getattr(tex, "isCreated", lambda: False)():
                            self.gl_texture = tex
                            self.gl_texture.setMinificationFilter(QOpenGLTexture.Linear)
                            self.gl_texture.setMagnificationFilter(QOpenGLTexture.Linear)
                            self.gl_texture.setWrapMode(QOpenGLTexture.ClampToEdge)
                        else:
                            self.gl_texture = None
                
                if self.gl_texture is not None:
                    self.gl_texture.bind(0)
                    self.program.setUniformValue("u_texture", 0)
            except Exception as tex_err:
                logging.error(f"Error updating OpenGL texture: {tex_err}")
                self.gl_texture = None
        else:
            self.gl_texture = None
            
        show_tex = 1.0 if (self.get_setting("show_texture", True) and self.gl_texture is not None) else 0.0
        self.program.setUniformValue("u_show_texture", show_tex)
        
        lock_geo = 1.0 if self.get_setting("lock_geometry", False) else 0.0
        self.program.setUniformValue("u_lock_geometry", lock_geo)
        
        lock_tex = 1.0 if self.get_setting("lock_texture", False) else 0.0
        self.program.setUniformValue("u_lock_texture", lock_tex)
        
        freeze_rot = 1.0 if self.get_setting("freeze_rotation", False) else 0.0
        self.program.setUniformValue("u_freeze_rotation", freeze_rot)
        
        # Rotacja myszką: jeśli parent to canvas, pobieramy bezpośrednio z niego
        rot_x = self.user_rot_x
        rot_y = self.user_rot_y
        if self.parent() and hasattr(self.parent(), "user_rot_x"):
            rot_x = self.parent().user_rot_x
            rot_y = self.parent().user_rot_y
            
        scale_val = self.scale_factor
        if self.parent() and hasattr(self.parent(), "cube_scale"):
            scale_val = self.parent().cube_scale

        # Skalowanie rozdzielczości GFX (dla słabszych GPU / laptopów)
        res_scale = 1.0
        manual_lod_steps = None
        if main_win and hasattr(main_win, "config"):
            cfg_res = main_win.config.get("gfx_resolution_scale", 1.0)
            if isinstance(cfg_res, (int, float)):
                res_scale = max(0.25, min(1.0, float(cfg_res)))
            elif str(cfg_res).lower() != "auto":
                try:
                    res_scale = max(0.25, min(1.0, float(cfg_res)))
                except (ValueError, TypeError):
                    res_scale = 1.0
            
            if res_scale <= 0.35:
                manual_lod_steps = 32
            elif res_scale <= 0.55:
                manual_lod_steps = 48
            elif res_scale <= 0.80:
                manual_lod_steps = 64

        rw = max(32, int(w * res_scale))
        rh = max(32, int(h * res_scale))

        self.program.setUniformValue("u_time", self.time)
        self.program.setUniformValue("u_resolution", QVector2D(float(rw), float(rh)))
        self.program.setUniformValue("u_rotation", QVector3D(rot_x, rot_y, 0.0))
        self.program.setUniformValue("u_scale", scale_val)

        # Adaptacyjna degradacja GPU & Silnik Ray Tracingu w czasie rzeczywistym
        try:
            from gpu_engine import GPUPerformanceOptimizer
            tier = getattr(self, "gpu_tier", "medium")
            fps = getattr(self, "current_fps", 60.0)

            rt_mode = "auto"
            if main_win and hasattr(main_win, "config"):
                rt_mode = main_win.config.get("raytracing_mode", "auto")
            elif self.parent_dialog and hasattr(self.parent_dialog, "combo_raytrace_mode"):
                rt_mode = self.parent_dialog.combo_raytrace_mode.currentData() or "auto"

            rt_profile = GPUPerformanceOptimizer.resolve_raytracing_profile(rt_mode, tier, fps)
            lod_settings = GPUPerformanceOptimizer.get_adaptive_lod_settings(tier, fps)
            self.adaptive_lod = lod_settings
            self.rt_profile = rt_profile

            if manual_lod_steps is not None:
                steps = manual_lod_steps
            else:
                steps = int(rt_profile.get("max_raymarch_steps", lod_settings.get("max_raymarch_steps", 64)))

            from shader_step_budget import steps_for_tier
            cap = int(getattr(self, "_preset_step_cap", 0) or 0)
            steps = steps_for_tier(cap, steps, str(tier), manual=manual_lod_steps is not None)
            self.program.setUniformValue("u_raymarch_steps", float(steps))
            self.program.setUniformValue("u_raytrace_mode", 1.0 if rt_profile.get("enable_raytracing", False) else 0.0)
            self.program.setUniformValue("u_ray_bounces", float(rt_profile.get("ray_bounces", 1)))
            self.program.setUniformValue("u_shadow_rays", 1.0 if rt_profile.get("shadow_rays", False) else 0.0)
            self.program.setUniformValue("u_ray_precision", float(rt_profile.get("precision", 0.001)))

            eff_fbo_scale = float(res_scale if res_scale < 1.0 else rt_profile.get("fbo_scale", lod_settings.get("fbo_scale", 1.0)))
            self.program.setUniformValue("u_fbo_scale", eff_fbo_scale)
        except Exception as adapt_exc:
            if not getattr(self, "_gpu_adapt_logged", False):
                logging.error("[Shader] adaptacja GPU wyłączona: %s", adapt_exc)
                self._gpu_adapt_logged = True
            cap = int(getattr(self, "_preset_step_cap", 0) or 0)
            if cap > 0 and getattr(self, "program", None) is not None:
                self.program.setUniformValue("u_raymarch_steps", float(cap))
        
        # Pobieranie i bindowanie uniformów audio reactive
        u_bass = 0.0
        u_mid = 0.0
        u_treble = 0.0
        u_beat = 0.0
        u_waveform = [0.0] * 64
        u_spectrum = [0.0] * 16
        
        audio_engine = getattr(self, "audio_engine", None)
        if audio_engine is None and main_win:
            audio_engine = getattr(main_win, "audio_engine", None)
            
        if audio_engine is not None:
            try:
                audio_data = audio_engine.get_uniforms()
                u_bass = audio_data.get("u_bass", 0.0)
                u_mid = audio_data.get("u_mid", 0.0)
                u_treble = audio_data.get("u_treble", 0.0)
                u_beat = audio_data.get("u_beat", 0.0)
                u_waveform = audio_data.get("u_waveform", [0.0] * 64)
                u_spectrum = audio_data.get("u_spectrum", [0.0] * 16)
            except Exception:
                pass
            
        self.program.setUniformValue("u_bass", float(u_bass))
        self.program.setUniformValue("u_mid", float(u_mid))
        self.program.setUniformValue("u_treble", float(u_treble))
        self.program.setUniformValue("u_beat", float(u_beat))
        if not hasattr(ShaderOpenGLWidget, "_waveform_uniform_names"):
            ShaderOpenGLWidget._waveform_uniform_names = [f"u_waveform[{i}]" for i in range(64)]
            ShaderOpenGLWidget._spectrum_uniform_names = [f"u_spectrum[{i}]" for i in range(64)]
        wf_names = ShaderOpenGLWidget._waveform_uniform_names
        for i in range(min(len(u_waveform), 64)):
            self.program.setUniformValue(wf_names[i], float(u_waveform[i]))
        sp_names = ShaderOpenGLWidget._spectrum_uniform_names
        for i in range(min(len(u_spectrum), 16)):
            self.program.setUniformValue(sp_names[i], float(u_spectrum[i]))

        # Base values from settings
        speed = self.get_setting("speed", 1.0)
        warp = self.get_setting("warp", 6.0)
        deform = self.get_setting("deform", 1.0)
        glitch = self.get_setting("glitch", 1.0)
        hue = self.get_setting("hue", 0.0)
        
        bump = self.get_setting("bump", 0.5)
        roughness = self.get_setting("roughness", 0.1)
        glow = self.get_setting("glow", 1.0)
        refraction = self.get_setting("refraction", 1.3)
        fractures = self.get_setting("fractures", 0.0)
        morph = self.get_setting("morph", 0.0)
        opal = self.get_setting("opal", 0.0)
        dispersion = self.get_setting("dispersion", 0.0)
        electricity = self.get_setting("electricity", 0.0)
        kaleidoscope = self.get_setting("kaleidoscope", 0.0)
        
        md_zoom = self.get_setting("milkdrop_zoom", 0.0)
        md_spin = self.get_setting("milkdrop_spin", 0.0)
        md_wave = self.get_setting("milkdrop_wave", 0.0)
        md_flow = self.get_setting("milkdrop_flow", 0.0)
        
        # Calculate dynamic modulations (synth style)
        # NOWOŚĆ (audyt V3): LFO1/LFO2 jako pełnoprawne, konfigurowalne źródła
        # (RACK D2) — częstotliwość [Hz] i głębokość [%] z pokręteł. Nazwy kluczy
        # w `sources` zachowane (kompatybilność zapisanych macierzy modulacji).
        lfo1_rate = float(self.get_setting("lfo1_rate", 0.8))
        lfo1_depth = float(self.get_setting("lfo1_depth", 1.0))
        lfo2_rate = float(self.get_setting("lfo2_rate", 2.0))
        lfo2_depth = float(self.get_setting("lfo2_depth", 0.6))
        lfo1 = compute_lfo("sin", self.time, lfo1_rate, lfo1_depth)
        lfo2 = compute_lfo("saw", self.time, lfo2_rate, lfo2_depth)
        lfo3 = abs((self.time * 1.5 * speed) % 2.0 - 1.0) * 2.0 - 1.0
        noise_val = math.sin(self.time * 13.17) * math.cos(self.time * 7.42)

        # Audio reactive — LIVE-FIRST (V3/SYNC-2): gdy działa prawdziwy silnik
        # audio i podaje niezerową telemetrię, to ONA napędza źródła "Audio:*"
        # (wcześniej zawsze syntetyczny 120 BPM z self.time → desync z HUD).
        live_audio_ok = (u_bass + u_mid + u_treble) > 1e-4 or u_beat > 1e-4
        if live_audio_ok:
            audio_bass = max(0.0, min(1.5, u_bass))
            audio_mid = max(0.0, min(1.5, u_mid))
            audio_treble = max(0.0, min(1.5, u_treble))
            audio_envelope = max(
                audio_bass * 0.6 + audio_mid * 0.3 + audio_treble * 0.1,
                float(u_beat),
            )
        else:
            # Fallback: syntetyczny generator beatów (120 BPM & Kurant bells)
            bpm = 120.0
            beat_interval = 60.0 / bpm
            time_since_beat = self.time % beat_interval
            audio_bass = math.exp(-6.0 * time_since_beat)

            time_since_snare = (self.time + beat_interval * 0.5) % beat_interval
            audio_mid = math.exp(-8.0 * time_since_snare) * 0.5 + 0.2 * math.sin(self.time * 8.5)

            audio_treble = math.exp(-20.0 * (self.time % (beat_interval * 0.5))) * 0.4
            audio_envelope = (audio_bass * 0.6 + audio_mid * 0.3 + audio_treble * 0.1)
        
        bell_envelope = 0.0
        try:
            from sound_engine import KurantSoundResonator
            if hasattr(KurantSoundResonator, "last_play_time"):
                import time as pytime
                dt = pytime.time() - KurantSoundResonator.last_play_time
                if dt >= 0.0 and dt < 4.0:
                    bell_envelope = math.exp(-1.5 * dt)
        except Exception:
            pass
            
        audio_bass = max(audio_bass, bell_envelope)
        audio_envelope = max(audio_envelope, bell_envelope)
        
        # Live network metrics (prefer live main window pyblock_data, zero stale defaults)
        stamp_data = getattr(self, "_last_stamp_telemetry", None)
        if not isinstance(stamp_data, dict):
            stamp_data = self._collect_stamp_telemetry()
        price = float(stamp_data.get("price", 0.0) or 0.0)
        txs = float(stamp_data.get("txs", 0) or 0.0)
        fee = float(stamp_data.get("fee", 0.0) or 0.0)
        weight = float(stamp_data.get("weight", 0.0) or 0.0)
        c_neon = QColor(0, 212, 255)

        main_win_theme = self._get_main_window()
        if main_win_theme and hasattr(main_win_theme, "get_theme_palette"):
            c_neon = main_win_theme.get_theme_palette().get("c_neon", c_neon)
        elif self.parent_dialog and hasattr(self.parent_dialog, "net_data") and self.parent_dialog.net_data.get("color_neon"):
            c_neon = self.parent_dialog.net_data.get("color_neon", c_neon)
        elif main_win_theme and hasattr(main_win_theme, "config"):
            theme = main_win_theme.config.get("glass_neon_theme", "veritas")
            theme_colors = {
                "veritas": QColor(0, 212, 255),
                "matrix": QColor(57, 255, 20),
                "icefire": QColor(0, 230, 255),
                "outrun": QColor(255, 0, 127),
                "cyberpunk": QColor(0, 255, 255),
                "toxic": QColor(173, 255, 47),
                "bitcoin": QColor(247, 147, 26),
            }
            c_neon = theme_colors.get(theme, c_neon)
                    
        # --- DYNAMIC CUSTOM PALETTE INTERPOLATION ---
        palette_active = self.get_setting("palette_custom_active", False)
        if palette_active:
            try:
                color_a = QColor(self.get_setting("palette_color_a", "#00ffd4"))
                color_b = QColor(self.get_setting("palette_color_b", "#ff007f"))
                color_c = QColor(self.get_setting("palette_color_c", "#39ff14"))
                cycle_speed = self.get_setting("palette_cycle_speed", 1.0)
                
                t1 = math.sin(self.time * 0.4 * cycle_speed + audio_bass * 0.4) * 0.5 + 0.5
                t2 = math.cos(self.time * 0.3 * cycle_speed) * 0.5 + 0.5
                
                r = (color_a.redF() * (1.0 - t1) + color_b.redF() * t1) * (1.0 - t2) + color_c.redF() * t2
                g = (color_a.greenF() * (1.0 - t1) + color_b.greenF() * t1) * (1.0 - t2) + color_c.greenF() * t2
                b = (color_a.blueF() * (1.0 - t1) + color_b.blueF() * t1) * (1.0 - t2) + color_c.blueF() * t2
                
                c_neon = QColor()
                c_neon.setRgbF(max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)))
            except Exception as pal_err:
                logging.error(f"Error calculating custom color palette: {pal_err}")
                
        btc_val = max(-1.0, min(1.0, (price - 90000.0) / 20000.0))
        fee_val = max(-1.0, min(1.0, (fee - 10.0) / 100.0))
        txs_val = max(-1.0, min(1.0, (txs - 50000.0) / 200000.0))
        
        sources = {
            "Brak (Disconnected)": 0.0,
            "LFO 1 (Sinus)": lfo1,
            "LFO 2 (Piła/Sawtooth)": lfo2,
            "LFO 3 (Trójkąt)": lfo3,
            "Szum Losowy (Noise)": noise_val,
            "Metryka: Cena BTC": btc_val,
            "Metryka: Opłaty (Fee)": fee_val,
            "Metryka: Transakcje": txs_val,
            "Audio: Niskie / Stopa (Bass)": audio_bass,
            "Audio: Średnie (Mid Range)": audio_mid,
            "Audio: Wysokie / Sopran (Treble)": audio_treble,
            "Audio: Całość (Audio Envelope)": audio_envelope
        }
        
        mods = {
            "morph": 0.0,
            "deform": 0.0,
            "warp": 0.0,
            "glitch": 0.0,
            "hue": 0.0,
            "opal": 0.0,
            "dispersion": 0.0,
            "electricity": 0.0,
            "glow": 0.0,
            "kaleidoscope": 0.0,
            "bump": 0.0,
            "roughness": 0.0,
            "refraction": 0.0,
            "milkdrop_zoom": 0.0,
            "milkdrop_spin": 0.0,
            "milkdrop_wave": 0.0,
            "milkdrop_flow": 0.0,
            "bg_speed": 0.0,
            "bg_brightness": 0.0,
            "bg_warp": 0.0,
            "bg_alpha": 0.0
        }
        
        if self.parent_dialog and hasattr(self.parent_dialog, "get_patches"):
            patches = self.parent_dialog.get_patches()
        else:
            # Wczytanie z konfiguracji globalnej (gdy dialog jest zamknięty, widget pulpitu)
            patches = []
            main_win = None
            if self.parent():
                p = self.parent()
                if hasattr(p, "window") and p.window() and hasattr(p.window(), "config"):
                    main_win = p.window()
                elif hasattr(p, "config"):
                    main_win = p
            if main_win:
                patches = main_win.config.get("shader_cube_matrix_patches", [])
                
        for src_name, dest_name, depth in patches:
            if src_name in sources and dest_name in mods:
                mods[dest_name] += sources[src_name] * depth
                    
        # Apply modulations
        morph = max(0.0, min(2.0, morph + mods["morph"]))
        deform = max(0.0, min(3.0, deform + mods["deform"]))
        warp = max(0.5, min(25.0, warp + mods["warp"] * 10.0))
        glitch = max(0.0, min(3.0, glitch + mods["glitch"]))
        hue = (hue + mods["hue"]) % 1.0
        opal = max(0.0, min(1.0, opal + mods["opal"]))
        dispersion = max(0.0, min(1.0, dispersion + mods["dispersion"]))
        electricity = max(0.0, min(1.0, electricity + mods["electricity"]))
        glow = max(0.0, min(5.0, glow + mods["glow"] * 2.0))
        kaleidoscope = max(0.0, min(2.0, kaleidoscope + mods["kaleidoscope"]))
        bump = max(0.0, min(2.0, bump + mods["bump"]))
        roughness = max(0.0, min(1.0, roughness + mods["roughness"]))
        refraction = max(0.5, min(5.0, refraction + mods["refraction"]))
        
        md_zoom = max(-2.0, min(2.0, md_zoom + mods["milkdrop_zoom"]))
        md_spin = max(-2.0, min(2.0, md_spin + mods["milkdrop_spin"]))
        md_wave = max(-2.0, min(2.0, md_wave + mods["milkdrop_wave"]))
        md_flow = max(-2.0, min(2.0, md_flow + mods["milkdrop_flow"]))

        axis_x = 1.0 if self.get_setting("axis_x", True) else 0.0
        axis_y = 1.0 if self.get_setting("axis_y", True) else 0.0
        axis_z = 1.0 if self.get_setting("axis_z", True) else 0.0
        material_mode = float(self.get_setting("material_mode", 0))

        # Resolve ecm, halving_pct, and ots_levels using canonical main HUD source
        ecm_value = 85.0
        pct_complete = 0.0
        ots_levels = 8.0

        parent_win = self._get_main_window()
        if self.parent_dialog and hasattr(self.parent_dialog, "net_data"):
            ecm_value = float(self.parent_dialog.net_data.get("ecm", 85.0) or 85.0)
            pct_complete = float(self.parent_dialog.net_data.get("halving_pct", 0.0) or 0.0)
            ots_levels = float(self.parent_dialog.net_data.get("ots_levels", 8.0) or 8.0)
        elif parent_win:
            if hasattr(parent_win, "ecm_bar") and parent_win.ecm_bar is not None:
                ecm_value = float(parent_win.ecm_bar.value())

        if parent_win is not None and not (self.parent_dialog and hasattr(self.parent_dialog, "net_data")):
            from pyblock_quote import bitcoin_halving_remaining
            h_rem = bitcoin_halving_remaining(getattr(parent_win, "blockheight_b", 0))
            pct_complete = float(h_rem[1]) if h_rem else 0.0

        swatch_num = 0.0
        if swatch_sig:
            try:
                cleaned = str(swatch_sig).replace("@", "").replace(" ", "").replace("beats", "").replace(".beat", "")
                swatch_num = float(cleaned)
            except (ValueError, TypeError):
                swatch_num = 0.0
        final_blockheight = float(block_b_sig or block_sig or (getattr(parent_win, "blockheight_b", 0) or getattr(parent_win, "blockheight", 0) if parent_win else 0))
        self.program.setUniformValue("u_blockheight", final_blockheight)
        self.program.setUniformValue("u_swatch_beat", float(swatch_num))
        self.program.setUniformValue("u_neon_color", QVector3D(c_neon.redF(), c_neon.greenF(), c_neon.blueF()))
        self.program.setUniformValue("u_audio_bass", float(u_bass))
        self.program.setUniformValue("u_price", float(price))
        self.program.setUniformValue("u_txs", float(txs))
        self.program.setUniformValue("u_fee", float(fee))
        self.program.setUniformValue("u_weight", float(weight))
        self.program.setUniformValue("u_color_neon", QVector3D(c_neon.redF(), c_neon.greenF(), c_neon.blueF()))
        self.program.setUniformValue("u_ecm", float(ecm_value))
        self.program.setUniformValue("u_halving_pct", float(pct_complete))
        self.program.setUniformValue("u_ots_levels", float(ots_levels))
        
        self.program.setUniformValue("u_speed_mult", speed)
        self.program.setUniformValue("u_warp_freq", warp)
        self.program.setUniformValue("u_deform_amp", deform)
        self.program.setUniformValue("u_glitch_val", glitch)
        self.program.setUniformValue("u_hue_shift", hue)
        
        self.program.setUniformValue("u_bump_strength", bump)
        self.program.setUniformValue("u_roughness", roughness)
        self.program.setUniformValue("u_glow_intensity", glow)
        self.program.setUniformValue("u_crystal_refraction", refraction)
        self.program.setUniformValue("u_internal_fractures", fractures)
        self.program.setUniformValue("u_morph_val", morph)
        self.program.setUniformValue("u_opal_val", opal)
        self.program.setUniformValue("u_dispersion_val", dispersion)
        self.program.setUniformValue("u_electricity_val", electricity)
        self.program.setUniformValue("u_kaleidoscope_val", kaleidoscope)
        self.program.setUniformValue("u_deform_axis", QVector3D(axis_x, axis_y, axis_z))
        self.program.setUniformValue("u_material_mode", material_mode)
        
        emboss_dir = -1.0 if (self.get_setting("emboss_direction", "Wypukły (Convex)") == "Wklęsły (Concave / Grawer)") else 1.0
        self.program.setUniformValue("u_emboss_direction", emboss_dir)
        
        # MilkDrop-style deformacje UV
        self.program.setUniformValue("u_md_zoom", float(md_zoom))
        self.program.setUniformValue("u_md_spin", float(md_spin))
        self.program.setUniformValue("u_md_wave", float(md_wave))
        self.program.setUniformValue("u_md_flow", float(md_flow))
        
        # 3D FX Suite Uniforms (Voxel, Volumetric Fog, Master Optics, Gravity & Terrain)
        voxel_size = self.get_setting("voxel_size", 0.0)
        voxel_gap = self.get_setting("voxel_gap", 0.15)
        point_scan = self.get_setting("point_scan", 0.0)
        voxel_displace = self.get_setting("voxel_displace", 0.0)
        quantum_jitter = self.get_setting("quantum_jitter", 0.0)

        fog_density = self.get_setting("fog_density", 0.0)
        god_rays = self.get_setting("god_rays", 0.0)
        fog_scatter = self.get_setting("fog_scatter", 0.5)
        dust_motes = self.get_setting("dust_motes", 0.0)
        fog_anisotropy = self.get_setting("fog_anisotropy", 0.5)

        bloom_intensity = self.get_setting("bloom_intensity", 0.0)
        anamorphic_flare = self.get_setting("anamorphic_flare", 0.0)
        rgb_split = self.get_setting("rgb_split", 0.0)
        fisheye_curvature = self.get_setting("fisheye_curvature", 0.0)
        vignette = self.get_setting("vignette", 0.0)

        gravity_lens = self.get_setting("gravity_lens", 0.0)
        horizon_grid = self.get_setting("horizon_grid", 0.0)
        terrain_speed = self.get_setting("terrain_speed", 1.0)
        terrain_height = self.get_setting("terrain_height", 0.5)
        doppler_shift = self.get_setting("doppler_shift", 0.0)

        is_voxel_active = 1.0 if getattr(self.parent_dialog, "module_voxel_active", True) else 0.0
        is_fog_active = 1.0 if getattr(self.parent_dialog, "module_fog_active", True) else 0.0
        is_optics_active = 1.0 if getattr(self.parent_dialog, "module_cyber_optics_active", True) else 0.0
        is_gravity_active = 1.0 if getattr(self.parent_dialog, "module_gravity_terrain_active", True) else 0.0

        self.program.setUniformValue("u_voxel_size", float(voxel_size * is_voxel_active))
        self.program.setUniformValue("u_voxel_gap", float(voxel_gap))
        self.program.setUniformValue("u_point_scan", float(point_scan * is_voxel_active))
        self.program.setUniformValue("u_voxel_displace", float(voxel_displace * is_voxel_active))
        self.program.setUniformValue("u_quantum_jitter", float(quantum_jitter * is_voxel_active))

        self.program.setUniformValue("u_fog_density", float(fog_density * is_fog_active))
        self.program.setUniformValue("u_god_rays", float(god_rays * is_fog_active))
        self.program.setUniformValue("u_fog_scatter", float(fog_scatter))
        self.program.setUniformValue("u_dust_motes", float(dust_motes * is_fog_active))
        self.program.setUniformValue("u_fog_anisotropy", float(fog_anisotropy))

        self.program.setUniformValue("u_bloom_intensity", float(bloom_intensity * is_optics_active))
        self.program.setUniformValue("u_anamorphic_flare", float(anamorphic_flare * is_optics_active))
        self.program.setUniformValue("u_rgb_split", float(rgb_split * is_optics_active))
        self.program.setUniformValue("u_fisheye_curvature", float(fisheye_curvature * is_optics_active))
        self.program.setUniformValue("u_vignette", float(vignette * is_optics_active))

        # Optical Kaleidoscope with Prism Dispersion & Mirror Facets (Easter Egg)
        is_k_module_on = self.is_module_active("kalejdoskop")
        k_active = self.get_setting("kalejdoskop_active", False)
        if self.parent_dialog and hasattr(self.parent_dialog, "chk_kalejdo_active"):
            k_active = self.parent_dialog.chk_kalejdo_active.isChecked()
        if self.parent_dialog and hasattr(self.parent_dialog, "val_kalejdoskop_active"):
            k_active = bool(self.parent_dialog.val_kalejdoskop_active)
            
        if not is_k_module_on:
            k_active = False
            
        k_target = 1.0 if k_active else 0.0
        k_trans_dur = float(self.get_setting("kalejdoskop_transition_dur", 1.2))
        k_trans_dur = max(0.05, k_trans_dur)
        
        if not hasattr(self, "_kalejdoskop_blend"):
            self._kalejdoskop_blend = k_target
        else:
            step = 0.016 / k_trans_dur
            if self._kalejdoskop_blend < k_target:
                self._kalejdoskop_blend = min(k_target, self._kalejdoskop_blend + step)
            elif self._kalejdoskop_blend > k_target:
                self._kalejdoskop_blend = max(k_target, self._kalejdoskop_blend - step)
                
        if self._kalejdoskop_blend < 0.002:
            self._kalejdoskop_blend = 0.0
                
        k_sides = float(self.get_setting("kalejdoskop_sides", 6.0))
        if self.parent_dialog and hasattr(self.parent_dialog, "spin_k_sides"):
            k_sides = float(self.parent_dialog.spin_k_sides.value())
            
        k_mirrors = 1.0 if self.get_setting("kalejdoskop_mirrors", True) else 0.0
        if self.parent_dialog and hasattr(self.parent_dialog, "chk_k_mirrors"):
            k_mirrors = 1.0 if self.parent_dialog.chk_k_mirrors.isChecked() else 0.0
            
        k_prisms = float(self.get_setting("kalejdoskop_prisms", 1.0))
        if self.parent_dialog and hasattr(self.parent_dialog, "slider_k_prisms"):
            k_prisms = float(self.parent_dialog.slider_k_prisms.value()) / 100.0
            
        k_speed = float(self.get_setting("kalejdoskop_speed", 0.3))
        
        self.program.setUniformValue("u_kalejdoskop_active", float(k_target))
        self.program.setUniformValue("u_kalejdoskop_sides", float(k_sides))
        self.program.setUniformValue("u_kalejdoskop_mirrors", float(k_mirrors))
        self.program.setUniformValue("u_kalejdoskop_prisms", float(k_prisms))
        self.program.setUniformValue("u_kalejdoskop_speed", float(k_speed))
        self.program.setUniformValue("u_kalejdoskop_blend", float(self._kalejdoskop_blend))

        self.program.setUniformValue("u_gravity_lens", float(gravity_lens * is_gravity_active))
        self.program.setUniformValue("u_horizon_grid", float(horizon_grid * is_gravity_active))
        self.program.setUniformValue("u_terrain_speed", float(terrain_speed))
        self.program.setUniformValue("u_terrain_height", float(terrain_height * is_gravity_active))
        self.program.setUniformValue("u_doppler_shift", float(doppler_shift * is_gravity_active))
        
        # Background Engine & Generator Uniforms
        bg_mode = 0.0
        if self.parent_dialog and hasattr(self.parent_dialog, "combo_bg_mode"):
            bg_mode = float(self.parent_dialog.combo_bg_mode.currentIndex())
        else:
            bg_mode = float(self.get_setting("bg_mode", 0))

        bg_speed = self.get_setting("bg_speed", 1.0)
        bg_brightness = self.get_setting("bg_brightness", 1.0)
        bg_density = self.get_setting("bg_density", 0.5)
        bg_warp = self.get_setting("bg_warp", 0.0)
        bg_alpha = self.get_setting("bg_alpha", 1.0)
        
        is_bg_active = 1.0 if getattr(self.parent_dialog, "module_background_active", True) else 0.0
        
        # Modulacja tła z patchbay matrix
        bg_speed = max(0.0, min(5.0, bg_speed + mods["bg_speed"]))
        bg_brightness = max(0.0, min(3.0, bg_brightness + mods["bg_brightness"]))
        bg_warp = max(0.0, min(2.0, bg_warp + mods["bg_warp"]))
        bg_alpha = max(0.0, min(1.0, bg_alpha + mods["bg_alpha"]))

        is_trans_chk = False
        if self.parent_dialog and hasattr(self.parent_dialog, "chk_transparent_bg"):
            is_trans_chk = self.parent_dialog.chk_transparent_bg.isChecked()

        is_in_lab = self.parent_dialog is not None and hasattr(self.parent_dialog, "combo_presets")
        transparent_bg = 1.0 if (
            getattr(self, "is_desktop", False)
            or is_trans_chk
            or self.get_setting("transparent_bg", False)
            or bg_mode == 0
        ) else 0.0
        if getattr(self, "_plate_capture_active", False) or getattr(self, "_plate_opaque_window", False):
            transparent_bg = 0.0

        self.program.setUniformValue("u_bg_mode", float(bg_mode))
        self.program.setUniformValue("u_bg_speed", float(bg_speed * is_bg_active))
        self.program.setUniformValue("u_bg_brightness", float(bg_brightness * is_bg_active))
        self.program.setUniformValue("u_bg_density", float(bg_density))
        self.program.setUniformValue("u_bg_warp", float(bg_warp * is_bg_active))
        self.program.setUniformValue("u_bg_alpha", float(bg_alpha))
        self.program.setUniformValue("u_transparent_bg", float(transparent_bg))
        
        vertices = [
            QVector2D(-1.0, -1.0),
            QVector2D( 1.0, -1.0),
            QVector2D(-1.0,  1.0),
            QVector2D(-1.0,  1.0),
            QVector2D( 1.0, -1.0),
            QVector2D( 1.0,  1.0)
        ]
        
        self.program.enableAttributeArray(0)
        self.program.setAttributeArray(0, vertices)
        
        self.gl.glDrawArrays(self.gl.GL_TRIANGLES, 0, 6)
        
        self.program.disableAttributeArray(0)
        self.program.release()
        
        if is_transitioning:
            self._fbo_new.release()
            if self.gl:
                self.gl.glViewport(0, 0, w, h)
            
            # Render transition mix to screen
            self.compile_transition_shader()
            if hasattr(self, "_transition_program") and self._transition_program:
                self._transition_program.bind()
                self._transition_program.setUniformValue("u_progress", float(progress))
                self._transition_program.setUniformValue("u_time", float(self.time))
                self._transition_program.setUniformValue("u_bass", float(u_bass))
                self._transition_program.setUniformValue("u_beat", float(u_beat))
                self._transition_program.setUniformValue("u_morph_mode", int(getattr(self, "_current_morph_mode", 0)))
                
                self.gl.glActiveTexture(self.gl.GL_TEXTURE0)
                self.gl.glBindTexture(self.gl.GL_TEXTURE_2D, self._fbo_old.texture())
                self._transition_program.setUniformValue("u_tex_old", 0)
                
                self.gl.glActiveTexture(self.gl.GL_TEXTURE1)
                self.gl.glBindTexture(self.gl.GL_TEXTURE_2D, self._fbo_new.texture())
                self._transition_program.setUniformValue("u_tex_new", 1)

                
                self._transition_program.enableAttributeArray(0)
                self._transition_program.setAttributeArray(0, vertices)
                self.gl.glDrawArrays(self.gl.GL_TRIANGLES, 0, 6)
                self._transition_program.disableAttributeArray(0)
                self._transition_program.release()
                
                self.gl.glActiveTexture(self.gl.GL_TEXTURE0)
                
            self.update() # Request next frame immediately

    def compile_current_shader(self, force: bool = False, debounce: bool = False) -> str:
        if not self.context():
            return ""
        cache_key = getattr(self, "_pending_preset", None) or getattr(self, "active_preset_name", None)
        cache = getattr(self, "_program_cache", None)
        if cache is None:
            self._program_cache = {}
            cache = self._program_cache
        plate_cycle = bool(getattr(self, "_plate_opaque_window", False))
        interactive = bool(getattr(self, "_amd_interactive", False) or force or plate_cycle)
        code_hash = None
        if interactive and getattr(self, "current_fs_code", None):
            try:
                import hashlib
                code_hash = hashlib.sha1(self.current_fs_code.encode("utf-8", "ignore")).hexdigest()[:20]
            except Exception:
                code_hash = None
        lookup = code_hash or cache_key
        if lookup and lookup in cache:
            self.program = cache[lookup]
            return ""
        # RX 480: rotacja pulpitu nie kompiluje; GFX Lab może — z cache i cooldownem
        if getattr(self, "_gl_lite_compose", False) and getattr(self, "_amd_compile_count", 0) >= 1 and not interactive:
            logging.debug("[ShaderOpenGLWidget] AMD compile freeze — keeping current program")
            return ""
        if getattr(self, "_gl_lite_compose", False) and plate_cycle and not force:
            import time as _pytime
            now = _pytime.time()
            last = float(getattr(self, "_amd_last_force_compile", 0.0) or 0.0)
            if now - last < 1.5:
                return "deferred"
            self._amd_last_force_compile = now
        if getattr(self, "_gl_lite_compose", False) and interactive and debounce:
            import time as _pytime
            now = _pytime.time()
            last = float(getattr(self, "_amd_last_force_compile", 0.0) or 0.0)
            if now - last < 0.80:
                return ""
            self._amd_last_force_compile = now
        try:
            self.makeCurrent()
        except Exception:
            return "Fragment Shader Error: no current GL context"
            
        new_program = QOpenGLShaderProgram(self)
        
        if not new_program.addShaderFromSourceCode(QOpenGLShader.Vertex, VS_QUAD_SOURCE):
            return f"Vertex Shader Error: {new_program.log()}"
            
        fs_code = self.current_fs_code
        
        # Wstrzykiwanie deklaracji audio uniformów i telemetrii (z filtrowaniem pod kątem powtórzeń)
        audio_decls_raw = """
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
uniform float u_md_zoom;
uniform float u_md_spin;
uniform float u_md_wave;
uniform float u_md_flow;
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

uniform float u_voxel_size;
uniform float u_voxel_gap;
uniform float u_point_scan;
uniform float u_voxel_displace;
uniform float u_quantum_jitter;
uniform float u_fog_density;
uniform float u_god_rays;
uniform float u_fog_scatter;
uniform float u_dust_motes;
uniform float u_fog_anisotropy;
uniform float u_bloom_intensity;
uniform float u_anamorphic_flare;
uniform float u_rgb_split;
uniform float u_fisheye_curvature;
uniform float u_vignette;
uniform float u_gravity_lens;
uniform float u_horizon_grid;
uniform float u_terrain_speed;
uniform float u_terrain_height;
uniform float u_doppler_shift;

uniform float u_bg_mode;
uniform float u_bg_speed;
uniform float u_bg_brightness;
uniform float u_bg_density;
uniform float u_bg_warp;
uniform float u_bg_alpha;
uniform float u_transparent_bg;

uniform float u_kalejdoskop_active;
uniform float u_kalejdoskop_sides;
uniform float u_kalejdoskop_mirrors;
uniform float u_kalejdoskop_prisms;
uniform float u_kalejdoskop_speed;
uniform float u_kalejdoskop_blend;

uniform float u_raytrace_mode;
uniform float u_ray_bounces;
uniform float u_shadow_rays;
uniform float u_ray_precision;
uniform float u_raymarch_steps;
"""
        declared = parse_injected_decl_names(audio_decls_raw)
        needed_lines = [ln.strip() for ln in audio_decls_raw.strip().splitlines() if ln.strip()]
        fs_code = strip_injected_glsl_decls(fs_code, declared)
        lite = bool(getattr(self, "_gl_lite_compose", False))

        helper_funcs = ""
        if not lite:
            helper_funcs = """
float hash3_post(vec3 p) {
    p = fract(p * fract(p * vec3(443.8975, 397.2973, 491.1871)));
    return fract(p.x * p.y * p.z);
}

float fireNoise_post(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f*f*(3.0-2.0*f);
    return mix(
        mix(
            mix(hash3_post(i+vec3(0,0,0)), hash3_post(i+vec3(1,0,0)), f.x),
            mix(hash3_post(i+vec3(0,1,0)), hash3_post(i+vec3(1,1,0)), f.x),
            f.y
        ),
        mix(
            mix(hash3_post(i+vec3(0,0,1)), hash3_post(i+vec3(1,0,1)), f.x),
            mix(hash3_post(i+vec3(0,1,1)), hash3_post(i+vec3(1,1,1)), f.x),
            f.y
        ),
        f.z
    );
}

vec2 kaleido_centered_uv(vec2 p, float sides, float mirrors, float speed, float time, float blend) {
    if (blend <= 0.001) return p;
    float n_sides = max(3.0, sides);
    float ang = time * speed;
    float c = cos(ang), s = sin(ang);
    vec2 rot_p = mat2(c, -s, s, c) * p;
    float seg = 6.28318530718 / n_sides;
    float a = atan(rot_p.y, rot_p.x);
    float r = length(rot_p);
    a = mod(a, seg);
    if (mirrors > 0.5) {
        a = abs(a - seg * 0.5);
    }
    vec2 k_p = vec2(cos(a), sin(a)) * r;
    k_p = mat2(c, s, -s, c) * k_p;
    return mix(p, k_p, blend);
}

vec3 apply_kaleido_prisms(vec3 col, vec2 uv_coord, float sides, float prisms, float speed, float time, float blend, vec3 neon) {
    if (blend <= 0.001) return col;
    float k_sides = max(3.0, sides);
    float k_ang = time * speed;
    float c_k = cos(k_ang), s_k = sin(k_ang);
    vec2 k_p = mat2(c_k, -s_k, s_k, c_k) * uv_coord;
    float seg = 6.28318530718 / k_sides;
    float a = atan(k_p.y, k_p.x);
    float a_mod = mod(a, seg);
    float facet_dist = abs(a_mod - seg * 0.5) / (seg * 0.5);
    float seam_line = 1.0 - smoothstep(0.0, 0.008, min(a_mod, seg - a_mod));
    
    if (prisms > 0.01) {
        float prism_amp = prisms * 0.15 * (1.0 - facet_dist * 0.5);
        vec3 prism_rgb = vec3(
            1.0 + sin(a * k_sides + time * 2.0) * prism_amp,
            1.0 + sin(a * k_sides + 2.094 + time * 2.0) * prism_amp,
            1.0 + sin(a * k_sides + 4.188 + time * 2.0) * prism_amp
        );
        col = mix(col, col * prism_rgb, blend);
    }
    vec3 seam_glow = mix(neon, vec3(1.0, 0.98, 0.9), 0.3) * seam_line * 0.35 * (0.8 + 0.2 * sin(time * 3.0)) * blend;
    return col + seam_glow;
}

// --- 3D VOXEL GRID QUANTIZER & SPATIAL MATRIX ---
vec3 apply_voxel_grid(vec3 p, float v_size, float v_gap) {
    if (v_size < 0.005) return p;
    float grid_step = max(0.015, v_size * 0.20);
    float step_with_gap = grid_step * (1.0 + v_gap * 0.5);
    vec3 q = floor((p + grid_step * 0.5) / step_with_gap) * step_with_gap;
    return q;
}

// --- DYNAMIC TIMECHAIN B2B DEFORMATION & GFX LAB CALIBRATION ---
vec3 apply_timechain_b2b_deform(vec3 p, float time, float speed_mult, float warp_freq, float deform_amp, float glitch, float txs, float fee, float weight, float halving_pct, float ecm) {
    vec3 p_out = p;
    if (deform_amp > 0.001) {
        float f = max(0.5, warp_freq);
        p_out += vec3(
            sin(p.y * f + time * speed_mult * 0.5),
            cos(p.z * f + time * speed_mult * 0.5),
            sin(p.x * f + time * speed_mult * 0.5)
        ) * (deform_amp * 0.06);
    }
    if (glitch > 0.001) {
        float g_trigger = step(0.97, fract(sin(time * 30.0) * 43758.5453));
        p_out.x += (fract(sin(dot(p_out.yz, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * (glitch * g_trigger * 0.12);
    }
    if (txs > 0.0) {
        p_out.y += sin(p_out.x * 2.5 + time) * min(0.03, txs * 0.000008);
    }
    if (fee > 0.0) {
        p_out.z += cos(p_out.y * 3.0 + time * 1.5) * min(0.04, fee * 0.0008);
    }
    return p_out;
}

vec4 generateProceduralBackground(vec2 bg_uv) {
    if (u_bg_mode < 0.5) {
        return vec4(0.0, 0.0, 0.0, u_bg_alpha);
    }
    vec3 bg_col = vec3(0.0);
    float t_bg = u_time * u_bg_speed;
    vec2 p = bg_uv;
    if (u_bg_warp > 0.01) {
        p += vec2(sin(p.y * 6.0 + t_bg) * cos(p.x * 4.0), cos(p.x * 6.0 - t_bg) * sin(p.y * 4.0)) * u_bg_warp * 0.3;
    }
    // 1: Kosmos i Mgławica
    if (u_bg_mode > 0.5 && u_bg_mode < 1.5) {
        float stars = pow(hash3_post(vec3(p * (60.0 + u_bg_density * 100.0), 1.0)), 24.0);
        float neb = fireNoise_post(vec3(p * 2.0, t_bg * 0.1));
        bg_col = mix(vec3(0.02, 0.05, 0.15), u_color_neon * 0.4, neb) + vec3(stars * 2.5);
    }
    // 2: Cyberpunk Matrix Digital Rain
    else if (u_bg_mode > 1.5 && u_bg_mode < 2.5) {
        vec2 m_grid = vec2(floor(p.x * (30.0 + u_bg_density * 40.0)), p.y * 15.0);
        float col_speed = hash3_post(vec3(m_grid.x, 0.0, 0.0)) * 2.0 + 1.0;
        float drop = fract(p.y * 2.5 - t_bg * col_speed);
        float char_glow = smoothstep(0.0, 0.15, drop) * smoothstep(1.0, 0.8, drop);
        float char_noise = hash3_post(vec3(m_grid, floor(t_bg * 8.0)));
        vec3 rain_col = mix(vec3(0.0, 1.0, 0.4), vec3(0.8, 1.0, 0.9), step(0.92, char_noise));
        bg_col = rain_col * char_glow * (0.4 + u_bass * 0.8);
    }
    // 3: 80s Synthwave Sunset & Neon Grid
    else if (u_bg_mode > 2.5 && u_bg_mode < 3.5) {
        float sun_dist = length(p - vec2(0.0, 0.15));
        float sun = smoothstep(0.35, 0.33, sun_dist);
        float sun_cut = step(0.03, fract(p.y * 20.0));
        if (p.y < 0.15) sun *= sun_cut;
        vec3 sun_col = mix(vec3(1.0, 0.8, 0.0), vec3(1.0, 0.0, 0.5), (p.y + 0.2) * 2.0);
        
        float grid_p = 1.0 / (abs(p.y + 0.3) + 0.05);
        float grid_x = smoothstep(0.0, 0.06, abs(fract(p.x * grid_p * 0.5) - 0.5));
        float grid_z = smoothstep(0.0, 0.06, abs(fract(grid_p * 0.4 - t_bg * 0.8) - 0.5));
        float grid = (1.0 - min(grid_x, grid_z)) * step(p.y, -0.28);
        vec3 grid_col = mix(vec3(0.0, 0.8, 1.0), vec3(1.0, 0.0, 0.8), grid_p * 0.1);
        
        bg_col = sun * sun_col * 1.5 + grid * grid_col * 1.8;
    }
    // 4: Akcelerator Cząstek / Quantum Tunnel
    else if (u_bg_mode > 3.5 && u_bg_mode < 4.5) {
        float r = length(p);
        float a = atan(p.y, p.x);
        float tunnel_z = 1.0 / (r + 0.01) + t_bg * 2.0;
        float rings = smoothstep(0.1, 0.0, abs(fract(tunnel_z * 0.5) - 0.5));
        float rays = smoothstep(0.1, 0.0, abs(fract(a * 4.0 / 3.14159) - 0.5));
        bg_col = (rings * u_color_neon + rays * vec3(0.0, 1.0, 0.8)) * (1.0 + u_treble * 1.5) * (1.0 / (r * 2.0 + 0.5));
    }
    // 5: Hexagonal Tech Hive Pulse
    else {
        vec2 h_uv = p * (8.0 + u_bg_density * 12.0);
        vec2 h_id = floor(h_uv);
        float h_noise = hash3_post(vec3(h_id, 0.0));
        float pulse = sin(t_bg * 3.0 + h_noise * 6.28) * 0.5 + 0.5;
        float hex_border = smoothstep(0.0, 0.08, abs(fract(h_uv.x) - 0.5) * abs(fract(h_uv.y) - 0.5));
        bg_col = mix(vec3(0.02, 0.01, 0.05), u_color_neon * pulse * 1.2, 1.0 - hex_border);
    }
    
    return vec4(bg_col * u_bg_brightness, u_bg_alpha);
}
"""

        # Wstrzyknięcie deklaracji i funkcji pomocniczych pod dyrektywą #version
        ver_match = re.search(r'^\s*#version[^\n]*\n', fs_code, re.MULTILINE)
        if ver_match:
            ver_end = ver_match.end()
            fs_code = fs_code[:ver_end] + "\n".join(needed_lines) + "\n" + helper_funcs + "\n" + fs_code[ver_end:]
        else:
            fs_code = "#version 120\n" + "\n".join(needed_lines) + "\n" + helper_funcs + "\n" + fs_code

        if not lite:
            # Kalejdoskop tylko w main() — inaczej pierwsze `vec2 p` w generateProceduralBackground porywa wstrzyknięcie
            if "kaleido_centered_uv(" not in fs_code:
                def _inject_kaleido_uv(match):
                    decl = match.group(1)
                    var_name = match.group(2)
                    return f"{decl}\n    {var_name} = kaleido_centered_uv({var_name}, u_kalejdoskop_sides, u_kalejdoskop_mirrors, u_kalejdoskop_speed, u_time, u_kalejdoskop_blend);"
                main_idx = fs_code.find("void main(")
                if main_idx >= 0:
                    head, tail = fs_code[:main_idx], fs_code[main_idx:]
                    tail = re.sub(r"(vec2\s+(uv|z|p)\s*=[^;]+;)", _inject_kaleido_uv, tail, count=1)
                    fs_code = head + tail

            # Uniwersalne wstrzykiwanie wokselizacji i kalibracji telemetrii do pętli raymarchingu
            if "apply_voxel_grid(" not in fs_code:
                def _inject_voxel_raymarch(match):
                    stmt = match.group(1)
                    var_p = match.group(2)
                    return (
                        f"{stmt}\n"
                        f"        if (u_voxel_size > 0.005) {var_p} = apply_voxel_grid({var_p}, u_voxel_size, u_voxel_gap);\n"
                        f"        if (u_voxel_displace > 0.001) {var_p} += sin({var_p} * 18.0 + u_time * 2.0) * (u_voxel_displace * 0.04);\n"
                        f"        if (u_quantum_jitter > 0.001) {var_p} += (fract(sin(dot({var_p}, vec3(12.9898, 78.233, 45.164))) * 43758.5453) - 0.5) * (u_quantum_jitter * 0.02);\n"
                        f"        {var_p} = apply_timechain_b2b_deform({var_p}, u_time, u_speed_mult, u_warp_freq, u_deform_amp, u_glitch_val, u_txs, u_fee, u_weight, u_halving_pct, u_ecm);"
                    )
                fs_code = re.sub(
                    r"(vec3\s+(p|pos|w|pos_curr|rp)\s*=\s*(?:rot\s*\*\s*)?\(?(?:ro\s*\+\s*rd\s*\*\s*t|ro\s*\+\s*t\s*\*\s*rd)\)?\s*;)",
                    _inject_voxel_raymarch,
                    fs_code,
                    count=1
                )

            # Podmiana OSTATNIEGO wystąpienia gl_FragColor na wersję z proceduralnym tłem i pryzmatami
            last_frag = fs_code.rfind("gl_FragColor")
            if last_frag >= 0:
                end_stmt = fs_code.find(";", last_frag)
                if end_stmt > last_frag:
                    hit_var = "hit_box" if "hit_box" in fs_code else ("hit" if "hit" in fs_code else "true")
                    orig_stmt = fs_code[last_frag:end_stmt+1]
                    transparent_wrap = f"""if (!{hit_var}) {{
        if (u_transparent_bg > 0.5 && u_bg_mode < 0.5) {{
            gl_FragColor = vec4(0.0, 0.0, 0.0, 0.0);
        }} else {{
            gl_FragColor = generateProceduralBackground(v_uv * 2.0 - 1.0);
        }}
    }} else {{
        {orig_stmt}
        gl_FragColor.rgb = apply_kaleido_prisms(gl_FragColor.rgb, v_uv * 2.0 - 1.0, u_kalejdoskop_sides, u_kalejdoskop_prisms, u_kalejdoskop_speed, u_time, u_kalejdoskop_blend, u_color_neon);
    }}"""
                    fs_code = fs_code[:last_frag] + transparent_wrap + fs_code[end_stmt+1:]

        logging.info("[ShaderOpenGLWidget] GLSL source %d chars lite=%s", len(fs_code), lite)
        for _h in logging.getLogger().handlers:
            try:
                _h.flush()
            except Exception:
                pass

        try:
            from shader_step_budget import apply_step_budget
            fs_code, step_cap = apply_step_budget(fs_code)
            self._preset_step_cap = step_cap
            ok_fs = new_program.addShaderFromSourceCode(QOpenGLShader.Fragment, fs_code)
        except Exception as e:
            try:
                new_program.deleteLater()
            except Exception:
                pass
            return f"Fragment Shader Error: native compile exception ({e})"
        if not ok_fs:
            err_log = new_program.log()
            try:
                new_program.deleteLater()
            except Exception:
                pass
            return f"Fragment Shader Error: {err_log}"
            
        new_program.bindAttributeLocation("position", 0)
        if not new_program.link():
            err = f"Shader Link Error: {new_program.log()}"
            try:
                new_program.deleteLater()
            except Exception:
                pass
            return err
            
        self.program = new_program
        self._amd_compile_count = getattr(self, "_amd_compile_count", 0) + 1
        cache = getattr(self, "_program_cache", None)
        if cache is None:
            self._program_cache = {}
            cache = self._program_cache
        if cache_key:
            cache[cache_key] = new_program
        if code_hash:
            cache[code_hash] = new_program
        return ""

    def compile_transition_shader(self):
        if hasattr(self, "_transition_program") and self._transition_program:
            return
        from PyQt5.QtGui import QOpenGLShaderProgram, QOpenGLShader
        prog = QOpenGLShaderProgram(self)
        VS_CODE = """
attribute vec2 position;
varying vec2 v_uv;
void main() {
    v_uv = position * 0.5 + 0.5;
    gl_Position = vec4(position, 0.0, 1.0);
}
"""
        FS_CODE = """#version 120
#ifdef GL_ES
precision mediump float;
#endif
varying vec2 v_uv;
uniform sampler2D u_tex_old;
uniform sampler2D u_tex_new;
uniform float u_progress;
uniform float u_time;
uniform float u_bass;
uniform float u_beat;
uniform int u_morph_mode;

float hash_morph(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

void main() {
    float p = smoothstep(0.0, 1.0, clamp(u_progress, 0.0, 1.0));
    vec2 uv = v_uv;
    vec2 uv_old = uv;
    vec2 uv_new = uv;

    vec4 col_old = vec4(0.0);
    vec4 col_new = vec4(0.0);

    // Tryb 0: Liquid Vortex Warp (Wir Czasoprzestrzenny)
    if (u_morph_mode == 0) {
        vec2 center = vec2(0.5);
        vec2 dir = uv - center;
        float dist = length(dir);
        float angle = atan(dir.y, dir.x);
        float twist = sin(p * 3.14159265) * (3.0 + u_bass * 4.0);
        angle += (1.0 - dist) * twist;
        vec2 warped_uv = center + vec2(cos(angle), sin(angle)) * dist;
        uv_old = mix(uv, warped_uv, p);
        uv_new = mix(warped_uv, uv, 1.0 - p);
        col_old = texture2D(u_tex_old, uv_old);
        col_new = texture2D(u_tex_new, uv_new);
    }
    // Tryb 1: Cyber Glitch Slice & Chromatic Aberration
    else if (u_morph_mode == 1) {
        float slice_y = floor(uv.y * 28.0);
        float slice_offset = (hash_morph(vec2(slice_y, floor(u_time * 12.0))) - 0.5) * sin(p * 3.14159265) * (0.35 + u_beat * 0.3);
        uv_old.x += slice_offset * (1.0 - p);
        uv_new.x -= slice_offset * p;
        col_old = texture2D(u_tex_old, uv_old);
        col_new = texture2D(u_tex_new, uv_new);
        col_old.r = texture2D(u_tex_old, uv_old + vec2(slice_offset * 0.04, 0.0)).r;
        col_new.b = texture2D(u_tex_new, uv_new - vec2(slice_offset * 0.04, 0.0)).b;
    }
    // Tryb 2: Prism Iris Radial Expansion (Rozszerzenie Kołowe)
    else if (u_morph_mode == 2) {
        vec2 center = vec2(0.5);
        float dist = length(uv - center);
        float r = p * 0.85;
        float edge = smoothstep(r - 0.08, r + 0.08, dist);
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        vec4 merged = mix(col_new, col_old, edge);
        vec3 iris_glow = vec3(0.0, 1.0, 0.85) * (1.0 - abs(edge - 0.5) * 2.0) * (1.2 + u_beat * 1.5);
        gl_FragColor = vec4(merged.rgb + iris_glow, 1.0);
        return;
    }
    // Tryb 3: Zoom Pulse Tunnel Warp (Tunelowe Przybliżenie)
    else if (u_morph_mode == 3) {
        vec2 center = vec2(0.5);
        float scale_old = 1.0 + p * (1.8 + u_bass * 1.2);
        float scale_new = 1.0 + (1.0 - p) * (1.8 + u_bass * 1.2);
        uv_old = center + (uv - center) / scale_old;
        uv_new = center + (uv - center) / scale_new;
        col_old = texture2D(u_tex_old, uv_old);
        col_new = texture2D(u_tex_new, uv_new);
    }
    // Tryb 4: Wave Ripple Displace (Fale Wodne i Dyspersja)
    else if (u_morph_mode == 4) {
        vec2 ripple = vec2(
            sin(uv.y * 18.0 + u_time * 6.0) * sin(p * 3.14159265) * 0.08,
            cos(uv.x * 18.0 + u_time * 6.0) * sin(p * 3.14159265) * 0.08
        );
        uv_old += ripple;
        uv_new -= ripple;
        col_old = texture2D(u_tex_old, uv_old);
        col_new = texture2D(u_tex_new, uv_new);
    }
    // Tryb 5: Granular Noise Dissolve (Rozpad Cząsteczkowy)
    else if (u_morph_mode == 5) {
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        float n = hash_morph(uv * 850.0);
        float threshold = step(n, p);
        gl_FragColor = mix(col_old, col_new, threshold);
        return;
    }
    // Tryb 6: Alpha Crossfade (Płynne Przenikanie)
    else if (u_morph_mode == 6) {
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
    }
    // Tryb 7: Linear Wipe Left (Kurtyna w Lewo)
    else if (u_morph_mode == 7) {
        float edge_pos = 1.0 - p;
        float edge = smoothstep(edge_pos - 0.02, edge_pos + 0.02, uv.x);
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        vec4 merged = mix(col_old, col_new, 1.0 - edge);
        vec3 glow = vec3(0.0, 0.9, 1.0) * (1.0 - abs(edge - 0.5) * 2.0) * 1.5;
        gl_FragColor = vec4(merged.rgb + glow, 1.0);
        return;
    }
    // Tryb 8: Linear Wipe Right (Kurtyna w Prawo)
    else if (u_morph_mode == 8) {
        float edge_pos = p;
        float edge = smoothstep(edge_pos - 0.02, edge_pos + 0.02, uv.x);
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        vec4 merged = mix(col_new, col_old, edge);
        vec3 glow = vec3(1.0, 0.2, 0.8) * (1.0 - abs(edge - 0.5) * 2.0) * 1.5;
        gl_FragColor = vec4(merged.rgb + glow, 1.0);
        return;
    }
    // Tryb 9: Linear Wipe Up (Kurtyna w Górę)
    else if (u_morph_mode == 9) {
        float edge_pos = p;
        float edge = smoothstep(edge_pos - 0.02, edge_pos + 0.02, uv.y);
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        vec4 merged = mix(col_new, col_old, edge);
        vec3 glow = vec3(0.2, 1.0, 0.3) * (1.0 - abs(edge - 0.5) * 2.0) * 1.5;
        gl_FragColor = vec4(merged.rgb + glow, 1.0);
        return;
    }
    // Tryb 10: Linear Wipe Down (Kurtyna w Dół)
    else if (u_morph_mode == 10) {
        float edge_pos = 1.0 - p;
        float edge = smoothstep(edge_pos - 0.02, edge_pos + 0.02, uv.y);
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        vec4 merged = mix(col_new, col_old, 1.0 - edge);
        vec3 glow = vec3(1.0, 0.8, 0.1) * (1.0 - abs(edge - 0.5) * 2.0) * 1.5;
        gl_FragColor = vec4(merged.rgb + glow, 1.0);
        return;
    }
    // Tryb 11: Light Bloom Flash (Błysk Światła)
    else if (u_morph_mode == 11) {
        col_old = texture2D(u_tex_old, uv);
        col_new = texture2D(u_tex_new, uv);
        float flash = sin(p * 3.14159265);
        vec4 base = mix(col_old, col_new, p);
        gl_FragColor = vec4(base.rgb + vec3(flash * 1.4), 1.0);
        return;
    }
    // Tryb 12: Pixelate Mosaic Morph (Mozaika Pikselowa)
    else if (u_morph_mode == 12) {
        float pix_size = sin(p * 3.14159265) * 0.08 + 0.001;
        vec2 p_uv = floor(uv / pix_size) * pix_size;
        col_old = texture2D(u_tex_old, p_uv);
        col_new = texture2D(u_tex_new, p_uv);
    }
    // Tryb 13: Spiral Galaxy Twirl (Skręt Spiralny)
    else if (u_morph_mode == 13) {
        vec2 center = vec2(0.5);
        vec2 d = uv - center;
        float r = length(d);
        float theta = atan(d.y, d.x) + sin(p * 3.14159265) * 4.0 * (1.0 - r);
        vec2 s_uv = center + vec2(cos(theta), sin(theta)) * r;
        uv_old = mix(uv, s_uv, p);
        uv_new = mix(s_uv, uv, 1.0 - p);
        col_old = texture2D(u_tex_old, uv_old);
        col_new = texture2D(u_tex_new, uv_new);
    }
    // Tryb 14: Instant Cut (Cięcie Natychmiastowe)
    else {
        gl_FragColor = texture2D(u_tex_new, uv);
        return;
    }

    vec4 final_col = mix(col_old, col_new, p);
    gl_FragColor = final_col;
}
"""
        v_ok = prog.addShaderFromSourceCode(QOpenGLShader.Vertex, VS_CODE)
        f_ok = prog.addShaderFromSourceCode(QOpenGLShader.Fragment, FS_CODE)
        if v_ok and f_ok:
            prog.bindAttributeLocation("position", 0)
            if prog.link():
                self._transition_program = prog
            else:
                logging.warning("Transition program link warning: %s", prog.log())
                self._transition_program = prog
        else:
            logging.warning("Transition shader source compilation warning: %s", prog.log())


    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.last_pos = event.pos()
            event.accept()
        elif event.button() == Qt.RightButton:
            p = self.parent()
            while p and not hasattr(p, "contextMenuEvent"):
                p = p.parent()
            if p and hasattr(p, "contextMenuEvent"):
                p.contextMenuEvent(event)
                event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        # Jeśli jesteśmy w głównym TimechainCanvasWidget, drag płytki jest obsługiwany przez niego
        if self.parent() and hasattr(self.parent(), "dragging_cube"):
            return
            
        if event.buttons() & Qt.LeftButton:
            if not hasattr(self, "last_pos") or self.last_pos.isNull():
                self.last_pos = event.pos()
            dx = event.x() - self.last_pos.x()
            dy = event.y() - self.last_pos.y()
            self.user_rot_y += dx * 0.012
            self.user_rot_x += dy * 0.012
            self.last_pos = event.pos()
            self.update()
            event.accept()

    def wheelEvent(self, event):
        if self.parent() and hasattr(self.parent(), "cube_scale"):
            return # Wheel obsługiwany przez TimechainCanvasWidget
            
        delta = event.angleDelta().y()
        if delta > 0:
            self.scale_factor = min(5.0, round(self.scale_factor + 0.1, 2))
        else:
            self.scale_factor = max(0.2, round(self.scale_factor - 0.1, 2))
            
        if self.parent_dialog and hasattr(self.parent_dialog, "lbl_zoom_stat"):
            self.parent_dialog.lbl_zoom_stat.setText(f"🔍 {self.scale_factor:.1f}x")
            
        self.update()
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        p = self.parent()
        while p and not hasattr(p, "toggle_fullscreen"):
            p = p.parent()
        if p and hasattr(p, "toggle_fullscreen"):
            p.toggle_fullscreen()
            event.accept()
        else:
            self.user_rot_x = 0.5
            self.user_rot_y = 0.5
            self.scale_factor = 1.0
            self.update()
            event.accept()

    def paintEvent(self, event):
        super().paintEvent(event)
        
        # Opcjonalny render nakładki widgetu pulpitu (PiP Ghost Layer)
        p = self.parent()
        while p and not hasattr(p, "pip_overlay_active"):
            p = p.parent()
            
        if p and getattr(p, "pip_overlay_active", False):
            painter = QPainter(self)
            try:
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setRenderHint(QPainter.TextAntialiasing)
                self.draw_pip_desktop_overlay(painter)
            finally:
                if painter.isActive():
                    painter.end()

    def draw_pip_desktop_overlay(self, painter):
        card_w = 270
        card_h = 150
        card_x = 24
        card_y = 24
        
        card_rect = QRectF(card_x, card_y, card_w, card_h)
        painter.fillRect(card_rect, QColor(8, 12, 20, 205))
        
        glow_pen = QPen(QColor(0, 255, 204, 220), 1.5)
        painter.setPen(glow_pen)
        painter.drawRoundedRect(card_rect, 6, 6)
        
        painter.setFont(create_font("Consolas", 8, bold=True))
        painter.setPen(QColor(0, 255, 204))
        painter.drawText(QRectF(card_x + 12, card_y + 10, card_w - 24, 16), Qt.AlignLeft, "🔱 VERITAS TIMECHAIN (PiP)")
        
        painter.setPen(QPen(QColor(0, 255, 204, 80), 1.0))
        painter.drawLine(int(card_x + 12), int(card_y + 28), int(card_x + card_w - 12), int(card_y + 28))
        
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc)
        utc_sec = now.hour * 3600 + now.minute * 60 + now.second + 3600
        beat = ((utc_sec / 86400.0) * 1000.0) % 1000.0
        
        painter.setFont(create_font("Consolas", 14, bold=True))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(card_x + 12, card_y + 34, card_w - 24, 24), Qt.AlignLeft, f"@{beat:06.2f}")
        
        painter.setFont(create_font("Consolas", 7.5))
        painter.setPen(QColor(56, 189, 248))
        painter.drawText(QRectF(card_x + 12, card_y + 62, card_w - 24, 14), Qt.AlignLeft, "BLOCK: #884,210  •  FEE: 18 sat/vB")
        
        painter.setPen(QColor(167, 139, 250))
        painter.drawText(QRectF(card_x + 12, card_y + 78, card_w - 24, 14), Qt.AlignLeft, "SEAL: 0x7a3f890c21be74e1")
        
        painter.setPen(QColor(148, 163, 184))
        painter.drawText(QRectF(card_x + 12, card_y + 96, card_w - 24, 14), Qt.AlignLeft, "ENTROPY / VOICE POWER:")
        
        bar_x = card_x + 12
        bar_y = card_y + 112
        bar_w = card_w - 24
        bar_h = 10
        painter.fillRect(QRectF(bar_x, bar_y, bar_w, bar_h), QColor(20, 25, 38))
        painter.fillRect(QRectF(bar_x, bar_y, bar_w * 0.78, bar_h), QColor(0, 255, 204, 200))
        painter.setPen(QPen(QColor(0, 255, 204, 120), 1.0))
        painter.drawRect(QRectF(bar_x, bar_y, bar_w, bar_h))
        
        painter.setFont(create_font("Consolas", 6.5, bold=True))
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(QRectF(bar_x, bar_y, bar_w * 0.78, bar_h), Qt.AlignCenter, "78% SEALED")
        
        painter.setFont(create_font("Consolas", 6.5, italic=True))
        painter.setPen(QColor(100, 116, 139))
        painter.drawText(QRectF(card_x + 12, card_y + 128, card_w - 24, 12), Qt.AlignRight, "Sovereign Desktop Overlay")


# ==========================================
# INTERFEJS MODUŁU WIZUALIZACJI (SHADER LAB)
# ==========================================

from PyQt5.QtWidgets import QDial
from PyQt5.QtGui import QPainter, QPen, QBrush, QRadialGradient

class DraggableHUDPanel(QFrame):
    """
    Ruchomy, półprzezroczysty panel HUD dla Veritas Shader Lab.
    W trybie pływającym (Floating HUD) użytkownik może chwycić panel
    za nagłówek/tło i swobodnie przemieszczać go po całym oknie lub pełnym ekranie.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_floating = False
        self.is_dragging = False
        self.drag_position = QPoint()
        self.setObjectName("hud_panel")

    def mousePressEvent(self, event):
        if self.is_floating and event.button() == Qt.LeftButton:
            child = self.childAt(event.pos())
            if child is None or child == self or isinstance(child, (QLabel, QFrame)):
                self.is_dragging = True
                self.drag_position = event.pos()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_floating and self.is_dragging and (event.buttons() & Qt.LeftButton):
            parent = self.parentWidget()
            if parent:
                new_pos = self.mapToParent(event.pos() - self.drag_position)
                max_x = max(0, parent.width() - self.width())
                max_y = max(0, parent.height() - self.height())
                clamped_x = max(0, min(max_x, new_pos.x()))
                clamped_y = max(0, min(max_y, new_pos.y()))
                self.move(clamped_x, clamped_y)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.is_dragging:
            self.is_dragging = False
            event.accept()
            return
        super().mouseReleaseEvent(event)


class GLSLHighlighter(QSyntaxHighlighter):
    """Cyberpunk High-Contrast Syntax Highlighter for live GLSL Fragment Shaders."""
    def __init__(self, parent=None):
        super().__init__(parent)
        import re
        self.highlighting_rules = []
        
        # 1. Dyrektywy preprocesora i stałe GL (#version, #ifdef, #endif, #define, GL_ES, etc.)
        prep_format = QTextCharFormat()
        prep_format.setForeground(QColor("#c084fc")) # Neon Violet
        prep_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append((re.compile(r"^\s*#\w+"), prep_format))
        self.highlighting_rules.append((re.compile(r"\bGL_ES\b"), prep_format))
        self.highlighting_rules.append((re.compile(r"\bGL_[A-Z0-9_]+\b"), prep_format))
        
        # 2. Modyfikatory precyzji (precision, mediump, highp, lowp)
        prec_format = QTextCharFormat()
        prec_format.setForeground(QColor("#e879f9")) # Neon Fuchsia
        prec_format.setFontWeight(QFont.Bold)
        for p in [r"\bprecision\b", r"\bmediump\b", r"\bhighp\b", r"\blowp\b"]:
            self.highlighting_rules.append((re.compile(p), prec_format))
            
        # 3. Samplery i tekstury (sampler2D, samplerCube, sampler3D, texture2D)
        sampler_format = QTextCharFormat()
        sampler_format.setForeground(QColor("#fbbf24")) # Vivid Amber / Gold
        sampler_format.setFontWeight(QFont.Bold)
        for s in [r"\bsampler2D\b", r"\bsamplerCube\b", r"\bsampler3D\b", r"\btexture2D\b", r"\btextureCube\b"]:
            self.highlighting_rules.append((re.compile(s), sampler_format))
            
        # 4. Kwalifikatory pamięci i wejścia/wyjścia (uniform, varying, attribute, const, in, out)
        storage_format = QTextCharFormat()
        storage_format.setForeground(QColor("#f472b6")) # Electric Pink
        storage_format.setFontWeight(QFont.Bold)
        for sq in [r"\buniform\b", r"\bvarying\b", r"\battribute\b", r"\bconst\b", r"\bin\b", r"\bout\b", r"\binout\b"]:
            self.highlighting_rules.append((re.compile(sq), storage_format))
            
        # 5. Typy danych GLSL (vec2, vec3, vec4, mat2, mat3, mat4, float, int, bool, void)
        type_format = QTextCharFormat()
        type_format.setForeground(QColor("#00ffcc")) # Electric Cyan
        type_format.setFontWeight(QFont.Bold)
        types = [
            r"\bvec2\b", r"\bvec3\b", r"\bvec4\b", r"\bmat2\b", r"\bmat3\b", r"\bmat4\b",
            r"\bivec2\b", r"\bivec3\b", r"\bivec4\b", r"\bbvec2\b", r"\bbvec3\b", r"\bbvec4\b",
            r"\bfloat\b", r"\bint\b", r"\bbool\b", r"\bvoid\b"
        ]
        for t in types:
            self.highlighting_rules.append((re.compile(t), type_format))
            
        # 6. Kontrola przepływu (if, else, for, while, return, discard, break, continue)
        flow_format = QTextCharFormat()
        flow_format.setForeground(QColor("#38bdf8")) # Neon Blue
        flow_format.setFontWeight(QFont.Bold)
        for fl in [r"\bif\b", r"\belse\b", r"\bfor\b", r"\bwhile\b", r"\breturn\b", r"\bdiscard\b", r"\bbreak\b", r"\bcontinue\b"]:
            self.highlighting_rules.append((re.compile(fl), flow_format))
            
        # 7. Wbudowane funkcje matematyczne GPU
        func_format = QTextCharFormat()
        func_format.setForeground(QColor("#22d3ee")) # Vivid Cyan
        func_format.setFontWeight(QFont.DemiBold)
        funcs = [
            r"\bsin\b", r"\bcos\b", r"\btan\b", r"\basin\b", r"\bacos\b", r"\batan\b",
            r"\bmin\b", r"\bmax\b", r"\bclamp\b", r"\bmix\b", r"\bstep\b", r"\bsmoothstep\b",
            r"\blength\b", r"\bdistance\b", r"\bdot\b", r"\bcross\b", r"\bnormalize\b",
            r"\bfract\b", r"\bfloor\b", r"\bceil\b", r"\bmod\b", r"\bpow\b", r"\bexp\b",
            r"\bsqrt\b", r"\binversesqrt\b", r"\babs\b", r"\bsign\b",
            r"\bgl_FragColor\b", r"\bgl_FragCoord\b"
        ]
        for pattern in funcs:
            self.highlighting_rules.append((re.compile(pattern), func_format))
            
        # 8. Nazwy funkcji użytkownika (rotateX, rotateY, rotateZ, sdBox, etc.)
        user_func_format = QTextCharFormat()
        user_func_format.setForeground(QColor("#facc15")) # Bright Golden Amber
        user_func_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append((re.compile(r"\b[a-zA-Z_][a-zA-Z0-9_]*(?=\s*\()"), user_func_format))
        
        # 9. Uniformy Veritas (u_time, u_bass, u_resolution, etc.)
        uniform_format = QTextCharFormat()
        uniform_format.setForeground(QColor("#4ade80")) # Matrix Lime Green
        uniform_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append((re.compile(r"\bu_[a-zA-Z0-9_]+\b"), uniform_format))
        
        # 10. Atrybuty i zmienne varying (v_uv, etc.)
        varying_format = QTextCharFormat()
        varying_format.setForeground(QColor("#34d399")) # Emerald Mint
        varying_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append((re.compile(r"\bv_[a-zA-Z0-9_]+\b"), varying_format))
        
        # 11. Liczby i stałe numeryczne (120, 1.0, 0.5, 42, 0x88)
        num_format = QTextCharFormat()
        num_format.setForeground(QColor("#fb923c")) # Bright Amber / Orange
        self.highlighting_rules.append((re.compile(r"\b0x[0-9a-fA-F]+\b"), num_format))
        self.highlighting_rules.append((re.compile(r"\b\d+(\.\d*)?([eE][+-]?\d+)?f?\b"), num_format))
        
        # 12. Interpunkcja, nawiasy i operatory (; , ( ) { } [ ] = + - * / < > !)
        punct_format = QTextCharFormat()
        punct_format.setForeground(QColor("#94a3b8")) # Metallic Ice
        self.highlighting_rules.append((re.compile(r"[;,\(\)\{\}\[\]\=\+\-\*\/\<\>\!\?:]"), punct_format))
        
        # 13. Komentarze jednolinijkowe (// ...)
        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor("#64748b")) # Dimmed Slate Blue
        self.comment_format.setFontItalic(True)
        self.highlighting_rules.append((re.compile(r"//[^\n]*"), self.comment_format))

    def highlightBlock(self, text):
        for pattern, fmt in self.highlighting_rules:
            for match in pattern.finditer(text):
                start = match.start()
                length = match.end() - start
                self.setFormat(start, length, fmt)


class CyberCodeEditor(QPlainTextEdit):
    """
    Cybernetyczny edytor kodu GLSL z półprzezroczystym panelem HUD,
    lekkim deszczem cyfrowym (Matrix Digital Rain) w tle oraz ostrym,
    kontrastowym trójwymiarowym cieniem czcionki zoptymalizowanym pod 60 FPS.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        import random
        self.cursor_visible = True
        self.cursor_timer = QTimer(self)
        self.cursor_timer.timeout.connect(self._blink_cursor)
        self.cursor_timer.start(500)
        
        # Półprzezroczystość i marginesy
        self.viewport().setAutoFillBackground(False)
        self.setViewportMargins(4, 2, 4, 2)
        
        # Parametry cienia i kolorów
        self.shadow_color = QColor(0, 0, 0, 240)
        self.default_text_color = QColor("#e2e8f0")
        self.shadow_offset_x = 1.2
        self.shadow_offset_y = 1.2
        
        # Lekki strumień deszczu Matrix w tle (zoptymalizowany pod kątem CPU)
        self.matrix_streams = []
        self.matrix_timer = QTimer(self)
        self.matrix_timer.timeout.connect(self._update_matrix_rain)
        self.matrix_timer.start(100) # 10 FPS lekki puls w tle bez obciążania procesora
        
    def _blink_cursor(self):
        if self.hasFocus():
            self.cursor_visible = not self.cursor_visible
            self.viewport().update()

    def _update_matrix_rain(self):
        if not self.isVisible():
            return
        import random
        w = self.viewport().width()
        h = self.viewport().height()
        if w > 40 and h > 40:
            if not self.matrix_streams:
                num_columns = max(3, int(w // 30))
                for col_idx in range(num_columns):
                    self.matrix_streams.append({
                        "x": 10 + col_idx * 30,
                        "y": float(random.randint(-60, h)),
                        "speed": random.uniform(1.8, 3.8),
                        "chars": [random.choice(["0", "1", "₿", "Ψ", "λ", "x", "y", "z", "7", "F", "A", "Σ", "∇"]) for _ in range(8)],
                        "length": 8
                    })
            else:
                for stream in self.matrix_streams:
                    stream["y"] += stream["speed"]
                    if stream["y"] - stream["length"] * 11 > h:
                        stream["y"] = -float(random.randint(20, 80))
                        stream["speed"] = random.uniform(1.8, 3.8)
            self.viewport().update()

    def paintEvent(self, event):
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        
        # 1. Półprzezroczyste szklane tło (Glassmorphism)
        painter.fillRect(event.rect(), QColor(6, 10, 18, 195))
        
        # 2. Ambientowy Deszcz Cyfrowy (Matrix Rain)
        if self.matrix_streams:
            painter.setFont(create_font("Consolas", 6.2, bold=True))
            for stream in self.matrix_streams:
                col_x = int(stream["x"])
                y_pos = stream["y"]
                for char_idx, char in enumerate(stream["chars"]):
                    char_y = int(y_pos - char_idx * 11)
                    if 0 <= char_y <= self.viewport().height() + 15:
                        if char_idx == 0:
                            painter.setPen(QColor(255, 255, 255, 95))
                        else:
                            alpha = int(max(0, 50 * (1.0 - char_idx / 8.0)))
                            painter.setPen(QColor(0, 255, 65, alpha))
                        painter.drawText(col_x, char_y, char)

        offset = self.contentOffset()
        block = self.firstVisibleBlock()
        top = self.blockBoundingGeometry(block).translated(offset).top()
        bottom = top + self.blockBoundingRect(block).height()
        
        # Zaznaczenie tekstu
        cursor = self.textCursor()
        sel_start = cursor.selectionStart()
        sel_end = cursor.selectionEnd()
        has_selection = (sel_start != sel_end)
        
        # 3. Rysowanie zaznaczenia
        if has_selection:
            painter.save()
            sel_block = self.document().findBlock(sel_start)
            end_block = self.document().findBlock(sel_end)
            curr = sel_block
            while curr.isValid() and curr.blockNumber() <= end_block.blockNumber():
                if curr.isVisible():
                    b_top = self.blockBoundingGeometry(curr).translated(offset).top()
                    layout = curr.layout()
                    if layout:
                        b_pos = curr.position()
                        s_pos = max(0, sel_start - b_pos)
                        e_pos = min(curr.length(), sel_end - b_pos)
                        if s_pos < e_pos:
                            for i in range(layout.lineCount()):
                                line = layout.lineAt(i)
                                l_start = line.textStart()
                                l_end = l_start + line.textLength()
                                if s_pos < l_end and e_pos > l_start:
                                    x1, _ = line.cursorToX(max(s_pos, l_start))
                                    x2, _ = line.cursorToX(min(e_pos, l_end))
                                    sel_rect = QRectF(offset.x() + min(x1, x2), b_top + line.y(), abs(x2 - x1), line.height())
                                    painter.fillRect(sel_rect, QColor(0, 255, 204, 80))
                if curr == end_block:
                    break
                curr = curr.next()
            painter.restore()

        # 4. Rysowanie czystego, ostrego cienia czcionki 3D (pikselowo idealnego, bez rozmycia)
        painter.save()
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                layout = block.layout()
                txt_len = len(block.text())
                if layout and txt_len > 0:
                    sh_formats = []
                    formats = layout.formats()
                    if formats:
                        for f in formats:
                            sf = QTextLayout.FormatRange()
                            sf.start = f.start
                            sf.length = f.length
                            sf.format = QTextCharFormat(f.format)
                            sf.format.setFont(self.font())
                            sf.format.setForeground(QColor(0, 0, 0, 255))
                            sh_formats.append(sf)
                    else:
                        sf = QTextLayout.FormatRange()
                        sf.start = 0
                        sf.length = txt_len
                        sf.format = QTextCharFormat()
                        sf.format.setFont(self.font())
                        sf.format.setForeground(QColor(0, 0, 0, 255))
                        sh_formats.append(sf)
                    layout.draw(painter, QPointF(int(offset.x()) + 1, int(top) + 1), sh_formats)
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
        painter.restore()
        
        # 5. Rysowanie tekstu głównego (krystaliczny kontrast, jasny i czytelny)
        painter.setPen(QColor("#f8fafc"))
        block = self.firstVisibleBlock()
        top = self.blockBoundingGeometry(block).translated(offset).top()
        bottom = top + self.blockBoundingRect(block).height()
        
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                layout = block.layout()
                if layout and len(block.text()) > 0:
                    layout.draw(painter, QPointF(int(offset.x()), int(top)))
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            
        # 6. Neonowy kursor terminala
        if self.hasFocus() and self.cursor_visible and not has_selection:
            c_rect = self.cursorRect(cursor)
            painter.fillRect(c_rect.x(), c_rect.y(), 2, c_rect.height(), QColor(0, 255, 204, 230))
            
        painter.end()


class VeritasStudioPanelWindow(QDialog):
    """
    Osobne, niezależne okno pulpitu (Multi-Monitor Studio)
    zawierające kompletny panel sterujący GFX Lab i Edytor GLSL.
    Wyposażone w regulację przezroczystości (Opacity 20%-100%),
    tryb 'Zawsze na wierzchu' (Always on Top) oraz skalowanie czcionki kodu,
    aby zapewnić najwyższy komfort pisania shaderów na żywo.
    """
    def __init__(self, parent_dialog=None):
        super().__init__(None)
        self.parent_dialog = parent_dialog
        self.setWindowTitle("VERITAS GFX CONTROL STUDIO — MULTI-MONITOR")
        self.resize(520, 870)
        self.setMinimumSize(460, 580)
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint | Qt.WindowStaysOnTopHint)
        self.setStyleSheet("QDialog { background-color: #090e18; color: #f8f8f2; font-family: 'Consolas'; }")
        
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(6, 6, 6, 6)
        self.main_layout.setSpacing(4)
        
        # Pasek kontroli widoczności, przezroczystości i ergonomii okna
        top_bar = QFrame()
        top_bar.setStyleSheet("background-color: #0d121f; border: 1px solid #1e293b; border-radius: 5px;")
        bar_layout = QHBoxLayout(top_bar)
        bar_layout.setContentsMargins(6, 3, 6, 3)
        bar_layout.setSpacing(6)
        
        # 1. Zawsze na wierzchu
        self.chk_ontop = QCheckBox("📌 NA WIERZCHU")
        self.chk_ontop.setFont(create_font("Consolas", 7.5, bold=True))
        self.chk_ontop.setChecked(True)
        self.chk_ontop.setStyleSheet("color: #38bdf8; font-size: 8px; font-weight: bold;")
        self.chk_ontop.toggled.connect(self._toggle_always_on_top)
        bar_layout.addWidget(self.chk_ontop)
        
        # 2. Suwak przezroczystości (Opacity)
        lbl_op = QLabel("👁️ PRZEZROCZYSTOŚĆ:")
        lbl_op.setStyleSheet("color: #a78bfa; font-size: 8px; font-weight: bold;")
        bar_layout.addWidget(lbl_op)
        
        self.slider_opacity = QSlider(Qt.Horizontal)
        self.slider_opacity.setRange(20, 100)
        self.slider_opacity.setValue(94)
        self.slider_opacity.setFixedWidth(85)
        self.slider_opacity.setToolTip("Regulacja przezroczystości okna (20% - 100%) dla podglądu shadera pod kodem")
        self.slider_opacity.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #2d3748;
                height: 4px;
                background: #1a202c;
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: #00ffcc;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 1px solid #00ffcc;
                width: 10px;
                margin-top: -3px;
                margin-bottom: -3px;
                border-radius: 5px;
            }
        """)
        self.lbl_opacity_val = QLabel("94%")
        self.lbl_opacity_val.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold; min-width: 25px;")
        
        def on_opacity_change(v):
            self.setWindowOpacity(v / 100.0)
            self.lbl_opacity_val.setText(f"{v}%")
            
        self.slider_opacity.valueChanged.connect(on_opacity_change)
        bar_layout.addWidget(self.slider_opacity)
        bar_layout.addWidget(self.lbl_opacity_val)
        
        bar_layout.addStretch()
        
        # 3. Skalowanie czcionki edytora (A- / A+)
        lbl_f = QLabel("CZCIONKA:")
        lbl_f.setStyleSheet("color: #64748b; font-size: 8px; font-weight: bold;")
        bar_layout.addWidget(lbl_f)
        
        btn_font_dec = QPushButton("A-")
        btn_font_dec.setFixedSize(20, 18)
        btn_font_dec.setToolTip("Zmniejsz rozmiar czcionki w edytorze kodu")
        btn_font_dec.clicked.connect(self._decrease_font_size)
        btn_font_dec.setStyleSheet("QPushButton { background-color: #1e293b; color: #f8f8f2; border: 1px solid #334155; border-radius: 3px; font-weight: bold; font-size: 8px; } QPushButton:hover { background-color: #334155; }")
        bar_layout.addWidget(btn_font_dec)
        
        self.lbl_font_size = QLabel("8pt")
        self.lbl_font_size.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold; min-width: 20px;")
        self.lbl_font_size.setAlignment(Qt.AlignCenter)
        bar_layout.addWidget(self.lbl_font_size)
        
        btn_font_inc = QPushButton("A+")
        btn_font_inc.setFixedSize(20, 18)
        btn_font_inc.setToolTip("Powiększ rozmiar czcionki w edytorze kodu")
        btn_font_inc.clicked.connect(self._increase_font_size)
        btn_font_inc.setStyleSheet("QPushButton { background-color: #1e293b; color: #f8f8f2; border: 1px solid #334155; border-radius: 3px; font-weight: bold; font-size: 8px; } QPushButton:hover { background-color: #334155; }")
        bar_layout.addWidget(btn_font_inc)
        
        # Przycisk dokowania
        btn_dock = QPushButton("📌 PRZYCZEP")
        btn_dock.setToolTip("Przyczep panel z powrotem do głównego okna laboratorium")
        btn_dock.clicked.connect(self._dock_back)
        btn_dock.setStyleSheet("""
            QPushButton {
                background-color: #101726;
                border: 1px solid #00ffcc;
                border-radius: 3px;
                color: #00ffcc;
                font-size: 8px;
                font-weight: bold;
                padding: 2px 6px;
            }
            QPushButton:hover {
                background-color: #00ffcc;
                color: #000000;
            }
        """)
        bar_layout.addWidget(btn_dock)
        
        self.main_layout.addWidget(top_bar)
        
        # Domyślnie ustawiona przezroczystość
        self.setWindowOpacity(0.94)
        self.current_editor_font_size = 8

    def _toggle_always_on_top(self, checked):
        flags = self.windowFlags()
        if checked:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def _increase_font_size(self):
        if self.current_editor_font_size < 22:
            self.current_editor_font_size += 1
            self._apply_editor_font()

    def _decrease_font_size(self):
        if self.current_editor_font_size > 6:
            self.current_editor_font_size -= 1
            self._apply_editor_font()

    def _apply_editor_font(self):
        self.lbl_font_size.setText(f"{self.current_editor_font_size}pt")
        if self.parent_dialog and hasattr(self.parent_dialog, "code_edit"):
            font = self.parent_dialog.code_edit.font()
            font.setPointSize(self.current_editor_font_size)
            self.parent_dialog.code_edit.setFont(font)
            if hasattr(self.parent_dialog, "lbl_editor_font_size"):
                self.parent_dialog.lbl_editor_font_size.setText(f"{self.current_editor_font_size}pt")

    def _dock_back(self):
        if self.parent_dialog and hasattr(self.parent_dialog, "dock_panel_back"):
            self.parent_dialog.dock_panel_back()

    def closeEvent(self, event):
        if self.parent_dialog and hasattr(self.parent_dialog, "dock_panel_back") and getattr(self.parent_dialog, "is_panel_detached", False):
            self.parent_dialog.dock_panel_back()
        event.accept()

class AnalogKnob(QDial):
    """
    Hardware-style 3D rotary knob for GFX Lab racks.
    Renders metallic 3D cap, angular scale ticks, neon value arc & pointer,
    and supports vertical drag (up/down), mouse wheel, and double-click reset to 0.
    """
    def __init__(self, label="", min_val=0, max_val=100, decimals=0, unit="", parent=None):
        super().__init__(parent)
        self.label = label
        self.decimals = decimals
        self.unit = unit
        self.setRange(min_val, max_val)
        self.setTracking(True)
        self.setFixedSize(44, 52)
        self.setCursor(Qt.SplitVCursor)
        self._is_dragging = False
        self._drag_start_y = 0
        self._drag_start_val = 0
        
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._is_dragging = True
            self._drag_start_y = event.pos().y()
            self._drag_start_val = self.value()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if getattr(self, "_is_dragging", False) and (event.buttons() & Qt.LeftButton):
            delta_y = self._drag_start_y - event.pos().y()
            rng = max(1, self.maximum() - self.minimum())
            step = max(1, int(rng / 100.0))
            new_val = self._drag_start_val + delta_y * step
            new_val = max(self.minimum(), min(self.maximum(), new_val))
            self.setValue(new_val)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if getattr(self, "_is_dragging", False):
            self._is_dragging = False
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        delta = 1 if event.angleDelta().y() > 0 else -1
        rng = max(1, self.maximum() - self.minimum())
        step = max(1, int(rng / 50.0))
        new_val = max(self.minimum(), min(self.maximum(), self.value() + delta * step))
        self.setValue(new_val)
        event.accept()
        
    def mouseDoubleClickEvent(self, event):
        if self.minimum() <= 0 <= self.maximum():
            self.setValue(0)
        else:
            self.setValue(self.minimum())
        event.accept()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.TextAntialiasing)
            
            w = self.width()
            h = self.height()
            
            dial_size = min(w, h - 18)
            cx = w / 2.0
            cy = dial_size / 2.0 + 8.5
            r = dial_size / 2.0 - 3.5
            
            # 1. Base dark background ring
            painter.setPen(QPen(QColor(22, 24, 34), 2.0, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), -225 * 16, -270 * 16)
            
            # 2. Value Arc (neon trail)
            val = self.value()
            min_v = self.minimum()
            max_v = self.maximum()
            is_bipolar = (min_v < 0 and max_v > 0)
            
            accent_color = QColor(0, 255, 204)
            p = self.parent()
            while p and not hasattr(p, "current_theme_color"):
                p = p.parent()
            if p and hasattr(p, "current_theme_color"):
                accent_color = p.current_theme_color
                
            if is_bipolar:
                center_angle = 90.0
                half_range = (max_v - min_v) / 2.0
                ratio = val / half_range if half_range > 0 else 0.0
                span_angle = ratio * 135.0
                
                arc_color = accent_color if val >= 0 else QColor(255, 0, 127)
                painter.setPen(QPen(arc_color, 2.2, Qt.SolidLine, Qt.RoundCap))
                painter.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), int(center_angle * 16), int(-span_angle * 16))
                angle_deg = center_angle - span_angle
            else:
                ratio = (val - min_v) / (max_v - min_v) if max_v > min_v else 0.0
                span_angle = ratio * 270.0
                
                painter.setPen(QPen(accent_color, 2.2, Qt.SolidLine, Qt.RoundCap))
                painter.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), -225 * 16, int(-span_angle * 16))
                angle_deg = 225.0 - span_angle
                
            # 3. Angle Scale Ticks (Podziałka kątowa)
            scale_r = r + 1.8
            for tick_deg in (-135, -90, -45, 0, 45, 90, 135):
                rad = math.radians(90 - tick_deg)
                tx = cx + scale_r * math.cos(rad)
                ty = cy - scale_r * math.sin(rad)
                
                tick_active = False
                if is_bipolar:
                    if val > 0 and 0 <= tick_deg <= (val / max_v * 135.0):
                        tick_active = True
                    elif val < 0 and (val / abs(min_v) * 135.0) <= tick_deg <= 0:
                        tick_active = True
                else:
                    if tick_deg <= (ratio * 270.0 - 135.0):
                        tick_active = True
                        
                t_color = accent_color if tick_active else QColor(50, 54, 68, 160)
                painter.setPen(QPen(t_color, 1.0))
                painter.drawPoint(QPointF(tx, ty))
                
            # 4. Knob Body (Metallic cylinder with 3D gradient)
            knob_r = r - 2.5
            grad = QRadialGradient(cx - knob_r/3.0, cy - knob_r/3.0, knob_r)
            grad.setColorAt(0, QColor(85, 90, 105))
            grad.setColorAt(0.5, QColor(42, 45, 54))
            grad.setColorAt(1.0, QColor(18, 20, 26))
            
            painter.setPen(QPen(QColor(10, 12, 16), 0.8))
            painter.setBrush(QBrush(grad))
            painter.drawEllipse(QRectF(cx - knob_r, cy - knob_r, knob_r * 2, knob_r * 2))
            
            # Specular rim
            painter.setPen(QPen(QColor(255, 255, 255, 35), 0.8))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QRectF(cx - knob_r + 0.6, cy - knob_r + 0.6, (knob_r - 0.6) * 2, (knob_r - 0.6) * 2))
            
            # 5. Marker Pointer Line
            angle_rad = math.radians(angle_deg)
            nx1 = cx + (knob_r - 4.5) * math.cos(angle_rad)
            ny1 = cy - (knob_r - 4.5) * math.sin(angle_rad)
            nx2 = cx + (knob_r - 0.8) * math.cos(angle_rad)
            ny2 = cy - (knob_r - 0.8) * math.sin(angle_rad)
            
            pointer_col = accent_color if (val != 0) else QColor(160, 170, 190)
            painter.setPen(QPen(pointer_col, 1.8, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(nx1, ny1), QPointF(nx2, ny2))
            
            # 6. Label (Top)
            painter.setPen(QColor(170, 178, 195))
            painter.setFont(create_font("Consolas", 4.8, bold=True))
            painter.drawText(QRectF(0, 0, w, 8.5), Qt.AlignCenter, self.label.upper())
            
            # 7. Digital Value (Bottom)
            real_val = val
            if self.decimals > 0:
                real_val = val / (10 ** self.decimals)
            val_str = f"{real_val:.{self.decimals}f}{self.unit}"
            
            val_text_col = accent_color if val != 0 else QColor(100, 110, 130)
            painter.setPen(val_text_col)
            painter.setFont(create_font("Consolas", 5.5, bold=True))
            painter.drawText(QRectF(0, h - 9.5, w, 9), Qt.AlignCenter, val_str)
        finally:
            if painter.isActive():
                painter.end()


class RotatedHeaderView(QHeaderView):
    """
    Nagłówek kolumn matrycy z wyprostowanym pionowym tekstem (-90°),
    wycentrowany w każdej sekcji kolumny, aby pełne nazwy źródeł
    mieściły się w całości w wąskich kolumnach bez żadnego obcinania.
    """
    def __init__(self, orientation=Qt.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.setSectionResizeMode(QHeaderView.Fixed)
        self.setFixedHeight(60)

    def sizeHint(self):
        s = super().sizeHint()
        s.setHeight(60)
        return s

    def paintSection(self, painter, rect, logicalIndex):
        if not rect.isValid():
            return
            
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        # 1. 3D Metal Header background with gradient & bevel
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0.0, QColor(32, 35, 48))
        grad.setColorAt(0.65, QColor(18, 20, 28))
        grad.setColorAt(1.0, QColor(10, 12, 17))
        painter.fillRect(rect, grad)
        
        # Top highlight & bottom/right shadow
        painter.setPen(QColor(65, 70, 95, 170))
        painter.drawLine(rect.topLeft(), rect.topRight())
        painter.drawLine(rect.topLeft(), rect.bottomLeft())
        painter.setPen(QColor(4, 5, 8, 240))
        painter.drawLine(rect.topRight(), rect.bottomRight())
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        
        # 2. Straight vertical text (-90 deg, bottom to top, centered)
        text = self.model().headerData(logicalIndex, self.orientation(), Qt.DisplayRole) if self.model() else ""
        if text:
            painter.setFont(create_font("Consolas", 6.2, bold=True))
            
            # Position at bottom-center of column header
            x0 = rect.left() + rect.width() / 2.0 + 3.0
            y0 = rect.bottom() - 5.0
            painter.translate(x0, y0)
            painter.rotate(-90)
            
            # Text shadow for 3D depth
            painter.setPen(QColor(0, 0, 0, 220))
            painter.drawText(1, 1, str(text))
            
            # Glowing cyan text
            painter.setPen(QColor(0, 255, 204))
            painter.drawText(0, 0, str(text))
            
        painter.restore()


class ModulationCellDelegate(QStyledItemDelegate):
    """
    Renderuje w każdej komórce fotorealistyczny, miniaturowy knob 3D z podziałką,
    cieniem i neonowym wskaźnikiem wartości oraz poświatą przy zmianie.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        
    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        rect = option.rect
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        
        # Get cell value (e.g. "0%", "25%", "-10%")
        text = index.data(Qt.DisplayRole) or "0%"
        try:
            val = int(str(text).replace("%", ""))
        except ValueError:
            val = 0
            
        is_selected = bool(option.state & QStyle.State_Selected)
        is_hover = bool(option.state & QStyle.State_MouseOver)
        
        # 1. 3D Beveled Cell Well (Gniazdo matrycy)
        base_color = QColor(14, 15, 20)
        painter.fillRect(rect, base_color)
        
        # Dynamic glow based on value intensity (|val|: 0..100)
        if abs(val) > 0:
            glow_intensity = min(255, int(35 + abs(val) * 1.9))
            if val > 0:
                glow_color = QColor(0, 255, 204, int(glow_intensity * 0.35))
            else:
                glow_color = QColor(255, 0, 127, int(glow_intensity * 0.35))
            painter.fillRect(rect, glow_color)
        elif is_hover:
            painter.fillRect(rect, QColor(0, 255, 204, 25))
        elif is_selected:
            painter.fillRect(rect, QColor(0, 255, 204, 45))
            
        # 3D Inset Shadow (wgłębienie gniazda)
        painter.setPen(QColor(6, 7, 10, 240))
        painter.drawLine(x, y, x + w - 1, y)
        painter.drawLine(x, y, x, y + h - 1)
        
        painter.setPen(QColor(35, 38, 50, 140))
        painter.drawLine(x + w - 1, y, x + w - 1, y + h - 1)
        painter.drawLine(x, y + h - 1, x + w - 1, y + h - 1)
        
        if is_selected:
            painter.setPen(QPen(QColor(0, 255, 204, 220), 1.2))
            painter.drawRect(QRect(x, y, w - 1, h - 1))
            
        # 2. 3D Micro-Knob
        cx = x + w / 2.0
        cy = y + (h / 2.0) - 2.8
        knob_r = min(w / 2.0 - 5.0, 5.8)
        if knob_r < 3.5:
            knob_r = 3.5
            
        # A. 3D Drop Shadow pod knobem
        shadow_rect = QRectF(cx - knob_r + 0.8, cy - knob_r + 1.2, knob_r * 2 + 0.5, knob_r * 2 + 0.5)
        shadow_grad = QRadialGradient(cx + 0.5, cy + 1.2, knob_r + 1.5)
        shadow_grad.setColorAt(0.0, QColor(0, 0, 0, 200))
        shadow_grad.setColorAt(0.7, QColor(0, 0, 0, 100))
        shadow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(shadow_grad)
        painter.drawEllipse(shadow_rect)
        
        # B. Ticks / Scale (Podziałka kątowa)
        scale_r = knob_r + 2.2
        for tick_deg in (-135, -90, -45, 0, 45, 90, 135):
            rad = math.radians(90 - tick_deg)
            tx = cx + scale_r * math.cos(rad)
            ty = cy - scale_r * math.sin(rad)
            
            tick_active = False
            if val > 0 and 0 <= tick_deg <= (val / 100.0 * 135.0):
                tick_active = True
            elif val < 0 and (val / 100.0 * 135.0) <= tick_deg <= 0:
                tick_active = True
                
            if tick_active:
                t_color = QColor(0, 255, 204, 240) if val > 0 else QColor(255, 0, 127, 240)
            elif tick_deg == 0:
                t_color = QColor(140, 150, 175, 180)
            else:
                t_color = QColor(50, 54, 68, 140)
                
            painter.setPen(QPen(t_color, 1.0))
            painter.drawPoint(QPointF(tx, ty))
            
        # C. Active Arc (Neonowy łuk wartości)
        if val != 0:
            arc_r = knob_r + 1.0
            arc_rect = QRectF(cx - arc_r, cy - arc_r, arc_r * 2, arc_r * 2)
            start_qt = 90 * 16
            span_qt = int(-(val / 100.0) * 135.0 * 16)
            arc_color = QColor(0, 255, 204, 220) if val > 0 else QColor(255, 0, 127, 220)
            painter.setPen(QPen(arc_color, 1.3, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(arc_rect, start_qt, span_qt)
            
        # D. Metallic Knob Cap (Cylinder 3D)
        knob_rect = QRectF(cx - knob_r, cy - knob_r, knob_r * 2, knob_r * 2)
        k_grad = QRadialGradient(cx - knob_r * 0.35, cy - knob_r * 0.35, knob_r * 1.3)
        if abs(val) > 0:
            k_grad.setColorAt(0.0, QColor(80, 90, 112))
            k_grad.setColorAt(0.5, QColor(42, 46, 58))
            k_grad.setColorAt(1.0, QColor(18, 20, 28))
        else:
            k_grad.setColorAt(0.0, QColor(48, 52, 65))
            k_grad.setColorAt(0.6, QColor(26, 28, 36))
            k_grad.setColorAt(1.0, QColor(14, 15, 20))
            
        painter.setPen(QPen(QColor(8, 9, 14), 0.7))
        painter.setBrush(QBrush(k_grad))
        painter.drawEllipse(knob_rect)
        
        # Specular rim
        painter.setPen(QPen(QColor(255, 255, 255, 45), 0.6))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QRectF(cx - knob_r + 0.5, cy - knob_r + 0.5, (knob_r - 0.5) * 2, (knob_r - 0.5) * 2))
        
        # E. Pointer Marker (Wskaźnik obrotu)
        angle_deg = 90.0 - (val / 100.0) * 135.0
        angle_rad = math.radians(angle_deg)
        px1 = cx + (knob_r * 0.2) * math.cos(angle_rad)
        py1 = cy - (knob_r * 0.2) * math.sin(angle_rad)
        px2 = cx + (knob_r * 0.88) * math.cos(angle_rad)
        py2 = cy - (knob_r * 0.88) * math.sin(angle_rad)
        
        pointer_color = QColor(0, 255, 204) if val > 0 else (QColor(255, 0, 127) if val < 0 else QColor(160, 170, 190))
        painter.setPen(QPen(pointer_color, 1.2, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(px1, py1), QPointF(px2, py2))
        
        # 3. Miniaturowa liczba (Value String at bottom)
        painter.setFont(create_font("Consolas", 5.2, bold=True))
        num_rect = QRectF(x, y + h - 7.5, w, 7.5)
        if val > 0:
            painter.setPen(QColor(0, 255, 204))
            num_str = f"{val}"
        elif val < 0:
            painter.setPen(QColor(255, 0, 127))
            num_str = f"{val}"
        else:
            painter.setPen(QColor(70, 75, 90))
            num_str = "0"
            
        painter.drawText(num_rect, Qt.AlignCenter, num_str)
        
        painter.restore()


class ModulationTableWidget(QTableWidget):
    def __init__(self, rows, cols, parent=None):
        super().__init__(rows, cols, parent)
        self.drag_start_y = 0
        self.drag_start_value = 0
        self.drag_row = -1
        self.drag_col = -1
        self.is_dragging = False
        self.setMouseTracking(True)
        self.setItemDelegate(ModulationCellDelegate(self))
        self.setHorizontalHeader(RotatedHeaderView(Qt.Horizontal, self))
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        self.setSelectionMode(QTableWidget.SingleSelection)
        self.setCursor(Qt.PointingHandCursor)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
    def mousePressEvent(self, event):
        pos = event.pos()
        row = self.rowAt(pos.y())
        col = self.columnAt(pos.x())
        if row >= 0 and col >= 0:
            self.is_dragging = True
            self.drag_row = row
            self.drag_col = col
            self.drag_start_y = pos.y()
            
            # Select cell and trigger currentCellChanged
            self.setCurrentCell(row, col)
            
            item = self.item(row, col)
            if item:
                try:
                    self.drag_start_value = int(item.text().replace("%", ""))
                except ValueError:
                    self.drag_start_value = 0
            else:
                self.drag_start_value = 0
            event.accept()
        else:
            super().mousePressEvent(event)
            
    def mouseMoveEvent(self, event):
        if self.is_dragging and self.drag_row >= 0 and self.drag_col >= 0:
            delta_y = self.drag_start_y - event.pos().y()
            
            # 1 pixel = 1% depth change
            new_val = self.drag_start_value + delta_y
            new_val = max(-100, min(100, new_val))
            
            item = self.item(self.drag_row, self.drag_col)
            if item:
                item.setText(f"{new_val}%")
            
            self.viewport().update()
            
            # Update analog knob in top dialog
            parent_dialog = self.window()
            if parent_dialog and hasattr(parent_dialog, "matrix_depth_knob"):
                parent_dialog.matrix_depth_knob.blockSignals(True)
                parent_dialog.matrix_depth_knob.setValue(new_val)
                parent_dialog.matrix_depth_knob.blockSignals(False)
                
            # Update label displaying connection
            if parent_dialog and hasattr(parent_dialog, "lbl_selected_conn") and hasattr(parent_dialog, "sources_list") and hasattr(parent_dialog, "destinations_list"):
                dst = parent_dialog.destinations_list[self.drag_row]
                src = parent_dialog.sources_list[self.drag_col]
                parent_dialog.lbl_selected_conn.setText(f"{src} ➔ {dst}")
                
            if parent_dialog and hasattr(parent_dialog, "gl_widget") and parent_dialog.gl_widget:
                parent_dialog.gl_widget.update()
                
            event.accept()
        else:
            super().mouseMoveEvent(event)
            
    def mouseReleaseEvent(self, event):
        if self.is_dragging:
            self.is_dragging = False
            self.drag_row = -1
            self.drag_col = -1
            self.viewport().update()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        # Podwójne kliknięcie na miniaturowym knobie resetuje wartość do 0%
        pos = event.pos()
        row = self.rowAt(pos.y())
        col = self.columnAt(pos.x())
        if row >= 0 and col >= 0:
            item = self.item(row, col)
            if item:
                item.setText("0%")
            self.setCurrentCell(row, col)
            self.viewport().update()
            
            # Update analog knob in top dialog
            parent_dialog = self.window()
            if parent_dialog and hasattr(parent_dialog, "matrix_depth_knob"):
                parent_dialog.matrix_depth_knob.blockSignals(True)
                parent_dialog.matrix_depth_knob.setValue(0)
                parent_dialog.matrix_depth_knob.blockSignals(False)
                
            # Update label displaying connection
            if parent_dialog and hasattr(parent_dialog, "lbl_selected_conn") and hasattr(parent_dialog, "sources_list") and hasattr(parent_dialog, "destinations_list"):
                dst = parent_dialog.destinations_list[row]
                src = parent_dialog.sources_list[col]
                parent_dialog.lbl_selected_conn.setText(f"{src} ➔ {dst}")
                
            if parent_dialog and hasattr(parent_dialog, "gl_widget") and parent_dialog.gl_widget:
                parent_dialog.gl_widget.update()
                
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event):
        pos = event.pos()
        row = self.rowAt(pos.y())
        col = self.columnAt(pos.x())
        if row >= 0 and col >= 0:
            delta = 2 if event.angleDelta().y() > 0 else -2
            item = self.item(row, col)
            if item:
                try:
                    cur_val = int(item.text().replace("%", ""))
                except ValueError:
                    cur_val = 0
                new_val = max(-100, min(100, cur_val + delta))
                item.setText(f"{new_val}%")
                self.setCurrentCell(row, col)
                self.viewport().update()
                
                # Update bottom controls
                parent_dialog = self.window()
                if parent_dialog and hasattr(parent_dialog, "matrix_depth_knob"):
                    parent_dialog.matrix_depth_knob.blockSignals(True)
                    parent_dialog.matrix_depth_knob.setValue(new_val)
                    parent_dialog.matrix_depth_knob.blockSignals(False)
                if parent_dialog and hasattr(parent_dialog, "lbl_selected_conn") and hasattr(parent_dialog, "sources_list") and hasattr(parent_dialog, "destinations_list"):
                    dst = parent_dialog.destinations_list[row]
                    src = parent_dialog.sources_list[col]
                    parent_dialog.lbl_selected_conn.setText(f"{src} ➔ {dst}")
                if parent_dialog and hasattr(parent_dialog, "gl_widget") and parent_dialog.gl_widget:
                    parent_dialog.gl_widget.update()
            event.accept()
        else:
            super().wheelEvent(event)


class SavePresetMetadataDialog(QDialog):
    """Okno dialogowe wprowadzania metadanych, wyboru tożsamości kuratora i modelu licencji (Open Remix vs Locked Sovereign)."""
    def __init__(self, parent=None, default_name="", default_category="Własne / Społeczność", original_parent_id=None, original_author=None):
        parent_widget = parent if isinstance(parent, QWidget) else None
        super().__init__(parent_widget)
        self.setWindowTitle("🔐 ZAPISZ PRESET SPOŁECZNOŚCIOWY (TOŻSAMOŚĆ VERITAS)")
        self.setFixedWidth(540)
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.original_parent_id = original_parent_id
        self.original_author = original_author
        self.identities = []
        self.selected_identity = None
        
        self.load_available_identities()
        self.setup_ui(default_name, default_category)
        self.apply_styles()
        self.update_identity_preview()

    def load_available_identities(self):
        try:
            from identity_engine import VeritasIdentityManager
            self.identities = VeritasIdentityManager.load_all_identities()
        except Exception as e:
            logging.warning(f"Nie udało się załadować tożsamości do dialogu zapisu: {e}")
            self.identities = []

    def setup_ui(self, default_name, default_category):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)
        
        # Header / Fork Banner
        if self.original_parent_id:
            banner = QFrame()
            banner.setObjectName("forkBanner")
            b_lay = QHBoxLayout(banner)
            b_lay.setContentsMargins(10, 8, 10, 8)
            lbl_fork = QLabel(f"🍴 <b>REMIX / FORK PIERWOWZORU</b><br><span style='color:#a0aec0; font-size:10px;'>Oryginał: {self.original_parent_id} (Autor: {self.original_author or 'Nieznany'})</span>")
            b_lay.addWidget(lbl_fork)
            layout.addWidget(banner)
            
        layout.addWidget(QLabel("NAZWA PRESETU:"))
        self.txt_name = QLineEdit(default_name or "Mój Nowy Shader 3D")
        layout.addWidget(self.txt_name)
        
        # Creator Identity Selection
        layout.addWidget(QLabel("TOŻSAMOŚĆ TWÓRCY / KURATORA (VERITAS IDENTITY):"))
        self.combo_identity = QComboBox()
        if self.identities:
            for ident in self.identities:
                pk_short = ident.taproot.xonly_pubkey_bytes.hex()[:10] if hasattr(ident, "taproot") else "key"
                self.combo_identity.addItem(f"👑 {ident.identity_name} ({pk_short}...)", ident)
        self.combo_identity.addItem("✍️ Własny alias autora (Anonimowy / Społeczność)", None)
        self.combo_identity.currentIndexChanged.connect(self.on_identity_combo_changed)
        layout.addWidget(self.combo_identity)
        
        self.txt_custom_alias = QLineEdit()
        self.txt_custom_alias.setPlaceholderText("Wpisz swój nick / alias...")
        self.txt_custom_alias.setText("SovereignCreator")
        self.txt_custom_alias.setVisible(self.combo_identity.currentData() is None)
        self.txt_custom_alias.textChanged.connect(self.update_identity_preview)
        layout.addWidget(self.txt_custom_alias)
        
        # Identity Visual Card Preview
        self.card_preview = QFrame()
        self.card_preview.setObjectName("creatorCardMini")
        c_lay = QHBoxLayout(self.card_preview)
        c_lay.setContentsMargins(10, 6, 10, 6)
        self.lbl_glyph_preview = QLabel("🔱 00000000")
        self.lbl_glyph_preview.setStyleSheet("font-size: 13px; font-weight: bold; color: #00ffcc;")
        self.lbl_pubkey_preview = QLabel("Pubkey: Brak podpisu")
        self.lbl_pubkey_preview.setStyleSheet("font-size: 10px; color: #a0aec0;")
        c_lay.addWidget(self.lbl_glyph_preview)
        c_lay.addStretch()
        c_lay.addWidget(self.lbl_pubkey_preview)
        layout.addWidget(self.card_preview)
        
        # Licensing Model Selector (Open Remix vs Locked Signed)
        layout.addWidget(QLabel("MODEL LICENCJI I OCHRONY INTEGRALNOŚCI:"))
        self.grp_license = QButtonGroup(self)
        
        self.radio_open = QRadioButton("🔓 OPEN_REMIX (Otwarty do swobodnej edycji i remiksowania przez innych)")
        self.radio_open.setChecked(True)
        self.radio_open.toggled.connect(self.update_identity_preview)
        self.grp_license.addButton(self.radio_open)
        layout.addWidget(self.radio_open)
        
        self.radio_locked = QRadioButton("🔒 LOCKED_SIGNED (Chroniony suwerenny — zablokowany i podpisany Schnorrem)")
        self.grp_license.addButton(self.radio_locked)
        self.radio_locked.toggled.connect(self.update_identity_preview)
        layout.addWidget(self.radio_locked)
        
        layout.addWidget(QLabel("KATEGORIA:"))
        self.combo_category = QComboBox()
        self.combo_category.addItems([
            "Własne / Społeczność",
            "I. Cyberpunk, Neon & Synthwave",
            "II. Audio VJ, Superscope & Resonanse",
            "III. Hipnotyczna Synchronizacja Mózgu & Telepatia",
            "IV. Demoscene 3D Fraktale & Załamania Kwantowe",
            "Audio Reactive",
            "Bitcoin Telemetry"
        ])
        if default_category in [self.combo_category.itemText(i) for i in range(self.combo_category.count())]:
            self.combo_category.setCurrentText(default_category)
        layout.addWidget(self.combo_category)
        
        layout.addWidget(QLabel("TAGI (oddzielone przecinkami):"))
        self.txt_tags = QLineEdit("custom, 3d, responsive, demoscene")
        layout.addWidget(self.txt_tags)
        
        layout.addWidget(QLabel("OPIS PRESETU:"))
        self.txt_desc = QTextEdit()
        self.txt_desc.setPlaceholderText("Krótki opis efektu wizualnego, inspiracji matematycznych i reaktywności...")
        self.txt_desc.setMaximumHeight(65)
        layout.addWidget(self.txt_desc)
        
        # Buttons
        btn_box = QHBoxLayout()
        self.btn_cancel = QPushButton("❌ ANULUJ")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save = QPushButton("💾 ZAPISZ I PODPISZ PRESET")
        self.btn_save.setObjectName("btnSave")
        self.btn_save.clicked.connect(self.accept)
        
        btn_box.addWidget(self.btn_cancel)
        btn_box.addWidget(self.btn_save)
        layout.addLayout(btn_box)

    def on_identity_combo_changed(self):
        ident = self.combo_identity.currentData()
        self.selected_identity = ident
        self.txt_custom_alias.setVisible(ident is None)
        self.update_identity_preview()

    def update_identity_preview(self):
        ident = self.combo_identity.currentData()
        from shader_presets import generate_creator_glyph
        if ident:
            alias = ident.identity_name
            pk = ident.taproot.xonly_pubkey_bytes.hex() if hasattr(ident, "taproot") else ""
        else:
            alias = self.txt_custom_alias.text().strip() or "Anonymouse"
            pk = ""
            
        glyph = generate_creator_glyph(alias, pk)
        self.lbl_glyph_preview.setText(f"{glyph} ({alias})")
        
        if self.radio_locked.isChecked():
            if pk:
                self.lbl_pubkey_preview.setText(f"🔒 Schnorr: {pk[:10]}...{pk[-6:]}")
                self.lbl_pubkey_preview.setStyleSheet("color: #39ff14; font-size: 10px; font-weight: bold;")
            else:
                self.lbl_pubkey_preview.setText("⚠️ Wybierz tożsamość z kluczem, aby podpisać")
                self.lbl_pubkey_preview.setStyleSheet("color: #fbbf24; font-size: 10px;")
        else:
            self.lbl_pubkey_preview.setText("🔓 Otwarty remix (Brak podpisu)")
            self.lbl_pubkey_preview.setStyleSheet("color: #00ffd4; font-size: 10px;")

    def apply_styles(self):
        palette = get_theme_palette(self.parent())
        primary = palette["primary"]
        secondary = palette["secondary"]
        bg_dark = palette["bg_dark"]
        bg_panel = palette["bg_panel"]
        bg_sub = palette["bg_sub"]
        border = palette["border"]
        text = palette["text"]
        text_dim = palette["text_dim"]

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg_dark};
                color: {text};
                font-family: 'Consolas', sans-serif;
            }}
            QLabel {{
                color: {primary};
                font-weight: bold;
                font-size: 10px;
            }}
            QLineEdit, QTextEdit, QComboBox {{
                background-color: {bg_sub};
                border: 1px solid {border};
                border-radius: 4px;
                color: #ffffff;
                padding: 6px;
                font-size: 11px;
            }}
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{
                border-color: {primary};
            }}
            QFrame#forkBanner {{
                background-color: {bg_panel};
                border: 1px solid {secondary};
                border-radius: 6px;
            }}
            QFrame#creatorCardMini {{
                background-color: {bg_panel};
                border: 1px solid {border};
                border-radius: 4px;
            }}
            QRadioButton {{
                color: {text};
                font-size: 11px;
                spacing: 8px;
            }}
            QRadioButton::indicator:checked {{
                background-color: {primary};
                border: 2px solid #ffffff;
                border-radius: 6px;
            }}
            QPushButton {{
                background-color: {bg_panel};
                border: 1px solid {border};
                border-radius: 4px;
                color: {text};
                font-weight: bold;
                padding: 8px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {bg_sub};
                border-color: {primary};
                color: {primary};
            }}
            QPushButton#btnSave {{
                background-color: {primary};
                color: #000000;
                border: 1px solid {primary};
            }}
            QPushButton#btnSave:hover {{
                background-color: {secondary};
                border-color: {secondary};
                color: #ffffff;
            }}
        """)

    def get_data(self):
        ident = self.combo_identity.currentData()
        if ident:
            alias = ident.identity_name
        else:
            alias = self.txt_custom_alias.text().strip() or "Społeczność"
            
        license_mode = "LOCKED_SIGNED" if self.radio_locked.isChecked() else "OPEN_REMIX"
        
        return {
            "name": self.txt_name.text().strip(),
            "author": alias,
            "category": self.combo_category.currentText(),
            "tags": self.txt_tags.text().strip(),
            "description": self.txt_desc.toPlainText().strip(),
            "license_mode": license_mode,
            "identity": ident,
            "original_parent_id": self.original_parent_id
        }


class PresetImportInspectionDialog(QDialog):
    """Eleganckie okno weryfikacji kryptograficznej i podglądu karty twórcy przed importem presetu."""
    def __init__(self, parent, inspection_data):
        super().__init__(parent)
        self.inspection = inspection_data
        self.setWindowTitle("🔍 WERYFIKACJA IMPORTU PRESETU")
        self.setFixedWidth(560)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # Title
        lbl_head = QLabel("🛡️ KARTA SUWERENNEGO PRESETU SPOŁECZNOŚCI")
        lbl_head.setStyleSheet("color: #00ffcc; font-size: 14px; font-weight: bold;")
        layout.addWidget(lbl_head)

        # Creator Card Frame
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        c_lay = QVBoxLayout(card)
        c_lay.setSpacing(6)

        # Author & Glyph
        glyph = self.inspection.get("author_glyph", "🔱 00000000")
        alias = self.inspection.get("author_alias", "Anonim")
        name = self.inspection.get("name", "Preset")
        lbl_author = QLabel(f"<span style='font-size: 16px; color:#00ffcc;'>{glyph}</span> <b style='font-size: 14px; color:#ffffff;'>{alias}</b>")
        c_lay.addWidget(lbl_author)

        lbl_pname = QLabel(f"<b>Preset:</b> <span style='color:#38bdf8; font-size:13px;'>{name}</span>")
        c_lay.addWidget(lbl_pname)

        # Integrity status badge
        int_status = self.inspection.get("integrity_status", "OPEN_UNSIGNED")
        int_details = self.inspection.get("integrity_details", "")
        
        status_frame = QFrame()
        s_lay = QHBoxLayout(status_frame)
        s_lay.setContentsMargins(8, 6, 8, 6)
        
        if int_status == "SIGNED_VALID":
            status_frame.setStyleSheet("background-color: #064e3b; border: 1px solid #10b981; border-radius: 4px;")
            lbl_st = QLabel(f"🔒 <b>PODPIS SCHNORRA ZWERYFIKOWANY</b><br><span style='font-size:9px;'>{int_details}</span>")
            lbl_st.setStyleSheet("color: #34d399;")
        elif int_status == "SIGNED_INVALID":
            status_frame.setStyleSheet("background-color: #7f1d1d; border: 1px solid #ef4444; border-radius: 4px;")
            lbl_st = QLabel(f"⚠️ <b>NARUSZONA INTEGRALNOŚĆ!</b><br><span style='font-size:9px;'>{int_details}</span>")
            lbl_st.setStyleSheet("color: #f87171;")
        else:
            status_frame.setStyleSheet("background-color: #1e1b4b; border: 1px solid #6366f1; border-radius: 4px;")
            lbl_st = QLabel(f"🔓 <b>OTWARTY PRESET SPOŁECZNOŚCI</b><br><span style='font-size:9px;'>{int_details}</span>")
            lbl_st.setStyleSheet("color: #a5b4fc;")
            
        s_lay.addWidget(lbl_st)
        c_lay.addWidget(status_frame)

        # Pubkey & License
        pk = self.inspection.get("author_pubkey", "")
        lic = self.inspection.get("license_mode", "OPEN_REMIX")
        pk_display = f"{pk[:14]}...{pk[-8:]}" if pk else "Brak klucza publicznego"
        
        lbl_details = QLabel(
            f"• <b>Klucz twórcy:</b> <code style='color:#cbd5e1;'>{pk_display}</code><br>"
            f"• <b>Tryb licencji:</b> <span style='color:#00ffcc;'>{lic}</span><br>"
            f"• <b>Kategoria:</b> {self.inspection.get('category', 'Społeczność')}<br>"
            f"• <b>Tagi:</b> {', '.join(self.inspection.get('tags', []))}<br>"
            f"• <b>Opis:</b> <i>{self.inspection.get('description', 'Brak opisu.')}</i>"
        )
        lbl_details.setWordWrap(True)
        lbl_details.setStyleSheet("font-size: 11px; color: #94a3b8;")
        c_lay.addWidget(lbl_details)

        layout.addWidget(card)

        # Buttons
        btn_box = QHBoxLayout()
        self.btn_cancel = QPushButton("❌ ODRZUĆ")
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_confirm = QPushButton("📥 ZATWIERDŹ IMPORT DO BAZY")
        self.btn_confirm.setStyleSheet("background-color: #00ffcc; color: #000000; font-weight: bold; padding: 8px;")
        self.btn_confirm.clicked.connect(self.accept)

        btn_box.addWidget(self.btn_cancel)
        btn_box.addWidget(self.btn_confirm)
        layout.addLayout(btn_box)


class VeritasPresetManagerDialog(QDialog):
    """Kompleksowe okno dialogowe Suwerennego Hubu Społecznościowego Presetów Shaderów GFX."""
    def __init__(self, parent_window=None, shader_lab_dialog=None):
        parent_widget = shader_lab_dialog if isinstance(shader_lab_dialog, QWidget) else (parent_window if isinstance(parent_window, QWidget) else None)
        super().__init__(parent_widget)
        self.parent_window = parent_window
        self.shader_lab = shader_lab_dialog
        self.setWindowTitle("🔱 VERITAS SOVEREIGN COMMUNITY PRESET HUB")
        self.resize(1020, 680)
        self.setMinimumSize(880, 580)
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)
        self.setModal(False)
        self.setWindowModality(Qt.NonModal)
        
        self.presets_data = {}
        self.selected_preset_key = None
        
        self.setup_ui()
        self.apply_cyberpunk_styles()
        self.reload_presets_list()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)
        
        # Pasek nagłówka
        header_layout = QHBoxLayout()
        lbl_title = QLabel("🔮 VERITAS COMMUNITY PRESET HUB (BIP-340 / SCHNORR IDENTITY)")
        lbl_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #00ffcc;")
        header_layout.addWidget(lbl_title)
        
        self.lbl_stats = QLabel("📦 Ładowanie...")
        self.lbl_stats.setStyleSheet("font-size: 10px; color: #94a3b8;")
        header_layout.addWidget(self.lbl_stats)
        
        header_layout.addStretch()
        
        self.btn_refresh = QPushButton("🔄 ODŚWIEŻ")
        self.btn_refresh.clicked.connect(self.reload_presets_list)
        header_layout.addWidget(self.btn_refresh)
        
        main_layout.addLayout(header_layout)
        
        # Pasek filtrów i wyszukiwania
        filter_layout = QHBoxLayout()
        
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Szukaj wg nazwy, autora, glifu, klucza pubkey lub tagów...")
        self.txt_search.textChanged.connect(self.filter_presets)
        filter_layout.addWidget(self.txt_search, stretch=3)
        
        self.combo_category_filter = QComboBox()
        self.combo_category_filter.addItems([
            "Wszystkie presety",
            "👑 Moje autorskie (Lokalne)",
            "🌐 Społeczność Veritas",
            "🔓 Otwarte (Remixable)",
            "🔒 Zablokowane (Signed)",
            "🏛️ Wbudowane Systemowe",
            "I. Cyberpunk, Neon & Synthwave",
            "II. Audio VJ, Superscope & Resonanse",
            "III. Hipnotyczna Synchronizacja Mózgu & Telepatia",
            "IV. Demoscene 3D Fraktale & Załamania Kwantowe"
        ])
        self.combo_category_filter.currentTextChanged.connect(self.filter_presets)
        filter_layout.addWidget(self.combo_category_filter, stretch=2)
        
        main_layout.addLayout(filter_layout)
        
        # Splitter główny: Lewa strona (Lista presetów), Prawa strona (Szczegóły & Kod)
        splitter = QSplitter(Qt.Horizontal)
        
        # Lewy panel: Lista presetów
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        self.lst_presets = QListWidget()
        self.lst_presets.setFont(create_font("Consolas", 9))
        self.lst_presets.itemSelectionChanged.connect(self.on_selection_changed)
        self.lst_presets.itemDoubleClicked.connect(self.on_item_double_clicked)
        left_layout.addWidget(self.lst_presets)
        
        splitter.addWidget(left_widget)
        
        # Prawy panel: Podgląd metadanych i kodu GLSL
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)
        
        # Creator Card Visual Neon Box
        self.frame_creator_card = QFrame()
        self.frame_creator_card.setObjectName("creatorCardBox")
        card_lay = QVBoxLayout(self.frame_creator_card)
        card_lay.setSpacing(5)
        card_lay.setContentsMargins(12, 10, 12, 10)
        
        top_row = QHBoxLayout()
        self.lbl_author_badge = QLabel("🔱 00000000  <b>Autor</b>")
        self.lbl_author_badge.setStyleSheet("font-size: 14px; color: #00ffcc;")
        top_row.addWidget(self.lbl_author_badge)
        
        top_row.addStretch()
        
        self.lbl_integrity_badge = QLabel("🔒 PODPISANY")
        self.lbl_integrity_badge.setStyleSheet("font-size: 10px; font-weight: bold; padding: 3px 8px; border-radius: 4px;")
        top_row.addWidget(self.lbl_integrity_badge)
        card_lay.addLayout(top_row)
        
        self.lbl_preset_name = QLabel("Wybierz preset z listy...")
        self.lbl_preset_name.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        card_lay.addWidget(self.lbl_preset_name)
        
        self.lbl_parent_fork = QLabel("")
        self.lbl_parent_fork.setStyleSheet("font-size: 10px; color: #a78bfa; font-style: italic;")
        card_lay.addWidget(self.lbl_parent_fork)
        
        self.lbl_meta_details = QLabel("-")
        self.lbl_meta_details.setWordWrap(True)
        self.lbl_meta_details.setStyleSheet("font-size: 10px; color: #94a3b8;")
        card_lay.addWidget(self.lbl_meta_details)
        
        right_layout.addWidget(self.frame_creator_card)
        
        right_layout.addWidget(QLabel("PODGLĄD KODU FRAGMENT SHADERA (GLSL):"))
        self.txt_code_preview = CyberCodeEditor()
        self.txt_code_preview.setReadOnly(True)
        self.txt_code_preview.setFont(create_font("Consolas", 8))
        right_layout.addWidget(self.txt_code_preview)
        
        splitter.addWidget(right_widget)
        splitter.setSizes([400, 580])
        
        main_layout.addWidget(splitter)
        
        # Pasek narzędziowy Społeczności (8 Przycisków)
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(5)
        
        self.btn_new_preset = QPushButton("➕ NOWY PRESET")
        self.btn_new_preset.setToolTip("Utwórz i podpisz nowy preset społecznościowy ze stanu Shader Lab")
        self.btn_new_preset.clicked.connect(self.action_new_preset)
        actions_layout.addWidget(self.btn_new_preset)
        
        self.btn_fork = QPushButton("🍴 STWÓRZ REMIX (FORK)")
        self.btn_fork.setToolTip("Zforkuj zaznaczony preset jako własny remix z zachowaniem atrybucji autora")
        self.btn_fork.clicked.connect(self.action_fork_preset)
        actions_layout.addWidget(self.btn_fork)

        self.btn_import = QPushButton("📥 IMPORTUJ")
        self.btn_import.setToolTip("Importuj pojedynczy plik .tcshader z weryfikacją podpisu")
        self.btn_import.clicked.connect(self.action_import_preset)
        actions_layout.addWidget(self.btn_import)
        
        self.btn_export = QPushButton("📤 EKSPORTUJ")
        self.btn_export.setToolTip("Eksportuj wybrany preset do pliku .tcshader")
        self.btn_export.clicked.connect(self.action_export_preset)
        actions_layout.addWidget(self.btn_export)

        self.btn_backup = QPushButton("📦 PEŁNY BACKUP")
        self.btn_backup.setToolTip("Eksportuj kopię zapasową wszystkich presetów (.tcbackup)")
        self.btn_backup.clicked.connect(self.action_full_backup)
        actions_layout.addWidget(self.btn_backup)

        self.btn_restore = QPushButton("♻️ PRZYWRÓĆ BACKUP")
        self.btn_restore.setToolTip("Przywróć bazę presetów z pliku .tcbackup (Merge / Clean)")
        self.btn_restore.clicked.connect(self.action_restore_backup)
        actions_layout.addWidget(self.btn_restore)

        self.btn_delete = QPushButton("🗑️ USUŃ")
        self.btn_delete.clicked.connect(self.action_delete)
        actions_layout.addWidget(self.btn_delete)

        self.btn_apply = QPushButton("🔥 WDRÓŻ DO LAB")
        self.btn_apply.setStyleSheet("background-color: #00ffcc; color: #000000; font-weight: bold;")
        self.btn_apply.clicked.connect(self.action_apply_to_lab)
        actions_layout.addWidget(self.btn_apply)
        
        main_layout.addLayout(actions_layout)

    def apply_cyberpunk_styles(self):
        palette = get_theme_palette(self.parent_window)
        primary = palette["primary"]
        secondary = palette["secondary"]
        accent = palette["accent"]
        bg_dark = palette["bg_dark"]
        bg_panel = palette["bg_panel"]
        bg_sub = palette["bg_sub"]
        border = palette["border"]
        text = palette["text"]
        text_dim = palette["text_dim"]

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg_dark};
                color: {text};
                font-family: 'Consolas', sans-serif;
            }}
            QLabel {{
                color: {text_dim};
            }}
            QLineEdit, QComboBox {{
                background-color: {bg_sub};
                border: 1px solid {border};
                border-radius: 4px;
                color: {primary};
                padding: 5px;
                font-size: 11px;
            }}
            QLineEdit:focus, QComboBox:focus {{
                border-color: {primary};
            }}
            QFrame#creatorCardBox {{
                background-color: {bg_panel};
                border: 1px solid {border};
                border-radius: 6px;
            }}
            QListWidget {{
                background-color: {bg_sub};
                border: 1px solid {border};
                border-radius: 4px;
                color: {text};
                padding: 4px;
            }}
            QListWidget::item {{
                padding: 6px;
                border-bottom: 1px solid {bg_dark};
            }}
            QListWidget::item:selected {{
                background-color: {bg_panel};
                color: {primary};
                border-left: 3px solid {primary};
            }}
            QPlainTextEdit {{
                background-color: {bg_sub};
                border: 1px solid {border};
                color: {primary};
                font-family: 'Consolas';
            }}
            QPushButton {{
                background-color: {bg_panel};
                border: 1px solid {border};
                border-radius: 4px;
                color: {text};
                padding: 6px 8px;
                font-size: 10px;
                font-family: 'Consolas';
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {bg_sub};
                border-color: {primary};
                color: {primary};
            }}
        """)
        if hasattr(self, "btn_apply"):
            self.btn_apply.setStyleSheet(f"background-color: {primary}; color: #000000; font-weight: bold;")

    def reload_presets_list(self):
        self.presets_data = ShaderPresetManager.load_all_presets()
        
        total = len(self.presets_data)
        builtins = sum(1 for d in self.presets_data.values() if d.get("metadata", {}).get("is_builtin", False))
        user_p = total - builtins
        signed_p = sum(1 for d in self.presets_data.values() if d.get("community", {}).get("license_mode") == "LOCKED_SIGNED")
        
        self.lbl_stats.setText(f"📦 Baza: {total} presetów ({builtins} systemowych, {user_p} społecznościowych, {signed_p} podpisanych)")
        self.filter_presets()

    def filter_presets(self):
        query = self.txt_search.text().lower().strip()
        cat_filter = self.combo_category_filter.currentText()
        
        self.lst_presets.clear()
        
        for name, data in self.presets_data.items():
            meta = data.get("metadata", {})
            comm = data.get("community", {})
            category = meta.get("category", "Ogólne 3D")
            author = comm.get("author_alias", meta.get("author", ""))
            pubkey = comm.get("author_pubkey", "").lower()
            glyph = comm.get("author_glyph", "")
            tags = " ".join(meta.get("tags", [])).lower()
            is_builtin = meta.get("is_builtin", False)
            lic = comm.get("license_mode", "OPEN_REMIX")
            
            # Filtry widoku
            if cat_filter == "🏛️ Wbudowane Systemowe" and not is_builtin:
                continue
            if cat_filter in ["👑 Moje autorskie (Lokalne)", "🌐 Społeczność Veritas"] and is_builtin:
                continue
            if cat_filter == "🔓 Otwarte (Remixable)" and lic != "OPEN_REMIX":
                continue
            if cat_filter == "🔒 Zablokowane (Signed)" and lic != "LOCKED_SIGNED":
                continue
            if cat_filter in ["I. Cyberpunk, Neon & Synthwave", "II. Audio VJ, Superscope & Resonanse", "III. Hipnotyczna Synchronizacja Mózgu & Telepatia", "IV. Demoscene 3D Fraktale & Załamania Kwantowe"] and category != cat_filter:
                continue
                
            if query:
                match_name = query in name.lower()
                match_author = query in author.lower()
                match_glyph = query in glyph.lower()
                match_pk = query in pubkey
                match_tags = query in tags
                match_desc = query in meta.get("description", "").lower()
                if not (match_name or match_author or match_glyph or match_pk or match_tags or match_desc):
                    continue
            
            # Tag odznaki
            if is_builtin:
                badge = "[🏛️ SYSTEM]"
            elif lic == "LOCKED_SIGNED":
                badge = "[🔒 SIGNED]"
            else:
                badge = "[🔓 OPEN]"
                
            item_text = f"{glyph} {name}  {badge}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, name)
            
            if is_builtin:
                item.setForeground(QColor(148, 163, 184))
            elif lic == "LOCKED_SIGNED":
                item.setForeground(QColor(57, 255, 20))
            else:
                item.setForeground(QColor(0, 255, 204))
                
            self.lst_presets.addItem(item)
            
        if self.lst_presets.count() > 0:
            self.lst_presets.setCurrentRow(0)
        else:
            self.lbl_preset_name.setText("Brak presetów spełniających kryteria.")
            self.lbl_meta_details.setText("")
            self.txt_code_preview.setPlainText("")
            self.lbl_author_badge.setText("👤 Brak danych")
            self.lbl_integrity_badge.setText("")
            self.lbl_parent_fork.setText("")
            self.selected_preset_key = None

    def on_selection_changed(self):
        selected_items = self.lst_presets.selectedItems()
        if not selected_items:
            return
            
        key = selected_items[0].data(Qt.UserRole)
        self.selected_preset_key = key
        data = self.presets_data.get(key)
        if not data:
            return
            
        meta = data.get("metadata", {})
        comm = data.get("community", {})
        is_builtin = meta.get("is_builtin", False)
        lic = comm.get("license_mode", "OPEN_REMIX")
        int_status = comm.get("integrity_status", "OPEN_UNSIGNED")
        
        self.lbl_preset_name.setText(f"💎 {meta.get('name', key)}")
        
        glyph = comm.get("author_glyph", "🔱 00000000")
        alias = comm.get("author_alias", meta.get("author", "Nieznany"))
        self.lbl_author_badge.setText(f"{glyph}  <b>{alias}</b>")
        
        # Status odznaki
        if is_builtin:
            self.lbl_integrity_badge.setText("🏛️ WBUDOWANY SHADER SYSTEMOWY")
            self.lbl_integrity_badge.setStyleSheet("background-color: #1e1b4b; color: #a5b4fc; border: 1px solid #6366f1; border-radius: 4px; padding: 3px 6px;")
        elif int_status == "SIGNED_VALID":
            self.lbl_integrity_badge.setText("🔒 CHRONIONY (PODPIS SCHNORRA ZWERYFIKOWANY)")
            self.lbl_integrity_badge.setStyleSheet("background-color: #064e3b; color: #34d399; border: 1px solid #10b981; border-radius: 4px; padding: 3px 6px;")
        elif int_status == "SIGNED_INVALID":
            self.lbl_integrity_badge.setText("⚠️ PODPIS NIEPRAWIDŁOWY / ZMODYFIKOWANO")
            self.lbl_integrity_badge.setStyleSheet("background-color: #7f1d1d; color: #f87171; border: 1px solid #ef4444; border-radius: 4px; padding: 3px 6px;")
        else:
            self.lbl_integrity_badge.setText("🔓 OTWARTY REMIX (DOZWOLONA EDYCJA)")
            self.lbl_integrity_badge.setStyleSheet("background-color: #0f2e3d; color: #00ffd4; border: 1px solid #0891b2; border-radius: 4px; padding: 3px 6px;")

        # Fork info
        parent_id = comm.get("original_parent_id")
        if parent_id:
            self.lbl_parent_fork.setText(f"🍴 Remix z pierwowzoru: '{parent_id}'")
            self.lbl_parent_fork.setVisible(True)
        else:
            self.lbl_parent_fork.setVisible(False)
            
        tags_str = ", ".join(meta.get("tags", [])) or "brak"
        created = meta.get("created_at", "N/A")
        cat = meta.get("category", "Ogólne 3D")
        pubkey = comm.get("author_pubkey", "")
        pk_short = f"{pubkey[:12]}...{pubkey[-6:]}" if pubkey else "Brak klucza publicznego"
        desc = meta.get("description", "Brak opisu.")
        
        info = (
            f"• <b>Klucz twórcy:</b> <code style='color:#38bdf8;'>{pk_short}</code>  |  <b>Licencja:</b> {lic}\n"
            f"• <b>Kategoria:</b> {cat}  |  <b>Utworzono:</b> {created}\n"
            f"• <b>Tagi:</b> {tags_str}\n"
            f"• <b>Opis:</b> <i>{desc}</i>"
        )
        self.lbl_meta_details.setText(info)
        
        glsl_code = data.get("shader", {}).get("glsl_code", "")
        self.txt_code_preview.setPlainText(glsl_code)
        
        self.btn_delete.setEnabled(not is_builtin)

    def on_item_double_clicked(self, item):
        """Dwukrotne kliknięcie na pozycję listy natychmiast wdraża dany preset do Shader Lab."""
        if not item:
            return
        key = item.data(Qt.UserRole)
        if key:
            self.selected_preset_key = key
            self.action_apply_to_lab()

    def action_apply_to_lab(self):
        """Wdraża wybrany preset do podglądu LAB bez zamykania menedżera."""
        if not self.selected_preset_key:
            return
        if self.shader_lab:
            if hasattr(self.shader_lab, "combo_presets"):
                idx = self.shader_lab.combo_presets.findText(self.selected_preset_key)
                if idx >= 0:
                    self.shader_lab.combo_presets.setCurrentIndex(idx)
                else:
                    self.shader_lab.reload_presets()
                    idx = self.shader_lab.combo_presets.findText(self.selected_preset_key)
                    if idx >= 0:
                        self.shader_lab.combo_presets.setCurrentIndex(idx)
        elif self.parent_window and hasattr(self.parent_window, "config"):
            self.parent_window.config.set("shader_preset", self.selected_preset_key)
            self.parent_window.config.save()
            if hasattr(self.parent_window, "update"):
                self.parent_window.update()

    def action_new_preset(self):
        if not self.shader_lab:
            QMessageBox.warning(self, "Błąd", "Menedżer Presetów musi być uruchomiony z otwartego laboratorium Shader Lab!")
            return
            
        dialog = SavePresetMetadataDialog(self, default_name="Mój Nowy Shader 3D")
        if dialog.exec_() == QDialog.Accepted:
            meta_input = dialog.get_data()
            
            glsl_code = self.shader_lab.code_edit.toPlainText()
            knob_values = {}
            for rack in self.shader_lab.RACK_CONFIG:
                for knob in rack["knobs"]:
                    k = knob["key"]
                    knob_values[k] = getattr(self.shader_lab, f"val_{k}", knob["default"] / knob["scale"])
                    
            rack_bypasses = {
                "warp": self.shader_lab.module_warp_active,
                "optics": self.shader_lab.module_optics_active,
                "fx": self.shader_lab.module_fx_active,
                "milkdrop": self.shader_lab.module_milkdrop_active
            }
            
            surface_geo = {
                "show_texture": self.shader_lab.chk_show_texture.isChecked(),
                "font_bold": self.shader_lab.chk_font_bold.isChecked(),
                "font_italic": self.shader_lab.chk_font_italic.isChecked(),
                "font_color": self.shader_lab.combo_font_color.currentText(),
                "emboss_direction": self.shader_lab.combo_emboss_direction.currentText(),
                "lock_geometry": self.shader_lab.chk_lock_geometry.isChecked(),
                "lock_texture": self.shader_lab.chk_lock_texture.isChecked(),
                "freeze_rotation": self.shader_lab.chk_freeze_rotation.isChecked(),
                "axis_x": self.shader_lab.chk_axis_x.isChecked(),
                "axis_y": self.shader_lab.chk_axis_y.isChecked(),
                "axis_z": self.shader_lab.chk_axis_z.isChecked(),
                "material_mode": self.shader_lab.combo_material.currentIndex()
            }
            
            palette = {
                "active": getattr(self.shader_lab, "palette_custom_active", False),
                "color_a": getattr(self.shader_lab, "palette_color_a", "#00ffd4"),
                "color_b": getattr(self.shader_lab, "palette_color_b", "#ff007f"),
                "color_c": getattr(self.shader_lab, "palette_color_c", "#39ff14"),
                "cycle_speed": getattr(self.shader_lab, "palette_cycle_speed", 1.0)
            }
            
            mod_matrix = self.shader_lab.get_patches()
            
            filepath, preset_data = ShaderPresetManager.save_user_preset(
                name=meta_input["name"],
                author=meta_input["author"],
                category=meta_input["category"],
                description=meta_input["description"],
                tags=meta_input["tags"],
                glsl_code=glsl_code,
                knob_values=knob_values,
                rack_bypasses=rack_bypasses,
                surface_geo=surface_geo,
                palette=palette,
                mod_matrix=mod_matrix,
                license_mode=meta_input["license_mode"],
                identity=meta_input["identity"],
                original_parent_id=None
            )
            
            QMessageBox.information(self, "Sukces", f"Utworzono i zapisano nowy preset społecznościowy:\n{filepath}")
            self.reload_presets_list()
            if self.shader_lab:
                self.shader_lab.reload_presets()

    def action_fork_preset(self):
        """Tworzy niezależny Remix (Fork) zaznaczonego presetu."""
        if not self.selected_preset_key:
            return
        source_data = self.presets_data.get(self.selected_preset_key)
        if not source_data:
            return
            
        source_meta = source_data.get("metadata", {})
        source_comm = source_data.get("community", {})
        old_name = source_meta.get("name", "Preset")
        new_default = f"{old_name} (Remix)"
        
        dialog = SavePresetMetadataDialog(
            self,
            default_name=new_default,
            default_category=source_meta.get("category", "Własne / Społeczność"),
            original_parent_id=source_meta.get("id") or old_name,
            original_author=source_comm.get("author_alias") or source_meta.get("author", "Autor")
        )
        if dialog.exec_() == QDialog.Accepted:
            meta_input = dialog.get_data()
            filepath, forked_data = ShaderPresetManager.fork_preset(
                source_preset_data=source_data,
                new_name=meta_input["name"],
                author_alias=meta_input["author"],
                author_identity=meta_input["identity"],
                license_mode=meta_input["license_mode"],
                description=meta_input["description"],
                tags=[t.strip() for t in meta_input["tags"].split(",") if t.strip()]
            )
            QMessageBox.information(self, "Utworzono Remix", f"Pomyślnie utworzono Remix z zachowaniem atrybucji:\n{filepath}")
            self.reload_presets_list()
            if self.shader_lab:
                self.shader_lab.reload_presets()

    def action_export_preset(self):
        if not self.selected_preset_key:
            return
        data = self.presets_data.get(self.selected_preset_key)
        if not data:
            return
            
        name = data.get("metadata", {}).get("name", "preset")
        default_filename = f"{ShaderPresetManager._slugify(name)}.tcshader"
        
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Eksportuj Suwerenny Preset Shadera",
            default_filename,
            "Pliki Shaderów Veritas (*.tcshader *.json)"
        )
        if path:
            ShaderPresetManager.export_preset_to_file(data, path)
            QMessageBox.information(self, "Sukces", f"Preset został pomyślnie wyeksportowany do pliku:\n{path}")

    def action_import_preset(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Importuj Suwerenny Preset Shadera",
            "",
            "Pliki Shaderów Veritas (*.tcshader *.json)"
        )
        if path:
            try:
                inspection = ShaderPresetManager.inspect_preset_file(path)
                confirm_dialog = PresetImportInspectionDialog(self, inspection)
                if confirm_dialog.exec_() == QDialog.Accepted:
                    target_filepath, imported_data, status, details = ShaderPresetManager.import_preset_from_file(path)
                    name = imported_data.get("metadata", {}).get("name", "Nowy Preset")
                    QMessageBox.information(self, "Sukces", f"Pomyślnie zaimportowano preset społecznościowy:\n'{name}'\nStatus podpisu: {status}")
                    self.reload_presets_list()
                    if self.shader_lab:
                        self.shader_lab.reload_presets()
            except Exception as e:
                QMessageBox.critical(self, "Błąd Importu", f"Nie udało się zaimportować pliku presetu:\n{e}")

    def action_full_backup(self):
        """Eksportuje pełną kopię zapasową wszystkich presetów (.tcbackup)."""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Eksportuj Pełny Backup Społeczności (.tcbackup)",
            f"veritas_presets_backup_{int(time.time())}.tcbackup",
            "Kopie Zapasowe Veritas (*.tcbackup *.json)"
        )
        if path:
            try:
                ShaderPresetManager.export_full_community_backup(path)
                QMessageBox.information(self, "Backup Utworzony", f"Pomyślnie zapisano pełny backup społeczności:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Błąd Backupu", f"Błąd tworzenia kopii zapasowej:\n{e}")

    def action_restore_backup(self):
        """Przywraca presety z kopii zapasowej (.tcbackup)."""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Wybierz plik kopii zapasowej do przywrócenia",
            "",
            "Kopie Zapasowe Veritas (*.tcbackup *.json)"
        )
        if path:
            reply = QMessageBox.question(
                self,
                "Tryb Przywracania Kopii",
                "Czy chcesz SCALIĆ (Merge) presety z kopii z istniejącymi?\n\n"
                "• Wybierz 'Tak' aby SCALIĆ (dodać brakujące).\n"
                "• Wybierz 'Nie' aby CZYSTO PRZYWRÓCIĆ (zastąpić obecne presety z backupem archiwalnym).",
                QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
                QMessageBox.Yes
            )
            if reply == QMessageBox.Cancel:
                return
            mode = "merge" if reply == QMessageBox.Yes else "clean"
            try:
                count, names = ShaderPresetManager.restore_full_community_backup(path, mode=mode)
                QMessageBox.information(self, "Przywrócono Backup", f"Pomyślnie przywrócono {count} presetów z kopii zapasowej (Tryb: {mode}).")
                self.reload_presets_list()
                if self.shader_lab:
                    self.shader_lab.reload_presets()
            except Exception as e:
                QMessageBox.critical(self, "Błąd Przywracania", f"Nie udało się przywrócić kopii zapasowej:\n{e}")

    def action_delete(self):
        if not self.selected_preset_key:
            return
        data = self.presets_data.get(self.selected_preset_key)
        if not data:
            return
            
        meta = data.get("metadata", {})
        if meta.get("is_builtin", False):
            QMessageBox.warning(self, "Brak uprawnień", "Nie można usuwać wbudowanych presetów systemowych.")
            return
            
        filepath = meta.get("filepath")
        if not filepath:
            return
            
        reply = QMessageBox.question(
            self,
            "Potwierdzenie usunięcia",
            f"Czy na pewno chcesz usunąć preset społecznościowy:\n'{meta.get('name')}'?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            ShaderPresetManager.delete_user_preset(filepath)
            QMessageBox.information(self, "Usunięto", "Preset został pomyślnie usunięty.")
            self.reload_presets_list()
            if self.shader_lab:
                self.shader_lab.reload_presets()


FACTORY_CHAINS = {
    "⚡ Cyberpunk & Neon Matrix": [
        "1. Cyber Hologram",
        "4. Matrix Code Cube",
        "12. Mempool Fee Metropolis",
        "33. Plasma Tunnel",
        "24. Satoshi Whitepaper Cyber-Vault",
        "27. Infinite Bitcoin Cyber-Trench",
    ],
    "🌌 Synthwave & Retro Dream": [
        "5. Glitched Outrun Grid",
        "9. Bitcoin Orange",
        "17. Halving Spiral",
        "39. Bitcoin Outrun Synthwave Horizon",
        "56. Gyroid Liquid Iridescence 3D",
    ],
    "🧬 Bio-Fractal & Meditation": [
        "59. Cyber Gel Cyan Meniscus",
        "6. Liquid Mercury Chrome",
        "50. Mandelbox Fractal Core",
        "41. Sacred Flower of Life",
        "45. Reaction-Diffusion Pattern",
        "49. Volumetric Mandelbulb Power-8",
    ],
    "🔥 Bass Heavy Club & Rave": [
        "2. Neon Plasma Warp",
        "3. Golden Satoshi Monolith ₿",
        "7. Golden Amber & Fire",
        "13. Lightning Network Plasma Channels",
        "35. Möbius Audio Warp",
        "38. Audio-Reactive Proof-of-Work Reactor",
        "54. Apollonian Gold Sphere Gasket 3D",
    ],
    "💎 Quantum & Minimal Zen": [
        "8. Sovereign ₿ Coin PBR 3D",
        "10. SHA-256d Hash Furnace 3D",
        "16. Merkle Root Quantum Tree",
        "57. Cosmic Nebula",
        "22. Timechain Orbital Monolith Ring",
        "51. Bismuth Crystal Stepped PBR",
    ],
    "⭐ Veritas Sovereign Elite": [
        "1. Cyber Hologram",
        "3. Golden Satoshi Monolith ₿",
        "8. Sovereign ₿ Coin PBR 3D",
        "21. Taproot Schnorr Crystal Lattice",
        "29. Liquid Gold Mercury Ocean",
        "30. Raytraced Crystal Prism Chamber",
        "62. BTC / XTB Dual-Chain Helix 3D",
        "63. Zero-Knowledge Cryptographic Dome",
    ],
}


class VeritasShaderLabDialog(QDialog):
    RACK_CONFIG = [
        {
            "id": "warp",
            "title": "RACK A: WARP & DEFORM ENGINE",
            "knobs": [
                {"key": "speed", "label": "PRĘDKOŚĆ ANIMACJI", "min": 0, "max": 300, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "warp", "label": "CZĘSTOTLIWOŚĆ WARPU", "min": 10, "max": 200, "default": 60, "scale": 10.0, "decimals": 1, "unit": "x"},
                {"key": "deform", "label": "AMPLITUDA DEFORMACJI", "min": 0, "max": 300, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "glitch", "label": "POZIOM GLITCHÓW", "min": 0, "max": 300, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "hue", "label": "PRZESUNIĘCIE BARWY HUE", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "optics",
            "title": "RACK B: GLASS & OPTICS MATRIX",
            "knobs": [
                {"key": "bump", "label": "BUMP / EMBOSS TEKSTU", "min": 0, "max": 200, "default": 50, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "roughness", "label": "FAKTURA POWIERZCHNI", "min": 0, "max": 100, "default": 10, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "refraction", "label": "REFRAKCJA / KRYSZTAŁ", "min": 100, "max": 200, "default": 130, "scale": 100.0, "decimals": 2, "unit": "n"},
                {"key": "opal", "label": "OPALIZACJA / IRYDACJA", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "dispersion", "label": "ROZSZCZEPIENIE PRYZMATU", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "fx",
            "title": "RACK C: FX & DYNAMICS UNIT",
            "knobs": [
                {"key": "glow", "label": "JASNOŚĆ NEONU / GLOW", "min": 0, "max": 300, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "fractures", "label": "PĘKNIĘCIA KRYSZTAŁU", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "morph", "label": "MORPHING / SFERYCZNOŚĆ", "min": 0, "max": 100, "default": 0, "scale": 50.0, "decimals": 1, "unit": "x"},
                {"key": "electricity", "label": "WYŁADOWANIA ELEKTRYCZNE", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "kaleidoscope", "label": "KALEJDOSKOP / SYMETRIA", "min": 0, "max": 100, "default": 0, "scale": 50.0, "decimals": 1, "unit": "x"}
            ]
        },
        {
            "id": "milkdrop",
            "title": "RACK D: MILKDROP ENGINE",
            "knobs": [
                {"key": "md_zoom", "label": "MILKDROP ZOOM", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "md_spin", "label": "MILKDROP SPIN", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "md_wave", "label": "MILKDROP WAVE", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "md_flow", "label": "MILKDROP FLOW", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            # NOWOŚĆ (audyt V3): dedykowane LFO1/LFO2 jako pełnoprawne źródła
            # modulacji z kontrolą częstotliwości i głębokości (Hz / %).
            # Routing do parametrów: istniejąca macierz MODULATION (sources→mods).
            "id": "lfo",
            "title": "RACK D2: LFO1 & LFO2 MODULATORS",
            "knobs": [
                {"key": "lfo1_rate", "label": "LFO1 CZĘSTOTLIWOŚĆ", "min": 1, "max": 200, "default": 8, "scale": 10.0, "decimals": 1, "unit": "Hz"},
                {"key": "lfo1_depth", "label": "LFO1 GŁĘBOKOŚĆ", "min": 0, "max": 100, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "lfo2_rate", "label": "LFO2 CZĘSTOTLIWOŚĆ", "min": 1, "max": 200, "default": 20, "scale": 10.0, "decimals": 1, "unit": "Hz"},
                {"key": "lfo2_depth", "label": "LFO2 GŁĘBOKOŚĆ", "min": 0, "max": 100, "default": 60, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        }
    ]

    FX3D_RACK_CONFIG = [
        {
            "id": "voxel",
            "title": "RACK E: 3D VOXEL & QUANTUM MATRIX",
            "knobs": [
                {"key": "voxel_size", "label": "ROZMIAR WOKSELI", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "voxel_gap", "label": "SZCZELINA / GAP", "min": 0, "max": 100, "default": 15, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "point_scan", "label": "SKANER LIDAR", "min": 0, "max": 200, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "voxel_displace", "label": "WYPIĘTRZANIE FFT", "min": 0, "max": 200, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "quantum_jitter", "label": "ENTROPIA KWANTOWA", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "fog",
            "title": "RACK F: VOLUMETRIC FOG & GOD RAYS",
            "knobs": [
                {"key": "fog_density", "label": "GĘSTOŚĆ MGŁY", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "god_rays", "label": "PROMIENIE ŚWIATŁA", "min": 0, "max": 200, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "fog_scatter", "label": "ROZPROSZENIE", "min": 0, "max": 100, "default": 50, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "dust_motes", "label": "PYŁ KWANTOWY", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "fog_anisotropy", "label": "ANIZOTROPIA", "min": 0, "max": 100, "default": 50, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "cyber_optics",
            "title": "RACK G: MASTER OPTICS & BLOOM",
            "knobs": [
                {"key": "bloom_intensity", "label": "CINEMATIC BLOOM", "min": 0, "max": 200, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "anamorphic_flare", "label": "FLARA ANAMORFICZNA", "min": 0, "max": 200, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "rgb_split", "label": "ROZSZCZEPIENIE RGB", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "fisheye_curvature", "label": "SOCZEWKA FISH-EYE", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "vignette", "label": "WINIETA KINOWA", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "gravity_terrain",
            "title": "RACK H: GRAVITY & 3D TERRAIN",
            "knobs": [
                {"key": "gravity_lens", "label": "SOCZEWKA GRAWITACJI", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "horizon_grid", "label": "HORYZONT SYNTHWAVE", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "terrain_speed", "label": "PRĘDKOŚĆ SIATKI", "min": 0, "max": 200, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "terrain_height", "label": "WYSOKOŚĆ FAL 3D", "min": 0, "max": 200, "default": 50, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "doppler_shift", "label": "EFEKT DOPPLERA", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "background",
            "title": "RACK I: BACKGROUND ENGINE",
            "knobs": [
                {"key": "bg_speed", "label": "PRĘDKOŚĆ TŁA", "min": 0, "max": 300, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "bg_brightness", "label": "JASNOŚĆ TŁA", "min": 0, "max": 200, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "bg_density", "label": "GĘSTOŚĆ TŁA", "min": 0, "max": 100, "default": 50, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "bg_warp", "label": "WARP / DEFORM", "min": 0, "max": 100, "default": 0, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "bg_alpha", "label": "KRYCIE / ALFA", "min": 0, "max": 100, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"}
            ]
        },
        {
            "id": "kalejdoskop",
            "title": "RACK K: 🔮 SEKRETNY KALEJDOSKOP [EASTER EGG] (LUSTRA & PRYZMATY)",
            "knobs": [
                {"key": "kalejdoskop_active", "label": "KALEJDOSKOP (ON/OFF)", "min": 0, "max": 1, "default": 0, "scale": 1.0, "decimals": 0, "unit": ""},
                {"key": "kalejdoskop_sides", "label": "ŚCIANY BRYŁY (3-24)", "min": 3, "max": 24, "default": 6, "scale": 1.0, "decimals": 0, "unit": " faset"},
                {"key": "kalejdoskop_mirrors", "label": "LUSTRA SYMETRYCZNE", "min": 0, "max": 1, "default": 1, "scale": 1.0, "decimals": 0, "unit": ""},
                {"key": "kalejdoskop_prisms", "label": "DYSPERSJA PRYZMATÓW RGB", "min": 0, "max": 200, "default": 100, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "kalejdoskop_speed", "label": "PRĘDKOŚĆ OBROTU BRYŁY", "min": -200, "max": 200, "default": 30, "scale": 100.0, "decimals": 0, "unit": "%"},
                {"key": "kalejdoskop_transition_dur", "label": "CZAS PRZEJŚCIA (BLEND)", "min": 1, "max": 50, "default": 12, "scale": 10.0, "decimals": 1, "unit": "s"}
            ]
        }
    ]

    MODULATION_DESTINATIONS = [
        ("morph", "Morphing"),
        ("deform", "Deformacja"),
        ("warp", "Warp Freq"),
        ("glitch", "Glitche"),
        ("hue", "HUE Shift"),
        ("opal", "Opalizacja"),
        ("dispersion", "Pryzmat"),
        ("electricity", "Elektryka"),
        ("glow", "Glow"),
        ("kaleidoscope", "Kalejdoskop"),
        ("bump", "Bump"),
        ("roughness", "Szorstkość"),
        ("refraction", "Refrakcja"),
        ("milkdrop_zoom", "MD Zoom"),
        ("milkdrop_spin", "MD Spin"),
        ("milkdrop_wave", "MD Wave"),
        ("milkdrop_flow", "MD Flow"),
        ("bg_speed", "Tło: Speed"),
        ("bg_brightness", "Tło: Jasność"),
        ("bg_warp", "Tło: Warp"),
        ("bg_alpha", "Tło: Alfa"),
    ]

    def __init__(self, parent_window=None):
        parent_widget = parent_window if isinstance(parent_window, QWidget) else None
        super().__init__(parent_widget)
        self.parent_window = parent_window
        self.setWindowTitle("VERITAS GPU SHADER VISUALIZER LAB \u2014 Ctrl+F11: przywr\u00f3\u0107 panel")
        self.setMinimumSize(1060, 860)
        self.resize(1100, 870)
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)
        self.setModal(False)
        self.setWindowModality(Qt.NonModal)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        
        # Inicjalizacja silnika audio dla laboratorium
        self.audio_engine = None
        self.local_audio_engine = False
        import logging
        
        # Spróbuj pobrać silnik z okna nadrzędnego
        if self.parent_window and getattr(self.parent_window, "audio_engine", None) is not None:
            self.audio_engine = self.parent_window.audio_engine
        else:
            # Tworzymy lokalny silnik dla laboratorium, żeby wizualizacje ZAWSZE działały
            try:
                from audio_reactive import AudioEngine
                self.audio_engine = AudioEngine()
                self.audio_engine.start()
                self.local_audio_engine = True
                logging.info("Shader Lab: Uruchomiono lokalny silnik audio.")
            except Exception as e:
                logging.error(f"Shader Lab: Nie udało się uruchomić lokalnego silnika audio: {e}")
        
        self.net_data = {
            "price": 0.0,
            "price_xtb": 0.0,
            "sats_per_usd": 0,
            "txs": 0.0,
            "fee": 0.0,
            "weight": 0.0,
            "blockheight": 0,
            "blockheight_b": 0,
            "hash": "",
            "hash_b": "",
            "seal_id": "",
            "glyph": "",
            "halving_pct": 0.0,
            "ecm": 85.0,
            "ots_levels": 8.0,
            "color_neon": QColor(0, 212, 255),
        }
        self.fetch_parent_net_data()

        # FIX: "w LAB nie podaje dynamicznych danych VERITAS tylko nieaktualne" —
        # fetch_parent_net_data() był wołany TYLKO RAZ tutaj, w __init__. Tekstura
        # kostki (update_telemetry_texture, w ShaderOpenGLWidget) sama w sobie
        # odświeża się co klatkę przez paintGL(), ale zawsze czyta self.net_data
        # (bo hasattr(parent_dialog, "net_data") zawsze wygrywa nad gałęzią z żywymi
        # danymi) — czyli renderowała się bez końca, ciągle tymi samymi, zamrożonymi
        # liczbami sprzed otwarcia okna. fetch_parent_net_data() nie robi żadnego I/O
        # sieciowego (czyta już pobrany self.parent_window.pyblock_data), więc można
        # go odpytywać często bez kosztu.
        self.net_data_timer = QTimer(self)
        self.net_data_timer.timeout.connect(self.fetch_parent_net_data)
        self.net_data_timer.start(2000)
        
        # Wczytanie stanów bypassów
        self.module_warp_active = True
        self.module_optics_active = True
        self.module_fx_active = True
        self.module_milkdrop_active = True
        self.module_voxel_active = True
        self.module_fog_active = True
        self.module_cyber_optics_active = True
        self.module_gravity_terrain_active = True
        
        saved_settings = {}
        if self.parent_window and hasattr(self.parent_window, "config"):
            cfg = self.parent_window.config
            self.module_warp_active = cfg.get("module_warp_active", True)
            self.module_optics_active = cfg.get("module_optics_active", True)
            self.module_fx_active = cfg.get("module_fx_active", True)
            self.module_milkdrop_active = cfg.get("module_milkdrop_active", True)
            self.module_voxel_active = cfg.get("module_voxel_active", True)
            self.module_fog_active = cfg.get("module_fog_active", True)
            self.module_cyber_optics_active = cfg.get("module_cyber_optics_active", True)
            self.module_gravity_terrain_active = cfg.get("module_gravity_terrain_active", True)
            saved_settings = cfg.get("shader_cube_settings", {})
            
        # Wczytanie parametrów z konfiguracji lub użycie domyślnych
        for rack in self.RACK_CONFIG + self.FX3D_RACK_CONFIG:
            for knob in rack["knobs"]:
                key = knob["key"]
                default_val = knob["default"] / knob["scale"]
                val = saved_settings.get(key, default_val)
                # Bounding
                min_val = knob["min"] / knob["scale"]
                max_val = knob["max"] / knob["scale"]
                val = max(min_val, min(max_val, val))
                setattr(self, f"val_{key}", val)
                
        self.palette_custom_active = False
        self.palette_color_a = '#00ffd4'
        self.palette_color_b = '#ff007f'
        self.palette_color_c = '#39ff14'
        self.palette_cycle_speed = 1.0
        
        self.setup_ui()
        self.fetch_parent_net_data()
        self.apply_cyberpunk_styles()
        QTimer.singleShot(800, self._tune_amd_lab)

        # === EMERGENCY RESTORE: Ctrl+F11 (QShortcut — działa niezależnie od fokusu) ===
        self._emergency_shortcut = QShortcut(QKeySequence("Ctrl+F11"), self)
        self._emergency_shortcut.setContext(Qt.WindowShortcut)
        self._emergency_shortcut.activated.connect(self.emergency_restore_layout)

        # === SHORTCUTS CHEAT SHEET: F1 / ? ===
        self._shortcut_f1 = QShortcut(QKeySequence("F1"), self)
        self._shortcut_f1.setContext(Qt.WindowShortcut)
        self._shortcut_f1.activated.connect(self.open_shortcuts_cheat_sheet)
        self._shortcut_q = QShortcut(QKeySequence("?"), self)
        self._shortcut_q.setContext(Qt.WindowShortcut)
        self._shortcut_q.activated.connect(self.open_shortcuts_cheat_sheet)

        # Overlay label z podpowiedzią — parent=self (NIE right_panel!),
        # więc nie znika gdy panel jest ukryty/floating/detached
        self._restore_hint_label = QLabel("Ctrl+F11: przywr\u00f3\u0107 panel | F1: skróty", self)
        self._restore_hint_label.setStyleSheet("""
            QLabel {
                color: rgba(0, 255, 204, 120);
                background-color: rgba(0, 0, 0, 80);
                border: 1px solid rgba(0, 255, 204, 40);
                border-radius: 3px;
                padding: 2px 6px;
                font-size: 9px;
                font-family: 'Consolas';
                font-weight: bold;
            }
        """)
        self._restore_hint_label.adjustSize()
        self._restore_hint_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._restore_hint_label.raise_()

    def open_shortcuts_cheat_sheet(self):
        """Otwiera nakładkę HUD ze ściągawką skrótów klawiszowych."""
        try:
            from qt_dialogs import VeritasShortcutsOverlayDialog
            dlg = VeritasShortcutsOverlayDialog(self)
            dlg.exec_()
        except Exception as e:
            logging.error(f"[ShaderLab] Błąd otwierania ściągawki skrótów: {e}")

    def _tune_amd_lab(self):
        """Na Radeonie Lab kompiluje na żądanie; live-reload wolniej, żeby nie zabić sterownika."""
        glw = getattr(self, "gl_widget", None)
        if glw is None:
            return
        glw._amd_interactive = True
        amd = bool(getattr(glw, "_gl_lite_compose", False))
        pw = getattr(self, "parent_window", None)
        if pw is not None and hasattr(pw, "_amd_shader_live"):
            try:
                amd = amd or bool(pw._amd_shader_live())
            except Exception:
                pass
        if not amd:
            return
        if hasattr(self, "live_reload_timer"):
            self.live_reload_timer.setInterval(800)
        if hasattr(self, "chk_live_reload"):
            self.chk_live_reload.blockSignals(True)
            self.chk_live_reload.setChecked(False)
            self.chk_live_reload.blockSignals(False)
            self.chk_live_reload.setToolTip(
                "Na AMD live-reload jest wolniejszy (800 ms). Włącz ręcznie; combo i KOMPILUJ działają od razu."
            )
        if hasattr(self, "txt_console") and self.txt_console:
            self.txt_console.setPlainText(
                "AMD RX: LAB kompiluje preset z combo / KOMPILUJ. "
                "Live-reload wyłączony (włącz ręcznie). Płytka na pulpicie zostaje na jednym shaderze."
            )

    def fetch_parent_net_data(self):
        if self.parent_window:
            self.net_data["blockheight"] = int(getattr(self.parent_window, "blockheight", 0) or 0)
            self.net_data["blockheight_b"] = int(getattr(self.parent_window, "blockheight_b", 0) or 0)
            self.net_data["hash"] = str(getattr(self.parent_window, "blockhash", "") or "")
            self.net_data["hash_b"] = str(getattr(self.parent_window, "blockhash_b", "") or "")
            self.net_data["seal_id"] = str(getattr(self.parent_window, "seal_id", "") or "")
            self.net_data["glyph"] = str(getattr(self.parent_window, "current_glyph", "") or "")

            py_data = getattr(self.parent_window, "pyblock_data", None)
            if isinstance(py_data, dict):
                price_val = float(py_data.get("price_usd_core") or py_data.get("price_usd") or 0.0)
                sats_raw = int(py_data.get("sats_per_usd_core") or py_data.get("sats_per_usd") or 0)
                if sats_raw <= 0 and price_val > 0.0:
                    sats_raw = int(100_000_000 / price_val)
                self.net_data["price"] = price_val
                self.net_data["price_xtb"] = float(py_data.get("price_usd_xtb") or 0.0)
                self.net_data["sats_per_usd"] = sats_raw
                self.net_data["txs"] = float(py_data.get("mempool_tx_count") or 0.0)
                fee_ok = py_data.get("fee_estimate_ok", True) is not False
                self.net_data["fee"] = float(py_data.get("fee_fastest") or 0.0) if fee_ok else 0.0
                self.net_data["weight"] = float(py_data.get("mempool_vsize_mb") or 0.0)

            from pyblock_quote import bitcoin_halving_remaining
            h_rem = bitcoin_halving_remaining(self.net_data["blockheight_b"])
            self.net_data["halving_pct"] = float(h_rem[1]) if h_rem else 0.0

            if hasattr(self.parent_window, "config"):
                theme = self.parent_window.config.get("glass_neon_theme", "veritas")
                theme_colors = {
                    "veritas": QColor(0, 212, 255),
                    "matrix": QColor(57, 255, 20),
                    "icefire": QColor(0, 230, 255),
                    "outrun": QColor(255, 0, 127),
                    "cyberpunk": QColor(0, 255, 255),
                    "toxic": QColor(173, 255, 47),
                    "bitcoin": QColor(247, 147, 26)
                }
                self.net_data["color_neon"] = theme_colors.get(theme, QColor(0, 212, 255))
            if hasattr(self.parent_window, "ecm_bar") and self.parent_window.ecm_bar is not None:
                self.net_data["ecm"] = float(self.parent_window.ecm_bar.value())
            else:
                self.net_data["ecm"] = 85.0

            if hasattr(self, "lbl_telemetry") and self.lbl_telemetry:
                import datetime
                now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S UTC")
                btc_val = int(self.net_data.get("blockheight_b", 0) or 0)
                xtb_val = int(self.net_data.get("blockheight", 0) or 0)
                seal_val = str(self.net_data.get("seal_id", "") or "")
                price_val = float(self.net_data.get("price", 0.0) or 0.0)
                price_xtb = float(self.net_data.get("price_xtb", 0.0) or 0.0)
                txs_val = int(self.net_data.get("txs", 0) or 0)
                fee_val = float(self.net_data.get("fee", 0.0) or 0.0)
                btc_txt = f"#{btc_val:,}" if btc_val > 0 else "—"
                xtb_txt = f"#{xtb_val:,}" if xtb_val > 0 else "—"
                px_txt = f"${price_val:,.0f}" if price_val > 0.0 else "—"
                xtb_px_txt = f" | XTB ${price_xtb:,.2f}" if price_xtb > 0.0 else ""
                tx_txt = f"{txs_val:,}" if txs_val > 0 else "—"
                fee_txt = f"{fee_val:.1f} sat/vB" if fee_val > 0.0 else "—"
                self.lbl_telemetry.setText(
                    f"• BTC {btc_txt} | XTB {xtb_txt}\n"
                    f"• Veritas Seal: {seal_val[:16] if seal_val else '—'}\n"
                    f"• BTC Price: {px_txt}{xtb_px_txt}\n"
                    f"• Mempool TXs: {tx_txt} | Fast Fee: {fee_txt}\n"
                    f"• Halving: {self.net_data['halving_pct']:.1f}% | UTC: {now_utc}"
                )

            if hasattr(self, "gl_widget") and self.gl_widget is not None:
                self.gl_widget.update()


    def setup_ui(self):
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)
        
        self.is_hud_floating = False
        self.is_panel_detached = False
        self.pip_overlay_active = False
        self.studio_window = None
        
        # Lewy panel: Widok OpenGL
        self.gl_widget = ShaderOpenGLWidget(self)
        self.gl_widget.setMinimumWidth(500)
        self.gl_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.main_layout.addWidget(self.gl_widget)
        
        # Prawy panel: Kontrolki i Edytor (karty)
        self.right_panel = DraggableHUDPanel(self)
        self.right_panel.setFixedWidth(485)
        self.right_panel.setStyleSheet("QFrame#hud_panel { background-color: rgba(9, 14, 24, 230); border-radius: 6px; }")
        self.right_layout = QVBoxLayout(self.right_panel)
        self.right_layout.setContentsMargins(6, 6, 6, 6)
        self.right_layout.setSpacing(6)
        
        # Selector presetów (widoczny na stałe na górze prawego panelu)
        lbl_pres = QLabel("WYBIERZ PRESET SHADERA (SKÓRKĘ GFX):")
        self.combo_presets = QComboBox()
        self.combo_presets.setFont(create_font("Consolas", 8))
        self.reload_presets()
        self.combo_presets.currentTextChanged.connect(self.on_preset_changed)
        
        self.btn_preset_manager = QPushButton("🎨 MENEDŻER")
        self.btn_preset_manager.setToolTip("Otwórz Menedżer Presetów Społeczności GFX")
        self.btn_preset_manager.clicked.connect(self.open_preset_manager)
        self.btn_preset_manager.setStyleSheet("""
            QPushButton {
                background-color: #0d2a4a;
                border: 1px solid #00ffcc;
                border-radius: 4px;
                color: #00ffcc;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #00ffcc;
                color: #000000;
            }
        """)
        
        self.setModal(False)
        self.setWindowFlags(self.windowFlags() | Qt.Window)

        self.btn_save_parameters = QPushButton("💾 ZAPISZ PRESET")
        self.btn_save_parameters.setToolTip("Zapisz bieżący shader i parametry jako preset społecznościowy")
        self.btn_save_parameters.clicked.connect(self.save_current_parameters_preset)
        self.btn_save_parameters.setStyleSheet("""
            QPushButton {
                background-color: #1e1b4b;
                border: 1px solid #00ffcc;
                border-radius: 4px;
                color: #00ffcc;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #00ffcc;
                color: #000000;
            }
        """)

        layout_combo = QHBoxLayout()
        layout_combo.addWidget(self.combo_presets, stretch=3)
        layout_combo.addWidget(self.btn_preset_manager, stretch=1)

        # NOWOŚĆ (audyt V3): przycisk losujący wszystkie knoby (RACK_CONFIG + FX3D)
        self.btn_randomize_knobs = QPushButton("🎲 LOSUJ KNOBY")
        self.btn_randomize_knobs.setToolTip(
            "Losuje wartości WSZYSTKICH pokręteł w Labie (A–H + LFO1/LFO2).\n"
            "Kliknij ponownie, aby wylosować nowy zestaw."
        )
        self.btn_randomize_knobs.clicked.connect(self.randomize_all_knobs)
        try:
            self.btn_randomize_knobs.setStyleSheet(self.btn_preset_manager.styleSheet())
            # Subtelne rozróżnienie kolorystyczne (magenta losowości)
            self.btn_randomize_knobs.setStyleSheet(
                self.btn_preset_manager.styleSheet()
                .replace("#00ffcc", "#ff3bd4")
                .replace("00ffcc", "ff3bd4")
            )
        except Exception:
            pass
        layout_combo.addWidget(self.btn_randomize_knobs, stretch=1)
        layout_combo.addWidget(self.btn_save_parameters, stretch=1)
        
        self.right_layout.addWidget(lbl_pres)
        self.right_layout.addLayout(layout_combo)

        # Pasek narzędziowy: Pełny Ekran, Pływający HUD, Osobne Okno (Multi-Monitor), Podgląd PiP Widgetu
        toolbar_extra = QHBoxLayout()
        toolbar_extra.setSpacing(4)
        
        self.btn_fullscreen = QPushButton("⛶ PEŁNY EKRAN (F11)")
        self.btn_fullscreen.setToolTip("Przełącz tryb pełnoekranowy (F11 / Esc)")
        self.btn_fullscreen.clicked.connect(self.toggle_fullscreen)
        self.btn_fullscreen.setStyleSheet("""
            QPushButton {
                background-color: #101726;
                border: 1px solid #38bdf8;
                border-radius: 4px;
                color: #38bdf8;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #38bdf8;
                color: #000000;
            }
        """)
        toolbar_extra.addWidget(self.btn_fullscreen, stretch=1)
        
        self.btn_float_hud = QPushButton("🪟 PŁYWAJĄCY HUD")
        self.btn_float_hud.setToolTip("Odepnij panel i przemieszczaj go dowolnie myszką po ekranie wizualizacji")
        self.btn_float_hud.clicked.connect(self.toggle_floating_hud)
        self.btn_float_hud.setStyleSheet("""
            QPushButton {
                background-color: #101726;
                border: 1px solid #a78bfa;
                border-radius: 4px;
                color: #a78bfa;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #a78bfa;
                color: #000000;
            }
        """)
        toolbar_extra.addWidget(self.btn_float_hud, stretch=1)
        
        self.btn_detach_window = QPushButton("🖥️ OSOBNE OKNO")
        self.btn_detach_window.setToolTip("Odepnij panel do osobnego okna na drugi monitor (Multi-Monitor Studio)")
        self.btn_detach_window.clicked.connect(self.toggle_detached_window)
        self.btn_detach_window.setStyleSheet("""
            QPushButton {
                background-color: #101726;
                border: 1px solid #f59e0b;
                border-radius: 4px;
                color: #f59e0b;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f59e0b;
                color: #000000;
            }
        """)
        toolbar_extra.addWidget(self.btn_detach_window, stretch=1)
        
        self.chk_pip_overlay = QCheckBox("📦 PiP")
        self.chk_pip_overlay.setToolTip("Włącz podgląd rzeczywistego widgetu Timechain nałożonego na shader")
        self.chk_pip_overlay.setChecked(False)
        self.chk_pip_overlay.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold;")
        self.chk_pip_overlay.stateChanged.connect(self.toggle_pip_overlay)
        toolbar_extra.addWidget(self.chk_pip_overlay)
        
        self.right_layout.addLayout(toolbar_extra)

        # Telemetria w czasie rzeczywistym (FPS, CPU, GPU, Rozdzielczość)
        self.telemetry_bar = QFrame()
        self.telemetry_bar.setStyleSheet("""
            QFrame {
                background-color: #060a14;
                border: 1px solid #1e293b;
                border-radius: 4px;
                padding: 2px 4px;
            }
        """)
        telemetry_layout = QHBoxLayout(self.telemetry_bar)
        telemetry_layout.setContentsMargins(4, 2, 4, 2)
        telemetry_layout.setSpacing(6)

        self.lbl_fps_stat = QLabel("🟢 60.0 FPS")
        self.lbl_fps_stat.setStyleSheet("color: #00ffcc; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
        self.lbl_fps_stat.setToolTip("Rzeczywisty licznik klatek na sekundę (FPS) silnika wizualizacji GLSL")

        self.lbl_cpu_stat = QLabel("⚡ CPU: 0.0%")
        self.lbl_cpu_stat.setStyleSheet("color: #38bdf8; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
        self.lbl_cpu_stat.setToolTip("Bieżące obciążenie procesora CPU przez aplikację")

        self.lbl_gpu_stat = QLabel("🎮 GPU: 16.6ms")
        self.lbl_gpu_stat.setStyleSheet("color: #c084fc; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
        self.lbl_gpu_stat.setToolTip("Szacowany czas renderowania klatki na GPU i profil sprzętowy")

        self.lbl_res_stat = QLabel("📐 800x600")
        self.lbl_res_stat.setStyleSheet("color: #94a3b8; font-size: 8.5px; font-family: 'Consolas';")
        self.lbl_res_stat.setToolTip("Rozdzielczość robocza bufora OpenGL")

        self.btn_zoom_out = QPushButton("➖")
        self.btn_zoom_out.setToolTip("Pomniejsz kostkę/shader 3D (Kółko myszy w dół)")
        self.btn_zoom_out.setFixedSize(18, 18)
        self.btn_zoom_out.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                color: #f8fafc;
                font-size: 8px;
                font-weight: bold;
                border-radius: 3px;
            }
            QPushButton:hover { background-color: #f43f5e; color: #ffffff; }
        """)
        self.btn_zoom_out.clicked.connect(self._zoom_out_3d)

        self.lbl_zoom_stat = QLabel("🔍 1.0x")
        self.lbl_zoom_stat.setStyleSheet("color: #f59e0b; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
        self.lbl_zoom_stat.setToolTip("Aktualna skala powiększenia 3D kostki shadera (użyj kółka myszy na podglądzie)")

        self.btn_zoom_in = QPushButton("➕")
        self.btn_zoom_in.setToolTip("Powiększ kostkę/shader 3D (Kółko myszy w górę)")
        self.btn_zoom_in.setFixedSize(18, 18)
        self.btn_zoom_in.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #334155;
                color: #f8fafc;
                font-size: 8px;
                font-weight: bold;
                border-radius: 3px;
            }
            QPushButton:hover { background-color: #10b981; color: #ffffff; }
        """)
        self.btn_zoom_in.clicked.connect(self._zoom_in_3d)

        telemetry_layout.addWidget(self.lbl_fps_stat)
        telemetry_layout.addWidget(self.lbl_cpu_stat)
        telemetry_layout.addWidget(self.lbl_gpu_stat)
        telemetry_layout.addStretch()
        telemetry_layout.addWidget(self.btn_zoom_out)
        telemetry_layout.addWidget(self.lbl_zoom_stat)
        telemetry_layout.addWidget(self.btn_zoom_in)
        telemetry_layout.addWidget(self.lbl_res_stat)
        self.right_layout.addWidget(self.telemetry_bar)

        # Timer odświeżania telemetrii (FPS, CPU, GPU)
        self.telemetry_timer = QTimer(self)
        self.telemetry_timer.setInterval(250)
        self.telemetry_timer.timeout.connect(self._update_telemetry_stats)
        self.telemetry_timer.start()

        self.tab_widget = QTabWidget(self.right_panel)
        configure_unclipped_tabs(self.tab_widget)
        self.right_layout.addWidget(self.tab_widget)
        
        self.main_layout.addWidget(self.right_panel)

        
        # --- KARTA 1: Presety i szafy rackowe GFX (bez przewijania) ---
        tab_presets = QWidget()
        layout_presets = QVBoxLayout(tab_presets)
        layout_presets.setContentsMargins(6, 6, 6, 6)
        layout_presets.setSpacing(4)
        
        # Sekcja opcji renderu i geometrii (kompaktowy pasek narzędziowy)
        opts_box = QFrame()
        opts_box.setStyleSheet("background-color: #0c0d12; border: 1px solid #232634; border-radius: 5px;")
        opts_layout = QVBoxLayout(opts_box)
        opts_layout.setContentsMargins(5, 4, 5, 4)
        opts_layout.setSpacing(3)
        
        # Wiersz 1: Główne przełączniki tekstury i blokad
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        
        self.chk_show_texture = QCheckBox("TEKSTURA 3D")
        self.chk_show_texture.setChecked(True)
        self.chk_show_texture.stateChanged.connect(lambda: self.gl_widget.update())
        self.chk_show_texture.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold;")
        row1.addWidget(self.chk_show_texture)
        
        self.chk_font_bold = QCheckBox("BOLD")
        self.chk_font_bold.setChecked(True)
        self.chk_font_bold.stateChanged.connect(lambda: self.gl_widget.update())
        self.chk_font_bold.setStyleSheet("color: #a0aec0; font-size: 8px; font-weight: bold;")
        row1.addWidget(self.chk_font_bold)
        
        self.chk_font_italic = QCheckBox("ITALIC")
        self.chk_font_italic.setChecked(False)
        self.chk_font_italic.stateChanged.connect(lambda: self.gl_widget.update())
        self.chk_font_italic.setStyleSheet("color: #a0aec0; font-size: 8px; font-weight: bold;")
        row1.addWidget(self.chk_font_italic)
        
        self.chk_lock_geometry = QCheckBox("SZTYWNA BRYŁA")
        self.chk_lock_geometry.setChecked(False)
        self.chk_lock_geometry.stateChanged.connect(lambda: self.gl_widget.update())
        self.chk_lock_geometry.setStyleSheet("color: #a0aec0; font-size: 8px; font-weight: bold;")
        row1.addWidget(self.chk_lock_geometry)
        
        self.chk_lock_texture = QCheckBox("PŁASKA TEKSTURA")
        self.chk_lock_texture.setChecked(False)
        self.chk_lock_texture.stateChanged.connect(lambda: self.gl_widget.update())
        self.chk_lock_texture.setStyleSheet("color: #a0aec0; font-size: 8px; font-weight: bold;")
        row1.addWidget(self.chk_lock_texture)
        
        self.chk_freeze_rotation = QCheckBox("STOP ROTACJI")
        self.chk_freeze_rotation.setChecked(False)
        self.chk_freeze_rotation.stateChanged.connect(lambda: self.gl_widget.update())
        self.chk_freeze_rotation.setStyleSheet("color: #a0aec0; font-size: 8px; font-weight: bold;")
        row1.addWidget(self.chk_freeze_rotation)
        
        opts_layout.addLayout(row1)
        
        # Wiersz 2: Kolor, Emboss, Materiał i Osie
        row2 = QHBoxLayout()
        row2.setSpacing(4)
        
        lbl_col = QLabel("KOLOR:")
        lbl_col.setStyleSheet("color: #6272a4; font-size: 8px; font-weight: bold;")
        self.combo_font_color = QComboBox()
        self.combo_font_color.addItems(["Neon", "Złoty", "Biały", "Czarny", "Czerwony"])
        self.combo_font_color.setFont(create_font("Consolas", 7.5))
        self.combo_font_color.currentIndexChanged.connect(lambda: self.gl_widget.update())
        row2.addWidget(lbl_col)
        row2.addWidget(self.combo_font_color)
        
        lbl_emb = QLabel("EMBOSS:")
        lbl_emb.setStyleSheet("color: #6272a4; font-size: 8px; font-weight: bold;")
        self.combo_emboss_direction = QComboBox()
        self.combo_emboss_direction.addItems(["Wypukły", "Grawer"])
        self.combo_emboss_direction.setFont(create_font("Consolas", 7.5))
        self.combo_emboss_direction.currentIndexChanged.connect(lambda: self.gl_widget.update())
        row2.addWidget(lbl_emb)
        row2.addWidget(self.combo_emboss_direction)
        
        lbl_mat = QLabel("MATERIAŁ:")
        lbl_mat.setStyleSheet("color: #6272a4; font-size: 8px; font-weight: bold;")
        self.combo_material = QComboBox()
        self.combo_material.addItems(["Domyślny", "Lustro 1-str", "Lustro 2-str", "Kryształ/Szkło"])
        self.combo_material.setFont(create_font("Consolas", 7.5))
        self.combo_material.currentIndexChanged.connect(lambda: self.gl_widget.update())
        row2.addWidget(lbl_mat)
        row2.addWidget(self.combo_material)
        
        # Osie deformacji
        lbl_osie = QLabel("OSIE:")
        lbl_osie.setStyleSheet("color: #6272a4; font-size: 8px; font-weight: bold;")
        row2.addWidget(lbl_osie)
        
        self.chk_axis_x = QCheckBox("X")
        self.chk_axis_x.setChecked(True)
        self.chk_axis_x.setStyleSheet("color: #38bdf8; font-size: 8px; font-weight: bold;")
        self.chk_axis_x.stateChanged.connect(lambda: self.gl_widget.update())
        row2.addWidget(self.chk_axis_x)
        
        self.chk_axis_y = QCheckBox("Y")
        self.chk_axis_y.setChecked(True)
        self.chk_axis_y.setStyleSheet("color: #38bdf8; font-size: 8px; font-weight: bold;")
        self.chk_axis_y.stateChanged.connect(lambda: self.gl_widget.update())
        row2.addWidget(self.chk_axis_y)
        
        self.chk_axis_z = QCheckBox("Z")
        self.chk_axis_z.setChecked(True)
        self.chk_axis_z.setStyleSheet("color: #38bdf8; font-size: 8px; font-weight: bold;")
        self.chk_axis_z.stateChanged.connect(lambda: self.gl_widget.update())
        row2.addWidget(self.chk_axis_z)
        
        opts_layout.addLayout(row2)
        
        # Wiersz 3: Tło proceduralne i przezroczystość tła
        row3 = QHBoxLayout()
        row3.setSpacing(4)
        
        lbl_bg = QLabel("TŁO:")
        lbl_bg.setStyleSheet("color: #6272a4; font-size: 8px; font-weight: bold;")
        row3.addWidget(lbl_bg)
        
        self.combo_bg_mode = QComboBox()
        self.combo_bg_mode.addItems([
            "0. Przezroczyste (Alpha)",
            "1. Kosmos i Gwiazdy",
            "2. Matrix Rain",
            "3. Synthwave Sunset",
            "4. Zorza Kwantowa",
            "5. Tunel Hiperprzestrzenny"
        ])
        self.combo_bg_mode.setFont(create_font("Consolas", 7.5))
        self.combo_bg_mode.currentIndexChanged.connect(lambda: self.gl_widget.update())
        row3.addWidget(self.combo_bg_mode, stretch=2)
        
        self.chk_transparent_bg = QCheckBox("TRANSPARENT ALFA")
        self.chk_transparent_bg.setToolTip("100% przezroczyste tło (alfa = 0) dla podglądu pulpitu lub nakładki")
        self.chk_transparent_bg.setChecked(False)
        self.chk_transparent_bg.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold;")
        self.chk_transparent_bg.stateChanged.connect(lambda: self.gl_widget.update())
        row3.addWidget(self.chk_transparent_bg, stretch=1)
        
        opts_layout.addLayout(row3)
        layout_presets.addWidget(opts_box)
        
        # Pętla generująca 4 kompaktowe szafy rackowe (A: Warp, B: Optics, C: FX, D: Milkdrop)
        for rack in self.RACK_CONFIG:
            rack_knobs = []
            module_id = rack["id"]
            is_active = getattr(self, f"module_{module_id}_active", True)
            
            for knob_def in rack["knobs"]:
                key = knob_def["key"]
                init_val = getattr(self, f"val_{key}", knob_def["default"] / knob_def["scale"])
                init_v = int(init_val * knob_def["scale"])
                
                def make_callback(k, sc):
                    return lambda v: self.update_slider_val(k, v / sc)
                    
                slider_container = self.create_slider(
                    knob_def["min"],
                    knob_def["max"],
                    init_v,
                    knob_def["label"],
                    make_callback(key, knob_def["scale"]),
                    decimals=knob_def["decimals"],
                    unit=knob_def["unit"]
                )
                rack_knobs.append(slider_container)
                setattr(self, f"slider_{key}", slider_container)
                
            def make_toggle_callback(m_id):
                def callback(active):
                    setattr(self, f"module_{m_id}_active", active)
                    self.gl_widget.update()
                return callback
                
            rack_widget = self.create_rack(
                rack["title"],
                is_active,
                rack_knobs,
                make_toggle_callback(module_id)
            )
            setattr(self, f"rack_{module_id}", rack_widget)
            layout_presets.addWidget(rack_widget)
        
        # Pasek dolny: Przycisk resetu i telemetryczny status
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(6)
        
        self.btn_reset_defaults = QPushButton("🔄 RESET USTAWIEŃ")
        self.btn_reset_defaults.setToolTip("Przywróć domyślne parametry i wartości pokręteł presetu")
        self.btn_reset_defaults.clicked.connect(self.reset_to_defaults)
        self.btn_reset_defaults.setStyleSheet("""
            QPushButton {
                background-color: #151824;
                border: 1px solid #3b4256;
                border-radius: 4px;
                color: #8892b0;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3b4256;
                color: #ffffff;
            }
        """)
        bottom_bar.addWidget(self.btn_reset_defaults, stretch=1)
        
        self.lbl_telemetry = QLabel(
            f"BTC: ${self.net_data['price']:,.0f}  •  TXs: {int(self.net_data['txs']):,}  •  Fee: {self.net_data['fee']:.0f} sat/vB"
        )
        self.lbl_telemetry.setStyleSheet("color: #00ffcc; font-family: 'Consolas'; font-size: 8px; font-weight: bold;")
        self.lbl_telemetry.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        bottom_bar.addWidget(self.lbl_telemetry, stretch=2)
        
        layout_presets.addLayout(bottom_bar)
        layout_presets.addStretch()
        
        # Przycisk wdrożenia do widgetu głównego
        self.btn_apply_main = QPushButton("🔥 WDRÓŻ SZEŚCIAN DO WIDGETU GŁÓWNEGO")
        self.btn_apply_main.setObjectName("apply_main_btn")
        self.btn_apply_main.clicked.connect(self.apply_to_main_cube)
        layout_presets.addWidget(self.btn_apply_main)
        
        # Przycisk eksportu cyfrowego stempla GFX
        self.btn_export_nft = QPushButton("🔮 GENERUJ CYFROWY STEMPEL GFX")
        self.btn_export_nft.setObjectName("export_nft_btn")
        self.btn_export_nft.clicked.connect(self.export_current_frame)
        layout_presets.addWidget(self.btn_export_nft)
        
        # Przycisk przywrócenia ustawień początkowych
        self.btn_reset_defaults = QPushButton("🔄 PRZYWRÓĆ USTAWIENIA POCZĄTKOWE")
        self.btn_reset_defaults.setObjectName("reset_defaults_btn")
        self.btn_reset_defaults.clicked.connect(self.reset_to_defaults)
        layout_presets.addWidget(self.btn_reset_defaults)
        
        self.tab_widget.addTab(tab_presets, "🔮 Presety")
        self.tab_widget.setTabToolTip(0, "Główne szafy rackowe presetu: Warp, Optyka szkła, Efekty dynamiki i Silnik Milkdrop")

        # --- KARTA 2: Zaawansowane Efekty 3D, Voxel & Cyber-Optyka ---
        tab_fx3d = QWidget()
        layout_fx3d = QVBoxLayout(tab_fx3d)
        layout_fx3d.setContentsMargins(6, 6, 6, 6)
        layout_fx3d.setSpacing(4)
        
        # Pasek Master Toggles
        fx_master_box = QFrame()
        fx_master_box.setStyleSheet("background-color: #0c0d12; border: 1px solid #232634; border-radius: 5px;")
        fx_master_layout = QHBoxLayout(fx_master_box)
        fx_master_layout.setContentsMargins(6, 4, 6, 4)
        fx_master_layout.setSpacing(6)
        
        lbl_fx_title = QLabel("🌌 MASTER 3D:")
        lbl_fx_title.setStyleSheet("color: #a78bfa; font-size: 8px; font-weight: bold; font-family: 'Consolas';")
        fx_master_layout.addWidget(lbl_fx_title)
        
        self.chk_master_voxel = QCheckBox("VOXEL")
        self.chk_master_voxel.setChecked(True)
        self.chk_master_voxel.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold;")
        self.chk_master_voxel.stateChanged.connect(lambda s: self._on_module_toggle("voxel", s == Qt.Checked))
        fx_master_layout.addWidget(self.chk_master_voxel)
        
        self.chk_master_fog = QCheckBox("FOG/RAYS")
        self.chk_master_fog.setChecked(True)
        self.chk_master_fog.setStyleSheet("color: #38bdf8; font-size: 8px; font-weight: bold;")
        self.chk_master_fog.stateChanged.connect(lambda s: self._on_module_toggle("fog", s == Qt.Checked))
        fx_master_layout.addWidget(self.chk_master_fog)
        
        self.chk_master_optics = QCheckBox("BLOOM/FLARE")
        self.chk_master_optics.setChecked(True)
        self.chk_master_optics.setStyleSheet("color: #f59e0b; font-size: 8px; font-weight: bold;")
        self.chk_master_optics.stateChanged.connect(lambda s: self._on_module_toggle("cyber_optics", s == Qt.Checked))
        fx_master_layout.addWidget(self.chk_master_optics)
        
        self.chk_master_gravity = QCheckBox("TERRAIN/GRAV")
        self.chk_master_gravity.setChecked(True)
        self.chk_master_gravity.setStyleSheet("color: #ec4899; font-size: 8px; font-weight: bold;")
        self.chk_master_gravity.stateChanged.connect(lambda s: self._on_module_toggle("gravity_terrain", s == Qt.Checked))
        fx_master_layout.addWidget(self.chk_master_gravity)
        
        self.chk_master_bg = QCheckBox("BACKGROUND")
        self.chk_master_bg.setChecked(True)
        self.chk_master_bg.setStyleSheet("color: #10b981; font-size: 8px; font-weight: bold;")
        self.chk_master_bg.stateChanged.connect(lambda s: self._on_module_toggle("background", s == Qt.Checked))
        fx_master_layout.addWidget(self.chk_master_bg)
        
        self.chk_master_kalejdo = QCheckBox("🔮 EASTER EGG (KALEJDOSKOP)")
        self.chk_master_kalejdo.setChecked(True)
        self.chk_master_kalejdo.setStyleSheet("color: #ff79c6; font-size: 8px; font-weight: bold;")
        self.chk_master_kalejdo.stateChanged.connect(lambda s: self._on_module_toggle("kalejdoskop", s == Qt.Checked))
        fx_master_layout.addWidget(self.chk_master_kalejdo)

        # Selektor Profilu Ray Tracingu
        lbl_rt_title = QLabel("🔥 RAY TRACING:")
        lbl_rt_title.setStyleSheet("color: #f97316; font-size: 8px; font-weight: bold; font-family: 'Consolas';")
        fx_master_layout.addWidget(lbl_rt_title)

        self.combo_raytrace_mode = QComboBox()
        self.combo_raytrace_mode.setStyleSheet("""
            QComboBox {
                background-color: #10121a;
                border: 1px solid #f97316;
                border-radius: 3px;
                color: #fde047;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 1px 4px;
                font-weight: bold;
            }
            QComboBox QAbstractItemView {
                background-color: #0c0d12;
                color: #ffffff;
                selection-background-color: #f97316;
            }
        """)
        self.combo_raytrace_mode.addItem("🤖 AUTO (GPU Detect)", "auto")
        self.combo_raytrace_mode.addItem("🔥 ULTRA RAY TRACE (256 st)", "ultra_rt")
        self.combo_raytrace_mode.addItem("💎 HIGH PBR (128 st)", "high")
        self.combo_raytrace_mode.addItem("⚖️ STANDARD (64 st)", "standard")
        self.combo_raytrace_mode.addItem("🔋 ECO (32 st)", "eco")

        main_app_for_rt = self.gl_widget._resolve_main_app() if hasattr(self, "gl_widget") else None
        cur_rt = "auto"
        if main_app_for_rt and hasattr(main_app_for_rt, "config"):
            cur_rt = main_app_for_rt.config.get("raytracing_mode", "auto")
        idx_rt = self.combo_raytrace_mode.findData(cur_rt)
        if idx_rt >= 0:
            self.combo_raytrace_mode.setCurrentIndex(idx_rt)

        def _on_rt_mode_changed(idx):
            mode_data = self.combo_raytrace_mode.itemData(idx) or "auto"
            app = self.gl_widget._resolve_main_app() if hasattr(self, "gl_widget") else None
            if app and hasattr(app, "config"):
                app.config.set("raytracing_mode", mode_data)
                app.config.save()
            if hasattr(self, "gl_widget"):
                self.gl_widget.update()

        self.combo_raytrace_mode.currentIndexChanged.connect(_on_rt_mode_changed)
        fx_master_layout.addWidget(self.combo_raytrace_mode)
        
        layout_fx3d.addWidget(fx_master_box)
        
        # 4 szafy rackowe dla FX 3D (E: Voxel, F: Fog, G: Optics, H: Gravity)
        for rack in self.FX3D_RACK_CONFIG:
            rack_knobs = []
            module_id = rack["id"]
            is_active = getattr(self, f"module_{module_id}_active", True)
            
            for knob_def in rack["knobs"]:
                key = knob_def["key"]
                init_val = getattr(self, f"val_{key}", knob_def["default"] / knob_def["scale"])
                init_v = int(init_val * knob_def["scale"])
                
                def make_callback(k, sc):
                    return lambda v: self.update_slider_val(k, v / sc)
                    
                slider_container = self.create_slider(
                    knob_def["min"],
                    knob_def["max"],
                    init_v,
                    knob_def["label"],
                    make_callback(key, knob_def["scale"]),
                    decimals=knob_def["decimals"],
                    unit=knob_def["unit"]
                )
                rack_knobs.append(slider_container)
                setattr(self, f"slider_{key}", slider_container)
                
            def make_toggle_callback(m_id):
                def callback(active):
                    setattr(self, f"module_{m_id}_active", active)
                    self.gl_widget.update()
                return callback
                
            rack_widget = self.create_rack(
                rack["title"],
                is_active,
                rack_knobs,
                make_toggle_callback(module_id)
            )
            setattr(self, f"rack_{module_id}", rack_widget)
            layout_fx3d.addWidget(rack_widget)
            
        # Pasek dolny FX 3D
        fx_bottom_bar = QHBoxLayout()
        self.btn_reset_fx3d = QPushButton("🔄 RESET EFEKTÓW 3D")
        self.btn_reset_fx3d.setToolTip("Zresetuj wszystkie efekty 3D, voxel i optykę do stanu początkowego")
        self.btn_reset_fx3d.clicked.connect(self.reset_fx3d_to_defaults)
        self.btn_reset_fx3d.setStyleSheet("""
            QPushButton {
                background-color: #151824;
                border: 1px solid #3b4256;
                border-radius: 4px;
                color: #8892b0;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3b4256;
                color: #ffffff;
            }
        """)
        fx_bottom_bar.addWidget(self.btn_reset_fx3d, stretch=1)
        
        lbl_gpu_status = QLabel("⚡ 60 FPS • GPU 3D RAYMARCH")
        lbl_gpu_status.setStyleSheet("color: #a78bfa; font-family: 'Consolas'; font-size: 8px; font-weight: bold;")
        lbl_gpu_status.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        fx_bottom_bar.addWidget(lbl_gpu_status, stretch=2)
        
        layout_fx3d.addLayout(fx_bottom_bar)
        layout_fx3d.addStretch()
        
        self.tab_widget.addTab(tab_fx3d, "🌌 FX 3D")
        self.tab_widget.setTabToolTip(1, "Zaawansowane efekty 3D: Voxel, Światło wolumetryczne, Flary anamorficzne, Soczewka grawitacyjna i Horyzont Synthwave")
        
        # --- KARTA 3: Edytor GLSL w czasie rzeczywistym ---
        tab_editor = QWidget()
        layout_editor = QVBoxLayout(tab_editor)
        layout_editor.setContentsMargins(6, 6, 6, 6)
        layout_editor.setSpacing(4)
        
        # Górny pasek narzędziowy edytora: Ergonomia i czcionka
        editor_toolbar = QFrame()
        editor_toolbar.setStyleSheet("background-color: #0c0d12; border: 1px solid #232634; border-radius: 4px; padding: 2px;")
        ed_tool_layout = QHBoxLayout(editor_toolbar)
        ed_tool_layout.setContentsMargins(6, 3, 6, 3)
        ed_tool_layout.setSpacing(6)
        
        lbl_ed_title = QLabel("✍ KOD GLSL (60 FPS):")
        lbl_ed_title.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold; font-family: 'Consolas';")
        ed_tool_layout.addWidget(lbl_ed_title)
        
        # Skalowanie czcionki
        lbl_f_ed = QLabel("CZCIONKA:")
        lbl_f_ed.setStyleSheet("color: #64748b; font-size: 8px; font-weight: bold;")
        ed_tool_layout.addWidget(lbl_f_ed)
        
        btn_ed_f_dec = QPushButton("A-")
        btn_ed_f_dec.setFixedSize(18, 16)
        btn_ed_f_dec.clicked.connect(self._editor_dec_font)
        btn_ed_f_dec.setStyleSheet("QPushButton { background-color: #1e293b; color: #f8f8f2; border: 1px solid #334155; border-radius: 2px; font-weight: bold; font-size: 7.5px; } QPushButton:hover { background-color: #334155; }")
        ed_tool_layout.addWidget(btn_ed_f_dec)
        
        self.lbl_editor_font_size = QLabel("8pt")
        self.lbl_editor_font_size.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold; min-width: 20px;")
        self.lbl_editor_font_size.setAlignment(Qt.AlignCenter)
        ed_tool_layout.addWidget(self.lbl_editor_font_size)
        
        btn_ed_f_inc = QPushButton("A+")
        btn_ed_f_inc.setFixedSize(18, 16)
        btn_ed_f_inc.clicked.connect(self._editor_inc_font)
        btn_ed_f_inc.setStyleSheet("QPushButton { background-color: #1e293b; color: #f8f8f2; border: 1px solid #334155; border-radius: 2px; font-weight: bold; font-size: 7.5px; } QPushButton:hover { background-color: #334155; }")
        ed_tool_layout.addWidget(btn_ed_f_inc)
        
        # Zawijanie wierszy
        self.chk_word_wrap = QCheckBox("WRAP")
        self.chk_word_wrap.setToolTip("Włącz / wyłącz zawijanie długich wierszy kodu")
        self.chk_word_wrap.setChecked(False)
        self.chk_word_wrap.setStyleSheet("color: #8892b0; font-size: 8px; font-weight: bold;")
        self.chk_word_wrap.toggled.connect(self._toggle_word_wrap)
        ed_tool_layout.addWidget(self.chk_word_wrap)
        
        ed_tool_layout.addStretch()
        
        # Opcja kompilacji na żywo w czasie rzeczywistym
        self.chk_live_reload = QCheckBox("⚡ LIVE RELOAD")
        self.chk_live_reload.setChecked(True)
        self.chk_live_reload.setStyleSheet("color: #00ffcc; font-size: 8px; font-weight: bold;")
        self.chk_live_reload.setToolTip("Automatycznie kompiluje kod 200 ms po zaprzestaniu pisania (bez przerywania 60 FPS)")
        ed_tool_layout.addWidget(self.chk_live_reload)
        
        layout_editor.addWidget(editor_toolbar)
        
        self.code_edit = CyberCodeEditor()
        self.code_edit.setFont(create_font("Consolas", 8.5))
        self.code_edit.setPlainText(PRESETS["1. Cyber Hologram"])
        self.code_edit.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.code_edit.setStyleSheet("""
            QPlainTextEdit {
                background-color: #050a12;
                color: #e2e8f0;
                border: 1px solid #1e293b;
                border-radius: 5px;
                padding: 4px;
                selection-background-color: #00ffcc;
                selection-color: #000000;
            }
        """)
        
        # Cień jak w HUD watermark (HUD watermark drop shadow)
        shadow_code = QGraphicsDropShadowEffect(self.code_edit)
        shadow_code.setBlurRadius(16)
        shadow_code.setColor(QColor(0, 0, 0, 230))
        shadow_code.setOffset(2.0, 2.5)
        self.code_edit.setGraphicsEffect(shadow_code)
        
        # GLSL Syntax Highlighter
        self.highlighter = GLSLHighlighter(self.code_edit.document())
        
        layout_editor.addWidget(self.code_edit)
        
        # Debounce timer dla kompilacji w czasie rzeczywistym
        self.live_reload_timer = QTimer(self)
        self.live_reload_timer.setSingleShot(True)
        self.live_reload_timer.setInterval(200)
        self.live_reload_timer.timeout.connect(self._trigger_live_compile)
        self.code_edit.textChanged.connect(self._on_code_text_changed)
        
        # Przyciski akcji
        btn_action_row = QHBoxLayout()
        btn_action_row.setSpacing(6)
        
        btn_compile = QPushButton("⚡ KOMPILUJ I ZASTOSUJ")
        btn_compile.setToolTip("Skompiluj i natychmiast zastosuj wprowadzony kod GLSL na żywo")
        btn_compile.clicked.connect(self.on_compile_clicked)
        btn_compile.setStyleSheet("""
            QPushButton {
                background-color: #101b2b;
                border: 1px solid #00ffcc;
                border-radius: 4px;
                color: #00ffcc;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #00ffcc;
                color: #000000;
            }
        """)
        btn_action_row.addWidget(btn_compile, stretch=2)
        
        btn_save_ed = QPushButton("💾 ZAPISZ PRESET")
        btn_save_ed.setToolTip("Zapisz bieżący kod GLSL i ustawienia jako autorski preset")
        btn_save_ed.clicked.connect(self.save_current_parameters_preset)
        btn_save_ed.setStyleSheet("""
            QPushButton {
                background-color: #1e1b4b;
                border: 1px solid #a78bfa;
                border-radius: 4px;
                color: #a78bfa;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #a78bfa;
                color: #000000;
            }
        """)
        btn_action_row.addWidget(btn_save_ed, stretch=1)
        
        btn_reset = QPushButton("↩ RESET KODU")
        btn_reset.setToolTip("Przywróć oryginalny kod wybranego presetu")
        btn_reset.clicked.connect(self.on_reset_clicked)
        btn_reset.setStyleSheet("""
            QPushButton {
                background-color: #151824;
                border: 1px solid #3b4256;
                border-radius: 4px;
                color: #8892b0;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3b4256;
                color: #ffffff;
            }
        """)
        btn_action_row.addWidget(btn_reset, stretch=1)
        layout_editor.addLayout(btn_action_row)
        
        # Konsola logów kompilacji
        lbl_console_title = QLabel("KONSOLA LOGÓW GPU:")
        lbl_console_title.setStyleSheet("color: #64748b; font-size: 8px; font-weight: bold;")
        layout_editor.addWidget(lbl_console_title)
        
        self.txt_console = QPlainTextEdit()
        self.txt_console.setFixedHeight(48)
        self.txt_console.setReadOnly(True)
        self.txt_console.setFont(create_font("Consolas", 8, bold=True))
        self.txt_console.setPlainText("Status: OK - Shader uruchomiony pomyślnie (60 FPS).")
        self.txt_console.setStyleSheet("""
            QPlainTextEdit {
                background-color: #070c16;
                color: #00ffcc;
                font-family: 'Consolas';
                font-size: 8.5px;
                font-weight: bold;
                border: 1px solid #1e293b;
                border-radius: 4px;
                padding: 4px;
            }
        """)
        
        shadow_console = QGraphicsDropShadowEffect(self.txt_console)
        shadow_console.setBlurRadius(12)
        shadow_console.setColor(QColor(0, 0, 0, 210))
        shadow_console.setOffset(1.5, 2.0)
        self.txt_console.setGraphicsEffect(shadow_console)
        
        layout_editor.addWidget(self.txt_console)
        
        self.tab_widget.addTab(tab_editor, "✍ Edytor")
        
        # --- KARTA 3: Krosownica Modulacji (Modular Matrix Patchbay) ---
        tab_patchbay = QWidget()
        layout_patchbay = QVBoxLayout(tab_patchbay)
        layout_patchbay.setSpacing(6)
        layout_patchbay.setContentsMargins(8, 8, 8, 8)
        
        lbl_mat_title = QLabel("🎛 MATRYCA MODULACJI SYNTEZATORA GFX (EMS VCS3 / MATRIXBRUTE):")
        lbl_mat_title.setStyleSheet("color: #00ffcc; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
        lbl_mat_title.setWordWrap(True)
        layout_patchbay.addWidget(lbl_mat_title)
        
        desc_lbl = QLabel("Wybierz komórkę na skrzyżowaniu parametru i źródła, a następnie ustaw głębokość pokrętłem M-DEPTH poniżej:")
        desc_lbl.setStyleSheet("color: #94a3b8; font-size: 7.5px; font-family: 'Consolas';")
        desc_lbl.setWordWrap(True)
        layout_patchbay.addWidget(desc_lbl)
        
        # Sources list for horizontal headers (columns)
        self.sources_list = [
            "LFO 1 (Sin)",
            "LFO 2 (Piła)",
            "LFO 3 (Trój)",
            "Szum (Rnd)",
            "Cena BTC",
            "Opłaty (Fee)",
            "Transakcje",
            "Audio: Bass",
            "Audio: Mid",
            "Audio: Treble",
            "Audio: Env"
        ]
        
        # Canonical names for internal mapping
        self.canonical_sources = [
            "LFO 1 (Sinus)",
            "LFO 2 (Piła/Sawtooth)",
            "LFO 3 (Trójkąt)",
            "Szum Losowy (Noise)",
            "Metryka: Cena BTC",
            "Metryka: Opłaty (Fee)",
            "Metryka: Transakcje",
            "Audio: Niskie / Stopa (Bass)",
            "Audio: Średnie (Mid Range)",
            "Audio: Wysokie / Sopran (Treble)",
            "Audio: Całość (Audio Envelope)"
        ]

        # Destinations list for vertical headers (rows)
        self.destinations_list = [label for _key, label in self.MODULATION_DESTINATIONS]
        
        self.matrix_table = ModulationTableWidget(len(self.destinations_list), len(self.sources_list), self)
        self.matrix_table.setHorizontalHeaderLabels(self.sources_list)
        self.matrix_table.setVerticalHeaderLabels(self.destinations_list)
        self.matrix_table.setFont(create_font("Consolas", 7))
        
        # Vertical header right alignment and font (compressed to 60px)
        self.matrix_table.verticalHeader().setDefaultAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.matrix_table.verticalHeader().setFont(create_font("Consolas", 6.2, bold=True))
        self.matrix_table.verticalHeader().setDefaultSectionSize(22)
        self.matrix_table.verticalHeader().setFixedWidth(60)
        
        # Styling table with 3D Matrix borders
        self.matrix_table.setStyleSheet("""
            QTableWidget {
                background-color: #0c0d12;
                color: #f8f8f2;
                gridline-color: #1e2029;
                border: 1px solid #333644;
                border-radius: 4px;
            }
            QHeaderView {
                background-color: #0c0d12;
                border: none;
            }
            QHeaderView::section:vertical {
                background-color: #15161f;
                color: #00ffcc;
                padding-right: 4px;
                font-size: 6.2px;
                font-family: 'Consolas';
                font-weight: bold;
                border: 1px solid #1e2029;
            }
            QTableWidget QTableCornerButton::section {
                background-color: #15161f;
                border: 1px solid #1e2029;
            }
            QTableWidget::item:selected {
                background-color: transparent;
            }
        """)
        
        # Populate table with 0%
        for r in range(len(self.destinations_list)):
            for c in range(len(self.sources_list)):
                item = QTableWidgetItem("0%")
                item.setTextAlignment(Qt.AlignCenter)
                self.matrix_table.setItem(r, c, item)
                
        # Set column width and row height so all 11 columns and 17 rows fit perfectly
        self.matrix_table.horizontalHeader().setDefaultSectionSize(35)
        self.matrix_table.horizontalHeader().setFixedHeight(60)
        self.matrix_table.setFixedSize(60 + 11 * 35 + 2, 60 + 17 * 22 + 2)
        
        layout_patchbay.addWidget(self.matrix_table)

        # ── Przycisk losowania krosownicy (sesja /8888) ──
        from PyQt5.QtWidgets import QPushButton as _QPushButton
        btn_rnd_matrix = _QPushButton("🎲 Losuj Krosownicę")
        btn_rnd_matrix.setToolTip(
            "Losuje wartości modulacji w macierzy (15% komórek na losową siłę).\n"
            "Kliknij ponownie dla nowego zestawu. Zapisuje do configu.")
        btn_rnd_matrix.setStyleSheet(
            "QPushButton { background-color: #1a1028; border: 1px solid #ff3bd4;"
            " border-radius: 4px; color: #ff3bd4; font-size: 8px; font-family: 'Consolas';"
            " padding: 4px 8px; font-weight: bold; }"
            "QPushButton:hover { background-color: #ff3bd4; color: #000000; }")
        btn_rnd_matrix.clicked.connect(self.randomize_matrix_patches)
        layout_patchbay.addWidget(btn_rnd_matrix)
        
        # Bottom controls for selected connection
        ctrl_layout = QHBoxLayout()
        self.lbl_selected_conn = QLabel("Połączenie: Wybierz komórkę...")
        self.lbl_selected_conn.setStyleSheet("color: #00ffcc; font-size: 8.5px; font-family: 'Consolas'; font-weight: bold;")
        self.lbl_selected_conn.setWordWrap(True)
        ctrl_layout.addWidget(self.lbl_selected_conn, stretch=3)
        
        # Slider for depth
        self.matrix_depth_knob = AnalogKnob(label="M-DEPTH", min_val=-100, max_val=100, decimals=0, unit="%")
        self.matrix_depth_knob.setValue(0)
        self.matrix_depth_knob.setEnabled(False)
        ctrl_layout.addWidget(self.matrix_depth_knob, stretch=1)
        
        layout_patchbay.addLayout(ctrl_layout)
        
        # Connect table selection to slider
        def on_cell_selected():
            row = self.matrix_table.currentRow()
            col = self.matrix_table.currentColumn()
            if row >= 0 and col >= 0:
                dst = self.destinations_list[row]
                src = self.sources_list[col]
                self.lbl_selected_conn.setText(f"{src} ➔ {dst}")
                self.matrix_depth_knob.setEnabled(True)
                
                # Get current value from item
                item = self.matrix_table.item(row, col)
                if item:
                    try:
                        val = int(item.text().replace("%", ""))
                        # Block signals to avoid feedback loop
                        self.matrix_depth_knob.blockSignals(True)
                        self.matrix_depth_knob.setValue(val)
                        self.matrix_depth_knob.blockSignals(False)
                    except ValueError:
                        pass
                self.matrix_table.viewport().update()
        
        self.matrix_table.currentCellChanged.connect(on_cell_selected)
        
        # Connect slider to table item
        def on_depth_changed(val):
            row = self.matrix_table.currentRow()
            col = self.matrix_table.currentColumn()
            if row >= 0 and col >= 0:
                item = self.matrix_table.item(row, col)
                if item:
                    item.setText(f"{val}%")
                self.matrix_table.viewport().update()
                self.gl_widget.update()
                
        self.matrix_depth_knob.valueChanged.connect(on_depth_changed)
        
        # Reset matrix button
        btn_layout = QHBoxLayout()
        btn_reset_matrix = QPushButton("WYCZYŚĆ MATRYCĘ (RESET)")
        btn_reset_matrix.setFont(create_font("Consolas", 8, bold=True))
        btn_reset_matrix.setStyleSheet("""
            QPushButton {
                background-color: #282a36;
                color: #ff5555;
                border: 1px solid #ff5555;
                border-radius: 4px;
                padding: 4px;
            }
            QPushButton:hover {
                background-color: #ff5555;
                color: #000;
            }
        """)
        
        def reset_matrix():
            for r in range(self.matrix_table.rowCount()):
                for c in range(self.matrix_table.columnCount()):
                    item = self.matrix_table.item(r, c)
                    if item:
                        item.setText("0%")
            self.matrix_depth_knob.setValue(0)
            self.matrix_table.viewport().update()
            self.gl_widget.update()
            
        btn_reset_matrix.clicked.connect(reset_matrix)
        btn_layout.addWidget(btn_reset_matrix)
        layout_patchbay.addWidget(btn_reset_matrix)
        
        # Load saved patches from config if present
        if self.parent_window and hasattr(self.parent_window, "config"):
            cfg = self.parent_window.config
            saved_patches = cfg.get("shader_cube_matrix_patches", [])
            for src, dst_key, val in saved_patches:
                try:
                    src_idx = -1
                    for c, c_src in enumerate(self.canonical_sources):
                        if c_src == src:
                            src_idx = c
                            break
                    
                    dst_idx = -1
                    for r, (d_key, _dst_display) in enumerate(self.MODULATION_DESTINATIONS):
                        if d_key == dst_key:
                            dst_idx = r
                            break
                            
                    if src_idx >= 0 and dst_idx >= 0:
                        item = self.matrix_table.item(dst_idx, src_idx)
                        if item:
                            val_pct = int(val * 100)
                            item.setText(f"{val_pct}%")
                except Exception as load_err:
                    import logging
                    logging.warning(f"Error loading matrix patch: {load_err}")
            self.matrix_table.viewport().update()

        self.tab_widget.addTab(tab_patchbay, "🎛 Krosownica")
        
        # --- KARTA 4: PALETA KOLORÓW ---
        tab_palette = QWidget()
        layout_palette = QVBoxLayout(tab_palette)
        layout_palette.setSpacing(10)
        layout_palette.setContentsMargins(10, 10, 10, 10)
        
        layout_palette.addWidget(QLabel("BUDOWANIE WŁASNEJ PALETY KOLORÓW GFX:"))
        desc_pal = QLabel("Definiuj 3 kolory bazowe gradientu shadera.\nKolory cyklicznie interpolują się w czasie, reagując na audio.")
        desc_pal.setStyleSheet("color: #718096; font-size: 9px;")
        desc_pal.setWordWrap(True)
        layout_palette.addWidget(desc_pal)
        
        self.chk_palette_active = QCheckBox("AKTYWUJ WŁASNĄ PALETĘ (NADPISZ MOTYW)")
        self.chk_palette_active.setChecked(self.palette_custom_active)
        self.chk_palette_active.setStyleSheet("color: #00ffcc; font-size: 10px; font-weight: bold;")
        def on_palette_toggle(state):
            self.palette_custom_active = (state == Qt.Checked)
            self.gl_widget.update()
        self.chk_palette_active.stateChanged.connect(on_palette_toggle)
        layout_palette.addWidget(self.chk_palette_active)
        
        # 3 Color pickers
        colors_layout = QHBoxLayout()
        colors_layout.setSpacing(12)
        
        def make_color_btn(label_text, attr_name, default_hex):
            frame = QWidget()
            fl = QVBoxLayout(frame)
            fl.setContentsMargins(0, 0, 0, 0)
            fl.setSpacing(4)
            
            lbl = QLabel(label_text)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("color: #a0aec0; font-size: 9px; font-weight: bold;")
            fl.addWidget(lbl)
            
            btn = QPushButton()
            btn.setFixedSize(80, 80)
            current_color = getattr(self, attr_name, default_hex)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {current_color};
                    border: 3px solid #44475a;
                    border-radius: 12px;
                }}
                QPushButton:hover {{
                    border-color: #00ffcc;
                }}
            """)
            
            hex_lbl = QLabel(current_color)
            hex_lbl.setAlignment(Qt.AlignCenter)
            hex_lbl.setStyleSheet("color: #6272a4; font-size: 8px; font-family: 'Consolas';")
            fl.addWidget(hex_lbl)
            
            def pick_color():
                from PyQt5.QtWidgets import QColorDialog
                c = QColorDialog.getColor(QColor(getattr(self, attr_name)), self, f"Wybierz {label_text}")
                if c.isValid():
                    setattr(self, attr_name, c.name())
                    btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {c.name()};
                            border: 3px solid #44475a;
                            border-radius: 12px;
                        }}
                        QPushButton:hover {{
                            border-color: #00ffcc;
                        }}
                    """)
                    hex_lbl.setText(c.name())
                    self.gl_widget.update()
            
            btn.clicked.connect(pick_color)
            fl.addWidget(btn)
            return frame
            
        colors_layout.addWidget(make_color_btn("KOLOR A\n(START)", "palette_color_a", "#00ffd4"))
        colors_layout.addWidget(make_color_btn("KOLOR B\n(ŚRODEK)", "palette_color_b", "#ff007f"))
        colors_layout.addWidget(make_color_btn("KOLOR C\n(KONIEC)", "palette_color_c", "#39ff14"))
        layout_palette.addLayout(colors_layout)
        
        # Cycle speed knob
        layout_palette.addWidget(QLabel("PRĘDKOŚĆ CYKLOWANIA PALETY:"))
        self.slider_palette_speed = AnalogKnob(label="Cycle Speed", min_val=1, max_val=500, decimals=1, unit="x")
        self.slider_palette_speed.setValue(int(self.palette_cycle_speed * 100))
        def on_cycle_speed(v):
            self.palette_cycle_speed = v / 100.0
            self.gl_widget.update()
        self.slider_palette_speed.valueChanged.connect(on_cycle_speed)
        layout_palette.addWidget(self.slider_palette_speed, alignment=Qt.AlignCenter)
        
        # Gradient preview
        self.lbl_gradient_preview = QLabel()
        self.lbl_gradient_preview.setFixedHeight(40)
        self.lbl_gradient_preview.setStyleSheet(f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {self.palette_color_a},
                stop:0.5 {self.palette_color_b},
                stop:1 {self.palette_color_c});
            border: 2px solid #282a36;
            border-radius: 6px;
        """)
        layout_palette.addWidget(self.lbl_gradient_preview)
        
        layout_palette.addStretch()
        self.tab_widget.addTab(tab_palette, "🎨 Paleta")
        
        # --- KARTA 5: ROTACJA PRESETÓW ---
        tab_rotation = QWidget()
        tab_rotation.setObjectName("tab_rotation")
        tab_rotation.setStyleSheet("""
            QWidget#tab_rotation {
                background-color: #0d0f16;
            }
            QScrollArea {
                background-color: #0d0f16;
                border: none;
            }
            QWidget#rot_content {
                background-color: #0d0f16;
            }
            QGroupBox {
                background-color: #121622;
                border: 1px solid #1f2737;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                background-color: #0d0f16;
            }
            QLabel {
                background: transparent;
            }
            QCheckBox {
                color: #cbd5e1;
                font-size: 9px;
                background: transparent;
                spacing: 6px;
            }
            QCheckBox::indicator {
                width: 13px;
                height: 13px;
                border: 1px solid #38bdf8;
                border-radius: 3px;
                background-color: #0a0d14;
            }
            QCheckBox::indicator:checked {
                background-color: #00d4ff;
                border-color: #00ffcc;
            }
            QSlider::groove:horizontal {
                height: 4px;
                background: #1a202c;
                border-radius: 2px;
            }
            QSlider::sub-page:horizontal {
                background: #00d4ff;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                background: #00ffcc;
                border: 1px solid #ffffff;
                width: 12px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 6px;
            }
            QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #161b26;
                color: #00ffcc;
                border: 1px solid #283548;
                border-radius: 3px;
                padding: 2px 4px;
                font-family: 'Consolas';
            }
            QComboBox QAbstractItemView {
                background-color: #10141d;
                color: #f8f8f2;
                selection-background-color: #1e293b;
                selection-color: #00ffcc;
                border: 1px solid #38bdf8;
            }
        """)
        layout_rotation = QVBoxLayout(tab_rotation)
        layout_rotation.setSpacing(4)
        layout_rotation.setContentsMargins(4, 4, 4, 4)
        
        # Scroll area wewnątrz karty rotacji, aby wszystko mieściło się idealnie
        scroll_rot = QScrollArea()
        scroll_rot.setWidgetResizable(True)
        scroll_rot.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_rot.setStyleSheet("QScrollArea { border: none; background: #0d0f16; }")
        
        rot_content = QWidget()
        rot_content.setObjectName("rot_content")
        l_rot_inner = QVBoxLayout(rot_content)
        l_rot_inner.setSpacing(6)
        l_rot_inner.setContentsMargins(2, 2, 2, 2)
        
        # 1. GŁÓWNE PRZEŁĄCZNIKI (MASTER TOGGLES)
        grp_master = QGroupBox("🎛️ INTEGRACJA I TRYBY WIDGETU")
        grp_master.setStyleSheet("""
            QGroupBox {
                color: #00d4ff;
                font-weight: bold;
                font-size: 9.5px;
                border: 1px solid #1f2737;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                background-color: #121622;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                background-color: #0d0f16;
            }
        """)
        l_master = QVBoxLayout(grp_master)
        l_master.setSpacing(5)
        
        self.cb_audio_rotation_active = QCheckBox("🔄 Automatyczna rotacja presetów (Audio-Sync)")
        self.cb_audio_rotation_active.setStyleSheet("color: #50fa7b; font-weight: bold; font-size: 9.5px;")
        if self.parent_window and hasattr(self.parent_window, "config"):
            self.cb_audio_rotation_active.setChecked(self.parent_window.config.get("audio_rotation_enabled", False))
        
        def on_toggle_rot(checked):
            if self.parent_window and hasattr(self.parent_window, "toggle_audio_rotation"):
                self.parent_window.toggle_audio_rotation(checked)
        self.cb_audio_rotation_active.toggled.connect(on_toggle_rot)
        l_master.addWidget(self.cb_audio_rotation_active)
        
        # Wybór trybu wizualizatora dla Płytki 3D (LCD / BG SHADER / DUAL 3D)
        h_pm = QHBoxLayout()
        lbl_pm = QLabel("TRYB PŁYTKI 3D:")
        lbl_pm.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.combo_plate_mode = QComboBox()
        self.combo_plate_mode.addItem("🖥️ Klasyczne Szkło LCD (Czyste tło)", "classic")
        self.combo_plate_mode.addItem("🌌 Shader w tle (Wklejony w płytkę)", "shader_bg")
        self.combo_plate_mode.addItem("💎 DUAL: Płytka LCD + Obrotowy Moduł 3D", "dual_3d")
        self.combo_plate_mode.setFont(create_font("Consolas", 8))
        
        cur_v_mode = "classic"
        if self.parent_window and hasattr(self.parent_window, "config"):
            cfg = self.parent_window.config
            if cfg.get("glass_plate_dual_companion", False):
                cur_v_mode = "dual_3d"
            elif cfg.get("glass_plate_shader_bg_enabled", False):
                cur_v_mode = "shader_bg"
            else:
                cur_v_mode = cfg.get("glass_plate_visual_mode", "classic")
        idx_pm = self.combo_plate_mode.findData(cur_v_mode)
        if idx_pm >= 0:
            self.combo_plate_mode.setCurrentIndex(idx_pm)
            
        def on_plate_mode_changed(idx):
            mode_data = self.combo_plate_mode.itemData(idx)
            if self.parent_window and hasattr(self.parent_window, "config"):
                cfg = self.parent_window.config
                cfg.set("glass_plate_visual_mode", mode_data)
                if mode_data == "classic":
                    cfg.set("glass_plate_shader_bg_enabled", False)
                    cfg.set("glass_plate_dual_companion", False)
                    if hasattr(self.parent_window, "toggle_floating_companion"):
                        self.parent_window.toggle_floating_companion(False)
                elif mode_data == "shader_bg":
                    cfg.set("glass_plate_shader_bg_enabled", True)
                    cfg.set("glass_plate_dual_companion", False)
                    if hasattr(self.parent_window, "toggle_floating_companion"):
                        self.parent_window.toggle_floating_companion(False)
                elif mode_data == "dual_3d":
                    cfg.set("glass_plate_shader_bg_enabled", False)
                    cfg.set("glass_plate_dual_companion", True)
                    if hasattr(self.parent_window, "toggle_floating_companion"):
                        self.parent_window.toggle_floating_companion(True)
                cfg.save()
                if hasattr(self.parent_window, "canvas_widget"):
                    self.parent_window.canvas_widget.update()
        self.combo_plate_mode.currentIndexChanged.connect(on_plate_mode_changed)
        
        h_pm.addWidget(lbl_pm)
        h_pm.addWidget(self.combo_plate_mode, 1)
        l_master.addLayout(h_pm)
        
        class _GlassBgWrapper:
            def __init__(self, combo):
                self._combo = combo
            def isChecked(self):
                return self._combo.currentData() == "shader_bg"
            def setChecked(self, checked):
                idx = self._combo.findData("shader_bg" if checked else "classic")
                if idx >= 0:
                    self._combo.setCurrentIndex(idx)
        self.cb_glass_plate_bg = _GlassBgWrapper(self.combo_plate_mode)
        
        # Suwak przezroczystości tła dla Płytki 3D
        h_op = QHBoxLayout()
        lbl_op_title = QLabel("Przezroczystość tła shadera:")
        lbl_op_title.setStyleSheet("color: #a0aec0; font-size: 8.5px;")
        self.slider_glass_op = QSlider(Qt.Horizontal)
        self.slider_glass_op.setRange(5, 100)
        cur_op = 40
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_op = int(self.parent_window.config.get("glass_plate_shader_opacity", 40))
        self.slider_glass_op.setValue(cur_op)
        self.lbl_glass_op_val = QLabel(f"{cur_op}%")
        self.lbl_glass_op_val.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 9.5px;")
        
        def on_glass_op_changed(val):
            self.lbl_glass_op_val.setText(f"{val}%")
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("glass_plate_shader_opacity", val)
                self.parent_window.config.save()
                if hasattr(self.parent_window, "canvas_widget"):
                    self.parent_window.canvas_widget.update()
        self.slider_glass_op.valueChanged.connect(on_glass_op_changed)
        
        h_op.addWidget(lbl_op_title)
        h_op.addWidget(self.slider_glass_op, 1)
        h_op.addWidget(self.lbl_glass_op_val)
        l_master.addLayout(h_op)
        
        l_rot_inner.addWidget(grp_master)
        
        # 2. PARAMETRY CZASOWE I TRYBY PRZEJŚCIA
        grp_timing = QGroupBox("⏱️ TRYBY ROTACJI I SPOSOBY PRZEJŚCIA GFX")
        grp_timing.setStyleSheet("""
            QGroupBox {
                color: #ff79c6;
                font-weight: bold;
                font-size: 9.5px;
                border: 1px solid #1f2737;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                background-color: #121622;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                background-color: #0d0f16;
            }
        """)
        grid_timing = QGridLayout(grp_timing)
        grid_timing.setSpacing(4)
        
        # Tryb rotacji
        lbl_mode = QLabel("TRYB ROTACJI:")
        lbl_mode.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.combo_rotation_mode = QComboBox()
        self.combo_rotation_mode.addItem("➡️ Sekwencyjny (Po kolei)", "sequential")
        self.combo_rotation_mode.addItem("🎲 Losowy (Shuffle)", "random")
        self.combo_rotation_mode.addItem("🥁 Beat Sync (W rytm basu)", "beat_sync")
        self.combo_rotation_mode.addItem("🧠 Epistemiczny (ECM/Blok)", "epistemic_ecm")
        self.combo_rotation_mode.setFont(create_font("Consolas", 8))
        self.combo_rotation_mode.setStyleSheet("background-color: #1a1b24; color: #f8f8f2; border: 1px solid #44475a; border-radius: 3px; padding: 2px;")
        
        if self.parent_window and hasattr(self.parent_window, "config"):
            saved_mode = self.parent_window.config.get("preset_rotation_mode", "sequential")
            idx = self.combo_rotation_mode.findData(saved_mode)
            if idx >= 0:
                self.combo_rotation_mode.setCurrentIndex(idx)
        
        def on_rot_mode_changed(idx):
            mode_data = self.combo_rotation_mode.itemData(idx)
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("preset_rotation_mode", mode_data)
                self.parent_window.config.save()
        self.combo_rotation_mode.currentIndexChanged.connect(on_rot_mode_changed)
        
        grid_timing.addWidget(lbl_mode, 0, 0)
        grid_timing.addWidget(self.combo_rotation_mode, 0, 1)
        
        # Czas zmiany presetu (Interwał w sekundach)
        lbl_interval = QLabel("CZAS ZMIANY:")
        lbl_interval.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(3, 300)
        self.spin_interval.setSuffix(" sek.")
        self.spin_interval.setFont(create_font("Consolas", 8))
        self.spin_interval.setStyleSheet("background-color: #1a1b24; color: #50fa7b; border: 1px solid #44475a; border-radius: 3px;")
        
        cur_interval = 12
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_interval = int(self.parent_window.config.get("preset_rotation_interval", 12.0))
        self.spin_interval.setValue(cur_interval)
        
        def on_interval_changed(v):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("preset_rotation_interval", float(v))
                self.parent_window.config.save()
        self.spin_interval.valueChanged.connect(on_interval_changed)
        
        grid_timing.addWidget(lbl_interval, 1, 0)
        grid_timing.addWidget(self.spin_interval, 1, 1)
        
        # Sposób przejścia (Transition Shader FX)
        lbl_trans = QLabel("PRZEJŚCIE GFX:")
        lbl_trans.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.combo_transition_type = QComboBox()
        transitions_list = [
            ("🎲 Losowe przejście (Random FX)", "random_all"),
            ("🌀 Cyklicznie wszystkie (Cycle All)", "cycle_all"),
            ("✨ Alpha Crossfade (Przenikanie)", "crossfade"),
            ("⚡ Matrix Glitch (Cyber Cięcie)", "glitch"),
            ("🎯 Prism Iris (Rozszerzenie)", "iris_radial"),
            ("🌀 Liquid Vortex (Wir)", "vortex"),
            ("🚀 Zoom Pulse Warp (Tunel)", "zoom_pulse"),
            ("🌊 Wave Ripple (Fale)", "wave_ripple"),
            ("🌫️ Noise Dissolve (Rozpad)", "noise_dissolve"),
            ("◀️ Wipe Left (Kurtyna w lewo)", "wipe_left"),
            ("▶️ Wipe Right (Kurtyna w prawo)", "wipe_right"),
            ("🔼 Wipe Up (Kurtyna w górę)", "wipe_up"),
            ("🔽 Wipe Down (Kurtyna w dół)", "wipe_down"),
            ("💥 Bloom Flash (Błysk)", "light_bloom"),
            ("👾 Pixel Mosaic (Mozaika)", "mosaic_pixel"),
            ("🌌 Spiral Galaxy (Skręt)", "spiral_galaxy"),
            ("⚡ Instant Cut (Cięcie)", "instant")
        ]
        for t_label, t_key in transitions_list:
            self.combo_transition_type.addItem(t_label, t_key)
        self.combo_transition_type.setFont(create_font("Consolas", 8))
        self.combo_transition_type.setStyleSheet("background-color: #1a1b24; color: #f8f8f2; border: 1px solid #44475a; border-radius: 3px; padding: 2px;")
        
        if self.parent_window and hasattr(self.parent_window, "config"):
            saved_trans = self.parent_window.config.get("preset_transition_type", "cycle_all")
            idx = self.combo_transition_type.findData(saved_trans)
            if idx >= 0:
                self.combo_transition_type.setCurrentIndex(idx)
                
        def on_trans_changed(idx):
            trans_data = self.combo_transition_type.itemData(idx)
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("preset_transition_type", trans_data)
                self.parent_window.config.save()
        self.combo_transition_type.currentIndexChanged.connect(on_trans_changed)
        
        grid_timing.addWidget(lbl_trans, 2, 0)
        grid_timing.addWidget(self.combo_transition_type, 2, 1)
        
        # Czas trwania przejścia (Blend duration)
        lbl_trans_dur = QLabel("CZAS BLENDU:")
        lbl_trans_dur.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.spin_trans_dur = QDoubleSpinBox()
        self.spin_trans_dur.setRange(0.2, 5.0)
        self.spin_trans_dur.setSingleStep(0.1)
        self.spin_trans_dur.setSuffix(" sek.")
        self.spin_trans_dur.setFont(create_font("Consolas", 8))
        self.spin_trans_dur.setStyleSheet("background-color: #1a1b24; color: #ff79c6; border: 1px solid #44475a; border-radius: 3px;")
        
        cur_dur = 1.5
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_dur = float(self.parent_window.config.get("preset_transition_duration", 1.5))
        self.spin_trans_dur.setValue(cur_dur)
        
        def on_dur_changed(v):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("preset_transition_duration", float(v))
                self.parent_window.config.save()
        self.spin_trans_dur.valueChanged.connect(on_dur_changed)
        
        grid_timing.addWidget(lbl_trans_dur, 3, 0)
        grid_timing.addWidget(self.spin_trans_dur, 3, 1)
        
        l_rot_inner.addWidget(grp_timing)
        
        # 2b. BRYŁA KALEJDOSKOPU (EASTER EGG - LUSTRA, PRYZMATY, ŚCIANY BRYŁY)
        grp_kalejdo = QGroupBox("🔮 SEKRETNA BRYŁA KALEJDOSKOPU [EASTER EGG]")
        grp_kalejdo.setStyleSheet("""
            QGroupBox {
                color: #ff79c6;
                font-weight: bold;
                font-size: 9.5px;
                border: 1px solid #1f2737;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                background-color: #121622;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                background-color: #0d0f16;
            }
        """)
        l_kalejdo = QVBoxLayout(grp_kalejdo)
        l_kalejdo.setSpacing(4)
        
        # ON / OFF Toggle Checkbox
        self.chk_kalejdo_active = QCheckBox("🔮 Aktywuj sekretną bryłę kalejdoskopu (Easter Egg)")
        self.chk_kalejdo_active.setStyleSheet("color: #ff79c6; font-weight: bold; font-size: 9px;")
        if self.parent_window and hasattr(self.parent_window, "config"):
            self.chk_kalejdo_active.setChecked(self.parent_window.config.get("kalejdoskop_active", False))
            
        def on_kalejdo_toggle(checked):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("kalejdoskop_active", checked)
                self.parent_window.config.save()
            self.gl_widget.update()
        self.chk_kalejdo_active.toggled.connect(on_kalejdo_toggle)
        l_kalejdo.addWidget(self.chk_kalejdo_active)
        
        grid_kalejdo = QGridLayout()
        grid_kalejdo.setContentsMargins(2, 2, 2, 2)
        grid_kalejdo.setSpacing(4)
        
        # Ilość ścian w bryle (3 do 24)
        lbl_k_sides = QLabel("ŚCIANY BRYŁY:")
        lbl_k_sides.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.spin_k_sides = QSpinBox()
        self.spin_k_sides.setRange(3, 24)
        self.spin_k_sides.setSuffix(" faset")
        self.spin_k_sides.setFont(create_font("Consolas", 8))
        self.spin_k_sides.setStyleSheet("background-color: #1a1b24; color: #00d4ff; border: 1px solid #44475a; border-radius: 3px;")
        cur_k_sides = 6
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_k_sides = int(self.parent_window.config.get("kalejdoskop_sides", 6))
        self.spin_k_sides.setValue(cur_k_sides)
        
        def on_k_sides_changed(v):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("kalejdoskop_sides", int(v))
                self.parent_window.config.save()
            self.gl_widget.update()
        self.spin_k_sides.valueChanged.connect(on_k_sides_changed)
        grid_kalejdo.addWidget(lbl_k_sides, 0, 0)
        grid_kalejdo.addWidget(self.spin_k_sides, 0, 1)
        
        # Lustra symetryczne
        self.chk_k_mirrors = QCheckBox("🪞 Lustra symetryczne (Mirror symmetry)")
        self.chk_k_mirrors.setStyleSheet("color: #cbd5e1; font-size: 8.5px;")
        cur_k_mirrors = True
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_k_mirrors = bool(self.parent_window.config.get("kalejdoskop_mirrors", True))
        self.chk_k_mirrors.setChecked(cur_k_mirrors)
        
        def on_k_mirrors_toggled(checked):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("kalejdoskop_mirrors", checked)
                self.parent_window.config.save()
            self.gl_widget.update()
        self.chk_k_mirrors.toggled.connect(on_k_mirrors_toggled)
        grid_kalejdo.addWidget(self.chk_k_mirrors, 1, 0, 1, 2)
        
        # Pryzmaty i Dyspersja chromatyczna
        lbl_k_prisms = QLabel("PRYZMATY (RGB):")
        lbl_k_prisms.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.slider_k_prisms = QSlider(Qt.Horizontal)
        self.slider_k_prisms.setRange(0, 200)
        cur_k_prisms = 100
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_k_prisms = int(float(self.parent_window.config.get("kalejdoskop_prisms", 1.0)) * 100)
        self.slider_k_prisms.setValue(cur_k_prisms)
        
        def on_k_prisms_changed(v):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("kalejdoskop_prisms", float(v) / 100.0)
                self.parent_window.config.save()
            self.gl_widget.update()
        self.slider_k_prisms.valueChanged.connect(on_k_prisms_changed)
        grid_kalejdo.addWidget(lbl_k_prisms, 2, 0)
        grid_kalejdo.addWidget(self.slider_k_prisms, 2, 1)
        
        # Czas przejścia efektu
        lbl_k_trans = QLabel("CZAS PRZEJŚCIA:")
        lbl_k_trans.setStyleSheet("color: #cbd5e1; font-size: 8.5px; font-weight: bold;")
        self.spin_k_trans = QDoubleSpinBox()
        self.spin_k_trans.setRange(0.1, 5.0)
        self.spin_k_trans.setSingleStep(0.1)
        self.spin_k_trans.setSuffix(" sek.")
        self.spin_k_trans.setFont(create_font("Consolas", 8))
        self.spin_k_trans.setStyleSheet("background-color: #1a1b24; color: #f1fa8c; border: 1px solid #44475a; border-radius: 3px;")
        cur_k_trans = 1.2
        if self.parent_window and hasattr(self.parent_window, "config"):
            cur_k_trans = float(self.parent_window.config.get("kalejdoskop_transition_dur", 1.2))
        self.spin_k_trans.setValue(cur_k_trans)
        
        def on_k_trans_changed(v):
            if self.parent_window and hasattr(self.parent_window, "config"):
                self.parent_window.config.set("kalejdoskop_transition_dur", float(v))
                self.parent_window.config.save()
        self.spin_k_trans.valueChanged.connect(on_k_trans_changed)
        grid_kalejdo.addWidget(lbl_k_trans, 3, 0)
        grid_kalejdo.addWidget(self.spin_k_trans, 3, 1)
        
        l_kalejdo.addLayout(grid_kalejdo)
        l_rot_inner.addWidget(grp_kalejdo)
        
        # 3. ZARZĄDZANIE ŁAŃCUCHEM PRESETÓW (PLAYLIST MANAGER)
        grp_chain = QGroupBox("📜 ŁAŃCUCH KOLEJNOŚCI PRESETÓW")
        grp_chain.setStyleSheet("""
            QGroupBox {
                color: #50fa7b;
                font-weight: bold;
                font-size: 9.5px;
                border: 1px solid #1f2737;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                background-color: #121622;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                background-color: #0d0f16;
            }
        """)
        l_chain = QVBoxLayout(grp_chain)
        l_chain.setSpacing(4)
        
        self.list_chain = QListWidget()
        self.list_chain.setFont(create_font("Consolas", 8))
        self.list_chain.setStyleSheet("""
            QListWidget {
                background-color: #0d0f14;
                color: #f8f8f2;
                border: 1px solid #282a36;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 3px 5px;
                border-bottom: 1px solid rgba(255,255,255,0.04);
            }
            QListWidget::item:selected {
                background-color: #282a36;
                color: #00ffcc;
                font-weight: bold;
            }
        """)
        self.list_chain.setFixedHeight(120)
        
        # Load saved chain
        saved_chain = []
        if self.parent_window and hasattr(self.parent_window, "config"):
            saved_chain = self.parent_window.config.get("preset_rotation_chain", [])
            if not isinstance(saved_chain, list):
                saved_chain = []
        for item_text in saved_chain:
            if item_text in PRESETS:
                self.list_chain.addItem(item_text)
        
        l_chain.addWidget(self.list_chain)
        
        # Add / Remove controls
        btn_add_row = QHBoxLayout()
        btn_add_row.setSpacing(4)
        
        self.combo_add_preset = QComboBox()
        self.combo_add_preset.addItems(list(PRESETS.keys()))
        self.combo_add_preset.setFont(create_font("Consolas", 8))
        self.combo_add_preset.setStyleSheet("background-color: #1a1b24; color: #f8f8f2; border: 1px solid #44475a; border-radius: 2px;")
        btn_add_row.addWidget(self.combo_add_preset, 1)
        
        btn_add = QPushButton("➕ DODAJ")
        btn_add.setStyleSheet("color: #39ff14; font-weight: bold; font-size: 8px; padding: 4px 6px; background: rgba(57,255,20,0.1); border: 1px solid #39ff14; border-radius: 3px;")
        def add_to_chain():
            preset = self.combo_add_preset.currentText()
            self.list_chain.addItem(preset)
            self._save_rotation_chain()
        btn_add.clicked.connect(add_to_chain)
        btn_add_row.addWidget(btn_add)
        
        btn_remove = QPushButton("➖ USUŃ")
        btn_remove.setStyleSheet("color: #ff5555; font-weight: bold; font-size: 8px; padding: 4px 6px; background: rgba(255,85,85,0.1); border: 1px solid #ff5555; border-radius: 3px;")
        def remove_from_chain():
            row = self.list_chain.currentRow()
            if row >= 0:
                self.list_chain.takeItem(row)
                self._save_rotation_chain()
        btn_remove.clicked.connect(remove_from_chain)
        btn_add_row.addWidget(btn_remove)
        
        l_chain.addLayout(btn_add_row)
        
        # Action controls row (Up, Down, Shuffle, Clear)
        act_row = QHBoxLayout()
        act_row.setSpacing(3)
        
        btn_up = QPushButton("⬆ GÓRA")
        btn_up.setStyleSheet("color: #a0aec0; font-size: 8px; padding: 3px 5px; background: #1a1b24; border: 1px solid #44475a; border-radius: 2px;")
        def move_up():
            row = self.list_chain.currentRow()
            if row > 0:
                item = self.list_chain.takeItem(row)
                self.list_chain.insertItem(row - 1, item)
                self.list_chain.setCurrentRow(row - 1)
                self._save_rotation_chain()
        btn_up.clicked.connect(move_up)
        act_row.addWidget(btn_up)
        
        btn_down = QPushButton("⬇ DÓŁ")
        btn_down.setStyleSheet("color: #a0aec0; font-size: 8px; padding: 3px 5px; background: #1a1b24; border: 1px solid #44475a; border-radius: 2px;")
        def move_down():
            row = self.list_chain.currentRow()
            if row < self.list_chain.count() - 1:
                item = self.list_chain.takeItem(row)
                self.list_chain.insertItem(row + 1, item)
                self.list_chain.setCurrentRow(row + 1)
                self._save_rotation_chain()
        btn_down.clicked.connect(move_down)
        act_row.addWidget(btn_down)
        
        btn_shuffle = QPushButton("🎲 SHUFFLE")
        btn_shuffle.setStyleSheet("color: #bd93f9; font-size: 8px; padding: 3px 5px; background: #1a1b24; border: 1px solid #bd93f9; border-radius: 2px;")
        def shuffle_chain():
            items = [self.list_chain.item(i).text() for i in range(self.list_chain.count())]
            if items:
                random.shuffle(items)
                self.list_chain.clear()
                for it in items:
                    self.list_chain.addItem(it)
                self._save_rotation_chain()
        btn_shuffle.clicked.connect(shuffle_chain)
        act_row.addWidget(btn_shuffle)
        
        btn_clear = QPushButton("🗑 CLEAR")
        btn_clear.setStyleSheet("color: #ff79c6; font-size: 8px; padding: 3px 5px; background: #1a1b24; border: 1px solid #ff79c6; border-radius: 2px;")
        def clear_chain():
            self.list_chain.clear()
            self._save_rotation_chain()
        btn_clear.clicked.connect(clear_chain)
        act_row.addWidget(btn_clear)
        
        l_chain.addLayout(act_row)
        l_rot_inner.addWidget(grp_chain)
        
        # 4. GOTOWE ZESTAWY FABRYCZNE I IMPORT/EKSPORT JSON
        grp_factory = QGroupBox("📦 ZESTAWY FABRYCZNE ORAZ IMPORT / EKSPORT")
        grp_factory.setStyleSheet("""
            QGroupBox {
                color: #f1fa8c;
                font-weight: bold;
                font-size: 9.5px;
                border: 1px solid #1f2737;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                background-color: #121622;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                background-color: #0d0f16;
            }
        """)
        l_factory = QVBoxLayout(grp_factory)
        l_factory.setSpacing(4)
        
        # Factory presets row
        f_row = QHBoxLayout()
        f_row.setSpacing(4)
        self.combo_factory_chains = QComboBox()
        self.combo_factory_chains.addItems(list(FACTORY_CHAINS.keys()))
        self.combo_factory_chains.setFont(create_font("Consolas", 8))
        self.combo_factory_chains.setStyleSheet("background-color: #1a1b24; color: #f1fa8c; border: 1px solid #44475a; border-radius: 2px;")
        f_row.addWidget(self.combo_factory_chains, 1)
        
        btn_load_factory = QPushButton("⚡ ŁADUJ")
        btn_load_factory.setStyleSheet("color: #f1fa8c; font-weight: bold; font-size: 8px; padding: 4px 6px; background: rgba(241,250,140,0.1); border: 1px solid #f1fa8c; border-radius: 3px;")
        btn_load_factory.clicked.connect(lambda: self._apply_factory_chain(self.combo_factory_chains.currentText()))
        f_row.addWidget(btn_load_factory)
        l_factory.addLayout(f_row)
        
        # JSON Export / Import buttons
        io_row = QHBoxLayout()
        io_row.setSpacing(4)
        
        btn_export = QPushButton("💾 EKSPORT (.JSON)")
        btn_export.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 8px; padding: 4px 6px; background: rgba(0,212,255,0.1); border: 1px solid #00d4ff; border-radius: 3px;")
        btn_export.clicked.connect(self._export_rotation_chain)
        io_row.addWidget(btn_export)
        
        btn_import = QPushButton("📂 IMPORT (.JSON)")
        btn_import.setStyleSheet("color: #bd93f9; font-weight: bold; font-size: 8px; padding: 4px 6px; background: rgba(189,147,249,0.1); border: 1px solid #bd93f9; border-radius: 3px;")
        btn_import.clicked.connect(self._import_rotation_chain)
        io_row.addWidget(btn_import)
        
        l_factory.addLayout(io_row)
        l_rot_inner.addWidget(grp_factory)
        
        scroll_rot.setWidget(rot_content)
        layout_rotation.addWidget(scroll_rot)
        self.tab_widget.addTab(tab_rotation, "🔄 Rotacja")
        
        # Tooltips dla wszystkich zakładek (widoczne po najechaniu kursorem)
        self.tab_widget.setTabToolTip(0, "Presety shaderów, parametry optyki, geometrii i szafy rackowe GFX")
        self.tab_widget.setTabToolTip(1, "Zaawansowane efekty 3D: Voxel, Światło wolumetryczne, Flary anamorficzne, Soczewka grawitacyjna i Horyzont Synthwave")
        self.tab_widget.setTabToolTip(2, "Edytor kodu źródłowego GLSL w czasie rzeczywistym z Hot-Reloadem")
        self.tab_widget.setTabToolTip(3, "Krosownica modulacji matrycowej (EMS VCS3 / MatrixBrute)")
        self.tab_widget.setTabToolTip(4, "Budowanie własnej 3-kolorowej palety gradientu GFX")
        self.tab_widget.setTabToolTip(5, "Sekwencer, tryby audio i łańcuch automatycznej rotacji presetów")

    def _editor_inc_font(self):
        if hasattr(self, "code_edit"):
            font = self.code_edit.font()
            curr = font.pointSize()
            if curr < 24:
                font.setPointSize(curr + 1)
                self.code_edit.setFont(font)
                if hasattr(self, "lbl_editor_font_size"):
                    self.lbl_editor_font_size.setText(f"{curr + 1}pt")
                if hasattr(self, "studio_window") and self.studio_window:
                    self.studio_window.current_editor_font_size = curr + 1
                    self.studio_window.lbl_font_size.setText(f"{curr + 1}pt")

    def _editor_dec_font(self):
        if hasattr(self, "code_edit"):
            font = self.code_edit.font()
            curr = font.pointSize()
            if curr > 6:
                font.setPointSize(curr - 1)
                self.code_edit.setFont(font)
                if hasattr(self, "lbl_editor_font_size"):
                    self.lbl_editor_font_size.setText(f"{curr - 1}pt")
                if hasattr(self, "studio_window") and self.studio_window:
                    self.studio_window.current_editor_font_size = curr - 1
                    self.studio_window.lbl_font_size.setText(f"{curr - 1}pt")

    def _toggle_word_wrap(self, checked):
        if hasattr(self, "code_edit"):
            mode = QPlainTextEdit.WidgetWidth if checked else QPlainTextEdit.NoWrap
            self.code_edit.setLineWrapMode(mode)
        

    def create_slider(self, min_v, max_v, init_v, label_text, callback, decimals=0, unit="") -> QWidget:
        container = QWidget()
        container.setFixedSize(44, 52)
        v_layout = QVBoxLayout(container)
        v_layout.setContentsMargins(0, 0, 0, 0)
        v_layout.setSpacing(0)
        
        # Oczyszczamy nazwę, aby pasowała do pokręteł hardware'owych
        clean_label = label_text.replace("PRĘDKOŚĆ ", "").replace("AMPLITUDA ", "").replace("JASNOŚĆ ", "").replace("POZIOM ", "").replace("PRZESUNIĘCIE BARWY ", "").replace(" / ", "/").replace("FAKTURA POWIERZCHNI", "Roughness").replace("REFRAKCJA/KRYSZTAŁ", "Refract").replace("ROZSZCZEPIENIE PRYZMATU", "Prism").replace("WYŁADOWANIA ELEKTRYCZNE", "Electric").replace("KALEJDOSKOP/SYMETRIA", "Symmetry").replace("PRZEKSZTAŁCEŃ SHADERA", "").replace("PARAMETRY ", "").replace("MILKDROP ", "")
        
        mapping = {
            "ANIMACJI": "Speed",
            "WARP": "Warp",
            "WARPU": "Warp",
            "DEFORMACJI": "Deform",
            "GLITCHÓW": "Glitch",
            "HUE": "Hue",
            "BUMP/EMBOSS TEKSTU": "Bump",
            "NEONU/GLOW": "Glow",
            "PĘKNIĘCIA KRYSZTAŁU": "Fracture",
            "MORPHING/SFERYCZNOŚĆ": "Morph",
            "OPALIZACJA/IRYDACJA": "Opal"
        }
        for k, v in mapping.items():
            if k in clean_label:
                clean_label = v
        
        if not unit:
            if "Warp" in clean_label:
                decimals = 1
                unit = "x"
            elif "Refract" in clean_label:
                decimals = 2
                unit = "n"
            elif "Morph" in clean_label or "Symmetry" in clean_label:
                decimals = 1
                unit = "x"
            elif clean_label in ["Speed", "Deform", "Glitch", "Hue", "Bump", "Roughness", "Glow", "Fracture", "Opal", "Prism", "Electric"]:
                unit = "%"
            
        knob = AnalogKnob(label=clean_label, min_val=min_v, max_val=max_v, decimals=decimals, unit=unit)
        knob.setValue(init_v)
        knob.valueChanged.connect(callback)
        
        v_layout.addWidget(knob)
        container.slider = knob
        return container

    def create_rack(self, title, active_flag, knobs, toggle_callback) -> QGroupBox:
        group = QGroupBox()
        group.setFixedHeight(76)
        group.setStyleSheet("""
            QGroupBox {
                background-color: #0d0f16;
                border: 1px solid #232738;
                border-radius: 6px;
                margin-top: 0px;
                padding-top: 2px;
            }
        """)
        
        layout = QVBoxLayout(group)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(1)
        
        # Header (LED indicator + Title badge + Active switch)
        header = QHBoxLayout()
        header.setContentsMargins(2, 0, 2, 0)
        header.setSpacing(6)
        
        led = QLabel()
        led.setFixedSize(6, 6)
        
        def update_led_style(active):
            color = "#00ffcc" if active else "#44475a"
            led.setStyleSheet(f"""
                background-color: {color};
                border-radius: 3px;
                border: 1px solid #000;
            """)
            
        update_led_style(active_flag)
        header.addWidget(led)
        
        lbl_title = QLabel(title.upper())
        lbl_title.setFont(create_font("Consolas", 7.5, bold=True))
        lbl_title.setStyleSheet("color: #00ffcc;")
        header.addWidget(lbl_title)
        
        header.addStretch()
        
        chk_active = QCheckBox("ACTIVE")
        chk_active.setFont(create_font("Consolas", 7, bold=True))
        chk_active.setChecked(active_flag)
        chk_active.setStyleSheet("""
            QCheckBox {
                color: #8892b0;
            }
            QCheckBox::indicator {
                width: 10px;
                height: 10px;
                border: 1px solid #44475a;
                background-color: #1a1b24;
                border-radius: 2px;
            }
            QCheckBox::indicator:checked {
                background-color: #00ffcc;
                border-color: #00ffcc;
            }
        """)
        
        def on_toggle(state):
            is_checked = (state == Qt.Checked)
            update_led_style(is_checked)
            for knob_container in knobs:
                knob_container.slider.setEnabled(is_checked)
            toggle_callback(is_checked)
            
        chk_active.stateChanged.connect(on_toggle)
        header.addWidget(chk_active)
        layout.addLayout(header)
        
        # Knobs row
        knobs_layout = QHBoxLayout()
        knobs_layout.setContentsMargins(0, 0, 0, 0)
        knobs_layout.setSpacing(6)
        knobs_layout.setAlignment(Qt.AlignCenter)
        
        for k in knobs:
            knobs_layout.addWidget(k)
            k.slider.setEnabled(active_flag)
            
        layout.addLayout(knobs_layout)
        group.chk_active = chk_active
        return group

    def update_slider_val(self, key, value):
        setattr(self, f"val_{key}", value)
        self.gl_widget.update()

    def randomize_all_knobs(self, persist: bool = True):
        """
        NOWOŚĆ (audyt V3): losuje wartości WSZYSTKICH pokręteł z RACK_CONFIG +
        FX3D_RACK_CONFIG (w tym LFO1/LFO2) w granicach [min, max] danej definicji.

        Aktualizuje val_{key}, pozycję widgetu-knob-a oraz (opcjonalnie) zapisuje
        stan do konfiguracji głównej — bez zmiany aktywnego szablonu pulpitu.
        """
        import random as _random
        randomized = 0
        for rack in list(getattr(self, "RACK_CONFIG", [])) + list(getattr(self, "FX3D_RACK_CONFIG", [])):
            for knob_def in rack.get("knobs", []):
                key = knob_def["key"]
                sc = float(knob_def.get("scale", 100.0))
                real = random_knob_real(knob_def, _random)
                setattr(self, f"val_{key}", real)

                container = getattr(self, f"slider_{key}", None)
                if container is not None and getattr(container, "slider", None) is not None:
                    try:
                        container.slider.setValue(int(round(real * sc)))  # valueChanged → update_slider_val
                    except Exception:
                        pass
                randomized += 1

        if persist and self.parent_window and hasattr(self.parent_window, "config"):
            settings = {}
            for rack in list(getattr(self, "RACK_CONFIG", [])) + list(getattr(self, "FX3D_RACK_CONFIG", [])):
                for knob_def in rack.get("knobs", []):
                    k = knob_def["key"]
                    settings[k] = getattr(self, f"val_{k}", knob_def["default"] / knob_def["scale"])
            cfg = self.parent_window.config
            merged = dict(cfg.get("shader_cube_settings", {}))
            merged.update(settings)
            cfg.set("shader_cube_settings", merged)
            # Mapowanie MilkDrop na klucze czytane przez silnik pulpitu
            for src, dst in (("md_zoom", "milkdrop_zoom"), ("md_spin", "milkdrop_spin"),
                             ("md_wave", "milkdrop_wave"), ("md_flow", "milkdrop_flow")):
                if src in settings:
                    cfg.set(dst, settings[src])
            cfg.save()

        if hasattr(self, "gl_widget"):
            self.gl_widget.update()
        logging.info(f"[Shader Lab] 🎲 Wylosowano {randomized} knobów.")
        return randomized

    def _save_rotation_chain(self):
        """Zapisuje łańcuch rotacji do konfiguracji aplikacji."""
        chain = []
        for i in range(self.list_chain.count()):
            chain.append(self.list_chain.item(i).text())
        if self.parent_window and hasattr(self.parent_window, "config"):
            self.parent_window.config.set("preset_rotation_chain", chain)
            self.parent_window.config.save()

    def _apply_factory_chain(self, name: str):
        """Ładuje wybrany zestaw fabryczny do listy łańcucha rotacji."""
        if name in FACTORY_CHAINS:
            presets = FACTORY_CHAINS[name]
            self.list_chain.clear()
            for p in presets:
                if p in PRESETS:
                    self.list_chain.addItem(p)
            self._save_rotation_chain()
            logging.info(f"[Shader Lab] Załadowano zestaw rotacji: {name}")

    def _export_rotation_chain(self):
        """Eksportuje cały łańcuch rotacji i parametry do pliku JSON."""
        chain = [self.list_chain.item(i).text() for i in range(self.list_chain.count())]
        if not chain:
            QMessageBox.warning(self, "Eksport Łańcucha", "Łańcuch rotacji jest pusty! Dodaj najpierw presety.")
            return
            
        data = {
            "name": "Veritas Shader Rotation Chain",
            "version": "2.15.0",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "rotation_mode": self.combo_rotation_mode.currentData() or "sequential",
            "interval_seconds": self.spin_interval.value(),
            "transition_type": self.combo_transition_type.currentData() or "cycle_all",
            "transition_duration": self.spin_trans_dur.value(),
            "glass_plate_shader_bg_enabled": self.cb_glass_plate_bg.isChecked(),
            "glass_plate_shader_opacity": self.slider_glass_op.value(),
            "presets": chain
        }
        
        path, _ = QFileDialog.getSaveFileName(self, "Eksportuj Łańcuch Rotacji", "shader_rotation_chain.json", "Pliki JSON (*.json)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                QMessageBox.information(self, "Eksport Zakończony", f"Łańcuch rotacji ({len(chain)} presetów) został pomyślnie zapisany do:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Błąd Eksportu", f"Nie udało się zapisać pliku: {e}")

    def _import_rotation_chain(self):
        """Importuje łańcuch rotacji z pliku JSON."""
        path, _ = QFileDialog.getOpenFileName(self, "Importuj Łańcuch Rotacji", "", "Pliki JSON (*.json)")
        if path:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                presets = data.get("presets", [])
                if not isinstance(presets, list) or not presets:
                    QMessageBox.warning(self, "Błąd Importu", "Wybrany plik JSON nie zawiera prawidłowej listy presetów!")
                    return
                
                self.list_chain.clear()
                for p in presets:
                    if p in PRESETS:
                        self.list_chain.addItem(p)
                self._save_rotation_chain()
                
                # Zastosowanie opcjonalnych parametrów z pliku
                if "rotation_mode" in data and hasattr(self, "combo_rotation_mode"):
                    idx = self.combo_rotation_mode.findData(data["rotation_mode"])
                    if idx >= 0:
                        self.combo_rotation_mode.setCurrentIndex(idx)
                if "interval_seconds" in data and hasattr(self, "spin_interval"):
                    self.spin_interval.setValue(int(data["interval_seconds"]))
                if "transition_type" in data and hasattr(self, "combo_transition_type"):
                    idx = self.combo_transition_type.findData(data["transition_type"])
                    if idx >= 0:
                        self.combo_transition_type.setCurrentIndex(idx)
                if "transition_duration" in data and hasattr(self, "spin_trans_dur"):
                    self.spin_trans_dur.setValue(float(data["transition_duration"]))
                if "glass_plate_shader_bg_enabled" in data and hasattr(self, "cb_glass_plate_bg"):
                    self.cb_glass_plate_bg.setChecked(bool(data["glass_plate_shader_bg_enabled"]))
                if "glass_plate_shader_opacity" in data and hasattr(self, "slider_glass_op"):
                    self.slider_glass_op.setValue(int(data["glass_plate_shader_opacity"]))
                
                QMessageBox.information(self, "Import Zakończony", f"Pomyślnie zaimportowano łańcuch rotacji ({self.list_chain.count()} presetów) z pliku:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Błąd Importu", f"Nie udało się wczytać pliku: {e}")

    def reload_presets(self):
        curr = self.combo_presets.currentText() if hasattr(self, "combo_presets") else ""
        self.all_presets = ShaderPresetManager.load_all_presets()
        if hasattr(self, "combo_presets"):
            self.combo_presets.blockSignals(True)
            self.combo_presets.clear()
            self.combo_presets.addItems(list(self.all_presets.keys()))
            if curr in self.all_presets:
                self.combo_presets.setCurrentText(curr)
            self.combo_presets.blockSignals(False)

    def open_preset_manager(self):
        if not hasattr(self, "_preset_manager_dialog") or self._preset_manager_dialog is None:
            self._preset_manager_dialog = VeritasPresetManagerDialog(self.parent_window, self)
        self._preset_manager_dialog.reload_presets_list()
        self._preset_manager_dialog.show()
        self._preset_manager_dialog.raise_()
        self._preset_manager_dialog.activateWindow()

    def on_preset_changed(self, text):
        if not hasattr(self, "all_presets") or not self.all_presets:
            self.all_presets = ShaderPresetManager.load_all_presets()
            
        preset_data = self.all_presets.get(text)
        if preset_data:
            code = preset_data.get("shader", {}).get("glsl_code", "")
            saved_params = preset_data.get("parameters", {}).get("knob_values", {})
            bypasses = preset_data.get("parameters", {}).get("rack_bypasses", {})
            surface_geo = preset_data.get("surface_and_geometry", {})
            palette = preset_data.get("color_palette", {})
        else:
            code = PRESETS.get(text, CYBER_HOLOGRAM_SHADER)
            saved_params = {}
            bypasses = {}
            surface_geo = {}
            palette = {}

        if self.parent_window and hasattr(self.parent_window, "config"):
            cfg_params = self.parent_window.config.get("shader_presets_parameters", {}).get(text, {})
            if cfg_params:
                saved_params = {**saved_params, **cfg_params}

        self.code_edit.setPlainText(code)
        self.gl_widget.current_fs_code = code
        self.gl_widget.active_preset_name = text
        self.gl_widget._pending_preset = text
        self.gl_widget.time = 0.0
        
        for rack in self.RACK_CONFIG:
            for knob in rack["knobs"]:
                key = knob["key"]
                scale = knob["scale"]
                val = saved_params.get(key, knob["default"] / scale)
                
                slider = getattr(self, f"slider_{key}", None)
                if slider and hasattr(slider, "slider"):
                    slider.slider.blockSignals(True)
                    slider.slider.setValue(int(val * scale))
                    slider.slider.blockSignals(False)
                    setattr(self, f"val_{key}", val)

        if bypasses:
            if "warp" in bypasses and hasattr(self, "rack_warp") and hasattr(self.rack_warp, "chk_active"):
                self.rack_warp.chk_active.setChecked(bypasses["warp"])
            if "optics" in bypasses and hasattr(self, "rack_optics") and hasattr(self.rack_optics, "chk_active"):
                self.rack_optics.chk_active.setChecked(bypasses["optics"])
            if "fx" in bypasses and hasattr(self, "rack_fx") and hasattr(self.rack_fx, "chk_active"):
                self.rack_fx.chk_active.setChecked(bypasses["fx"])
            if "milkdrop" in bypasses and hasattr(self, "rack_milkdrop") and hasattr(self.rack_milkdrop, "chk_active"):
                self.rack_milkdrop.chk_active.setChecked(bypasses["milkdrop"])

        if surface_geo:
            if "show_texture" in surface_geo and hasattr(self, "chk_show_texture"):
                self.chk_show_texture.setChecked(surface_geo["show_texture"])
            if "font_bold" in surface_geo and hasattr(self, "chk_font_bold"):
                self.chk_font_bold.setChecked(surface_geo["font_bold"])
            if "font_italic" in surface_geo and hasattr(self, "chk_font_italic"):
                self.chk_font_italic.setChecked(surface_geo["font_italic"])
            if "font_color" in surface_geo and hasattr(self, "combo_font_color"):
                self.combo_font_color.setCurrentText(surface_geo["font_color"])
            if "emboss_direction" in surface_geo and hasattr(self, "combo_emboss_direction"):
                self.combo_emboss_direction.setCurrentText(surface_geo["emboss_direction"])
            if "lock_geometry" in surface_geo and hasattr(self, "chk_lock_geometry"):
                self.chk_lock_geometry.setChecked(surface_geo["lock_geometry"])
            if "lock_texture" in surface_geo and hasattr(self, "chk_lock_texture"):
                self.chk_lock_texture.setChecked(surface_geo["lock_texture"])
            if "freeze_rotation" in surface_geo and hasattr(self, "chk_freeze_rotation"):
                self.chk_freeze_rotation.setChecked(surface_geo["freeze_rotation"])
            if "axis_x" in surface_geo and hasattr(self, "chk_axis_x"):
                self.chk_axis_x.setChecked(surface_geo["axis_x"])
            if "axis_y" in surface_geo and hasattr(self, "chk_axis_y"):
                self.chk_axis_y.setChecked(surface_geo["axis_y"])
            if "axis_z" in surface_geo and hasattr(self, "chk_axis_z"):
                self.chk_axis_z.setChecked(surface_geo["axis_z"])
            if "material_mode" in surface_geo and hasattr(self, "combo_material"):
                self.combo_material.setCurrentIndex(surface_geo["material_mode"])

        if palette:
            self.palette_custom_active = palette.get("active", False)
            self.palette_color_a = palette.get("color_a", "#00ffd4")
            self.palette_color_b = palette.get("color_b", "#ff007f")
            self.palette_color_c = palette.get("color_c", "#39ff14")
            self.palette_cycle_speed = palette.get("cycle_speed", 1.0)
        
        errs = self.gl_widget.compile_current_shader(force=True)
        if errs:
            self.txt_console.setPlainText(errs)
            self.txt_console.setStyleSheet("background-color: #050a12; color: #ff3333; font-family: 'Consolas'; font-size: 9px;")
        else:
            self.txt_console.setPlainText("Status: OK - Wczytano preset w podglądzie LAB.")
            self.txt_console.setStyleSheet("background-color: #050a12; color: #39ff14; font-family: 'Consolas'; font-size: 9px;")
        self.gl_widget.update()

    def _live_reload_ms(self):
        glw = getattr(self, "gl_widget", None)
        if glw is not None and getattr(glw, "_gl_lite_compose", False):
            return 800
        return 200

    def _on_code_text_changed(self):
        if hasattr(self, "chk_live_reload") and self.chk_live_reload.isChecked():
            self.live_reload_timer.start(self._live_reload_ms())

    def _trigger_live_compile(self):
        code = self.code_edit.toPlainText()
        self.gl_widget.current_fs_code = code
        errs = self.gl_widget.compile_current_shader(force=True, debounce=True)
        if errs:
            clean_err = errs.replace("Fragment Shader Error: ", "").strip()
            self.txt_console.setPlainText(f"⚠️ BŁĄD SKŁADNI (POPRZEDNI SHADER AKTYWNY):\n{clean_err}")
            self.txt_console.setStyleSheet("background-color: #1a050a; color: #ff4466; font-family: 'Consolas'; font-size: 8.5px; border: 1px solid #ff0055;")
        else:
            self.txt_console.setPlainText("Status: OK - Shader zaktualizowany na żywo (60 FPS).")
            self.txt_console.setStyleSheet("background-color: #05140a; color: #00ffcc; font-family: 'Consolas'; font-size: 8.5px; border: 1px solid #00ffaa;")
        self.gl_widget.update()

    def toggle_detached_window(self):
        """
        Odpina panel kontrolny do całkowicie niezależnego okna pulpitu (Multi-Monitor Mode),
        umożliwiając umieszczenie shadera na pełnym ekranie na jednym monitorze,
        a panelu z edytorem, krosownicą i presetami na drugim monitorze.
        """
        if getattr(self, "is_panel_detached", False):
            self.dock_panel_back()
        else:
            self.detach_panel_to_window()

    def detach_panel_to_window(self):
        self.is_panel_detached = True
        self.is_hud_floating = False
        self.right_panel.is_floating = False
        
        # 1. Usuń right_panel z głównego okna
        if hasattr(self, "main_layout") and self.main_layout.indexOf(self.right_panel) >= 0:
            self.main_layout.removeWidget(self.right_panel)
            
        # 2. Utwórz lub przygotuj osobne okno
        if not hasattr(self, "studio_window") or self.studio_window is None:
            self.studio_window = VeritasStudioPanelWindow(self)
            
        self.right_panel.setParent(self.studio_window)
        self.right_panel.setStyleSheet("QFrame#hud_panel { background-color: transparent; border: none; }")
        self.studio_window.main_layout.addWidget(self.right_panel)
        
        # 3. Zaktualizuj przyciski
        self.btn_detach_window.setText("📌 PRZYCZEP DO LAB")
        self.btn_detach_window.setStyleSheet("""
            QPushButton {
                background-color: #00ffcc;
                border: 1px solid #00ffcc;
                border-radius: 4px;
                color: #000000;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ffffff;
                color: #000000;
            }
        """)
        self.btn_float_hud.setEnabled(False)
        
        # 4. Pokaż okno na pulpicie
        self.studio_window.show()
        self.studio_window.raise_()
        self.studio_window.activateWindow()
        self.update()

    def dock_panel_back(self):
        self.is_panel_detached = False
        self.is_hud_floating = False
        self.right_panel.is_floating = False
        
        # 1. Usuń z okna studio jeśli istnieje
        if hasattr(self, "studio_window") and self.studio_window:
            if self.studio_window.main_layout.indexOf(self.right_panel) >= 0:
                self.studio_window.main_layout.removeWidget(self.right_panel)
            self.studio_window.hide()
            
        # 2. Przypnij z powrotem do głównego okna
        self.right_panel.setParent(self)
        self.right_panel.setStyleSheet("QFrame#hud_panel { background-color: rgba(9, 14, 24, 230); border-radius: 6px; }")
        self.main_layout.addWidget(self.right_panel)
        
        # 3. Zaktualizuj styl przycisków
        self.btn_detach_window.setText("🖥️ OSOBNE OKNO")
        self.btn_detach_window.setStyleSheet("""
            QPushButton {
                background-color: #101726;
                border: 1px solid #f59e0b;
                border-radius: 4px;
                color: #f59e0b;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f59e0b;
                color: #000000;
            }
        """)
        self.btn_float_hud.setEnabled(True)
        self.btn_float_hud.setText("🪟 PŁYWAJĄCY HUD")
        self.btn_float_hud.setStyleSheet("""
            QPushButton {
                background-color: #101726;
                border: 1px solid #a78bfa;
                border-radius: 4px;
                color: #a78bfa;
                font-size: 8px;
                font-family: 'Consolas';
                padding: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #a78bfa;
                color: #000000;
            }
        """)
        self.update()

    def toggle_floating_hud(self):
        """Przełącza panel pomiędzy dokowaniem bocznym a pływającym oknem HUD."""
        if getattr(self, "is_panel_detached", False):
            self.dock_panel_back()
            
        self.is_hud_floating = not self.is_hud_floating
        self.right_panel.is_floating = self.is_hud_floating
        
        if self.is_hud_floating:
            self.main_layout.removeWidget(self.right_panel)
            self.right_panel.setParent(self)
            self.right_panel.setStyleSheet("""
                QFrame#hud_panel {
                    background-color: rgba(9, 14, 24, 215);
                    border: 1.5px solid #00ffcc;
                    border-radius: 8px;
                }
            """)
            target_x = max(10, self.width() - self.right_panel.width() - 20)
            target_y = 20
            self.right_panel.move(target_x, target_y)
            self.right_panel.show()
            self.right_panel.raise_()
            self.btn_float_hud.setText("📌 PRZYCZEP")
            self.btn_float_hud.setStyleSheet("""
                QPushButton {
                    background-color: #00ffcc;
                    border: 1px solid #00ffcc;
                    border-radius: 4px;
                    color: #000000;
                    font-size: 8px;
                    font-family: 'Consolas';
                    padding: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #ffffff;
                    color: #000000;
                }
            """)
            self.btn_detach_window.setEnabled(False)
        else:
            self.right_panel.setStyleSheet("QFrame#hud_panel { background-color: rgba(9, 14, 24, 230); border-radius: 6px; }")
            self.main_layout.addWidget(self.right_panel)
            self.btn_float_hud.setText("🪟 PŁYWAJĄCY HUD")
            self.btn_float_hud.setStyleSheet("""
                QPushButton {
                    background-color: #101726;
                    border: 1px solid #a78bfa;
                    border-radius: 4px;
                    color: #a78bfa;
                    font-size: 8px;
                    font-family: 'Consolas';
                    padding: 4px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #a78bfa;
                    color: #000000;
                }
            """)
            self.btn_detach_window.setEnabled(True)
            
        self.update()

    def resizeEvent(self, event):
        """Reposition overlay hint label on resize."""
        super().resizeEvent(event)
        if hasattr(self, '_restore_hint_label'):
            lbl = self._restore_hint_label
            lbl.adjustSize()
            lbl.move(10, self.height() - lbl.height() - 10)
            lbl.raise_()

    def closeEvent(self, event):
        if hasattr(self, "studio_window") and self.studio_window:
            self.studio_window.close()
        pw = getattr(self, "parent_window", None)
        if pw is not None and hasattr(pw, "_resume_desktop_shaders"):
            try:
                self.hide()
                pw._resume_desktop_shaders()
            except Exception:
                pass
        super().closeEvent(event)

    def toggle_fullscreen(self):
        """Przełącza tryb pełnoekranowy (F11)."""
        if self.isFullScreen():
            self.showNormal()
            self.btn_fullscreen.setText("⛶ PEŁNY EKRAN (F11)")
            if self.is_hud_floating:
                target_x = max(10, self.width() - self.right_panel.width() - 20)
                self.right_panel.move(target_x, 20)
        else:
            self.showFullScreen()
            self.btn_fullscreen.setText("🗗 OKNO (F11 / Esc)")
            if self.is_hud_floating:
                target_x = max(10, self.width() - self.right_panel.width() - 30)
                self.right_panel.move(target_x, 30)
                self.right_panel.raise_()

    def toggle_pip_overlay(self, state):
        """Włącza lub wyłącza podgląd widgetu pulpitu (PiP Ghost Layer)."""
        self.pip_overlay_active = (state == Qt.Checked or state is True)
        self.gl_widget.update()

    def toggle_hud_visibility(self):
        """Ukrywa lub pokazuje cały panel narzędzi (skrót klawiszowy H lub Tab)."""
        if self.right_panel.isVisible():
            self.right_panel.hide()
        else:
            self.right_panel.show()
            self.right_panel.raise_()

    def emergency_restore_layout(self):
        """Awaryjne przywrócenie layoutu — Ctrl+F11.
        
        Zawsze aktywne niezależnie od fokusu (QShortcut, nie keyPressEvent).
        Bezwarunkowo: wyjdź z fullscreen + dock panel + show + raise.
        Pokrywa wszystkie 4 kombinacje: (fullscreen T/F) × (floating T/F).
        """
        import logging
        logging.info("[ShaderLab] Ctrl+F11: emergency_restore_layout() wywołane")

        # 1. Wyjdź z fullscreen
        if self.isFullScreen():
            self.showNormal()
            if hasattr(self, 'btn_fullscreen'):
                self.btn_fullscreen.setText("⛶ PEŁNY EKRAN (F11)")

        # 2. Jeśli panel jest w osobnym oknie (detached), przywróć do głównego okna
        if getattr(self, 'is_panel_detached', False):
            self.dock_panel_back()

        # 3. Przywróć floating → docked (bezpieczna pozycja)
        if self.is_hud_floating:
            self.is_hud_floating = False
            self.right_panel.is_floating = False
            # Upewnij się że parent to self, nie floating window
            if self.right_panel.parent() is not self:
                self.right_panel.setParent(self)
            self.right_panel.setStyleSheet(
                "QFrame#hud_panel { background-color: rgba(9, 14, 24, 230); border-radius: 6px; }"
            )
            # Dodaj z powrotem do layoutu tylko jeśli jeszcze tam nie jest
            if hasattr(self, 'main_layout') and self.main_layout.indexOf(self.right_panel) < 0:
                self.main_layout.addWidget(self.right_panel)
            if hasattr(self, 'btn_float_hud'):
                self.btn_float_hud.setText("🔲 PŁYWAJĄCY HUD")

        # 4. Bezwarunkowy show + raise — niezależnie od stanu
        self.right_panel.show()
        self.right_panel.raise_()

        # 5. Podnieś też overlay hint na wierzch
        if hasattr(self, '_restore_hint_label'):
            self._restore_hint_label.raise_()

        logging.info("[ShaderLab] Panel przywrócony do bezpiecznej pozycji zadokowanej")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F11:
            self.toggle_fullscreen()
            event.accept()
        elif event.key() == Qt.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
                self.btn_fullscreen.setText("⛶ PEŁNY EKRAN (F11)")
                event.accept()
            else:
                super().keyPressEvent(event)
        elif event.key() in (Qt.Key_H, Qt.Key_Tab) and not (self.code_edit and self.code_edit.hasFocus()):
            self.toggle_hud_visibility()
            event.accept()
        else:
            super().keyPressEvent(event)

    def on_compile_clicked(self):
        code = self.code_edit.toPlainText()
        self.gl_widget.current_fs_code = code
        errs = self.gl_widget.compile_current_shader(force=True)
        if errs:
            self.txt_console.setPlainText(errs)
            self.txt_console.setStyleSheet("background-color: #050a12; color: #ff3333; font-family: 'Consolas'; font-size: 9px;")
        else:
            self.txt_console.setPlainText("Status: OK - Kompilacja shaderów ukończona sukcesem w podglądzie LAB.")
            self.txt_console.setStyleSheet("background-color: #050a12; color: #39ff14; font-family: 'Consolas'; font-size: 9px;")
        self.gl_widget.update()


    def on_reset_clicked(self):
        text = self.combo_presets.currentText()
        code = PRESETS.get(text, CYBER_HOLOGRAM_SHADER)
        self.code_edit.setPlainText(code)
        self.gl_widget.current_fs_code = code
        errs = self.gl_widget.compile_current_shader(force=True)
        if errs:
            self.txt_console.setPlainText(errs)
            self.txt_console.setStyleSheet("background-color: #050a12; color: #ff3333; font-family: 'Consolas'; font-size: 9px;")
        else:
            self.txt_console.setPlainText("Status: OK - Zresetowano kod presetu do domyślnego.")
            self.txt_console.setStyleSheet("background-color: #050a12; color: #39ff14; font-family: 'Consolas'; font-size: 9px;")
        self.gl_widget.update()

    def _on_module_toggle(self, module_id, active):
        setattr(self, f"module_{module_id}_active", active)
        rack = getattr(self, f"rack_{module_id}", None)
        if rack and hasattr(rack, "chk_active"):
            rack.chk_active.setChecked(active)
        self.gl_widget.update()

    def reset_fx3d_to_defaults(self):
        """Resetuje wszystkie pokrętła z szaf FX 3D do wartości domyślnych."""
        for rack in self.FX3D_RACK_CONFIG:
            for knob_def in rack["knobs"]:
                key = knob_def["key"]
                slider = getattr(self, f"slider_{key}", None)
                if slider and hasattr(slider, "slider"):
                    slider.slider.setValue(knob_def["default"])
        self.gl_widget.update()

    def reset_to_defaults(self):
        # 1. Reset list i checkboxów do początkowego stanu
        self.combo_presets.setCurrentText("1. Cyber Hologram")
        self.chk_show_texture.setChecked(True)
        self.chk_font_bold.setChecked(True)
        self.chk_font_italic.setChecked(False)
        self.combo_font_color.setCurrentIndex(0)
        self.combo_emboss_direction.setCurrentIndex(0)
        self.chk_lock_geometry.setChecked(False)
        self.chk_lock_texture.setChecked(False)
        self.chk_freeze_rotation.setChecked(False)
        
        # 2. Reset suwaków do domyślnych wartości z RACK_CONFIG i FX3D_RACK_CONFIG
        for rack in self.RACK_CONFIG + self.FX3D_RACK_CONFIG:
            for knob_def in rack["knobs"]:
                key = knob_def["key"]
                slider = getattr(self, f"slider_{key}", None)
                if slider and hasattr(slider, "slider"):
                    slider.slider.setValue(knob_def["default"])
                    
        self.chk_axis_x.setChecked(True)
        self.chk_axis_y.setChecked(True)
        self.chk_axis_z.setChecked(True)
        self.combo_material.setCurrentIndex(0)
        
        # 3. Ponowne wczytanie kodu i kompilacja
        self.on_preset_changed("1. Cyber Hologram")
        
        # 4. Reset bypassów (ACTIVE state) szaf rackowych
        for rack in self.RACK_CONFIG + self.FX3D_RACK_CONFIG:
            module_id = rack["id"]
            rack_widget = getattr(self, f"rack_{module_id}", None)
            if rack_widget and hasattr(rack_widget, "chk_active"):
                rack_widget.chk_active.setChecked(True)
            setattr(self, f"module_{module_id}_active", True)
            
        if hasattr(self, "chk_master_voxel"):
            self.chk_master_voxel.setChecked(True)
        if hasattr(self, "chk_master_fog"):
            self.chk_master_fog.setChecked(True)
        if hasattr(self, "chk_master_optics"):
            self.chk_master_optics.setChecked(True)
        if hasattr(self, "chk_master_gravity"):
            self.chk_master_gravity.setChecked(True)
        if hasattr(self, "chk_master_bg"):
            self.chk_master_bg.setChecked(True)
        if hasattr(self, "combo_bg_mode"):
            self.combo_bg_mode.setCurrentIndex(0)
        if hasattr(self, "chk_transparent_bg"):
            self.chk_transparent_bg.setChecked(False)
            self.rack_optics.chk_active.setChecked(True)
        if hasattr(self, "rack_fx") and hasattr(self.rack_fx, "chk_active"):
            self.rack_fx.chk_active.setChecked(True)
        if hasattr(self, "rack_milkdrop") and hasattr(self.rack_milkdrop, "chk_active"):
            self.rack_milkdrop.chk_active.setChecked(True)

    def get_patches(self):
        patches = []
        if not hasattr(self, "matrix_table"):
            return patches
        dest_keys = [key for key, _label in self.MODULATION_DESTINATIONS]
        for r in range(self.matrix_table.rowCount()):
            for c in range(self.matrix_table.columnCount()):
                item = self.matrix_table.item(r, c)
                if item:
                    try:
                        txt = item.text().replace("%", "")
                        val = float(txt) / 100.0
                        if val != 0.0:
                            dest_key = dest_keys[r]
                            src_name = self.canonical_sources[c]
                            patches.append((src_name, dest_key, val))
                    except (ValueError, IndexError):
                        pass
        return patches

    def randomize_matrix_patches(self):
        """Sesja /8888: losuje ~15% komórek macierzy modulacji (krosownica).
        Zapisuje wynik do configu i aktualizuje GL widget."""
        import random as _rnd
        dest_keys = [key for key, _label in self.MODULATION_DESTINATIONS]
        count = 0
        for r in range(self.matrix_table.rowCount()):
            for c in range(self.matrix_table.columnCount()):
                if _rnd.random() < 0.15:
                    val = _rnd.randint(5, 60)
                    item = self.matrix_table.item(r, c)
                    if item is None:
                        from PyQt5.QtWidgets import QTableWidgetItem
                        item = QTableWidgetItem()
                        self.matrix_table.setItem(r, c, item)
                    item.setText(f"{val}%")
                    count += 1
        # zapisz do configu
        if hasattr(self, "parent_window") and self.parent_window:
            self.parent_window.config.set("shader_cube_matrix_patches", self.get_patches())
            self.parent_window.config.save()
        # odśwież GL
        if hasattr(self, "gl_widget") and self.gl_widget:
            self.gl_widget.update()
        print(f"[Krosownica] 🎲 Wylosowano {count} komórek.")
        return count

    def apply_to_main_cube(self, show_msg=True):
        """Zapisuje aktualny preset i parametry do globalnej konfiguracji i aktywuje template shader_cube."""
        if not self.parent_window:
            return
            
        settings = {
            "preset": self.combo_presets.currentText(),
            "font_bold": self.chk_font_bold.isChecked(),
            "font_italic": self.chk_font_italic.isChecked(),
            "font_color": self.combo_font_color.currentText(),
            "emboss_direction": self.combo_emboss_direction.currentText(),
            "show_texture": self.chk_show_texture.isChecked(),
            "lock_geometry": self.chk_lock_geometry.isChecked(),
            "lock_texture": self.chk_lock_texture.isChecked(),
            "freeze_rotation": self.chk_freeze_rotation.isChecked(),
            "axis_x": self.chk_axis_x.isChecked(),
            "axis_y": self.chk_axis_y.isChecked(),
            "axis_z": self.chk_axis_z.isChecked(),
            "material_mode": self.combo_material.currentIndex(),
            "module_warp_active": self.module_warp_active,
            "module_optics_active": self.module_optics_active,
            "module_fx_active": self.module_fx_active,
            "module_milkdrop_active": self.module_milkdrop_active,
            "palette_custom_active": self.palette_custom_active,
            "palette_color_a": self.palette_color_a,
            "palette_color_b": self.palette_color_b,
            "palette_color_c": self.palette_color_c,
            "palette_cycle_speed": self.palette_cycle_speed
        }
        
        # Dynamiczne uzupełnianie wszystkich parametrów pokręteł
        for rack in self.RACK_CONFIG:
            for knob in rack["knobs"]:
                key = knob["key"]
                settings[key] = getattr(self, f"val_{key}")
        
        self.parent_window.config.set("shader_cube_settings", settings)
        self.parent_window.config.set("module_warp_active", self.module_warp_active)
        self.parent_window.config.set("module_optics_active", self.module_optics_active)
        self.parent_window.config.set("module_fx_active", self.module_fx_active)
        self.parent_window.config.set("module_milkdrop_active", self.module_milkdrop_active)
        self.parent_window.config.set("shader_cube_matrix_patches", self.get_patches())
        self.parent_window.config.set("palette_custom_active", self.palette_custom_active)
        self.parent_window.config.set("palette_color_a", self.palette_color_a)
        self.parent_window.config.set("palette_color_b", self.palette_color_b)
        self.parent_window.config.set("palette_color_c", self.palette_color_c)
        self.parent_window.config.set("palette_cycle_speed", self.palette_cycle_speed)
        self.parent_window.config.set("milkdrop_zoom", self.val_md_zoom)
        self.parent_window.config.set("milkdrop_spin", self.val_md_spin)
        self.parent_window.config.set("milkdrop_wave", self.val_md_wave)
        self.parent_window.config.set("milkdrop_flow", self.val_md_flow)
        self.parent_window.config.set("widget_template", "shader_cube")
        self.parent_window.config.save()
        
        # Wymuszamy przebudowę i update głównego widoku
        self.parent_window.set_widget_template("shader_cube")
        self.parent_window.canvas_widget.update()
        
        if show_msg:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(
                self, 
                "Sukces", 
                f"Opracowany sześcian ({self.combo_presets.currentText()}) został wdrożony jako główny motyw widgetu!"
            )
        else:
            self.txt_console.setPlainText(f"Status: OK - Wdrożono na żywo: {self.combo_presets.currentText()}")
            self.txt_console.setStyleSheet("background-color: #050a12; color: #00ffcc; font-family: 'Consolas'; font-size: 9px;")


    def save_current_parameters_preset(self):
        text = self.combo_presets.currentText()
        data = getattr(self, "all_presets", {}).get(text, {})
        meta = data.get("metadata", {})
        comm = data.get("community", {})
        
        is_locked = meta.get("is_builtin", False) or comm.get("license_mode") == "LOCKED_SIGNED"
        orig_parent_id = None
        orig_author = None
        
        if is_locked:
            author_display = comm.get("author_alias", meta.get("author", "Autor"))
            reply = QMessageBox.question(
                self,
                "Chroniony Preset Autorski",
                f"Preset '{text}' jest zablokowany i chroniony (Autor: {author_display}).\n\n"
                "Czy chcesz utworzyć z niego własny autorski Remix (Fork) jako nowy preset społecznościowy?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            if reply != QMessageBox.Yes:
                return
            default_name = f"{meta.get('name', text.replace('⭐ ', ''))} (Remix)"
            orig_parent_id = meta.get("id") or text
            orig_author = author_display
        else:
            default_name = meta.get("name", text.replace("⭐ ", ""))
            
        default_category = meta.get("category", "Własne / Społeczność")
        dialog = SavePresetMetadataDialog(self, default_name=default_name, default_category=default_category, original_parent_id=orig_parent_id, original_author=orig_author)
        if dialog.exec_() == QDialog.Accepted:
            meta_input = dialog.get_data()
            
            glsl_code = self.code_edit.toPlainText()
            
            knob_values = {}
            for rack in self.RACK_CONFIG:
                for knob in rack["knobs"]:
                    k = knob["key"]
                    knob_values[k] = getattr(self, f"val_{k}")
                    
            rack_bypasses = {
                "warp": self.module_warp_active,
                "optics": self.module_optics_active,
                "fx": self.module_fx_active,
                "milkdrop": self.module_milkdrop_active
            }
            
            surface_geo = {
                "show_texture": self.chk_show_texture.isChecked(),
                "font_bold": self.chk_font_bold.isChecked(),
                "font_italic": self.chk_font_italic.isChecked(),
                "font_color": self.combo_font_color.currentText(),
                "emboss_direction": self.combo_emboss_direction.currentText(),
                "lock_geometry": self.chk_lock_geometry.isChecked(),
                "lock_texture": self.chk_lock_texture.isChecked(),
                "freeze_rotation": self.chk_freeze_rotation.isChecked(),
                "axis_x": self.chk_axis_x.isChecked(),
                "axis_y": self.chk_axis_y.isChecked(),
                "axis_z": self.chk_axis_z.isChecked(),
                "material_mode": self.combo_material.currentIndex()
            }
            
            palette = {
                "active": getattr(self, "palette_custom_active", False),
                "color_a": getattr(self, "palette_color_a", "#00ffd4"),
                "color_b": getattr(self, "palette_color_b", "#ff007f"),
                "color_c": getattr(self, "palette_color_c", "#39ff14"),
                "cycle_speed": getattr(self, "palette_cycle_speed", 1.0)
            }
            
            mod_matrix = self.get_patches()
            
            filepath, saved_data = ShaderPresetManager.save_user_preset(
                name=meta_input["name"],
                author=meta_input["author"],
                category=meta_input["category"],
                description=meta_input["description"],
                tags=meta_input["tags"],
                glsl_code=glsl_code,
                knob_values=knob_values,
                rack_bypasses=rack_bypasses,
                surface_geo=surface_geo,
                palette=palette,
                mod_matrix=mod_matrix,
                license_mode=meta_input["license_mode"],
                identity=meta_input["identity"],
                original_parent_id=meta_input["original_parent_id"]
            )
            
            if self.parent_window and hasattr(self.parent_window, "config"):
                cfg = self.parent_window.config
                preset_map = cfg.get("shader_presets_parameters", {})
                preset_map[text] = knob_values
                cfg.set("shader_presets_parameters", preset_map)
                cfg.save()
                
            QMessageBox.information(
                self,
                "Sukces",
                f"Zapisano preset społecznościowy w formacie .tcshader:\n{filepath}"
            )
            self.reload_presets()

    def export_current_frame(self):
        from PyQt5.QtWidgets import QFileDialog, QMessageBox
        img = self.gl_widget.grabFramebuffer()
        if img.isNull():
            QMessageBox.warning(self, "Błąd", "Nie udało się przechwycić klatki renderowania.")
            return
            
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Zapisz Cyfrowy Stempel GFX",
            f"Genesis_Stamp_{int(time.time())}.png",
            "Obrazy PNG (*.png)"
        )
        if path:
            if img.save(path, "PNG"):
                QMessageBox.information(self, "Sukces", f"Stempel kryptograficzny GFX został zapisany pomyślnie:\n{path}")
            else:
                QMessageBox.warning(self, "Błąd", "Nie udało się zapisać pliku graficznego.")

    def apply_cyberpunk_styles(self):
        palette = get_theme_palette(self.parent_window)
        primary = palette["primary"]
        secondary = palette["secondary"]
        accent = palette["accent"]
        bg_dark = palette["bg_dark"]
        bg_panel = palette["bg_panel"]
        bg_sub = palette["bg_sub"]
        border = palette["border"]
        border_glow = palette["border_glow"]
        text = palette["text"]
        text_dim = palette["text_dim"]
        tab_active_bg = palette["tab_active_bg"]
        slider_groove = palette["slider_groove"]

        self.setStyleSheet(f"""
            QDialog {{
                background-color: transparent;
                color: {text};
                font-family: 'Consolas', 'Outfit', 'Segoe UI', sans-serif;
            }}
            QLabel {{
                color: {text_dim};
                font-size: 10px;
                font-weight: bold;
            }}
            QTabWidget::pane {{
                border: 1px solid {border};
                background: {bg_panel};
                border-radius: 6px;
                margin-top: -1px;
            }}
            QTabBar {{
                qproperty-expanding: true;
                background: transparent;
            }}
            QTabBar::tab {{
                background: {bg_sub};
                border: 1px solid {border};
                padding: 6px 3px;
                margin-right: 1px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                color: {text_dim};
                font-size: 8.5px;
                font-family: 'Consolas', sans-serif;
                font-weight: bold;
                text-align: center;
            }}
            QTabBar::tab:hover {{
                color: {primary};
                background: {bg_panel};
                border-color: {primary};
            }}
            QTabBar::tab:selected {{
                color: #ffffff;
                background: {tab_active_bg};
                border-bottom-color: transparent;
                border-top: 2px solid {primary};
            }}
            QComboBox {{
                background: {bg_sub};
                border: 1px solid {border};
                border-radius: 4px;
                padding: 4px;
                color: {primary};
                font-size: 10px;
                font-family: 'Consolas';
            }}
            QComboBox:hover, QComboBox:focus {{
                border-color: {primary};
            }}
            QComboBox::drop-down {{
                border: 0px;
            }}
            QComboBox QAbstractItemView {{
                background: {bg_sub};
                border: 1px solid {border};
                color: {text};
                selection-background-color: {bg_panel};
                selection-color: {primary};
            }}
            QSlider::groove:horizontal {{
                height: 4px;
                background: {slider_groove};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {primary};
                width: 13px;
                height: 13px;
                margin: -4px 0;
                border-radius: 6px;
                border: 1px solid #ffffff;
            }}
            QPlainTextEdit {{
                background-color: {bg_sub};
                border: 1px solid {border};
                border-radius: 4px;
                color: {primary};
                font-family: 'Consolas';
            }}
            QPushButton {{
                background-color: {bg_panel};
                border: 1px solid {border};
                border-radius: 4px;
                color: {text};
                padding: 6px;
                font-size: 10px;
                font-weight: bold;
                font-family: 'Consolas';
            }}
            QPushButton:hover {{
                background-color: {bg_sub};
                border-color: {primary};
                color: {primary};
            }}
            QPushButton:pressed {{
                background-color: {bg_panel};
            }}
            QPushButton#apply_main_btn {{
                background-color: {bg_panel};
                border: 2px solid {primary};
                border-radius: 6px;
                color: {primary};
                padding: 10px;
                font-size: 11px;
                font-weight: bold;
                margin-top: 5px;
            }}
            QPushButton#apply_main_btn:hover {{
                background-color: {primary};
                color: #000000;
            }}
            QPushButton#export_nft_btn {{
                background-color: {bg_panel};
                border: 1px solid {secondary};
                border-radius: 6px;
                color: {secondary};
                padding: 8px;
                font-size: 10px;
                font-weight: bold;
                margin-top: 3px;
            }}
            QPushButton#export_nft_btn:hover {{
                background-color: {secondary};
                color: #000000;
            }}
            QPushButton#reset_defaults_btn {{
                background-color: {bg_panel};
                border: 1px solid {border};
                border-radius: 4px;
                color: {text_dim};
                padding: 6px;
                font-size: 10px;
                font-weight: bold;
            }}
            QPushButton#reset_defaults_btn:hover {{
                border-color: #ef4444;
                color: #ef4444;
            }}
            QScrollArea {{
                border: none;
                background: transparent;
            }}
            QScrollBar:vertical {{
                background: {bg_dark};
                width: 6px;
                margin: 0px;
                border-radius: 3px;
            }}
            QScrollBar::handle:vertical {{
                background: {primary};
                min-height: 20px;
                border-radius: 3px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: none;
            }}
            QCheckBox {{
                color: {text_dim};
                font-size: 10px;
                font-weight: bold;
                spacing: 5px;
            }}
            QCheckBox:hover {{
                color: {primary};
            }}
            QCheckBox::indicator {{
                width: 13px;
                height: 13px;
            }}
            QCheckBox::indicator:unchecked {{
                border: 1px solid {border};
                background: {bg_sub};
                border-radius: 2px;
            }}
            QCheckBox::indicator:checked {{
                border: 1px solid {primary};
                background: {primary};
                border-radius: 2px;
            }}
            QGroupBox {{
                border: 1px solid {border};
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: {primary};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)

        if hasattr(self, "btn_preset_manager"):
            self.btn_preset_manager.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_sub};
                    border: 1px solid {primary};
                    border-radius: 4px;
                    color: {primary};
                    font-size: 8px;
                    font-family: 'Consolas';
                    padding: 4px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background-color: {primary};
                    color: #000000;
                }}
            """)

        if hasattr(self, "btn_save_parameters"):
            self.btn_save_parameters.setStyleSheet(f"""
                QPushButton {{
                    background-color: {bg_sub};
                    border: 1px solid {primary};
                    border-radius: 4px;
                    color: {primary};
                    font-size: 8px;
                    font-family: 'Consolas';
                    padding: 4px;
                }}
                QPushButton:hover {{
                    background-color: {primary};
                    color: #000000;
                }}
            """)

        if hasattr(self, "matrix_table") and self.matrix_table:
            self.matrix_table.setStyleSheet(f"""
                QTableWidget {{
                    background-color: {bg_dark};
                    color: {text};
                    gridline-color: {border};
                    border: 1px solid {border};
                }}
                QHeaderView {{
                    background-color: {bg_dark};
                    border: none;
                }}
                QHeaderView::section {{
                    background-color: {bg_sub};
                    color: {primary};
                    padding: 2px;
                    font-size: 7px;
                    font-family: 'Consolas';
                    border: 1px solid {border};
                }}
                QTableWidget QTableCornerButton::section {{
                    background-color: {bg_sub};
                    border: 1px solid {border};
                }}
                QTableWidget::item:selected {{
                    background-color: {secondary};
                    color: #ffffff;
                }}
            """)

        if hasattr(self, "lbl_telemetry") and self.lbl_telemetry:
            self.lbl_telemetry.setStyleSheet(f"color: {primary}; font-family: 'Consolas'; font-size: 10px;")

        if hasattr(self, "lbl_selected_conn") and self.lbl_selected_conn:
            self.lbl_selected_conn.setStyleSheet(f"color: {primary}; font-size: 9px; font-family: 'Consolas'; font-weight: bold;")

    def _update_telemetry_stats(self):
        """Pobiera i wyświetla rzeczywisty FPS, obciążenie CPU oraz profil GPU."""
        try:
            fps = 60.0
            if hasattr(self, "gl_widget") and self.gl_widget and hasattr(self.gl_widget, "fps_monitor") and self.gl_widget.fps_monitor:
                fps = self.gl_widget.fps_monitor.get_fps()
            
            frame_ms = 1000.0 / max(1.0, fps)
            if fps >= 48.0:
                fps_color = "#00ffcc"
                fps_icon = "🟢"
            elif fps >= 25.0:
                fps_color = "#f59e0b"
                fps_icon = "🟡"
            else:
                fps_color = "#f43f5e"
                fps_icon = "🔴"
            
            if hasattr(self, "lbl_fps_stat") and self.lbl_fps_stat:
                self.lbl_fps_stat.setText(f"{fps_icon} {fps:.1f} FPS")
                self.lbl_fps_stat.setStyleSheet(f"color: {fps_color}; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
            
            # Obciążenie CPU
            cpu_pct = 0.0
            try:
                import psutil
                if not hasattr(self, "_proc_handle"):
                    self._proc_handle = psutil.Process()
                cpu_pct = self._proc_handle.cpu_percent(interval=None)
            except Exception:
                pass
            
            if cpu_pct < 35.0:
                cpu_color = "#38bdf8"
            elif cpu_pct < 70.0:
                cpu_color = "#f59e0b"
            else:
                cpu_color = "#f43f5e"
                
            if hasattr(self, "lbl_cpu_stat") and self.lbl_cpu_stat:
                self.lbl_cpu_stat.setText(f"⚡ CPU: {cpu_pct:.1f}%")
                self.lbl_cpu_stat.setStyleSheet(f"color: {cpu_color}; font-size: 8.5px; font-weight: bold; font-family: 'Consolas';")
            
            # Profil i czas renderu GPU
            gpu_tier = getattr(self.gl_widget, "gpu_tier", "medium").upper()
            gpu_name = getattr(self.gl_widget, "gpu_renderer_short", "GLSL 120")
            if hasattr(self, "lbl_gpu_stat") and self.lbl_gpu_stat:
                self.lbl_gpu_stat.setText(f"🎮 GPU: {gpu_name} ({frame_ms:.1f}ms) [{gpu_tier}]")
                
            # Rozdzielczość bufora OpenGL
            if hasattr(self, "gl_widget") and self.gl_widget and hasattr(self, "lbl_res_stat") and self.lbl_res_stat:
                w = self.gl_widget.width()
                h = self.gl_widget.height()
                self.lbl_res_stat.setText(f"📐 {w}x{h}")
                
            # Poziom powiększenia 3D
            if hasattr(self, "gl_widget") and self.gl_widget and hasattr(self, "lbl_zoom_stat") and self.lbl_zoom_stat:
                sc = getattr(self.gl_widget, "scale_factor", 1.0)
                self.lbl_zoom_stat.setText(f"🔍 {sc:.1f}x")
        except Exception:
            pass

    def _zoom_in_3d(self):
        """Powiększa skalę obiektu 3D w Shader Lab."""
        if hasattr(self, "gl_widget") and self.gl_widget:
            self.gl_widget.scale_factor = min(5.0, round(getattr(self.gl_widget, "scale_factor", 1.0) + 0.15, 2))
            if hasattr(self, "lbl_zoom_stat") and self.lbl_zoom_stat:
                self.lbl_zoom_stat.setText(f"🔍 {self.gl_widget.scale_factor:.1f}x")
            self.gl_widget.update()

    def _zoom_out_3d(self):
        """Pomniejsza skalę obiektu 3D w Shader Lab."""
        if hasattr(self, "gl_widget") and self.gl_widget:
            self.gl_widget.scale_factor = max(0.2, round(getattr(self.gl_widget, "scale_factor", 1.0) - 0.15, 2))
            if hasattr(self, "lbl_zoom_stat") and self.lbl_zoom_stat:
                self.lbl_zoom_stat.setText(f"🔍 {self.gl_widget.scale_factor:.1f}x")
            self.gl_widget.update()

    def showEvent(self, event):
        super().showEvent(event)
        if getattr(self, "net_data_timer", None) is not None and not self.net_data_timer.isActive():
            self.net_data_timer.start(2000)
        if getattr(self, "telemetry_timer", None) is not None and not self.telemetry_timer.isActive():
            self.telemetry_timer.start(250)
        self.fetch_parent_net_data()

    def closeEvent(self, event):
        import logging
        if getattr(self, "telemetry_timer", None) is not None:
            self.telemetry_timer.stop()
        if getattr(self, "net_data_timer", None) is not None:
            self.net_data_timer.stop()
        if getattr(self, "local_audio_engine", False) and self.audio_engine:
            try:
                self.audio_engine.stop()
                logging.info("Shader Lab: Zatrzymano lokalny silnik audio.")
            except Exception as e:
                logging.error(f"Shader Lab: Błąd podczas zatrzymywania lokalnego silnika: {e}")
        super().closeEvent(event)


class VeritasFloatingCompanion3D(QWidget):
    """
    Samodzielny, pływający moduł wizualizacyjny 3D (Floating 3D Companion Module).
    Może być swobodnie przemieszczany po całym ekranie myszą, skalowany za pomocą
    uchwytu (QSizeGrip) oraz kółka myszy, a także natychmiastowo przełączany w tryb
    pełnoekranowy (F11 / przycisk ⛶ / Double-Click).
    """
    def __init__(self, parent_widget=None):
        super().__init__(None) # Top-level frameless window
        self.parent_widget = parent_widget
        
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        # Warstwowe okno + QOpenGLWidget na AMD RX daje czarny prostokąt.
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setAutoFillBackground(True)
        self.setFocusPolicy(Qt.StrongFocus)
        
        cfg = parent_widget.config if (parent_widget and hasattr(parent_widget, "config")) else {}
        sz = cfg.get("companion_3d_size", 250) if (isinstance(cfg, dict) or hasattr(cfg, "get")) else 250
        sz = max(150, min(1200, int(sz)))
        self.resize(sz, sz + 32)
        
        self._drag_pos = None
        self._is_dragging = False
        self._saved_floating_geom = None
        
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(0)
        
        # Cyberpunk Frame
        self.frame = QFrame()
        self.frame.setObjectName("companion_frame")
        self.frame.setStyleSheet("""
            QFrame#companion_frame {
                background-color: rgba(9, 13, 22, 245);
                border: 1.5px solid #00d4ff;
                border-radius: 8px;
            }
        """)
        f_layout = QVBoxLayout(self.frame)
        f_layout.setContentsMargins(4, 4, 4, 4)
        f_layout.setSpacing(3)
        
        # Header bar with title, rotation controls, fullscreen, Lab, close button
        h_bar = QHBoxLayout()
        h_bar.setContentsMargins(4, 1, 2, 1)
        h_bar.setSpacing(3)
        
        self.lbl_title = QLabel("🔮 3D COMPANION")
        self.lbl_title.setFont(create_font("Consolas", 7.5, bold=True))
        self.lbl_title.setStyleSheet("color: #00d4ff; background: transparent;")
        h_bar.addWidget(self.lbl_title)
        h_bar.addStretch()
        
        # 1. Rotation ON / OFF toggle button
        self.btn_rot_toggle = QPushButton("🔄 ON")
        self.btn_rot_toggle.setFixedSize(46, 16)
        self.btn_rot_toggle.setToolTip("Włącz / Wyłącz automatyczną rotację presetów")
        self.btn_rot_toggle.clicked.connect(self._toggle_rotation)
        h_bar.addWidget(self.btn_rot_toggle)
        
        # 2. Rotation Mode (RAND / SEQ / BEAT) button
        self.btn_rot_mode = QPushButton("SEQ")
        self.btn_rot_mode.setFixedSize(38, 16)
        self.btn_rot_mode.setToolTip("Tryb Rotacji: SEQ (Sekwencja) / RAND (Losowo) / BEAT (W rytm basu)")
        self.btn_rot_mode.setStyleSheet("""
            QPushButton { background: #161b26; color: #ff79c6; border: 1px solid #ff79c6; border-radius: 3px; font-size: 8px; font-weight: bold; font-family: 'Consolas'; }
            QPushButton:hover { background: #ff79c6; color: #000; }
        """)
        self.btn_rot_mode.clicked.connect(self._cycle_rotation_mode)
        h_bar.addWidget(self.btn_rot_mode)
        
        # 3. Interval cycle button (4s / 8s / 12s / 20s)
        self.btn_interval = QPushButton("4s")
        self.btn_interval.setFixedSize(26, 16)
        self.btn_interval.setToolTip("Czas zmiany presetu (Kliknij, aby zmienić interwał)")
        self.btn_interval.setStyleSheet("""
            QPushButton { background: #161b26; color: #f1fa8c; border: 1px solid #f1fa8c; border-radius: 3px; font-size: 8px; font-weight: bold; font-family: 'Consolas'; }
            QPushButton:hover { background: #f1fa8c; color: #000; }
        """)
        self.btn_interval.clicked.connect(self._cycle_interval)
        h_bar.addWidget(self.btn_interval)
        
        # 4. Fullscreen button
        self.btn_fullscreen = QPushButton("⛶")
        self.btn_fullscreen.setFixedSize(18, 16)
        self.btn_fullscreen.setToolTip("Pełny Ekran (F11 / Double-Click)")
        self.btn_fullscreen.setStyleSheet("""
            QPushButton { background: #161b26; color: #00d4ff; border: 1px solid #00d4ff; border-radius: 3px; font-size: 10px; font-weight: bold; }
            QPushButton:hover { background: #00d4ff; color: #000; }
        """)
        self.btn_fullscreen.clicked.connect(self.toggle_fullscreen)
        h_bar.addWidget(self.btn_fullscreen)
        
        # 5. Lab settings button
        self.btn_lab = QPushButton("⚙")
        self.btn_lab.setFixedSize(18, 16)
        self.btn_lab.setToolTip("Otwórz Veritas Shader Lab")
        self.btn_lab.setStyleSheet("""
            QPushButton { background: #161b26; color: #50fa7b; border: 1px solid #50fa7b; border-radius: 3px; font-size: 9px; font-weight: bold; }
            QPushButton:hover { background: #50fa7b; color: #000; }
        """)
        self.btn_lab.clicked.connect(self._open_lab)
        h_bar.addWidget(self.btn_lab)
        
        # 6. Close button
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(18, 16)
        self.btn_close.setToolTip("Zamknij Moduł (Powrót do trybu LCD)")
        self.btn_close.setStyleSheet("""
            QPushButton { background: #161b26; color: #ff5555; border: 1px solid #ff5555; border-radius: 3px; font-size: 9px; font-weight: bold; }
            QPushButton:hover { background: #ff5555; color: #000; }
        """)
        self.btn_close.clicked.connect(self._close_companion)
        h_bar.addWidget(self.btn_close)
        
        f_layout.addLayout(h_bar)
        
        # Embedded full OpenGL Shader Widget with true 1:1 3D rendering
        self.gl_widget = ShaderOpenGLWidget(self)
        audio_eng = getattr(parent_widget, "audio_engine", None) if parent_widget else None
        if audio_eng is not None:
            self.gl_widget.audio_engine = audio_eng
        self.gl_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        if parent_widget is not None:
            self.gl_widget.parent_dialog = parent_widget
        
        f_layout.addWidget(self.gl_widget, 1)
        
        # Bottom bar with navigation, preset badge and resize grip
        b_bar = QHBoxLayout()
        b_bar.setContentsMargins(2, 0, 0, 0)
        b_bar.setSpacing(3)
        
        # Prev preset button
        self.btn_prev = QPushButton("⏮")
        self.btn_prev.setFixedSize(16, 16)
        self.btn_prev.setToolTip("Poprzedni Preset")
        self.btn_prev.setStyleSheet("QPushButton { background: #121622; color: #00d4ff; border: 1px solid #1f2737; border-radius: 2px; font-size: 8px; } QPushButton:hover { background: #00d4ff; color: #000; }")
        self.btn_prev.clicked.connect(self._prev_preset)
        b_bar.addWidget(self.btn_prev)
        
        self.lbl_preset_badge = QLabel("1. Cyber Hologram")
        self.lbl_preset_badge.setFont(create_font("Consolas", 6.8, bold=True))
        self.lbl_preset_badge.setAlignment(Qt.AlignCenter)
        self.lbl_preset_badge.setStyleSheet("color: #00ffcc; background: rgba(0, 0, 0, 0.5); border-radius: 3px; padding: 1px 4px;")
        self.lbl_preset_badge.setToolTip("Kliknij, aby przeskoczyć do kolejnego presetu")
        self.lbl_preset_badge.mousePressEvent = lambda e: self._next_preset()
        b_bar.addWidget(self.lbl_preset_badge, 1)
        
        # Next preset button
        self.btn_next = QPushButton("⏭")
        self.btn_next.setFixedSize(16, 16)
        self.btn_next.setToolTip("Następny Preset")
        self.btn_next.setStyleSheet("QPushButton { background: #121622; color: #00d4ff; border: 1px solid #1f2737; border-radius: 2px; font-size: 8px; } QPushButton:hover { background: #00d4ff; color: #000; }")
        self.btn_next.clicked.connect(self._next_preset)
        b_bar.addWidget(self.btn_next)
        
        # Cyberpunk corner resize grip
        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(14, 14)
        self.size_grip.setToolTip("Chwyć, aby dowolnie przeskalować okno")
        self.size_grip.setStyleSheet("""
            QSizeGrip {
                background-color: #101622;
                border: 1px solid #00d4ff;
                border-radius: 2px;
            }
            QSizeGrip:hover {
                background-color: #00d4ff;
            }
        """)
        b_bar.addWidget(self.size_grip, 0, Qt.AlignBottom | Qt.AlignRight)
        
        f_layout.addLayout(b_bar)
        main_layout.addWidget(self.frame)
        
        # Synchronize initial button states
        self._update_controls_state()
        
        # Badge update timer
        self.badge_timer = QTimer(self)
        self.badge_timer.timeout.connect(self._update_badge)
        self.badge_timer.start(300)

    def _update_controls_state(self):
        """Aktualizuje stan przycisków rotacji (ON/OFF, SEQ/RAND, Interwał) z konfiguracji."""
        if not self.parent_widget or not hasattr(self.parent_widget, "config"):
            return
        cfg = self.parent_widget.config
        
        # 1. Rotacja ON/OFF
        is_rot = bool(cfg.get("audio_rotation_enabled", False))
        if is_rot:
            self.btn_rot_toggle.setText("🔄 ON")
            self.btn_rot_toggle.setStyleSheet("""
                QPushButton { background: #0d2818; color: #50fa7b; border: 1.2px solid #50fa7b; border-radius: 3px; font-size: 8px; font-weight: bold; font-family: 'Consolas'; }
                QPushButton:hover { background: #50fa7b; color: #000; }
            """)
        else:
            self.btn_rot_toggle.setText("⏸️ OFF")
            self.btn_rot_toggle.setStyleSheet("""
                QPushButton { background: #161b26; color: #6272a4; border: 1px solid #44475a; border-radius: 3px; font-size: 8px; font-weight: bold; font-family: 'Consolas'; }
                QPushButton:hover { background: #44475a; color: #fff; }
            """)
            
        # 2. Tryb rotacji (SEQ / RAND / BEAT)
        rot_mode = cfg.get("preset_rotation_mode", "sequential")
        if rot_mode == "sequential":
            self.btn_rot_mode.setText("SEQ")
            self.btn_rot_mode.setToolTip("Tryb: Sekwencyjny (Kolejno wg łańcucha)")
        elif rot_mode == "random":
            self.btn_rot_mode.setText("RAND")
            self.btn_rot_mode.setToolTip("Tryb: Losowy (Losowy wybór z łańcucha)")
        elif rot_mode == "beat_sync":
            self.btn_rot_mode.setText("BEAT")
            self.btn_rot_mode.setToolTip("Tryb: Beat Sync (W rytm basu)")
        else:
            self.btn_rot_mode.setText(rot_mode[:4].upper())
            
        # 3. Interwał
        sec_val = int(float(cfg.get("preset_rotation_interval", 4.0)))
        self.btn_interval.setText(f"{sec_val}s")

    def _toggle_rotation(self):
        """Włącza lub wyłącza rotację presetów."""
        if self.parent_widget and hasattr(self.parent_widget, "config"):
            cur = bool(self.parent_widget.config.get("audio_rotation_enabled", False))
            if hasattr(self.parent_widget, "toggle_audio_rotation"):
                self.parent_widget.toggle_audio_rotation(not cur)
            else:
                self.parent_widget.config.set("audio_rotation_enabled", not cur)
                self.parent_widget.config.save()
            self._update_controls_state()

    def _cycle_rotation_mode(self):
        """Przełącza tryb rotacji pomiędzy SEQ, RAND i BEAT."""
        if self.parent_widget and hasattr(self.parent_widget, "config"):
            modes = ["sequential", "random", "beat_sync"]
            cur = self.parent_widget.config.get("preset_rotation_mode", "sequential")
            if cur not in modes:
                cur = "sequential"
            nxt = modes[(modes.index(cur) + 1) % len(modes)]
            self.parent_widget.config.set("preset_rotation_mode", nxt)
            self.parent_widget.config.save()
            self._update_controls_state()

    def _cycle_interval(self):
        """Przełącza czas rotacji pomiędzy 2s, 4s, 8s, 12s, 20s."""
        if self.parent_widget and hasattr(self.parent_widget, "config"):
            intervals = [2.0, 4.0, 8.0, 12.0, 20.0]
            cur = float(self.parent_widget.config.get("preset_rotation_interval", 4.0))
            if cur not in intervals:
                cur = 4.0
            nxt = intervals[(intervals.index(cur) + 1) % len(intervals)]
            self.parent_widget.config.set("preset_rotation_interval", nxt)
            self.parent_widget.config.save()
            self._update_controls_state()

    def _next_preset(self):
        """Przełącza na kolejny preset w łańcuchu."""
        if hasattr(self, "gl_widget") and self.gl_widget:
            presets_keys = list(PRESETS.keys())
            current_preset = self.gl_widget.get_setting("preset", "1. Cyber Hologram")
            chain = self.parent_widget.config.get("preset_rotation_chain", []) if (self.parent_widget and hasattr(self.parent_widget, "config")) else []
            chain = [k for k in chain if k in presets_keys]
            pool = chain if chain else presets_keys
            if current_preset in pool:
                idx = pool.index(current_preset)
                nxt = pool[(idx + 1) % len(pool)]
            else:
                nxt = pool[0]
            if self.parent_widget and hasattr(self.parent_widget, "config"):
                self.parent_widget.config.set("preset", nxt)
                self.parent_widget.config.save()
            if hasattr(self.gl_widget, "settings"):
                self.gl_widget.settings["preset"] = nxt
            self.gl_widget.update()
            self._update_badge()

    def _prev_preset(self):
        """Przełącza na poprzedni preset w łańcuchu."""
        if hasattr(self, "gl_widget") and self.gl_widget:
            presets_keys = list(PRESETS.keys())
            current_preset = self.gl_widget.get_setting("preset", "1. Cyber Hologram")
            chain = self.parent_widget.config.get("preset_rotation_chain", []) if (self.parent_widget and hasattr(self.parent_widget, "config")) else []
            chain = [k for k in chain if k in presets_keys]
            pool = chain if chain else presets_keys
            if current_preset in pool:
                idx = pool.index(current_preset)
                prev_p = pool[(idx - 1 + len(pool)) % len(pool)]
            else:
                prev_p = pool[-1]
            if self.parent_widget and hasattr(self.parent_widget, "config"):
                self.parent_widget.config.set("preset", prev_p)
                self.parent_widget.config.save()
            if hasattr(self.gl_widget, "settings"):
                self.gl_widget.settings["preset"] = prev_p
            self.gl_widget.update()
            self._update_badge()

    def toggle_fullscreen(self):
        """Przełącza moduł pomiędzy oknem pływającym a pełnym ekranem (Full Screen)."""
        from PyQt5.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        screen_geom = screen.geometry() if screen else None
        
        if getattr(self, "_is_fullscreen", False) or self.isFullScreen():
            self._is_fullscreen = False
            self.showNormal()
            if getattr(self, "_saved_floating_geom", None) is not None:
                self.setGeometry(self._saved_floating_geom)
            else:
                self.resize(300, 332)
            self.btn_fullscreen.setText("⛶")
            self.btn_fullscreen.setToolTip("Pełny Ekran (F11 / Double-Click)")
            self.frame.setStyleSheet("""
                QFrame#companion_frame {
                    background-color: rgba(9, 13, 22, 245);
                    border: 1.5px solid #00d4ff;
                    border-radius: 8px;
                }
            """)
        else:
            self._saved_floating_geom = self.geometry()
            self._is_fullscreen = True
            if screen_geom:
                self.setGeometry(screen_geom)
            self.showFullScreen()
            self.btn_fullscreen.setText("🗗")
            self.btn_fullscreen.setToolTip("Przywróć Okno (F11 / Esc)")
            self.frame.setStyleSheet("""
                QFrame#companion_frame {
                    background-color: rgba(9, 13, 22, 255);
                    border: none;
                    border-radius: 0px;
                }
            """)
        self.raise_()
        self.activateWindow()

    def _open_lab(self):
        if self.parent_widget and hasattr(self.parent_widget, "open_shader_lab"):
            self.parent_widget.open_shader_lab()

    def _close_companion(self):
        self.hide()
        if self.parent_widget and hasattr(self.parent_widget, "config"):
            self.parent_widget.config.set("glass_plate_visual_mode", "classic")
            self.parent_widget.config.set("glass_plate_dual_companion", False)
            self.parent_widget.config.set("glass_plate_shader_bg_enabled", False)
            self.parent_widget.config.save()
            if hasattr(self.parent_widget, "canvas_widget"):
                self.parent_widget.canvas_widget.update()

    def _update_badge(self):
        if hasattr(self, "gl_widget") and self.gl_widget:
            curr = getattr(self.gl_widget, "active_preset_name", None)
            if not curr:
                curr = self.gl_widget.get_setting("preset", "1. Cyber Hologram")
            if curr:
                self.lbl_preset_badge.setText(curr)

    def _save_pos(self):
        if not self.isFullScreen() and self.parent_widget and hasattr(self.parent_widget, "config"):
            self.parent_widget.config.set("companion_3d_x", self.x())
            self.parent_widget.config.set("companion_3d_y", self.y())
            self.parent_widget.config.set("companion_3d_size", self.width())
            self.parent_widget.config.save()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_F11, Qt.Key_F):
            self.toggle_fullscreen()
            event.accept()
        elif event.key() == Qt.Key_Escape:
            if self.isFullScreen():
                self.toggle_fullscreen()
            else:
                self._close_companion()
            event.accept()
        elif event.key() == Qt.Key_Space:
            if hasattr(self, "gl_widget") and self.gl_widget and hasattr(self.gl_widget, "next_preset"):
                self.gl_widget.next_preset()
            event.accept()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton and not self.isFullScreen():
            self._is_dragging = True
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._is_dragging and (event.buttons() & Qt.LeftButton) and self._drag_pos and not self.isFullScreen():
            self.move(event.globalPos() - self._drag_pos)
            self._save_pos()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._is_dragging = False
            self._save_pos()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if not self.isFullScreen():
            delta = event.angleDelta().y()
            step = 25 if delta > 0 else -25
            new_w = max(150, min(1200, self.width() + step))
            self.resize(new_w, new_w + 32)
            self._save_pos()
            event.accept()
        else:
            super().wheelEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        self.toggle_fullscreen()
        event.accept()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #0b0f19;
                color: #e2e8f0;
                border: 1px solid #00d4ff;
                border-radius: 6px;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                padding: 4px;
            }
            QMenu::item {
                padding: 5px 18px 5px 24px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #00d4ff;
                color: #000000;
                font-weight: bold;
            }
        """)
        
        act_fs = menu.addAction("⛶ Pełny Ekran (F11 / Double-Click)")
        act_fs.triggered.connect(self.toggle_fullscreen)
        
        act_lab = menu.addAction("⚙ Veritas Shader Lab")
        act_lab.triggered.connect(self._open_lab)
        
        menu.addSeparator()
        
        is_k = bool(self.parent_widget.config.get("kalejdoskop_active", False)) if (self.parent_widget and hasattr(self.parent_widget, "config")) else False
        act_k = menu.addAction(f"🔮 Bryła Kalejdoskopu: {'[WŁĄCZONA]' if is_k else '[WYŁĄCZONA]'}")
        act_k.triggered.connect(self._toggle_kaleidoscope)
        
        menu.addSeparator()
        
        menu_sizes = menu.addMenu("📐 Rozmiar Okna")
        menu_sizes.setStyleSheet(menu.styleSheet())
        for sz_val, label in [(180, "Kompaktowy (180px)"), (260, "Średni (260px)"), (420, "Duży (420px)"), (600, "Kinowy (600px)")]:
            act_sz = menu_sizes.addAction(label)
            act_sz.triggered.connect(lambda checked, s=sz_val: self.resize(s, s + 32))
            
        menu.addSeparator()
        
        act_close = menu.addAction("✕ Zamknij Moduł (Powrót do LCD)")
        act_close.triggered.connect(self._close_companion)
        
        menu.exec_(event.globalPos())

    def _toggle_kaleidoscope(self):
        """Włącza lub wyłącza efekt bryły kalejdoskopu z płynnym przejściem."""
        if self.parent_widget and hasattr(self.parent_widget, "config"):
            cur = bool(self.parent_widget.config.get("kalejdoskop_active", False))
            self.parent_widget.config.set("kalejdoskop_active", not cur)
            self.parent_widget.config.save()
            if hasattr(self, "gl_widget") and self.gl_widget:
                self.gl_widget.update()

    def closeEvent(self, event):
        if getattr(self, "badge_timer", None) is not None:
            self.badge_timer.stop()
        self._save_pos()
        super().closeEvent(event)


