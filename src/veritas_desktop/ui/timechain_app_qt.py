#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — PyQt5 Modern UX Edition (v21.5.0) [WERSJA EKSPERYMENTALNA]
========================================================================
Nowoczesny, przyspieszany sprzętowo interfejs użytkownika dla Veritas L3.
Implementuje topologię Uprzęży (Harness) i rekurencyjne Powierzchnie Stanu (Fable/Mythos).

Główne cechy:
  - Glassmorphic Frameless UI (bezramkowy widget o wysokiej estetyce)
  - Interaktywny monitor wektora EEV (Epistemic Emergence Vector)
  - Emulator sygnałów BCI (wskaźniki uwagi Gamma/Alpha i Cognitive Override)
  - Wsparcie dla przeciągania plików (Drag & Drop) do stemplowania
  - Automatyczna rotacja API (Blockchain.info / Mempool.space)
"""
from __future__ import annotations
from ui_theme import configure_unclipped_tabs
from typing import Any, Dict, List, Optional, Tuple, Callable

import sys
import os
import time
import json
import hashlib
import logging
import threading
import shlex
import shutil
import subprocess
import platform
import datetime
import math
import random
import re
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from timechain_config import ConfigManager, _OPTIONAL_DEPENDENCIES, VERITAS_COLORS, get_asset_path
from capture_engine import CaptureManager

# Block FX Engine (sesja /7777) — biblioteka efektów "znaleziono blok"
try:
    import block_fx_engine as bfx
except ImportError:  # pragma: no cover — fail-soft, widget działa bez efektów
    bfx = None


if _OPTIONAL_DEPENDENCIES['pynput']:
    from pynput import keyboard

# Rozwiązanie konfliktu PyQt5 z OpenCV (cv2) na wszystkich platformach
if "QT_QPA_PLATFORM_PLUGIN_PATH" in os.environ:
    if "cv2" in os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"].lower():
        del os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"]

# Autodetekcja i automatyczna konfiguracja ścieżki wtyczek Qt na Windowsie (rozwiązuje błąd "platform plugin windows" i konflikt z OpenCV/cv2)
if sys.platform == 'win32':
    try:
        import PyQt5
        pyqt_dir = os.path.dirname(PyQt5.__file__)
        for sub in ["Qt5/plugins", "Qt/plugins", "Qt5", "plugins"]:
            plugin_dir = os.path.join(pyqt_dir, *sub.split("/"))
            if os.path.isdir(plugin_dir):
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = plugin_dir
                break
    except Exception as e:
        logging.warning(f"Nie udało się automatycznie skonfigurować ścieżki wtyczek Qt: {e}")

HAS_PYQT = True
IMPORT_ERROR_MSG = ""

try:
    from PyQt5 import sip as _qt_sip
    from PyQt5.QtCore import Qt, QPoint, QPointF, QRectF, QTimer, QThread, pyqtSignal, QSize, QRect
    from PyQt5.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QSlider, QPushButton, QFrame, QFileDialog, QMessageBox,
        QProgressBar, QScrollArea, QTabWidget, QGraphicsDropShadowEffect,
        QMenu, QAction, QDialog
    )
    from PyQt5.QtGui import QColor, QFont, QFontMetrics, QMouseEvent, QIcon, QLinearGradient, QRadialGradient, QBrush, QPalette, QPixmap, QImage, QPainter, QPen, QPolygon, QPolygonF, QPainterPath, QRegion, QBitmap, QCursor, QTransform, QWheelEvent
    from qt_compat import create_font
except ImportError as e:
    HAS_PYQT = False
    _qt_sip = None
    IMPORT_ERROR_MSG = f"Wykryto brak biblioteki PyQt5:\n{e}"
    
    # Placeholders to prevent NameError / TypeError during import parsing
    class QMainWindow: pass
    class QWidget: pass
    class QThread: pass
    class QDialog:
        Accepted = 1
        Rejected = 0
    def pyqtSignal(*args, **kwargs):
        return None

try:
    # Import silnika Veritas L3
    from pathlib import Path as _Path
    _src_root = str(_Path(__file__).resolve().parents[2])
    if _src_root not in sys.path:
        sys.path.insert(0, _src_root)
    import veritas_desktop as _vd
    _vd.install_legacy_import_aliases()
    _repo = str(_vd.repo_root())
    if _repo not in sys.path:
        sys.path.insert(0, _repo)
    from veritas_engine import (
        EpistemicEmergenceVector,
        Path,
        AdaptiveSymbolicMassController,
        SymbolicBudget,
        generate_glyph,
        generate_deterministic_seal_id,
        generate_dual_seal_id,
        compute_ecm_confidence
    )
except ImportError as e:
    if HAS_PYQT:
        HAS_PYQT = False
        IMPORT_ERROR_MSG = f"Wykryto brak silnika Veritas L3 (veritas_engine.py):\n{e}"
    
    # Placeholders to prevent NameError during import parsing
    class EpistemicEmergenceVector:
        def __init__(self, *args, **kwargs): pass
    class Path:
        def __init__(self, *args, **kwargs): pass
    class AdaptiveSymbolicMassController:
        def __init__(self, *args, **kwargs): pass
    class SymbolicBudget:
        def __init__(self, *args, **kwargs): pass
    def generate_glyph(*args, **kwargs): return ""
    def generate_deterministic_seal_id(*args, **kwargs): return ""
    def compute_ecm_confidence(*args, **kwargs): return 0

# =============================================================================
# OSCILLOSCOPE CONSTANTS (Single Source of Truth)
# =============================================================================
WAVE_HALF_AMP_PX = 14.0
WAVE_BASE_INSET_PX = 4.0
WAVE_MIN_PTS = 64
WAVE_MAX_PTS = 160
WAVE_SLOT_H = int(2 * WAVE_HALF_AMP_PX + 2 * WAVE_BASE_INSET_PX + 4)  # 40 px


def spectrum_slot_inside(display_top, display_bottom, content_top, slot_height, pad=5.0):
    """Slot spektrometru w całości wewnątrz panelu LCD.

    Pozycja „pod watermarkiem” potrafi zejść poniżej zaokrąglonego clipu
    display_path. Zostają wtedy tylko żółte czubki najgłośniejszych słupków,
    skupione w krótkim pasie. Slot jest dosuwany do dołu panelu; wysokość
    maleje dopiero gdy panel nie mieści pełnego słupka.
    """
    display_top = float(display_top)
    display_bottom = float(display_bottom)
    content_top = float(content_top)
    slot_height = max(4.0, float(slot_height))
    pad = max(0.0, float(pad))
    inner_bottom = display_bottom - pad
    inner_top = display_top + 20.0
    if inner_bottom - inner_top < 8.0:
        inner_top = display_top + pad
    avail = max(4.0, inner_bottom - inner_top)
    slot_height = min(slot_height, avail)
    slot_bottom = min(content_top + slot_height, inner_bottom)
    slot_top = slot_bottom - slot_height
    if slot_top < inner_top:
        slot_top = inner_top
        slot_bottom = min(inner_bottom, slot_top + slot_height)
        slot_top = slot_bottom - slot_height
    return slot_top, slot_bottom


def layout_spectrum_bars(start_x, end_x, slot_bottom, slot_height, num_bars, bar_gap, amplitudes):
    """Geometria słupków FFT: lista (x, y, w, h) na całym odcinku [start_x, end_x].

    Amplitudy są w jednostkach wysokości slotu (1.0 = pełny słupek). Odstęp
    maleje, gdy przy zadanej liczbie pasm nie mieści się w szerokości — słupki
    nie zwijają się w kępkę 1 px obok siebie.
    """
    start_x = float(start_x)
    end_x = float(end_x)
    n = int(num_bars) if num_bars else 1
    if n < 1:
        n = 1
    span = end_x - start_x
    if span < 1.0:
        span = float(max(n, 1))
        end_x = start_x + span
    try:
        gap = float(bar_gap)
    except (TypeError, ValueError):
        gap = 2.0
    if gap < 0.0:
        gap = 0.0
    slot_height = max(0.0, float(slot_height))
    slot_bottom = float(slot_bottom)
    if n == 1:
        gap = 0.0
        bar_w = span
    else:
        max_gap = (span - n) / float(n - 1)
        if max_gap < 0.0:
            gap = 0.0
            bar_w = span / float(n)
        else:
            gap = min(gap, max_gap)
            bar_w = (span - (n - 1) * gap) / float(n)
    if bar_w < 0.0:
        bar_w = 0.0
    amps = list(amplitudes) if amplitudes is not None else []
    if len(amps) < n:
        amps.extend(0.0 for _ in range(n - len(amps)))
    rects = []
    for i in range(n):
        try:
            amp = float(amps[i])
        except (TypeError, ValueError):
            amp = 0.0
        if amp < 0.0:
            amp = 0.0
        h = min(slot_height, amp * slot_height)
        x = start_x + i * (bar_w + gap)
        y = slot_bottom - h
        rects.append((x, y, bar_w, h))
    return rects


def _hud_t(key, default="", **kwargs):
    """Tłumaczenie etykiet HUD płytki (i18n_engine, 7 języków)."""
    try:
        from i18n_engine import _t
        return _t(key, default=default, **kwargs)
    except Exception:
        try:
            return (default or key).format(**kwargs) if kwargs else (default or key)
        except Exception:
            return default or key


def compute_wave_geometry(
    wave_data: Optional[Any],
    current_gain: float,
    current_mix: float,
    wave_w: float,
    wave_h: float,
    anim_frame: int
) -> Tuple[List[Any], float, float, float, float]:
    """
    Kalkuluje geometrię fali oscyloskopu (punkty QPointF, zaktualizowany AGC gain, mix, peak, envelope_max).
    
    Czysta, deterministyczna i stabilna funkcja matematyczna:
    - Usuwanie składowej stałej (DC offset removal)
    - Pętla AGC z adaptacyjnym attack (0.80) / release (1.04)
    - Histereza wyciszenia (0.02 / 0.008)
    - Interpolacja do optymalnej liczby punktów [WAVE_MIN_PTS..WAVE_MAX_PTS]
    - Wygładzanie 3-punktowe (filtr [0.25, 0.5, 0.25])
    - Bounded amplitude wewnątrz [-WAVE_HALF_AMP_PX, WAVE_HALF_AMP_PX]
    """
    has_real_samples = False
    samples_clean = None
    peak = 0.0
    
    if wave_data is not None and len(wave_data) > 0:
        try:
            import numpy as np
            arr = np.asarray(wave_data, dtype=np.float32)
            if arr.size > 0:
                dc_offset = float(np.mean(arr))
                samples_clean = arr - dc_offset
                peak = float(np.max(np.abs(samples_clean)))
                if peak > 0.0001:
                    has_real_samples = True
        except Exception:
            has_real_samples = False

    # Histereza przejścia (mix)
    if peak >= 0.02:
        target_mix = 1.0
    elif peak <= 0.008:
        target_mix = 0.0
    else:
        target_mix = current_mix
    new_mix = current_mix + (target_mix - current_mix) * 0.08

    # Pętla AGC (Automatic Gain Control)
    if has_real_samples and peak > 0.001:
        target_gain = 0.70 / max(peak, 0.01)
        if target_gain < current_gain:
            new_gain = max(target_gain, current_gain * 0.80)
        else:
            new_gain = min(target_gain, current_gain * 1.04)
    else:
        new_gain = current_gain + (1.0 - current_gain) * 0.05
    new_gain = max(1.0, min(10.0, new_gain))

    # Liczba punktów
    n_pts = min(WAVE_MAX_PTS, max(WAVE_MIN_PTS, int(wave_w / 4))) if wave_w > 0 else WAVE_MIN_PTS
    
    # Generowanie próbek fali rzeczywistej
    real_amps = []
    if has_real_samples and samples_clean is not None:
        try:
            import numpy as np
            src_len = len(samples_clean)
            indices = np.linspace(0, src_len - 1, n_pts)
            interp_vals = np.interp(indices, np.arange(src_len), samples_clean)
            kernel = np.array([0.25, 0.5, 0.25], dtype=np.float32)
            smoothed = np.convolve(interp_vals, kernel, mode='same')
            for val in smoothed:
                a = float(val) * new_gain * WAVE_HALF_AMP_PX
                real_amps.append(max(-WAVE_HALF_AMP_PX, min(WAVE_HALF_AMP_PX, a)))
        except Exception:
            real_amps = [0.0] * n_pts
    else:
        real_amps = [0.0] * n_pts

    # Generowanie punktów i miksowanie z falą spoczynkową (idle sine)
    points = []
    y_center = wave_h / 2.0
    envelope_max = 0.0
    
    for i in range(n_pts):
        px = (i / float(n_pts - 1)) * wave_w if n_pts > 1 else 0.0
        phase1 = anim_frame * 0.045 + (i / float(n_pts)) * 2.0 * math.pi
        phase2 = anim_frame * 0.065 + (i / float(n_pts)) * 4.0 * math.pi
        idle_amp = math.sin(phase1) * 3.5 + math.sin(phase2) * 1.5
        
        real_amp = real_amps[i] if i < len(real_amps) else 0.0
        w_amp = (1.0 - new_mix) * idle_amp + new_mix * real_amp
        w_amp = max(-WAVE_HALF_AMP_PX, min(WAVE_HALF_AMP_PX, w_amp))
        
        if abs(w_amp) > envelope_max:
            envelope_max = abs(w_amp)
            
        py = y_center - w_amp
        points.append(QPointF(px, py))

    return points, new_gain, new_mix, peak, envelope_max


def compute_symmetrical_wave_ribbon(
    pts_rel: List[Any],
    wave_w: float,
    wave_h: float,
    anim_frame: int,
    amp_limit: float = WAVE_HALF_AMP_PX,
) -> Dict[str, Any]:
    """Buduje ściśle symetryczne (L↔P oraz lustro góra↔dół) wstęgi 3D dla oscyloskopu.

    Każdy punkt i spełnia primary[i] == primary[n - 1 - i] (symetria bilateralna bez
    wygaszania fazowego nieparzystych harmonicznych — sygnał audio jest mapowany
    radialnie od osi symetrii ku krawędziom), mirror tworzy harmonijne lustro
    przeciwfazowe (3D wstęga), a back buduje głębię Z za osią główną.
    """
    n = len(pts_rel)
    if n < 3 or wave_w <= 1.0:
        return {
            "xs": [],
            "primary": [],
            "mirror": [],
            "back_upper": [],
            "back_lower": [],
            "energy": 0.0,
        }

    y_center = wave_h * 0.5
    raw = [y_center - float(pt.y()) for pt in pts_rel]
    amp_lim = max(2.0, float(amp_limit))
    amp_ratio = amp_lim / max(1.0, WAVE_HALF_AMP_PX)

    # Energia sygnału (0..1) — steruje oddechem wstęg, iskier i kalejdoskopu
    rms = math.sqrt(sum(v * v for v in raw) / float(n))
    energy = max(0.0, min(1.0, rms / max(1.0, WAVE_HALF_AMP_PX * 0.48)))

    t = float(anim_frame) * 0.032
    xs: List[float] = []
    primary: List[float] = []
    mirror: List[float] = []
    back_upper: List[float] = []
    back_lower: List[float] = []

    half_n = (n - 1) * 0.5
    max_src = float(n - 1)

    # Radialne próbkowanie sygnału audio (zero wygaszania nieparzystych harmonicznych, 100% symetrii L↔P)
    sym_raw_arr: List[float] = []
    r_arr: List[float] = []
    for i in range(n):
        r = abs(i - half_n) / half_n if half_n > 0 else 0.0
        r_arr.append(r)
        f_idx = r * max_src
        i0 = int(f_idx)
        i1 = min(n - 1, i0 + 1)
        frac = f_idx - i0
        sym_raw_arr.append((raw[i0] * (1.0 - frac) + raw[i1] * frac) * amp_ratio)

    # 3-przebiegowe jedwabiste wygładzanie (zachowuje 100% symetrię L↔P, usuwa schodkowanie HF)
    for _ in range(3):
        smoothed = [sym_raw_arr[0]] * n
        for i in range(1, n - 1):
            smoothed[i] = 0.25 * sym_raw_arr[i - 1] + 0.5 * sym_raw_arr[i] + 0.25 * sym_raw_arr[i + 1]
        smoothed[0] = sym_raw_arr[0]
        smoothed[-1] = sym_raw_arr[-1]
        sym_raw_arr = smoothed

    # Wymuś absolutną dokładność zmiennoprzecinkową symetrii L↔P
    for i in range(n // 2):
        avg_sym = 0.5 * (sym_raw_arr[i] + sym_raw_arr[n - 1 - i])
        sym_raw_arr[i] = avg_sym
        sym_raw_arr[n - 1 - i] = avg_sym

    for i in range(n):
        u = i / float(n - 1)
        r = r_arr[i]
        # Płynna koperta ascetycznego zwężenia przy brzegach (0 na końcach, 1 w centrum)
        taper = math.sin(math.pi * (0.5 * (1.0 - r))) ** 0.72
        sym_raw = sym_raw_arr[i]

        # Elegancka harmoniczna wstęga stojąca (funkcja wyłącznie r -> idealna symetria L↔P)
        breath = 0.44 + 0.56 * energy
        carrier = (
            math.cos(r * math.pi * 2.5 - t * 1.15) * (amp_lim * 0.38)
            + math.cos(r * math.pi * 5.0 + t * 0.82) * (amp_lim * 0.14)
        ) * breath

        # Fala główna (+Z) i harmonijny bliźniak przeciwfazowy tworzący przestrzenną wstęgę 3D
        p_val = (sym_raw * 0.76 + carrier) * taper
        p_val = max(-amp_lim, min(amp_lim, p_val))

        twist = math.cos(r * math.pi * 3.5 - t * 1.42 + 0.55) * (amp_lim * 0.32) * breath
        m_val = (-sym_raw * 0.66 + twist) * taper
        m_val = max(-amp_lim * 0.94, min(amp_lim * 0.94, m_val))

        # Warstwa głębi 3D (-Z): szerszy okres i lekki obrót fazowy (efekt paralaksy wstęg)
        b_carrier = (
            math.cos(r * math.pi * 2.0 - t * 0.70 + 0.85) * (amp_lim * 0.42) * (0.48 + 0.52 * energy)
        )
        bu_val = max(-amp_lim * 0.90, min(amp_lim * 0.90, (sym_raw * 0.54 + b_carrier) * taper))
        bl_val = -bu_val * 0.86

        xs.append(u * wave_w)
        primary.append(p_val)
        mirror.append(m_val)
        back_upper.append(bu_val)
        back_lower.append(bl_val)

    return {
        "xs": xs,
        "primary": primary,
        "mirror": mirror,
        "back_upper": back_upper,
        "back_lower": back_lower,
        "energy": energy,
    }


# Konfiguracja logowania z rotacją plików
def setup_logging():
    base_path = os.getenv('APPDATA') if sys.platform == 'win32' else os.path.expanduser("~")
    if not base_path:
        # FIX (audyt 2026-06): patrz analogiczna poprawka w timechain_app.py /
        # timechain_config.py._get_fernet_key — bez tego os.path.join(None,...)
        # crashuje przed try/except.
        base_path = os.path.expanduser("~")
    app_dir = os.path.join(base_path, ".TimechainWidget")
    try:
        os.makedirs(app_dir, exist_ok=True)
        log_file = os.path.join(app_dir, "timechain.log")
    except Exception:
        log_file = "timechain.log"
    
    import logging.handlers
    handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=1024*1024, backupCount=5, encoding='utf-8'
    )
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    for h in list(logger.handlers):
        logger.removeHandler(h)
    logger.addHandler(handler)
    
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    logger.addHandler(console)

setup_logging()

def global_excepthook(exctype, value, tb):
    logging.critical("Nieobsłużony wyjątek (uncaught exception):", exc_info=(exctype, value, tb))
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0,
                f"Wystąpił nieobsłużony błąd w Veritas Timechain Widget:\n\n{exctype.__name__}: {value}\n\nSzczegóły zapisano w pliku logu (.TimechainWidget/timechain.log).",
                "Błąd Krytyczny Veritas Timechain",
                0x10 | 0x10000
            )
    except Exception:
        pass
    if sys.stderr is not None:
        sys.__excepthook__(exctype, value, tb)

def install_global_excepthook():
    """Instaluje globalny hook wyjątków (log + okno błędu Win32).

    Wywoływane wyłącznie przy faktycznym starcie aplikacji (main(), także przez run.py),
    nigdy przy imporcie modułu: import w testach / narzędziach nie może podmieniać
    sys.excepthook ani pokazywać okien na pulpicie użytkownika.
    """
    sys.excepthook = global_excepthook

def _empty_pyblock_payload(**extra) -> dict:
    data = {
        "price_usd": 0.0,
        "sats_per_usd": 0,
        "btc_price_attempted": False,
        "btc_price_ok": False,
        "xtb_market_attempted": False,
        "xtb_market_ok": False,
        "fee_fastest": 0,
        "fee_halfhour": 0,
        "fee_hour": 0,
        "mempool_tx_count": 0,
        "mempool_vsize_mb": 0.0,
        "weather": {"city": "Warszawa", "forecast": []},
    }
    data.update(extra)
    return data


_XTB_KEEP_KEYS = (
    "xtb_sats_per_coin",
    "xtb_quote_ok",
    "xtb_source",
    "price_usd_blake2b",
    "sats_per_usd_blake2b",
)


def _xtb_quote_requested(cfg) -> bool:
    """HUD XBT albo token %xbt% (legacy %xtb%) w którejś linii znaku wodnego."""
    if cfg is None:
        return False
    try:
        if cfg.get("hud_show_price_blake2b", False):
            return True
        for i in range(1, 7):
            tpl = str(cfg.get(f"prompt_line_{i}", "") or "")
            if "%xbt%" in tpl or "%xtb%" in tpl:
                return True
    except Exception:
        return False
    return False


def _attach_xtb_quote(cfg, payload: dict, last_data: dict) -> None:
    """Katalog wynajmu PyBLØCK → sats/XBT. USD tylko jako BTC_USD × ten ułamek."""
    if not _xtb_quote_requested(cfg):
        return
    prev = last_data if isinstance(last_data, dict) else {}
    try:
        sess = cfg.get_requests_session() if hasattr(cfg, "get_requests_session") else None
    except Exception:
        sess = None
    if sess is None:
        import requests as _rq
        sess = _rq.Session()
    from pyblock_quote import fetch_xbt_sats_per_coin, usd_from_sats
    sats = fetch_xbt_sats_per_coin(sess)
    if not sats:
        if prev.get("xtb_quote_ok") and prev.get("xtb_sats_per_coin"):
            for k in _XTB_KEEP_KEYS:
                if k in prev:
                    payload[k] = prev[k]
        else:
            payload["xtb_quote_ok"] = False
        return
    payload["xtb_sats_per_coin"] = int(sats)
    payload["xtb_quote_ok"] = True
    payload["xtb_source"] = "pyblock-mcp-rentals"
    btc_usd = float(payload.get("price_usd") or 0)
    if btc_usd <= 0:
        btc_usd = float(prev.get("price_usd") or 0)
    if btc_usd <= 0:
        try:
            from timestamp_engine import public_chain_apis_allowed
            allow_pub = bool(cfg.get("allow_public_mempool_telemetry", True))
            if public_chain_apis_allowed(False, False, allow_pub):
                b_market = str(cfg.get("chain_b_mempool_url", "https://mempool.space") or "https://mempool.space").rstrip("/")
                r = sess.get(f"{b_market}/api/v1/prices", timeout=5)
                if r.status_code == 200:
                    btc_usd = float((r.json() or {}).get("USD") or 0)
                    if btc_usd > 0 and not payload.get("price_usd"):
                        payload["price_usd"] = btc_usd
                        payload["sats_per_usd"] = int(100_000_000 / btc_usd)
        except Exception as conv_err:
            logging.debug("[XBT] przeliczenie USD pominięte: %s", conv_err)
            btc_usd = 0.0
    usd = usd_from_sats(btc_usd, int(sats))
    if usd > 0:
        payload["price_usd_blake2b"] = usd
        payload["sats_per_usd_blake2b"] = int(100_000_000 / usd)
    elif prev.get("price_usd_blake2b") and int(prev.get("xtb_sats_per_coin") or 0) == int(sats):
        payload["price_usd_blake2b"] = prev.get("price_usd_blake2b")
        payload["sats_per_usd_blake2b"] = prev.get("sats_per_usd_blake2b", 0)


def _is_live_qt_obj(obj) -> bool:
    """Return True when a PyQt wrapper is present and its C++ object is still alive."""
    if obj is None:
        return False
    if _qt_sip is not None:
        try:
            return not bool(_qt_sip.isdeleted(obj))
        except TypeError:
            return True
    return True


def _compute_active_seal_id(host) -> str:
    """Compute dual-chain or single-chain deterministic seal ID from host state."""
    cfg = getattr(host, "config", None)
    dual_on = bool(cfg.get("dual_chain_enabled", False)) if cfg is not None and hasattr(cfg, "get") else False
    bh_a = getattr(host, "blockheight", 0)
    hash_a = getattr(host, "blockhash", "")
    bh_b = int(getattr(host, "blockheight_b", 0) or 0)
    hash_b = str(getattr(host, "blockhash_b", "") or "")
    glyph = getattr(host, "current_glyph", "")
    if dual_on and bh_b > 0 and hash_b:
        return generate_dual_seal_id(bh_a, hash_a, bh_b, hash_b, glyph, "L3")
    return generate_deterministic_seal_id(bh_a, hash_a, glyph, "L3")


def _line_scrolls(cfg, line_num) -> bool:
    try:
        return bool(cfg.get(f"line_{int(line_num)}_scroll", False))
    except Exception:
        return False


def _cloak_shader_host(host) -> None:
    """Okno FBO zostaje zmapowane dla sterownika, ale nie rysuje czarnego prostokąta."""
    if host is None or sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = int(host.winId())
        user32 = ctypes.windll.user32
        GWL_EXSTYLE = -20
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(
            hwnd,
            GWL_EXSTYLE,
            style | 0x00080000 | 0x00000020 | 0x00000080 | 0x08000000,
        )
        user32.SetLayeredWindowAttributes(hwnd, 0, 0, 0x2)
    except Exception:
        logging.debug("[Shader] cloak host pominięty", exc_info=True)


def shader_frame_has_ink(image) -> bool:
    """Klatka shadera nadaje się na tło płytki. Pusta albo czysta czerń — nie."""
    if image is None or image.isNull():
        return False
    width, height = image.width(), image.height()
    if width < 2 or height < 2:
        return False
    samples = []
    step_x = max(1, width // 48)
    step_y = max(1, height // 32)
    for y in range(0, height, step_y):
        samples.append((width // 2, y))
    for x in range(0, width, step_x):
        samples.append((x, height // 2))
    grid_x = max(1, width // 16)
    grid_y = max(1, height // 12)
    for y in range(0, height, grid_y):
        for x in range(0, width, grid_x):
            samples.append((x, y))
    for x, y in samples:
        color = image.pixelColor(x, y)
        if color.alpha() > 12 and (color.red() + color.green() + color.blue()) > 20:
            return True
    return False


def _paint_ticker_line(painter, rect, text: str) -> None:
    """Przycięta linia jedzie w lewo. Krótki napis też, bo jest powtarzany."""
    from watermark_ticker import marquee_phase
    painter.save()
    painter.setClipRect(rect)
    fm = QFontMetrics(painter.font())
    unit = (text or "").rstrip() + "   ·   "
    unit_w = max(1, fm.horizontalAdvance(unit))
    phase = marquee_phase(unit_w, time.monotonic())
    x = rect.left() - phase
    guard = 0
    while x > rect.left() - unit_w and guard < 4:
        x -= unit_w
        guard += 1
    guard = 0
    flags = Qt.AlignLeft | Qt.AlignVCenter
    while x < rect.right() and guard < 24:
        painter.drawText(QRectF(x, rect.top(), unit_w + 2, rect.height()), flags, unit)
        x += unit_w
        guard += 1
    painter.restore()


def _parent_last_good_tip(parent):
    """Ostatnia znana wysokość/hash z UI — bez spreparowanego 0."""
    height = int(getattr(parent, "blockheight", 0) or 0)
    hash_val = str(getattr(parent, "blockhash", "") or "")
    if height in (0, 848000) and (not hash_val or hash_val.startswith("00000000000000000003e4f5") or "g8h9i0j1" in hash_val):
        return 0, ""
    if height < 0:
        height = 0
    return height, hash_val


_BLOCK_HASH_RE = re.compile(r"^[0-9a-fA-F]{64}$")

# Kody daty tylko jako całe tokeny. Gołe „d” w hexie pieczęci/hasha nie jest dniem miesiąca.
_DATE_CODES = ("yyyy", "yy", "MMMM", "MM", "dddd", "ddd", "dd", "d", "HH", "mm", "ss")
_DATE_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(c) for c in _DATE_CODES) + r")(?![A-Za-z0-9])"
)


def _is_valid_block_hash(h_val) -> bool:
    """Hash bloku mainnet: dokładnie 64 hex i nie same zera (placeholder nigdy nie jest tipem)."""
    s = str(h_val or "").strip()
    return bool(_BLOCK_HASH_RE.match(s)) and set(s.lower()) != {"0"}


def _fetch_mempool_tip_atomic(session, base_url: str, timeout: int = 8) -> tuple:
    """Tip łańcucha (height + hash) z JEDNEJ odpowiedzi GET /api/blocks — element [0] to tip.

    Dla serwerów o znanych opóźnieniach generowania listy bloków (np. marcanotrades, mempool.guide)
    lub w razie timeoutu /api/blocks, natychmiast przechodzi na szybkie, lekkie zapytania
    GET /api/blocks/tip/height i /api/blocks/tip/hash.
    """
    from timechain_config import APP_VERSION as _UA_VER
    headers = {"User-Agent": f"VeritasTimechain/{_UA_VER}"}
    base_url = (base_url or "").rstrip("/")
    if not base_url:
        return 0, ""

    is_marcano = "marcanotrades" in base_url.lower()

    # Dla serwera marcanotrades (lub podobnych o wolnym /api/blocks) pobierz szybkie endpointy tipa
    if is_marcano:
        try:
            r_h = session.get(f"{base_url}/api/blocks/tip/height", headers=headers, timeout=timeout)
            r_hash = session.get(f"{base_url}/api/blocks/tip/hash", headers=headers, timeout=timeout)
            if r_h.status_code == 200 and r_hash.status_code == 200:
                h_text = r_h.text.strip()
                hash_text = r_hash.text.strip()
                if h_text.isdigit():
                    h_val = int(h_text)
                    if h_val > 0 and _is_valid_block_hash(hash_text):
                        return h_val, hash_text
        except Exception as e_m:
            logging.debug(f"[TipFetch] Direct tip endpoints failed for {base_url}: {e_m}")

    try:
        blocks_timeout = min(timeout, 3.0) if is_marcano else timeout
        r = session.get(f"{base_url}/api/blocks", headers=headers, timeout=blocks_timeout)
        if r.status_code == 200:
            arr = r.json()
            if isinstance(arr, list) and arr:
                blk = arr[0] or {}
                h_val = blk.get("height")
                hash_val = blk.get("id")
                if isinstance(h_val, int) and h_val > 0 and _is_valid_block_hash(hash_val):
                    return int(h_val), str(hash_val).strip()
    except Exception as e:
        logging.debug(f"[TipFetch] Atomic /api/blocks failed ({base_url}): {e}")

    # Szybki, lekki fallback: bezpośrednie endpointy tipa (kilka bajtów odpowiedzi)
    try:
        r_h = session.get(f"{base_url}/api/blocks/tip/height", headers=headers, timeout=min(timeout, 4))
        r_hash = session.get(f"{base_url}/api/blocks/tip/hash", headers=headers, timeout=min(timeout, 4))
        if r_h.status_code == 200 and r_hash.status_code == 200:
            h_text = r_h.text.strip()
            hash_text = r_hash.text.strip()
            if h_text.isdigit():
                h_val = int(h_text)
                if h_val > 0 and _is_valid_block_hash(hash_text):
                    return h_val, hash_text
    except Exception as e2:
        logging.debug(f"[TipFetch] Direct tip endpoints fallback failed ({base_url}): {e2}")

    return 0, ""


class APIFetchThread(QThread):
    """Wątek asynchronicznego pobierania danych o blockchainie z rotacją API."""
    data_received = pyqtSignal(int, str, dict)

    def __init__(self, parent=None):
        super().__init__(parent)

    def run(self):
        import requests
        from timechain_config import get_sovereignty_status
        from timestamp_engine import (
            validate_rpc_transport_security,
            public_chain_apis_allowed,
            resolve_bitcoin_rpc_credentials,
            fetch_chain_tip_via_rpc,
        )

        parent = self.parent()
        cfg = getattr(parent, "config", None) if parent is not None else None
        use_custom_node = bool(cfg and cfg.get("use_custom_node", False))
        sov_status = get_sovereignty_status()
        sov_active = bool(sov_status.get("active"))
        last_h, last_hash = _parent_last_good_tip(parent)
        last_data = dict(getattr(parent, "pyblock_data", None) or {})

        def _emit_frozen(reason: str, locked: bool = False):
            logging.warning("[APIFetchThread] %s — bez publicznych API, bez spreparowanego łańcucha.", reason)
            payload = dict(last_data) if last_data else _empty_pyblock_payload()
            payload["is_offline"] = True
            payload["from_cache"] = bool(last_h)
            payload["rpc_failed"] = True
            if locked:
                payload["sovereignty_locked"] = True
            emit_h = last_h if last_h else 0
            emit_hash = last_hash if last_h else ""
            self.data_received.emit(emit_h, emit_hash, payload)

        def _fetch_chain_b_tip() -> tuple:
            """Pobiera dane wysokości i hasha dla drugiego łańcucha (Chain B - CORE SHA-256d)."""
            if not cfg:
                return 0, ""
            
            # Sprawdzenie proxy Tor i sesji HTTP
            tor_proxy = cfg.get_tor_proxy_url() if hasattr(cfg, 'get_tor_proxy_url') else None
            session = cfg.get_requests_session() if hasattr(cfg, 'get_requests_session') else requests.Session()

            # 1. Priorytet: Węzeł B (własny JSON-RPC)
            if cfg.get("use_custom_node_b", False):
                b_url = cfg.get("custom_node_b_url", "http://127.0.0.1:8333")
                b_user = cfg.get("custom_node_b_user", "")
                b_pass = cfg.get("custom_node_b_pass", "")
                try:
                    from node_engine import SovereignNodeClient
                    b_client = SovereignNodeClient(b_url, b_user, b_pass, tor_proxy=tor_proxy, allow_insecure_ssl=bool(cfg.get("node_rpc_allow_insecure_ssl", False)) if cfg else False)
                    t = b_client.fetch_telemetry()
                    if t.get("height") and t.get("hash"):
                        return int(t["height"]), str(t["hash"])
                except Exception as node_b_err:
                    logging.warning(f"[Dual-Chain] Node B RPC error: {node_b_err}")
            
            # 2. Priorytet: Fallback na serwer Electrum B / Stratum (tylko jeśli jawnie włączony)
            if cfg.get("use_electrum_b_fallback", False):
                try:
                    from electrum_client import ElectrumStratumClient
                    el_b_host = cfg.get("electrum_b_host", "127.0.0.1")
                    el_b_port = int(cfg.get("electrum_b_port", 50002))
                    el_b_ssl = cfg.get("electrum_b_ssl", False)
                    el_b_client = ElectrumStratumClient(el_b_host, el_b_port, use_ssl=el_b_ssl, tor_proxy=tor_proxy, timeout=1.5)
                    el_b_data = el_b_client.fetch_telemetry()
                    if el_b_data.get("height") and el_b_data.get("hash"):
                        return int(el_b_data["height"]), str(el_b_data["hash"])
                except Exception as el_b_err:
                    logging.debug(f"[Dual-Chain] Electrum B fallback failed: {el_b_err}")

            # 3. Priorytet: Publiczny explorer Chain B (REST API) — atomowo (height+hash z 1 odpowiedzi)
            b_mempool = cfg.get("chain_b_mempool_url", "https://mempool.space").rstrip("/")
            h_b, hash_b = _fetch_mempool_tip_atomic(session, b_mempool, timeout=5)
            if h_b and hash_b:
                return h_b, hash_b

            # 4. Priorytet: Zapasowy fallback dla Chain B (Core SHA-256d)
            for b_fallback_url in ["https://blockstream.info", "https://blockchain.info"]:
                if b_fallback_url == "https://blockchain.info":
                    try:
                        resp = session.get("https://blockchain.info/latestblock", timeout=4)
                        if resp.status_code == 200:
                            data = resp.json()
                            h = data.get('height')
                            hv = data.get('hash')
                            if isinstance(h, int) and _is_valid_block_hash(hv):
                                return h, hv
                    except Exception:
                        pass
                else:
                    h_fb, hash_fb = _fetch_mempool_tip_atomic(session, b_fallback_url, timeout=4)
                    if h_fb and hash_fb:
                        return h_fb, hash_fb
            
            return 0, ""

        def _emit_success(height: int, hash_val: str, payload: dict):
            try:
                h_b, hash_b = _fetch_chain_b_tip()
                if h_b and hash_b:
                    payload["height_b"] = h_b
                    payload["hash_b"] = hash_b
            except Exception as b_fetch_err:
                logging.debug(f"[Chain B Fetch] Error in _emit_success: {b_fetch_err}")
            payload["data_source_at"] = payload.get("data_source_at") or time.time()
            try:
                from pyblock_quote import nonkyc_fetch_enabled
                if nonkyc_fetch_enabled(cfg) and not payload.get("xtb_market_attempted"):
                    prev = last_data if isinstance(last_data, dict) else {}
                    if prev.get("price_usd_xtb"):
                        payload["price_usd_xtb"] = prev["price_usd_xtb"]
                        if prev.get("xtb_market_source"):
                            payload["xtb_market_source"] = prev["xtb_market_source"]
                        payload["xtb_market_ok"] = True
                    else:
                        payload["xtb_market_ok"] = False
                    payload["xtb_market_attempted"] = True
            except Exception:
                pass
            try:
                _attach_xtb_quote(cfg, payload, last_data if isinstance(last_data, dict) else {})
            except Exception as xtb_err:
                logging.debug("[XBT] notowanie pominięte: %s", xtb_err)
            self.data_received.emit(height, hash_val, payload)

        # 1. PRIORYTET: Własny suwerenny node (JSON-RPC) — pełna suwerenność
        if use_custom_node:
            node_url, node_user, node_pass = resolve_bitcoin_rpc_credentials(cfg)
            if node_url and not validate_rpc_transport_security(node_url):
                _emit_frozen("Node RPC odrzucony — transport nie jest localhost/.onion/https", locked=True)
                return
            if node_url:
                try:
                    from node_engine import SovereignNodeClient
                    tor_proxy = cfg.get_tor_proxy_url() if hasattr(cfg, 'get_tor_proxy_url') else None
                    node_client = SovereignNodeClient(node_url, node_user, node_pass, tor_proxy=tor_proxy, allow_insecure_ssl=bool(cfg.get("node_rpc_allow_insecure_ssl", False)) if cfg else False)
                    t_data = node_client.fetch_telemetry()
                    pyblock_data = _empty_pyblock_payload(
                        fee_fastest=t_data.get("fee_fastest", 0),
                        fee_halfhour=t_data.get("fee_halfhour", 0),
                        fee_hour=t_data.get("fee_hour", 0),
                        is_offline=False,
                        use_own_node=True,
                        using_public_mempool=False,
                    )
                    pyblock_data["mempool_tx_count"] = t_data.get("mempool_tx_count", 0)
                    pyblock_data["mempool_vsize_mb"] = t_data.get("mempool_vsize_mb", 0.0)
                    pyblock_data["fee_estimate_ok"] = bool(t_data.get("fee_estimate_ok", False))
                    pyblock_data["data_source"] = "node"
                    if last_data.get("price_usd"):
                        pyblock_data["price_usd"] = last_data["price_usd"]
                        pyblock_data["sats_per_usd"] = last_data.get("sats_per_usd", 0)
                    _emit_success(int(t_data["height"]), str(t_data["hash"]), pyblock_data)
                    return
                except Exception as e:
                    logging.warning(
                        "[APIFetchThread] Własny węzeł nie odpowiedział (%s) — "
                        "spadamy na Electrum / publiczny mempool (to NIE jest pełna suwerenność).",
                        e,
                    )

        # 2. PRIORYTET: Fallback na serwer Electrum / Stratum Protocol
        if cfg.get("use_electrum_fallback", False):
            try:
                from electrum_client import ElectrumStratumClient
                el_host = cfg.get("electrum_host", "127.0.0.1")
                el_port = cfg.get("electrum_port", 50001)
                el_ssl = cfg.get("electrum_ssl", False)
                tor_proxy = cfg.get_tor_proxy_url() if hasattr(cfg, 'get_tor_proxy_url') else None

                el_client = ElectrumStratumClient(el_host, el_port, use_ssl=el_ssl, tor_proxy=tor_proxy, timeout=1.5)
                el_data = el_client.fetch_telemetry()
                
                if el_data.get("height") and el_data.get("hash"):
                    el_local = str(el_host).lower() in ("127.0.0.1", "localhost", "::1")
                    fees_ok = bool(el_data.get("fee_estimate_ok"))
                    pyblock_data = _empty_pyblock_payload(
                        fee_fastest=el_data.get("fee_fastest") if fees_ok else None,
                        fee_halfhour=el_data.get("fee_halfhour") if fees_ok else None,
                        fee_hour=el_data.get("fee_hour") if fees_ok else None,
                        is_offline=False,
                        use_own_node=el_local,
                        using_public_mempool=not el_local,
                    )
                    pyblock_data["fee_estimate_ok"] = fees_ok
                    pyblock_data["data_source"] = "electrum"
                    if last_data.get("price_usd"):
                        pyblock_data["price_usd"] = last_data["price_usd"]
                        pyblock_data["sats_per_usd"] = last_data.get("sats_per_usd", 0)
                    _emit_success(int(el_data["height"]), str(el_data["hash"]), pyblock_data)
                    logging.info("[APIFetchThread] Telemetria pobrana pomyślnie przez protokół Stratum Electrum.")
                    return
            except Exception as el_err:
                logging.debug("[APIFetchThread] Fallback Electrum nie powiódł się: %s", el_err)

        # 3. Publiczne mempoole L1-A / L1-B — po cutoverze tylko z jawnym opt-inem.
        allow_pub = bool(cfg.get("allow_public_mempool_telemetry", True)) if cfg is not None else True
        if not public_chain_apis_allowed(use_custom_node, sov_active, allow_pub):
            logging.warning(
                "[APIFetchThread] Publiczne mempoole wyłączone przez politykę. "
                "Skonfiguruj własny węzeł Bitcoin."
            )
            locked_data = _empty_pyblock_payload(sovereignty_locked=True)
            self.data_received.emit(0, "", locked_data)
            return

        # 3. Telemetria z mempooli L1-A / L1-B (opcjonalny Tor)
        network_available = True
        session = cfg.get_requests_session() if hasattr(cfg, 'get_requests_session') else requests.Session()
        try:
            session.get("https://1.1.1.1", timeout=2)
        except requests.exceptions.ConnectionError:
            network_available = False
        except Exception:
            pass

        if not network_available:
            logging.info("[APIFetchThread] Sieć jest niedostępna. Tryb offline (last-good / zera).")
            payload = dict(last_data) if last_data else _empty_pyblock_payload()
            payload["is_offline"] = True
            payload["from_cache"] = bool(last_h)
            payload["btc_price_attempted"] = True
            payload["xtb_market_attempted"] = True
            self.data_received.emit(last_h if last_h else 0, last_hash if last_h else "", payload)
            return

        pyblock_data = _empty_pyblock_payload(using_public_mempool=True, use_own_node=False)
        pyblock_data["data_source"] = "public-api"
        want_market = False
        want_btc_price = False
        want_xtb_price = False
        try:
            want_btc_price = bool(
                cfg
                and cfg.get("fetch_btc_price", True)
                and (
                    cfg.show_hud_price()
                    or cfg.get("hud_show_price_core", True)
                    or cfg.get("hud_show_pyblock_price", True)
                )
            )
            # NonKYC: sieć WYŁĄCZNIE przy świadomym opt-in (fetch_xtb_price + znacznik zgody).
            # Samo „pokazuj na HUD” nigdy nie wysyła zapytania do giełdy.
            from pyblock_quote import nonkyc_fetch_enabled
            want_xtb_price = nonkyc_fetch_enabled(cfg)
            want_market = bool(cfg and (want_btc_price or cfg.show_hud_fees() or want_xtb_price))
        except Exception:
            want_market = False
            want_btc_price = False
            want_xtb_price = False
        # Kurs/fee tylko gdy włączona warstwa rynkowa — L1-B Core jest łańcuchem z notowaniem.
        b_market = (cfg.get("chain_b_mempool_url", "https://mempool.space") if cfg else "https://mempool.space").rstrip("/")

        if want_market:
            pyblock_data["btc_price_attempted"] = True
            try:
                p_resp = session.get(f"{b_market}/api/v1/prices", timeout=5)
                if p_resp.status_code == 200:
                    p_json = p_resp.json()
                    price = float(p_json.get("USD", 0.0))
                    pyblock_data["price_usd"] = price
                    if price > 0:
                        pyblock_data["sats_per_usd"] = int(100000000 / price)
                        pyblock_data["btc_price_ok"] = True
            except Exception as e:
                logging.warning(f"[PyBlock Fetch] Price failed: {e}")

            if want_xtb_price:
                pyblock_data["xtb_market_attempted"] = True
                try:
                    # Ta sama sesja co mempool: cfg.get_requests_session() (SOCKS5 Tor, gdy tor_enabled).
                    from pyblock_quote import fetch_nonkyc_xtb_last
                    xtb_px = fetch_nonkyc_xtb_last(session, timeout=5)
                    if xtb_px:
                        pyblock_data["price_usd_xtb"] = xtb_px
                        pyblock_data["xtb_market_source"] = "nonkyc-btcb2-usdt"
                        pyblock_data["xtb_market_ok"] = True
                    else:
                        pyblock_data["xtb_market_ok"] = False
                        logging.info("[PyBlock Fetch] NonKYC XBT/USDT (BTCB2) quote unavailable (empty/invalid response).")
                except Exception as e:
                    pyblock_data["xtb_market_ok"] = False
                    logging.warning(f"[PyBlock Fetch] NonKYC XBT/USDT (BTCB2) quote failed: {e}")

            pyblock_data["fee_estimate_ok"] = False
            try:
                f_resp = session.get(f"{b_market}/api/v1/fees/recommended", timeout=5)
                if f_resp.status_code == 200:
                    f_json = f_resp.json()
                    pyblock_data["fee_fastest"] = int(f_json.get("fastestFee", 0))
                    pyblock_data["fee_halfhour"] = int(f_json.get("halfHourFee", 0))
                    pyblock_data["fee_hour"] = int(f_json.get("hourFee", 0))
                    pyblock_data["fee_estimate_ok"] = True
            except Exception as e:
                pyblock_data["fee_estimate_ok"] = False
                logging.warning(f"[PyBlock Fetch] Fees failed: {e}")

        try:
            m_resp = session.get(f"{b_market}/api/mempool", timeout=5)
            if m_resp.status_code == 200:
                m_json = m_resp.json()
                pyblock_data["mempool_tx_count"] = int(m_json.get("count", 0))
                vsize_bytes = float(m_json.get("vsize", 0.0))
                pyblock_data["mempool_vsize_mb"] = vsize_bytes / (1024.0 * 1024.0)
        except Exception as e:
            logging.warning(f"[PyBlock Fetch] Mempool failed: {e}")

        a_mempool_early = (cfg.get("chain_a_mempool_url", "https://mempool.guide") if cfg else "https://mempool.guide").rstrip("/")
        try:
            b_resp = session.get(f"{a_mempool_early}/api/blocks", timeout=5)
            if b_resp.status_code == 200:
                b_json = b_resp.json()
                recent_blocks = []
                for blk in b_json:
                    h_val = blk.get("height")
                    t_val = blk.get("timestamp")
                    tx_cnt = blk.get("tx_count", 0)
                    sz = blk.get("size", 0)
                    wt = blk.get("weight", 0)
                    ver = blk.get("version", 0x20000000)
                    if isinstance(h_val, int) and isinstance(t_val, int):
                        recent_blocks.append({
                            "height": h_val,
                            "timestamp": t_val,
                            "tx_count": tx_cnt,
                            "size": sz,
                            "weight": wt,
                            "version": ver
                        })
                pyblock_data["recent_blocks"] = recent_blocks
        except Exception as e:
            logging.warning(f"[PyBlock Fetch] Recent blocks failed: {e}")

        try:
            lat, lon = 52.2297, 21.0122
            default_city = cfg.get("weather_city_default", "Warszawa")
            pyblock_data["weather"]["city"] = default_city
            if cfg.get("weather_geoip_enabled", False):
                try:
                    geo_resp = session.get("https://ipapi.co/json/", timeout=2)
                    if geo_resp.status_code == 200:
                        geo_json = geo_resp.json()
                        city = geo_json.get("city")
                        if city:
                            pyblock_data["weather"]["city"] = city
                        lat = float(geo_json.get("latitude", lat))
                        lon = float(geo_json.get("longitude", lon))
                except Exception as geo_err:
                    logging.debug(f"[Weather IP Geo] Geolocation skipped: {geo_err}")

            w_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=temperature_2m_max,temperature_2m_min,weathercode&timezone=auto"
            w_resp = session.get(w_url, timeout=5)
            if w_resp.status_code == 200:
                w_json = w_resp.json()
                daily = w_json.get("daily", {})
                time_list = daily.get("time", [])
                temp_max_list = daily.get("temperature_2m_max", [])
                temp_min_list = daily.get("temperature_2m_min", [])
                code_list = daily.get("weathercode", [])

                import datetime
                for k in range(min(4, len(time_list))):
                    dt_str = time_list[k]
                    dt = datetime.datetime.strptime(dt_str, "%Y-%m-%d")
                    day_idx = dt.weekday()

                    code = code_list[k] if k < len(code_list) else 0
                    if code == 0:
                        icon = "☀️"
                    elif code in [1, 2, 3]:
                        icon = "⛅"
                    elif code in [45, 48]:
                        icon = "🌫"
                    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
                        icon = "🌧"
                    elif code in [71, 73, 75, 77, 85, 86]:
                        icon = "❄️"
                    elif code in [95, 96, 99]:
                        icon = "⛈"
                    else:
                        icon = "⛅"

                    pyblock_data["weather"]["forecast"].append({
                        "day_idx": day_idx,
                        "icon": icon,
                        "temp_max": int(round(temp_max_list[k])) if k < len(temp_max_list) else 20,
                        "temp_min": int(round(temp_min_list[k])) if k < len(temp_min_list) else 10
                    })

        except Exception as w_err:
            logging.warning(f"[Weather Fetch] Forecast failed: {w_err}")

        RETRY_BACKOFFS = [1, 2, 4]
        a_mempool = cfg.get("chain_a_mempool_url", "https://mempool.guide").rstrip("/")
        a_sources = [a_mempool]
        for fb_cand in ["https://mempool.guide", "https://mempool.marcanotrades.com"]:
            if fb_cand not in a_sources:
                a_sources.append(fb_cand)

        for attempt, backoff in enumerate(RETRY_BACKOFFS):
            if self.isInterruptionRequested():
                return
            # Odpytanie źródeł dla Łańcucha A (BITCOIN BIP-110 / Blake2b)
            # Izolacja konsensusowa: NIGDY nie odpytujemy mempool.space / blockchain.info dla Łańcucha A
            for src_url in a_sources:
                if self.isInterruptionRequested():
                    return
                height, hash_val = _fetch_mempool_tip_atomic(session, src_url, timeout=5)
                if height and hash_val:
                    pyblock_data["is_offline"] = False
                    if not self.isInterruptionRequested():
                        _emit_success(height, hash_val, pyblock_data)
                    return

            logging.info(f"[API Rotation] Chain A Mempool sources ({a_sources}) attempt {attempt+1}/3 failed, retrying...")
            if attempt < len(RETRY_BACKOFFS) - 1 and not self.isInterruptionRequested():
                time.sleep(backoff)

        logging.error("[API Rotation] All Chain A retry attempts exhausted. Offline last-good / zera.")
        pyblock_data["is_offline"] = True
        pyblock_data["from_cache"] = bool(last_h)
        emit_h = last_h if last_h else 0
        emit_hash = last_hash if last_h else ""
        if last_data:
            for k in ("price_usd", "price_usd_xtb", "sats_per_usd", "fee_fastest", "fee_halfhour", "fee_hour",
                      "mempool_tx_count", "mempool_vsize_mb",
                      "xtb_sats_per_coin", "xtb_quote_ok", "xtb_source",
                      "price_usd_blake2b", "sats_per_usd_blake2b"):
                if not pyblock_data.get(k) and last_data.get(k):
                    pyblock_data[k] = last_data[k]
        try:
            h_b, hash_b = _fetch_chain_b_tip()
            if h_b and hash_b:
                pyblock_data["height_b"] = h_b
                pyblock_data["hash_b"] = hash_b
        except Exception as b_fetch_err:
            logging.debug(f"[Chain B Fetch] Offline branch error: {b_fetch_err}")
        self.data_received.emit(emit_h, emit_hash, pyblock_data)


class TimechainWidgetQt(QMainWindow):
    """Główne okno widgetu oparte o design Glassmorphism."""
    hide_requested = pyqtSignal()
    show_requested = pyqtSignal()
    info_message_requested = pyqtSignal(str, str)
    error_message_requested = pyqtSignal(str, str)
    region_capture_requested = pyqtSignal(object)
    capture_progress_requested = pyqtSignal(int, int, str)

    def __init__(self):
        self.config = ConfigManager()
        super().__init__()
        self.drag_position = QPoint()
        self.blockheight = 0
        self.blockheight_b = 0
        self.current_block_received_time = time.time()
        self.block_timestamps = {}
        self.block_details = {}
        self.blockhash = ""
        self.blockhash_b = ""
        self.pyblock_data = {
            "price_usd": 0.0,
            "sats_per_usd": 0,
            "fee_fastest": 0,
            "fee_halfhour": 0,
            "fee_hour": 0,
            "mempool_tx_count": 0,
            "mempool_vsize_mb": 0.0,
            "weather": {
                "city": "Warszawa",
                "forecast": [
                    {"day_idx": 0, "icon": "☀️", "temp_max": 24, "temp_min": 13},
                    {"day_idx": 1, "icon": "⛅", "temp_max": 22, "temp_min": 12},
                    {"day_idx": 2, "icon": "🌧", "temp_max": 19, "temp_min": 10}
                ]
            }
        }
        if not self.config.get("_xtb_price_on_hud") and not os.environ.get("PYTEST_CURRENT_TEST"):
            from pyblock_quote import enable_xtb_market_quote
            enable_xtb_market_quote(self.config, True)
            self.config.set("_xtb_price_on_hud", True)
            self.config.save()
        self.glyph_seed = self.config.get("glyph_seed", "adepthus-was-here")
        self.current_glyph = "3cCdD7C5"
        self.seal_id = "0x7048e01cc73566b7"
        try:
            import duress_lock
            duress_lock.register_duress_listener(self._on_duress_wipe)
        except ImportError:
            pass
        
        # Inicjalizacja stanu wyładowań elektrycznych
        self.last_blockheight = None
        self.lightning_active = False
        self.lightning_frame = 0
        self.lightning_duration = 45
        self.sovereignty_locked = False
        self.should_invert = threading.Event()
        self._mesh_runtime = None

        # ── Block FX (sesja /7777): stan efektów per łańcuch + hover scale ──
        if bfx is not None:
            self.blockfx = {"a": bfx.blockfx_state_new(), "b": bfx.blockfx_state_new()}
            self._prev_heights = {"a": 0, "b": 0}
        self.hover_scale_current = 1.0
        self.hover_scale_target = 1.0
        self._wm_cache_key = None
        self._wm_cache_val = None

        # Ikona aplikacji Węzeł Celtycki
        celtic_icon_path = get_asset_path("celtic_knot.png")
        if os.path.exists(celtic_icon_path):
            self.setWindowIcon(QIcon(celtic_icon_path))
        
        # Offline mode flag (set by APIFetchThread when all retries fail)
        self.is_offline = False
        
        # Stamping progress state for animated mini-bar
        self.stamp_progress_val = 0
        self.stamp_progress_max = 0
        self.stamp_progress_text = ""
        self.stamp_progress_active = False
        
        # BCI Parametry
        self.alpha_power = 0.40
        self.gamma_power = 0.60
        self.cognitive_effort = 0.70
        self.attention_metric = 0.60
        
        # EEV parametry
        self.eev = EpistemicEmergenceVector(M_T=0.72, M_E=0.85, F_XYZW=0.12, D_epistemic=0.05, U_path=0.08)
        self.controller = AdaptiveSymbolicMassController()
        
        # Inicjalizacja asynchronicznego silnika przechwytywania
        self.capture_manager = CaptureManager(
            config=self.config,
            get_watermark_text_func=self.render_watermark_text,
            get_data_snapshot_func=self.get_data_snapshot,
            get_current_glyph_func=lambda: self.current_glyph,
            get_current_seal_id_func=lambda: self.seal_id,
            on_success_func=self.on_capture_success,
            on_error_func=self.on_capture_error,
            on_progress_func=self.on_capture_progress,
            on_pre_capture_func=self.on_pre_capture,
            on_post_capture_func=self.on_post_capture
        )
        
        self._hotkey_listener = None
        self.floating_companion_3d = None
        self.glass_terminal = None
        self.mining_controller = None
        
        # Połączenie bezpiecznych wątkowo sygnałów
        self.hide_requested.connect(self.hide)
        self.show_requested.connect(self.show_window_delayed)
        self.info_message_requested.connect(self.show_info_message)
        self.error_message_requested.connect(self.show_error_message)
        self.region_capture_requested.connect(self._create_region_selector)
        self.capture_progress_requested.connect(self._apply_capture_progress)

        self.start_hotkey_listener()
        
        app = QApplication.instance()
        if app:
            app.setQuitOnLastWindowClosed(False)
        self.init_ui()
        self.init_shortcuts()
        self.init_screensaver()
        self.init_mining_controller()
        QTimer.singleShot(400, self.check_first_run_onboarding)
        self.refresh_blockchain_data()
        self.update_live_data()

        # Timery
        self.api_timer = QTimer(self)
        self.api_timer.timeout.connect(self.refresh_blockchain_data)
        self.api_timer.start(60000) # 1 minuta

        self.sec_timer = QTimer(self)
        self.sec_timer.timeout.connect(self.update_live_data)
        self.sec_timer.start(1000) # 1 sekunda

        # Harmonogram cyklicznego bicia zegara (ChimeScheduler)
        try:
            from sound_engine import ChimeScheduler
            self.chime_scheduler = ChimeScheduler(self.config, lambda: self.blockheight)
            self.chime_scheduler.start()
        except Exception as e:
            logging.error(f"Nie udało się uruchomić wątku harmonogramu dzwonów: {e}")

        # Inicjalizacja wątku audio reactive
        self.audio_engine = None
        if self.config.get("audio_reactive_enabled", False):
            self.start_audio_engine()

        # Sprawdzenie zależności systemowych po załadowaniu GUI
        QTimer.singleShot(100, self.check_dependencies)

        # FIX (audyt zewnętrzny — "cicha degradacja bezpieczeństwa"): jeśli
        # ConfigManager musiał się cofnąć do _get_legacy_system_key(), dotąd był
        # o tym tylko logging.critical() — niewidoczny dla zwykłego użytkownika.
        if getattr(self.config, "security_fallback_used", False):
            QTimer.singleShot(300, self._warn_security_fallback)

    def _warn_security_fallback(self):
        QMessageBox.warning(
            self,
            "Ostrzeżenie bezpieczeństwa",
            "Nie udało się użyć bezpiecznego szyfrowania konfiguracji "
            "(brak biblioteki 'cryptography' lub błąd zapisu pliku klucza).\n\n"
            "Aplikacja tymczasowo używa słabszej metody wyprowadzania klucza "
            "(opartej o nazwę użytkownika i komputera) do ochrony zapisanych "
            "sekretów. Zainstaluj/napraw bibliotekę 'cryptography' i "
            "zrestartuj aplikację, aby przywrócić pełne szyfrowanie."
        )

    def init_ui(self):
        # Parametry okna frameless i translucent
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.update_window_flags()

        self.main_container = QWidget(self)
        self.main_container.setObjectName("MainContainer")
        self.main_container.setStyleSheet("background: transparent;")
        self.main_container.setMouseTracking(True)
        
        container_layout = QVBoxLayout(self.main_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        
        self.canvas_widget = TimechainCanvasWidget(self)
        container_layout.addWidget(self.canvas_widget)
        
        # Keep a hidden progress bar to maintain background calculations and values
        self.ecm_bar = QProgressBar(self)
        self.ecm_bar.hide()
        
        self.monitor_panel = EEVMonitorPanel(self)
        container_layout.addWidget(self.monitor_panel)
        self.monitor_panel.hide()
        
        self.setCentralWidget(self.main_container)

        # Drag and Drop support
        self.setAcceptDrops(True)
        
        # Initial size adjustment
        self.adjust_window_size()
        self._restore_initial_window_position()
        
        # Restore floating 3D companion if in dual_3d mode
        if self.config.get("glass_plate_visual_mode") == "dual_3d" and self.config.get("widget_template") == "3d_glass_plate":
            QTimer.singleShot(500, lambda: self.toggle_floating_companion(True))

    def _restore_initial_window_position(self):
        """Przywraca zapisaną pozycję okna z 'last_position' z uwzględnieniem granic monitorów."""
        try:
            pos_str = str(self.config.get("last_position", "+100+100") or "+100+100").strip()
            import re as _re
            m = _re.match(r"^([+-]?\d+)([+-]\d+)$", pos_str)
            if m:
                raw_x, raw_y = int(m.group(1)), int(m.group(2))
                w = max(100, self.width())
                h = max(100, self.height())
                safe_x, safe_y = self.config.clamp_geometry_to_screens(raw_x, raw_y, w, h, default_x=100, default_y=100)
                self.move(safe_x, safe_y)
        except Exception as e:
            logging.debug(f"[Geometry] Nie udało się przywrócić last_position: {e}")

    def nativeEvent(self, eventType, message):
        """Koryguje prostokąt WM_DPICHANGED (0x02E0) na Windows przy przejściu między
        monitorami o różnych skalach DPI (np. 200% <-> 100%), zapobiegając błędowi
        QWindowsWindow::setGeometry: Unable to set geometry (MINMAXINFO)."""
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes
                addr = int(message)
                if addr:
                    msg = wintypes.MSG.from_address(addr)
                    if msg.message == 0x02E0 and msg.lParam:  # WM_DPICHANGED
                        new_dpi = msg.wParam & 0xFFFF
                        if new_dpi > 0:
                            scale_dpr = new_dpi / 96.0
                            rc = wintypes.RECT.from_address(msg.lParam)
                            target_w, target_h = getattr(self, "_target_logical_size", (self.width(), self.height()))
                            rc.right = rc.left + int(round(max(1, target_w) * scale_dpr))
                            rc.bottom = rc.top + int(round(max(1, target_h) * scale_dpr))
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def _connect_screen_changed(self):
        wh = self.windowHandle()
        if wh is not None:
            try:
                wh.screenChanged.disconnect(self._on_screen_changed)
            except (TypeError, RuntimeError):
                pass
            wh.screenChanged.connect(self._on_screen_changed)

    def _on_screen_changed(self, screen):
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(150, self.adjust_window_size)

    def _has_pyblock_catalog_quote(self) -> bool:
        """True wyłącznie gdy katalog PyBLØCK zwrócił realny kurs sats/XBT (bez pustego '—')."""
        pdata = getattr(self, "pyblock_data", None) or {}
        if not bool(pdata.get("xtb_quote_ok")):
            return False
        try:
            return int(pdata.get("xtb_sats_per_coin") or 0) > 0
        except (TypeError, ValueError):
            return False

    def adjust_window_size(self):
        cfg = self.config.config
        tpl = cfg.get("widget_template", "glass_shadow")
        shape = cfg.get("widget_shape", "rounded_rect")
        
        # Base dimensions for templates
        if tpl == "minimalist":
            w, h = 360, 45
        elif tpl == "compact":
            w, h = 300, 180
        elif tpl == "3d_glass_plate":
            show_chain_metric = cfg.get("hud_show_dual_chain", True) or cfg.get("hud_show_blockheight", True)
            metric_heights = [
                ("hud_show_glyph", 15),
                ("hud_show_seal", 14),
                ("hud_show_pyblock_halving", 14),
                ("hud_show_pyblock_mempool", 14),
                ("hud_show_sovereignty_countdown", 15),
            ]
            base_header_h = 24  # Nagłówek górny (Title, LEDy, Swatch beat time, wskaźnik ECM)
            metrics_h = 16 if show_chain_metric else 0
            for k, h_item in metric_heights:
                if cfg.get(k, True):
                    metrics_h += h_item
            if cfg.get("hud_show_pyblock_price", True) or cfg.get("hud_show_price_core", True):
                metrics_h += 15
            if cfg.get("hud_show_price_blake2b", False) and self._has_pyblock_catalog_quote():
                metrics_h += 15
            # Osobna linia last XTB (paint robi y_offset += 15). Bez tego zjada
            # zapas clipu spektrometru i na dole zostają obcięte słupki.
            if cfg.get("hud_show_price_xtb", True):
                metrics_h += 15
            if cfg.get("hud_show_pyblock_fees", False):
                metrics_h += 14
            
            weather_h = 28 if cfg.get("hud_show_weather", True) else 0
            
            watermark_h = 0
            if cfg.get("hud_show_watermark", True):
                try:
                    from pyblock_quote import dedupe_hud_watermark_items
                    wm_items = dedupe_hud_watermark_items(self.render_watermark_lines_with_meta())
                    line_count = len(wm_items)
                except Exception:
                    line_count = sum(1 for i in range(1, 7) if cfg.get(f"line_{i}_enabled", True))
                _wm_ls = max(11.5, float(cfg.get("wm_hud_line_step", 10.5)))
                watermark_h = int(line_count * _wm_ls + 18)
            
            spec_mode = cfg.get("spectrum_visual_mode", "bars")
            if not cfg.get("audio_reactive_enabled", True):
                spec_mode = "off"
            user_spec_h = float(cfg.get("spectrum_bar_height", 25))
            glass_wave = cfg.get("glass_data_waveform_enabled", True)
            
            if spec_mode == "bars" and glass_wave:
                spec_h = int(user_spec_h + 16)
            elif spec_mode == "wave" and glass_wave:
                spec_h = int(WAVE_SLOT_H + 16)
            else:
                spec_h = 6
            
            # Przestrzeń pod płytką i marginesy dla aksamitnego, nieuciętego gradientu cienia 3D
            # (zapewnia pełne rozproszenie cienia o zasięgu do 38px z offsetem +16px/+20px)
            outer_margins = 106
            # Panel LCD jest ~44 px niższy od płytki. Bez zapasu dół słupków
            # wpada pod clip i na wierzchu zostają tylko żółte czubki.
            spectrum_clip_slack = 48 if (spec_mode != "off" and glass_wave) else 0
            # Proporcjonalna regulacja wysokości dolnej części płytki 3D (40%..300%, 100% = domyślna)
            lower_pct = max(40, min(300, int(cfg.get("glass_plate_lower_height_pct", 100) or 100)))
            base_lower_h = spec_h + spectrum_clip_slack
            if lower_pct == 100:
                scaled_lower_h = base_lower_h
            elif base_lower_h >= 40:
                scaled_lower_h = max(24, int(round(base_lower_h * (lower_pct / 100.0))))
            else:
                delta_h = int(round(((lower_pct - 100) / 100.0) * 64.0))
                scaled_lower_h = max(0, base_lower_h + delta_h)
            w = 438
            h = int(base_header_h + metrics_h + weather_h + watermark_h + scaled_lower_h + outer_margins)
        elif tpl in ["3d_cube", "shader_cube"]:
            w, h = 640, 640
        elif shape == "circle":
            w, h = 260, 260
        elif tpl == "glass_shadow":
            # Dynamic sizing emulating Tkinter
            family = cfg.get("font_family", "Consolas")
            base_size = cfg.get("base_font_size", 10)
            font_main = create_font(family, base_size)
            if cfg.get("font_weight") == "bold":
                font_main.setBold(True)
            if cfg.get("font_slant") == "italic":
                font_main.setItalic(True)
                
            fm = QFontMetrics(font_main)
            
            w_text = self.render_watermark_text()
            lines = w_text.split('\n')
            
            line_height = fm.lineSpacing()
            padding = 5
            
            text_width = max((fm.width(line) for line in lines), default=0) + 2 * padding
            text_height = line_height * len(lines) + 2 * padding
            
            ecm_val = 0
            if hasattr(self, 'ecm_bar'):
                ecm_val = self.ecm_bar.value()
            ecm_text = f"ECM: {ecm_val}%"
            font_ecm = create_font("Consolas", 8, bold=True)
            fm_ecm = QFontMetrics(font_ecm)
            ecm_w = fm_ecm.width(ecm_text)
            
            w = max(text_width, ecm_w + 30)
            ecm_height = 14
            bar_height = 3
            h = text_height + ecm_height + bar_height
        else: # classic, cyberpunk, console
            w, h = 340, 260
            
        canvas_h = h
        
        # Apply scaling options from configuration
        scale = self.config.get("widget_scale_factor", 1.0)
        # Hover scale (sesja /7777): płynne skalowanie wizualne min↔max na najechanie
        if self.config.get("hover_scale_enabled", False):
            hover = float(getattr(self, "hover_scale_current", 1.0) or 1.0)
            if hover != 1.0:
                scale = scale * hover
        w_scaled = int(w * scale)
        canvas_h_scaled = int(canvas_h * scale)
        
        h_scaled = canvas_h_scaled
        panel_visible = self.monitor_panel.isVisible()
        if panel_visible:
            h_scaled += 280
            w_scaled = max(w_scaled, 360)

        self.canvas_widget.setFixedHeight(canvas_h_scaled)

        # FIX: adjust_window_size() jest wołane m.in. co sekundę z update_live_data()
        # (tik zegara sec_timer), nie tylko przy realnej zmianie layoutu/skali/szablonu.
        # Bez tej blokady okno NAJWYŻSZEGO POZIOMU dostawało identyczne
        # setMinimumSize/setMaximumHeight/resize() ~raz na sekundę przez całą sesję,
        # co na Windows z dwoma monitorami o różnych skalach DPI prowokowało
        # powtarzane ostrzeżenia "QWindowsWindow::setGeometry: Unable to set
        # geometry..." (MINMAXINFO) — dokładnie ten sam wzorzec widoczny w logu
        # (340x260 -> 170x130 na jednym monitorze, 680x520 -> 1360x1040 na drugim,
        # zawsze dokładnie 2x). Realne wywołania Qt/OS wykonujemy tylko, gdy
        # docelowa geometria faktycznie się zmieniła od ostatniego razu.
        self._target_logical_size = (w_scaled, h_scaled)
        geometry_key = (w_scaled, h_scaled, panel_visible)
        if getattr(self, "_last_geometry_key", None) != geometry_key:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.resize(w_scaled, h_scaled)
            if not panel_visible:
                self.setMinimumSize(w_scaled, h_scaled)
                self.setMaximumSize(w_scaled, h_scaled)
            else:
                self.setMinimumSize(w_scaled, h_scaled)
                self.setMaximumHeight(10000)
                self.setMaximumWidth(16777215)
            self._last_geometry_key = geometry_key

        self.update_window_mask()

    def update_canvas_size(self):
        self.adjust_window_size()

    def update_window_mask(self):
        if not hasattr(self, "config"):
            return
            
        tpl = self.config.get("widget_template", "glass_shadow")
        if tpl in ["glass_shadow", "3d_glass_plate", "shader_cube"]:
            self.clearMask()
            return
            
        shape = self.config.get("widget_shape", "rounded_rect")
        radius = self.config.get("widget_corner_radius", 12)
        scale = self.config.get("widget_scale_factor", 1.0)
        
        if hasattr(self, "monitor_panel") and self.monitor_panel.isVisible():
            path = QPainterPath()
            rect = QRectF(self.rect())
            path.addRoundedRect(rect, 8, 8)
        elif hasattr(self, "canvas_widget"):
            rect = QRectF(0, 0, self.width(), self.canvas_widget.height())
            path = get_shape_path(rect, shape, int(radius * scale))
        else:
            path = QPainterPath()
            rect = QRectF(self.rect())
            path.addRect(rect)
            
        # FIX (High-DPI multi-monitor bug on Windows): setMask expects physical pixels in Qt 5 when scaling is enabled.
        # Scale the QPainterPath by the device pixel ratio before setting the mask.
        dpr = self.devicePixelRatioF()
        if dpr != 1.0:
            transform = QTransform().scale(dpr, dpr)
            path = transform.map(path)
            
        region = QRegion(path.toFillPolygon().toPolygon())
        self.setMask(region)

    def update_window_flags(self):
        pos = self.pos()
        flags = Qt.FramelessWindowHint
        if self.config.get("desktop_wallpaper_mode", False):
            flags |= Qt.WindowStaysOnBottomHint
            flags |= Qt.Tool
            if sys.platform.startswith('linux'):
                flags |= Qt.X11BypassWindowManagerHint
        else:
            if self.config.get("always_on_top", True):
                flags |= Qt.WindowStaysOnTopHint
            else:
                flags |= Qt.Window
                
        self.setWindowFlags(flags)
        self.move(pos)
        self.show()
        self._connect_screen_changed()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_window_mask()

    def changeEvent(self, event):
        super().changeEvent(event)
        from PyQt5.QtCore import QEvent
        screen_change = getattr(QEvent, 'ScreenChangeInternal', None)
        if event.type() in [screen_change, QEvent.WindowStateChange]:
            self.update_window_mask()

    def check_dependencies(self):
        """Prawdziwy import krytycznych i opcjonalnych bibliotek. Błąd importu jest widoczny."""
        from dependency_probe import missing_dependency_message, probe_import

        requests_probe = probe_import("requests", "requests")
        if not requests_probe["ok"]:
            QMessageBox.critical(
                self,
                "Błąd Krytyczny Zależności — Veritas L3",
                missing_dependency_message("requests", requests_probe),
            )

        optional = (
            ("qrcode", "qrcode", "generowanie kodów QR"),
            ("mss", "mss", "zrzuty ekranu / wideo"),
            ("screeninfo", "screeninfo", "wykrywanie monitorów"),
            ("opentimestamps", "opentimestamps", "OpenTimestamps notarization"),
        )
        missing_optional = []
        for import_name, dist_name, purpose in optional:
            probed = probe_import(import_name, dist_name)
            if not probed["ok"]:
                missing_optional.append(
                    f"{import_name} ({purpose}): {probed.get('error_type')}: {probed.get('error')}"
                )

        if missing_optional:
            msg = "Wykryto brak lub błąd importu opcjonalnych modułów:\n\n"
            msg += "\n".join(f"• {m}" for m in missing_optional)
            msg += "\n\nPowiązane funkcje widgetu pozostaną wyłączone. To nie jest cichy tryb zastępczy."
            QMessageBox.information(self, "Status Zależności Veritas L3", msg)

    _DURESS_WINDOW_ATTRS = (
        "glyph_seed", "current_glyph", "seal_id",
        "identity", "taproot", "taproot_address", "current_address", "identity_address",
    )

    def _on_duress_wipe(self):
        """Duress: usuwa z pamięci okna referencje do prawdziwej tożsamości i odświeża widok
        z oczyszczonej konfiguracji (profil atrapowy). Celowo bez komunikatu i bez logu."""
        import duress_lock
        duress_lock.zeroize_attrs(self, self._DURESS_WINDOW_ATTRS)
        for holder in (getattr(self, "_mesh_runtime", None), getattr(self, "controller", None)):
            if holder is not None:
                duress_lock.zeroize_attrs(holder, ("identity", "taproot"))
        self.update_live_data()

    def update_live_data(self):
        """Aktualizacja czasu swatch oraz tekstu i kodu QR watermarku w czasie rzeczywistym."""
        glyph_type = self.config.get("glyph_type", "text")
        if glyph_type == "crypto":
            pubkey = self.config.get("glyph_public_key", "")
            self.current_glyph = generate_glyph(pubkey) if pubkey else "........"
        else:
            self.glyph_seed = self.config.get("glyph_seed", "adepthus-was-here")
            self.current_glyph = generate_glyph(self.glyph_seed)
        self.seal_id = _compute_active_seal_id(self)

        self.update_ecm_bar()
        if hasattr(self, 'canvas_widget'):
            self.adjust_window_size()
            self.canvas_widget.update()
        if hasattr(self, 'monitor_panel'):
            self.monitor_panel.apply_theme_stylesheet()
            if self.monitor_panel.isVisible():
                self.monitor_panel.update_eev_display()

    def update_ecm_bar(self):
        """Oblicza i aktualizuje wskaźnik ECM na pasku postępu na podstawie konfiguracji."""
        use_custom_node = self.config.get("use_custom_node", False)
        ots_enabled = self.config.get("ots_enabled", False)
        opreturn_enabled = self.config.get("opreturn_enabled", False)
        ecm = compute_ecm_confidence(
            has_data=True,
            use_custom_node=use_custom_node,
            ots_enabled=ots_enabled,
            opreturn_enabled=opreturn_enabled
        )
        self.ecm_bar.setValue(ecm)

    def get_qr_pixmap(self, content: str, size: int = 60) -> Optional[QPixmap]:
        """Generuje kod QR o podanym rozmiarze i neonowym stylu Veritas."""
        try:
            import qrcode
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=1,
            )
            qr.add_data(content)
            qr.make(fit=True)

            # Glowing neon cyan color: #00D4FF -> (0, 212, 255, 255)
            # Transparent background -> (0, 0, 0, 0)
            pil_img = qr.make_image(fill_color=(0, 212, 255, 255), back_color=(0, 0, 0, 0))

            pil_rgba = pil_img.convert("RGBA")
            data = pil_rgba.tobytes("raw", "RGBA")
            qimg = QImage(data, pil_rgba.size[0], pil_rgba.size[1], QImage.Format_RGBA8888)

            pixmap = QPixmap.fromImage(qimg)
            return pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        except Exception as e:
            logging.error(f"Error generating QR code: {e}")
            return None

    def get_theme_palette(self) -> dict:
        """Zwraca spójną, dynamiczną paletę kolorów dla aktywnego szablonu i motywu neonowego."""
        tpl = self.config.get("widget_template", "glass_shadow")
        neon_theme = self.config.get("glass_neon_theme", "veritas")
        
        if tpl == "cyberpunk" or (tpl in ["glass_shadow", "3d_glass_plate", "3d_cube", "shader_cube"] and neon_theme == "cyberpunk"):
            return {
                "name": "cyberpunk",
                "c_neon": QColor(255, 0, 127),      # Hot Pink / Magenta
                "c_accent": QColor(0, 240, 255),    # Neon Cyan
                "c_highlight": QColor(255, 255, 255),
                "c_bg": QColor(10, 6, 18, 245),
                "hex_neon": "#FF007F",
                "hex_accent": "#00F0FF",
                "hex_text": "#00FFFF",
                "bg_css": "rgba(10, 6, 18, 0.96)",
                "border_css": "rgba(255, 0, 127, 0.75)",
                "hover_css": "rgba(255, 0, 127, 0.25)",
                "checked_css": "rgba(0, 240, 255, 0.35)",
            }
        elif tpl == "console" or (tpl in ["glass_shadow", "3d_glass_plate", "3d_cube", "shader_cube"] and neon_theme == "matrix"):
            return {
                "name": "matrix",
                "c_neon": QColor(0, 255, 65),       # Matrix Green
                "c_accent": QColor(51, 255, 178),   # Emerald Mint
                "c_highlight": QColor(220, 255, 220),
                "c_bg": QColor(5, 14, 5, 250),
                "hex_neon": "#00FF41",
                "hex_accent": "#33FFB2",
                "hex_text": "#33FF33",
                "bg_css": "rgba(5, 14, 5, 0.98)",
                "border_css": "rgba(0, 255, 65, 0.75)",
                "hover_css": "rgba(0, 255, 65, 0.25)",
                "checked_css": "rgba(51, 255, 178, 0.35)",
            }
        elif tpl == "minimalist":
            return {
                "name": "minimalist",
                "c_neon": QColor(255, 255, 255),
                "c_accent": QColor(203, 213, 224),
                "c_highlight": QColor(255, 255, 255),
                "c_bg": QColor(20, 25, 31, 240),
                "hex_neon": "#FFFFFF",
                "hex_accent": "#CBD5E0",
                "hex_text": "#CBD5E0",
                "bg_css": "rgba(20, 25, 31, 0.95)",
                "border_css": "rgba(255, 255, 255, 0.30)",
                "hover_css": "rgba(255, 255, 255, 0.15)",
                "checked_css": "rgba(255, 255, 255, 0.25)",
            }
        elif tpl in ["glass_shadow", "3d_glass_plate", "3d_cube", "shader_cube"]:
            if neon_theme == "bitcoin":
                return {
                    "name": "bitcoin",
                    "c_neon": QColor(247, 147, 26),    # Bitcoin Orange
                    "c_accent": QColor(255, 184, 77),  # Amber Gold
                    "c_highlight": QColor(255, 238, 204),
                    "c_bg": QColor(18, 12, 6, 245),
                    "hex_neon": "#F7931A",
                    "hex_accent": "#FFB84D",
                    "hex_text": "#FFB84D",
                    "bg_css": "rgba(18, 12, 6, 0.96)",
                    "border_css": "rgba(247, 147, 26, 0.75)",
                    "hover_css": "rgba(247, 147, 26, 0.25)",
                    "checked_css": "rgba(255, 184, 77, 0.35)",
                }
            elif neon_theme == "toxic":
                return {
                    "name": "toxic",
                    "c_neon": QColor(57, 255, 20),     # Toxic Green
                    "c_accent": QColor(204, 255, 0),   # Acid Lime
                    "c_highlight": QColor(240, 255, 200),
                    "c_bg": QColor(6, 16, 8, 245),
                    "hex_neon": "#39FF14",
                    "hex_accent": "#CCFF00",
                    "hex_text": "#39FF14",
                    "bg_css": "rgba(6, 16, 8, 0.96)",
                    "border_css": "rgba(57, 255, 20, 0.75)",
                    "hover_css": "rgba(57, 255, 20, 0.25)",
                    "checked_css": "rgba(204, 255, 0, 0.35)",
                }
            elif neon_theme == "outrun":
                return {
                    "name": "outrun",
                    "c_neon": QColor(255, 0, 127),     # Hot Magenta
                    "c_accent": QColor(0, 240, 255),   # Laser Cyan
                    "c_highlight": QColor(255, 255, 255),
                    "c_bg": QColor(16, 6, 20, 245),
                    "hex_neon": "#FF007F",
                    "hex_accent": "#00F0FF",
                    "hex_text": "#00F0FF",
                    "bg_css": "rgba(16, 6, 20, 0.96)",
                    "border_css": "rgba(255, 0, 127, 0.75)",
                    "hover_css": "rgba(255, 0, 127, 0.25)",
                    "checked_css": "rgba(0, 240, 255, 0.35)",
                }
            elif neon_theme == "icefire":
                return {
                    "name": "icefire",
                    "c_neon": QColor(0, 212, 255),     # Glacier Blue
                    "c_accent": QColor(255, 106, 0),   # Solar Flare
                    "c_highlight": QColor(220, 245, 255),
                    "c_bg": QColor(10, 14, 24, 245),
                    "hex_neon": "#00D4FF",
                    "hex_accent": "#FF6A00",
                    "hex_text": "#00D4FF",
                    "bg_css": "rgba(10, 14, 24, 0.96)",
                    "border_css": "rgba(0, 212, 255, 0.75)",
                    "hover_css": "rgba(0, 212, 255, 0.25)",
                    "checked_css": "rgba(255, 106, 0, 0.35)",
                }
            else: # veritas
                return {
                    "name": "veritas",
                    "c_neon": QColor(0, 212, 255),     # Veritas Cyan
                    "c_accent": QColor(245, 166, 35),  # Veritas Amber
                    "c_highlight": QColor(255, 255, 255),
                    "c_bg": QColor(9, 13, 22, 245),
                    "hex_neon": "#00D4FF",
                    "hex_accent": "#F5A623",
                    "hex_text": "#00D4FF",
                    "bg_css": "rgba(9, 13, 22, 0.96)",
                    "border_css": "rgba(0, 212, 255, 0.75)",
                    "hover_css": "rgba(0, 212, 255, 0.25)",
                    "checked_css": "rgba(245, 166, 35, 0.35)",
                }
        else: # classic, compact
            return {
                "name": "classic",
                "c_neon": QColor(0, 212, 255),
                "c_accent": QColor(245, 166, 35),
                "c_highlight": QColor(255, 255, 255),
                "c_bg": QColor(18, 28, 45, 240),
                "hex_neon": "#00D4FF",
                "hex_accent": "#F5A623",
                "hex_text": "#00D4FF",
                "bg_css": "rgba(18, 28, 45, 0.95)",
                "border_css": "rgba(0, 212, 255, 0.60)",
                "hover_css": "rgba(0, 212, 255, 0.20)",
                "checked_css": "rgba(245, 166, 35, 0.30)",
            }

    def contextMenuEvent(self, event):
        """Menu kontekstowe pod prawym przyciskiem myszy — nowoczesny, ergonomiczny układ Cyber-Glass."""
        menu = QMenu(self)
        palette = self.get_theme_palette()
        menu_stylesheet = f"""
            QMenu {{
                background-color: {palette["bg_css"]};
                color: {palette["hex_text"]};
                border: 1px solid {palette["border_css"]};
                border-radius: 8px;
                padding: 6px 4px;
                font-family: 'Segoe UI', 'DejaVu Sans', 'Inter', sans-serif;
                font-size: 9pt;
            }}
            QMenu::item {{
                padding: 6px 28px 6px 22px;
                background: transparent;
                border-radius: 4px;
                margin: 1px 4px;
            }}
            QMenu::item:selected {{
                background-color: {palette["hover_css"]};
                color: #FFFFFF;
            }}
            QMenu::item:checked {{
                background-color: {palette["checked_css"]};
                color: #FFFFFF;
                font-weight: bold;
            }}
            QMenu::item:disabled {{
                color: {palette["hex_accent"]};
                font-weight: bold;
                padding: 6px 16px;
                background: rgba(0, 0, 0, 0.25);
                border-radius: 4px;
                margin: 2px 4px 4px 4px;
            }}
            QMenu::separator {{
                height: 1px;
                background: {palette["border_css"]};
                margin: 5px 8px;
            }}
            QMenu::right-arrow {{
                margin-right: 8px;
            }}
        """
        menu.setStyleSheet(menu_stylesheet)

        # ── 1. Nagłówek statusowy (nieinteraktywny badge z wersją i trybem) ──
        from timechain_config import APP_VERSION, VERITAS_PROTOCOL_VERSION
        current_tpl = self.config.get("widget_template", "3d_glass_plate")
        cur_mode = self.config.get("app_mode", "full")
        mode_tag = "GFX Lab" if cur_mode == "full" else "Dokumenty"
        action_version = QAction(f"🔱 VERITAS {VERITAS_PROTOCOL_VERSION} • Widget v{APP_VERSION} [{mode_tag}]", self)
        action_version.setEnabled(False)
        menu.addAction(action_version)

        # ── 2. Szybkie akcje główne (Najważniejsze skróty na górze) ──
        action_live_customizer = QAction("⚡ Szybki Panel Wyglądu na Żywo (F2 / Click)...", self)
        action_live_customizer.triggered.connect(self.open_live_customizer)
        menu.addAction(action_live_customizer)

        action_settings = QAction("⚙️ Ustawienia Główne (Settings)...", self)
        action_settings.triggered.connect(self.open_settings)
        menu.addAction(action_settings)

        action_monitor = QAction("📊 Panel Monitora EEV (Ctrl+E)...", self)
        action_monitor.triggered.connect(self.toggle_monitor)
        menu.addAction(action_monitor)

        action_notary_desk = QAction("⚖️ Cyfrowe Biurko Notariusza (Notary Desk)...", self)
        action_notary_desk.triggered.connect(lambda: self.open_notary_desk())
        menu.addAction(action_notary_desk)

        action_notary_widget = QAction(f"🛡️ Veritas Notary Widget (v{_cube_lite_version()})...", self)
        action_notary_widget.triggered.connect(lambda: self.open_notary_widget())
        menu.addAction(action_notary_widget)

        menu_v13_tools = menu.addMenu("🧠 Mind Machine, BCI & Moduły v1.3")
        menu_v13_tools.setStyleSheet(menu_stylesheet)
        for _lbl, _tool in (
            ("🎧 Mind Machine AVS & BCI/EEG Studio...", "bci_avs"),
            ("📷 Live Kamera & Sensory (VERITAS-STREAM-V1)...", "live_capture"),
            ("📱 Skaner QR Air-Gap (Kamera / Obraz)...", "qr_scanner"),
            ("⚡ Podpisy Wykonalne (Capability AST / Adaptor / MAST)...", "capability"),
            ("🤖 Pakiet Modelu Domenowego (DomainModelGate)...", "domain_pack"),
        ):
            _act = QAction(_lbl, self)
            _act.triggered.connect(lambda checked=False, t=_tool: self.open_notary_tool(t))
            menu_v13_tools.addAction(_act)

        mode_label = "⚖️ Tryb: Prawno-Dowodowy (Przełącz na GFX Lab)" if cur_mode == "legal" else "🌌 Tryb: Pełny GFX (Przełącz na Dokumenty)"
        action_mode_toggle = QAction(mode_label, self)
        action_mode_toggle.triggered.connect(self.toggle_app_mode)
        menu.addAction(action_mode_toggle)

        menu.addSeparator()

        from PyQt5.QtWidgets import QActionGroup

        # ── 3. Kategoria: 🎨 Wygląd i Styl ──
        menu_appearance = menu.addMenu("🎨 Wygląd i Styl")
        menu_appearance.setStyleSheet(menu_stylesheet)

        # 3.1. Szablon widgetu (Motyw)
        menu_templates = menu_appearance.addMenu("🖌️ Szablon widgetu (Motyw)")
        menu_templates.setStyleSheet(menu_stylesheet)
        templates_map = {
            "💎 Szklana płytka 3D (3D Glass Plate)": "3d_glass_plate",
            "🎲 Kryształ 3D (Cube)": "3d_cube",
            "🔮 Kostka 3D GPU Shader (LAB)": "shader_cube",
            "🪟 Transparentny / Animowany (Glass)": "glass_shadow",
            "🌆 Cyberpunk / Neon": "cyberpunk",
            "📟 Terminal / Konsola": "console",
            "📱 Kompaktowy": "compact",
            "▫️ Minimalistyczny": "minimalist"
        }
        for name, val in templates_map.items():
            action = QAction(name, self)
            action.setCheckable(True)
            if val == current_tpl:
                action.setChecked(True)
            action.triggered.connect(lambda checked, v=val: self.set_widget_template(v))
            menu_templates.addAction(action)

        # 3.2. Kształt okna
        menu_shapes = menu_appearance.addMenu("📐 Kształt okna widgetu")
        menu_shapes.setStyleSheet(menu_stylesheet)
        shapes_map = {
            "🔲 Zaokrąglony prostokąt": "rounded_rect",
            "💎 3D Kryształ (Crystal Prism)": "crystal_prism",
            "✨ 3D Kryształowy Blok (Crystal Block)": "crystal_block",
            "🔮 Holograficzny Kryształ Demoscenowy": "crystal_hologram",
            "💊 Kapsułka (Pill)": "pill",
            "⬡ Sześciokąt (Hexagon)": "hexagon",
            "⭕ Koło (Circle)": "circle",
            "⬛ Klasyczny prostokąt": "rect"
        }
        current_shape = self.config.get("widget_shape", "rounded_rect")
        for name, val in shapes_map.items():
            action = QAction(name, self)
            action.setCheckable(True)
            if val == current_shape:
                action.setChecked(True)
            action.triggered.connect(lambda checked, v=val: self.set_widget_shape(v))
            menu_shapes.addAction(action)

        # 3.3. Kolorystyka neonów
        menu_neon_theme = menu_appearance.addMenu("🌈 Kolorystyka neonów")
        menu_neon_theme.setStyleSheet(menu_stylesheet)
        current_theme = self.config.get("glass_neon_theme", "veritas")
        theme_group = QActionGroup(self)
        theme_items = [
            ("🔱 Veritas Cyan (Standard)", "veritas"),
            ("📟 Matrix Terminal (Green/Mint)", "matrix"),
            ("❄️ Ice & Fire (Blue/Orange/Violet)", "icefire"),
            ("🌅 Outrun Sunset (Pink/Orange/Gold)", "outrun"),
            ("🔮 Cyberpunk Neon (Pink/Cyan)", "cyberpunk"),
            ("☣️ Toxic Acid (Lime/Purple/Magenta)", "toxic"),
            ("₿ Bitcoin Orange (Orange/Carbon/White)", "bitcoin")
        ]
        for t_label, t_val in theme_items:
            t_act = QAction(t_label, self)
            t_act.setCheckable(True)
            t_act.setChecked(current_theme == t_val)
            t_act.triggered.connect(lambda checked=False, tv=t_val: self.set_glass_neon_theme(tv))
            theme_group.addAction(t_act)
            menu_neon_theme.addAction(t_act)

        # 3.4. Skala widgetu
        menu_scale = menu_appearance.addMenu("🔍 Skala widgetu")
        menu_scale.setStyleSheet(menu_stylesheet)
        scale_map = {
            "50%": 0.5,
            "75%": 0.75,
            "90%": 0.9,
            "100% (Domyślna)": 1.0,
            "110%": 1.1,
            "125%": 1.25,
            "150%": 1.5,
            "175%": 1.75,
            "200%": 2.0
        }
        current_scale = self.config.get("widget_scale_factor", 1.0)
        for name, val in scale_map.items():
            action = QAction(name, self)
            action.setCheckable(True)
            if abs(val - current_scale) < 0.05:
                action.setChecked(True)
            action.triggered.connect(lambda checked, v=val: self.set_widget_scale(v))
            menu_scale.addAction(action)

        # 3.45. Proporcjonalna wysokość dolnej części płytki 3D (oscyloskop / spektrum / BG GFX)
        menu_lower_h = menu_appearance.addMenu("↕️ Wysokość dolnej części (proporcje)")
        menu_lower_h.setStyleSheet(menu_stylesheet)
        cur_lower_pct = int(self.config.get("glass_plate_lower_height_pct", 100) or 100)
        for lbl_lh, pct_val in (
            ("60% — Kompaktowa", 60),
            ("80% — Smukła", 80),
            ("100% — Standardowa", 100),
            ("140% — Rozszerzona", 140),
            ("180% — Wysoka", 180),
            ("240% — Kino / Shader 3D", 240),
        ):
            act_lh = QAction(lbl_lh, self)
            act_lh.setCheckable(True)
            if abs(cur_lower_pct - pct_val) <= 5:
                act_lh.setChecked(True)
            act_lh.triggered.connect(lambda checked, pv=pct_val: self.set_glass_plate_lower_height_pct(pv))
            menu_lower_h.addAction(act_lh)

        menu_appearance.addSeparator()

        # 3.5. Tryb tła pulpitu
        action_wallpaper = QAction("🖥️ Tło pulpitu (Wallpaper mode)", self)
        action_wallpaper.setCheckable(True)
        action_wallpaper.setChecked(self.config.get("desktop_wallpaper_mode", False))
        action_wallpaper.triggered.connect(self.toggle_wallpaper_mode)
        menu_appearance.addAction(action_wallpaper)

        action_glass_wallpaper = QAction("🖼️ Szklana płytka 3D jako tło pulpitu", self)
        action_glass_wallpaper.setCheckable(True)
        is_glass_wp = (current_tpl == "3d_glass_plate" and self.config.get("desktop_wallpaper_mode", False))
        action_glass_wallpaper.setChecked(is_glass_wp)
        action_glass_wallpaper.triggered.connect(self.set_glass_wallpaper_mode)
        menu_appearance.addAction(action_glass_wallpaper)

        # 3.6. Tryb Wizualizatora 3D
        menu_3d_mode = menu_appearance.addMenu("💎 Tryb Wizualizatora 3D")
        menu_3d_mode.setStyleSheet(menu_stylesheet)
        cur_v = self.config.get("glass_plate_visual_mode", "classic")
        if self.config.get("glass_plate_dual_companion", False):
            cur_v = "dual_3d"
        elif self.config.get("glass_plate_shader_bg_enabled", False):
            cur_v = "shader_bg"

        def set_v_mode(m):
            self.config.set("glass_plate_visual_mode", m)
            self.config.set("glass_plate_shader_bg_enabled", m == "shader_bg")
            self.config.set("glass_plate_dual_companion", m == "dual_3d")
            self.toggle_floating_companion(m == "dual_3d")
            self.config.save()
            self.canvas_widget.update()

        act_v_classic = QAction("🖥️ Klasyczne Szkło LCD (Czyste tło)" + (" ✓" if cur_v == "classic" else ""), self)
        act_v_classic.triggered.connect(lambda: set_v_mode("classic"))
        menu_3d_mode.addAction(act_v_classic)

        act_v_bg = QAction("🌌 Shader w tle Płytki" + (" ✓" if cur_v == "shader_bg" else ""), self)
        act_v_bg.triggered.connect(lambda: set_v_mode("shader_bg"))
        menu_3d_mode.addAction(act_v_bg)

        act_v_dual = QAction("💎 DUAL: Klasyczna Płytka + Obrotowy Moduł 3D" + (" ✓" if cur_v == "dual_3d" else ""), self)
        act_v_dual.triggered.connect(lambda: set_v_mode("dual_3d"))
        menu_3d_mode.addAction(act_v_dual)

        # 3.7. Opcje kostki 3D (Cube Blend / Rdzeń LAB)
        if current_tpl in ["3d_cube", "shader_cube"]:
            menu_appearance.addSeparator()
            menu_blend = menu_appearance.addMenu("🧬 Blend shadera na kostce")
            menu_blend.setStyleSheet(menu_stylesheet)
            blend_options = [
                ("0% (Tylko Tekst)", 0),
                ("25%", 25),
                ("50%", 50),
                ("75%", 75),
                ("100% (Tylko GFX Shader)", 100)
            ]
            curr_blend = self.config.get("cube_shader_blend", 0)
            for name, val in blend_options:
                action = QAction(name, self)
                action.setCheckable(True)
                if val == curr_blend:
                    action.setChecked(True)
                action.triggered.connect(lambda checked, v=val: self.set_cube_shader_blend(v))
                menu_blend.addAction(action)

            if current_tpl == "3d_cube":
                action_inner_cube = QAction("🔮 Wewnętrzny rdzeń: Żywy 3D Cube z LAB", self)
                action_inner_cube.setCheckable(True)
                action_inner_cube.setChecked(self.config.get("cube_inner_is_lab_cube", True))
                action_inner_cube.triggered.connect(lambda chk: self.toggle_inner_lab_cube(chk))
                menu_appearance.addAction(action_inner_cube)

        # ── 4. Kategoria: ✨ Efekty Wizualne i HUD ──
        menu_fx = menu.addMenu("✨ Efekty Wizualne i HUD")
        menu_fx.setStyleSheet(menu_stylesheet)

        action_shader_lab = QAction("🕹️ GFX GPU Shader Lab...", self)
        action_shader_lab.triggered.connect(self.open_shader_lab)
        menu_fx.addAction(action_shader_lab)

        # Wygaszacz ekranu GPU Shader (Screensaver 256)
        menu_screensaver = menu_fx.addMenu("🌌 Wygaszacz Ekranu GPU (Screensaver 256)")
        menu_screensaver.setStyleSheet(menu_stylesheet)

        action_ss_now = QAction("▶ Uruchom Wygaszacz Teraz (F11)", self)
        action_ss_now.triggered.connect(self.toggle_screensaver)
        menu_screensaver.addAction(action_ss_now)

        action_ss_enable = QAction("⏱️ Aktywuj autostart po bezczynności", self)
        action_ss_enable.setCheckable(True)
        action_ss_enable.setChecked(self.config.get("screensaver_enabled", False))
        action_ss_enable.triggered.connect(lambda checked: (self.config.set("screensaver_enabled", checked), self.config.save()))
        menu_screensaver.addAction(action_ss_enable)

        menu_ss_idle = menu_screensaver.addMenu("⏳ Czas bezczynności do startu")
        menu_ss_idle.setStyleSheet(menu_stylesheet)
        cur_idle = self.config.get("screensaver_idle_minutes", 5)
        for mins in [1, 2, 3, 5, 10, 15, 30]:
            act_i = QAction(f"{mins} min" + (" ✓" if cur_idle == mins else ""), self)
            act_i.triggered.connect(lambda _, m=mins: (self.config.set("screensaver_idle_minutes", m), self.config.save()))
            menu_ss_idle.addAction(act_i)

        menu_ss_interval = menu_screensaver.addMenu("🔄 Czas rotacji presetów")
        menu_ss_interval.setStyleSheet(menu_stylesheet)
        cur_int = self.config.get("screensaver_cycle_interval_sec", 30)
        for s in [10, 15, 20, 30, 45, 60, 120]:
            act_s = QAction(f"{s} sekund" + (" ✓" if cur_int == s else ""), self)
            act_s.triggered.connect(lambda _, sec=s: (self.config.set("screensaver_cycle_interval_sec", sec), self.config.save()))
            menu_ss_interval.addAction(act_s)

        action_ss_hud = QAction("📟 Nakładka telemetryczna HUD", self)
        action_ss_hud.setCheckable(True)
        action_ss_hud.setChecked(self.config.get("screensaver_show_hud", True))
        action_ss_hud.triggered.connect(lambda checked: (self.config.set("screensaver_show_hud", checked), self.config.save()))
        menu_screensaver.addAction(action_ss_hud)

        action_ss_audio = QAction("🔊 Reaktywność na muzykę 145 BPM", self)
        action_ss_audio.setCheckable(True)
        action_ss_audio.setChecked(self.config.get("screensaver_audio_reactive", True))
        action_ss_audio.triggered.connect(lambda checked: (self.config.set("screensaver_audio_reactive", checked), self.config.save()))
        menu_screensaver.addAction(action_ss_audio)

        action_ss_mining = QAction("⛏ Wygaszacz → tryb pracy kopania (WORK MODE)", self)
        action_ss_mining.setCheckable(True)
        action_ss_mining.setChecked(self.config.get("screensaver_mining_work_mode", True))
        action_ss_mining.triggered.connect(lambda checked: (self.config.set("screensaver_mining_work_mode", checked), self.config.save()))
        menu_screensaver.addAction(action_ss_mining)

        action_screensaver_quick = QAction("🌌 Pełnoekranowy Wygaszacz Ekranu (F11)...", self)
        action_screensaver_quick.triggered.connect(self.toggle_screensaver)
        menu_fx.addAction(action_screensaver_quick)

        # Regulacja rozdzielczości GFX (dla słabszych GPU / laptopów)
        menu_gfx_res = menu_fx.addMenu("⚡ Rozdzielczość GFX (Wydajność / Jakość)")
        menu_gfx_res.setStyleSheet(menu_stylesheet)
        res_opts = [
            ("🌟 Pełna 100% (Ultra / Natywna)", 1.0),
            ("⚡ Wysoka 75% (Optymalna)", 0.75),
            ("🚀 Średnia 50% (Słabsze PC — 4x lżejsza)", 0.5),
            ("🔋 Niska 35% (Maksymalna wydajność)", 0.35),
            ("🤖 Auto (Adaptacyjna detekcja sprzętu)", "auto"),
        ]
        cur_res = self.config.get("gfx_resolution_scale", 1.0)
        res_group = QActionGroup(self)
        for r_label, r_val in res_opts:
            r_act = QAction(r_label, self)
            r_act.setCheckable(True)
            if (r_val == cur_res) or (isinstance(r_val, (int, float)) and isinstance(cur_res, (int, float)) and abs(r_val - cur_res) < 0.05):
                r_act.setChecked(True)
            r_act.triggered.connect(lambda checked=False, rv=r_val: self.set_gfx_resolution_scale(rv))
            res_group.addAction(r_act)
            menu_gfx_res.addAction(r_act)

        # Tryb Ray Tracing / Silnik Renderera GLSL
        menu_raytrace = menu_fx.addMenu("🔥 Tryb Ray Tracing / Jakość Shaderów")
        menu_raytrace.setStyleSheet(menu_stylesheet)
        rt_opts = [
            ("🔥 Ultra Ray Tracing (256 st • Multi-Bounce • RTX/RX)", "ultra_rt"),
            ("💎 Wysoka PBR (128 st • Pełne cienie i okluzja)", "high"),
            ("⚖️ Standardowa (64 st • Płynne 60 FPS)", "standard"),
            ("🔋 Eco / Low (32 st • Zintegrowane GPU)", "eco"),
            ("🤖 Auto (Wykrywanie GPU w czasie rzeczywistym)", "auto"),
        ]
        cur_rt = str(self.config.get("raytracing_mode", "auto")).lower()
        rt_group = QActionGroup(self)
        for rt_label, rt_val in rt_opts:
            rt_act = QAction(rt_label, self)
            rt_act.setCheckable(True)
            if rt_val == cur_rt or (rt_val == "ultra_rt" and cur_rt == "ultra"):
                rt_act.setChecked(True)
            rt_act.triggered.connect(lambda checked=False, rv=rt_val: self.set_raytracing_mode(rv))
            rt_group.addAction(rt_act)
            menu_raytrace.addAction(rt_act)

        # Block FX (Efekty znalezienia nowego bloku BITCOIN / CORE)
        if bfx is not None:
            menu_blockfx = menu_fx.addMenu("⚡ Efekt nowego bloku BlockFX (BITCOIN / CORE)")
            menu_blockfx.setStyleSheet(menu_stylesheet)

            def _bf_theme_group(sub, key):
                grp = QActionGroup(sub)
                cur = self.config.get(f"blockfx_{key}_theme", "lightning")
                for tkey, pal in bfx.THEME_PALETTES.items():
                    act = QAction(f"{pal['label']}", sub)
                    act.setCheckable(True)
                    act.setChecked(cur == tkey)
                    act.triggered.connect(lambda checked=False, k=key, t=tkey: (
                        self.config.set(f"blockfx_{k}_theme", t), self.config.save()))
                    grp.addAction(act)
                    sub.addAction(act)

            def _bf_complexity_group(sub, key):
                grp = QActionGroup(sub)
                cur = int(self.config.get(f"blockfx_{key}_complexity", 3))
                for lvl in (1, 2, 3, 4, 5):
                    act = QAction(bfx.COMPLEXITY_LABELS[lvl], sub)
                    act.setCheckable(True)
                    act.setChecked(cur == lvl)
                    act.triggered.connect(lambda checked=False, k=key, l=lvl: (
                        self.config.set(f"blockfx_{k}_complexity", l), self.config.save()))
                    grp.addAction(act)
                    sub.addAction(act)

            def _bf_chain_submenu(sub, key, label):
                act_en = QAction(f"✅ Włączony ({label})", sub)
                act_en.setCheckable(True)
                act_en.setChecked(self.config.get(f"blockfx_{key}_enabled", True))
                act_en.triggered.connect(lambda checked, k=key: (
                    self.config.set(f"blockfx_{k}_enabled", checked), self.config.save()))
                sub.addAction(act_en)
                sub.addSeparator()
                _bf_theme_group(sub.addMenu("🎨 Motyw wyładowań"), key)
                _bf_complexity_group(sub.addMenu("🔬 Złożoność wyładowań"), key)
                mcol = sub.addMenu("🎨 Kolor efektu")
                grp_c = QActionGroup(mcol)
                cur_cm = self.config.get(f"blockfx_{key}_color_mode", "theme")
                for cm_key, cm_label in (("theme", "Motyw (stała paleta)"),
                                         ("chain", "Zsynchronizowany z kolorem łańcucha")):
                    act = QAction(cm_label, mcol)
                    act.setCheckable(True)
                    act.setChecked(cur_cm == cm_key)
                    act.triggered.connect(lambda checked=False, k=key, v=cm_key: (
                        self.config.set(f"blockfx_{k}_color_mode", v), self.config.save()))
                    grp_c.addAction(act)
                    mcol.addAction(act)
                mgra = sub.addMenu("🪨 Granit")
                grp_g = QActionGroup(mgra)
                cur_g = self.config.get("granite_variant", "grey")
                for gkey, gpal in bfx.GRANITE_VARIANTS.items():
                    act = QAction(gpal["label"], mgra)
                    act.setCheckable(True)
                    act.setChecked(cur_g == gkey)
                    act.triggered.connect(lambda checked=False, v=gkey: (
                        self.config.set("granite_variant", v), self.config.save()))
                    grp_g.addAction(act)
                    mgra.addAction(act)

            _bf_chain_submenu(menu_blockfx.addMenu("🔗 Łańcuch XBT (Blake2b)"), "a", "XBT (Blake2b)")
            _bf_chain_submenu(menu_blockfx.addMenu("🔗 Łańcuch BTC (SHA-256d)"), "b", "BTC (SHA-256d)")

        menu_fx.addSeparator()

        # Efekty 3D i optyczne
        action_tilt = QAction("📐 Efekt przechyłu 3D (3D Tilt)", self)
        action_tilt.setCheckable(True)
        action_tilt.setChecked(self.config.get("3d_tilt_enabled", True))
        action_tilt.triggered.connect(lambda checked: self.toggle_effect("3d_tilt_enabled", checked))
        menu_fx.addAction(action_tilt)

        action_ripples = QAction("🌊 Falowanie wody (Water Ripples)", self)
        action_ripples.setCheckable(True)
        action_ripples.setChecked(self.config.get("water_ripples_enabled", True))
        action_ripples.triggered.connect(lambda checked: self.toggle_effect("water_ripples_enabled", checked))
        menu_fx.addAction(action_ripples)

        action_scanlines = QAction("📺 Animacja CRT Scanlines", self)
        action_scanlines.setCheckable(True)
        action_scanlines.setChecked(self.config.get("crt_scanlines_enabled", True))
        action_scanlines.triggered.connect(lambda checked: self.toggle_effect("crt_scanlines_enabled", checked))
        menu_fx.addAction(action_scanlines)

        action_shadow = QAction("🕶️ Dynamiczny cień 3D (3D Shadow)", self)
        action_shadow.setCheckable(True)
        action_shadow.setChecked(self.config.get("shadow_3d_enabled", True))
        action_shadow.triggered.connect(lambda checked: self.toggle_effect("shadow_3d_enabled", checked))
        menu_fx.addAction(action_shadow)

        action_glass_glow = QAction("💡 Poświata neonowa krawędzi (Glow)", self)
        action_glass_glow.setCheckable(True)
        action_glass_glow.setChecked(self.config.get("glass_neon_glow_enabled", True))
        action_glass_glow.triggered.connect(lambda checked: self.toggle_effect("glass_neon_glow_enabled", checked))
        menu_fx.addAction(action_glass_glow)

        action_glass_refl = QAction("✨ Połysk szklany i refleksy (Glossy)", self)
        action_glass_refl.setCheckable(True)
        action_glass_refl.setChecked(self.config.get("glass_glossy_reflection_enabled", True))
        action_glass_refl.triggered.connect(lambda checked: self.toggle_effect("glass_glossy_reflection_enabled", checked))
        menu_fx.addAction(action_glass_refl)

        menu_fx.addSeparator()

        # Detale Szklanej Płytki 3D
        menu_glass_details = menu_fx.addMenu("🔬 Detale Szklanej Płytki 3D")
        menu_glass_details.setStyleSheet(menu_stylesheet)

        action_glass_micro = QAction("🔌 Mikro-obwody i ścieżki 3D", self)
        action_glass_micro.setCheckable(True)
        action_glass_micro.setChecked(self.config.get("glass_microcircuitry_enabled", True))
        action_glass_micro.triggered.connect(lambda checked: self.toggle_effect("glass_microcircuitry_enabled", checked))
        menu_glass_details.addAction(action_glass_micro)

        action_glass_grid = QAction("🌐 Siatka techniczna HUD", self)
        action_glass_grid.setCheckable(True)
        action_glass_grid.setChecked(self.config.get("glass_tech_grid_enabled", True))
        action_glass_grid.triggered.connect(lambda checked: self.toggle_effect("glass_tech_grid_enabled", checked))
        menu_glass_details.addAction(action_glass_grid)

        action_glass_wave = QAction("📊 Spektrometr Audio na LCD", self)
        action_glass_wave.setCheckable(True)
        action_glass_wave.setChecked(self.config.get("glass_data_waveform_enabled", True))
        action_glass_wave.triggered.connect(lambda checked: self.toggle_effect("glass_data_waveform_enabled", checked))
        menu_glass_details.addAction(action_glass_wave)

        action_glass_mist = QAction("🌫️ Mgiełka atmosferyczna i detale optyczne 3D", self)
        action_glass_mist.setCheckable(True)
        action_glass_mist.setChecked(self.config.get("glass_atmosphere_mist_enabled", True))
        action_glass_mist.triggered.connect(lambda checked: self.toggle_effect("glass_atmosphere_mist_enabled", checked))
        menu_glass_details.addAction(action_glass_mist)

        # Moduły i Wskaźniki HUD
        menu_hud_mods = menu_fx.addMenu("🛠️ Moduły i Wskaźniki HUD")
        menu_hud_mods.setStyleSheet(menu_stylesheet)
        hud_items = [
            ("📦 Wysokość bloku (Block Height)", "hud_show_blockheight"),
            ("🔱 Glif Veritas (Glyph)", "hud_show_glyph"),
            ("🆔 Identyfikator pieczęci (Seal ID)", "hud_show_seal"),
            ("⏱️ Czas Swatch (.beat)", "hud_show_swatch"),
            ("🔖 Znak wodny / Stempel (Stamp)", "hud_show_watermark"),
            ("💡 Diody statusu LED", "hud_show_leds"),
            ("🛡️ Wskaźnik zaufania ECM", "hud_show_ecm"),
            ("📐 Warstwa rynkowa (cena/fee + edukacja: dowód > kurs)", "hud_show_market_layer"),
            ("🪙 Cena Bitcoin (BTC, SHA-256d)", "hud_show_price_core"),
            ("⚡ Katalog PyBLØCK (sats/XBT) — nie cena szyny XBT", "hud_show_price_blake2b"),
            ("📈 Cena XBT (XBT/USDT)", "hud_show_price_xtb"),
            ("⏳ PyBlock: Odliczanie do Halvingu", "hud_show_pyblock_halving"),
            ("📊 PyBlock: Statystyki Mempoola", "hud_show_pyblock_mempool"),
            ("🌦️ PyBlock: Raport pogodowy", "hud_show_weather")
        ]
        for name, key in hud_items:
            act = QAction(name, self)
            act.setCheckable(True)
            default_on = key not in ("hud_show_market_layer", "hud_show_pyblock_price", "hud_show_pyblock_fees")
            act.setChecked(bool(self.config.get(key, default_on)))
            act.triggered.connect(lambda checked, k=key: self.toggle_effect(k, checked))
            menu_hud_mods.addAction(act)

        # ── 5. Kategoria: 🎵 Audio & Spektrometr ──
        menu_audio = menu.addMenu("🎵 Audio & Spektrometr")
        menu_audio.setStyleSheet(menu_stylesheet)

        action_audio = QAction("🔊 Reaktywność Audio na Żywo", self)
        action_audio.setCheckable(True)
        action_audio.setChecked(self.config.get("audio_reactive_enabled", False))
        action_audio.triggered.connect(self.toggle_audio_reactivity)
        menu_audio.addAction(action_audio)

        action_rot = QAction("🔀 Rotacja Muzyczna presetów shadera", self)
        action_rot.setCheckable(True)
        action_rot.setChecked(self.config.get("audio_rotation_enabled", False))
        action_rot.triggered.connect(self.toggle_audio_rotation)
        menu_audio.addAction(action_rot)

        menu_audio.addSeparator()

        # Ustawienia Spektrometru
        menu_spectrum = menu_audio.addMenu("🎛️ Ustawienia Spektrometru")
        menu_spectrum.setStyleSheet(menu_stylesheet)

        menu_bars = menu_spectrum.addMenu("Liczba słupków")
        menu_bars.setStyleSheet(menu_stylesheet)
        current_bars = self.config.get("spectrum_bar_count", 32)
        for bc in [16, 24, 32, 48, 64]:
            act = QAction(f"{bc} pasm" + (" ✓" if bc == current_bars else ""), self)
            act.triggered.connect(lambda _, v=bc: (self.config.set("spectrum_bar_count", v), self.config.save(), self.canvas_widget.update()))
            menu_bars.addAction(act)

        menu_gap = menu_spectrum.addMenu("Odstęp między słupkami")
        menu_gap.setStyleSheet(menu_stylesheet)
        current_gap = self.config.get("spectrum_bar_gap", 2)
        for gv in [1, 2, 3, 4]:
            label = {1: "Minimalny (1px)", 2: "Normalny (2px)", 3: "Szeroki (3px)", 4: "Bardzo szeroki (4px)"}[gv]
            act = QAction(label + (" ✓" if gv == current_gap else ""), self)
            act.triggered.connect(lambda _, v=gv: (self.config.set("spectrum_bar_gap", v), self.config.save(), self.canvas_widget.update()))
            menu_gap.addAction(act)

        menu_colors = menu_spectrum.addMenu("Schemat kolorów")
        menu_colors.setStyleSheet(menu_stylesheet)
        current_scheme = self.config.get("spectrum_color_scheme", "cyan_green")
        color_options = [
            ("cyan_green", "Cyan → Zielony (domyślny)"),
            ("fire", "Ogień (pomarańcz → czerwony)"),
            ("purple", "Fiolet (violet → magenta)"),
            ("gold", "Złoto (gold → amber)"),
            ("matrix", "Matrix (zielony → limonka)")
        ]
        for scheme_id, scheme_label in color_options:
            act = QAction(scheme_label + (" ✓" if scheme_id == current_scheme else ""), self)
            act.triggered.connect(lambda _, v=scheme_id: (self.config.set("spectrum_color_scheme", v), self.config.save(), self.canvas_widget.update()))
            menu_colors.addAction(act)

        menu_sens = menu_spectrum.addMenu("Czułość (Sensitivity)")
        menu_sens.setStyleSheet(menu_stylesheet)
        current_sens = self.config.get("spectrum_sensitivity", 1.0)
        for sv in [0.5, 0.75, 1.0, 1.5, 2.0, 3.0]:
            label = {0.5: "Niska (0.5x)", 0.75: "Obniżona (0.75x)", 1.0: "Normalna (1.0x)", 1.5: "Podwyższona (1.5x)", 2.0: "Wysoka (2.0x)", 3.0: "Maksymalna (3.0x)"}[sv]
            act = QAction(label + (" ✓" if abs(sv - current_sens) < 0.01 else ""), self)
            act.triggered.connect(lambda _, v=sv: (self.config.set("spectrum_sensitivity", v), self.config.save(), self.canvas_widget.update()))
            menu_sens.addAction(act)

        menu_peaks = menu_spectrum.addMenu("Prędkość opadania szczytów")
        menu_peaks.setStyleSheet(menu_stylesheet)
        current_decay = self.config.get("spectrum_peak_decay", 0.35)
        for dv in [0.15, 0.25, 0.35, 0.5, 0.8, 1.5]:
            label = {0.15: "Bardzo wolno", 0.25: "Wolno", 0.35: "Normalnie", 0.5: "Szybko", 0.8: "Bardzo szybko", 1.5: "Błyskawicznie"}[dv]
            act = QAction(label + (" ✓" if abs(dv - current_decay) < 0.01 else ""), self)
            act.triggered.connect(lambda _, v=dv: (self.config.set("spectrum_peak_decay", v), self.config.save(), self.canvas_widget.update()))
            menu_peaks.addAction(act)

        # Krosownica sygnałów (Audio Bus)
        menu_bus = menu_audio.addMenu("🔀 Krosownica sygnałów (Bus)")
        menu_bus.setStyleSheet(menu_stylesheet)

        menu_mix = menu_bus.addMenu("Tryb miksu")
        menu_mix.setStyleSheet(menu_stylesheet)
        current_mix = self.config.get("audio_mix_mode", "sum")
        for mid, mlabel in [("sum", "Sum (crossfade / ważona suma)"), ("max", "Max (peak hold)"), ("priority", "Priority (dominanta)")]:
            act = QAction(mlabel + (" ✓" if mid == current_mix else ""), self)
            act.triggered.connect(lambda _, v=mid: self._set_audio_mix_mode(v))
            menu_mix.addAction(act)

        menu_mgain = menu_bus.addMenu("Master gain")
        menu_mgain.setStyleSheet(menu_stylesheet)
        current_mg = self.config.get("audio_master_gain", 1.0)
        for gv in [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]:
            act = QAction(f"{gv:.2f}x" + (" ✓" if abs(gv - current_mg) < 0.01 else ""), self)
            act.triggered.connect(lambda _, v=gv: self._set_audio_master_gain(v))
            menu_mgain.addAction(act)

        source_defs = [
            ("loopback", "System / Loopback"),
            ("synthetic", "Synthetic overlay"),
            ("external", "Telemetry / External"),
            ("app_internal", "App internal (chimes)"),
            ("mic", "Mikrofon"),
        ]
        for sid, sname in source_defs:
            sub = menu_bus.addMenu(sname)
            sub.setStyleSheet(menu_stylesheet)
            en_key = f"audio_src_{sid}_enabled"
            gain_key = f"audio_src_{sid}_gain"
            en_act = QAction("Włączone" + (" ✓" if self.config.get(en_key, sid in ("loopback", "external", "app_internal")) else ""), self)
            en_act.triggered.connect(lambda _, s=sid, k=en_key: self._toggle_audio_source(s, k))
            sub.addAction(en_act)
            for gv in [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]:
                cur_g = self.config.get(gain_key, 1.0 if sid != "synthetic" else 0.35)
                act = QAction(f"Gain {gv:.2f}x" + (" ✓" if abs(gv - float(cur_g)) < 0.01 else ""), self)
                act.triggered.connect(lambda _, s=sid, k=gain_key, v=gv: self._set_audio_source_gain(s, k, v))
                sub.addAction(act)

        # ── 6. Kategoria: ⛓️ Timechain & P2P Sieć ──
        menu_chain_p2p = menu.addMenu("⛓️ Timechain & P2P Sieć")
        menu_chain_p2p.setStyleSheet(menu_stylesheet)

        # Konfiguracja animacji Timechain
        menu_chain_cfg = menu_chain_p2p.addMenu("⚙️ Konfiguracja animacji Timechain")
        menu_chain_cfg.setStyleSheet(menu_stylesheet)

        current_dir = self.config.get("chain_direction", "rtl")
        current_size = self.config.get("chain_block_size", "medium")
        current_style = self.config.get("chain_style", "hybrid")
        current_count = self.config.get("chain_block_count", 4)
        current_rot_axis = self.config.get("chain_rot_axis", "xyz")
        current_rot_dir = self.config.get("chain_rot_dir", "ccw")

        # Kierunek wejścia bloku
        menu_dir = menu_chain_cfg.addMenu("📁 Kierunek wejścia bloku")
        menu_dir.setStyleSheet(menu_stylesheet)
        dir_group = QActionGroup(self)
        dirs = [
            ("⬅️ Z prawej do lewej (Standard)", "rtl"),
            ("➡️ Z lewej do prawej", "ltr"),
            ("⬇️ Z góry do dołu (Spadek)", "ttb"),
            ("⬆️ Z dołu do góry (Wznoszenie)", "btt")
        ]
        for name, val in dirs:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_dir == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_direction", v))
            dir_group.addAction(action)
            menu_dir.addAction(action)

        # Rozmiar kostek
        menu_size = menu_chain_cfg.addMenu("📐 Rozmiar kostek")
        menu_size.setStyleSheet(menu_stylesheet)
        size_group = QActionGroup(self)
        sizes = [
            ("▫️ Małe", "small"),
            ("◽ Średnie (Standard)", "medium"),
            ("◻️ Duże", "large")
        ]
        for name, val in sizes:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_size == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_block_size", v))
            size_group.addAction(action)
            menu_size.addAction(action)

        # Styl efektów animacji
        menu_style = menu_chain_cfg.addMenu("🎨 Styl efektów animacji")
        menu_style.setStyleSheet(menu_stylesheet)
        style_group = QActionGroup(self)
        styles = [
            ("⚡ Pełny hybrydowy (Cyberpunk)", "hybrid"),
            ("📟 Deszcz cyfrowy (Matrix)", "matrix"),
            ("📐 Linie prędkości (Manga)", "manga"),
            ("💥 Fale uderzeniowe (Impact)", "shockwave")
        ]
        for name, val in styles:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_style == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_style", v))
            style_group.addAction(action)
            menu_style.addAction(action)

        # Liczba bloków w łańcuchu
        menu_count = menu_chain_cfg.addMenu("🔢 Liczba bloków w łańcuchu")
        menu_count.setStyleSheet(menu_stylesheet)
        count_group = QActionGroup(self)
        counts = [
            ("3 bloki", 3),
            ("4 bloki (Standard)", 4),
            ("5 bloków", 5),
            ("6 bloków", 6)
        ]
        for name, val in counts:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_count == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_block_count", v))
            count_group.addAction(action)
            menu_count.addAction(action)

        # Krawędź przebiegu łańcucha
        menu_edge = menu_chain_cfg.addMenu("📁 Krawędź przebiegu łańcucha")
        menu_edge.setStyleSheet(menu_stylesheet)
        edge_group = QActionGroup(self)
        edges = [
            ("Klasyczny dół (HUD)", "bottom"),
            ("Dolna krawędź frontu", "cube_bottom_front"),
            ("Boczna krawędź głębokości", "cube_right_depth"),
            ("Pionowa krawędź centralna", "cube_vertical_center"),
            ("Skośna orbita 3D (Saturn)", "orbit_saturn")
        ]
        current_edge = self.config.get("chain_edge_layout", "bottom")
        for name, val in edges:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_edge == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_edge_layout", v))
            edge_group.addAction(action)
            menu_edge.addAction(action)

        # Oś obrotu kostek
        menu_rot_axis = menu_chain_cfg.addMenu("🔄 Oś obrotu kostek")
        menu_rot_axis.setStyleSheet(menu_stylesheet)
        axis_group = QActionGroup(self)
        axes = [
            ("Oś X (Pozioma)", "x"),
            ("Oś Y (Pionowa)", "y"),
            ("Oś Z (Głębokość)", "z"),
            ("Pełny obrót 3D (Standard)", "xyz")
        ]
        for name, val in axes:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_rot_axis == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_rot_axis", v))
            axis_group.addAction(action)
            menu_rot_axis.addAction(action)

        # Kierunek obrotu
        menu_rot_dir = menu_chain_cfg.addMenu("🔀 Kierunek obrotu")
        menu_rot_dir.setStyleSheet(menu_stylesheet)
        rot_dir_group = QActionGroup(self)
        rot_dirs = [
            ("Zgodnie ze wskazówkami (CW)", "cw"),
            ("Przeciwnie do wskazówek (CCW)", "ccw"),
            ("Naprzemiennie (Alternate)", "alternate")
        ]
        for name, val in rot_dirs:
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(current_rot_dir == val)
            action.triggered.connect(lambda checked, v=val: self.set_chain_config("chain_rot_dir", v))
            rot_dir_group.addAction(action)
            menu_rot_dir.addAction(action)

        menu_chain_p2p.addSeparator()

        # Narzędzia P2P & Mesh
        action_nostr = QAction("⚡ Nostr P2P Gossip (Ctrl+N)...", self)
        action_nostr.triggered.connect(self.open_nostr_dialog)
        menu_chain_p2p.addAction(action_nostr)

        action_mesh = QAction(_hud_t("menu.mesh", "🕸️ Veritas Mesh P2P (Ctrl+M)..."), self)
        action_mesh.triggered.connect(self.open_mesh_dialog)
        menu_chain_p2p.addAction(action_mesh)

        action_gossip_seal = QAction("🌐 Rozgłoś bieżącą pieczęć do P2P Mesh...", self)
        action_gossip_seal.triggered.connect(self.broadcast_current_seal_to_mesh)
        menu_chain_p2p.addAction(action_gossip_seal)

        action_stream_b = QAction("🌊 Veritas Stream Broadcaster (VSAF)...", self)
        action_stream_b.triggered.connect(self.open_stream_broadcaster)
        menu_chain_p2p.addAction(action_stream_b)

        action_stream_p = QAction("▶️ Odtwarzacz Strumienia VSAF...", self)
        action_stream_p.triggered.connect(self.open_stream_player)
        menu_chain_p2p.addAction(action_stream_p)

        action_glass_term = QAction("⬡ Otwórz Glass Terminal (PyBlock / Miner)...", self)
        action_glass_term.triggered.connect(lambda: self.toggle_glass_terminal(True))
        menu_chain_p2p.addAction(action_glass_term)

        action_pyblock = QAction("📦 Uruchom PyBlock (w Glass Terminal)...", self)
        action_pyblock.triggered.connect(self.launch_pyblock)
        menu_chain_p2p.addAction(action_pyblock)

        action_miner = QAction("⛏ Uruchom PyBlockMiner (w Glass Terminal)...", self)
        action_miner.triggered.connect(self.launch_pyblock_miner)
        menu_chain_p2p.addAction(action_miner)

        # ── 7. Kategoria: 🔐 Kryptografia & Dowody ──
        menu_crypto = menu.addMenu("🔐 Kryptografia & Dowody")
        menu_crypto.setStyleSheet(menu_stylesheet)

        action_notary_menu = QAction("⚖️ Biurko Notariusza Cyfrowego (Notary Desk)...", self)
        action_notary_menu.triggered.connect(lambda: self.open_notary_desk())
        menu_crypto.addAction(action_notary_menu)

        action_dual_wallet = QAction("💎 Portfel Dual-Chain (Intent Desk)...", self)
        action_dual_wallet.triggered.connect(self.open_dual_chain_wallet)
        menu_crypto.addAction(action_dual_wallet)

        action_stamp = QAction("🔱 Ostempluj pliki z dysku...", self)
        action_stamp.triggered.connect(self.open_stamp_file_dialog)
        menu_crypto.addAction(action_stamp)

        action_verify = QAction("🔍 Weryfikuj sygnaturę Veritas...", self)
        action_verify.triggered.connect(self.verify_stamped_file_dialog)
        menu_crypto.addAction(action_verify)

        action_dual_proof = QAction("⚖️ Eksportuj Dowód Dual-Chain (.veritas.json)...", self)
        action_dual_proof.triggered.connect(self.open_dual_proof_export)
        menu_crypto.addAction(action_dual_proof)

        menu_crypto.addSeparator()

        action_hwi = QAction("🔐 Portfele Sprzętowe HWI (Ctrl+H)...", self)
        action_hwi.triggered.connect(self.open_hwi_dialog)
        menu_crypto.addAction(action_hwi)

        action_hwi_wiz = QAction("🔌 Kreator Portfeli Sprzętowych (USB)...", self)
        action_hwi_wiz.triggered.connect(self.open_hwi_wizard)
        menu_crypto.addAction(action_hwi_wiz)

        action_airgap = QAction("📷 Podpisz Air-Gap QR (Bez kabla)...", self)
        action_airgap.triggered.connect(self.open_airgap_qr_dialog)
        menu_crypto.addAction(action_airgap)

        action_identity = QAction("🔑 Tożsamość Suwerenna (BIP47)...", self)
        action_identity.triggered.connect(self.open_identity_manager)
        menu_crypto.addAction(action_identity)

        action_multisig = QAction("🔐 Kreator Multi-Sig 2-of-3...", self)
        action_multisig.triggered.connect(self.open_multisig_dialog)
        menu_crypto.addAction(action_multisig)

        action_msig_coord = QAction("📑 Koordynator Podpisów Multi-Sig (PSBT)...", self)
        action_msig_coord.triggered.connect(self.open_multisig_coordinator)
        menu_crypto.addAction(action_msig_coord)

        menu_crypto.addSeparator()

        # Profil tożsamości (Glif)
        menu_profiles = menu_crypto.addMenu("🎭 Profil tożsamości (Glif)")
        menu_profiles.setStyleSheet(menu_stylesheet)
        active_profile = self.config.get("active_glyph_profile", "Domyślny")
        profiles_list = self.config.get("glyph_profiles", [])
        for p in profiles_list:
            p_name = p.get("name", "Brak nazwy")
            act = QAction(p_name, self)
            act.setCheckable(True)
            act.setChecked(p_name == active_profile)
            act.triggered.connect(lambda checked, name=p_name: self.switch_active_profile(name))
            menu_profiles.addAction(act)

        action_audit = QAction("📜 Dziennik Audytowy On-Chain...", self)
        action_audit.triggered.connect(self.open_audit_trail_dialog)
        menu_crypto.addAction(action_audit)

        action_standalone_opreturn = QAction("🏷️ Generuj sam ładunek OP_RETURN...", self)
        action_standalone_opreturn.triggered.connect(self.show_standalone_opreturn_dialog)
        menu_crypto.addAction(action_standalone_opreturn)

        action_pdf_settings = QAction("📄 Ustawienia stempla PDF...", self)
        action_pdf_settings.triggered.connect(self.show_pdf_settings_dialog)
        menu_crypto.addAction(action_pdf_settings)

        action_veritas_seal = QAction("ℹ️ Veritas Seal Info...", self)
        action_veritas_seal.triggered.connect(self.show_veritas_seal_dialog)
        menu_crypto.addAction(action_veritas_seal)

        # ── 8. Kategoria: 📸 Przechwytywanie i Testy ──
        menu_capture = menu.addMenu("📸 Przechwytywanie i Testy")
        menu_capture.setStyleSheet(menu_stylesheet)

        action_copy = QAction("📋 Kopiuj tekst stempla do schowka", self)
        action_copy.triggered.connect(self.copy_stamp_text)
        menu_capture.addAction(action_copy)

        action_screenshot = QAction("⚡ Szybki zrzut ekranu (PNG)", self)
        action_screenshot.triggered.connect(self.capture_manager.capture_screenshot)
        menu_capture.addAction(action_screenshot)

        action_video = QAction("🎬 Szybki zapis wideo (MP4)", self)
        action_video.triggered.connect(self.capture_manager.capture_video)
        menu_capture.addAction(action_video)

        action_gif = QAction("🎞️ Szybki zapis animacji (GIF)", self)
        action_gif.triggered.connect(self.capture_manager.capture_gif)
        menu_capture.addAction(action_gif)

        menu_capture.addSeparator()

        action_test_lightning = QAction("⚡ Przetestuj wyładowanie (Block FX Błyskawica)", self)
        action_test_lightning.triggered.connect(self.trigger_lightning_effect)
        menu_capture.addAction(action_test_lightning)

        action_test_block = QAction("📦 Przetestuj nowy blok (Animacja Timechain)", self)
        action_test_block.triggered.connect(self.trigger_test_block_animation)
        menu_capture.addAction(action_test_block)

        # ── 9. Dolna sekcja: Skróty, Awaryjny Reset, Wyjście ──
        menu.addSeparator()

        action_shortcuts = QAction("⌨️ Skróty Klawiszowe (F1 / ?)...", self)
        action_shortcuts.triggered.connect(self.open_shortcuts_cheat_sheet)
        menu.addAction(action_shortcuts)

        action_panic = QAction("🚨 Master Emergency Reset (Ctrl+Shift+R)", self)
        action_panic.triggered.connect(self.master_emergency_recovery)
        menu.addAction(action_panic)

        menu.addSeparator()

        action_close = QAction("✕ Zamknij Widget", self)
        action_close.triggered.connect(self.close)
        menu.addAction(action_close)

        # Inteligentne pozycjonowanie menu obok widgetu z uwzględnieniem granic ekranu
        geom = self.geometry()
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import QPoint
        screen_rect = QApplication.desktop().availableGeometry(self)
        target_x = geom.right() + 5
        if target_x + 240 > screen_rect.right():
            target_x = max(screen_rect.left(), geom.left() - 240 - 5)

        target_y = min(max(screen_rect.top(), event.globalPos().y()), max(screen_rect.top(), screen_rect.bottom() - 380))
        menu.exec_(QPoint(target_x, target_y))

    def set_cube_shader_blend(self, val: int):
        self.config.set("cube_shader_blend", val)
        self.config.save()
        self.canvas_widget.update()

    def toggle_inner_lab_cube(self, enabled: bool):
        self.config.set("cube_inner_is_lab_cube", enabled)
        self.config.save()
        self.canvas_widget.update()

    def set_widget_template(self, tpl: str):
        self.config.set("widget_template", tpl)
        self.config.save()
        if hasattr(self, "monitor_panel") and self.monitor_panel:
            self.monitor_panel.apply_theme_stylesheet()
        self.update_live_data()

    def set_widget_shape(self, shape: str):
        self.config.set("widget_shape", shape)
        self.config.save()
        self.update_live_data()

    def set_widget_scale(self, scale: float):
        self.config.set("widget_scale_factor", scale)
        self.config.save()
        self.adjust_window_size()
        self.canvas_widget.update()

    def set_glass_plate_lower_height_pct(self, pct: int, save: bool = True):
        """Proporcjonalnie reguluje wysokość dolnej części płytki 3D (40%..300%, 100% = domyślna)."""
        clamped = max(40, min(300, int(round(pct))))
        self.config.set("glass_plate_lower_height_pct", clamped)
        if save:
            self.config.save()
        self.adjust_window_size()
        if hasattr(self, "canvas_widget") and self.canvas_widget:
            self.canvas_widget.update()
        # Synchronizuj otwarty panel Customizera na żywo
        cust = getattr(self, "_customizer_dialog", None) or getattr(self, "customizer_dialog", None)
        if cust is not None and hasattr(cust, "slider_lower_height"):
            try:
                cust.slider_lower_height.blockSignals(True)
                cust.slider_lower_height.setValue(clamped)
                cust.slider_lower_height.blockSignals(False)
                if hasattr(cust, "lbl_lower_height"):
                    cust.lbl_lower_height.setText(f"{clamped}%")
            except Exception:
                pass
        
    def toggle_wallpaper_mode(self, enabled: bool):
        self.config.set("desktop_wallpaper_mode", enabled)
        self.config.save()
        self.update_window_flags()
        self.adjust_window_size()
        
    def set_glass_wallpaper_mode(self, enabled: bool):
        if enabled:
            self.config.set("widget_template", "3d_glass_plate")
            self.config.set("desktop_wallpaper_mode", True)
        else:
            self.config.set("desktop_wallpaper_mode", False)
        self.config.save()
        self.update_window_flags()
        self.adjust_window_size()
        self.canvas_widget.update()

    def set_gfx_resolution_scale(self, scale):
        """Ustawia mnożnik rozdzielczości renderowania GFX (1.0, 0.75, 0.5, 0.35 lub 'auto')."""
        self.config.set("gfx_resolution_scale", scale)
        self.config.save()
        if hasattr(self, "canvas_widget") and hasattr(self.canvas_widget, "shader_widget"):
            sw = self.canvas_widget.shader_widget
            if sw:
                sw.update()
        if hasattr(self, "floating_companion_3d") and self.floating_companion_3d:
            fc = self.floating_companion_3d
            if hasattr(fc, "gl_widget") and fc.gl_widget:
                fc.gl_widget.update()
        if hasattr(self, "canvas_widget") and self.canvas_widget:
            self.canvas_widget.update()
        logging.info(f"[GFX Resolution] Ustawiono rozdzielczość GFX na: {scale}")

    def set_raytracing_mode(self, mode):
        """Ustawia profil Ray Tracingu ('auto', 'ultra_rt', 'high', 'standard', 'eco')."""
        self.config.set("raytracing_mode", str(mode).lower())
        self.config.save()
        if hasattr(self, "canvas_widget") and hasattr(self.canvas_widget, "shader_widget"):
            sw = self.canvas_widget.shader_widget
            if sw:
                sw.update()
        if hasattr(self, "floating_companion_3d") and self.floating_companion_3d:
            fc = self.floating_companion_3d
            if hasattr(fc, "gl_widget") and fc.gl_widget:
                fc.gl_widget.update()
        if hasattr(self, "canvas_widget") and self.canvas_widget:
            self.canvas_widget.update()
        logging.info(f"[Ray Tracing] Ustawiono tryb Ray Tracingu na: {mode}")
        
    def set_glass_neon_theme(self, theme: str):
        self.config.set("glass_neon_theme", theme)
        self.config.save()
        if hasattr(self, "monitor_panel") and self.monitor_panel:
            self.monitor_panel.apply_theme_stylesheet()
        if hasattr(self, "_shader_lab_dialog") and self._shader_lab_dialog is not None:
            try:
                self._shader_lab_dialog.fetch_parent_net_data()
                self._shader_lab_dialog.apply_cyberpunk_styles()
                if hasattr(self._shader_lab_dialog, "_preset_manager_dialog") and self._shader_lab_dialog._preset_manager_dialog is not None:
                    self._shader_lab_dialog._preset_manager_dialog.apply_cyberpunk_styles()
            except Exception as e:
                logging.debug(f"Błąd aktualizacji motywu Shader Lab: {e}")
        if hasattr(self, "_settings_dialog") and self._settings_dialog is not None:
            try:
                self._settings_dialog.apply_theme_stylesheet()
            except Exception as e:
                logging.debug(f"Błąd aktualizacji motywu Ustawień: {e}")
        self.canvas_widget.update()
        
    def set_chain_config(self, key, value):
        self.config.set(key, value)
        self.config.save()
        self.canvas_widget.update()
        
    def toggle_effect(self, key: str, enabled: bool):
        if key == "hud_show_price_xtb":
            from pyblock_quote import enable_xtb_market_quote
            enable_xtb_market_quote(self.config, enabled)
        else:
            self.config.set(key, enabled)
        self.config.save()
        if str(key).startswith("hud_show_"):
            self.adjust_window_size()
        self.canvas_widget.update()
        
    def toggle_audio_reactivity(self, enabled: bool):
        self.config.set("audio_reactive_enabled", enabled)
        self.config.save()
        if enabled:
            self.start_audio_engine()
        else:
            self.stop_audio_engine()
        self.adjust_window_size()
        self.canvas_widget.update()

    def toggle_audio_rotation(self, enabled: bool):
        self.config.set("audio_rotation_enabled", enabled)
        self.config.save()
        self.canvas_widget.update()

    def start_audio_engine(self):
        try:
            if not hasattr(self, "audio_engine") or self.audio_engine is None:
                from audio_reactive import AudioEngine
                self.audio_engine = AudioEngine()
                self.audio_engine.force_synthetic = self.config.get("force_synthetic_audio", False)
                self._apply_audio_bus_config()
                self.audio_engine.start()
                logging.info("Audio Engine (multi-source bus) started.")
        except Exception as e:
            logging.error(f"Error starting audio engine: {e}")

    def _apply_audio_bus_config(self):
        """Nakłada konfigurację krosownicy sygnałów na działający AudioEngine."""
        eng = getattr(self, "audio_engine", None)
        if eng is None:
            return
        try:
            eng.set_mix_mode(self.config.get("audio_mix_mode", "sum"))
            eng.set_master_gain(float(self.config.get("audio_master_gain", 1.0)))
            for sid in ("loopback", "mic", "synthetic", "external", "app_internal"):
                en = bool(self.config.get(f"audio_src_{sid}_enabled", sid in ("loopback", "external", "app_internal")))
                gain = float(self.config.get(f"audio_src_{sid}_gain", 1.0 if sid != "synthetic" else 0.35))
                eng.set_source_enabled(sid, en)
                eng.set_source_gain(sid, gain)
        except Exception as e:
            logging.debug(f"[Audio Bus] apply config failed: {e}")

    def _set_audio_mix_mode(self, mode: str):
        self.config.set("audio_mix_mode", mode)
        self.config.save()
        eng = getattr(self, "audio_engine", None)
        if eng:
            eng.set_mix_mode(mode)

    def _set_audio_master_gain(self, gain: float):
        self.config.set("audio_master_gain", float(gain))
        self.config.save()
        eng = getattr(self, "audio_engine", None)
        if eng:
            eng.set_master_gain(float(gain))

    def _toggle_audio_source(self, source_id: str, config_key: str):
        cur = bool(self.config.get(config_key, True))
        new_val = not cur
        self.config.set(config_key, new_val)
        self.config.save()
        eng = getattr(self, "audio_engine", None)
        if eng:
            eng.set_source_enabled(source_id, new_val)
        self.canvas_widget.update()

    def _set_audio_source_gain(self, source_id: str, config_key: str, gain: float):
        self.config.set(config_key, float(gain))
        self.config.save()
        eng = getattr(self, "audio_engine", None)
        if eng:
            eng.set_source_gain(source_id, float(gain))
            if gain > 0.01:
                eng.set_source_enabled(source_id, True)
                self.config.set(f"audio_src_{source_id}_enabled", True)
                self.config.save()
        self.canvas_widget.update()

    def stop_audio_engine(self):
        try:
            if hasattr(self, "audio_engine") and self.audio_engine is not None:
                engine = self.audio_engine
                self.audio_engine = None
                engine.stop()
                if engine.is_alive():
                    try:
                        engine.join(timeout=0.5)
                    except Exception:
                        pass
        except Exception as e:
            logging.error(f"Error stopping audio engine: {e}")

    def _quiesce_canvas_shader(self):
        """Jeden żywy kontekst GL. Drugi na AMD zostaje czarny."""
        canvas = getattr(self, "canvas_widget", None)
        if canvas is None:
            return
        sw = getattr(canvas, "shader_widget", None)
        if sw is not None and hasattr(sw, "set_gl_paused"):
            sw.set_gl_paused(True)
        if sw is not None and sw.isVisible():
            sw.hide()
        host = getattr(canvas, "_shader_fbo_window", None)
        if isinstance(host, QWidget) and host.isVisible():
            host.hide()

    def toggle_floating_companion(self, show: bool = True):
        """Otwiera lub chowa samodzielny, pływający moduł wizualizacyjny 3D (Companion Cube)."""
        if show:
            self._quiesce_canvas_shader()
            if not hasattr(self, "floating_companion_3d") or self.floating_companion_3d is None:
                try:
                    from shader_visualizer import VeritasFloatingCompanion3D
                    self.floating_companion_3d = VeritasFloatingCompanion3D(self)
                except Exception as e:
                    logging.error(f"Nie udało się utworzyć VeritasFloatingCompanion3D: {e}")
                    return
            saved_x = self.config.get("companion_3d_x", None)
            saved_y = self.config.get("companion_3d_y", None)
            if saved_x is not None and saved_y is not None:
                self.floating_companion_3d.move(int(saved_x), int(saved_y))
            else:
                self.floating_companion_3d.move(self.x() + self.width() + 16, self.y())
            glw = getattr(self.floating_companion_3d, "gl_widget", None)
            if glw is not None and hasattr(glw, "set_gl_paused"):
                glw.set_gl_paused(False)
            self.floating_companion_3d.show()
            self.floating_companion_3d.raise_()
            if glw is not None:
                glw.update()
        else:
            if hasattr(self, "floating_companion_3d") and self.floating_companion_3d:
                glw = getattr(self.floating_companion_3d, "gl_widget", None)
                if glw is not None and hasattr(glw, "set_gl_paused"):
                    glw.set_gl_paused(True)
                self.floating_companion_3d.hide()

    def init_mining_controller(self):
        """Inicjalizuje kontroler PyBlock/Miner i podpina work-mode do wygaszacza."""
        try:
            from glass_terminal import get_or_create_mining_controller
            self.mining_controller = get_or_create_mining_controller(self)
            logging.info("[Mining] VeritasMiningController gotowy.")
            if self.config.get("glass_terminal_open", False):
                QTimer.singleShot(700, lambda: self.toggle_glass_terminal(True))
        except Exception as e:
            logging.warning(f"[Mining] Nie udało się zainicjalizować kontrolera: {e}")
            self.mining_controller = None

    def toggle_glass_terminal(self, show: bool = True):
        """Otwiera lub chowa elegancki Glass Terminal (PyBlock / PyBlockMiner)."""
        if show:
            try:
                from glass_terminal import VeritasGlassTerminal, get_or_create_mining_controller
                ctrl = get_or_create_mining_controller(self)
                self.mining_controller = ctrl
                if self.glass_terminal is None:
                    self.glass_terminal = VeritasGlassTerminal(self, controller=ctrl)
                saved_x = self.config.get("glass_terminal_x", None)
                saved_y = self.config.get("glass_terminal_y", None)
                if saved_x is not None and saved_y is not None:
                    self.glass_terminal.move(int(saved_x), int(saved_y))
                else:
                    self.glass_terminal.move(self.x() + self.width() + 16, self.y() + 40)
                self.glass_terminal._work_mode_hidden = False
                self.glass_terminal.show()
                self.glass_terminal.raise_()
                self.config.set("glass_terminal_open", True)
                self.config.save()
            except Exception as e:
                logging.error(f"Nie udało się otworzyć Glass Terminal: {e}")
        else:
            if self.glass_terminal is not None:
                self.glass_terminal.hide()
            try:
                self.config.set("glass_terminal_open", False)
                self.config.save()
            except Exception:
                pass

    def closeEvent(self, event):
        try:
            if hasattr(self, "screensaver_manager") and self.screensaver_manager:
                self.screensaver_manager.close()
        except Exception:
            pass
        try:
            if hasattr(self, "floating_companion_3d") and self.floating_companion_3d:
                self.floating_companion_3d.close()
        except Exception:
            pass
        try:
            if self.mining_controller is not None:
                self.mining_controller.stop_slot("miner")
                self.mining_controller.stop_slot("pyblock")
        except Exception:
            pass
        try:
            if self.glass_terminal is not None:
                self.glass_terminal.close()
        except Exception:
            pass
        try:
            geom = self.geometry()
            pos_str = f"{geom.x():+d}{geom.y():+d}"
            self.config.set("last_position", pos_str)
            self.config.save()
        except Exception as e:
            logging.error(f"Błąd zapisu konfiguracji przy zamykaniu: {e}")
        try:
            for _t_name in ("api_timer", "sec_timer", "anim_timer"):
                _t = getattr(self, _t_name, None)
                if _t is not None and hasattr(_t, "stop"):
                    _t.stop()
            _canvas = getattr(self, "canvas_widget", None)
            if _canvas is not None:
                for _ct_name in ("anim_timer", "blink_timer"):
                    _ct = getattr(_canvas, _ct_name, None)
                    if _ct is not None and hasattr(_ct, "stop"):
                        _ct.stop()
                _sw = getattr(_canvas, "shader_widget", None)
                if _sw is not None:
                    _swt = getattr(_sw, "timer", None)
                    if _swt is not None and hasattr(_swt, "stop"):
                        _swt.stop()
        except Exception:
            pass
        try:
            self.stop_audio_engine()
        except Exception:
            pass
        try:
            if hasattr(self, "chime_scheduler") and self.chime_scheduler:
                self.chime_scheduler.stop()
        except Exception:
            pass
        try:
            if hasattr(self, "api_thread") and self.api_thread and self.api_thread.isRunning():
                try:
                    self.api_thread.data_received.disconnect()
                except Exception:
                    pass
                self.api_thread.requestInterruption()
                self.api_thread.quit()
                self.api_thread.setParent(None)
        except Exception:
            pass
        try:
            rt = getattr(self, "_mesh_runtime", None)
            if rt is not None:
                rt.stop()
        except Exception:
            pass
        try:
            if hasattr(self, "_live_customizer") and self._live_customizer:
                self._live_customizer.close()
        except Exception:
            pass
        try:
            if hasattr(self, "monitor_window") and self.monitor_window:
                self.monitor_window.close()
        except Exception:
            pass
        try:
            if hasattr(self, "_hotkey_listener") and self._hotkey_listener:
                self._hotkey_listener.stop()
        except Exception:
            pass
        try:
            if hasattr(self, "tray_icon") and self.tray_icon:
                self.tray_icon.hide()
        except Exception:
            pass
        event.accept()
        if not os.environ.get("VERITAS_HEADLESS_TESTING"):
            from PyQt5.QtWidgets import QApplication
            app = QApplication.instance()
            if app:
                app.quit()
        
    def position_dialog_next_to_me(self, dialog):
        """Pozycjonuje okno dialogowe obok głównego widgetu lub na środku ekranu, unikając nakładania się."""
        try:
            from PyQt5.QtWidgets import QApplication
            from PyQt5.QtCore import QRect
            screen = None
            if hasattr(self, 'screen'):
                try:
                    screen = self.screen()
                except Exception:
                    screen = None
            if screen is None:
                screen = QApplication.primaryScreen()
            
            screen_rect = screen.availableGeometry() if screen else QApplication.desktop().availableGeometry(self)
            geom = self.geometry()
            
            d_w = dialog.width()
            d_h = dialog.height()
            hint = dialog.sizeHint()
            if hint.isValid():
                d_w = max(d_w, hint.width())
                d_h = max(d_h, hint.height())
            if d_w < 200:
                d_w = 640
            if d_h < 200:
                d_h = 480
                
            # Preferuj umieszczenie obok widgetu (z prawej lub lewej)
            target_x = geom.right() + 20
            if target_x + d_w > screen_rect.right():
                target_x = geom.left() - d_w - 20
            
            # Jeśli okno nie mieści się obok widgetu, umieść na wolniejszej połowie ekranu
            if target_x < screen_rect.left() or target_x + d_w > screen_rect.right():
                if geom.center().x() > screen_rect.center().x():
                    target_x = screen_rect.left() + 25
                else:
                    target_x = max(screen_rect.left() + 25, screen_rect.right() - d_w - 25)
                
            target_y = geom.top()
            if target_y + d_h > screen_rect.bottom():
                target_y = max(screen_rect.top() + 15, screen_rect.bottom() - d_h - 25)
            if target_y < screen_rect.top():
                target_y = screen_rect.top() + 15
                
            dialog.move(target_x, target_y)
            dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowStaysOnTopHint)
        except Exception as e:
            logging.warning(f"Nie udało się wypozycjonować dialogu obok widgetu: {e}")

    def open_dialog_safely(self, dlg, modal: bool = True):
        """Otwiera okno dialogowe z flagą WindowStaysOnTopHint, pozycjonując je obok widgetu bez kolizji."""
        try:
            self.position_dialog_next_to_me(dlg)
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()
            if modal:
                return dlg.exec_()
            return QDialog.Accepted
        except Exception as e:
            logging.error(f"Błąd otwierania dialogu {dlg.__class__.__name__}: {e}", exc_info=True)
            if modal:
                return dlg.exec_()

    def open_live_customizer(self):
        """Otwiera niemodalny pływający panel dostosowywania wyglądu w czasie rzeczywistym (Live Customizer)."""
        try:
            if not hasattr(self, "_live_customizer") or self._live_customizer is None:
                from qt_customizer import LiveCustomizerDialog
                self._live_customizer = LiveCustomizerDialog(self)
            self.open_dialog_safely(self._live_customizer, modal=False)
        except Exception as e:
            logging.error(f"Nie udało się otworzyć panelu szybkiego wyglądu: {e}")

    def open_settings(self):
        """Otwiera w pełni natywne okno ustawień PyQt5 w trybie niemodalnym dopasowanym do pulpitu."""
        try:
            if not hasattr(self, "_settings_dialog") or self._settings_dialog is None:
                from qt_dialogs import PyQtSettingsDialog
                self._settings_dialog = PyQtSettingsDialog(self.config, self)
            else:
                self._settings_dialog.retranslate_dialog_ui()
                self._settings_dialog.apply_theme_stylesheet()
            self.open_dialog_safely(self._settings_dialog, modal=False)
        except Exception as e:
            logging.error(f"Nie udało się otworzyć natywnych ustawień PyQt5: {e}")

    def retranslate_ui(self):
        """Dynamicznie odświeża napisy i elementy interfejsu po zmianie języka."""
        try:
            cur_lang = self.config.get("language", "pl")
            from i18n_engine import set_language
            set_language(cur_lang)
            if hasattr(self, "_settings_dialog") and self._settings_dialog:
                self._settings_dialog.retranslate_dialog_ui()
            self.update()
        except Exception as e:
            logging.debug(f"[TimechainApp] Błąd retranslate_ui: {e}")

    def open_shader_lab(self):
        """Open interactive GPU shader workbench (Winamp GFX) in non-modal mode."""
        try:
            if not _is_live_qt_obj(getattr(self, "_shader_lab_dialog", None)):
                from shader_visualizer import VeritasShaderLabDialog
                self._shader_lab_dialog = VeritasShaderLabDialog(self)
                self._shader_lab_dialog.finished.connect(self._resume_desktop_shaders)
            else:
                lab = self._shader_lab_dialog
                if getattr(lab, "net_data_timer", None) is not None and not lab.net_data_timer.isActive():
                    lab.net_data_timer.start(2000)
                if getattr(lab, "telemetry_timer", None) is not None and not lab.telemetry_timer.isActive():
                    lab.telemetry_timer.start(250)
                if hasattr(lab, "fetch_parent_net_data"):
                    lab.fetch_parent_net_data()
            if self._amd_shader_live():
                self._pause_shaders_for_dialog()
            self.open_dialog_safely(self._shader_lab_dialog, modal=False)
        except Exception as e:
            logging.error(f"Nie udało się otworzyć Veritas GPU GFX Shader Lab: {e}", exc_info=True)
            try:
                self._resume_desktop_shaders()
            except Exception:
                pass
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Błąd GFX Shader Lab", f"Nie udało się zainicjalizować modułu shaderów GPU (OpenGL):\n{e}")

    def init_screensaver(self):
        """Inicjalizacja zarządcy wygaszacza ekranu GPU Shader."""
        try:
            from screensaver import VeritasScreensaverManager
            self.screensaver_manager = VeritasScreensaverManager(self)
            logging.info("[Screensaver] VeritasScreensaverManager zainicjalizowany pomyślnie.")
            try:
                self.screensaver_manager.screensaver_started.connect(self._pause_desktop_shaders)
                self.screensaver_manager.screensaver_stopped.connect(self._resume_desktop_shaders)
            except Exception:
                pass
            if getattr(self, "mining_controller", None) is not None:
                try:
                    self.mining_controller.ensure_screensaver_hooks()
                except Exception:
                    pass
        except Exception as e:
            logging.warning(f"[Screensaver] Nie udało się zainicjalizować VeritasScreensaverManager: {e}")
            self.screensaver_manager = None

    def toggle_screensaver(self):
        """Przełącza stan pełnoekranowego wygaszacza ekranu (F11)."""
        if not hasattr(self, "screensaver_manager") or self.screensaver_manager is None:
            self.init_screensaver()
        if self.screensaver_manager:
            self.screensaver_manager.toggle()
            if getattr(self, "mining_controller", None) is not None:
                try:
                    self.mining_controller.ensure_screensaver_hooks()
                except Exception:
                    pass

    def open_identity_manager(self):
        """Otwiera Menedżer Wielomodowej Tożsamości Suwerennej (BIP47 / Nostr / Taproot)."""
        try:
            from qt_dialogs import VeritasIdentityManagerDialog
            dialog = VeritasIdentityManagerDialog(self, self.config)
            self.open_dialog_safely(dialog, modal=True)
        except Exception as e:
            logging.error(f"Nie udało się otworzyć Veritas Identity Manager: {e}", exc_info=True)
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Błąd Tożsamości", f"Nie udało się zainicjalizować modułu tożsamości suwerennej:\n{e}")

    def copy_stamp_text(self):
        """Kopiuje aktualny tekst stempla do schowka."""
        text = self.render_watermark_text()
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        logging.info("Tekst stempla skopiowany do schowka.")

    def _load_config(self) -> Dict[str, Any]:
        """Zwraca buforowaną konfigurację z ConfigManager."""
        return self.config.config

    def _format_datetime(self, text: str, now: time.struct_time) -> str:
        """Formatuje kody daty/czasu w tekście, ignorując znaki wewnątrz innych słów."""
        parts = re.split(_DATE_CODE_RE, text)

        months = ["January", "February", "March", "April", "May", "June", 
                  "July", "August", "September", "October", "November", "December"]
        months_pl = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
                     "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]

        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        days_pl = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]

        days_abbr = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        days_abbr_pl = ["Pon", "Wt", "Śr", "Czw", "Pt", "Sob", "Ndz"]

        cfg = self._load_config()
        lang = cfg.get("language", "en")
        month_list = months_pl if lang == "pl" else months
        day_list = days_pl if lang == "pl" else days
        day_abbr_list = days_abbr_pl if lang == "pl" else days_abbr

        result = ""
        for i, part in enumerate(parts):
            if i % 2 == 1:
                if part == "yyyy":
                    result += time.strftime("%Y", now)
                elif part == "yy":
                    result += time.strftime("%y", now)
                elif part == "MMMM":
                    result += month_list[now.tm_mon - 1]
                elif part == "MM":
                    result += f"{now.tm_mon:02d}"
                elif part == "dddd":
                    result += day_list[now.tm_wday]
                elif part == "ddd":
                    result += day_abbr_list[now.tm_wday]
                elif part == "dd":
                    result += f"{now.tm_mday:02d}"
                elif part == "d":
                    result += str(now.tm_mday)
                elif part == "HH":
                    result += f"{now.tm_hour:02d}"
                elif part == "mm":
                    result += f"{now.tm_min:02d}"
                elif part == "ss":
                    result += f"{now.tm_sec:02d}"
                else:
                    result += part
            else:
                result += part
        return result

    def render_watermark_lines_with_meta(self):
        """Renderuje szablony znaków wodnych z konfiguracji, zwracając listę krotek (nr_linii, sformatowany_tekst, wyrównanie).
        Sesja /8888: cache 1 s (klucz = stan wejściowy renderu) — metoda wołana
        2-4× na klatkę paint (HUD + kostka + overlay łańcucha + granit)."""
        cfg = self._load_config()
        now = time.localtime()
        from pyblock_quote import (
            format_block_hash_display,
            format_catalog_sats_line,
            format_seal_display,
            truthful_prompt_template,
        )
        _pdata = getattr(self, "pyblock_data", None) or {}
        _xtb_txt = format_catalog_sats_line(
            _pdata.get("xtb_sats_per_coin"),
            bool(_pdata.get("xtb_quote_ok")),
        )
        try:
            _btcb2_px = float(_pdata.get("price_usd_xtb") or 0)
        except (TypeError, ValueError):
            _btcb2_px = 0.0
        _btcb2_txt = f"${_btcb2_px:,.2f}" if _btcb2_px > 0 else "—"
        _ck = (self.blockheight, self.blockhash, self.current_glyph, self.seal_id,
               getattr(self, "blockheight_b", 0), getattr(self, "blockhash_b", ""),
               int(time.time()),
               cfg.get("opreturn_payload_prefix"), cfg.get("display_full_hash"),
               cfg.get("offline_utxo_txid"),
               _xtb_txt,
               _btcb2_txt,
               tuple(cfg.get(f"prompt_line_{i}", "") for i in range(1, 7)),
               tuple(cfg.get(f"line_{i}_enabled", True) for i in range(1, 7)))
        if getattr(self, "_wm_cache_key", None) == _ck:
            return getattr(self, "_wm_cache_val", None)

        # Swatch Internet Time
        t_now = time.gmtime()
        utc_sec = (t_now.tm_hour * 3600) + (t_now.tm_min * 60) + t_now.tm_sec
        cet_sec = (utc_sec + 3600) % 86400
        beats_val = f"@{int(cet_sec / 86.4):03d}"

        full_hash = bool(cfg.get("display_full_hash", False))
        hash_val = format_block_hash_display(self.blockhash, full=full_hash)
        hash_b_val = format_block_hash_display(getattr(self, "blockhash_b", ""), full=full_hash)

        utxo_tx = cfg.get("offline_utxo_txid", "")
        utxo_val = (utxo_tx[:8] + "..." + utxo_tx[-4:] if len(utxo_tx) > 12 else utxo_tx) if utxo_tx else "—"

        h_b_raw = getattr(self, "blockheight_b", 0)
        h_b_val = str(h_b_raw) if (isinstance(h_b_raw, int) and h_b_raw > 0) else "—"

        # FIX (sesja /7777): tag %prefix% — żywy odczyt opreturn_payload_prefix.
        opreturn_prefix = str(cfg.get("opreturn_payload_prefix", "VERITAS:"))

        replacements = {
            '@': beats_val,
            '%blockheight%': str(self.blockheight),
            '%hash%': hash_val,
            '%blockheight_b%': h_b_val,
            '%hash_b%': hash_b_val,
            '%utxo%': utxo_val,
            '%glyph%': self.current_glyph,
            '%seal%': format_seal_display(self.seal_id, limit=80),
            '%prefix%': opreturn_prefix,
            '%veritas%': "Veritas L3",
            '%xbt%': _xtb_txt,
            '%xtb%': _xtb_txt,
            '%btcb2%': _btcb2_txt,
        }

        rendered_items = []
        for i in range(1, 7):
            if cfg.get(f"line_{i}_enabled", True):
                template = truthful_prompt_template(cfg.get(f"prompt_line_{i}", ""))
                if not template:
                    continue
                import re
                parts = re.split(r"(%glyph%|%blockheight%|%hash%|%blockheight_b%|%hash_b%|%utxo%|%veritas%|%seal%|%prefix%|%xbt%|%xtb%|%btcb2%|@|'[^']*')", template)
                line_str = ""
                for j, part in enumerate(parts):
                    if not part:
                        continue
                    if j % 2 == 1:
                        if part.startswith("'") and part.endswith("'"):
                            line_str += part[1:-1]
                        elif part in replacements:
                            line_str += replacements[part]
                        else:
                            line_str += part
                    else:
                        line_str += self._format_datetime(part, now)
                align = cfg.get(f"line_{i}_align", "left").lower().strip()
                rendered_items.append((i, line_str, align))

        self._wm_cache_key = _ck
        self._wm_cache_val = rendered_items
        return rendered_items

    def render_watermark_text(self) -> str:
        """Renderuje szablony znaków wodnych jako pojedynczy ciąg wieloliniowy."""
        if hasattr(self, "render_watermark_lines_with_meta"):
            items = self.render_watermark_lines_with_meta()
        else:
            items = TimechainWidgetQt.render_watermark_lines_with_meta(self)
        return "\n".join(item[1] for item in items)

    def _get_swatch_time(self) -> str:
        """Wylicza czas w jednostkach Swatch Internet Time (@beats)."""
        t = time.gmtime()
        utc_seconds = (t.tm_hour * 3600) + (t.tm_min * 60) + t.tm_sec
        # Dodanie 1 godziny do UTC w celu przejścia na czas Biel/Szwajcaria (CET)
        cet_seconds = (utc_seconds + 3600) % 86400
        beats = int(cet_seconds / 86.4)
        return f"@{beats:03d}"


    def refresh_blockchain_data(self):
        """Pobiera dane asynchronicznie w tle."""
        # Ochrona przed nadpisaniem referencji wątku wykonującego operacje sieciowe
        # co prowadziło do segfaultów C++ gdy GC niszczył działający QThread.
        if hasattr(self, 'api_thread') and self.api_thread and self.api_thread.isRunning():
            return
        self.api_thread = APIFetchThread(self)
        self.api_thread.data_received.connect(self.on_data_received)
        self.api_thread.start()

    def trigger_lightning_effect(self):
        self.lightning_active = True
        self.lightning_frame = 0
        if hasattr(self, 'canvas_widget'):
            self.canvas_widget.update()

    def trigger_cube_pulse(self):
        """Wyzwala krótki efekt pulsowania kostki 3D przy nowym bloku."""
        if hasattr(self, 'canvas_widget'):
            self.canvas_widget.cube_pulse_frame = 0
            self.canvas_widget.cube_pulse_active = True
            self.canvas_widget.chain_anim_frame = 0
            self.canvas_widget.chain_anim_active = True
            
            # Wprowadzamy impuls obrotowy (bączek)
            self.canvas_widget.cube_spin_velocity = 1.8
            
            # Burst cząsteczek ambientowych wylatujących z centrum kostki
            scale_val = self.config.get("widget_scale_factor", 1.0) or 1.0
            cx = self.canvas_widget.width() / scale_val / 2.0
            cy = self.canvas_widget.height() / scale_val / 2.0
            for _ in range(35):
                angle = random.uniform(0, 2 * math.pi)
                speed = random.uniform(1.5, 4.5)
                self.canvas_widget.ambient_particles.append({
                    "x": cx,
                    "y": cy,
                    "vx": math.cos(angle) * speed,
                    "vy": math.sin(angle) * speed,
                    "size": random.uniform(1.5, 4.5),
                    "alpha": 1.0,
                    "fade": random.uniform(0.015, 0.035)
                })

    def _maybe_trigger_blockfx(self, h_a: int, h_b: int):
        """Sesja /7777: wykrywa wzrost wysokości per łańcuch i odpala efekt."""
        now_ms = time.time() * 1000.0
        for key, new_h in (("a", h_a), ("b", h_b)):
            try:
                new_h = int(new_h or 0)
            except (TypeError, ValueError):
                new_h = 0
            prev_h = int(self._prev_heights.get(key, 0) or 0)
            if new_h > 0 and prev_h > 0 and new_h > prev_h:
                amd_gl = self._amd_shader_live()
                if self.config.get(f"blockfx_{key}_enabled", True) and not amd_gl:
                    self._start_blockfx(key, now_ms)
                elif amd_gl:
                    logging.info("[BlockFX] AMD: skip lightning/kurant na nowym bloku (kolizja ze sterownikiem GL)")
                if not amd_gl:
                    try:
                        from sound_engine import KurantSoundResonator
                        if KurantSoundResonator:
                            KurantSoundResonator.play_chain_sound(key)
                    except Exception as e:
                        logging.debug(f"[Block Audio] Błąd odtwarzania dźwięku bloku dla łańcucha {key}: {e}")
            if new_h > 0:
                self._prev_heights[key] = new_h

    def _start_blockfx(self, key: str, now_ms: float):
        """Start efektu dla łańcucha `key` — generuje NOWE, losowe ścieżki
        wyładowań (każdy blok = inny wzór) wg złożoności z konfiguracji."""
        if bfx is None or not hasattr(self, "canvas_widget"):
            return
        st = self.blockfx.get(key)
        if st is None:
            return
        theme = str(self.config.get(f"blockfx_{key}_theme", "lightning"))
        complexity = int(self.config.get(f"blockfx_{key}_complexity", 3))
        duration = int(self.config.get(f"blockfx_{key}_duration_ms", 1400))
        st["theme"] = theme
        st["complexity"] = complexity
        st["duration_ms"] = max(300, duration)
        st["start"] = now_ms
        st["color_mode"] = str(self.config.get(f"blockfx_{key}_color_mode", "theme"))
        st["variant"] = str(self.config.get("granite_variant", "grey"))
        sc = float(self.config.get("widget_scale_factor", 1.0) or 1.0)
        try:
            w = self.canvas_widget.width() / sc
            h = self.canvas_widget.height() / sc
        except Exception:
            w, h = 385.0, 300.0
        st["data"] = bfx.generate_discharge(max(60.0, w), max(60.0, h), complexity)
        # FIX (2026-08-26): particles_live nigdy nie było zasiewane (init None w
        # blockfx_state_new, jedyny writer wymagał truthy) → paint robił None[:60]
        # → TypeError przy KAŻDYM wyładowaniu (crash loop z terminala).
        st["particles_live"] = [dict(p) for p in st["data"].get("particles", [])]
        st["data_size"] = (w, h)
        st["granite_img"] = None  # wygeneruj leniwie w pierwszej klatce renderu
        st["active"] = True

    def trigger_test_block_animation(self):
        """Symuluje przyjście nowego bloku, podbijając wysokość i uruchamiając animacje."""
        self.blockheight += 1
        self.current_block_received_time = time.time()
        self.block_timestamps[self.blockheight] = int(time.time())
        import random
        self.block_details[self.blockheight] = {
            "tx_count": random.randint(2200, 4500),
            "size": random.randint(1200000, 1850000),
            "weight": random.randint(3600000, 3995000)
        }
        # Generuj nową pieczęć Veritas dla nowej wysokości
        import veritas_engine as ve
        self.seal_id = ve.generate_deterministic_seal_id(self.blockheight, self.blockhash, self.current_glyph, "L3")
        self.trigger_cube_pulse()
        self.trigger_lightning_effect()

    def keyPressEvent(self, event):
        """Obsługa globalnych skrótów klawiszowych widgetu."""
        if event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_E:
            self.toggle_monitor()
            event.accept()
        elif event.key() == Qt.Key_F1 or (event.key() == Qt.Key_Question and event.modifiers() == Qt.ShiftModifier):
            self.open_shortcuts_cheat_sheet()
            event.accept()
        else:
            super().keyPressEvent(event)

    # =========================================================================
    # SEKCYJA A: UX SAFETY NET & ERGONOMIA
    # =========================================================================

    def init_shortcuts(self):
        """Inicjalizacja globalnych skrótów klawiszowych QShortcut (odpornych na fokus)."""
        from PyQt5.QtWidgets import QShortcut
        from PyQt5.QtGui import QKeySequence

        # 1. Pomoc i ściągawka skrótów (F1 / ?)
        self.sc_help_f1 = QShortcut(QKeySequence("F1"), self)
        self.sc_help_f1.activated.connect(self.open_shortcuts_cheat_sheet)
        self.sc_help_q = QShortcut(QKeySequence("?"), self)
        self.sc_help_q.activated.connect(self.open_shortcuts_cheat_sheet)

        # 2. Master Emergency Recovery (Ctrl+Shift+R)
        self.sc_panic = QShortcut(QKeySequence("Ctrl+Shift+R"), self)
        self.sc_panic.activated.connect(self.master_emergency_recovery)

        # 3. Znakowanie, Weryfikacja i Portfele
        self.sc_stamp = QShortcut(QKeySequence("Ctrl+S"), self)
        self.sc_stamp.activated.connect(self.open_stamp_file_dialog)
        self.sc_verify = QShortcut(QKeySequence("Ctrl+V"), self)
        self.sc_verify.activated.connect(self.verify_stamped_file_dialog)
        self.sc_hwi = QShortcut(QKeySequence("Ctrl+H"), self)
        self.sc_hwi.activated.connect(self.open_hwi_dialog)
        self.sc_nostr = QShortcut(QKeySequence("Ctrl+N"), self)
        self.sc_nostr.activated.connect(self.open_nostr_dialog)
        self.sc_mesh = QShortcut(QKeySequence("Ctrl+M"), self)
        self.sc_mesh.activated.connect(self.open_mesh_dialog)
        self.sc_stream = QShortcut(QKeySequence("Ctrl+Shift+S"), self)
        self.sc_stream.activated.connect(self.open_stream_broadcaster)
        self.sc_proof = QShortcut(QKeySequence("Ctrl+Shift+E"), self)
        self.sc_proof.activated.connect(self.open_dual_proof_export)
        self.sc_dual_wallet = QShortcut(QKeySequence("Ctrl+Shift+W"), self)
        self.sc_dual_wallet.activated.connect(self.open_dual_chain_wallet)

        # 4. Pełnoekranowy wygaszacz ekranu GPU Shader (F11)
        self.sc_screensaver = QShortcut(QKeySequence("F11"), self)
        self.sc_screensaver.activated.connect(self.toggle_screensaver)

    def open_shortcuts_cheat_sheet(self):
        """Otwiera nakładkę HUD ze ściągawką skrótów klawiszowych."""
        try:
            from qt_dialogs import VeritasShortcutsOverlayDialog
            dlg = VeritasShortcutsOverlayDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[UX Safety Net] Nie udało się otworzyć ściągawki skrótów: {e}")

    def open_hwi_dialog(self):
        """Otwiera dialog portfeli sprzętowych HWI."""
        try:
            from qt_dialogs import PyQtHardwareWalletDialog
            dlg = PyQtHardwareWalletDialog(self.config, self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[HWI] Błąd otwierania dialogu HWI: {e}")

    def open_nostr_dialog(self):
        """Otwiera dialog rozgłaszania pieczęci w sieci Nostr P2P."""
        try:
            from qt_dialogs import PyQtNostrGossipDialog
            dlg = PyQtNostrGossipDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[Nostr] Błąd otwierania dialogu Nostr: {e}")

    def _ensure_mesh_runtime(self):
        if getattr(self, "_mesh_runtime", None) is None:
            from mesh_runtime import MeshRuntime
            self._mesh_runtime = MeshRuntime(self.config)
        return self._mesh_runtime

    @property
    def mesh_runtime(self):
        return self._ensure_mesh_runtime()

    def open_mesh_dialog(self):
        """Otwiera monitor Veritas Mesh (peery, Noise NK, gossip)."""
        try:
            from qt_dialogs import PyQtMeshMonitorDialog
            dlg = PyQtMeshMonitorDialog(self, runtime=self._ensure_mesh_runtime())
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[Mesh] Błąd otwierania monitora meshu: {e}")

    def open_airgap_qr_dialog(self):
        """Otwiera dialog podpisywania transakcji PSBT bez kabla USB (Air-Gap QR)."""
        try:
            from PyQt5.QtWidgets import QInputDialog
            from qt_dialogs import PyQtAirGapQRSignerDialog
            psbt_str, ok = QInputDialog.getText(self, "Air-Gap QR Signer", "Wklej transakcję PSBT (Base64) do wygenerowania kodu QR:")
            if ok and psbt_str.strip():
                dlg = PyQtAirGapQRSignerDialog(psbt_str.strip(), self)
                self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[AirGap] Błąd otwierania dialogu Air-Gap QR: {e}")

    def open_audit_trail_dialog(self):
        """Otwiera przeglądarkę kryptograficznego dziennika audytowego zdarzeń on-chain."""
        try:
            from qt_dialogs import PyQtAuditTrailViewerDialog
            dlg = PyQtAuditTrailViewerDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[Audit] Błąd otwierania dziennika audytowego: {e}")

    def open_multisig_dialog(self):
        """Otwiera kreator tożsamości wielopodpisowej 2-of-3 Multi-Sig."""
        try:
            from qt_dialogs import PyQtMultiSigWizardDialog
            dlg = PyQtMultiSigWizardDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[MultiSig] Błąd otwierania kreatora Multi-Sig: {e}")

    def broadcast_current_seal_to_mesh(self):
        """Ręczne rozgłoszenie bieżącej pieczęci do siatki P2P Mesh i Nostr."""
        try:
            rt = self._ensure_mesh_runtime()
            if not getattr(rt, "running", False):
                rt.start()
            h_a = int(getattr(self, "blockheight", 0) or 0)
            h_b = int(getattr(self, "blockheight_b", 0) or 0)
            hash_a = str(getattr(self, "blockhash", "") or "")
            hash_b = str(getattr(self, "blockhash_b", "") or "")
            rt.announce(h_a, h_b, hash_a, hash_b)
            QMessageBox.information(
                self,
                "Veritas P2P Mesh",
                f"Pomyślnie rozgłoszono pieczęć do siatki P2P:\n\n"
                f"Seal ID: {self.seal_id}\n"
                f"XBT (Blake2b): #{h_a} | BTC (SHA-256d): #{h_b}\n"
                f"Węzły połączone: {rt.snapshot().get('connections', 0)}"
            )
        except Exception as e:
            QMessageBox.warning(self, "Veritas P2P Mesh", f"Błąd rozgłaszania pieczęci: {e}")

    def open_stream_broadcaster(self):
        """Otwiera nadajnik kryptograficznego strumienia Veritas VSAF."""
        try:
            from qt_dialogs import PyQtStreamBroadcasterDialog
            dlg = PyQtStreamBroadcasterDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[Stream] Błąd otwierania nadajnika strumienia: {e}")

    def open_stream_player(self):
        """Otwiera odtwarzacz i weryfikator strumienia Veritas VSAF."""
        try:
            from qt_dialogs import PyQtStreamPlayerDialog
            dlg = PyQtStreamPlayerDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[Stream] Błąd otwierania odtwarzacza strumienia: {e}")

    def open_dual_proof_export(self):
        """Otwiera kreator eksportu paczki dowodowej Dual-Chain (.veritas.json)."""
        try:
            from qt_dialogs import PyQtDualProofExportDialog
            dlg = PyQtDualProofExportDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[Proof] Błąd otwierania kreatora dowodu: {e}")

    def open_hwi_wizard(self):
        """Otwiera kreator urządzeń sprzętowych USB (Ledger, Trezor, Coldcard, Jade)."""
        try:
            from qt_dialogs import PyQtHWIDeviceWizard
            dlg = PyQtHWIDeviceWizard(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[HWI] Błąd otwierania kreatora HWI: {e}")

    def open_multisig_coordinator(self):
        """Otwiera koordynator podpisów wielopodpisowych PSBT (2-of-3)."""
        try:
            from qt_dialogs import PyQtMultiSigCoordinatorDialog
            dlg = PyQtMultiSigCoordinatorDialog(self)
            self.open_dialog_safely(dlg, modal=True)
        except Exception as e:
            logging.error(f"[MultiSig] Błąd otwierania koordynatora Multi-Sig: {e}")

    def master_emergency_recovery(self):
        """Master Emergency Recovery (Ctrl+Shift+R).
        
        Przywraca okno główne i wszystkie okna potomne do bezpiecznych współrzędnych
        na środku aktywnego monitora, zdejmuje stan fullscreen i wymusza widoczność.
        """
        import logging
        logging.info("[UX Safety Net] Master Emergency Recovery (Ctrl+Shift+R) wywołane.")

        # 1. Odzyskanie geometrii okna głównego
        from PyQt5.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            target_w = max(300, min(self.width(), avail.width() - 50))
            target_h = max(180, min(self.height(), avail.height() - 50))
            center_x = avail.left() + (avail.width() - target_w) // 2
            center_y = avail.top() + (avail.height() - target_h) // 2
            self.resize(target_w, target_h)
            self.move(center_x, center_y)
            self.config.set("last_position", f"+{center_x}+{center_y}")
            self.config.save_config()

        self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

        # 2. Jeśli otwarty jest Shader Lab — przywróć również jego layout
        if hasattr(self, "shader_lab_dialog") and self.shader_lab_dialog and self.shader_lab_dialog.isVisible():
            if hasattr(self.shader_lab_dialog, "emergency_restore_layout"):
                self.shader_lab_dialog.emergency_restore_layout()

    def check_first_run_onboarding(self):
        """Sprawdza czy należy uruchomić kreator pierwszego startu."""
        try:
            if hasattr(self.config, "is_first_run") and self.config.is_first_run():
                from qt_dialogs import VeritasWelcomeWizardDialog
                dlg = VeritasWelcomeWizardDialog(self.config, self)
                if dlg.exec_() == QDialog.Accepted:
                    self.apply_app_mode(getattr(dlg, "selected_mode", "full"))
        except Exception as e:
            logging.error(f"[Onboarding] Błąd kreatora pierwszego startu: {e}")

    def apply_app_mode(self, mode: str):
        """Aplikuje wybrany tryb pracy ('legal' / 'notary', 'widget', 'full')."""
        if mode in ("legal", "notary"):
            logging.info("[Veritas] Aktywowano profil: Tryb Prawno-Dowodowy (Legal / Notary Mode).")
            if hasattr(self, "audio_engine") and self.audio_engine:
                try:
                    self.audio_engine.stop()
                except Exception:
                    pass
            self.config.set("app_mode", "legal")
            self.config.set("widget_template", "glass_shadow")  # Transparentny / Animowany (Glass) jako standard notarialny
            self.update_live_data()
            QTimer.singleShot(200, lambda: self.open_notary_desk())
        elif mode == "widget":
            logging.info("[Veritas] Aktywowano profil: Minimalistyczny Widget Pulpitu.")
            self.config.set("app_mode", "widget")
            self.config.set("widget_template", "minimalist")
            self.update_live_data()
        else:
            logging.info("[Veritas] Aktywowano profil: Pełne Laboratorium GFX.")
            self.config.set("app_mode", "full")
            self.update_live_data()
        self.config.save_config()

    def toggle_app_mode(self):
        """Przełącza pomiędzy trybem prawnym a pełnym laboratorium."""
        cur = self.config.get("app_mode", "full")
        new_mode = "legal" if cur == "full" else "full"
        self.apply_app_mode(new_mode)


    def on_data_received(self, height: int, hash_val: str, pyblock_data: dict = None):
        # FIX: sygnał "sovereignty_locked" musi być obsłużony osobno i wcześnie —
        # w przeciwnym razie poniższa logika albo nadpisze prawdziwą wysokość bloku
        # zerem, albo (gorzej) branch "brak price_usd -> generate_simulated_pyblock_data"
        # cicho podstawi fałszywe, symulowane liczby w miejsce jawnej blokady,
        # dokładnie to czemu ta funkcja ma zapobiegać.
        if pyblock_data and pyblock_data.get("sovereignty_locked"):
            self.sovereignty_locked = True
            # Wysokość bloku i hash pozostają zamrożone na ostatniej znanej wartości —
            # nie nadpisujemy ich zerem/pustym stringiem.
            self.update()
            return
        self.sovereignty_locked = False

        if self.last_blockheight is not None and height > self.last_blockheight:
            if not self._amd_shader_live():
                self.trigger_lightning_effect()
                self.trigger_cube_pulse()
            else:
                logging.info("[BlockFX] AMD: skip cube pulse/lightning (nowy blok %s)", height)
        self.last_blockheight = height
        
        self.blockheight = height
        self.current_block_received_time = time.time()
        self.blockhash = hash_val
        
        # Zapamiętaj czas odebrania bloku i zaimportuj listę z API
        if height not in self.block_timestamps:
            self.block_timestamps[height] = int(time.time())
        if pyblock_data and "recent_blocks" in pyblock_data:
            for blk in pyblock_data["recent_blocks"]:
                self.block_timestamps[blk["height"]] = blk["timestamp"]
                self.block_details[blk["height"]] = {
                    "tx_count": blk.get("tx_count", 0),
                    "size": blk.get("size", 0),
                    "weight": blk.get("weight", 0),
                    "version": blk.get("version", 0x20000000)
                }
                
        had_catalog_quote = self._has_pyblock_catalog_quote()
        if pyblock_data and pyblock_data.get("price_usd", 0.0) > 0.0:
            self.pyblock_data = pyblock_data
            # Nigdy nie fabrykujemy symulowanej pogody:
            if not self.pyblock_data.get("weather"):
                self.pyblock_data["weather"] = None
        elif pyblock_data:
            merged = dict(self.pyblock_data or {})
            for k, v in pyblock_data.items():
                if k in ("price_usd", "price_usd_xtb", "price_usd_blake2b", "sats_per_usd", "sats_per_usd_blake2b",
                         "xtb_sats_per_coin", "fee_fastest", "fee_halfhour", "fee_hour",
                         "mempool_tx_count", "mempool_vsize_mb") and (v is None or v == 0 or v == 0.0):
                    continue
                merged[k] = v
            for flag in ("is_offline", "sovereignty_locked", "rpc_failed", "from_cache", "use_own_node",
                         "using_public_mempool", "xtb_market_attempted", "xtb_market_ok",
                         "btc_price_attempted", "btc_price_ok", "xtb_quote_ok"):
                if flag in pyblock_data:
                    merged[flag] = pyblock_data[flag]
            self.pyblock_data = merged
        if self._has_pyblock_catalog_quote() != had_catalog_quote:
            self.adjust_window_size()
        # brak danych: zostaw last-good / zera — nigdy generate_simulated_pyblock_data

        # Update offline mode flag
        self.is_offline = pyblock_data.get("is_offline", False) if pyblock_data else False

        # Metryki halving
        halving_epoch = self.blockheight // 210000
        next_halving_block = (halving_epoch + 1) * 210000
        self.pyblock_data["halving_blocks_remaining"] = next_halving_block - self.blockheight
        self.pyblock_data["halving_epoch"] = halving_epoch

        glyph_type = self.config.get("glyph_type", "text")
        if glyph_type == "crypto":
            pubkey = self.config.get("glyph_public_key", "")
            self.current_glyph = generate_glyph(pubkey) if pubkey else "........"
        else:
            self.glyph_seed = self.config.get("glyph_seed", "adepthus-was-here")
            self.current_glyph = generate_glyph(self.glyph_seed)

        if pyblock_data:
            if pyblock_data.get("height_b"):
                self.blockheight_b = pyblock_data["height_b"]
            # FIX (2026-08-26): nie przyjmuj hash_b, który nie wygląda na hash bloku
            # (64 hex, nie same zera) — placeholder nigdy nie może wejść do pieczęci.
            if pyblock_data.get("hash_b") and _is_valid_block_hash(pyblock_data["hash_b"]):
                self.blockhash_b = pyblock_data["hash_b"]

        self.seal_id = _compute_active_seal_id(self)
        
        # ── Block FX (sesja /7777): detekcja "znaleziono blok" per łańcuch ──
        if bfx is not None:
            self._maybe_trigger_blockfx(height, getattr(self, "blockheight_b", 0))

        # Obliczenie wskaźnika ECM
        self.update_ecm_bar()
        self.update_live_data()
        self._push_live_telemetry_to_shader_views()

    def _push_live_telemetry_to_shader_views(self) -> None:
        """Push fresh dual-chain telemetry immediately to live shader/GL views."""
        lab = getattr(self, "_shader_lab_dialog", None)
        if _is_live_qt_obj(lab) and hasattr(lab, "fetch_parent_net_data"):
            lab.fetch_parent_net_data()

        fc = getattr(self, "floating_companion_3d", None)
        if _is_live_qt_obj(fc):
            glw = getattr(fc, "gl_widget", None)
            if _is_live_qt_obj(glw):
                glw.update()

        cw = getattr(self, "canvas_widget", None)
        if _is_live_qt_obj(cw):
            sw = getattr(cw, "shader_widget", None)
            if _is_live_qt_obj(sw) and sw.isVisible():
                sw.update()

    def toggle_monitor(self):
        if self.monitor_panel.isVisible():
            self.collapse_monitor()
        else:
            self.expand_monitor()

    def expand_monitor(self):
        self.monitor_panel.show()
        self.adjust_window_size()

    def collapse_monitor(self):
        self.monitor_panel.hide()
        self.adjust_window_size()

    # --- Mouse Drag Support ---
    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    # --- Drag & Drop Implementation ---
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            files = [url.toLocalFile() for url in event.mimeData().urls()]
            if files:
                QTimer.singleShot(0, lambda: self.process_dropped_files(files))

    def process_dropped_files(self, files):
        logging.info(f"Otrzymano pliki do zapieczętowania (Drag & Drop): {files}")
        # Sprawdzenie blokady BCI (Cognitive Override) — tylko jeśli opt-in włączony
        if self.config.get("bci_gate_enabled", False) and self.attention_metric < 0.35:
            logging.warning(
                f"[Cognitive Override] Zablokowano stemplowanie {len(files)} plik(ów) — "
                f"attention_metric={self.attention_metric:.2f} < 0.35. "
                "Sprawdź panel BCI Emulator (slidery Gamma/Alpha) jeśli to nieoczekiwane."
            )
            QMessageBox.critical(
                self, 
                "Cognitive Override Blocked", 
                "Transakcja epistemiczna zablokowana! Wykryto brak skupienia uwagi lub wysoki dysonans neuronalny."
            )
            return
            
        images = []
        pdfs = []
        valid_img_exts = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp']
        
        for path in files:
            path = os.path.normpath(path)
            if os.path.isdir(path):
                for root, _, walk_files in os.walk(path):
                    for f in walk_files:
                        ext = os.path.splitext(f)[1].lower()
                        full_path = os.path.join(root, f)
                        if ext in valid_img_exts:
                            images.append(full_path)
                        elif ext == '.pdf':
                            pdfs.append(full_path)
            else:
                ext = os.path.splitext(path)[1].lower()
                if ext in valid_img_exts:
                    images.append(path)
                elif ext == '.pdf':
                    pdfs.append(path)
                    
        if not images and not pdfs:
            QMessageBox.warning(self, "Pusty wybór", "Brak wspieranych plików do ostemplowania.")
            return
            
        if pdfs:
            from qt_dialogs import PyQtPDFSealConfiguratorDialog
            from PyQt5.QtWidgets import QDialog
            # FIX (audyt 2026-06): PyQtPDFSealConfiguratorDialog jest bezramkowy
            # (Qt.FramelessWindowHint) i wcześniej nie miał JAWNEGO pozycjonowania —
            # przy 2 monitorach o różnych współrzędnych/DPI domyślna pozycja Qt dla
            # takiego okna mogła wylądować tam, gdzie użytkownik nie patrzy (zobacz
            # nowe _center_dialog_on_parent w qt_dialogs.py). Dodatkowo dialog NIE
            # stempluje sam z siebie — wymaga kliknięcia "Zatwierdź" w środku (w
            # przeciwieństwie do upuszczenia JEDNEGO obrazu, które stempluje
            # natychmiast). Logi poniżej, żeby było jasne czy dialog się otworzył.
            logging.info(f"[PDF] Otwieram PDFSealConfiguratorDialog dla {len(pdfs)} PDF i {len(images)} obrazów.")
            dlg = PyQtPDFSealConfiguratorDialog(self.config, pdfs, images, self.capture_manager, self)
            result = dlg.exec_()
            logging.info(f"[PDF] PDFSealConfiguratorDialog zamknięty (accepted={result == QDialog.Accepted}). "
                         "Jeśli nie kliknięto w nim 'Zatwierdź', pliki NIE zostały zapieczętowane.")
        else:
            if len(images) > 1:
                title = "Masowe stemplowanie"
                msg_text = f"Przeciągnięto {len(images)} obrazów. Czy chcesz rozpocząć masowe stemplowanie?"
                if QMessageBox.question(self, title, msg_text, QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
                    self.capture_manager._submit_capture_task(self.capture_manager._stamp_batch_mixed, [], images, "bottom-center")
            else:
                self.capture_manager.stamp_file(images[0])

    def get_data_snapshot(self) -> Dict[str, Any]:
        return {
            "blockheight": self.blockheight,
            "hash_full": self.blockhash
        }

    def start_hotkey_listener(self) -> None:
        if not _OPTIONAL_DEPENDENCIES['pynput']:
            return
        # FIX (audyt V3/V1): globalny hook klawiatury win32 musi być SINGLETONEM
        # na proces. Wcześniejsza wersja tworzyła nowy GlobalHotKeys per widget —
        # przy kilku instancjach (testy / re-kreacje okna) hooki kumulowały się
        # aż do natywnego access violation w pynput\_util\win32.
        cls = TimechainWidgetQt
        prev = getattr(cls, "_shared_hotkey_listener", None)
        if prev is not None:
            try:
                prev.stop()
            except Exception:
                pass
            cls._shared_hotkey_listener = None
        hotkeys = {
            '<ctrl>+<shift>+1': self.capture_manager.capture_screenshot,
            '<ctrl>+<shift>+2': self.capture_manager.capture_video,
            '<ctrl>+<shift>+3': self.capture_manager.capture_gif,
            '<ctrl>+<alt>+1': lambda: self._start_region_capture(self.capture_manager.capture_screenshot),
            '<ctrl>+<alt>+2': lambda: self._start_region_capture(self.capture_manager.capture_video),
            '<ctrl>+<alt>+3': lambda: self._start_region_capture(self.capture_manager.capture_gif)
        }
        try:
            self._hotkey_listener = keyboard.GlobalHotKeys(hotkeys)
            self._hotkey_listener.start()
            cls._shared_hotkey_listener = self._hotkey_listener
            logging.info("Skróty aktywne: Ekran(Ctrl+Shift+1/2/3) | Region(Ctrl+Alt+1/2/3) dla PNG/MP4/GIF.")
        except Exception as e:
            logging.error(f"Nie udało się uruchomić nasłuchu skrótów: {e}")

    def _start_region_capture(self, callback):
        # Bezpieczne wywołanie w głównym wątku GUI za pomocą sygnału
        self.region_capture_requested.emit(callback)

    def _create_region_selector(self, callback):
        self.region_selector = RegionSelector(callback)
        self.region_selector.show()

    def open_notary_desk(self, file_paths=None):
        """Otwiera natywne, ascetyczne Biurko Notariusza Cyfrowego (Veritas Sovereign Notary Desk)."""
        try:
            from qt_dialogs import VeritasNotaryDeskDialog
            if not hasattr(self, "notary_desk_dialog") or self.notary_desk_dialog is None:
                self.notary_desk_dialog = VeritasNotaryDeskDialog(self.config, file_paths, self)
            elif file_paths:
                self.notary_desk_dialog.files_to_process.extend(file_paths)
                self.notary_desk_dialog._populate_files_table()
                
            self.open_dialog_safely(self.notary_desk_dialog, modal=False)
            self.notary_desk_dialog.show()
            self.notary_desk_dialog.raise_()
            self.notary_desk_dialog.activateWindow()
        except Exception as e:
            logging.error(f"[Notary Desk] Błąd otwierania biurka notariusza: {e}")

    def open_notary_widget(self, initial_path=None, compact: bool = False):
        """Otwiera cienki, fail-closed widget Veritas Notary oparty na veritas-lite>=1.2.2."""
        try:
            from notary_widget.widget import NotaryWidget
            if not hasattr(self, "notary_widget_window") or self.notary_widget_window is None:
                self.notary_widget_window = NotaryWidget(compact=compact, parent=None)
            if initial_path:
                self.notary_widget_window.route_path(initial_path)
            self.notary_widget_window.show()
            self.notary_widget_window.raise_()
            self.notary_widget_window.activateWindow()
        except Exception as e:
            logging.error(f"[Notary Widget] Błąd otwierania widgetu: {e}")

    def open_notary_tool(self, tool_name: str):
        """Otwiera NotaryWidget oraz wskazany dialog specjalistyczny (Mind Machine/BCI, QR, Live, Capability, Domain Pack)."""
        try:
            self.open_notary_widget(compact=False)
            if hasattr(self, "notary_widget_window") and self.notary_widget_window is not None:
                self.notary_widget_window.open_tool_dialog(tool_name)
        except Exception as e:
            logging.error(f"[Notary Tool {tool_name}] Błąd otwierania narzędzia: {e}")

    def _amd_shader_live(self) -> bool:
        """True gdy którykolwiek widget GLSL jest na ścieżce AMD (lite compose)."""
        try:
            for sw in self._desktop_shader_widgets():
                if getattr(sw, "_gl_lite_compose", False):
                    return True
            ssw = self._screensaver_shader_widget()
            if ssw is not None and getattr(ssw, "_gl_lite_compose", False):
                return True
        except Exception:
            pass
        return False

    def _desktop_shader_widgets(self):
        out = []
        cw = getattr(self, "canvas_widget", None)
        sw = getattr(cw, "shader_widget", None) if cw is not None else None
        if sw is not None:
            out.append(sw)
        fc = getattr(self, "floating_companion_3d", None)
        if fc is not None:
            glw = getattr(fc, "gl_widget", None)
            if glw is not None:
                out.append(glw)
        return out

    def _screensaver_shader_widget(self):
        ss = getattr(self, "screensaver_manager", None)
        try:
            win = getattr(ss, "active_window", None) if ss else None
            return getattr(win, "gl_widget", None) if win else None
        except Exception:
            return None

    def _pause_gl_widgets(self, widgets):
        for sw in widgets:
            try:
                if sw is not None and hasattr(sw, "set_gl_paused"):
                    sw.set_gl_paused(True)
            except Exception:
                logging.debug("[GL] pause failed", exc_info=True)

    def _resume_gl_widgets(self, widgets):
        for sw in widgets:
            try:
                if sw is not None and hasattr(sw, "set_gl_paused"):
                    sw.set_gl_paused(False)
            except Exception:
                logging.debug("[GL] resume failed", exc_info=True)

    def _pause_desktop_shaders(self):
        """Wygaszacz ON — zatrzymaj kostkę pulpitu (dwa konteksty GL = AV na AMD)."""
        self._pause_gl_widgets(self._desktop_shader_widgets())
        logging.info("[GL] Desktop shaders paused (screensaver)")

    def _pause_shaders_for_dialog(self):
        """Dual Wallet / ciężkie okno — zatrzymaj wszystkie shadery na czas dialogu."""
        widgets = list(self._desktop_shader_widgets())
        ssw = self._screensaver_shader_widget()
        if ssw is not None:
            widgets.append(ssw)
        self._pause_gl_widgets(widgets)
        ss = getattr(self, "screensaver_manager", None)
        try:
            win = getattr(ss, "active_window", None) if ss else None
            rt = getattr(win, "rotation_timer", None) if win else None
            if rt is not None:
                rt.stop()
        except Exception:
            pass
        logging.info("[GL] Shaders paused for dialog")

    def _resume_desktop_shaders(self, *_args):
        dlg = getattr(self, "_dual_wallet_dialog", None)
        try:
            if dlg is not None and dlg.isVisible():
                return
        except Exception:
            pass
        lab = getattr(self, "_shader_lab_dialog", None)
        try:
            if lab is not None and lab.isVisible():
                return
        except Exception:
            pass
        ss = getattr(self, "screensaver_manager", None)
        ss_active = False
        try:
            ss_active = bool(ss is not None and ss.is_active())
        except Exception:
            ss_active = False
        if not ss_active:
            self._resume_gl_widgets(self._desktop_shader_widgets())
        ssw = self._screensaver_shader_widget()
        if ssw is not None:
            self._resume_gl_widgets([ssw])
            ss = getattr(self, "screensaver_manager", None)
            try:
                win = getattr(ss, "active_window", None) if ss else None
                if win is not None and getattr(win, "rotation_active", False):
                    interval_sec = 30
                    if getattr(win, "config", None):
                        interval_sec = max(5, win.config.get("screensaver_cycle_interval_sec", 30))
                    if getattr(win, "rotation_timer", None):
                        win.rotation_timer.start(interval_sec * 1000)
            except Exception:
                pass
        logging.info("[GL] Desktop shaders resumed (ss_active=%s)", ss_active)

    def open_dual_chain_wallet(self):
        """Otwiera Portfel Dual-Chain Intent Desk (foolproof UX, respektuje notary_first_mode i hot_wallet_opt_in)."""
        try:
            self._pause_shaders_for_dialog()
            cfg = getattr(self, "config", None)
            notary_first = bool(cfg.get("notary_first_mode", True)) if cfg is not None else True
            hot_wallet_opt_in = bool(cfg.get("hot_wallet_opt_in", False)) if cfg is not None else False
            logging.info(
                "[Dual Wallet] Opening Intent Desk (notary_first_mode=%s, hot_wallet_opt_in=%s)",
                notary_first,
                hot_wallet_opt_in,
            )
            from dual_chain_wallet_dialog import VeritasDualChainWalletDialog
            if not hasattr(self, "_dual_wallet_dialog") or self._dual_wallet_dialog is None:
                self._dual_wallet_dialog = VeritasDualChainWalletDialog(self, self.config)
                try:
                    self._dual_wallet_dialog.finished.connect(self._resume_desktop_shaders)
                except Exception:
                    pass
            dlg = self._dual_wallet_dialog
            dlg.notary_first_mode = notary_first
            dlg.hot_wallet_opt_in = hot_wallet_opt_in

            # P0.7: Egzekwuj politykę runtime przy każdym otwarciu (również dla cache'owanego dialogu)
            if notary_first:
                try:
                    from dual_chain_wallet import DualChainIntent
                    if hasattr(dlg, "_on_intent_changed"):
                        dlg._on_intent_changed(DualChainIntent.NOTARY)
                    if hasattr(dlg, "_intent_btns") and DualChainIntent.NOTARY in dlg._intent_btns:
                        dlg._intent_btns[DualChainIntent.NOTARY].setChecked(True)
                except Exception:
                    pass

            if not hot_wallet_opt_in:
                try:
                    dlg._soft_sign = False
                    if hasattr(dlg, "chk_soft"):
                        dlg.chk_soft.setChecked(False)
                        dlg.chk_soft.setEnabled(False)
                        dlg.chk_soft.setToolTip(
                            "Wymaga jawnego opt-in w konfiguracji: hot_wallet_opt_in=True "
                            "(domyślnie zablokowane — tryb Notary-First / HWI-only)."
                        )
                    if hasattr(dlg, "chk_soft_ack"):
                        dlg.chk_soft_ack.setChecked(False)
                        dlg.chk_soft_ack.setEnabled(False)
                        dlg.chk_soft_ack.setVisible(False)
                except Exception:
                    pass
            else:
                try:
                    if hasattr(dlg, "chk_soft"):
                        dlg.chk_soft.setEnabled(True)
                except Exception:
                    pass

            if hasattr(dlg, "_apply_soft_sign_visibility"):
                try:
                    dlg._apply_soft_sign_visibility()
                except Exception:
                    pass

            self.open_dialog_safely(dlg, modal=False)
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()
        except Exception as e:
            logging.error(f"[Dual Wallet] Błąd otwierania Intent Desk: {e}", exc_info=True)
            self._resume_desktop_shaders()
            try:
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.critical(self, "Portfel Dual-Chain", f"Nie udało się otworzyć:\n{e}")
            except Exception:
                pass

    def open_stamp_file_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Wybierz plik do ostemplowania", "", 
            "Obsługiwane pliki (*.png *.jpg *.jpeg *.bmp *.gif *.mp4 *.pdf *.docx *.txt *.zip);;Wszystkie pliki (*)"
        )
        if file_path:
            self.open_notary_desk([file_path])

    def switch_active_profile(self, name):
        """Przełącza aktywny profil tożsamości i natychmiast odświeża widget."""
        profiles_list = self.config.get("glyph_profiles", [])
        matched_profile = None
        for p in profiles_list:
            if p.get("name") == name:
                matched_profile = p
                break
                
        if not matched_profile:
            return
            
        self.config.set("active_glyph_profile", name)
        
        # Zapisujemy wartości aktywnego profilu w głównym słowniku konfiguracji
        self.config.set("glyph_type", matched_profile.get("glyph_type", "text"))
        self.config.set("glyph_seed", matched_profile.get("glyph_seed", ""))
        self.config.set("glyph_private_key", matched_profile.get("glyph_private_key", ""))
        self.config.set("glyph_public_key", matched_profile.get("glyph_public_key", ""))
        
        self.config.save()
        
        # Odświeżamy dane i widok widgetu
        self.update_live_data()
        
        logging.info(f"Przełączono profil tożsamości na: {name}")
        
        # Jeśli panel ustawień jest otwarty, odświeżamy go
        if hasattr(self, "settings_dialog") and self.settings_dialog and self.settings_dialog.isVisible():
            idx = self.settings_dialog.profile_combo.findText(name)
            if idx >= 0:
                self.settings_dialog.profile_combo.setCurrentIndex(idx)

    def verify_stamped_file_dialog(self):
        """Otwiera okno wyboru pliku i weryfikuje jego metadane oraz sygnaturę Veritas."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Wybierz plik do weryfikacji Veritas", 
            self.config.get("capture_folder", ""), 
            "Pliki Veritas (*.png *.pdf)"
        )
        if not file_path:
            return
            
        try:
            ext = os.path.splitext(file_path)[1].lower()
            if ext == ".png":
                self._verify_png_file(file_path)
            elif ext == ".pdf":
                self._verify_pdf_file(file_path)
            else:
                QMessageBox.warning(self, "Błąd", "Obsługiwane są tylko pliki PNG oraz PDF.")
        except Exception as e:
            QMessageBox.critical(self, "Błąd", f"Wystąpił błąd podczas weryfikacji pliku:\n{e}")

    def _verify_png_file(self, file_path: str):
        from PIL import Image
        import hashlib
        import html
        import io
        import veritas_engine as ve

        with Image.open(file_path) as img:
            meta = dict(img.info or {})
            seal = meta.get("veritas_seal")
            height = meta.get("veritas_blockheight")
            blockhash = meta.get("veritas_blockhash")
            glyph = meta.get("veritas_glyph")
            pubkey = meta.get("veritas_public_key")
            orig_hash = meta.get("veritas_orig_hash")
            source_hash = meta.get("veritas_source_hash")
            signature = meta.get("veritas_signature")

            if not seal and not glyph:
                QMessageBox.information(
                    self,
                    "Brak metadanych",
                    "Wskazany plik PNG nie zawiera metadanych Veritas."
                )
                return

            current_hash = None
            if pubkey and signature and orig_hash:
                buffer = io.BytesIO()
                img.save(buffer, "PNG")
                current_hash = hashlib.sha256(buffer.getvalue()).hexdigest()

        esc = lambda v: html.escape(str(v), quote=True) if v is not None else "Brak"
        info_text = (
            f"<b>Metadane Veritas w pliku PNG:</b><br/>"
            f"• <b>Seal ID:</b> {esc(seal) if seal else 'Brak'}<br/>"
            f"• <b>Block Height:</b> {esc(height) if height else 'Brak'}<br/>"
            f"• <b>Block Hash:</b> <small>{esc(blockhash) if blockhash else 'Brak'}</small><br/>"
            f"• <b>Glif wizualny:</b> {esc(glyph) if glyph else 'Brak'}<br/>"
        )
        if source_hash:
            info_text += (
                f"• <b>Hash pliku źródłowego (przed stemplowaniem):</b> "
                f"<small>{esc(source_hash)}</small><br/>"
            )

        if pubkey and signature and orig_hash:
            # Weryfikacja sygnatury kryptograficznej (fail-closed)
            hash_match = (current_hash == str(orig_hash).strip().lower())
            verified = False
            try:
                sig_bytes = bytes.fromhex(str(signature).strip())
                orig_hash_bytes = bytes.fromhex(str(orig_hash).strip())
                if ve and len(sig_bytes) == 64 and len(orig_hash_bytes) == 32:
                    verified = bool(ve.verify_proof_signature(str(pubkey).strip(), sig_bytes, orig_hash_bytes))
            except Exception:
                verified = False

            status_text = (
                "<span style='color:#2ECC71; font-weight:bold;'>ZWERYFIKOWANY POPRAWNIE</span>"
                if (verified and hash_match) else
                "<span style='color:#E74C3C; font-weight:bold;'>BŁĄD WERYFIKACJI SYGNATURY / MODYFIKACJA PLIKU</span>"
            )

            sig_preview = esc(str(signature)[:30])
            info_text += (
                f"<hr/>"
                f"🛡️ <b>Status Veritas L3:</b> {status_text}<br/>"
                f"• <b>Klucz publiczny kuratora:</b> <small>{esc(pubkey)}</small><br/>"
                f"• <b>Zapisany Hash obrazu PNG:</b> <small>{esc(orig_hash)}</small><br/>"
                f"• <b>Obecny Hash obrazu PNG:</b> <small>{esc(current_hash)}</small> "
                f"({'Zgodny' if hash_match else 'ZMODYFIKOWANY!'})<br/>"
                f"• <b>Sygnatura (Schnorr):</b> <small>{sig_preview}...</small><br/>"
            )
        elif pubkey or signature:
            info_text += (
                f"<hr/>"
                f"🛡️ <b>Status Veritas L3:</b> "
                f"<span style='color:#E74C3C; font-weight:bold;'>BŁĄD — NIEKOMPLETNE METADANE PODPISU (FAIL-CLOSED)</span>"
            )
        else:
            info_text += (
                f"<hr/>"
                f"⚠️ <b>Status Veritas L3:</b> Brak podpisu kryptograficznego (tryb dziedzictwa / tekstowy). "
                f"Tożsamość kuratora nie została zweryfikowana kryptograficznie."
            )

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Weryfikacja Veritas PNG")
        msg_box.setTextFormat(Qt.RichText)
        msg_box.setText(info_text)
        msg_box.exec_()

    def _verify_pdf_file(self, file_path: str):
        import hashlib
        import html
        import re
        import pikepdf
        import veritas_engine as ve

        xmp_text = None
        with pikepdf.open(file_path) as pdf:
            meta_stream = pdf.Root.get("/Metadata")
            if meta_stream is not None:
                xmp_text = str(meta_stream.read_bytes(), encoding='utf-8', errors='ignore')

        if not xmp_text:
            QMessageBox.information(
                self,
                "Brak metadanych",
                "Wskazany plik PDF nie zawiera metadanych XMP."
            )
            return

        def extract_tag(xml, tag):
            m = re.search(rf'<{tag}>(.*?)</{tag}>', xml, flags=re.DOTALL)
            return m.group(1) if m else None

        seal = extract_tag(xmp_text, "veritas:seal")
        height = extract_tag(xmp_text, "veritas:blockheight")
        blockhash = extract_tag(xmp_text, "veritas:hash")
        glyph = extract_tag(xmp_text, "veritas:glyph")
        pubkey = extract_tag(xmp_text, "veritas:public_key")
        orig_hash = extract_tag(xmp_text, "veritas:file_sha256")
        signature = extract_tag(xmp_text, "veritas:signature")

        if not seal and not glyph:
            QMessageBox.information(
                self,
                "Brak metadanych",
                "Wskazany plik PDF nie zawiera metadanych Veritas."
            )
            return

        # Strumieniowe obliczenie SHA-256 bieżącego pliku PDF (dla jasnego odróżnienia od XMP orig_hash)
        pdf_hasher = hashlib.sha256()
        with open(file_path, "rb") as pf:
            while True:
                chunk = pf.read(1024 * 1024)
                if not chunk:
                    break
                pdf_hasher.update(chunk)
        current_pdf_sha256 = pdf_hasher.hexdigest()

        esc = lambda v: html.escape(str(v), quote=True) if v is not None else "Brak"
        info_text = (
            f"<b>Metadane Veritas w pliku PDF (XMP):</b><br/>"
            f"• <b>Seal ID:</b> {esc(seal) if seal else 'Brak'}<br/>"
            f"• <b>Block Height:</b> {esc(height) if height else 'Brak'}<br/>"
            f"• <b>Block Hash:</b> <small>{esc(blockhash) if blockhash else 'Brak'}</small><br/>"
            f"• <b>Glif wizualny:</b> {esc(glyph) if glyph else 'Brak'}<br/>"
            f"• <b>SHA-256 bieżącego pliku PDF:</b> <small>{esc(current_pdf_sha256)}</small><br/>"
        )

        # P0.2 (fail-closed): NIGDY nie oznaczaj treści PDF jako w pełni zweryfikowanej wyłącznie z XMP.
        # Podpis XMP dotyczy wyłącznie deklarowanego orig_hash (pliku wejściowego sprzed stempla),
        # natomiast same bajty treści PDF NIE są chronione przez XMP przed podmianą/skopiowaniem /Metadata.
        if pubkey and signature and orig_hash:
            verified = False
            try:
                sig_bytes = bytes.fromhex(str(signature).strip())
                orig_hash_bytes = bytes.fromhex(str(orig_hash).strip())
                if ve and len(sig_bytes) == 64 and len(orig_hash_bytes) == 32:
                    verified = bool(ve.verify_proof_signature(str(pubkey).strip(), sig_bytes, orig_hash_bytes))
            except Exception:
                verified = False

            if verified:
                status_text = (
                    "<span style='color:#F5A623; font-weight:bold;'>"
                    "CZĘŚCIOWA WERYFIKACJA — PODPIS XMP (orig_hash) POPRAWNY, TREŚĆ PDF NIEZWERYFIKOWANA"
                    "</span>"
                )
            else:
                status_text = (
                    "<span style='color:#E74C3C; font-weight:bold;'>"
                    "BŁĄD WERYFIKACJI SYGNATURY XMP — ODRZUCONO (FAIL-CLOSED)"
                    "</span>"
                )

            sig_preview = esc(str(signature)[:30])
            info_text += (
                f"<hr/>"
                f"🛡️ <b>Status Veritas L3:</b> {status_text}<br/>"
                f"• <b>Podpis XMP nad orig_hash (BIP-86 Schnorr):</b> "
                f"{'POPRAWNY' if verified else 'NIEPRAWIDŁOWY / ODRZUCONY'}<br/>"
                f"• <b>Integralność bajtów treści PDF:</b> <b>NIEZWERYFIKOWANA</b> "
                f"(metadane XMP nie chronią treści PDF przed podmianą lub skopiowaniem /Metadata)<br/>"
                f"• <b>Klucz publiczny kuratora:</b> <small>{esc(pubkey)}</small><br/>"
                f"• <b>Deklarowany orig_hash w XMP (plik przed stemplowaniem):</b> <small>{esc(orig_hash)}</small><br/>"
                f"• <b>Sygnatura (Schnorr):</b> <small>{sig_preview}...</small><br/>"
                f"• <i>Uwaga: Aby potwierdzić autentyczność samego dokumentu PDF, zweryfikuj zewnętrzny dowód "
                f"(.veritas.json / .ots / .tsr) lub porównaj SHA-256 oryginału z orig_hash.</i>"
            )
        else:
            info_text += (
                f"<hr/>"
                f"🛡️ <b>Status Veritas L3:</b> "
                f"<span style='color:#E74C3C; font-weight:bold;'>"
                f"NIEZWERYFIKOWANY — BRAK LUB NIEKOMPLETNY PODPIS KRYPTOGRAFICZNY W XMP (FAIL-CLOSED)"
                f"</span><br/>"
                f"• <b>Integralność bajtów treści PDF:</b> <b>NIEZWERYFIKOWANA</b>."
            )

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Weryfikacja Veritas PDF")
        msg_box.setTextFormat(Qt.RichText)
        msg_box.setText(info_text)
        msg_box.exec_()

    def show_veritas_seal_dialog(self):
        from qt_dialogs import PyQtVeritasSealDialog
        use_custom_node = self.config.get("use_custom_node", False)
        ots_enabled = self.config.get("ots_enabled", False)
        opreturn_enabled = self.config.get("opreturn_enabled", False)
        ecm = compute_ecm_confidence(
            has_data=True,
            use_custom_node=use_custom_node,
            ots_enabled=ots_enabled,
            opreturn_enabled=opreturn_enabled
        )
        
        dlg = PyQtVeritasSealDialog(
            self.config, 
            self.blockheight, 
            self.blockhash, 
            self.current_glyph, 
            self.seal_id, 
            ecm, 
            self
        )
        self.position_dialog_next_to_me(dlg)
        dlg.exec_()

    def show_pdf_settings_dialog(self):
        from qt_dialogs import PyQtPDFSettingsDialog
        dlg = PyQtPDFSettingsDialog(self.config, self)
        self.position_dialog_next_to_me(dlg)
        dlg.exec_()

    def show_standalone_opreturn_dialog(self):
        from qt_dialogs import PyQtStandaloneOpreturnDialog
        dlg = PyQtStandaloneOpreturnDialog(self.config, self.capture_manager, self)
        self.position_dialog_next_to_me(dlg)
        dlg.exec_()

    def launch_pyblock(self):
        """Otwiera Glass Terminal i startuje PyBlock (z fallbackiem do OS console)."""
        try:
            self.toggle_glass_terminal(True)
            if self.mining_controller:
                self.mining_controller.start_slot("pyblock")
                if self.glass_terminal and hasattr(self.glass_terminal, "tabs"):
                    self.glass_terminal.tabs.setCurrentIndex(0)
                return
        except Exception as e:
            logging.warning(f"Glass Terminal PyBlock fallback → OS console: {e}")
        cmd = self.config.get("pyblock_command", "pyblock")
        PyBlockLauncher.launch(cmd)

    def launch_pyblock_miner(self):
        """Otwiera Glass Terminal i startuje PyBlockMiner."""
        try:
            self.toggle_glass_terminal(True)
            if self.mining_controller:
                self.mining_controller.start_slot("miner")
                if self.glass_terminal and hasattr(self.glass_terminal, "tabs"):
                    self.glass_terminal.tabs.setCurrentIndex(1)
                return
        except Exception as e:
            logging.warning(f"Glass Terminal Miner fallback → OS console: {e}")
        cmd = self.config.get("pyblock_miner_command", "pyblockMiner")
        PyBlockLauncher.launch(cmd)

    def on_capture_success(self, filepath: str, cap_type: str):
        # 1. Odtwórz dźwięk sukcesu
        try:
            from sound_engine import KurantSoundResonator
            success_sound = self.config.get("kurant_sound_success", "sovereign_chime")
            repeat_count = self.config.get("kurant_repeat_count", 1)
            vol_pct = self.config.get("kurant_volume", 80)
            KurantSoundResonator.play_preset(success_sound, repeatability=repeat_count, volume_factor=vol_pct / 100.0)
        except Exception as e:
            logging.error(f"Błąd odtwarzania dźwięku: {e}")

        # 2. Wyznacz telemetrię ASMP i zaktualizuj wektor EEV
        asmp_info = ""
        if cap_type in ["Obraz", "PDF"] and hasattr(self, 'controller'):
            try:
                from veritas_engine import shadow_mode_comparison_runner, Path
                import os
                
                # Dynamiczne generowanie aksjomatów na podstawie rzeczywistych właściwości pliku
                basename = os.path.basename(filepath)
                ext = os.path.splitext(basename)[1].lower().strip('.') or "bin"
                size = os.path.getsize(filepath) if os.path.exists(filepath) else 1024
                
                # Rzeczywisty pomiar entropii Shannona z bajtów pliku (próbka do 64 KB)
                shannon_entropy = 0.0
                try:
                    if os.path.exists(filepath):
                        with open(filepath, "rb") as f_in:
                            sample_bytes = f_in.read(65536)
                            if sample_bytes:
                                from collections import Counter
                                counts = Counter(sample_bytes)
                                total_len = len(sample_bytes)
                                shannon_entropy = -sum((cnt / total_len) * math.log2(cnt / total_len) for cnt in counts.values())
                except Exception as ent_err:
                    logging.debug(f"[ASMP] Błąd pomiaru entropii pliku: {ent_err}")
                
                axiom_format = f"AxiomFormat{ext.upper()}"
                axiom_size = "AxiomSizeLarge" if size > 1024 * 1024 else "AxiomSizeSmall"
                axiom_entropy = "AxiomEntropyHigh" if shannon_entropy >= 6.0 else ("AxiomEntropyMedium" if shannon_entropy >= 3.5 else "AxiomEntropyLow")
                
                base_masses = {
                    "AxiomGenesis": 1.2,
                    axiom_format: 0.9 if ext in ["pdf", "png", "jpg", "jpeg"] else 0.6,
                    axiom_size: 0.8 if size > 1024 * 1024 else 1.1,
                    axiom_entropy: 0.95
                }
                
                paths = [
                    Path("path_1", 0.85, ["AxiomGenesis", axiom_format], is_contradictory=False),
                    Path("path_2", 0.50, [axiom_size, axiom_entropy], is_contradictory=False)
                ]
                
                res = shadow_mode_comparison_runner(filepath, paths, base_masses, self.controller)
                asmp_info = f"\nSpadek niepewności (ASMP): {res['uncertainty_reduction_percent']:.2f}%"
                
                # Zapisanie wyników do wektora EEV w czasie rzeczywistym
                self.eev.U_path = res["u_final"]
                active_m = res["active_masses"]
                if active_m:
                    self.eev.M_E = sum(active_m.values()) / len(active_m)
                
                # Tarcie topologiczne zależy od wielkości zmian masy
                self.eev.F_XYZW = max(0.05, min(0.95, res["mass_adjustment_magnitude"] * 0.15))
                # Dysonans powiązany ze zużyciem budżetu
                self.eev.D_epistemic = max(0.02, min(0.85, 1.0 - res["budget_remaining_percent"]))
                
                # Odświeżenie interfejsu monitora EEV
                # FIX (audyt): on_capture_success działa w tle na threading.Thread
                # (via CaptureManager._submit_capture_task), a update_eev_display()
                # bezpośrednio wywołuje .setValue() na widgetach QProgressBar —
                # modyfikacja GUI spoza wątku Qt prowadzi do niestabilności/crashy.
                if hasattr(self, 'monitor_panel') and self.monitor_panel:
                    QTimer.singleShot(0, self.monitor_panel.update_eev_display)
                    
            except Exception as e:
                logging.error(f"Nie udało się uruchomić walidacji ASMP: {e}")
                
        # 3. Rodzaj wyświetlanego komunikatu
        msg_type = self.config.get("kurant_message_type", "full_l3")
        
        if msg_type == "none_flash":
            # Brak okna - tylko flasz widgetu
            return
            
        elif msg_type == "short":
            content = (
                f"Zapieczętowano pomyślnie.\n\n"
                f"Seal ID: {self.seal_id}\n"
                f"Glyph: {self.current_glyph}"
            )
            self.info_message_requested.emit("Veritas Seal Created", content)
            
        else: # full_l3
            content = (
                f"Pomyślnie zapieczętowano plik typu: {cap_type}.\n\n"
                f"Zapisano w:\n{filepath}\n\n"
                f"Seal ID: {self.seal_id}\nGlyph: {self.current_glyph}{asmp_info}"
            )
            self.info_message_requested.emit("Veritas Seal Created", content)

    def on_capture_error(self, message: str):
        # Odtwórz dźwięk błędu
        try:
            from sound_engine import KurantSoundResonator
            error_sound = self.config.get("kurant_sound_error", "error_buzz")
            repeat_count = self.config.get("kurant_repeat_count", 1)
            vol_pct = self.config.get("kurant_volume", 80)
            KurantSoundResonator.play_preset(error_sound, repeatability=repeat_count, volume_factor=vol_pct / 100.0)
        except Exception as e:
            logging.error(f"Błąd odtwarzania dźwięku: {e}")
            
        self.error_message_requested.emit("Błąd Veritas", f"Wystąpił błąd podczas stemplowania/przechwytywania:\n\n{message}")

    def on_capture_progress(self, val: int, max_val: int, text: str):
        self.capture_progress_requested.emit(val, max_val, text)

    def _apply_capture_progress(self, val: int, max_val: int, text: str):
        logging.info(f"[Progress] {val}/{max_val} — {text}")
        self.stamp_progress_val = val
        self.stamp_progress_max = max_val
        self.stamp_progress_text = text
        self.stamp_progress_active = (val < max_val) if max_val > 0 else False
        if hasattr(self, 'canvas_widget'):
            self.canvas_widget.update()

    def on_pre_capture(self):
        self.hide_requested.emit()

    def on_post_capture(self):
        self.show_requested.emit()

    def show_window_delayed(self):
        QTimer.singleShot(200, self.show)

    def show_info_message(self, title: str, content: str):
        QMessageBox.information(self, title, content)

    def show_error_message(self, title: str, content: str):
        QMessageBox.critical(self, title, content)

class RegionSelector(QWidget):
    """Półprzezroczysty widget do wyboru regionu ekranu za pomocą myszy."""
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.start_pos = None
        self.end_pos = None
        self.global_press_pos = None
        
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.CrossCursor)
        
        if _OPTIONAL_DEPENDENCIES['screeninfo']:
            from screeninfo import get_monitors
            try:
                monitors = get_monitors()
                screens = QApplication.screens()
                logical_rects = []
                
                for m in monitors:
                    mx = m.x + m.width / 2
                    my = m.y + m.height / 2
                    best_screen = None
                    best_dist = float('inf')
                    for s in screens:
                        dpr = s.devicePixelRatio() if hasattr(s, "devicePixelRatio") else 1.0
                        geom = s.geometry()
                        px = geom.x() * dpr
                        py = geom.y() * dpr
                        pw = geom.width() * dpr
                        ph = geom.height() * dpr
                        
                        if px <= mx <= px + pw and py <= my <= py + ph:
                            best_screen = s
                            break
                        
                        cx = px + pw / 2
                        cy = py + ph / 2
                        dist = (mx - cx) ** 2 + (my - cy) ** 2
                        if dist < best_dist:
                            best_dist = dist
                            best_screen = s
                    
                    dpr = (best_screen.devicePixelRatio() if hasattr(best_screen, "devicePixelRatio") else 1.0) if best_screen else 1.0
                    lx = m.x / dpr
                    ly = m.y / dpr
                    lw = m.width / dpr
                    lh = m.height / dpr
                    logical_rects.append((lx, ly, lw, lh))
                
                min_x = min(r[0] for r in logical_rects)
                min_y = min(r[1] for r in logical_rects)
                max_x = max(r[0] + r[2] for r in logical_rects)
                max_y = max(r[1] + r[3] for r in logical_rects)
                self.setGeometry(int(min_x), int(min_y), int(max_x - min_x), int(max_y - min_y))
            except Exception:
                self.showFullScreen()
        else:
            self.showFullScreen()
            
    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
            
            if self.start_pos and self.end_pos:
                rect = QRect(self.start_pos, self.end_pos)
                painter.setCompositionMode(QPainter.CompositionMode_Clear)
                painter.fillRect(rect, Qt.transparent)
                
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
                
                # Find accent color based on active theme
                parent = self.parent() or QApplication.activeWindow()
                accent_color = Qt.red
                if parent and hasattr(parent, "config"):
                    tpl = parent.config.get("widget_template", "glass_shadow")
                    if tpl == "cyberpunk":
                        accent_color = QColor("#ff00ff")
                    elif tpl == "console":
                        accent_color = QColor("#33ff33")
                    elif tpl == "minimalist":
                        accent_color = QColor("#ffffff")
                    else:
                        accent_color = QColor("#00d4ff")
                
                pen = QPen(accent_color, 1.5, Qt.SolidLine)
                painter.setPen(pen)
                painter.drawRect(rect)
        finally:
            if painter.isActive():
                painter.end()
            
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start_pos = event.pos()
            self.end_pos = event.pos()
            self.global_press_pos = self.mapToGlobal(self.start_pos)
            self.update()
            
    def mouseMoveEvent(self, event):
        if self.start_pos:
            self.end_pos = event.pos()
            self.update()
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.start_pos:
            self.end_pos = event.pos()
            x = min(self.start_pos.x(), self.end_pos.x()) + self.x()
            y = min(self.start_pos.y(), self.end_pos.y()) + self.y()
            w = abs(self.start_pos.x() - self.end_pos.x())
            h = abs(self.start_pos.y() - self.end_pos.y())
            
            self.close()
            if w > 5 and h > 5:
                screen = None
                if self.global_press_pos:
                    screen = QApplication.screenAt(self.global_press_pos)
                if not screen:
                    screen = QApplication.primaryScreen()
                dpr = (screen.devicePixelRatio() if hasattr(screen, "devicePixelRatio") else 1.0) if screen else 1.0
                
                phys_x = int(x * dpr)
                phys_y = int(y * dpr)
                phys_w = int(w * dpr)
                phys_h = int(h * dpr)
                
                QTimer.singleShot(100, lambda: self.callback((phys_x, phys_y, phys_w, phys_h)))

class PyBlockLauncher:
    @staticmethod
    def launch(command: str):
        """Uruchamia polecenie użytkownika bez shell=True (argv list / CREATE_NEW_CONSOLE)."""
        try:
            # FIX (audyt 2026-06 + 2026-09): shlex posix=False na Windows;
            # bez shell=True — jak glass_terminal._split_command.
            args = [a.strip('"').strip("'") for a in shlex.split(command or "", posix=(sys.platform != "win32"))]
            if not args:
                logging.error("PyBlockLauncher: puste polecenie.")
                return
            if sys.platform == "win32":
                # Nowa konsola bez shell=True (unika interpolacji metaznaków cmd).
                creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0x00000010)
                subprocess.Popen(args, shell=False, creationflags=creationflags)
            elif platform.system() == "Darwin":
                # Nie wstrzykuj surowego command do AppleScript — przekaż argv.
                subprocess.Popen(["open", "-a", "Terminal"] + args, shell=False)
            else:
                for term in ["gnome-terminal", "konsole", "kitty", "alacritty", "wezterm", "xterm", "lxterminal", "mate-terminal"]:
                    if not shutil.which(term):
                        continue
                    if term == "gnome-terminal":
                        subprocess.Popen([term, "--"] + args, shell=False)
                    elif term == "konsole":
                        subprocess.Popen([term, "-e"] + args, shell=False)
                    elif term == "kitty":
                        subprocess.Popen([term] + args, shell=False)
                    elif term == "alacritty":
                        subprocess.Popen([term, "-e"] + args, shell=False)
                    elif term == "wezterm":
                        subprocess.Popen([term, "start", "--"] + args, shell=False)
                    else:
                        subprocess.Popen([term, "-e"] + args, shell=False)
                    return
                logging.error("Nie znaleziono obsługiwanego emulatora terminala.")
        except Exception as e:
            logging.error(f"Nie udało się uruchomić PyBlock: {e}")


def get_shape_path(rect: QRectF, shape: str, corner_radius: float) -> QPainterPath:
    path = QPainterPath()
    if shape == "circle":
        path.addEllipse(rect)
    elif shape == "pill":
        r = rect.height() / 2
        path.addRoundedRect(rect, r, r)
    elif shape == "hexagon":
        w = rect.width()
        h = rect.height()
        points = [
            QPointF(rect.x() + w * 0.25, rect.y()),
            QPointF(rect.x() + w * 0.75, rect.y()),
            QPointF(rect.x() + w, rect.y() + h * 0.5),
            QPointF(rect.x() + w * 0.75, rect.y() + h),
            QPointF(rect.x() + w * 0.25, rect.y() + h),
            QPointF(rect.x(), rect.y() + h * 0.5)
        ]
        poly = QPolygonF(points)
        path.addPolygon(poly)
    elif shape in ["crystal_prism", "crystal"]:
        w = rect.width()
        h = rect.height()
        points = [
            QPointF(rect.x() + w * 0.3, rect.y()),
            QPointF(rect.x() + w * 0.7, rect.y()),
            QPointF(rect.x() + w, rect.y() + h * 0.35),
            QPointF(rect.x() + w * 0.7, rect.y() + h),
            QPointF(rect.x() + w * 0.3, rect.y() + h),
            QPointF(rect.x(), rect.y() + h * 0.35)
        ]
        poly = QPolygonF(points)
        path.addPolygon(poly)
    elif shape in ["crystal_block", "crystal_hologram"]:
        w = rect.width()
        h = rect.height()
        bev = min(w, h) * 0.16
        points = [
            QPointF(rect.x() + bev, rect.y()),
            QPointF(rect.x() + w - bev, rect.y()),
            QPointF(rect.x() + w, rect.y() + bev),
            QPointF(rect.x() + w, rect.y() + h - bev),
            QPointF(rect.x() + w - bev, rect.y() + h),
            QPointF(rect.x() + bev, rect.y() + h),
            QPointF(rect.x(), rect.y() + h - bev),
            QPointF(rect.x(), rect.y() + bev)
        ]
        poly = QPolygonF(points)
        path.addPolygon(poly)
    elif shape == "rounded_rect":
        path.addRoundedRect(rect, corner_radius, corner_radius)
    else:  # "rect"
        path.addRect(rect)
    return path

class _PlateHudOverlay(QWidget):
    """Napisy HUD nad oknem shadera. Samo GL nie niesie tekstu płytki."""

    def __init__(self, canvas):
        super().__init__(None)
        self._canvas = canvas
        self.setWindowFlags(
            Qt.Tool
            | Qt.FramelessWindowHint
            | Qt.WindowDoesNotAcceptFocus
            | Qt.WindowStaysOnTopHint
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.NoFocus)

    def paintEvent(self, event):
        canvas = self._canvas
        if getattr(canvas, "_in_paint", False) or getattr(self, "_in_paint", False):
            return
        parent = canvas.window()
        if parent is None or not hasattr(parent, "config"):
            return
        hole = canvas._plate_shader_hole()
        self._in_paint = True
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.TextAntialiasing)
            painter.translate(-hole.x(), -hole.y())
            canvas._plate_text_only = True
            canvas._render_canvas(painter, parent, parent.config.get("widget_template", "3d_glass_plate"))
        finally:
            canvas._plate_text_only = False
            self._in_paint = False
            if painter.isActive():
                painter.end()


def _cube_hud_row(label: str, value: str) -> str:
    """Jedna krótka linia HUD: stała szerokość etykiety, wartość po prawej stronie etykiety."""
    text = " ".join(str(value or "").split())
    if not text:
        text = "—"
    return f"{str(label):<4} {text}"


def _cube_hud_height(value) -> str:
    try:
        height = int(value or 0)
    except (TypeError, ValueError):
        return "—"
    return str(height) if height > 0 else "—"


def _cube_hud_hash_prefix(value, length: int = 8) -> str:
    token = str(value or "").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", token) or set(token.lower()) == {"0"}:
        return "—"
    return token[:length].lower()


def _cube_hud_host(url: str) -> str:
    host = str(url or "").strip()
    if not host:
        return "—"
    host = host.replace("https://", "").replace("http://", "").split("/")[0]
    if "@" in host:
        host = host.rsplit("@", 1)[-1]
    return host or "—"


def _cube_lite_version() -> str:
    try:
        import veritas_lite
        ver = str(getattr(veritas_lite, "__version__", "") or "").strip()
        if ver:
            return ver
    except Exception:
        pass
    return "1.2.2"


def _cube_hud_usd(value, decimals: int = 2) -> str:
    """Kwota USD już w dolarach. Bez dzielenia przez 1000 i bez ucinania skali.

    ``price_usd`` / ``price_usd_core`` to kurs BTC z mempool (dziesiątki tysięcy).
    ``price_usd_xtb`` to last NonKYC XBT/USDT (setki dolarów, np. 608.62).
    Iloraz katalogu (BTC_USD × sats/1e8) i placeholder w rodzaju 1.25 nie są tym polem.
    """
    try:
        px = float(value)
    except (TypeError, ValueError):
        return "—"
    if not (px > 0) or px == float("inf"):
        return "—"
    places = 0 if int(decimals) <= 0 else int(decimals)
    return f"${px:,.{places}f}"


def build_cube_hud_faces(parent) -> List[List[str]]:
    """Sześć ścian kostki: jeden panel na ścianę, bez powtórzonych linii.

    Kolejność jest zgodna z geometrią kostki (0..5). Tylne ściany nie dostają
    tej tekstury — maluje ją tylko ściana zwrócona do kamery.
    """
    cfg = getattr(parent, "config", None)
    get = cfg.get if cfg is not None and hasattr(cfg, "get") else (lambda _k, _d=None: _d)
    pdata = getattr(parent, "pyblock_data", None) or {}

    def _num(value, kind="float"):
        try:
            return float(value or 0) if kind == "float" else int(value or 0)
        except (TypeError, ValueError):
            return 0

    # Te same pola co płytka HUD: BTC z price_usd, MKT z lastu NonKYC (price_usd_xtb).
    btc_px = pdata.get("price_usd_core")
    if not btc_px:
        btc_px = pdata.get("price_usd")
    sats = _num(pdata.get("sats_per_usd_core") or pdata.get("sats_per_usd"), "int")
    btc_px_txt = _cube_hud_usd(btc_px, 0)
    sats_txt = f"{sats:,}/$" if sats > 0 else "—"
    mkt_txt = _cube_hud_usd(pdata.get("price_usd_xtb"), 2)
    try:
        from pyblock_quote import format_xtb_quote
        cat_txt = format_xtb_quote(0, pdata.get("xtb_sats_per_coin"), bool(pdata.get("xtb_quote_ok")))
    except Exception:
        cat_txt = "—"

    rails = [
        "RAILS",
        _cube_hud_row("BTC$", btc_px_txt),
        _cube_hud_row("SATS", sats_txt),
        _cube_hud_row("MKT", mkt_txt),
        _cube_hud_row("CAT", cat_txt),
    ]

    priv = str(get("glyph_private_key", "") or "")
    if not _OPTIONAL_DEPENDENCIES.get("keyring"):
        ring = "OFF"
    elif priv.startswith("keyring:"):
        ring = "ACTIVE"
    else:
        ring = "READY"
    if not _OPTIONAL_DEPENDENCIES.get("opentimestamps"):
        ots = "ABSENT"
    elif get("ots_enabled", False):
        ots = "ON"
    else:
        ots = "OFF"
    vault = [
        "VAULT",
        _cube_hud_row("RING", ring),
        _cube_hud_row("SIG", "BIP-340"),
        _cube_hud_row("SEAL", "FAIL-CLOSED"),
        _cube_hud_row("OTS", ots),
        _cube_hud_row("LITE", _cube_lite_version()),
    ]

    if get("cube_watermark_face_enabled", True):
        glyph_type = str(get("glyph_type", "text") or "text")
        if glyph_type == "crypto":
            ident = str(getattr(parent, "current_glyph", "") or "").strip()
        else:
            ident = str(
                get("glyph_seed", "")
                or getattr(parent, "glyph_seed", "")
                or getattr(parent, "current_glyph", "")
                or ""
            ).strip()
        ident = " ".join(ident.split()) or "—"
        if len(ident) > 18:
            ident = ident[:17] + "…"
        hx = _cube_hud_hash_prefix(getattr(parent, "blockhash", ""), 6)
        hb = _cube_hud_hash_prefix(getattr(parent, "blockhash_b", ""), 6)
        local_when = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        witness = [
            "WITNESS",
            _cube_hud_row("ID", ident),
            _cube_hud_row("WHEN", local_when),
            _cube_hud_row("XBT", _cube_hud_height(getattr(parent, "blockheight", 0))),
            _cube_hud_row("BTC", _cube_hud_height(getattr(parent, "blockheight_b", 0))),
            _cube_hud_row("HASH", f"{hx}|{hb}"),
        ]
    else:
        try:
            from timechain_config import APP_VERSION, VERITAS_PROTOCOL_VERSION
        except Exception:
            APP_VERSION, VERITAS_PROTOCOL_VERSION = "21.7.0", "v10.3"
        try:
            from pyblock_quote import format_seal_display
            seal_txt = format_seal_display(getattr(parent, "seal_id", ""), limit=18)
        except Exception:
            seal_txt = "—"
        mode = str(get("app_mode", "full") or "full").upper()
        witness = [
            "ENGINE",
            _cube_hud_row("GLYPH", str(getattr(parent, "current_glyph", "") or "—")),
            _cube_hud_row("MARK", seal_txt),
            _cube_hud_row("PROTO", VERITAS_PROTOCOL_VERSION),
            _cube_hud_row("MODE", mode),
            _cube_hud_row("APP", APP_VERSION),
        ]

    bar = getattr(parent, "ecm_bar", None)
    if bar is not None and hasattr(bar, "value"):
        try:
            score = f"{int(bar.value())}%"
        except (TypeError, ValueError):
            score = "—"
    else:
        score = "—"
    try:
        from pyblock_quote import bitcoin_halving_remaining
        halving = bitcoin_halving_remaining(getattr(parent, "blockheight_b", 0))
        halve_txt = f"{halving[0]:,} blk" if halving else "—"
    except Exception:
        halve_txt = "—"
    offline = bool(pdata.get("is_offline", False) or getattr(parent, "is_offline", False))
    if offline:
        src = "OFFLINE"
    elif pdata.get("from_cache"):
        src = "CACHE"
    else:
        src = "LIVE"
    ecm = [
        "ECM",
        _cube_hud_row("SCORE", score),
        _cube_hud_row("OPRET", "ON" if get("opreturn_enabled", False) else "OFF"),
        _cube_hud_row("HALVE", halve_txt),
        _cube_hud_row("SRC", src),
    ]

    if hasattr(parent, "_get_swatch_time"):
        try:
            beat = str(parent._get_swatch_time() or "—")
        except Exception:
            beat = "—"
    else:
        beat = "—"
    utc_txt = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
    clock = [
        "TIME",
        _cube_hud_row("BEAT", beat),
        _cube_hud_row("UTC", utc_txt),
        _cube_hud_row("ZONE", "CET"),
    ]

    if pdata.get("fee_estimate_ok", True) is False:
        fees = "—"
    else:
        fast = pdata.get("fee_fastest")
        slow = pdata.get("fee_hour")
        if fast in (None, "") and slow in (None, ""):
            fees = "—"
        else:
            fees = f"{fast or 0}|{slow or 0} sat"
    txs = _num(pdata.get("mempool_tx_count"), "int")
    vsize = _num(pdata.get("mempool_vsize_mb"))
    if get("use_custom_node", False):
        link = _cube_hud_host(str(get("bitcoin_core_rpc_url", "") or ""))
    elif offline:
        link = "OFFLINE"
    else:
        link = "PUBLIC"
    core = [
        "CORE",
        _cube_hud_row("POOL", f"{txs:,} tx" if txs > 0 else "—"),
        _cube_hud_row("VSIZE", f"{vsize:.1f} MB" if vsize > 0 else "—"),
        _cube_hud_row("FEES", fees),
        _cube_hud_row("LINK", link),
    ]
    return [rails, vault, witness, ecm, clock, core]


class TimechainCanvasWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.tilt_x = 0.0
        self.tilt_y = 0.0
        self.hover_pos = None
        self.clicked_button = None
        self.drag_active = False
        self.drag_start_pos = None
        self.ripple_trail = []
        self._last_ripple_pos = None
        self._last_ripple_time = 0.0
        self._last_anim_ts = time.perf_counter()
        self._hud_copy_zones = []  # [(QRectF logical, label, full_value), ...]
        self._hud_copy_toast_text = ""
        self._hud_copy_toast_until = 0.0
        self._pressed_copy_zone = None
        self._press_global_pos = None
        self._cached_tooltip = None
        self._cached_cursor_shape = None
        self._plate_tilt_buf = None
        self._plate_shadow_cache_key = None
        self._plate_shadow_cache_img = None
        self._plate_layer1_cache_key = None
        self._plate_layer1_cache_img = None
        self._plate_layer2_cache_key = None
        self._plate_layer2_cache_img = None
        self._ripple_sprite_cache = {}
        self._active_plate_buf_painter = None
        
        # Nowe dynamiczne efekty wizualne
        self.button_ripples = []
        self.matrix_streams = []
        self.ambient_particles = []
        self.frame_ripple_trail = []  # sesja /7777: kręgi wody na rantcie
        self.button_hover_opacity = {}
        
        # Interactive 3D Cube variables
        self.user_rot_x = 0.0
        self.user_rot_y = 0.0
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.dragging_cube = False
        self.cube_scale = 1.0
        
        # Cube pulse animation on new block
        self.cube_pulse_active = False
        self.cube_pulse_frame = 0
        self.cube_pulse_duration = 30  # ~0.5s at 60fps
        
        # Chain addition animation
        self.chain_anim_active = False
        self.chain_anim_frame = 0
        self.chain_anim_duration = 80  # ~1.3s at 60fps
        
        # Stamping progress bar drawing state
        self.stamp_bar_opacity = 0.0
        
        # Wave oscilloscope state
        self._wave_gain = 1.0
        self._wave_mix = 0.0
        self._wave_history = []
        self._wave_sparks = []
        self._wave_spark_cooldown = 0.0
        
        # dynamic OpenGL widget for shader_cube
        self.shader_widget = None
        try:
            from shader_visualizer import ShaderOpenGLWidget
            self.shader_widget = ShaderOpenGLWidget(self)
            self.shader_widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            self.shader_widget.setFocusPolicy(Qt.NoFocus)
            self.shader_widget.lower()
            self.shader_widget.hide()
        except Exception as e:
            logging.error(f"Nie udało się zainicjalizować ShaderOpenGLWidget w Canvas: {e}")
            
        self.setAcceptDrops(True)
        
        # Cursor blink timer for console template
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self.update)
        self.blink_timer.start(500)
        
        # High-frequency animation timer for glass_shadow, 3d_glass_plate and other animated effects (60 FPS)
        self.anim_frame = 0
        self.anim_timer = QTimer(self)
        self.anim_timer.setTimerType(Qt.PreciseTimer)
        self.anim_timer.timeout.connect(self.on_anim_tick)
        self.anim_timer.start(16)  # 60 FPS (16 ms)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.sync_shader_widget_geometry()

    def _plate_needs_shader_fbo(self, parent) -> bool:
        cfg = parent.config
        return bool(
            cfg.get("glass_plate_shader_bg_enabled", False)
            or int(cfg.get("cube_shader_blend", 0) or 0) > 0
        )

    def _shader_fbo_host(self):
        """Osobne okno narzędzia, nie dziecko płytki. Natywny GL jako dziecko
        przezroczystego HUD na Windowsie/AMD rysuje się czarnym prostokątem."""
        host = getattr(self, "_shader_fbo_window", None)
        if not isinstance(host, QWidget):
            class _DpiSafeHostWidget(QWidget):
                def nativeEvent(self_host, eventType, message):
                    if sys.platform == "win32":
                        try:
                            import ctypes
                            from ctypes import wintypes
                            addr = int(message)
                            if addr:
                                msg = wintypes.MSG.from_address(addr)
                                if msg.message == 0x02E0 and msg.lParam:  # WM_DPICHANGED
                                    new_dpi = msg.wParam & 0xFFFF
                                    if new_dpi > 0:
                                        scale_dpr = new_dpi / 96.0
                                        rc = wintypes.RECT.from_address(msg.lParam)
                                        tw = max(1, self_host.width())
                                        th = max(1, self_host.height())
                                        rc.right = rc.left + int(round(tw * scale_dpr))
                                        rc.bottom = rc.top + int(round(th * scale_dpr))
                        except Exception:
                            pass
                    return super().nativeEvent(eventType, message)

            host = _DpiSafeHostWidget(None)
            host.setWindowFlags(
                Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
            )
            host.setAttribute(Qt.WA_ShowWithoutActivating, True)
            host.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            host.setAttribute(Qt.WA_TranslucentBackground, False)
            host.setFocusPolicy(Qt.NoFocus)
            host.setWindowOpacity(1.0)
            host.setWindowTitle("veritas-shader-fbo")
            self._shader_fbo_window = host
        return host

    def _map_shader_widget(self, on_screen: bool, geom) -> None:
        """Kostka shaderowa leży na płótnie. Tło płytki bierze klatkę z osobnego okna."""
        widget = self.shader_widget
        if on_screen:
            host = getattr(self, "_shader_fbo_window", None)
            if isinstance(host, QWidget) and host.isVisible():
                host.hide()
            if widget.parent() is not self:
                widget.hide()
                widget.setParent(self)
            widget._plate_capture_only = False
            widget.setAttribute(Qt.WA_DontShowOnScreen, False)
            widget.setAttribute(Qt.WA_AlwaysStackOnTop, True)
            widget.setAttribute(Qt.WA_TranslucentBackground, True)
            widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            if widget.geometry() != geom:
                widget.setGeometry(geom)
            if not widget.isVisible():
                widget.show()
            if hasattr(widget, "set_gl_paused"):
                widget.set_gl_paused(False)
            widget.lower()
            return
        self._place_plate_shader_host()

    def sync_shader_widget_geometry(self):
        if not hasattr(self, "shader_widget") or not self.shader_widget:
            return
        parent = self.window()
        if not hasattr(parent, "config"):
            return
        tpl = parent.config.get("widget_template", "glass_shadow")
        from PyQt5.QtCore import QRect
        if tpl == "shader_cube":
            self._map_shader_widget(True, self.rect())
        elif tpl == "3d_glass_plate" and self._plate_needs_shader_fbo(parent):
            fw = max(256, min(640, int(self.width() or 256)))
            fh = max(192, min(480, int(self.height() or 256)))
            self._map_shader_widget(False, QRect(0, 0, fw, fh))
        elif tpl == "3d_cube":
            if not self.shader_widget.isVisible():
                self.shader_widget.show()
                self.shader_widget.lower()
            scale_val = parent.config.get("widget_scale_factor", 1.0) or 1.0
            cube_scale = getattr(self, "cube_scale", 1.0)
            pulse_bonus = 0.0
            if getattr(self, 'cube_pulse_active', False):
                progress = self.cube_pulse_frame / max(1, self.cube_pulse_duration)
                pulse_bonus = 0.45 * math.sin(progress * math.pi)
            sz_outer = 56.0 * (cube_scale + pulse_bonus)
            face_sz = int(2.0 * sz_outer * scale_val)
            face_sz = max(10, face_sz)
            target_geom = QRect(-face_sz - 50, -face_sz - 50, face_sz, face_sz)
            if self.shader_widget.geometry() != target_geom:
                self.shader_widget.setGeometry(target_geom)
                self.shader_widget.lower()
        else:
            if self.shader_widget.isVisible():
                self.shader_widget.hide()
            host = getattr(self, "_shader_fbo_window", None)
            if isinstance(host, QWidget) and host.isVisible():
                host.hide()
            overlay = getattr(self, "_plate_hud_overlay", None)
            if isinstance(overlay, QWidget) and overlay.isVisible():
                overlay.hide()
            top = self.window()
            if top is not None and hasattr(top, "clearMask"):
                try:
                    if not top.config.get("glass_plate_shader_bg_enabled", False):
                        top.clearMask()
                except Exception:
                    pass

    def _live_plate_shader_widget(self):
        """Widget, który już rysuje obraz. Lab i Companion działają; ukryte FBO na AMD nie."""
        parent = self.window()
        if parent is None:
            return None
        for owner_name in ("_shader_lab_dialog", "floating_companion_3d"):
            owner = getattr(parent, owner_name, None)
            try:
                if owner is None or not owner.isVisible():
                    continue
                glw = getattr(owner, "gl_widget", None)
                if glw is not None and glw.isVisible() and not getattr(glw, "_gl_paused", False):
                    return glw
            except Exception:
                continue
        return None

    def _plate_shows_shader(self, parent) -> bool:
        if parent.config.get("glass_plate_shader_bg_enabled", False):
            return True
        return self._live_plate_shader_widget() is not None

    def _plate_shader_hole(self):
        """Obszar danych pod wierszem LCD/BG GFX. Tam wchodzi okno shadera."""
        parent = self.window()
        scale = 1.0
        if parent is not None and hasattr(parent, "config"):
            scale = float(parent.config.get("widget_scale_factor", 1.0) or 1.0)
        x = int(round(18 * scale))
        y = int(round(50 * scale))
        w = max(48, int(self.width() - round(36 * scale)))
        h = max(48, int(self.height() - round(72 * scale)))
        return QRect(x, y, w, h)

    def _plate_display_rect(self):
        """Środek płytki, poza marginesem cienia. Okno GL nie może leżeć pod cieniem."""
        parent = self.window()
        scale = 1.0
        if parent is not None and hasattr(parent, "config"):
            scale = float(parent.config.get("widget_scale_factor", 1.0) or 1.0)
        margin = int(round(96 * scale))
        x = margin
        y = margin
        w = int(self.width() - 2 * margin)
        h = int(self.height() - 2 * margin)
        if w < 160 or h < 120:
            return QRect()
        return QRect(x, y, w, h)

    def _hide_plate_shader_host(self):
        widget = getattr(self, "shader_widget", None)
        if widget is not None and widget.isVisible() and widget.parent() is not self:
            if hasattr(widget, "set_gl_paused"):
                widget.set_gl_paused(True)
            widget.hide()
        host = getattr(self, "_shader_fbo_window", None)
        if isinstance(host, QWidget) and host.isVisible():
            host.hide()
        overlay = getattr(self, "_plate_hud_overlay", None)
        if isinstance(overlay, QWidget) and overlay.isVisible():
            overlay.hide()

    def _place_plate_shader_host(self):
        """Okno GL pod płytką, na monitorze. Maska okna zostaje nietknięta."""
        widget = self.shader_widget
        if widget is None:
            return
        host = self._shader_fbo_host()
        main = self.window()
        if main is not None:
            widget.parent_window = main
        if widget.parent() is not host:
            widget.hide()
            widget.setParent(host)
        area = self._plate_display_rect()
        if area.isEmpty():
            return
        origin = self.mapToGlobal(area.topLeft())
        if not getattr(widget, "_plate_format_locked", False):
            from PyQt5.QtGui import QSurfaceFormat
            fmt = QSurfaceFormat()
            fmt.setAlphaBufferSize(0)
            fmt.setDepthBufferSize(24)
            fmt.setStencilBufferSize(0)
            fmt.setSamples(0)
            widget.setFormat(fmt)
            widget._plate_opaque_window = True
            widget._plate_format_locked = True
        widget._plate_capture_only = False
        widget.setAttribute(Qt.WA_DontShowOnScreen, False)
        widget.setAttribute(Qt.WA_AlwaysStackOnTop, False)
        widget.setAttribute(Qt.WA_TranslucentBackground, False)
        widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        inner = QRect(0, 0, area.width(), area.height())
        if widget.geometry() != inner:
            widget.setGeometry(inner)
        target = QRect(int(origin.x()), int(origin.y()), area.width(), area.height())
        host.setWindowOpacity(1.0)
        moved = host.geometry() != target
        if moved:
            host.setGeometry(target)
        if not host.isVisible():
            host.show()
            logging.info("[Shader] płytka: okno GL %sx%s", area.width(), area.height())
        if not widget.isVisible():
            widget.show()
        if hasattr(widget, "set_gl_paused"):
            widget.set_gl_paused(False)
        widget.update()
        if main is not None and (moved or not getattr(self, "_plate_host_stacked", False)):
            host.stackUnder(main)
            self._plate_host_stacked = True

    def _pull_plate_shader_frame(self):
        parent = self.window()
        if parent is None or not parent.config.get("glass_plate_shader_bg_enabled", False):
            self._hide_plate_shader_host()
            return
        if self._live_plate_shader_widget() is not None:
            self._hide_plate_shader_host()
            return
        now = time.time()
        if now - getattr(self, "_last_shader_bg_grab_time", 0.0) < 0.016:
            self._place_plate_shader_host()
            return
        self._place_plate_shader_host()
        widget = getattr(self, "shader_widget", None)
        if widget is None or not widget.isVisible():
            return
        try:
            grabbed = widget.grabFramebuffer()
        except Exception:
            logging.debug("[Shader] zrzut płytki pominięty", exc_info=True)
            return
        if shader_frame_has_ink(grabbed):
            if getattr(self, "_cached_shader_bg_img", None) is None:
                logging.info("[Shader] płytka HUD: klatka %sx%s", grabbed.width(), grabbed.height())
            self._cached_shader_bg_img = grabbed
            self._last_shader_bg_grab_time = now

    def step_ripples(self, dt: float) -> bool:
        """Ewoluuje kręgi pod myszką, kręgi rantu i kręgi kliknięć na bazie rzeczywistego dt (60 FPS)."""
        dt = max(0.0, min(0.05, float(dt)))
        changed = False

        if hasattr(self, "ripple_trail") and self.ripple_trail:
            fade_per_sec = 1.15
            active_trail = []
            for rip in self.ripple_trail:
                rip["age"] = float(rip.get("age", 1.0)) - fade_per_sec * dt
                if rip["age"] > 0.0:
                    start_r = float(rip.get("start_radius", 3.5))
                    max_r = float(rip.get("max_radius", 46.0))
                    progress = max(0.0, min(1.0, 1.0 - rip["age"]))
                    ease_out = 1.0 - (1.0 - progress) ** 3
                    rip["radius"] = start_r + (max_r - start_r) * ease_out
                    active_trail.append(rip)
            self.ripple_trail = active_trail
            changed = True

        if hasattr(self, "frame_ripple_trail") and self.frame_ripple_trail:
            active_fr = []
            for rip in self.frame_ripple_trail:
                rip["age"] = float(rip.get("age", 1.0)) - 1.15 * dt
                if rip["age"] > 0.0:
                    start_r = float(rip.get("start_radius", 4.0))
                    max_r = float(rip.get("max_radius", 46.0))
                    progress = max(0.0, min(1.0, 1.0 - rip["age"]))
                    ease_out = 1.0 - (1.0 - progress) ** 3
                    rip["radius"] = start_r + (max_r - start_r) * ease_out
                    active_fr.append(rip)
            self.frame_ripple_trail = active_fr
            changed = True

        if hasattr(self, "button_ripples") and self.button_ripples:
            active_ripples = []
            for rip in self.button_ripples:
                rip["radius"] = float(rip.get("radius", 0.0)) + 90.0 * dt
                rip["alpha"] = float(rip.get("alpha", 1.0)) - 2.4 * dt
                if rip["alpha"] > 0.0:
                    active_ripples.append(rip)
            self.button_ripples = active_ripples
            changed = True

        return changed

    def on_anim_tick(self, dt_override=None):
        if getattr(self, "_in_paint", False):
            return
        now_ts = time.perf_counter()
        if dt_override is not None:
            dt = max(0.001, min(0.05, float(dt_override)))
        else:
            prev_ts = getattr(self, "_last_anim_ts", None)
            if prev_ts is None:
                dt = 1.0 / 60.0
            else:
                dt = max(0.001, min(0.05, now_ts - prev_ts))
        self._last_anim_ts = now_ts
        dt_frames = dt * 60.0
        self.anim_frame += 1
        needs_update = False
        if getattr(self, 'cube_pulse_active', False):
            self.sync_shader_widget_geometry()

        # ── Hover scale (sesja /7777): płynna interpolacja min↔max ──
        _p0 = self.window()
        if (_p0 and hasattr(_p0, "config") and bfx is not None
                and _p0.config.get("hover_scale_enabled", False)
                and hasattr(self, "hover_scale_current")):
            lo = float(_p0.config.get("hover_scale_min", 1.0))
            hi = float(_p0.config.get("hover_scale_max", 1.2))
            tgt = max(lo, min(hi, float(getattr(self, "hover_scale_target", 1.0))))
            new = bfx.next_hover_scale(self.hover_scale_current, tgt,
                                       float(_p0.config.get("hover_scale_speed", 0.18)))
            if abs(new - self.hover_scale_current) > 1e-4:
                self.hover_scale_current = new
                if hasattr(_p0, "adjust_window_size"):
                    _p0.adjust_window_size()
        parent = self.window()
        if parent and hasattr(parent, "config"):
            tpl = parent.config.get("widget_template", "glass_shadow")
            if tpl == "3d_cube" and not getattr(self, "dragging_cube", False):
                # Żel: prędkość kątowa gaśnie, impuls przychodzi z nowego bloku.
                from gel_prism import step_gel
                impulse = 0.0
                spin_vel = float(getattr(self, "cube_spin_velocity", 0.0) or 0.0)
                if spin_vel > 0.01:
                    impulse = spin_vel
                    self.cube_spin_velocity *= (0.96 ** dt_frames)
                    if self.cube_spin_velocity <= 0.01:
                        self.cube_spin_velocity = 0.0
                bass = 0.0
                eng = getattr(parent, "audio_engine", None)
                if eng is not None:
                    bass = float(getattr(eng, "u_bass", 0.0) or 0.0)
                gx = float(getattr(self, "gel_vx", 0.00115) or 0.0)
                gy = float(getattr(self, "gel_vy", 0.0008) or 0.0)
                gx += float(getattr(self, "vel_x", 0.0) or 0.0)
                gy += float(getattr(self, "vel_y", 0.0) or 0.0)
                gx, gy = step_gel(gx, gy, impulse, bass)
                self.gel_vx, self.gel_vy = gx, gy
                self.vel_x = float(getattr(self, "vel_x", 0.0) or 0.0) * (0.9 ** dt_frames)
                self.vel_y = float(getattr(self, "vel_y", 0.0) or 0.0) * (0.9 ** dt_frames)
                self.user_rot_x += gx * dt_frames
                self.user_rot_y += gy * dt_frames
                needs_update = True
            elif tpl == "shader_cube" and not getattr(self, "dragging_cube", False):
                # Obsługa spinu po nowym bloku (bączek)
                spin_vel = getattr(self, "cube_spin_velocity", 0.0)
                if spin_vel > 0.01:
                    self.user_rot_x += spin_vel * 0.7 * dt_frames
                    self.user_rot_y += spin_vel * 1.0 * dt_frames
                    self.cube_spin_velocity *= (0.96 ** dt_frames)
                else:
                    # Łagodna rotacja w stanie spoczynku
                    self.user_rot_x += 0.004 * dt_frames
                    self.user_rot_y += 0.006 * dt_frames
                
                # Dodatkowa bezwładność po przeciąganiu myszą
                vel_x = getattr(self, "vel_x", 0.0)
                vel_y = getattr(self, "vel_y", 0.0)
                if abs(vel_x) > 0.0001 or abs(vel_y) > 0.0001:
                    self.user_rot_x += vel_x * dt_frames
                    self.user_rot_y += vel_y * dt_frames
                    self.vel_x *= (0.95 ** dt_frames)
                    self.vel_y *= (0.95 ** dt_frames)
                needs_update = True
                if hasattr(self, "shader_widget") and self.shader_widget and self.shader_widget.isVisible():
                    self.shader_widget.update()
            elif tpl == "3d_glass_plate" and self._plate_shows_shader(parent):
                self.user_rot_x += 0.004 * dt_frames
                self.user_rot_y += 0.006 * dt_frames
                if not getattr(self, "drag_active", False):
                    try:
                        self._pull_plate_shader_frame()
                    except Exception:
                        logging.debug("[Shader] klatka płytki pominięta", exc_info=True)
                needs_update = True

            # Cube pulse animation tick
            if getattr(self, 'cube_pulse_active', False):
                self.cube_pulse_frame += 1
                if self.cube_pulse_frame >= self.cube_pulse_duration:
                    self.cube_pulse_active = False
                needs_update = True

            # Chain animation tick
            if getattr(self, 'chain_anim_active', False):
                self.chain_anim_frame += 1
                if self.chain_anim_frame >= self.chain_anim_duration:
                    self.chain_anim_active = False
                needs_update = True

            if hasattr(parent, "lightning_active") and parent.lightning_active:
                parent.lightning_frame += 1
                if parent.lightning_frame >= parent.lightning_duration:
                    parent.lightning_active = False
                needs_update = True

            # Update dynamic glass/water ripple trail, frame ripples & button ripples (dt-driven 60 FPS)
            if self.step_ripples(dt):
                needs_update = True

            # Symmetrical oscilloscope micro-sparks (dt-driven 60 FPS)
            if getattr(self, "_wave_sparks", None):
                active_ws = []
                for sp in self._wave_sparks:
                    sp["age"] -= sp["decay"] * dt
                    if sp["age"] > 0.0:
                        sp["dx"] += sp["vx"] * dt
                        sp["dy"] += sp["vy"] * dt
                        sp["vy"] *= (0.94 ** dt_frames)
                        active_ws.append(sp)
                self._wave_sparks = active_ws
                needs_update = True
            if getattr(self, "_wave_spark_cooldown", 0.0) > 0.0:
                self._wave_spark_cooldown = max(0.0, self._wave_spark_cooldown - dt)

            # Ambient sparks particles update
            if hasattr(self, "ambient_particles"):
                active_particles = []
                for p in self.ambient_particles:
                    p["x"] += p["vx"] * dt_frames
                    p["y"] += p["vy"] * dt_frames
                    p["alpha"] -= p["fade"] * dt_frames
                    if p["alpha"] > 0:
                        active_particles.append(p)
                self.ambient_particles = active_particles
                
                # Spawn new particles up to 30 if in glass_shadow/3d_glass_plate/cyberpunk/3d_cube
                if tpl in ["glass_shadow", "3d_glass_plate", "cyberpunk", "3d_cube"] and len(self.ambient_particles) < 30:
                    scale_val = parent.config.get("widget_scale_factor", 1.0) or 1.0
                    w_logical = self.width() / scale_val
                    h_logical = self.height() / scale_val
                    
                    if tpl == "3d_cube":
                        px = random.uniform(w_logical / 2 - 25, w_logical / 2 + 25)
                        py = random.uniform(h_logical / 2 - 30, h_logical / 2 + 20)
                        vx = random.uniform(-0.15, 0.15)
                        vy = random.uniform(-0.4, -0.1)
                        fade = random.uniform(0.008, 0.02)
                    else:
                        px = random.uniform(15, w_logical - 15)
                        py = h_logical - 35
                        vx = random.uniform(-0.25, 0.25)
                        vy = random.uniform(-0.6, -0.15)
                        fade = random.uniform(0.005, 0.015)
                        
                    self.ambient_particles.append({
                        "x": px,
                        "y": py,
                        "vx": vx,
                        "vy": vy,
                        "size": random.uniform(1.2, 3.2),
                        "alpha": 1.0,
                        "fade": fade
                    })
                needs_update = True

            # Matrix streams update
            if tpl in ["console", "cyberpunk", "3d_glass_plate", "3d_cube"]:
                scale_val = parent.config.get("widget_scale_factor", 1.0) or 1.0
                w_logical = self.width() / scale_val
                h_logical = self.height() / scale_val
                
                if not self.matrix_streams:
                    num_columns = int(w_logical // 18)
                    for col_idx in range(num_columns):
                        self.matrix_streams.append({
                            "x": 20 + col_idx * 16,
                            "y": random.uniform(-100, h_logical - 40),
                            "speed": random.uniform(0.5, 1.5),
                            "chars": [random.choice(["0", "1", "x", "y", "z", "₿", "a", "b", "c"]) for _ in range(12)],
                            "length": random.randint(5, 12)
                        })
                else:
                    for stream in self.matrix_streams:
                        stream["y"] += stream["speed"] * dt_frames
                        if stream["y"] - stream["length"] * 10 > h_logical - 40:
                            stream["y"] = -random.randint(40, 150)
                            stream["speed"] = random.uniform(0.5, 1.5)
                            stream["chars"] = [random.choice(["0", "1", "x", "y", "z", "₿", "a", "b", "c"]) for _ in range(12)]
                needs_update = True

            # Smooth button hover opacity transition
            hovered = self.get_hovered_button(self.hover_pos)
            btn_rects = self.get_buttons_rects()
            for btn_name in btn_rects:
                target = 1.0 if hovered == btn_name else 0.0
                curr = self.button_hover_opacity.get(btn_name, 0.0)
                if curr != target:
                    step = 0.08 * dt_frames
                    if curr < target:
                        self.button_hover_opacity[btn_name] = min(target, curr + step)
                    else:
                        self.button_hover_opacity[btn_name] = max(target, curr - step)
                    needs_update = True

            # ── Block FX particle physics (sesja /8888: poza paintEvent) ──
            if bfx is not None:
                _fx_store = getattr(parent, "blockfx", None) or getattr(self, "blockfx", None)
                if _fx_store:
                    for _fk in ("a", "b"):
                        _fst = _fx_store.get(_fk)
                        if _fst and _fst.get("active") and _fst.get("particles_live"):
                            _fst["particles_live"] = bfx.update_particles(
                                _fst["particles_live"], dt=dt, gravity=4.0, drag=0.99)
                            needs_update = True

            # Pełne 60 FPS odświeżanie animowanych widoków HUD i kręgów pod myszką
            if needs_update or tpl in ["glass_shadow", "cyberpunk", "console", "3d_glass_plate", "3d_cube"]:
                self.update()

    def _generate_lightning_path(self, start: QPointF, end: QPointF, max_displacement: float, min_segment: float = 3.0, branch_chance: float = 0.28) -> QPainterPath:
        path = QPainterPath()
        path.moveTo(start)
        
        def subdivide(p1, p2, disp, depth=0):
            dx = p2.x() - p1.x()
            dy = p2.y() - p1.y()
            dist = math.hypot(dx, dy)
            if dist < min_segment or disp < 0.5 or depth > 7:
                path.lineTo(p2)
                return
            
            mx = (p1.x() + p2.x()) / 2.0
            my = (p1.y() + p2.y()) / 2.0
            nx = -dy / (dist if dist > 0 else 1.0)
            ny = dx / (dist if dist > 0 else 1.0)
            offset = (random.uniform(-1.4, 1.4)) * disp
            mid = QPointF(mx + nx * offset, my + ny * offset)
            
            subdivide(p1, mid, disp * 0.62, depth + 1)
            
            if random.random() < branch_chance and depth < 4:
                angle = random.uniform(-math.pi/2.0, math.pi/2.0)
                cos_a = math.cos(angle)
                sin_a = math.sin(angle)
                bx = (dx * cos_a - dy * sin_a) * random.uniform(0.4, 0.8)
                by = (dx * sin_a + dy * cos_a) * random.uniform(0.4, 0.8)
                branch_end = QPointF(mid.x() + bx, mid.y() + by)
                
                orig_pos = path.currentPosition()
                path.moveTo(mid)
                subdivide(mid, branch_end, disp * 0.55, depth + 2)
                path.moveTo(orig_pos)
            
            subdivide(mid, p2, disp * 0.62, depth + 1)

        dx = end.x() - start.x()
        dy = end.y() - start.y()
        dist = math.hypot(dx, dy)
        
        if dist > 20.0:
            nx = -dy / dist
            ny = dx / dist
            bulge = random.uniform(-0.25, 0.25) * dist
            m_x = (start.x() + end.x()) / 2.0 + nx * bulge
            m_y = (start.y() + end.y()) / 2.0 + ny * bulge
            mid_point = QPointF(m_x, m_y)
            
            subdivide(start, mid_point, max_displacement)
            subdivide(mid_point, end, max_displacement)
        else:
            subdivide(start, end, max_displacement)
            
        return path

    def _generate_all_lightning_paths(self, w, h):
        # Generate the four main edges
        top_p = self._generate_lightning_path(QPointF(0, 0), QPointF(w, 0), 10.0)
        right_p = self._generate_lightning_path(QPointF(w, 0), QPointF(w, h), 10.0)
        bottom_p = self._generate_lightning_path(QPointF(w, h), QPointF(0, h), 10.0)
        left_p = self._generate_lightning_path(QPointF(0, h), QPointF(0, 0), 10.0)
        
        # Generate jagged branches (instead of spirals)
        sparks_paths = []
        edges = [
            (QPointF(0, 0), QPointF(w, 0), -math.pi/2), # top
            (QPointF(w, 0), QPointF(w, h), 0),          # right
            (QPointF(w, h), QPointF(0, h), math.pi/2),  # bottom
            (QPointF(0, h), QPointF(0, 0), math.pi)     # left
        ]
        for p1, p2, base_ang in edges:
            for _ in range(2):
                t = random.uniform(0.15, 0.85)
                sp_start = QPointF(p1.x() * (1 - t) + p2.x() * t, p1.y() * (1 - t) + p2.y() * t)
                length = random.uniform(18.0, 36.0)
                angle = base_ang + random.uniform(-math.pi/3, math.pi/3)
                sp_end = QPointF(sp_start.x() + length * math.cos(angle), sp_start.y() + length * math.sin(angle))
                sparks_paths.append(self._generate_lightning_path(sp_start, sp_end, 5.0, min_segment=4.0, branch_chance=0.0))
                
        # Generate jumping arcs across the plate
        jumping_arcs = []
        num_arcs = random.randint(1, 3)
        for _ in range(num_arcs):
            sides = ["t", "r", "b", "l"]
            s1 = random.choice(sides)
            s2 = random.choice([s for s in sides if s != s1])
            
            def get_random_pt(s):
                if s == "t": return QPointF(random.uniform(20, w - 20), 10)
                if s == "b": return QPointF(random.uniform(20, w - 20), h - 10)
                if s == "l": return QPointF(10, random.uniform(20, h - 20))
                if s == "r": return QPointF(w - 10, random.uniform(20, h - 20))
            
            p1 = get_random_pt(s1)
            p2 = get_random_pt(s2)
            jumping_arcs.append(self._generate_lightning_path(p1, p2, 25.0, min_segment=4.0, branch_chance=0.3))
            
        # Generate static floating spark particles
        sparks_particles = []
        parent = self.window()
        cfg = parent.config.config if (parent and hasattr(parent, "config")) else {}
        neon_theme = cfg.get("glass_neon_theme", "veritas")
        if neon_theme == "cyberpunk":
            c_neon, c_accent, c_highlight = QColor(255, 0, 255), QColor(0, 255, 255), QColor(255, 255, 0)
        elif neon_theme == "matrix":
            c_neon, c_accent, c_highlight = QColor(57, 255, 20), QColor(0, 255, 150), QColor(150, 255, 0)
        elif neon_theme == "outrun":
            c_neon, c_accent, c_highlight = QColor(255, 0, 127), QColor(0, 230, 255), QColor(255, 150, 0)
        elif neon_theme == "toxic":
            c_neon, c_accent, c_highlight = QColor(204, 255, 0), QColor(148, 0, 211), QColor(255, 0, 127)
        elif neon_theme == "icefire":
            c_neon, c_accent, c_highlight = QColor(0, 191, 255), QColor(255, 69, 0), QColor(186, 85, 211)
        elif neon_theme == "bitcoin":
            c_neon, c_accent, c_highlight = QColor(247, 147, 26), QColor(255, 184, 77), QColor(255, 238, 204)
        else:
            c_neon, c_accent, c_highlight = QColor(0, 212, 255), QColor(139, 92, 246), QColor(245, 166, 35)

        for _ in range(15):
            edge = random.choice(["t", "r", "b", "l", "surface"])
            if edge == "t":
                sx = random.uniform(0, w)
                sy = random.uniform(-10, 10)
            elif edge == "r":
                sx = w + random.uniform(-10, 10)
                sy = random.uniform(0, h)
            elif edge == "b":
                sx = random.uniform(0, w)
                sy = h + random.uniform(-10, 10)
            elif edge == "l":
                sx = random.uniform(-10, 10)
                sy = random.uniform(0, h)
            else:
                sx = random.uniform(20, w - 20)
                sy = random.uniform(20, h - 20)
                
            size = random.uniform(1.8, 4.2)
            color = random.choice([c_neon, c_accent, c_highlight, QColor(255, 255, 255)])
            sparks_particles.append((sx, sy, size, color))
            
        return {
            "top_p": top_p,
            "right_p": right_p,
            "bottom_p": bottom_p,
            "left_p": left_p,
            "sparks_paths": sparks_paths,
            "jumping_arcs": jumping_arcs,
            "sparks_particles": sparks_particles
        }

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        parent = self.window()
        if hasattr(parent, "dropEvent"):
            parent.dropEvent(event)

    def get_buttons_rects(self) -> Dict[str, QRect]:
        parent = self.window()
        if not hasattr(parent, "config"):
            return {}
        scale = parent.config.get("widget_scale_factor", 1.0)
        cfg = parent.config.config
        tpl = cfg.get("widget_template", "glass_shadow")
        shape = cfg.get("widget_shape", "rounded_rect")
        w = self.width() / scale
        h = self.height() / scale
        
        rects = {}
        if tpl == "3d_glass_plate":
            if not cfg.get("hud_show_leds", True):
                return {}
            # Hit-areas 1:1 z malowanymi chipami (bez „puchatego” paddingu).
            return self._glass_plate_chip_hit_rects(w, h, cfg, parent)
        elif tpl in ["glass_shadow", "3d_cube"]:
            # Te szablony nie malują chipów LED płytki — bez ghost hitów.
            return {}
        elif tpl == "minimalist":
            rects["monitor"] = QRect(int(w - 75), 12, 18, 18)
            rects["settings"] = QRect(int(w - 50), 12, 18, 18)
            rects["close"] = QRect(int(w - 25), 12, 18, 18)
        elif shape == "circle":
            rects["monitor"] = QRect(int(w // 2 - 50), int(h - 50), 30, 16)
            rects["settings"] = QRect(int(w // 2 - 15), int(h - 50), 30, 16)
            rects["close"] = QRect(int(w // 2 + 20), int(h - 50), 30, 16)
        else:
            rects["close"] = QRect(int(w - 30), 10, 20, 20)
            rects["monitor"] = QRect(15, int(h - 42), 95, 20)
            rects["settings"] = QRect(120, int(h - 42), 95, 20)
        
        rects["spectrum_mode_toggle"] = QRect(198, 22, 34, 15)
        rects["audio_toggle"] = QRect(198, 22, 34, 15)
        return rects

    def _glass_plate_chip_hit_rects(self, w: float, h: float, cfg: dict, parent) -> Dict[str, QRect]:
        """Hit-recty headera płytki — 1:1 z paintEvent (pad 28/24 + inset display 18/22).

        Paint robi: scale → tilt → translate(28,24) → display_rect(18,22,…).
        Hit-test musi liczyć w tych samych współrzędnych logicznych (przed scale).
        """
        # Identycznie jak w _render_canvas dla 3d_glass_plate
        pad_l, pad_t = 28, 24
        display_left = pad_l + 18.0
        display_top = pad_t + 22.0
        try:
            title_text = _hud_t("hud.plate_title", "🔱 VERITAS L3")
        except Exception:
            title_text = "🔱 VERITAS L3"

        font_small = create_font("Consolas", 5.5, bold=True)
        metrics = QFontMetrics(font_small)
        title_w = metrics.horizontalAdvance(title_text)
        x_title_start = display_left + 6.0
        text_y = int(display_top + 6)
        chip_h = 16

        led_x1 = x_title_start + title_w + 10.0  # SYNC (nieklikalny)
        led_x2 = led_x1 + 30.0                   # ACT
        led_x3 = led_x2 + 28.0                   # WAVE/BARS/OFF
        led_x4 = led_x3 + 34.0                   # LCD / BG GFX / DUAL

        v_mode = cfg.get("glass_plate_visual_mode", "classic")
        if cfg.get("glass_plate_dual_companion", False):
            v_mode = "dual_3d"
        elif cfg.get("glass_plate_shader_bg_enabled", False):
            v_mode = "shader_bg"
        # Paint hover LCD/BG/DUAL is always 44px — offset MESH/TERM past that pill.
        v_width_offset = 46 if v_mode == "dual_3d" else (40 if v_mode == "shader_bg" else 46)

        # Spectrum hover pill: paint QRectF(led_x3-2, …, 32, 16)
        spec_rect = QRect(int(led_x3 - 2), text_y - 1, 32, chip_h)
        vis_rect = QRect(int(led_x4 - 2), text_y - 1, 44, chip_h)

        rects: Dict[str, QRect] = {
            "spectrum_mode_toggle": spec_rect,
            "audio_toggle": spec_rect,
            "plate_visual_mode_toggle": vis_rect,
        }

        if cfg.get("hud_show_mesh_telemetry", True):
            led_x5 = led_x4 + v_width_offset
            # Paint: mesh_lbl_w = 44 if peers else 28; hover = mesh_lbl_w + 8
            mesh_lbl_w = 28
            try:
                rt = getattr(parent, "_mesh_runtime", None)
                if rt is None:
                    rt = getattr(parent, "mesh_runtime", None)
                if rt and getattr(rt, "running", False):
                    snap = rt.snapshot()
                    p_cnt = len(snap.get("peers") or [])
                    if p_cnt > 0:
                        mesh_lbl_w = 44
            except Exception:
                pass
            mesh_hit_w = mesh_lbl_w + 8
            rects["mesh_toggle"] = QRect(int(led_x5 - 2), text_y - 1, mesh_hit_w, chip_h)
            # Paint: led_x6 = led_x5 + mesh_lbl_w + 10
            led_x6 = led_x5 + mesh_lbl_w + 10.0
        else:
            led_x6 = led_x4 + v_width_offset

        # TERM / WORK — paint hover 36×16
        rects["terminal_toggle"] = QRect(int(led_x6 - 2), text_y - 1, 36, chip_h)
        return rects

    def get_hovered_button(self, pos: QPoint) -> Optional[str]:
        if pos is None:
            return None
        parent = self.window()
        scale = parent.config.get("widget_scale_factor", 1.0) if (parent and hasattr(parent, "config")) else 1.0
        logical_pos = QPoint(int(pos.x() / scale), int(pos.y() / scale))
        rects = self.get_buttons_rects()
        # Najmniejszy zawierający rect wygrywa — chroni przed „puchatymi” strefami.
        best_name = None
        best_area = None
        for name, rect in rects.items():
            if name == "audio_toggle":
                continue  # alias spectrum_mode_toggle
            if rect.contains(logical_pos):
                area = max(1, rect.width() * rect.height())
                if best_area is None or area < best_area:
                    best_name = name
                    best_area = area
        return best_name

    def trigger_button_action(self, btn: str):
        parent = self.window()
        if not parent:
            return
        if btn == "monitor":
            parent.toggle_monitor()
        elif btn == "settings":
            parent.open_settings()
        elif btn == "close":
            parent.close()
        elif btn in ["spectrum_mode_toggle", "audio_toggle"]:
            modes = ["bars", "wave", "off"]
            current_mode = parent.config.get("spectrum_visual_mode", "bars")
            if not parent.config.get("audio_reactive_enabled", True):
                current_mode = "off"
            try:
                curr_idx = modes.index(current_mode)
            except ValueError:
                curr_idx = 0
            next_mode = modes[(curr_idx + 1) % len(modes)]
            parent.config.set("spectrum_visual_mode", next_mode)
            if next_mode == "off":
                parent.toggle_audio_reactivity(False)
            else:
                if not parent.config.get("audio_reactive_enabled", False):
                    parent.toggle_audio_reactivity(True)
            parent.config.save()
            
            # Sync Live Customizer dialog if open
            if hasattr(parent, "_live_customizer") and parent._live_customizer:
                try:
                    idx_m = parent._live_customizer.combo_spec_mode.findData(next_mode)
                    if idx_m >= 0:
                        parent._live_customizer.combo_spec_mode.blockSignals(True)
                        parent._live_customizer.combo_spec_mode.setCurrentIndex(idx_m)
                        parent._live_customizer.combo_spec_mode.blockSignals(False)
                    parent._live_customizer.cb_audio_active.blockSignals(True)
                    parent._live_customizer.cb_audio_active.setChecked(next_mode != "off")
                    parent._live_customizer.cb_audio_active.blockSignals(False)
                except Exception:
                    pass
            parent.adjust_window_size()
            self.update()
        elif btn == "plate_visual_mode_toggle":
            modes = ["classic", "shader_bg", "dual_3d"]
            curr = parent.config.get("glass_plate_visual_mode", "classic")
            if curr not in modes:
                curr = "classic"
            curr_idx = modes.index(curr)
            next_mode = modes[(curr_idx + 1) % len(modes)]
            parent.config.set("glass_plate_visual_mode", next_mode)
            if next_mode == "classic":
                parent.config.set("glass_plate_shader_bg_enabled", False)
                parent.config.set("glass_plate_dual_companion", False)
                if hasattr(parent, "toggle_floating_companion"):
                    parent.toggle_floating_companion(False)
                mode_desc = "Klasyczne Szkło LCD"
            elif next_mode == "shader_bg":
                parent.config.set("glass_plate_shader_bg_enabled", True)
                parent.config.set("glass_plate_dual_companion", False)
                if hasattr(parent, "toggle_floating_companion"):
                    parent.toggle_floating_companion(False)
                mode_desc = "Shader w tle Płytki"
            elif next_mode == "dual_3d":
                parent.config.set("glass_plate_shader_bg_enabled", False)
                parent.config.set("glass_plate_dual_companion", True)
                if hasattr(parent, "toggle_floating_companion"):
                    parent.toggle_floating_companion(True)
                mode_desc = "DUAL 3D (Płytka + Pływający Moduł 3D)"
            parent.config.save()
            logging.info(f"[3D Visualizer Mode] {mode_desc}")
            self.sync_shader_widget_geometry()
            self.update()
        elif btn in ["mesh_toggle", "mesh_monitor"]:
            if hasattr(parent, "open_mesh_dialog"):
                parent.open_mesh_dialog()
            self.update()
        elif btn == "terminal_toggle":
            if hasattr(parent, "toggle_glass_terminal"):
                is_open = bool(getattr(parent, "glass_terminal", None) and parent.glass_terminal.isVisible())
                parent.toggle_glass_terminal(not is_open)
            self.update()

    def _is_cube_center_zone(self, pos, scale: float = 1.0) -> bool:
        """Sprawdza, czy pozycja myszy jest w strefie neutralnej (środek widgetu).
        Strefa neutralna = wewnętrzne 35% promienia od środka.
        Kliknięcie w strefie neutralnej → przesunięcie widgetu.
        Kliknięcie na krawędzi → rotacja kostki."""
        parent = self.window()
        tpl = parent.config.get("widget_template", "glass_shadow") if parent and hasattr(parent, "config") else ""
        is_3d_tpl = tpl in ["3d_glass_plate", "3d_cube"]
        
        if tpl == "3d_glass_plate":
            cx = 28.0 + (self.width() / scale - 96.0) / 2.0
            cy = 24.0 + (self.height() / scale - 96.0) / 2.0
        elif is_3d_tpl:
            cx = 4.0 + (self.width() / scale - 24.0) / 2.0
            cy = 4.0 + (self.height() / scale - 28.0) / 2.0
        else:
            cx = self.width() / (2.0 * scale)
            cy = self.height() / (2.0 * scale)
            
        mx = pos.x() / scale
        my = pos.y() / scale
        # Promień strefy neutralnej: 35% mniejszego z wymiarów
        neutral_radius = min(cx, cy) * 0.35
        dist_sq = (mx - cx) ** 2 + (my - cy) ** 2
        return dist_sq <= neutral_radius ** 2

    def _get_hovered_copy_zone(self, pos: QPoint):
        """Zwraca (rect, label, full_value) dla klikalnej strefy kopiowania hasha/pieczęci na płytce 3D."""
        if pos is None or not getattr(self, "_hud_copy_zones", None):
            return None
        parent = self.window()
        if not parent or not hasattr(parent, "config"):
            return None
        if parent.config.get("widget_template", "glass_shadow") != "3d_glass_plate":
            return None
        scale = float(parent.config.get("widget_scale_factor", 1.0) or 1.0)
        pt = QPointF(pos.x() / scale, pos.y() / scale)
        for zone in self._hud_copy_zones:
            rect, label, full_val = zone
            if rect.contains(pt):
                return zone
        return None

    def _is_plate_bottom_resize_zone(self, pos, scale: float) -> bool:
        """Zwraca True, gdy kursor jest na dolnej krawędzi szklanej płytki 3D (uchwyt regulacji wysokości)."""
        parent = self.window()
        if not (parent and hasattr(parent, "config")):
            return False
        if parent.config.get("widget_template", "glass_shadow") != "3d_glass_plate":
            return False
        sc = max(0.25, float(scale or 1.0))
        w_log = self.width() / sc
        h_log = self.height() / sc
        plate_left = 28.0
        plate_right = w_log - 68.0
        plate_bottom = h_log - 72.0
        lx = float(pos.x()) / sc
        ly = float(pos.y()) / sc
        return (plate_left + 14.0 <= lx <= plate_right - 14.0) and (plate_bottom - 16.0 <= ly <= plate_bottom + 12.0)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            parent = self.window()
            scale = parent.config.get("widget_scale_factor", 1.0) if (parent and hasattr(parent, "config")) else 1.0

            # Dolny uchwyt regulacji proporcjonalnej wysokości dolnej części płytki 3D
            if self._is_plate_bottom_resize_zone(event.pos(), scale):
                self._resizing_lower_height = True
                self._resize_start_global_y = float(event.globalPos().y())
                self._resize_start_lower_pct = int(parent.config.get("glass_plate_lower_height_pct", 100) or 100)
                self.drag_active = False
                self.clicked_button = None
                self._pressed_copy_zone = None
                self._set_cursor_if_changed(Qt.SizeVerCursor)
                event.accept()
                return

            btn = self.get_hovered_button(event.pos())
            if btn is not None:
                self.clicked_button = btn
                self._pressed_copy_zone = None
                self.drag_active = False
                
                # Inicjalizacja fali kliknięcia (Ripple Effect)
                local_x = event.x() / scale
                local_y = event.y() / scale
                rects = self.get_buttons_rects()
                r = rects.get(btn)
                max_r = max(r.width(), r.height()) if r else 50.0
                self.button_ripples.append({
                    "btn": btn,
                    "x": local_x,
                    "y": local_y,
                    "radius": 1.0,
                    "max_radius": max_r * 1.3,
                    "alpha": 1.0
                })
                self.update()
                event.accept()
                return
            else:
                self.clicked_button = None
                self._pressed_copy_zone = self._get_hovered_copy_zone(event.pos())
                self._press_global_pos = event.globalPos()
                if parent and hasattr(parent, "config") and parent.config.get("widget_template", "glass_shadow") in ["3d_cube", "shader_cube"]:
                    if self._is_cube_center_zone(event.pos(), scale):
                        # Środek → przesuwanie widgetu (jak w innych szablonach)
                        self.dragging_cube = False
                        self.drag_active = True
                        self.drag_start_pos = event.globalPos() - self.window().frameGeometry().topLeft()
                    else:
                        # Krawędź → rotacja kostki 3D
                        self.dragging_cube = True
                        self.last_mouse_pos = event.pos()
                        self.vel_x = 0.0
                        self.vel_y = 0.0
                        self.drag_active = False
                    event.accept()
                    return
                
                self.drag_active = True
                self.drag_start_pos = event.globalPos() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            if getattr(self, "_resizing_lower_height", False):
                self._resizing_lower_height = False
                parent = self.window()
                if parent and hasattr(parent, "config"):
                    parent.config.save()
                self.update()
                event.accept()
                return
            if self.dragging_cube:
                self.dragging_cube = False
                event.accept()
                return
            if self.clicked_button is not None:
                btn = self.get_hovered_button(event.pos())
                # Akceptuj klik nawet przy lekkim dryfie kursora (tilt / DPI),
                # o ile release nadal jest w tym samym chipie LUB w jego sąsiedztwie.
                fire = btn == self.clicked_button
                if not fire and btn is None:
                    rects = self.get_buttons_rects()
                    r = rects.get(self.clicked_button)
                    if r is not None:
                        parent = self.window()
                        scale = parent.config.get("widget_scale_factor", 1.0) if (parent and hasattr(parent, "config")) else 1.0
                        logical = QPoint(int(event.pos().x() / scale), int(event.pos().y() / scale))
                        pad = r.adjusted(-6, -4, 6, 4)
                        fire = pad.contains(logical)
                if fire:
                    self.trigger_button_action(self.clicked_button)
                self.clicked_button = None
            elif self._pressed_copy_zone is not None:
                moved = 0
                if self._press_global_pos is not None:
                    delta = event.globalPos() - self._press_global_pos
                    moved = abs(delta.x()) + abs(delta.y())
                if moved <= 5:
                    _, label, full_val = self._pressed_copy_zone
                    try:
                        cb = QApplication.clipboard()
                        if cb is not None and full_val:
                            cb.setText(str(full_val))
                            self._hud_copy_toast_text = _hud_t("hud.hash_copied", "Skopiowano: {label}", label=label)
                            self._hud_copy_toast_until = time.time() + 1.6
                            self.update()
                    except Exception:
                        pass
                self._pressed_copy_zone = None
            self._press_global_pos = None
            self.drag_active = False
            event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            parent = self.window()
            if parent and hasattr(parent, "config") and parent.config.get("widget_template", "glass_shadow") in ["3d_cube", "shader_cube"]:
                scale = parent.config.get("widget_scale_factor", 1.0)
                if self._is_cube_center_zone(event.pos(), scale):
                    # Double-click w strefie środkowej → ustawienia
                    parent.open_settings()
                else:
                    # Double-click na krawędzi → reset rotacji
                    self.user_rot_x = 0.0
                    self.user_rot_y = 0.0
                    self.vel_x = 0.0
                    self.vel_y = 0.0
                    self.update()
                event.accept()
                return
            if self.get_hovered_button(event.pos()) is None:
                self.window().open_live_customizer()
                event.accept()

    def _spawn_mouse_ripples(self, logical_pos: QPointF, now: float = None) -> bool:
        """Dodaje równomiernie rozłożone, interpolowane kręgi wody dokładnie wzdłuż śladu kursora."""
        if now is None:
            now = time.perf_counter()
        if not hasattr(self, "ripple_trail"):
            self.ripple_trail = []

        step_px = 18.0
        max_ripples = 20
        max_interp = 6
        break_dt = 0.25
        max_jump_px = 180.0
        start_radius = 3.5
        max_radius = 46.0

        last_pos = getattr(self, "_last_ripple_pos", None)
        last_t = float(getattr(self, "_last_ripple_time", 0.0) or 0.0)
        px_now = float(logical_pos.x())
        py_now = float(logical_pos.y())

        if last_pos is None or (now - last_t) > break_dt:
            self.ripple_trail.append({
                "x": px_now,
                "y": py_now,
                "age": 1.0,
                "radius": start_radius,
                "start_radius": start_radius,
                "max_radius": max_radius,
            })
            self._last_ripple_pos = QPointF(px_now, py_now)
            self._last_ripple_time = now
            if len(self.ripple_trail) > max_ripples:
                del self.ripple_trail[:-max_ripples]
            return True

        dx = px_now - float(last_pos.x())
        dy = py_now - float(last_pos.y())
        dist = math.hypot(dx, dy)

        if dist > max_jump_px:
            self.ripple_trail.append({
                "x": px_now,
                "y": py_now,
                "age": 1.0,
                "radius": start_radius,
                "start_radius": start_radius,
                "max_radius": max_radius,
            })
            self._last_ripple_pos = QPointF(px_now, py_now)
            self._last_ripple_time = now
            if len(self.ripple_trail) > max_ripples:
                del self.ripple_trail[:-max_ripples]
            return True

        if dist < step_px:
            if not self.ripple_trail and dist >= 4.0:
                self.ripple_trail.append({
                    "x": px_now,
                    "y": py_now,
                    "age": 1.0,
                    "radius": start_radius,
                    "start_radius": start_radius,
                    "max_radius": max_radius,
                })
                self._last_ripple_pos = QPointF(px_now, py_now)
                self._last_ripple_time = now
                return True
            return False

        raw_steps = int(dist // step_px)
        steps = min(max_interp, max(1, raw_steps))
        ux = dx / dist
        uy = dy / dist
        spawn_x = float(last_pos.x())
        spawn_y = float(last_pos.y())

        for i in range(1, steps + 1):
            if raw_steps > max_interp:
                frac = i / float(steps)
                rx = float(last_pos.x()) + dx * frac
                ry = float(last_pos.y()) + dy * frac
            else:
                rx = float(last_pos.x()) + ux * (i * step_px)
                ry = float(last_pos.y()) + uy * (i * step_px)
            stagger = (steps - i) * 0.022
            age = max(0.2, 1.0 - stagger)
            progress = 1.0 - age
            ease_out = 1.0 - (1.0 - progress) ** 3
            radius = start_radius + (max_radius - start_radius) * ease_out
            self.ripple_trail.append({
                "x": rx,
                "y": ry,
                "age": age,
                "radius": radius,
                "start_radius": start_radius,
                "max_radius": max_radius,
            })
            spawn_x, spawn_y = rx, ry

        self._last_ripple_pos = QPointF(spawn_x, spawn_y)
        self._last_ripple_time = now
        if len(self.ripple_trail) > max_ripples:
            del self.ripple_trail[:-max_ripples]
        return True

    def _get_ripple_sprite(self, cr: int, cg: int, cb: int) -> QImage:
        """Zwraca zbuforowany sprite QImage (128x128) kręgu wodnego dla danego koloru RGB."""
        cache = getattr(self, "_ripple_sprite_cache", None)
        if cache is None:
            cache = {}
            self._ripple_sprite_cache = cache
        key = (cr, cg, cb)
        img = cache.get(key)
        if img is not None:
            return img

        hi_r = min(255, cr + 95)
        hi_g = min(255, cg + 95)
        hi_b = min(255, cb + 95)

        size = 128
        half = size * 0.5
        rad = 60.0
        center = QPointF(half, half)

        img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
        img.fill(0)
        sp = QPainter(img)
        try:
            sp.setRenderHint(QPainter.Antialiasing, True)
            grad = QRadialGradient(center, rad)
            grad.setColorAt(0.0, QColor(255, 255, 255, 12))
            grad.setColorAt(0.58, QColor(cr, cg, cb, 10))
            grad.setColorAt(0.84, QColor(cr, cg, cb, 98))
            grad.setColorAt(0.93, QColor(hi_r, hi_g, hi_b, 148))
            grad.setColorAt(1.0, QColor(cr, cg, cb, 0))
            sp.setPen(Qt.NoPen)
            sp.setBrush(QBrush(grad))
            sp.drawEllipse(center, rad, rad)

            sp.setPen(QPen(QColor(255, 255, 255, 115), 1.6))
            sp.setBrush(Qt.NoBrush)
            sp.drawEllipse(center, rad * 0.92, rad * 0.92)

            sp.setPen(QPen(QColor(cr, cg, cb, 72), 1.25))
            sp.drawEllipse(center, rad * 0.58, rad * 0.58)
        finally:
            if sp.isActive():
                sp.end()

        if len(cache) > 16:
            cache.clear()
        cache[key] = img
        return img

    def _draw_mouse_ripples(
        self,
        painter,
        clip_path,
        bounds_w: float,
        bounds_h: float,
        accent_color=None,
        pre_xform=None,
        plate_xform_inv=None,
        opacity_scale: float = 1.0,
        feather_edges: bool = True,
    ):
        """Renderuje precyzyjne, centrowane kręgi pod kursorem z miękkim zanikaniem i antyaliasingiem."""
        trail = getattr(self, "ripple_trail", None)
        if not trail or opacity_scale <= 0.0:
            return

        c = accent_color if accent_color is not None else QColor(0, 212, 255)
        sprite = self._get_ripple_sprite(c.red(), c.green(), c.blue())
        sprite_ratio = 64.0 / 60.0

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if clip_path is not None:
            painter.setClipPath(clip_path)
        base_opacity = painter.opacity()

        for rip in trail:
            age = max(0.0, min(1.0, float(rip.get("age", 0.0))))
            if age <= 0.0:
                continue
            radius = max(1.0, float(rip.get("radius", 4.0)))
            lx = float(rip["x"])
            ly = float(rip["y"])
            if plate_xform_inv is not None and pre_xform is not None:
                center = plate_xform_inv.map(pre_xform.map(QPointF(lx, ly)))
            else:
                center = QPointF(lx, ly)

            cx, cy = center.x(), center.y()
            if cx < -radius or cx > bounds_w + radius or cy < -radius or cy > bounds_h + radius:
                continue

            smooth_age = age * age * (3.0 - 2.0 * age)
            edge_fade = 1.0
            if feather_edges:
                dist_to_edge = min(cx, bounds_w - cx, cy, bounds_h - cy)
                if dist_to_edge < 14.0:
                    edge_fade = max(0.0, min(1.0, (dist_to_edge + 6.0) / 20.0))

            eff = smooth_age * edge_fade * opacity_scale
            if eff <= 0.005:
                continue

            half_draw = radius * sprite_ratio
            painter.setOpacity(base_opacity * eff)
            painter.drawImage(
                QRectF(cx - half_draw, cy - half_draw, half_draw * 2.0, half_draw * 2.0),
                sprite,
            )

        painter.restore()

    @staticmethod
    def _build_smooth_wave_path(pts: List[QPointF]) -> QPainterPath:
        path = QPainterPath()
        if not pts:
            return path
        path.moveTo(pts[0])
        for idx in range(len(pts) - 1):
            p0 = pts[idx]
            p1 = pts[idx + 1]
            mx = 0.5 * (p0.x() + p1.x())
            path.cubicTo(QPointF(mx, p0.y()), QPointF(mx, p1.y()), p1)
        return path

    @staticmethod
    def _make_symmetric_spectral_grad(
        x0: float,
        x1: float,
        c_edge: QColor,
        c_mid: QColor,
        c_core: QColor,
        alpha_edge: int,
        alpha_mid: int,
        alpha_core: int,
    ) -> QLinearGradient:
        grad = QLinearGradient(x0, 0.0, x1, 0.0)
        e_col = QColor(c_edge.red(), c_edge.green(), c_edge.blue(), max(0, min(255, alpha_edge)))
        m_col = QColor(c_mid.red(), c_mid.green(), c_mid.blue(), max(0, min(255, alpha_mid)))
        c_col = QColor(c_core.red(), c_core.green(), c_core.blue(), max(0, min(255, alpha_core)))
        grad.setColorAt(0.00, e_col)
        grad.setColorAt(0.24, m_col)
        grad.setColorAt(0.50, c_col)
        grad.setColorAt(0.76, m_col)
        grad.setColorAt(1.00, e_col)
        return grad

    def _paint_symmetrical_3d_oscilloscope(
        self,
        painter: QPainter,
        wave_start_x: float,
        wave_end_x: float,
        slot_top: float,
        slot_bottom: float,
        pts_rel: List[QPointF],
        c_neon: QColor,
        c_accent: QColor,
        c_highlight: QColor,
        neon_theme: str,
        spec_col: str = "cyan_green",
    ) -> None:
        """Renderuje ascetyczny, ściśle symetryczny oscyloskop 3D ze wstęgami, kalejdoskopem i iskrami."""
        wave_w = float(wave_end_x - wave_start_x)
        slot_h = max(16.0, float(slot_bottom - slot_top))
        if wave_w <= 12.0 or len(pts_rel) < 3:
            return

        cx = wave_start_x + wave_w * 0.5
        cy = slot_top + slot_h * 0.5
        amp_limit = max(9.0, min(110.0, (slot_h - 8.0) * 0.44))

        ribbon = compute_symmetrical_wave_ribbon(
            pts_rel,
            wave_w,
            WAVE_HALF_AMP_PX * 2.0,
            self.anim_frame,
            amp_limit=amp_limit,
        )
        xs = ribbon["xs"]
        primary = ribbon["primary"]
        mirror = ribbon["mirror"]
        back_u = ribbon["back_upper"]
        back_l = ribbon["back_lower"]
        energy = float(ribbon["energy"])
        n = len(xs)
        if n < 3:
            return

        # ── Harmonijna paleta kolorystyczna z powolnym, szlachetnym oddechem barwy ──
        phase_col = 0.5 + 0.5 * math.sin(self.anim_frame * 0.014)
        if spec_col == "fire":
            col_edge = QColor(215, 72, 92)
            col_mid = QColor(245, 158, 35)
            col_core = QColor(255, 240, 195)
        elif spec_col == "purple":
            col_edge = QColor(139, 92, 246)
            col_mid = QColor(232, 121, 249)
            col_core = QColor(245, 240, 255)
        elif spec_col == "gold":
            col_edge = QColor(180, 110, 35)
            col_mid = QColor(245, 185, 55)
            col_core = QColor(255, 248, 220)
        elif spec_col == "matrix":
            col_edge = QColor(16, 185, 129)
            col_mid = QColor(57, 255, 110)
            col_core = QColor(225, 255, 235)
        elif neon_theme == "veritas":
            # Ascetyczny kryształ Veritas: elektryczny fiolet ↔ cyjan ↔ ciepłe złoto/perła
            col_edge = QColor(
                int(139 + 45 * phase_col),
                int(92 - 20 * phase_col),
                int(246 - 30 * phase_col),
            )
            col_mid = QColor(
                int(0 + 40 * (1.0 - phase_col)),
                int(212 + 28 * phase_col),
                255,
            )
            col_core = QColor(
                255,
                int(216 + 26 * phase_col),
                int(165 + 70 * (1.0 - phase_col)),
            )
        else:
            col_edge = QColor(c_accent.red(), c_accent.green(), c_accent.blue())
            col_mid = QColor(c_neon.red(), c_neon.green(), c_neon.blue())
            col_core = QColor(
                min(255, int(c_highlight.red() * 0.72 + 72)),
                min(255, int(c_highlight.green() * 0.72 + 72)),
                min(255, int(c_highlight.blue() * 0.72 + 72)),
            )

        # Subtelna paralaksa 3D sprzężona z tiltem płytki
        tilt_x = float(getattr(self, "tilt_x", 0.0) or 0.0)
        tilt_y = float(getattr(self, "tilt_y", 0.0) or 0.0)
        par_back_x = -tilt_x * 2.6
        par_back_y = -tilt_y * 1.8
        par_mid_x = tilt_x * 1.1
        par_mid_y = tilt_y * 0.8

        # Punkty wstęg (główna, lustro, głębia 3D z foreshorteningiem)
        primary_pts = [QPointF(wave_start_x + xs[i], cy - primary[i]) for i in range(n)]
        mirror_pts = [QPointF(wave_start_x + xs[i], cy - mirror[i]) for i in range(n)]
        back_scale_x = 0.92
        back_u_pts = [
            QPointF(cx + (xs[i] - wave_w * 0.5) * back_scale_x + par_back_x, cy - back_u[i] + par_back_y)
            for i in range(n)
        ]
        back_l_pts = [
            QPointF(cx + (xs[i] - wave_w * 0.5) * back_scale_x + par_back_x, cy - back_l[i] + par_back_y)
            for i in range(n)
        ]

        # Historia luminoforu (3 czyste klatki dla jedwabistego śladu)
        if not hasattr(self, "_wave_history") or not isinstance(self._wave_history, list):
            self._wave_history = []
        self._wave_history.append(primary_pts)
        if len(self._wave_history) > 4:
            self._wave_history.pop(0)

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setClipRect(QRectF(wave_start_x - 3.0, slot_top - 1.0, wave_w + 6.0, slot_h + 2.0))

        # ── 1. Ascetyczna siatka precyzyjna (wygaszona ku krawędziom, 100% symetryczna) ──
        axis_grad = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_mid, col_core, 0, 42, 72
        )
        painter.setPen(QPen(QBrush(axis_grad), 0.7))
        painter.drawLine(QPointF(wave_start_x, cy), QPointF(wave_end_x, cy))

        lim_grad = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_mid, col_mid, 0, 18, 26
        )
        painter.setPen(QPen(QBrush(lim_grad), 0.55, Qt.DotLine))
        painter.drawLine(QPointF(wave_start_x, cy - amp_limit), QPointF(wave_end_x, cy - amp_limit))
        painter.drawLine(QPointF(wave_start_x, cy + amp_limit), QPointF(wave_end_x, cy + amp_limit))

        tick_pen = QPen(QColor(col_mid.red(), col_mid.green(), col_mid.blue(), 42), 0.65)
        painter.setPen(tick_pen)
        for frac in (0.125, 0.25, 0.375):
            dx_t = wave_w * frac
            painter.drawLine(QPointF(cx - dx_t, cy - 2.2), QPointF(cx - dx_t, cy + 2.2))
            painter.drawLine(QPointF(cx + dx_t, cy - 2.2), QPointF(cx + dx_t, cy + 2.2))

        # ── 2. Warstwa głębi 3D (-Z): tylna wstęga z perspektywicznym zwężeniem ──
        back_u_path = self._build_smooth_wave_path(back_u_pts)
        back_l_path = self._build_smooth_wave_path(back_l_pts)
        back_ribbon = QPainterPath(back_u_path)
        for pt in reversed(back_l_pts):
            back_ribbon.lineTo(pt)
        back_ribbon.closeSubpath()

        back_fill = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_edge, col_mid, 0, 16, 26
        )
        painter.setPen(Qt.NoPen)
        painter.fillPath(back_ribbon, QBrush(back_fill))

        back_stroke = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_edge, col_mid, 12, 58, 92
        )
        painter.setPen(QPen(QBrush(back_stroke), 0.9))
        painter.drawPath(back_u_path)
        painter.drawPath(back_l_path)

        # ── 3. Środkowa bryła wstęgi 3D + symetryczne żebra perspektywiczne (lattice) ──
        primary_path = self._build_smooth_wave_path(primary_pts)
        mirror_path = self._build_smooth_wave_path(mirror_pts)

        ribbon_poly = QPainterPath(primary_path)
        for pt in reversed(mirror_pts):
            ribbon_poly.lineTo(pt)
        ribbon_poly.closeSubpath()

        ribbon_fill = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_mid, col_core, 4, 30, int(44 + 26 * energy)
        )
        painter.fillPath(ribbon_poly, QBrush(ribbon_fill))

        # 11 symetrycznych żeber 3D łączących górną i lustrzaną krawędź wstęgi
        mid_idx = n // 2
        rib_offsets = [0, 5, 10, 15, 20, 25]
        for step_k, off in enumerate(rib_offsets):
            fade_r = max(0.18, 1.0 - step_k * 0.16)
            alpha_r = int((34 + 38 * energy) * fade_r)
            col_r = col_core if step_k == 0 else (col_mid if step_k <= 2 else col_edge)
            painter.setPen(QPen(QColor(col_r.red(), col_r.green(), col_r.blue(), alpha_r), 0.65))
            idxs = [mid_idx] if off == 0 else [mid_idx - off, mid_idx + off]
            for ri in idxs:
                if 1 <= ri < n - 1:
                    p_top = primary_pts[ri]
                    p_bot = mirror_pts[ri]
                    painter.drawLine(p_top, p_bot)
                    # Mikrowęzły na krawędzi wstęgi
                    node_a = int(min(220, alpha_r * 1.7))
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(QColor(col_r.red(), col_r.green(), col_r.blue(), node_a)))
                    painter.drawEllipse(p_top, 0.85, 0.85)
                    painter.drawEllipse(p_bot, 0.85, 0.85)
                    painter.setPen(QPen(QColor(col_r.red(), col_r.green(), col_r.blue(), alpha_r), 0.65))

        # ── 4. Ascetyczny Kalejdoskop Centralny (6-krotny pryzmat w osi symetrii) ──
        kx = cx + par_mid_x
        ky = cy + par_mid_y
        k_rad = max(8.0, min(amp_limit * 0.84, 8.5 + amp_limit * 0.42 + 6.5 * energy))
        k_ang_a = self.anim_frame * 0.014
        k_ang_b = -self.anim_frame * 0.010 + math.pi / 6.0

        # Subtelna aureola optyczna pryzmatu
        kal_halo = QRadialGradient(QPointF(kx, ky), k_rad * 1.45)
        kal_halo.setColorAt(0.0, QColor(col_core.red(), col_core.green(), col_core.blue(), int(42 + 44 * energy)))
        kal_halo.setColorAt(0.55, QColor(col_mid.red(), col_mid.green(), col_mid.blue(), int(18 + 22 * energy)))
        kal_halo.setColorAt(1.0, QColor(col_edge.red(), col_edge.green(), col_edge.blue(), 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(kal_halo))
        painter.drawEllipse(QPointF(kx, ky), k_rad * 1.45, k_rad * 1.12)

        # Delikatny okrąg optyczny (ascetyczna ramka kalejdoskopu)
        painter.setPen(QPen(QColor(col_mid.red(), col_mid.green(), col_mid.blue(), int(32 + 34 * energy)), 0.6))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(kx, ky), k_rad * 1.14, k_rad * 0.88)

        # Promienie symetrii 6-krotnej
        ray_a = int(34 + 44 * energy)
        painter.setPen(QPen(QColor(col_mid.red(), col_mid.green(), col_mid.blue(), ray_a), 0.6))
        for s_i in range(6):
            ang = k_ang_a + s_i * (math.pi / 3.0)
            rx = math.cos(ang) * k_rad * 1.14
            ry = math.sin(ang) * k_rad * 0.88
            painter.drawLine(QPointF(kx - rx, ky - ry), QPointF(kx + rx, ky + ry))

        # Dwa przeciwbieżne ascetyczne sześciokąty krystaliczne + wpisana gwiazda 6-ramienna (pryzmat 3D)
        for poly_ang, poly_scale, poly_col, poly_alpha in (
            (k_ang_a, 1.0, col_mid, int(76 + 56 * energy)),
            (k_ang_b, 0.68, col_core, int(88 + 68 * energy)),
        ):
            hex_poly = QPolygonF()
            for v_i in range(6):
                a_v = poly_ang + v_i * (math.pi / 3.0)
                hex_poly.append(QPointF(
                    kx + math.cos(a_v) * k_rad * poly_scale * 1.12,
                    ky + math.sin(a_v) * k_rad * poly_scale * 0.86,
                ))
            painter.setPen(QPen(QColor(poly_col.red(), poly_col.green(), poly_col.blue(), poly_alpha), 0.8))
            painter.setBrush(Qt.NoBrush)
            painter.drawPolygon(hex_poly)

        # Dwa przeciwstawne trójkąty (gwiazda pryzmatyczna wewnątrz kalejdoskopu)
        star_alpha = int(48 + 44 * energy)
        painter.setPen(QPen(QColor(col_edge.red(), col_edge.green(), col_edge.blue(), star_alpha), 0.65))
        for tri_off in (0, 1):
            tri = QPolygonF()
            for v_i in range(3):
                a_v = k_ang_a + (v_i * 2 + tri_off) * (math.pi / 3.0)
                tri.append(QPointF(
                    kx + math.cos(a_v) * k_rad * 0.96 * 1.12,
                    ky + math.sin(a_v) * k_rad * 0.96 * 0.86,
                ))
            painter.drawPolygon(tri)

        # Kryształowy punkt ogniskowy w samym środku kalejdoskopu
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(col_core.red(), col_core.green(), col_core.blue(), int(85 + 75 * energy))))
        painter.drawEllipse(QPointF(kx, ky), 3.0 + energy * 1.4, 3.0 + energy * 1.4)
        painter.setBrush(QBrush(QColor(255, 255, 255, 245)))
        painter.drawEllipse(QPointF(kx, ky), 1.2, 1.2)

        # ── 5. Subtelny ślad luminoforu (3 klatki wstecz) ──
        hist_len = len(self._wave_history)
        hist_alphas = (12, 22, 34)
        for h_idx in range(hist_len - 1):
            h_pts = self._wave_history[h_idx]
            if len(h_pts) > 2:
                h_path = self._build_smooth_wave_path(h_pts)
                a_h = hist_alphas[min(h_idx, len(hist_alphas) - 1)]
                painter.setPen(QPen(QColor(col_mid.red(), col_mid.green(), col_mid.blue(), a_h), 1.0))
                painter.setBrush(Qt.NoBrush)
                painter.drawPath(h_path)

        # ── 6. Główne wstęgi czołowe (+Z) ze spektralnym gradientem i świetlistym rdzeniem ──
        # Lustrzany bliźniak (kontrastowy ton: fiolet/magenta ↔ cyjan ↔ złoto dla wyraźnego splotu 3D)
        mir_accent = QColor(
            min(255, int(col_edge.red() * 0.72 + 78)),
            min(255, int(col_edge.green() * 0.48 + 26)),
            min(255, int(col_edge.blue() * 0.86 + 34)),
        )
        mir_glow = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, mir_accent, col_core, 18, 56, 78
        )
        mir_main = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, mir_accent, col_core, 64, 178, 215
        )
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QBrush(mir_glow), 3.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(mirror_path)
        painter.setPen(QPen(QBrush(mir_main), 1.35, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(mirror_path)
        painter.setPen(QPen(QColor(255, 255, 255, 160), 0.55, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(mirror_path)

        # Wstęga główna (hero)
        hero_glow = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_mid, col_core, 18, 52, 86
        )
        hero_main = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_edge, col_mid, col_core, 92, 224, 252
        )
        hero_core = self._make_symmetric_spectral_grad(
            wave_start_x, wave_end_x, col_mid, QColor(255, 255, 255), QColor(255, 255, 255), 125, 230, 255
        )
        painter.setPen(QPen(QBrush(hero_glow), 4.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(primary_path)
        painter.setPen(QPen(QBrush(hero_main), 1.85, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(primary_path)
        painter.setPen(QPen(QBrush(hero_core), 0.80, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(primary_path)

        # ── 7. Symetryczne pary i czwórki mikro-iskier krystalicznych (L↔P / lustro) ──
        cooldown = float(getattr(self, "_wave_spark_cooldown", 0.0) or 0.0)
        if cooldown <= 0.0 and len(self._wave_sparks) < 14:
            # Szybsze iskrzenie przy dźwięku, spokojny ascetyczny rytm w spoczynku
            spawn_interval = max(0.055, 0.16 - 0.10 * energy)
            self._wave_spark_cooldown = spawn_interval
            # Wybierz symetryczny punkt w prawej połówce fali (0.06..0.44 szerokości od środka)
            span_idx = random.randint(max(1, n // 2 + 2), max(n // 2 + 3, int(n * 0.90)))
            span_idx = min(n - 2, span_idx)
            s_dx = abs(xs[span_idx] - wave_w * 0.5)
            s_dy = -primary[span_idx] if (random.random() < 0.60) else -mirror[span_idx]
            use_core = (s_dx < wave_w * 0.24)
            use_quad = (random.random() < 0.45)
            self._wave_sparks.append({
                "dx": s_dx,
                "dy": s_dy,
                "vx": random.uniform(3.5, 10.5),
                "vy": (-1.0 if s_dy <= 0 else 1.0) * random.uniform(3.2, 8.5),
                "age": 1.0,
                "decay": random.uniform(0.75, 1.25),
                "size": random.uniform(1.05, 1.75),
                "core": use_core,
                "quad": use_quad,
            })

        for sp in getattr(self, "_wave_sparks", ()):
            a = max(0.0, min(1.0, float(sp["age"])))
            sa = a * a * (3.0 - 2.0 * a)
            if sa <= 0.02:
                continue
            scol = col_core if sp.get("core") else (mir_accent if sp.get("quad") else col_mid)
            sz = float(sp.get("size", 1.15))
            dx_s = float(sp["dx"])
            dy_s = float(sp["dy"])
            y_targets = (cy + dy_s, cy - dy_s) if sp.get("quad") else (cy + dy_s,)
            # Rysuj dokładną symetrię lustrzaną L↔P (oraz góra↔dół dla czwórek krystalicznych)
            for sy in y_targets:
                for sx in (cx - dx_s, cx + dx_s):
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(QColor(scol.red(), scol.green(), scol.blue(), int(125 * sa))))
                    painter.drawEllipse(QPointF(sx, sy), sz * 2.5, sz * 2.5)
                    painter.setBrush(QBrush(QColor(255, 255, 255, int(252 * sa))))
                    painter.drawEllipse(QPointF(sx, sy), sz * 0.82, sz * 0.82)
                    if sa > 0.24:
                        glint_r = sz * 3.4 * sa
                        painter.setPen(QPen(QColor(255, 255, 255, int(215 * sa)), 0.65))
                        painter.drawLine(QPointF(sx - glint_r, sy), QPointF(sx + glint_r, sy))
                        painter.drawLine(QPointF(sx, sy - glint_r), QPointF(sx, sy + glint_r))

        # ── 8. Symetryczne kotwice diamentowe na lewym i prawym końcu osi ──
        for ax in (wave_start_x + 2.2, wave_end_x - 2.2):
            diam = QPolygonF([
                QPointF(ax, cy - 2.4),
                QPointF(ax + 2.4, cy),
                QPointF(ax, cy + 2.4),
                QPointF(ax - 2.4, cy),
            ])
            painter.setPen(QPen(QColor(col_mid.red(), col_mid.green(), col_mid.blue(), 195), 0.75))
            painter.setBrush(QBrush(QColor(col_core.red(), col_core.green(), col_core.blue(), 220)))
            painter.drawPolygon(diam)

        painter.restore()

    def _get_mist_plume_sprite(self, r: int, g: int, b: int, variant: int = 0) -> QImage:
        """Pre-renderuje i cachuje miękki, wielopłatowy sprite mgiełki wolumetrycznej (zero alokacji w pętli 60 FPS)."""
        cache = getattr(self, "_mist_sprite_cache", None)
        if cache is None:
            cache = {}
            self._mist_sprite_cache = cache
        key = (int(r), int(g), int(b), int(variant))
        cached = cache.get(key)
        if cached is not None:
            return cached

        sz = 128
        img = QImage(sz, sz, QImage.Format_ARGB32_Premultiplied)
        img.fill(0)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)

        # Wielopłatowa chmura fBM-like: kilka asymetrycznych miękkich płatów daje organiczną mgłę bez twardych brzegów
        if variant == 0:
            lobes = (
                (0.50, 0.52, 0.46, 0.44, 0.56),
                (0.32, 0.56, 0.34, 0.30, 0.40),
                (0.69, 0.50, 0.33, 0.28, 0.38),
                (0.46, 0.36, 0.31, 0.29, 0.36),
                (0.57, 0.65, 0.32, 0.25, 0.30),
            )
        else:
            lobes = (
                (0.50, 0.54, 0.38, 0.46, 0.54),
                (0.42, 0.34, 0.29, 0.33, 0.42),
                (0.60, 0.44, 0.28, 0.34, 0.38),
                (0.46, 0.70, 0.34, 0.26, 0.34),
                (0.54, 0.25, 0.22, 0.24, 0.26),
            )

        for lx, ly, rx, ry, w_alpha in lobes:
            cx_l, cy_l = lx * sz, ly * sz
            rad = max(rx, ry) * sz
            grad = QRadialGradient(cx_l, cy_l, rad)
            a0 = int(round(92 * w_alpha))
            a1 = int(round(56 * w_alpha))
            a2 = int(round(22 * w_alpha))
            grad.setColorAt(0.00, QColor(min(255, r + 42), min(255, g + 42), min(255, b + 42), a0))
            grad.setColorAt(0.38, QColor(r, g, b, a1))
            grad.setColorAt(0.72, QColor(r, g, b, a2))
            grad.setColorAt(1.00, QColor(r, g, b, 0))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QRectF(cx_l - rx * sz, cy_l - ry * sz, rx * sz * 2.0, ry * sz * 2.0))
        p.end()

        if len(cache) >= 24:
            cache.clear()
        cache[key] = img
        return img

    def _paint_hud_atmospheric_mist(
        self,
        painter: QPainter,
        display_rect: QRectF,
        display_path: QPainterPath,
        c_neon: QColor,
        c_accent: QColor,
        c_highlight: QColor,
        hud_intensity: float,
        audio_energy: float = 0.0,
    ) -> None:
        """Renderuje unoszącą się mgiełkę wolumetryczną, kaustyki szkła i zawieszone drobiny świetlne wewnątrz 3D HUD."""
        dw = float(display_rect.width())
        dh = float(display_rect.height())
        if dw < 40.0 or dh < 40.0:
            return

        t = float(self.anim_frame) * 0.0165
        tx = float(getattr(self, "tilt_x", 0.0) or 0.0)
        ty = float(getattr(self, "tilt_y", 0.0) or 0.0)
        energy = max(0.0, min(1.0, float(audio_energy)))
        base_op = max(0.35, min(1.0, float(hud_intensity)))

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.setClipPath(display_path)
        painter.setOpacity(base_op)

        # ── 1. Podświetlone łoże kriogenicznej mgły u podstawy komory HUD ──
        mist_bed_h = min(dh * 0.56, max(78.0, dh * 0.44))
        bed_breath = 0.88 + 0.12 * math.sin(t * 0.9) + 0.18 * energy
        bed_grad = QLinearGradient(0.0, display_rect.bottom(), 0.0, display_rect.bottom() - mist_bed_h)
        bed_grad.setColorAt(0.00, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), int(min(92, 46 * bed_breath))))
        bed_grad.setColorAt(0.32, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), int(min(64, 28 * bed_breath))))
        bed_grad.setColorAt(0.70, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), int(min(30, 11 * bed_breath))))
        bed_grad.setColorAt(1.00, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 0))
        painter.setPen(Qt.NoPen)
        painter.fillRect(
            QRectF(display_rect.left(), display_rect.bottom() - mist_bed_h, dw, mist_bed_h),
            QBrush(bed_grad),
        )

        # ── 2. 7 wolumetrycznych pióropuszy unoszącej się mgiełki (2 plany głębi + paralaksa 3D) ──
        sp_neon_0 = self._get_mist_plume_sprite(c_neon.red(), c_neon.green(), c_neon.blue(), 0)
        sp_neon_1 = self._get_mist_plume_sprite(c_neon.red(), c_neon.green(), c_neon.blue(), 1)
        sp_acc_0 = self._get_mist_plume_sprite(c_accent.red(), c_accent.green(), c_accent.blue(), 0)
        sp_acc_1 = self._get_mist_plume_sprite(c_accent.red(), c_accent.green(), c_accent.blue(), 1)
        sp_hi_1 = self._get_mist_plume_sprite(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 1)

        # (base_x_frac, rise_speed, phase, w_frac, h_frac, depth, sprite, base_alpha)
        plumes = (
            (0.18, 0.052, 0.4,  0.64, 0.42, 0.35, sp_neon_0, 0.56),
            (0.82, 0.046, 2.1,  0.62, 0.40, 0.35, sp_acc_0,  0.50),
            (0.50, 0.038, 3.8,  0.76, 0.46, 0.30, sp_neon_0, 0.46),
            (0.32, 0.068, 1.3,  0.48, 0.48, 0.72, sp_neon_1, 0.54),
            (0.68, 0.062, 4.9,  0.46, 0.48, 0.72, sp_acc_1,  0.48),
            (0.50, 0.075, 2.7,  0.42, 0.44, 0.88, sp_hi_1,   0.36),
            (0.24, 0.082, 5.5,  0.38, 0.36, 0.85, sp_neon_1, 0.44),
        )
        for bx_f, spd, phi, wf, hf, depth, spr, a_base in plumes:
            # Płynny cykl wznoszenia 0.0 (dół) -> 1.0 (góra), z gładkim fade-in i fade-out bez przeskoków
            u = (t * spd + phi * 0.15915) % 1.0
            fade_in = min(1.0, u / 0.22)
            fade_out = min(1.0, (1.0 - u) / 0.34)
            env = (fade_in * fade_in * (3.0 - 2.0 * fade_in)) * (fade_out * fade_out * (3.0 - 2.0 * fade_out))
            # Bogatsza w dolnej komorze, ulotna i delikatna za górnym tekstem HUD
            zone_weight = 1.0 - 0.54 * (u ** 1.15)
            alpha_eff = base_op * a_base * env * zone_weight * (1.0 + 0.28 * energy)
            if alpha_eff <= 0.015:
                continue

            pw = max(92.0, dw * wf) * (0.90 + 0.18 * u)
            ph = max(72.0, min(210.0, dh * hf)) * (0.88 + 0.22 * u)
            sway_x = (
                math.sin(t * (0.55 + 0.25 * depth) + phi) * (dw * 0.085)
                + math.cos(t * 0.31 + phi * 1.7) * (dw * 0.04)
            )
            px = display_rect.left() + dw * bx_f + sway_x + ty * (2.4 * depth)
            py = display_rect.bottom() + ph * 0.22 - u * (dh + ph * 0.46) - tx * (2.0 * depth)

            painter.setOpacity(min(0.88, alpha_eff))
            painter.drawImage(QRectF(px - pw * 0.5, py - ph * 0.5, pw, ph), spr)

        # ── 2.5 Jedwabiste, wijące się smugi unoszącej się mgiełki (realne pasma pary w szkle) ──
        painter.setOpacity(base_op)
        painter.setBrush(Qt.NoBrush)
        for idx_v, (vx_frac, v_spd, v_phi, v_col, v_amp, v_h_frac) in enumerate((
            (0.26, 0.42, 0.3, c_neon,      18.0, 0.58),
            (0.52, 0.35, 2.2, c_highlight, 14.0, 0.50),
            (0.75, 0.46, 4.4, c_accent,    17.0, 0.56),
        )):
            v_h = max(68.0, dh * v_h_frac)
            base_x = display_rect.left() + dw * vx_frac + ty * (2.2 + idx_v * 0.5)
            bot_y = display_rect.bottom() + 4.0
            top_y = bot_y - v_h
            # 5 węzłów konwekcyjnych płynących ku górze z narastającą amplitudą rozwiewania
            v_pts = []
            for s in range(6):
                sf = s / 5.0  # 0 = dół, 1 = góra
                wy = bot_y - sf * v_h
                wave_arg = sf * 4.4 - t * v_spd * 3.1 + v_phi
                wx = (
                    base_x
                    + math.sin(wave_arg) * (v_amp * (0.35 + 0.85 * sf))
                    + math.cos(wave_arg * 0.55 + 1.1) * (v_amp * 0.32 * sf)
                )
                v_pts.append(QPointF(wx, wy))
            v_path = QPainterPath(v_pts[0])
            for s in range(len(v_pts) - 1):
                p0, p1 = v_pts[s], v_pts[s + 1]
                my_c = 0.5 * (p0.y() + p1.y())
                v_path.cubicTo(QPointF(p0.x(), my_c), QPointF(p1.x(), my_c), p1)

            e_boost = 1.0 + 0.35 * energy
            v_grad = QLinearGradient(0.0, bot_y, 0.0, top_y)
            v_grad.setColorAt(0.00, QColor(v_col.red(), v_col.green(), v_col.blue(), 0))
            v_grad.setColorAt(0.18, QColor(v_col.red(), v_col.green(), v_col.blue(), int(min(80, 34 * e_boost))))
            v_grad.setColorAt(0.55, QColor(min(255, v_col.red() + 45), min(255, v_col.green() + 45), min(255, v_col.blue() + 45), int(min(68, 26 * e_boost))))
            v_grad.setColorAt(0.84, QColor(v_col.red(), v_col.green(), v_col.blue(), int(min(36, 12 * e_boost))))
            v_grad.setColorAt(1.00, QColor(v_col.red(), v_col.green(), v_col.blue(), 0))
            # 3 miękkie koncentryczne przejścia (szeroki obłok -> półmgła -> jedwabna nitka)
            painter.setPen(QPen(QBrush(v_grad), 22.0, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(v_path)
            painter.setPen(QPen(QBrush(v_grad), 9.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(v_path)
            painter.setPen(QPen(QBrush(v_grad), 2.4, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(v_path)

        # ── 3. Wewnętrzne kaustyki optyczne szkła (delikatne załamania światła reagujące na nachylenie 3D) ──
        painter.setOpacity(base_op)
        caustic_shift_x = ty * 2.6 + math.sin(t * 0.52) * 14.0
        caustic_shift_y = -tx * 2.2 + math.cos(t * 0.41) * 9.0
        for idx_c in range(2):
            c_path = QPainterPath()
            if idx_c == 0:
                y0 = display_rect.top() + dh * 0.16 + caustic_shift_y
                c_path.moveTo(display_rect.left() - 6.0, y0 + 26.0)
                c_path.cubicTo(
                    display_rect.left() + dw * 0.28 + caustic_shift_x, y0 - 18.0,
                    display_rect.left() + dw * 0.62 - caustic_shift_x * 0.6, y0 + 38.0,
                    display_rect.right() + 6.0, y0 + 6.0,
                )
                c_col = c_neon
                ca_mid = 34
            else:
                y1 = display_rect.bottom() - dh * 0.24 - caustic_shift_y * 0.8
                c_path.moveTo(display_rect.left() - 6.0, y1 - 12.0)
                c_path.cubicTo(
                    display_rect.left() + dw * 0.34 - caustic_shift_x * 0.7, y1 + 26.0,
                    display_rect.left() + dw * 0.70 + caustic_shift_x, y1 - 24.0,
                    display_rect.right() + 6.0, y1 + 10.0,
                )
                c_col = c_accent
                ca_mid = 30
            c_grad = QLinearGradient(display_rect.left(), 0.0, display_rect.right(), 0.0)
            c_grad.setColorAt(0.00, QColor(c_col.red(), c_col.green(), c_col.blue(), 0))
            c_grad.setColorAt(0.28, QColor(c_col.red(), c_col.green(), c_col.blue(), ca_mid))
            c_grad.setColorAt(0.55, QColor(255, 255, 255, int(ca_mid * 0.78)))
            c_grad.setColorAt(0.82, QColor(c_col.red(), c_col.green(), c_col.blue(), int(ca_mid * 0.85)))
            c_grad.setColorAt(1.00, QColor(c_col.red(), c_col.green(), c_col.blue(), 0))
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QBrush(c_grad), 3.6, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(c_path)
            painter.setPen(QPen(QBrush(c_grad), 0.9, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(c_path)

        # ── 4. 18 zawieszonych świetlnych mikro-drobin unoszących się z mgiełką (złoty podział + paralaksa) ──
        phi_gold = 0.61803398875
        for i in range(18):
            frac_x = ((i * phi_gold) + 0.09) % 1.0
            spd_m = 0.045 + (i % 5) * 0.014
            u_m = (t * spd_m + i * 0.173) % 1.0
            depth_m = 0.35 + 0.65 * ((i * 7) % 11) / 10.0
            fade_m = min(1.0, u_m / 0.14) * min(1.0, (1.0 - u_m) / 0.22)
            twinkle = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * (2.2 + (i % 4) * 0.7) + i * 1.9))
            # Silniejsze i bogatsze w dolnej komorze, subtelniejsze przy tekście
            vis = fade_m * twinkle * (1.0 - 0.38 * u_m) * (1.0 + 0.22 * energy)
            if vis <= 0.06:
                continue

            mx = (
                display_rect.left() + 14.0 + frac_x * (dw - 28.0)
                + math.sin(t * (0.85 + 0.2 * (i % 3)) + i * 1.3) * (6.0 + 5.0 * depth_m)
                + ty * (2.6 * depth_m)
            )
            my = display_rect.bottom() - 8.0 - u_m * (dh - 26.0) - tx * (2.1 * depth_m)

            m_col = c_highlight if (i % 5 == 0) else (c_accent if (i % 3 == 0) else c_neon)
            r_core = 0.65 + 0.75 * depth_m

            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(m_col.red(), m_col.green(), m_col.blue(), int(95 * vis))))
            painter.drawEllipse(QPointF(mx, my), r_core * 2.8, r_core * 2.8)
            painter.setBrush(QBrush(QColor(245, 252, 255, int(225 * vis))))
            painter.drawEllipse(QPointF(mx, my), r_core, r_core)

            # 4 wiodące iskry mają delikatny pionowy ślad konwekcyjny (unoszący się ogonek)
            if i < 4 and vis > 0.30:
                tail_len = 6.0 + 5.0 * depth_m
                t_grad = QLinearGradient(mx, my, mx, my + tail_len)
                t_grad.setColorAt(0.0, QColor(m_col.red(), m_col.green(), m_col.blue(), int(115 * vis)))
                t_grad.setColorAt(1.0, QColor(m_col.red(), m_col.green(), c_neon.blue(), 0))
                painter.setPen(QPen(QBrush(t_grad), 0.75, Qt.SolidLine, Qt.RoundCap))
                painter.drawLine(QPointF(mx, my), QPointF(mx, my + tail_len))

        painter.restore()

    def _paint_hud_optical_details(
        self,
        painter: QPainter,
        display_rect: QRectF,
        display_path: QPainterPath,
        c_neon: QColor,
        c_accent: QColor,
        c_highlight: QColor,
        hud_intensity: float,
    ) -> None:
        """Grawerowane laserowo detale optyczne HUD: narożne celowniki, mikropodziałki werniera i żywy skaner szyny."""
        dw = float(display_rect.width())
        dh = float(display_rect.height())
        if dw < 60.0 or dh < 60.0:
            return

        t = float(self.anim_frame) * 0.022
        base_op = max(0.35, min(1.0, float(hud_intensity)))

        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setClipPath(display_path)
        painter.setOpacity(base_op)

        # ── 1. Precyzyjne narożne celowniki optyczne (L-reticles + mikrokropki) ──
        pad = 5.0
        arm = 8.0
        x0, y0 = display_rect.left() + pad, display_rect.top() + pad
        x1, y1 = display_rect.right() - pad, display_rect.bottom() - pad
        ret_alpha = int(115 + 35 * math.sin(t * 0.9))
        painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), ret_alpha), 0.9))
        # Top-left
        painter.drawLine(QPointF(x0, y0), QPointF(x0 + arm, y0))
        painter.drawLine(QPointF(x0, y0), QPointF(x0, y0 + arm))
        # Top-right
        painter.drawLine(QPointF(x1, y0), QPointF(x1 - arm, y0))
        painter.drawLine(QPointF(x1, y0), QPointF(x1, y0 + arm))
        # Bottom-left
        painter.drawLine(QPointF(x0, y1), QPointF(x0 + arm, y1))
        painter.drawLine(QPointF(x0, y1), QPointF(x0, y1 - arm))
        # Bottom-right
        painter.drawLine(QPointF(x1, y1), QPointF(x1 - arm, y1))
        painter.drawLine(QPointF(x1, y1), QPointF(x1, y1 - arm))

        # Złote/perłowe mikropiny w narożnikach
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 175)))
        for cx_d, cy_d in ((x0 + 2.5, y0 + 2.5), (x1 - 2.5, y0 + 2.5), (x0 + 2.5, y1 - 2.5), (x1 - 2.5, y1 - 2.5)):
            painter.drawEllipse(QPointF(cx_d, cy_d), 0.95, 0.95)

        # ── 2. Boczne mikropodziałki werniera (prawa i lewa szyna wewnętrzna) ──
        rail_top = display_rect.top() + 28.0
        rail_bot = display_rect.bottom() - 24.0
        rail_h = rail_bot - rail_top
        if rail_h > 30.0:
            step_v = 11.0
            n_ticks = int(rail_h // step_v)
            rx_l = display_rect.left() + 2.5
            rx_r = display_rect.right() - 2.5
            for idx_t in range(n_ticks + 1):
                ty_t = rail_top + idx_t * step_v
                major = (idx_t % 4 == 0)
                t_len = 4.2 if major else 2.2
                edge_fade = math.sin(math.pi * (idx_t / max(1, n_ticks)))
                ta = int((75 if major else 36) * (0.35 + 0.65 * edge_fade))
                painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), ta), 0.7))
                painter.drawLine(QPointF(rx_l, ty_t), QPointF(rx_l + t_len, ty_t))
                painter.drawLine(QPointF(rx_r - t_len, ty_t), QPointF(rx_r, ty_t))

            # ── 3. Płynny punkt świetlny skanera telemetrycznego na prawej szynie ──
            scan_u = 0.5 - 0.5 * math.cos(t * 0.48)
            scan_y = rail_top + scan_u * rail_h
            trail_dir = -1.0 if math.sin(t * 0.48) >= 0.0 else 1.0
            tr_grad = QLinearGradient(rx_r - 1.5, scan_y, rx_r - 1.5, scan_y + trail_dir * 22.0)
            tr_grad.setColorAt(0.0, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 190))
            tr_grad.setColorAt(1.0, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 0))
            painter.setPen(QPen(QBrush(tr_grad), 1.4, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(rx_r - 1.5, scan_y), QPointF(rx_r - 1.5, scan_y + trail_dir * 22.0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 110)))
            painter.drawEllipse(QPointF(rx_r - 1.5, scan_y), 3.4, 3.4)
            painter.setBrush(QBrush(QColor(255, 255, 255, 240)))
            painter.drawEllipse(QPointF(rx_r - 1.5, scan_y), 1.15, 1.15)

            # Przeciwbieżny mikro-impuls na lewej szynie (symetria instrumentu)
            scan_u_l = 0.5 + 0.5 * math.cos(t * 0.36 + 0.8)
            scan_y_l = rail_top + scan_u_l * rail_h
            painter.setBrush(QBrush(QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 95)))
            painter.drawEllipse(QPointF(rx_l + 1.5, scan_y_l), 2.8, 2.8)
            painter.setBrush(QBrush(QColor(255, 250, 232, 220)))
            painter.drawEllipse(QPointF(rx_l + 1.5, scan_y_l), 0.95, 0.95)

        # ── 4. Subtelne holograficzne astrolabium / pierścień zegarmistrzowski w dolnej komorze ──
        astro_cx = display_rect.center().x() + float(getattr(self, "tilt_y", 0.0) or 0.0) * 1.4
        astro_cy = display_rect.bottom() - max(42.0, min(84.0, dh * 0.21)) - float(getattr(self, "tilt_x", 0.0) or 0.0) * 1.2
        astro_r = max(24.0, min(56.0, dh * 0.145))
        painter.setBrush(Qt.NoBrush)
        # Cienki przerywany łuk zewnętrzny obracający się powoli
        rot_deg = (self.anim_frame * 0.28) % 360.0
        painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 34), 0.75))
        arc_rect = QRectF(astro_cx - astro_r, astro_cy - astro_r, astro_r * 2.0, astro_r * 2.0)
        for seg in range(4):
            start_a = int((rot_deg + seg * 90.0) * 16.0)
            painter.drawArc(arc_rect, start_a, int(52.0 * 16.0))
        # Wewnętrzny przeciwbieżny pierścień złoto-akcentowy z 12 mikro-ząbkami zegarmistrzowskimi
        inner_r = astro_r * 0.72
        painter.setPen(QPen(QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 26), 0.6))
        painter.drawEllipse(QPointF(astro_cx, astro_cy), inner_r, inner_r)
        rot_rad = -math.radians(rot_deg * 0.7)
        for k_tick in range(12):
            ang = rot_rad + k_tick * (math.pi / 6.0)
            ca, sa = math.cos(ang), math.sin(ang)
            r_in = inner_r - (3.0 if k_tick % 3 == 0 else 1.8)
            r_out = inner_r + 1.6
            painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 46 if k_tick % 3 == 0 else 24), 0.65))
            painter.drawLine(QPointF(astro_cx + ca * r_in, astro_cy + sa * r_in), QPointF(astro_cx + ca * r_out, astro_cy + sa * r_out))

        painter.restore()

    def _paint_hud_front_optical_sheen(
        self,
        painter: QPainter,
        w: float,
        h: float,
        bg_path: QPainterPath,
        display_rect: QRectF,
        display_path: QPainterPath,
        c_neon: QColor,
        c_accent: QColor,
        c_highlight: QColor,
        hud_intensity: float,
        pre_xform=None,
        plate_xform_inv=None,
    ) -> None:
        """Przedni welon mgiełki 3D (głębia przed dolnym oscyloskopem), kursorowy połysk szafiru AR i pryzmatyczny rant."""
        base_op = max(0.35, min(1.0, float(hud_intensity)))
        t = float(self.anim_frame) * 0.0165
        tx = float(getattr(self, "tilt_x", 0.0) or 0.0)
        ty = float(getattr(self, "tilt_y", 0.0) or 0.0)

        # ── 1. Delikatny przedni welon unoszącej się mgiełki u dołu (kanapka głębi 3D) ──
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.setClipPath(display_path)
        dw = float(display_rect.width())
        dh = float(display_rect.height())
        sp_front = self._get_mist_plume_sprite(c_neon.red(), c_neon.green(), c_neon.blue(), 0)
        sp_front_hi = self._get_mist_plume_sprite(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 1)
        for idx_f, (bx_f, spd_f, phi_f, spr_f, a_f) in enumerate((
            (0.30, 0.064, 0.8, sp_front,    0.24),
            (0.72, 0.058, 3.6, sp_front_hi, 0.18),
        )):
            u_f = (t * spd_f + phi_f * 0.15915) % 1.0
            # Unosi się tylko przez dolne 38% szyby i znika zanim dotknie górnych napisów
            env_f = math.sin(math.pi * u_f) ** 1.3
            if env_f <= 0.02:
                continue
            pw = max(110.0, dw * 0.56)
            ph = max(62.0, min(130.0, dh * 0.30))
            fx = display_rect.left() + dw * bx_f + math.sin(t * 0.65 + phi_f) * 24.0 + ty * 3.4
            fy = display_rect.bottom() + 14.0 - u_f * (dh * 0.38) - tx * 2.8
            painter.setOpacity(base_op * a_f * env_f)
            painter.drawImage(QRectF(fx - pw * 0.5, fy - ph * 0.5, pw, ph), spr_f)
        painter.restore()

        # ── 2. Interaktywny refleks szafirowego szkła AR podążający za kursorem + pryzmatyczna krawędź ──
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setClipPath(bg_path)
        painter.setOpacity(base_op)

        hover_pt = getattr(self, "hover_pos", None)
        if hover_pt is not None:
            if plate_xform_inv is not None and pre_xform is not None:
                hp = plate_xform_inv.map(pre_xform.map(QPointF(float(hover_pt.x()), float(hover_pt.y()))))
            else:
                hp = QPointF(float(hover_pt.x()), float(hover_pt.y()))
            hx, hy = hp.x(), hp.y()
            if -40.0 <= hx <= w + 40.0 and -40.0 <= hy <= h + 40.0:
                rad_h = max(95.0, min(165.0, w * 0.38))
                sheen = QRadialGradient(hx, hy, rad_h)
                sheen.setColorAt(0.00, QColor(255, 255, 255, 34))
                sheen.setColorAt(0.28, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 22))
                sheen.setColorAt(0.65, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 8))
                sheen.setColorAt(1.00, QColor(255, 255, 255, 0))
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(sheen))
                painter.drawEllipse(QPointF(hx, hy), rad_h, rad_h)

        # Pryzmatyczna dyspersja światła na górnym i dolnym rancie szkła (przesuwa się z 3D tilt)
        disp_shift = 0.5 + 0.28 * math.sin(t * 0.45) + max(-0.22, min(0.22, ty * 0.035))
        disp_shift = max(0.18, min(0.82, disp_shift))
        prism_top = QLinearGradient(0.0, 0.0, w, 0.0)
        prism_top.setColorAt(0.00, QColor(255, 255, 255, 0))
        prism_top.setColorAt(max(0.02, disp_shift - 0.16), QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 65))
        prism_top.setColorAt(disp_shift, QColor(255, 255, 255, 165))
        prism_top.setColorAt(min(0.98, disp_shift + 0.14), QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 70))
        prism_top.setColorAt(1.00, QColor(255, 255, 255, 0))
        painter.setPen(QPen(QBrush(prism_top), 1.35))
        painter.drawLine(QPointF(24.0, 1.5), QPointF(w - 24.0, 1.5))

        prism_bot = QLinearGradient(0.0, 0.0, w, 0.0)
        b_shift = 1.0 - disp_shift
        prism_bot.setColorAt(0.00, QColor(255, 255, 255, 0))
        prism_bot.setColorAt(max(0.02, b_shift - 0.15), QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 58))
        prism_bot.setColorAt(b_shift, QColor(220, 248, 255, 120))
        prism_bot.setColorAt(min(0.98, b_shift + 0.15), QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 55))
        prism_bot.setColorAt(1.00, QColor(255, 255, 255, 0))
        painter.setPen(QPen(QBrush(prism_bot), 1.15))
        painter.drawLine(QPointF(24.0, h - 1.5), QPointF(w - 24.0, h - 1.5))
        painter.restore()

    def _set_tooltip_if_changed(self, tip: str) -> None:
        if getattr(self, "_cached_tooltip", None) != tip:
            self._cached_tooltip = tip
            self.setToolTip(tip)

    def _set_cursor_if_changed(self, cursor_shape) -> None:
        if getattr(self, "_cached_cursor_shape", None) != cursor_shape:
            self._cached_cursor_shape = cursor_shape
            self.setCursor(cursor_shape)

    def mouseMoveEvent(self, event: QMouseEvent):
        self.hover_pos = event.pos()
        parent = self.window()
        scale = float(parent.config.get("widget_scale_factor", 1.0) or 1.0) if (parent and hasattr(parent, "config")) else 1.0
        if hasattr(event, "localPos"):
            _ev_lp = event.localPos()
            ev_x, ev_y = float(_ev_lp.x()), float(_ev_lp.y())
        else:
            ev_x, ev_y = float(event.x()), float(event.y())
        
        tpl_cur = parent.config.get("widget_template", "glass_shadow") if (parent and hasattr(parent, "config")) else "glass_shadow"
        is_3d_cube = tpl_cur in ["3d_cube", "shader_cube"]
        hovered_btn = None

        # Aktywne przeciąganie dolnej krawędzi szklanej płytki 3D -> płynna zmiana wysokości dolnej części
        if getattr(self, "_resizing_lower_height", False) and (event.buttons() & Qt.LeftButton):
            dy_px = float(event.globalPos().y()) - float(getattr(self, "_resize_start_global_y", event.globalPos().y()))
            # ~1 px logiczny ~= 1% zmiany wysokości dolnej komory
            delta_pct = dy_px / max(0.35, float(scale))
            start_pct = int(getattr(self, "_resize_start_lower_pct", 100) or 100)
            new_pct = max(40, min(300, int(round(start_pct + delta_pct))))
            if parent and hasattr(parent, "set_glass_plate_lower_height_pct"):
                if int(parent.config.get("glass_plate_lower_height_pct", 100) or 100) != new_pct:
                    parent.set_glass_plate_lower_height_pct(new_pct, save=False)
            self._set_cursor_if_changed(Qt.SizeVerCursor)
            self._set_tooltip_if_changed(f"↕ Wysokość dolnej części: {new_pct}%")
            event.accept()
            return

        # Dynamic tooltip and cursor for 3D cube template
        if is_3d_cube:
            self._resize_hover_bottom = False
            in_center = self._is_cube_center_zone(event.pos(), scale)
            zone_label = "Środek → Przesuń" if in_center else "Krawędź → Obróć"
            tip_text = (
                f"Block: {parent.blockheight:,}\n"
                f"Glyph: {parent.current_glyph}\n"
                f"Seal: {parent.seal_id}\n"
                f"Scale: {self.cube_scale:.2f}x\n"
                f"───────────────\n"
                f"[{zone_label}]\n"
                f"Scroll = Zoom\n"
                f"DblClick = {'Ustawienia' if in_center else 'Reset'}"
            )
            self._set_tooltip_if_changed(tip_text)
            # Kursor: rączka w centrum (przesuń), strzałki na krawędzi (obróć)
            if not self.dragging_cube and not self.drag_active:
                self._set_cursor_if_changed(Qt.OpenHandCursor if in_center else Qt.SizeAllCursor)
        else:
            on_bottom_grip = (not self.drag_active) and self._is_plate_bottom_resize_zone(event.pos(), scale)
            prev_grip = bool(getattr(self, "_resize_hover_bottom", False))
            self._resize_hover_bottom = on_bottom_grip
            if on_bottom_grip != prev_grip and not (hasattr(self, "anim_timer") and self.anim_timer.isActive()):
                self.update()
            if on_bottom_grip:
                cur_lh = int(parent.config.get("glass_plate_lower_height_pct", 100) or 100) if (parent and hasattr(parent, "config")) else 100
                self._set_tooltip_if_changed(f"↕ Wysokość dolnej części: {cur_lh}% — przeciągnij góra/dół (lub Shift+Kółko)")
                self._set_cursor_if_changed(Qt.SizeVerCursor)
            else:
                copy_zone = self._get_hovered_copy_zone(event.pos())
                hovered_btn = self.get_hovered_button(event.pos())
                if copy_zone is not None:
                    _, label, full_val = copy_zone
                    self._set_tooltip_if_changed(f"{label} (kliknij, aby skopiować):\n{full_val}")
                    if not self.drag_active:
                        self._set_cursor_if_changed(Qt.PointingHandCursor)
                else:
                    self._set_tooltip_if_changed("")
                    if not self.drag_active:
                        self._set_cursor_if_changed(Qt.PointingHandCursor if hovered_btn is not None else Qt.ArrowCursor)
        
        if self.dragging_cube:
            dx = event.x() - self.last_mouse_pos.x()
            dy = event.y() - self.last_mouse_pos.y()
            # horizontal drag -> Y axis rotation, vertical drag -> X axis rotation
            inst_vel_y = dx * 0.012
            inst_vel_x = -dy * 0.012
            
            # Smooth velocity filter for clean momentum
            self.vel_x = self.vel_x * 0.25 + inst_vel_x * 0.75
            self.vel_y = self.vel_y * 0.25 + inst_vel_y * 0.75
            
            self.user_rot_y += inst_vel_y
            self.user_rot_x += inst_vel_x
            self.last_mouse_pos = event.pos()
            self.update()
            if hasattr(self, "shader_widget") and self.shader_widget and self.shader_widget.isVisible():
                self.shader_widget.update()
            event.accept()
            return
            
        w_log = self.width() / scale
        h_log = self.height() / scale
        if tpl_cur == "3d_glass_plate":
            cx = 28.0 + max(1.0, (w_log - 96.0)) / 2.0
            cy = 24.0 + max(1.0, (h_log - 96.0)) / 2.0
        elif tpl_cur in ["3d_cube", "shader_cube"]:
            cx = 4.0 + max(1.0, (w_log - 24.0)) / 2.0
            cy = 4.0 + max(1.0, (h_log - 28.0)) / 2.0
        else:
            cx = max(1.0, w_log / 2.0)
            cy = max(1.0, h_log / 2.0)

        dx = ((ev_x / scale) - cx) / max(1.0, cx)
        dy = ((ev_y / scale) - cy) / max(1.0, cy)

        if parent and hasattr(parent, "config") and parent.config.get("3d_tilt_enabled", True):
            self.tilt_x = max(-1.0, min(1.0, dx))
            self.tilt_y = max(-1.0, min(1.0, dy))
        else:
            self.tilt_x = 0.0
            self.tilt_y = 0.0

        timer_running = bool(hasattr(self, "anim_timer") and self.anim_timer.isActive())

        # Add interpolated ripple trail for glass_shadow and 3d_glass_plate (exact cursor position, 60 FPS)
        if (parent and hasattr(parent, "config")
                and not self.drag_active
                and tpl_cur in ["glass_shadow", "3d_glass_plate"]
                and parent.config.get("water_ripples_enabled", True)):
            logical_pos = QPointF(ev_x / scale, ev_y / scale)
            if self._spawn_mouse_ripples(logical_pos) and not timer_running:
                self.update()

        # ── Frame ripples (sesja /7777): kręgi wody pod kursorem na rantcie ──
        if (parent and hasattr(parent, "config")
                and parent.config.get("frame_ripples_enabled", True)
                and tpl_cur == "3d_glass_plate"
                and self._frame_band_hit(event.pos(), scale)):
            lp = QPointF(ev_x / scale, ev_y / scale)
            if not hasattr(self, "frame_ripple_trail"):
                self.frame_ripple_trail = []
            last_fr = self.frame_ripple_trail[-1] if self.frame_ripple_trail else None
            if last_fr is None or math.hypot(lp.x() - last_fr["x"], lp.y() - last_fr["y"]) > 20.0:
                self.frame_ripple_trail.append({
                    "x": lp.x(),
                    "y": lp.y(),
                    "age": 1.0,
                    "radius": 4.0,
                    "start_radius": 4.0,
                    "max_radius": 42.0,
                })
                if len(self.frame_ripple_trail) > 12:
                    self.frame_ripple_trail.pop(0)
                if not timer_running:
                    self.update()
            
        if event.buttons() == Qt.LeftButton and self.drag_active:
            self.window().move(event.globalPos() - self.drag_start_pos)

    def leaveEvent(self, event):
        self.tilt_x = 0.0
        self.tilt_y = 0.0
        self.hover_pos = None
        self._last_ripple_pos = None
        self._resize_hover_bottom = False
        self._set_cursor_if_changed(Qt.ArrowCursor)
        self._set_tooltip_if_changed("")
        # Hover scale (sesja /7777): powrót do min po opuszczeniu widgetu
        parent = self.window()
        if parent and hasattr(parent, "config") and bfx is not None:
            if parent.config.get("hover_scale_enabled", False):
                self.hover_scale_target = float(parent.config.get("hover_scale_min", 1.0))
        self.update()

    def contextMenuEvent(self, event):
        self.window().contextMenuEvent(event)

    def wheelEvent(self, event):
        parent = self.window()
        if parent and hasattr(parent, "config"):
            tpl = parent.config.get("widget_template", "3d_glass_plate")
            delta = event.angleDelta().y()
            modifiers = event.modifiers()

            # Shift + Kółko myszy na szklanej płytce 3D -> proporcjonalna regulacja wysokości dolnej części
            if (modifiers & Qt.ShiftModifier) and tpl == "3d_glass_plate":
                cur_lh = int(parent.config.get("glass_plate_lower_height_pct", 100) or 100)
                step = 10 if delta > 0 else -10
                if hasattr(parent, "set_glass_plate_lower_height_pct"):
                    parent.set_glass_plate_lower_height_pct(cur_lh + step, save=True)
                event.accept()
                return

            # ── FIX (sesja /7777 v3): port z /3333 — Płytka 3D i szablony 2D:
            # skalujemy CAŁE okno (Ctrl albo brak trybu sześcianu).
            # cube_scale nie wpływa na rysowanie płytki — bez tego kółko
            # nic nie zmieniało na szklanej płytce.
            if (modifiers & Qt.ControlModifier) or tpl not in ["3d_cube", "shader_cube"]:
                cur_scale = parent.config.get("widget_scale_factor", 1.0) or 1.0
                if delta > 0:
                    new_scale = min(3.5, cur_scale + 0.05)
                else:
                    new_scale = max(0.5, cur_scale - 0.05)
                parent.set_widget_scale(round(new_scale, 2))
                event.accept()
                return

            # W trybach sześcianu 3D kółko myszy płynnie powiększa/pomniejsza obiekt 3D
            if delta > 0:
                self.cube_scale = min(3.0, round(self.cube_scale + 0.05, 2))
            else:
                self.cube_scale = max(0.2, round(self.cube_scale - 0.05, 2))

            if hasattr(parent.config, "set"):
                parent.config.set("cube_scale", self.cube_scale)
            elif isinstance(parent.config, dict):
                parent.config["cube_scale"] = self.cube_scale
            if hasattr(parent.config, "save"):
                parent.config.save()

            if hasattr(self, "shader_widget") and self.shader_widget:
                self.shader_widget.scale_factor = self.cube_scale
                self.shader_widget.update()

            self.update()
            event.accept()
        else:
            super().wheelEvent(event)

    def draw_ecm_progress_bar(self, painter, x, y, width, height, dx1, dy1, dx3, dy3):
        parent = self.window()
        ecm_val = parent.ecm_bar.value()
        
        painter.save()
        painter.translate(dx1, dy1)
        painter.setBrush(QBrush(QColor(255, 255, 255, 10)))
        painter.setPen(QPen(QColor(255, 255, 255, 20), 1))
        painter.drawRoundedRect(QRectF(x, y, width, height), 4, 4)
        painter.restore()
        
        if ecm_val > 0:
            painter.save()
            painter.translate(dx3, dy3)
            fill_w = int(width * (ecm_val / 100.0))
            grad = QLinearGradient(x, y, x + fill_w, y)
            grad.setColorAt(0, QColor("#FF9800"))
            grad.setColorAt(1, QColor("#00D4FF"))
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(QRectF(x, y, fill_w, height), 4, 4)
            
            painter.setFont(create_font("Segoe UI", 7, bold=True))
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(QRectF(x, y, width, height), Qt.AlignCenter, f"{ecm_val}%")
            painter.restore()

    def draw_ecm_progress_bar_cyber(self, painter, x, y, width, height, dx1, dy1, dx3, dy3):
        parent = self.window()
        ecm_val = parent.ecm_bar.value()
        
        painter.save()
        painter.translate(dx1, dy1)
        painter.setBrush(QBrush(QColor(15, 10, 25, 220)))
        painter.setPen(QPen(QColor("#ff00ff"), 1))
        painter.drawRect(QRectF(x, y, width, height))
        painter.restore()
        
        if ecm_val > 0:
            painter.save()
            painter.translate(dx3, dy3)
            fill_w = int(width * (ecm_val / 100.0))
            grad = QLinearGradient(x, y, x + fill_w, y)
            grad.setColorAt(0, QColor("#00ffff"))
            grad.setColorAt(1, QColor("#ff00ff"))
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.NoPen)
            painter.drawRect(QRectF(x, y, fill_w, height))
            
            parent_win = self.window()
            family = parent_win.config.get("font_family", "Consolas") if hasattr(parent_win, "config") else "Consolas"
            base_size = parent_win.config.get("base_font_size", 10) if hasattr(parent_win, "config") else 10
            scaled_size = max(5.0, float(7 * base_size) / 10.0)
            painter.setFont(create_font(family, scaled_size, bold=True))
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(QRectF(x, y, width, height), Qt.AlignCenter, f"CONFIDENCE: {ecm_val}%")
            painter.restore()

    def draw_ecm_progress_bar_console(self, painter, x, y, width, height, dx1, dy1, dx3, dy3, color):
        parent = self.window()
        ecm_val = parent.ecm_bar.value()
        
        painter.save()
        painter.translate(dx1, dy1)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(color, 1))
        painter.drawRect(QRectF(x, y, width, height))
        painter.restore()
        
        if ecm_val > 0:
            painter.save()
            painter.translate(dx3, dy3)
            num_blocks = 20
            block_w = width // num_blocks
            blocks_to_draw = int(num_blocks * (ecm_val / 100.0))
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.NoPen)
            for i in range(blocks_to_draw):
                painter.drawRect(QRectF(x + i * block_w + 1, y + 1, block_w - 2, height - 2))
            painter.restore()

    def draw_circular_layout(self, painter, parent, w, h, dx1, dy1, dx2, dy2, dx3, dy3):
        painter.save()
        painter.translate(dx1, dy1)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(0, 212, 255, 60), 1))
        painter.drawEllipse(QRectF(10, 10, w - 20, h - 20))
        painter.restore()
        
        cx = w / 2
        cy = h / 2
        
        family = parent.config.get("font_family", "Consolas") if hasattr(parent, "config") else "Consolas"
        base_size = parent.config.get("base_font_size", 10) if hasattr(parent, "config") else 10
        def get_scaled_font(orig_size, bold=False):
            scaled_size = max(5.0, float(orig_size) * float(base_size) / 10.0)
            return create_font(family, scaled_size, bold=bold)
            
        painter.save()
        painter.translate(dx2, dy2)
        painter.setFont(get_scaled_font(10, bold=True))
        painter.setPen(QColor("#FFB300"))
        painter.drawText(QRectF(0, cy - 80, w, 20), Qt.AlignCenter, f"₿ {parent.blockheight}")
        
        painter.setFont(get_scaled_font(8))
        painter.setPen(QColor("#8899AA"))
        painter.drawText(QRectF(0, cy - 60, w, 20), Qt.AlignCenter, parent._get_swatch_time())
        painter.restore()
        
        painter.save()
        painter.translate(dx3, dy3)
        painter.setFont(get_scaled_font(18, bold=True))
        painter.setPen(QColor("#00D4FF"))
        painter.drawText(QRectF(0, cy - 25, w, 30), Qt.AlignCenter, parent.current_glyph)
        painter.restore()
        
        painter.save()
        painter.translate(dx2, dy2)
        painter.setFont(get_scaled_font(7))
        painter.setPen(QColor(128, 128, 128))
        seal_disp = parent.seal_id
        if len(seal_disp) > 16:
            seal_disp = seal_disp[:16] + "..."
        painter.drawText(QRectF(0, cy + 5, w, 15), Qt.AlignCenter, seal_disp)
        painter.restore()
        
        painter.save()
        painter.translate(dx1, dy1)
        painter.setFont(get_scaled_font(7))
        painter.setPen(QColor(0, 212, 255, 150))
        w_text = parent.render_watermark_text().replace("\n", "  ")
        if len(w_text) > 30:
            w_text = w_text[:27] + "..."
        painter.drawText(QRectF(25, cy + 25, w - 50, 15), Qt.AlignCenter, w_text)
        painter.restore()
        
        ecm_val = parent.ecm_bar.value()
        painter.save()
        painter.translate(dx3, dy3)
        pen = QPen(QColor(255, 152, 0, 180), 3)
        painter.setPen(pen)
        angle = int((ecm_val / 100.0) * 360 * 16)
        painter.drawArc(15, 15, w - 30, h - 30, 90 * 16, -angle)
        
        painter.setFont(create_font("Segoe UI", 7, bold=True))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(QRectF(0, cy + 42, w, 15), Qt.AlignCenter, f"{ecm_val}%")
        painter.restore()
        
        btn_rects = self.get_buttons_rects()
        for btn_name, r in btn_rects.items():
            hover_op = self.button_hover_opacity.get(btn_name, 0.0)
            
            if btn_name == "close":
                c_normal = QColor(231, 76, 60, 150)
                c_hover = QColor(231, 76, 60, 255)
                char = "✕"
            elif btn_name == "settings":
                c_normal = QColor(255, 255, 255, 150)
                c_hover = QColor(255, 255, 255, 255)
                char = "⚙"
            else:
                c_normal = QColor(0, 212, 255, 150)
                c_hover = QColor(0, 212, 255, 255)
                char = "M"
                
            color = QColor(
                int(c_normal.red() + (c_hover.red() - c_normal.red()) * hover_op),
                int(c_normal.green() + (c_hover.green() - c_normal.green()) * hover_op),
                int(c_normal.blue() + (c_hover.blue() - c_normal.blue()) * hover_op),
                int(c_normal.alpha() + (c_hover.alpha() - c_normal.alpha()) * hover_op)
            )
            
            painter.save()
            painter.translate(dx3, dy3)
            
            # Glow za przyciskiem
            if hover_op > 0:
                glow_color = QColor(color.red(), color.green(), color.blue(), int(30 * hover_op))
                painter.setBrush(QBrush(glow_color))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(QRectF(r).adjusted(-2, -2, 2, 2))
                
            painter.setFont(create_font("Segoe UI", 8, bold=True))
            painter.setPen(color)
            painter.drawText(QRectF(r), Qt.AlignCenter, char)
            
            # Fale kliknięcia (Ripples)
            if hasattr(self, "button_ripples") and self.button_ripples:
                for rip in self.button_ripples:
                    if rip["btn"] == btn_name:
                        painter.save()
                        clip_path = QPainterPath()
                        clip_path.addEllipse(QRectF(r))
                        painter.setClipPath(clip_path)
                        
                        cx = rip["x"] - dx3
                        cy = rip["y"] - dy3
                        ripple_color = QColor(255, 255, 255, int(130 * rip["alpha"]))
                        painter.setBrush(QBrush(ripple_color))
                        painter.setPen(Qt.NoPen)
                        painter.drawEllipse(QPointF(cx, cy), rip["radius"], rip["radius"])
                        painter.restore()
                        
            painter.restore()

    def _get_chain_color(self, cfg, cfg_key, fallback_col, neon_theme, is_chain_a=True):
        col_setting = cfg.get(cfg_key, "theme")
        custom_key = f"{cfg_key}_custom"
        if col_setting == "custom" or str(col_setting).startswith("#"):
            hex_val = col_setting if str(col_setting).startswith("#") else cfg.get(custom_key, "#a855f7" if is_chain_a else "#f5a623")
            c = QColor(hex_val)
            if c.isValid():
                return c
        elif col_setting == "neon_cyan":
            return QColor(0, 212, 255)
        elif col_setting in ["gold", "amber"]:
            return QColor(245, 166, 35)
        elif col_setting in ["magenta", "pink"]:
            return QColor(255, 0, 127)
        elif col_setting in ["green", "matrix"]:
            return QColor(0, 255, 65)
        elif col_setting in ["violet", "purple"]:
            return QColor(168, 85, 247)
        elif col_setting == "white":
            return QColor(255, 255, 255)
        elif col_setting == "orange":
            return QColor(247, 147, 26)
        elif col_setting == "lime":
            return QColor(204, 255, 0)
        elif col_setting == "sky_blue":
            return QColor(56, 189, 248)
            
        # "theme" auto-palette in true cyberpunk aesthetic
        if neon_theme == "cyberpunk":
            return QColor(0, 255, 255) if is_chain_a else QColor(255, 0, 127)
        elif neon_theme == "matrix":
            return QColor(0, 255, 65) if is_chain_a else QColor(198, 255, 0)
        elif neon_theme == "outrun":
            return QColor(255, 0, 127) if is_chain_a else QColor(0, 229, 255)
        elif neon_theme == "toxic":
            return QColor(204, 255, 0) if is_chain_a else QColor(217, 70, 239)
        elif neon_theme == "icefire":
            return QColor(56, 189, 248) if is_chain_a else QColor(255, 87, 34)
        elif neon_theme == "bitcoin":
            return QColor(247, 147, 26) if is_chain_a else QColor(251, 191, 36)
        else: # veritas
            return QColor(0, 212, 255) if is_chain_a else QColor(245, 166, 35)

    def _paint_gel_shell(self, painter, projected, faces, recipe):
        """Powłoka żelu na kostce: wypełnienie, fresnel na bliższej ścianie, kaustyka."""
        if not projected or len(projected) < 8 or not recipe or not faces:
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        ordered = []
        for face in faces:
            z = sum(projected[i][2] for i in face) / 4.0
            ordered.append((z, face))
        ordered.sort(key=lambda item: item[0], reverse=True)
        z_far = ordered[0][0]
        z_near = ordered[-1][0]
        span = max(1e-3, z_far - z_near)
        r, g, b = recipe["rgb"]
        density = float(recipe["density"])
        dispersion = float(recipe["dispersion"])
        inclusion = float(recipe["inclusion"])
        for z, face in ordered:
            front = 1.0 - ((z - z_near) / span)
            poly = QPolygonF([QPointF(projected[i][0], projected[i][1]) for i in face])
            body_a = int(12 + 32 * density * (0.3 + 0.7 * front))
            painter.setBrush(QBrush(QColor(r, g, b, body_a)))
            rim_a = int(24 + 150 * front * (0.35 + 0.65 * dispersion))
            rim = QColor(min(255, r + 90), min(255, g + 90), min(255, b + 50), rim_a)
            painter.setPen(QPen(rim, 1.1 + 1.5 * front))
            painter.drawPolygon(poly)
        near = ordered[-1][1]
        pts = [projected[i] for i in near]
        mx = sum(p[0] for p in pts) / 4.0
        my = sum(p[1] for p in pts) / 4.0
        rad = 14.0 + 22.0 * inclusion
        if inclusion > 0.66:
            core = QColor(255, 255, 255, 120)
        elif inclusion < 0.33:
            core = QColor(r // 4, g // 4, b // 4, 80)
        else:
            core = QColor(r, g, b, 100)
        grad = QRadialGradient(mx - rad * 0.22, my - rad * 0.28, rad)
        grad.setColorAt(0.0, core)
        grad.setColorAt(0.5, QColor(r, g, b, 30))
        grad.setColorAt(1.0, QColor(r, g, b, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(grad))
        painter.drawEllipse(QPointF(mx, my), rad, rad * 0.68)
        painter.restore()

    def get_chain_node_pos(self, t, slots_x, w, h, cx, cy, sz_outer, outer_projected, ax, ay, az):
        layout = self.window().config.get("chain_edge_layout", "bottom")
        
        # Oblicz pozycję Y łańcucha: przesuniętą o 15% bliżej centrum kostki cy
        cy_ref = cy if cy is not None else (h * 0.48)
        cy_bottom_default = h - 35
        cy_chain = cy_ref + (cy_bottom_default - cy_ref) * 0.85
        
        if layout == "bottom" or not outer_projected or len(outer_projected) < 8:
            return slots_x, cy_chain, 0.0
            
        elif layout == "cube_bottom_front":
            # Edge from Vertex 7 (bottom-left-front) to Vertex 6 (bottom-right-front)
            v7 = outer_projected[7]
            v6 = outer_projected[6]
            x = v7[0] * (1.0 - t) + v6[0] * t
            y = v7[1] * (1.0 - t) + v6[1] * t
            z = v7[2] * (1.0 - t) + v6[2] * t
            if cx is not None and cy is not None:
                x = cx + (x - cx) * 0.85
                y = cy + (y - cy) * 0.85
                z = z * 0.85
            return x, y, z
            
        elif layout == "cube_right_depth":
            # Edge from Vertex 6 (bottom-right-front) to Vertex 2 (bottom-right-back)
            v6 = outer_projected[6]
            v2 = outer_projected[2]
            x = v6[0] * (1.0 - t) + v2[0] * t
            y = v6[1] * (1.0 - t) + v2[1] * t
            z = v6[2] * (1.0 - t) + v2[2] * t
            if cx is not None and cy is not None:
                x = cx + (x - cx) * 0.85
                y = cy + (y - cy) * 0.85
                z = z * 0.85
            return x, y, z
            
        elif layout == "cube_vertical_center":
            # Edge from Vertex 5 (top-right-front) to Vertex 6 (bottom-right-front)
            v5 = outer_projected[5]
            v6 = outer_projected[6]
            x = v5[0] * (1.0 - t) + v6[0] * t
            y = v5[1] * (1.0 - t) + v6[1] * t
            z = v5[2] * (1.0 - t) + v6[2] * t
            if cx is not None and cy is not None:
                x = cx + (x - cx) * 0.85
                y = cy + (y - cy) * 0.85
                z = z * 0.85
            return x, y, z
            
        elif layout == "orbit_saturn":
            # Saturn ring orbit wrapping around the cube (radius reduced by 15%)
            theta = (t - 0.5) * math.pi * 1.4 # arc around the cube
            R = sz_outer * 1.23
            lx = R * math.cos(theta)
            ly = R * math.sin(theta) * 0.25
            lz = R * math.sin(theta) * 0.9
            
            cx_rot, sx_rot = math.cos(ax), math.sin(ax)
            cy_rot, sy_rot = math.cos(ay), math.sin(ay)
            cz_rot, sz_rot = math.cos(az), math.sin(az)
            
            # Rotate X
            ly1 = ly * cx_rot - lz * sx_rot
            lz1 = ly * sx_rot + lz * cx_rot
            # Rotate Y
            lx1 = lx * cy_rot + lz1 * sy_rot
            lz2 = -lx * sy_rot + lz1 * cy_rot
            # Rotate Z
            lx2 = lx1 * cz_rot - ly1 * sz_rot
            ly2 = lx1 * sz_rot + ly1 * cz_rot
            
            px = cx + lx2
            py = cy + ly2
            return px, py, lz2
            
        return slots_x, cy_chain, 0.0

    def draw_mini_cube(self, painter, cx, cy, size, rx, ry, rz, color, alpha=200, filled=True):
        # Vertices of a unit cube
        vertices = [
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)
        ]
        cx_rot, sx_rot = math.cos(rx), math.sin(rx)
        cy_rot, sy_rot = math.cos(ry), math.sin(ry)
        cz_rot, sz_rot = math.cos(rz), math.sin(rz)
        
        proj = []
        for vx, vy, vz in vertices:
            x = vx * size
            y = vy * size
            z = vz * size
            
            # Rotate X
            y1 = y * cx_rot - z * sx_rot
            z1 = y * sx_rot + z * cx_rot
            # Rotate Y
            x1 = x * cy_rot + z1 * sy_rot
            z2 = -x * sy_rot + z1 * cy_rot
            # Rotate Z
            x2 = x1 * cz_rot - y1 * sz_rot
            y2 = x1 * sz_rot + y1 * cz_rot
            
            px = cx + x2
            py = cy + y2
            proj.append((px, py, z2))
            
        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4],
            [2, 3, 7, 6], [0, 3, 7, 4], [1, 2, 6, 5]
        ]
        
        sorted_faces = []
        for face in faces:
            avg_z = sum(proj[vi][2] for vi in face) / 4.0
            sorted_faces.append((avg_z, face))
        sorted_faces.sort(key=lambda x: x[0], reverse=True)
        
        for _, face in sorted_faces:
            poly = QPolygonF()
            for vi in face:
                poly.append(QPointF(proj[vi][0], proj[vi][1]))
            if filled:
                painter.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), int(alpha * 0.2))))
                painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), alpha), 1.0))
            else:
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), alpha), 0.8))
            painter.drawPolygon(poly)
            
    def draw_cyber_tooltip(self, painter, bx, by, height, details, w, h, color_cube, color_core, color_highlight):
        painter.save()
        
        # Dimensions
        tw = 175
        th = 74
        
        # Position logic to keep it within widget bounds (logical width w, height h)
        tx = bx - tw / 2.0
        ty = by - th - 15
        
        # Clamp to screen edges
        if ty < 8:
            ty = by + 20 # Show below node if it goes off-screen at the top
        if tx < 8:
            tx = 8
        elif tx + tw > w - 8:
            tx = w - tw - 8
            
        tooltip_rect = QRectF(tx, ty, tw, th)
        
        # 1. Glassmorphic deep slate-blue plate background
        bg_brush = QBrush(QColor(6, 10, 22, 235))
        painter.setBrush(bg_brush)
        
        # Glowing border
        border_pen = QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 180), 1.2)
        painter.setPen(border_pen)
        
        painter.drawRoundedRect(tooltip_rect, 6.0, 6.0)
        
        # 2. Cyberpunk HUD Tech Corner Brackets
        painter.setPen(QPen(QColor(255, 255, 255, 220), 1.5))
        bracket_len = 8.0
        # Top-Left corner
        painter.drawLine(QPointF(tx, ty), QPointF(tx + bracket_len, ty))
        painter.drawLine(QPointF(tx, ty), QPointF(tx, ty + bracket_len))
        # Top-Right corner
        painter.drawLine(QPointF(tx + tw, ty), QPointF(tx + tw - bracket_len, ty))
        painter.drawLine(QPointF(tx + tw, ty), QPointF(tx + tw, ty + bracket_len))
        # Bottom-Left corner
        painter.drawLine(QPointF(tx, ty + th), QPointF(tx + bracket_len, ty + th))
        painter.drawLine(QPointF(tx, ty + th), QPointF(tx, ty + th - bracket_len))
        # Bottom-Right corner
        painter.drawLine(QPointF(tx + tw, ty + th), QPointF(tx + tw - bracket_len, ty + th))
        painter.drawLine(QPointF(tx + tw, ty + th), QPointF(tx + tw, ty + th - bracket_len))
        
        # 3. Header text
        painter.setFont(create_font("Consolas", 7, bold=True))
        painter.setPen(QColor(color_highlight.red(), color_highlight.green(), color_highlight.blue(), 255))
        is_est = details.get("is_estimated", False)
        header_suffix = " ≈ szacunek (brak telemetrii)" if is_est else ""
        header_text = f"⚙️ BLOCK #{height}{header_suffix}"
        painter.drawText(QRectF(tx + 8, ty + 6, tw - 16, 12), Qt.AlignLeft | Qt.AlignTop, header_text)
        
        # Divider line
        painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 60), 0.8, Qt.DashLine))
        painter.drawLine(QPointF(tx + 8, ty + 20), QPointF(tx + tw - 8, ty + 20))
        
        # 4. Content rows
        size_mb = details.get("size", 0) / 1000000.0
        tx_count = details.get("tx_count", 0)
        weight_wu = details.get("weight", 0)
        weight_pct = (weight_wu / 4000000.0) * 100.0
        version = details.get("version", 0x20000000)
        
        # Bit 4 check (mask 0x10)
        bit4_signaled = (version & 0x00000010) != 0
        bit4_text = "BIT 4: [ SIGNED ]" if bit4_signaled else "BIT 4: [ INACTIVE ]"
        bit4_color = QColor(57, 255, 20) if bit4_signaled else QColor(180, 50, 50)
        
        font_content = create_font("Consolas", 6, bold=True)
        painter.setFont(font_content)
        
        # Text details
        lines = [
            f"SIZE: {size_mb:.2f} MB  |  TXS: {tx_count:,}",
            f"WEIGHT: {weight_pct:.1f}% ({weight_wu/1000000.0:.2f}M WU)",
            f"VERSION: 0x{version:08X}"
        ]
        
        painter.setPen(QColor(255, 255, 255, 220))
        y_offset = ty + 24
        for line in lines:
            painter.drawText(QRectF(tx + 8, y_offset, tw - 16, 10), Qt.AlignLeft | Qt.AlignTop, line)
            y_offset += 11
            
        # Draw Bit 4 indicator status
        painter.setPen(bit4_color)
        painter.drawText(QRectF(tx + 8, y_offset, tw - 16, 10), Qt.AlignLeft | Qt.AlignTop, bit4_text)
        
        painter.restore()

    def draw_chain_entry_effects(self, painter, progress, new_x, new_y, cy_chain, color_cube, color_core, color_highlight, style):
        # 1. Manga Speedlines
        if style in ("manga", "hybrid") and progress < 0.85:
            painter.save()
            num_lines = 12
            color_speed = QColor(color_cube.red(), color_cube.green(), color_cube.blue(), int(90 * (1.0 - progress)))
            painter.setPen(QPen(color_speed, 1.0, Qt.SolidLine))
            for i in range(num_lines):
                angle = (i / float(num_lines)) * 2.0 * math.pi + self.anim_frame * 0.05
                length = random.uniform(30, 80)
                x_end = new_x + length * math.cos(angle)
                y_end = new_y + length * math.sin(angle)
                painter.drawLine(QPointF(new_x, new_y), QPointF(x_end, y_end))
            painter.restore()
            
        # 2. Matrix Digital Rain code burst
        if style in ("matrix", "hybrid") and progress < 0.85:
            painter.save()
            painter.setFont(create_font("Consolas", 6, bold=True))
            painter.setPen(QColor(color_core.red(), color_core.green(), color_core.blue(), int(140 * (1.0 - progress))))
            chars = "0101XYZVERITASBTC"
            for j in range(6):
                char = chars[(self.anim_frame + j) % len(chars)]
                offset_x = random.uniform(-15, 15)
                offset_y = random.uniform(-30, 30)
                painter.drawText(int(new_x + offset_x), int(new_y + offset_y), char)
            painter.restore()

    def draw_animated_blockchain(self, painter, parent, w, h, color_cube, color_core, color_highlight, cx=None, cy=None, sz_outer=None, outer_projected=None, ax=0.0, ay=0.0, az=0.0):
        painter.save()
        
        # 1. Przesunięcie wizualizacji łańcucha o 15% bliżej centrum kostki (cx, cy)
        cy_ref = cy if cy is not None else (h * 0.48)
        cy_bottom_default = h - 35
        cy_chain = cy_ref + (cy_bottom_default - cy_ref) * 0.85
        
        # 2. Odległość pomiędzy blokami zmniejszona o 50% (szerokość spanu 0.45*w wyśrodkowana w cx)
        center_x = cx if cx is not None else (w * 0.5)
        span_w = (w * 0.9) * 0.5  # 50% rozpiętości
        x_start = center_x - span_w * 0.5
        x_end = center_x + span_w * 0.5
        
        # Read config configurations
        direction = parent.config.get("chain_direction", "rtl")
        block_size_str = parent.config.get("chain_block_size", "medium")
        style = parent.config.get("chain_style", "hybrid")
        N = parent.config.get("chain_block_count", 4)
        edge_layout = parent.config.get("chain_edge_layout", "bottom")
        
        # 3. Zmniejszenie rozmiaru bloków o 50%
        if block_size_str == "small":
            base_size = 4.0
            new_size = 5.0
        elif block_size_str == "large":
            base_size = 7.5
            new_size = 9.0
        else: # "medium"
            base_size = 5.5
            new_size = 6.5
            
        anim_active = getattr(self, "chain_anim_active", False)
        frame = getattr(self, "chain_anim_frame", 0)
        duration = getattr(self, "chain_anim_duration", 80)
        progress = frame / float(duration) if anim_active else 0.0
        
        # Slots calculation (t goes from 0.0 to 1.0)
        slots_t = [i / float(N - 1) for i in range(N)] if N > 1 else [0.5]
        dt = 1.0 / float(N - 1) if N > 1 else 0.5
        
        # Draw background connection link (glowing laser line)
        if edge_layout == "bottom" or not outer_projected or len(outer_projected) < 8:
            pen_line = QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 60), 1.2, Qt.DashLine)
            painter.setPen(pen_line)
            painter.drawLine(QPointF(x_start - 6, cy_chain), QPointF(x_end + 6, cy_chain))
        else:
            # Draw laser path along the actual 3D edge/orbit
            pen_line = QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 100), 1.0, Qt.SolidLine)
            painter.setPen(pen_line)
            path_pts = []
            for step in range(21):
                t_step = step / 20.0
                sx = x_start + span_w * t_step
                px, py, _ = self.get_chain_node_pos(t_step, sx, w, h, cx, cy, sz_outer, outer_projected, ax, ay, az)
                path_pts.append(QPointF(px, py))
            for i in range(len(path_pts) - 1):
                painter.drawLine(path_pts[i], path_pts[i+1])
        
        # Tech labels
        if edge_layout == "bottom" or not outer_projected or len(outer_projected) < 8:
            painter.setFont(create_font("Consolas", 5.0, bold=True))
            painter.setPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 90))
            painter.drawText(QRectF(x_start - 6, cy_chain - 14, span_w + 12, 10), Qt.AlignLeft, f"L3_{direction.upper()}_CHAIN")
            painter.drawText(QRectF(x_start - 6, cy_chain - 14, span_w + 12, 10), Qt.AlignRight, "STATUS: SYNCED")
            
        blocks = []
        
        if not anim_active:
            if direction == "ltr":
                for i in range(N):
                    is_new = (i == 0)
                    blocks.append({
                        "t": slots_t[i],
                        "height": parent.blockheight - i,
                        "alpha": 255 if is_new else 180,
                        "size": new_size if is_new else base_size,
                        "is_new": is_new,
                        "idx": i
                    })
            else: # "rtl", "ttb", "btt"
                for i in range(N):
                    is_new = (i == N - 1)
                    blocks.append({
                        "t": slots_t[i],
                        "height": parent.blockheight - (N - 1 - i),
                        "alpha": 255 if is_new else 180,
                        "size": new_size if is_new else base_size,
                        "is_new": is_new,
                        "idx": i
                    })
        else:
            slide_prog = min(1.0, progress / 0.5)
            slide_prog = 1.0 - math.pow(1.0 - slide_prog, 3) # Eased slide
            
            if direction == "ltr":
                # Slide right
                for i in range(1, N):
                    t = slots_t[i - 1] + dt * slide_prog
                    blocks.append({
                        "t": t,
                        "height": parent.blockheight - i,
                        "alpha": 180,
                        "size": base_size,
                        "idx": i
                    })
                t = slots_t[N - 1] + dt * slide_prog
                blocks.append({
                    "t": t,
                    "height": parent.blockheight - N,
                    "alpha": int(180 * (1.0 - slide_prog)),
                    "size": base_size,
                    "idx": N
                })
                
                # Entry of new block N at slot 0 (from the left)
                entry_start = 0.15
                entry_end = 0.8
                if progress >= entry_start:
                    entry_prog = min(1.0, (progress - entry_start) / (entry_end - entry_start))
                    entry_prog = 1.0 - math.pow(1.0 - entry_prog, 3)
                    
                    t = -0.25 + (slots_t[0] + 0.25) * entry_prog
                    blocks.append({
                        "t": t,
                        "height": parent.blockheight,
                        "alpha": int(255 * entry_prog),
                        "size": new_size,
                        "is_new": True,
                        "idx": 0
                    })
            else: # "rtl", "ttb", "btt"
                # Slide left
                for i in range(N - 1):
                    t = slots_t[i + 1] - dt * slide_prog
                    blocks.append({
                        "t": t,
                        "height": parent.blockheight - (N - 1 - i),
                        "alpha": 180,
                        "size": base_size,
                        "idx": i
                    })
                t = slots_t[0] - dt * slide_prog
                blocks.append({
                    "t": t,
                    "height": parent.blockheight - N,
                    "alpha": int(180 * (1.0 - slide_prog)),
                    "size": base_size,
                    "idx": N
                })
                
                # Entry of new block N at slot N-1 (either from right, top or bottom)
                entry_start = 0.15
                entry_end = 0.8
                if progress >= entry_start:
                    entry_prog = min(1.0, (progress - entry_start) / (entry_end - entry_start))
                    entry_prog = 1.0 - math.pow(1.0 - entry_prog, 3)
                    
                    t = 1.25 - 0.25 * entry_prog
                    blocks.append({
                        "t": t,
                        "height": parent.blockheight,
                        "alpha": int(255 * entry_prog),
                        "size": new_size,
                        "is_new": True,
                        "idx": N - 1
                    })
                    
        # Compute coordinates for all blocks
        for b in blocks:
            slots_x = x_start + span_w * b["t"]
            x, y, z = self.get_chain_node_pos(b["t"], slots_x, w, h, cx, cy, sz_outer, outer_projected, ax, ay, az)
            
            # Apply vertical entry override for new block
            if anim_active and b.get("is_new"):
                if direction == "ttb":
                    entry_prog = min(1.0, (progress - 0.15) / (0.8 - 0.15))
                    entry_prog = 1.0 - math.pow(1.0 - entry_prog, 3)
                    y = -base_size - 10 + (y + base_size + 10) * entry_prog
                elif direction == "btt":
                    entry_prog = min(1.0, (progress - 0.15) / (0.8 - 0.15))
                    entry_prog = 1.0 - math.pow(1.0 - entry_prog, 3)
                    y = h + base_size + 10 - (h + base_size + 10 - y) * entry_prog
                    
            b["x"] = x
            b["y"] = y
            b["z"] = z
            
        # Detect which block is hovered by mouse
        hovered_block = None
        if hasattr(self, "hover_pos") and self.hover_pos is not None:
            scale = parent.config.get("widget_scale_factor", 1.0) if (parent and hasattr(parent, "config")) else 1.0
            logical_hover = QPointF(self.hover_pos.x() / scale, self.hover_pos.y() / scale)
            
            for b in blocks:
                depth_factor = (b["z"] + sz_outer) / (2.0 * sz_outer) if (sz_outer and sz_outer > 0) else 0.5
                depth_factor = max(0.0, min(1.0, depth_factor))
                block_diff = parent.blockheight - b["height"]
                pulse_factor = 1.0 + 0.12 * math.sin(self.anim_frame * 0.08 + block_diff * 0.8)
                size_pulsed = max(3.0, b["size"] * (0.75 + 0.5 * depth_factor) * pulse_factor)
                
                dx = logical_hover.x() - b["x"]
                dy = logical_hover.y() - b["y"]
                if math.hypot(dx, dy) < max(14.0, size_pulsed * 1.6):
                    hovered_block = b
                    h_val = b["height"]
                    b_details = parent.block_details.get(h_val)
                    if not b_details:
                        sim_tx = 1800 + (h_val % 2200)
                        sim_size = 950000 + (h_val % 750000)
                        sim_weight = 2800000 + (h_val % 1195000)
                        sim_ver = 0x20000000 if (h_val % 5 != 0) else 0x20000010
                        b_details = {
                            "tx_count": sim_tx,
                            "size": sim_size,
                            "weight": sim_weight,
                            "version": sim_ver,
                            "is_estimated": True
                        }
                    hovered_block["details"] = b_details
                    break
            
        # Draw entry effects on new block if active
        if anim_active:
            for b in blocks:
                if b.get("is_new") and progress >= 0.15:
                    self.draw_chain_entry_effects(painter, progress, b["x"], b["y"], cy_chain, color_cube, color_core, color_highlight, style)
                    
            # Impact Burst Effect at the target slot
            if progress >= 0.78 and style in ("shockwave", "hybrid"):
                target_t = slots_t[0] if direction == "ltr" else slots_t[N - 1]
                target_sx = x_start + span_w * target_t
                impact_x, impact_y, _ = self.get_chain_node_pos(target_t, target_sx, w, h, cx, cy, sz_outer, outer_projected, ax, ay, az)
                impact_prog = (progress - 0.78) / (1.0 - 0.78)
                
                # Expanding rings
                painter.save()
                painter.setBrush(Qt.NoBrush)
                for r_idx in range(2):
                    r_radius = 4.0 + impact_prog * 18.0 - r_idx * 4.0
                    if r_radius > 0:
                        alpha = int(180 * (1.0 - impact_prog))
                        painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), alpha), 1.2))
                        painter.drawEllipse(QPointF(impact_x, impact_y), r_radius, r_radius * 0.5)
                painter.restore()
                
                # Sparks particles bursting out
                painter.save()
                painter.setPen(Qt.NoPen)
                num_sparks = 8
                for s_idx in range(num_sparks):
                    angle = (s_idx / float(num_sparks)) * 2.0 * math.pi + s_idx
                    dist = impact_prog * 25.0
                    sp_x = impact_x + dist * math.cos(angle)
                    sp_y = impact_y + dist * math.sin(angle) * 0.5
                    alpha = int(255 * (1.0 - impact_prog))
                    painter.setBrush(QBrush(QColor(color_highlight.red(), color_highlight.green(), color_highlight.blue(), alpha)))
                    painter.drawEllipse(QPointF(sp_x, sp_y), 1.2, 1.2)
                painter.restore()
                
        # Read rotation axis and direction config
        rot_axis = parent.config.get("chain_rot_axis", "xyz")
        rot_dir = parent.config.get("chain_rot_dir", "ccw")
        
        # Apply depth factor for sizing & alpha to create an awesome 3D perspective effect
        for b in blocks:
            depth_factor = (b["z"] + sz_outer) / (2.0 * sz_outer) if (sz_outer and sz_outer > 0) else 0.5
            depth_factor = max(0.0, min(1.0, depth_factor))
            
            b["size"] = max(3.0, b["size"] * (0.75 + 0.5 * depth_factor))
            b["alpha"] = int(b["alpha"] * (0.6 + 0.4 * depth_factor))
            
        # Draw all mini-cubes (sorted by depth to render background ones first!)
        blocks_sorted = sorted(blocks, key=lambda item: item["z"])
        
        for b in blocks_sorted:
            # Calculate rotation per block
            idx_val = b.get("idx", 0)
            rot_speed = 0.02
            base_angle = self.anim_frame * rot_speed
            
            if rot_dir == "cw":
                sign = -1.0
            elif rot_dir == "alternate":
                sign = 1.0 if (idx_val % 2 == 0) else -1.0
            else: # "ccw"
                sign = 1.0
                
            angle = base_angle * sign
            
            if rot_axis == "x":
                rx, ry, rz = angle, 0.0, 0.0
            elif rot_axis == "y":
                rx, ry, rz = 0.0, angle, 0.0
            elif rot_axis == "z":
                rx, ry, rz = 0.0, 0.0, angle
            else: # "xyz"
                rx, ry, rz = angle, angle * 0.75, angle * 0.5
                
            # Mix color based on block weight/congestion (holographic heat map)
            details = parent.block_details.get(b["height"])
            if not details:
                # Stable pseudo-random details based on block height
                h_seed = b["height"]
                sim_tx = 2000 + (h_seed % 2500)
                sim_size = 1000000 + (h_seed % 800000)
                sim_weight = 3000000 + (h_seed % 995000)
                details = {
                    "tx_count": sim_tx,
                    "size": sim_size,
                    "weight": sim_weight,
                    "is_estimated": True
                }
            
            # Gradient kolorów wzdłuż łańcucha (od color_highlight do color_cube)
            block_diff = parent.blockheight - b["height"]
            gradient_ratio = min(1.0, max(0.0, block_diff / float(N - 1))) if N > 1 else 0.0
            r_base = int(color_highlight.red() * (1.0 - gradient_ratio) + color_cube.red() * gradient_ratio)
            g_base = int(color_highlight.green() * (1.0 - gradient_ratio) + color_cube.green() * gradient_ratio)
            b_base = int(color_highlight.blue() * (1.0 - gradient_ratio) + color_cube.blue() * gradient_ratio)
            color_b = QColor(r_base, g_base, b_base)
            
            ratio = min(1.0, max(0.0, details["weight"] / 4000000.0))
            if ratio > 0.8:
                factor = (ratio - 0.8) / 0.2
                c_hot = QColor(255, 80, 0)
                r_base = int(r_base * (1.0 - factor) + c_hot.red() * factor)
                g_base = int(g_base * (1.0 - factor) + c_hot.green() * factor)
                b_base = int(b_base * (1.0 - factor) + c_hot.blue() * factor)
                color_b = QColor(r_base, g_base, b_base)

            # Opalizujące pulsowanie kolorów
            phase = self.anim_frame * 0.06 + block_diff * 0.8
            r_opal = int(color_b.red() + math.sin(phase) * 35)
            g_opal = int(color_b.green() + math.sin(phase + 2.0) * 35)
            b_opal = int(color_b.blue() + math.sin(phase + 4.0) * 35)
            color_b = QColor(max(0, min(255, r_opal)), max(0, min(255, g_opal)), max(0, min(255, b_opal)))
            
            # Opalizujące pulsowanie rozmiaru
            pulse_factor = 1.0 + 0.12 * math.sin(self.anim_frame * 0.08 + block_diff * 0.8)
            size_pulsed = max(3.0, b["size"] * pulse_factor)
            
            # Draw glowing interactive outline if hovered
            is_hovered = (hovered_block is not None and b["height"] == hovered_block["height"])
            if is_hovered:
                neon_theme = parent.config.get("glass_neon_theme", "veritas")
                halo_color = QColor(0, 255, 255) if neon_theme == "veritas" else color_cube
                self.draw_mini_cube(painter, b["x"], b["y"], size_pulsed + 3.0, rx + 0.05, ry - 0.05, rz + 0.02, halo_color, int(b["alpha"] * 0.85), filled=False)
                
            self.draw_mini_cube(painter, b["x"], b["y"], size_pulsed, rx, ry, rz, color_b, b["alpha"])
            
            # If full block, draw an extra outer holographic shield ring!
            if ratio > 0.92:
                self.draw_mini_cube(painter, b["x"], b["y"], size_pulsed + 1.8, rx + 0.1, ry - 0.1, rz + 0.05, QColor(255, 179, 0), int(b["alpha"] * 0.4), filled=False)
            
            # Draw block height above
            text = f"#{b['height']}"
            painter.setFont(create_font("Consolas", 4.8, bold=True))
            painter.setPen(QColor(255, 255, 255, b["alpha"]))
            fm = painter.fontMetrics()
            tw = fm.width(text)
            painter.drawText(int(b["x"] - tw / 2), int(b["y"] - b["size"] - 2), text)

            # Draw block age and stats below
            now = time.time()
            b_ts = parent.block_timestamps.get(b["height"])
            if b_ts:
                block_age = int(now - b_ts)
            else:
                closest_h = None
                for ch in parent.block_timestamps.keys():
                    if closest_h is None or abs(ch - b["height"]) < abs(closest_h - b["height"]):
                        closest_h = ch
                if closest_h is not None:
                    diff = closest_h - b["height"]
                    block_age = int(now - parent.block_timestamps[closest_h]) + diff * 600
                else:
                    base_time = getattr(parent, "current_block_received_time", None)
                    if base_time is None:
                        base_time = now
                    elapsed = int(now - base_time)
                    block_diff = parent.blockheight - b["height"]
                    block_age = elapsed + block_diff * 600
            
            block_age = max(0, block_age)
            age_m = block_age // 60
            if age_m < 60:
                age_str = f"{age_m}m"
            else:
                age_h = age_m // 60
                age_str = f"{age_h}h {age_m % 60}m"
                
            if b["height"] > parent.blockheight:
                age_str = "new"
                
            # Formatting stats
            size_mb = details["size"] / 1000000.0
            tx_k = f"{details['tx_count']}"
            if details["tx_count"] >= 1000:
                tx_k = f"{details['tx_count']/1000.0:.1f}k"
                
            line1 = f"⌛ {age_str}"
            line2 = f"⚡ {tx_k}"
            line3 = f"💾 {size_mb:.2f}M"
            
            text_y = int(b["y"] + b["size"] + 2)
            painter.setFont(create_font("Consolas", 4.0, bold=True))
            painter.setPen(QColor(color_core.red(), color_core.green(), color_core.blue(), int(b["alpha"] * 0.75)))
            
            fm_line = painter.fontMetrics()
            w_l1 = fm_line.width(line1)
            w_l2 = fm_line.width(line2)
            w_l3 = fm_line.width(line3)
            max_w = max(w_l1, w_l2, w_l3)
            
            # Draw lines
            painter.drawText(int(b["x"] - w_l1 / 2), text_y + 4, line1)
            painter.drawText(int(b["x"] - w_l2 / 2), text_y + 9, line2)
            painter.drawText(int(b["x"] - w_l3 / 2), text_y + 14, line3)
            
            # Draw tiny micro-HUD brackets around the text block
            bracket_color = QColor(color_core.red(), color_core.green(), color_core.blue(), int(b["alpha"] * 0.35))
            painter.setPen(QPen(bracket_color, 0.6))
            bx_left = int(b["x"] - max_w / 2 - 3)
            bx_right = int(b["x"] + max_w / 2 + 3)
            by_top = text_y
            by_bot = text_y + 16
            
            # Left bracket
            painter.drawLine(bx_left, by_top, bx_left - 2, by_top)
            painter.drawLine(bx_left - 2, by_top, bx_left - 2, by_bot)
            painter.drawLine(bx_left - 2, by_bot, bx_left, by_bot)
            
            # Right bracket
            painter.drawLine(bx_right, by_top, bx_right + 2, by_top)
            painter.drawLine(bx_right + 2, by_top, bx_right + 2, by_bot)
            painter.drawLine(bx_right + 2, by_bot, bx_right, by_bot)
            
        # Draw the cyberpunk tooltip on top if a block is hovered
        if hovered_block is not None:
            self.draw_cyber_tooltip(
                painter,
                hovered_block["x"],
                hovered_block["y"],
                hovered_block["height"],
                hovered_block["details"],
                w,
                h,
                color_cube,
                color_core,
                color_highlight
            )
            
        painter.restore()

    # ─────────────────────────────────────────────────────────────────
    # Block FX + cień HUD (sesja /7777)
    # ─────────────────────────────────────────────────────────────────
    # ── Frame ripples (sesja /7777): kręgi wody pod kursorem na rantcie ──
    def _frame_band_hit(self, pos, scale=None):
        """True gdy kursor jest na rantcie — pierścień wokół krawędzi płytki 3D
        (margines zewnętrzny 10 px + ramka wewnętrzna 16 px; rdzeń HUD wyłączony)."""
        parent = self.window()
        if not (parent and hasattr(parent, "config")):
            return False
        if parent.config.get("widget_template", "") != "3d_glass_plate":
            return False
        if scale is None:
            scale = float(parent.config.get("widget_scale_factor", 1.0) or 1.0) \
                * float(getattr(self, "hover_scale_current", 1.0) or 1.0)
        if scale <= 0:
            return False
        w, h = self.width(), self.height()
        x, y = pos.x(), pos.y()
        if not (0 <= x <= w and 0 <= y <= h):
            return False
        lx, ly = x / scale, y / scale
        pl, pt = 12.0, 12.0
        pr, pb = w - 32.0, h - 36.0
        if not (pl - 10.0 <= lx <= pr + 10.0 and pt - 10.0 <= ly <= pb + 10.0):
            return False
        in_core = (pl + 16.0 <= lx <= pr - 16.0 and pt + 16.0 <= ly <= pb - 16.0)
        return not in_core

    def _hud_shadow_cfg(self, parent):
        """Konfiguracja cienia napisów HUD lub None (wyłączony).
        sync_watermark=True → kolor/alfa dziedziczone z cienia watermarku."""
        if not parent.config.get("hud_text_shadow_enabled", False):
            return None
        style = str(parent.config.get("hud_text_shadow_style", "drop"))
        dist = float(parent.config.get("hud_text_shadow_distance", 2))
        ang = math.radians(float(parent.config.get("hud_text_shadow_angle", 135)) % 360.0)
        dx, dy = math.cos(ang) * dist, math.sin(ang) * dist
        sync = parent.config.get("hud_text_shadow_sync_watermark", True)
        alpha = int(255 * float(parent.config.get("hud_watermark_shadow_opacity", 80)) / 100.0) if sync else 170
        col_key = str(parent.config.get("hud_watermark_shadow_color", "black")) if sync else "black"
        if col_key == "theme":
            scol = QColor(self.window().get_theme_palette().get("hex_accent", "#000000"))
        elif col_key == "neon_cyan":
            scol = QColor(0, 212, 255)
        elif col_key in ("gold", "amber"):
            scol = QColor(245, 166, 35)
        elif col_key == "magenta":
            scol = QColor(255, 0, 127)
        elif str(col_key).startswith("#"):
            scol = QColor(str(col_key))
        else:
            scol = QColor(0, 0, 0)
        scol.setAlpha(max(20, min(255, alpha)))
        return (style, dx, dy, scol)

    def _draw_hud_text(self, painter, rect, flags, text, font, color, shadow):
        """Rysuje tekst HUD z cieniem wg konfiguracji (drop/glow/offset/outline)."""
        painter.setFont(font)
        if shadow is None:
            painter.setPen(color)
            painter.drawText(rect, flags, text)
            return
        style, dx, dy, scol = shadow
        if style == "glow":
            g = QColor(scol); g.setAlpha(int(scol.alpha() * 0.35))
            painter.setPen(g)
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                painter.drawText(rect.translated(dx + ox, dy + oy), flags, text)
        elif style == "outline":
            painter.setPen(scol)
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    if ox or oy:
                        painter.drawText(rect.translated(ox, oy), flags, text)
        elif style == "offset":
            s2 = QColor(scol); s2.setAlpha(int(scol.alpha() * 0.45))
            painter.setPen(s2)
            painter.drawText(rect.translated(dx * 2.0, dy * 2.0), flags, text)
            painter.setPen(scol)
            painter.drawText(rect.translated(dx, dy), flags, text)
        else:  # drop
            painter.setPen(scol)
            painter.drawText(rect.translated(dx, dy), flags, text)
        painter.setPen(color)
        painter.drawText(rect, flags, text)

    def _draw_source_mark(self, painter, x, y, src_key, age_s):
        """Ikona źródła skopiowana z dawnego napisu. Bez nazwy źródła."""
        glyph = {"node": "⚡", "electrum": "🔌", "public-api": "📚"}.get(src_key)
        if not glyph:
            return
        alpha = 120 if age_s > 120 else 235
        font = QFont("Segoe UI Emoji", 9)
        self._draw_hud_text(
            painter,
            QRectF(x, y - 3, 18, 16),
            Qt.AlignLeft | Qt.AlignVCenter,
            glyph,
            font,
            QColor(255, 255, 255, alpha),
            None,
        )

    def _paint_chain_source_mark(self, painter, parent, x, y, limit_x):
        data = getattr(parent, "pyblock_data", None) or {}
        src_key = str(data.get("data_source") or "")
        if src_key not in ("node", "electrum", "public-api"):
            return
        if x + 10 > limit_x:
            x = limit_x - 10
        stamped = float(data.get("data_source_at") or 0)
        age_s = max(0, int(time.time() - stamped)) if stamped else 0
        self._draw_source_mark(painter, x, y, src_key, age_s)

    # ── Sesja /8888 v2: KINOWY system efektów "znaleziono blok" ──
    def _paint_blockfx(self, painter, parent, display_rect, display_path, w, h):
        """Sesja /8888 v3: zoptymalizowane kinowe efekty (physics w tick,
        aberracja tylko main paths, cap particles/layers)."""
        if bfx is None:
            return
        fxmap = getattr(parent, "blockfx", None)
        if not fxmap:
            return
        now_ms = time.time() * 1000.0
        cfg = parent.config.config
        neon_theme = cfg.get("glass_neon_theme", "veritas")

        for key in ("a", "b"):
            st = fxmap.get(key)
            if not st or not st.get("active"):
                continue
            prog = bfx.fx_progress(now_ms, st["start"], st["duration_ms"])
            if prog >= 1.0:
                st["active"] = False
                continue
            data = st.get("data")
            if not data:
                continue
            if st.get("color_mode") == "chain":
                core = self._get_chain_color(cfg, f"chain_{key}_color",
                                             QColor(0, 212, 255) if key == "a" else QColor(245, 166, 35),
                                             neon_theme, is_chain_a=(key == "a"))
                glow = QColor(core)
                glow.setRed(min(255, glow.red() + 40))
                glow.setBlue(min(255, glow.blue() + 40))
                part = QColor(glow)
                flash_c = QColor(glow)
            else:
                pal = bfx.theme_palette(st["theme"])
                core = QColor(*pal["core"])
                glow = QColor(*pal["glow"])
                part = QColor(*pal["particles"])
                flash_c = QColor(*pal["flash"])

            shake_ms = data.get("shake_ms", 0)
            sdx, sdy = bfx.compute_shake(prog, shake_ms, now_ms, st["start"])

            painter.save()
            painter.setClipPath(display_path)
            painter.translate(sdx, sdy)

            sw, sh = st.get("data_size", (w, h))
            sx, sy = w / max(1.0, sw), h / max(1.0, sh)
            preset = data.get("preset", {})
            complexity = st.get("complexity", 3)

            # IMPACT FLASH
            flash_prog = min(1.0, prog / 0.15)
            if flash_prog < 1.0:
                flash_a = int(200 * (1.0 - flash_prog))
                flash_r = data.get("flash_r", h * 0.25) * (0.5 + flash_prog * 1.5)
                fg = QRadialGradient(w / 2, h * 0.1, flash_r)
                fg.setColorAt(0, QColor(flash_c.red(), flash_c.green(), flash_c.blue(), flash_a))
                fg.setColorAt(1, QColor(flash_c.red(), flash_c.green(), flash_c.blue(), 0))
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(fg))
                painter.drawEllipse(QPointF(w / 2, h * 0.1), flash_r, flash_r)

            # BŁYSKAWICE (aberracja tylko main paths, complexity >= 3)
            layers = min(3, max(1, int(preset.get("glow_layers", 2))))
            flick = int(preset.get("flicker", 0))
            flick_a = 1.0
            if flick:
                flick_a = 0.72 + 0.28 * abs(math.sin(now_ms * 0.021 * (1 + (int(now_ms) % max(1, flick)))))
            fade = 1.0 - 0.5 * prog
            do_chroma = complexity >= 3
            main_count = max(1, int(preset.get("main_paths", 1)))

            all_paths = data.get("paths", [])
            for pi, pts in enumerate(all_paths):
                path = QPainterPath()
                first = True
                for (px, py) in pts:
                    X, Y = px * sx, py * sy
                    if first:
                        path.moveTo(X, Y); first = False
                    else:
                        path.lineTo(X, Y)
                is_main = pi < main_count
                if do_chroma and is_main:
                    for off_x, ca_col, ca_a, ca_w in [
                        (2.0, QColor(255, 40, 40), 50, 3.5),
                        (-2.0, QColor(40, 200, 255), 50, 3.5),
                        (0.0, core, 235, 1.4),
                    ]:
                        c = QColor(ca_col)
                        c.setAlpha(int(ca_a * flick_a * fade))
                        painter.setPen(QPen(c, ca_w))
                        painter.setBrush(Qt.NoBrush)
                        painter.drawPath(path.translated(off_x, 0))
                else:
                    c = QColor(core)
                    c.setAlpha(int(180 * flick_a * fade))
                    painter.setPen(QPen(c, 1.2))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawPath(path)
                for gl_i in range(min(layers, 3)):
                    gl_w = 6.0 - gl_i * 1.5
                    gl_a = int([20, 45, 90][min(gl_i, 2)] * flick_a * fade)
                    gc = QColor(glow)
                    gc.setAlpha(max(0, min(255, gl_a)))
                    painter.setPen(QPen(gc, max(0.5, gl_w)))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawPath(path)

            # PĘKNIĘCIA
            if st["theme"] == "granite" and data.get("cracks") and prog < 0.4:
                crack_p = prog / 0.4
                painter.setPen(QPen(QColor(255, 255, 255, int(180 * (1 - crack_p))), 1.2))
                painter.setBrush(Qt.NoBrush)
                for crack_pts in data.get("cracks", []):
                    cp = QPainterPath()
                    first = True
                    for (px, py) in crack_pts:
                        X, Y = px * sx, py * sy
                        if first:
                            cp.moveTo(X, Y); first = False
                        else:
                            cp.lineTo(X, Y)
                    painter.drawPath(cp)

            # PARTICLES (tylko DRAW — physics w on_anim_tick)
            live = st.get("particles_live") or []
            painter.setPen(Qt.NoPen)
            for p in live[:60]:
                life_a = max(0.0, min(1.0, p["life"]))
                c = QColor(part)
                c.setAlpha(int(220 * life_a))
                if life_a > 0.7:
                    c = c.lighter(150)
                painter.setBrush(QBrush(c))
                sz = p["size"] * (0.5 + life_a * 0.5)
                painter.drawEllipse(QPointF(p["x"] * sx, p["y"] * sy), sz, sz)

            painter.restore()

    def _paint_granite_hardening(self, painter, parent, st, prog, display_rect, w, h):
        """Granit v2: pęknięcia radialne + crystallize + grawer."""
        if st.get("granite_img") is None:
            try:
                pil = bfx.generate_granite(int(max(60, w)), int(max(60, h)), st.get("variant", "grey"))
                img = QImage(pil.tobytes("raw", "RGBA"), pil.width, pil.height, QImage.Format_RGBA8888)
                st["granite_img"] = img.copy()
            except Exception as e:
                logging.error(f"[BlockFX] Granite texture error: {e}")
                st["active"] = False
                return
        gimg = st["granite_img"]
        harden = min(1.0, prog / 0.25)
        release = 0.0 if prog <= 0.72 else (prog - 0.72) / 0.28
        alpha = int(245 * harden * (1.0 - release))
        pixmap = QPixmap.fromImage(gimg)
        painter.setOpacity(max(0.0, min(1.0, alpha / 255.0)))
        painter.drawPixmap(display_rect, pixmap, QRectF(0, 0, pixmap.width(), pixmap.height()))
        painter.setOpacity(1.0)

        data = st.get("data")
        if data and data.get("cracks") and prog < 0.4:
            crack_p = prog / 0.4
            painter.setPen(QPen(QColor(255, 255, 255, int(200 * (1 - crack_p))), 1.5))
            painter.setBrush(Qt.NoBrush)
            sw, sh = st.get("data_size", (w, h))
            sx, sy = w / max(1.0, sw), h / max(1.0, sh)
            for crack_pts in data.get("cracks", []):
                cp = QPainterPath()
                first = True
                for (px, py) in crack_pts:
                    X, Y = px * sx, py * sy
                    if first:
                        cp.moveTo(X, Y); first = False
                    else:
                        cp.lineTo(X, Y)
                painter.drawPath(cp)

        if parent.config.get("granite_engrave_text", True):
            pal = bfx.granite_palette(st.get("variant", "grey"))
            dist = float(parent.config.get("hud_text_shadow_distance", 2)) + 1.0
            ang = float(parent.config.get("hud_text_shadow_angle", 135))
            dxl, dyl, dxd, dyd = bfx.engrave_offsets(ang, dist)
            font = create_font("Consolas", 6.5, bold=True)
            painter.setFont(font)
            y = display_rect.top() + 10
            items = parent.render_watermark_lines_with_meta()
            for line_num, line, _al in items[:6]:
                if not line:
                    continue
                base = QRectF(display_rect.left() + 10, y, display_rect.width() - 20, 11)
                if _line_scrolls(parent.config, line_num):
                    painter.setPen(QColor(16, 16, 18, 215))
                    _paint_ticker_line(painter, base, line)
                else:
                    painter.setPen(QColor(*pal["light"], 235))
                    painter.drawText(base.translated(dxl, dyl), int(Qt.AlignLeft | Qt.AlignVCenter), line)
                    painter.setPen(QColor(*pal["dark"], 235))
                    painter.drawText(base.translated(dxd, dyd), int(Qt.AlignLeft | Qt.AlignVCenter), line)
                    painter.setPen(QColor(16, 16, 18, 215))
                    painter.drawText(base, int(Qt.AlignLeft | Qt.AlignVCenter), line)
                y += 12


    def enterEvent(self, event):
        # Hover scale (sesja /7777): cel = max przy najechaniu
        parent = self.window()
        if parent and hasattr(parent, "config") and bfx is not None:
            if parent.config.get("hover_scale_enabled", False):
                self.hover_scale_target = float(parent.config.get("hover_scale_max", 1.2))
        super().enterEvent(event)

    def paintEvent(self, event):
        if getattr(self, "_in_paint", False):
            return
        parent = self.window()
        if not hasattr(parent, "config"):
            return

        tpl = parent.config.get("widget_template", "glass_shadow")

        # Manage ShaderOpenGLWidget visibility
        if hasattr(self, "shader_widget") and self.shader_widget:
            if tpl == "shader_cube":
                # Just draw transparent background for clean OpenGL display
                painter = QPainter(self)
                try:
                    painter.fillRect(self.rect(), Qt.transparent)
                finally:
                    if painter.isActive():
                        painter.end()
                return

        self._in_paint = True
        painter = QPainter(self)
        try:
            self._render_canvas(painter, parent, tpl)
        finally:
            _abp = getattr(self, "_active_plate_buf_painter", None)
            if _abp is not None:
                if _abp.isActive():
                    _abp.end()
                self._active_plate_buf_painter = None
            self._in_paint = False
            if painter.isActive():
                painter.end()

    def _render_canvas(self, painter, parent, tpl):
        # Projekcja kostki jest tylko w gałęzi 3d_cube. Inicjalizacja chroni
        # 3d_glass_plate / leftover _gel_recipe przed UnboundLocalError.
        outer_projected = None
        inner_projected = None
        faces = None
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        # Clear background to transparent to avoid X11/translucency smearing
        painter.save()
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.restore()
        
        scale = parent.config.get("widget_scale_factor", 1.0)
        painter.scale(scale, scale)
        
        phys_w = self.width()
        phys_h = self.height()
        w = phys_w / scale
        h = phys_h / scale
        wi = int(round(w))
        hi = int(round(h))
        
        family = parent.config.get("font_family", "Consolas")
        base_size = parent.config.get("base_font_size", 10)
        def get_scaled_font(orig_size, bold=False):
            scaled_size = max(5.0, float(orig_size) * float(base_size) / 10.0)
            return create_font(family, scaled_size, bold=bold)
            
        def draw_shadowed_text(p, x, y, text, font, color, anchor_rect=None, align_flags=None):
            p.save()
            p.setFont(font)
            off_x, off_y = 1, 1
            if anchor_rect is not None:
                p.setPen(QColor(0, 0, 0, 180))
                p.drawText(anchor_rect.translated(off_x, off_y), align_flags, text)
                p.setPen(color)
                p.drawText(anchor_rect, align_flags, text)
            else:
                p.setPen(QColor(0, 0, 0, 180))
                p.drawText(int(x + off_x), int(y + off_y), text)
                p.setPen(color)
                p.drawText(int(x), int(y), text)
            p.restore()
            
        # Grab shader texture if blend is active and template is 3d_cube or 3d_glass_plate
        shader_face_img = None
        blend_val = parent.config.get("cube_shader_blend", 0)
        if blend_val > 0 and tpl in ["3d_cube", "3d_glass_plate"] and hasattr(self, "shader_widget") and self.shader_widget and not getattr(self.shader_widget, "_plate_opaque_window", False):
            try:
                shader_img = self.shader_widget.grabFramebuffer()
                if not shader_img.isNull():
                    sw = shader_img.width()
                    sh = shader_img.height()
                    scale_val = parent.config.get("widget_scale_factor", 1.0) or 1.0
                    cube_scale = getattr(self, "cube_scale", 1.0)
                    pulse_bonus = 0.0
                    if getattr(self, 'cube_pulse_active', False):
                        progress = self.cube_pulse_frame / max(1, self.cube_pulse_duration)
                        pulse_bonus = 0.45 * math.sin(progress * math.pi)
                    sz_outer = 56.0 * (cube_scale + pulse_bonus)
                    face_sz = int(2.0 * sz_outer * scale_val)
                    face_sz = max(10, face_sz)
                    
                    crop_w = min(sw, face_sz)
                    crop_h = min(sh, face_sz)
                    crop_x = max(0, (sw - crop_w) // 2)
                    crop_y = max(0, (sh - crop_h) // 2)
                    shader_face_img = shader_img.copy(crop_x, crop_y, crop_w, crop_h)
                    if shader_face_img.width() != face_sz or shader_face_img.height() != face_sz:
                        shader_face_img = shader_face_img.scaled(face_sz, face_sz, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            except Exception as grab_err:
                logging.error(f"Error grabbing shader framebuffer: {grab_err}")

        cfg = parent.config.config
        shape = cfg.get("widget_shape", "rounded_rect")
        tpl = cfg.get("widget_template", "glass_shadow")
        radius = cfg.get("widget_corner_radius", 12)
        
        rect = QRectF(0, 0, w, h)
        bg_path = get_shape_path(rect, shape, radius)
        
        # 3D shadow for 3D glass plate (flat underneath — cached QImage to avoid 19 fillPath/frame)
        if tpl == "3d_glass_plate" and cfg.get("shadow_3d_enabled", True):
            # Subtle reactive tilt (20% of full mouse excursions)
            subtle_tilt_x = self.tilt_x * 0.18
            subtle_tilt_y = self.tilt_y * 0.18
            # Zwiększony offset dla lepszego efektu uniesienia (hovering)
            shadow_offset_x = 16 + subtle_tilt_x * 12
            shadow_offset_y = 20 + subtle_tilt_y * 12
            # Przesunięcie i rozmiar wewnętrzny dopasowane do obszernych marginesów (28, 24) i (w - 96, h - 96)
            # Zapewnia aksamitny, całkowicie nieucięty gradient cienia na wszystkich krawędziach
            pad_l = 28
            pad_t = 24
            plate_w = w - 96
            plate_h = h - 96
            if plate_w > 0 and plate_h > 0:
                _sh_pad = 40.0
                _sh_dpr = 1.0
                try:
                    _sh_dpr = max(1.0, float(painter.device().devicePixelRatioF()))
                except Exception:
                    _sh_dpr = 1.0
                _sh_scale = max(0.25, float(scale) * _sh_dpr)
                _sh_key = (round(plate_w, 1), round(plate_h, 1), shape, radius, round(_sh_scale, 3))
                if getattr(self, "_plate_shadow_cache_key", None) != _sh_key or getattr(self, "_plate_shadow_cache_img", None) is None:
                    _sh_w_px = max(1, int(math.ceil((plate_w + 2.0 * _sh_pad) * _sh_scale)))
                    _sh_h_px = max(1, int(math.ceil((plate_h + 2.0 * _sh_pad) * _sh_scale)))
                    _sh_img = QImage(_sh_w_px, _sh_h_px, QImage.Format_ARGB32_Premultiplied)
                    _sh_img.fill(0)
                    _sp = QPainter(_sh_img)
                    try:
                        _sp.setRenderHint(QPainter.Antialiasing, True)
                        _sp.scale(_sh_scale, _sh_scale)
                        _base_rect = QRectF(_sh_pad, _sh_pad, plate_w, plate_h)
                        for i in range(38, 0, -2):
                            factor = i / 38.0
                            alpha = int(9 * (1.0 - factor * factor))
                            if alpha <= 0:
                                continue
                            inflated_rect = _base_rect.adjusted(-i, -i, i, i)
                            shadow_path = get_shape_path(inflated_rect, shape, radius + i)
                            _sp.fillPath(shadow_path, QBrush(QColor(0, 0, 0, alpha)))
                    finally:
                        if _sp.isActive():
                            _sp.end()
                    self._plate_shadow_cache_key = _sh_key
                    self._plate_shadow_cache_img = _sh_img
                painter.drawImage(
                    QRectF(
                        pad_l + shadow_offset_x - _sh_pad,
                        pad_t + shadow_offset_y - _sh_pad,
                        plate_w + 2.0 * _sh_pad,
                        plate_h + 2.0 * _sh_pad,
                    ),
                    self._plate_shadow_cache_img,
                )
            
        if tpl == "cyberpunk":
            bg_brush = QBrush(QColor(10, 6, 18, 245))
            border_pen = QPen(QColor(255, 0, 255, 200), 1.5)
        elif tpl == "console":
            bg_brush = QBrush(QColor(5, 14, 5, 250))
            border_pen = QPen(QColor(51, 255, 51, 150), 1.2)
        elif tpl == "minimalist":
            bg_grad = QLinearGradient(0, 0, 0, h)
            bg_grad.setColorAt(0, QColor(25, 35, 50, 210))
            bg_grad.setColorAt(1, QColor(10, 15, 25, 230))
            bg_brush = QBrush(bg_grad)
            border_pen = QPen(QColor(255, 255, 255, 40), 1.0)
        elif tpl in ["glass_shadow", "3d_glass_plate", "3d_cube"]:
            bg_brush = QBrush(QColor(0, 0, 0, 0))
            border_pen = QPen(Qt.NoPen)
        else:
            bg_grad = QLinearGradient(0, 0, 0, h)
            bg_grad.setColorAt(0, QColor(30, 42, 60, 220))
            bg_grad.setColorAt(1, QColor(15, 22, 35, 240))
            bg_brush = QBrush(bg_grad)
            border_pen = QPen(QColor(255, 255, 255, 50), 1.0)
            
        painter.fillPath(bg_path, bg_brush)

        painter.setPen(border_pen)
        painter.drawPath(bg_path)
        
        # Draw dynamic glass/water ripples directly in logical coordinates (zero double-scaling, 60 FPS)
        if tpl == "glass_shadow" and cfg.get("water_ripples_enabled", True) and hasattr(self, "ripple_trail") and self.ripple_trail:
            self._draw_mouse_ripples(
                painter,
                bg_path,
                w,
                h,
                accent_color=QColor(0, 212, 255),
                opacity_scale=1.0,
                feather_edges=True,
            )
        
        tx = self.tilt_x
        ty = self.tilt_y
        dx1, dy1 = tx * 2, ty * 2
        dx2, dy2 = tx * 5, ty * 5
        dx3, dy3 = tx * 8, ty * 8
        
        if shape == "circle":
            self.draw_circular_layout(painter, parent, w, h, dx1, dy1, dx2, dy2, dx3, dy3)
            painter.end()
            return

        if tpl == "glass_shadow":
            text_color_str = cfg.get("text_color", "white")
            outline_color_str = cfg.get("outline_color", "#333333")
            text_color = QColor(text_color_str)
            outline_color = QColor(outline_color_str)
            should_inv = getattr(parent, "should_invert", None)
            if cfg.get("auto_color_inversion", False) and should_inv is not None and should_inv.is_set():
                text_color, outline_color = outline_color, text_color
            thickness = cfg.get("outline_thickness", 1)
            use_outline = cfg.get("use_outline", True)
            shadow_style = cfg.get("shadow_style", "outline")
            shadow_dir = cfg.get("shadow_direction", "down-right")
            
            def draw_tkinter_style_text(p, text, font, x, y, anchor_rect=None, align_flags=None):
                p.save()
                p.setFont(font)
                if use_outline and thickness > 0:
                    p.setPen(outline_color)
                    if shadow_style == "3d_offset":
                        ox, oy = (thickness, thickness) if shadow_dir == "down-right" else (-thickness, thickness) if shadow_dir == "down-left" else (thickness, -thickness) if shadow_dir == "up-right" else (-thickness, -thickness)
                        if anchor_rect is not None:
                            p.drawText(anchor_rect.translated(ox, oy), align_flags, text)
                        else:
                            p.drawText(int(x + ox), int(y + oy), text)
                    else:
                        for dx in range(-thickness, thickness + 1):
                            for dy in range(-thickness, thickness + 1):
                                if dx != 0 or dy != 0:
                                    if anchor_rect is not None:
                                        p.drawText(anchor_rect.translated(dx, dy), align_flags, text)
                                    else:
                                        p.drawText(int(x + dx), int(y + dy), text)
                p.setPen(text_color)
                if anchor_rect is not None:
                    p.drawText(anchor_rect, align_flags, text)
                else:
                    p.drawText(int(x), int(y), text)
                p.restore()

            wm_items = parent.render_watermark_lines_with_meta() if hasattr(parent, "render_watermark_lines_with_meta") else [(i+1, l, cfg.get(f"line_{i+1}_align", "left")) for i, l in enumerate(w_text.split('\n'))]
            
            # Setup font_main from config matching user choices
            font_main = create_font(family, base_size)
            if parent.config.get("font_weight") == "bold":
                font_main.setBold(True)
            if parent.config.get("font_slant") == "italic":
                font_main.setItalic(True)
                
            fm = QFontMetrics(font_main)
            line_height = fm.lineSpacing()
            padding = 5
            
            y_offset = padding
            for line_num, line, align in wm_items:
                align_flags = int(Qt.AlignTop)
                if align == "left":
                    align_flags |= Qt.AlignLeft
                elif align == "center":
                    align_flags |= Qt.AlignHCenter
                else:
                    align_flags |= Qt.AlignRight
                
                anchor_rect = QRectF(padding, y_offset, w - 2 * padding, line_height).translated(dx2, dy2)
                if _line_scrolls(cfg, line_num):
                    painter.save()
                    painter.setFont(font_main)
                    painter.setPen(text_color)
                    _paint_ticker_line(painter, anchor_rect, line)
                    painter.restore()
                else:
                    draw_tkinter_style_text(painter, line, font_main, 0, 0, anchor_rect=anchor_rect, align_flags=align_flags)
                y_offset += line_height

            ecm_val = parent.ecm_bar.value()
            ecm_text = f"ECM: {ecm_val}%"
            font_ecm = create_font("Consolas", 8, bold=True)
            if ecm_val >= 85: ecm_color_str = VERITAS_COLORS["cyan"]
            elif ecm_val >= 50: ecm_color_str = VERITAS_COLORS["gold"]
            else: ecm_color_str = VERITAS_COLORS["red_alert"]
            ecm_color = QColor(ecm_color_str)
            
            fm_ecm = QFontMetrics(font_ecm)
            ecm_w = fm_ecm.width(ecm_text)
            text_height = padding + len(wm_items) * line_height + padding
            
            anchor_ecm = QRectF(padding, text_height, w - 2 * padding, 14).translated(dx3, dy3)
            draw_tkinter_style_text(painter, ecm_text, font_ecm, 0, 0, anchor_rect=anchor_ecm, align_flags=int(Qt.AlignRight | Qt.AlignTop))
            
            dot_rect = QRectF(padding, text_height, w - 2 * padding - ecm_w - 8, 14).translated(dx3, dy3)
            if use_outline and thickness > 0:
                painter.save()
                painter.setFont(font_ecm)
                painter.setPen(outline_color)
                if shadow_style == "3d_offset":
                    ox, oy = (thickness, thickness) if shadow_dir == "down-right" else (-thickness, thickness) if shadow_dir == "down-left" else (thickness, -thickness) if shadow_dir == "up-right" else (-thickness, -thickness)
                    painter.drawText(dot_rect.translated(ox, oy), int(Qt.AlignRight | Qt.AlignTop), "●")
                else:
                    for dx in range(-thickness, thickness + 1):
                        for dy in range(-thickness, thickness + 1):
                            if dx != 0 or dy != 0:
                                painter.drawText(dot_rect.translated(dx, dy), int(Qt.AlignRight | Qt.AlignTop), "●")
                painter.restore()
                
            painter.save()
            painter.setFont(font_ecm)
            painter.setPen(ecm_color)
            painter.drawText(dot_rect, int(Qt.AlignRight | Qt.AlignTop), "●")
            painter.restore()
            
            data = parent.get_data_snapshot()
            has_data = isinstance(data.get("blockheight"), int)
            base_color_str = cfg.get("status_bar_color_ok", VERITAS_COLORS["gold"]) if has_data else cfg.get("status_bar_color_err", VERITAS_COLORS["red_alert"])
            base_color = QColor(base_color_str)
            
            pulse_factor = 0.7 + 0.3 * math.sin(self.anim_frame * 0.04)
            r = int(base_color.red() * pulse_factor)
            g = int(base_color.green() * pulse_factor)
            b = int(base_color.blue() * pulse_factor)
            pulsed_color = QColor(r, g, b)
            
            bar_rect = QRectF(0, text_height + 14, w, 3).translated(dx1, dy1)
            painter.fillRect(bar_rect, pulsed_color)

        elif tpl in ["3d_glass_plate", "3d_cube"]:
            # Dynamic Neon Palette selection
            neon_theme = cfg.get("glass_neon_theme", "veritas")
            if neon_theme == "cyberpunk":
                c_neon = QColor(255, 0, 255)       # Neon Magenta / Pink
                c_accent = QColor(0, 255, 255)     # Neon Cyan
                c_highlight = QColor(255, 255, 0)  # Neon Yellow
            elif neon_theme == "matrix":
                c_neon = QColor(57, 255, 20)       # Neon Lime Green
                c_accent = QColor(0, 255, 150)     # Bright Teal/Emerald
                c_highlight = QColor(150, 255, 0)  # Volt Yellow-Green
            elif neon_theme == "outrun":
                c_neon = QColor(255, 0, 127)       # Hot Pink
                c_accent = QColor(0, 230, 255)     # Electric Cyan
                c_highlight = QColor(255, 150, 0)  # Neon Orange
            elif neon_theme == "toxic":
                c_neon = QColor(204, 255, 0)       # Acid Lime Green
                c_accent = QColor(148, 0, 211)     # Electric Violet
                c_highlight = QColor(255, 0, 127)  # Hot Pink
            elif neon_theme == "icefire":
                c_neon = QColor(0, 191, 255)       # Deep Sky Ice Blue
                c_accent = QColor(255, 69, 0)      # Orange Red Fire
                c_highlight = QColor(186, 85, 211) # Medium Orchid Violet
            elif neon_theme == "bitcoin":
                c_neon = QColor(247, 147, 26)       # Bitcoin Orange
                c_accent = QColor(255, 184, 77)     # Light Amber Gold
                c_highlight = QColor(255, 238, 204)  # Warm White
            else:
                c_neon = QColor(0, 212, 255)       # Veritas Cyan
                c_accent = QColor(139, 92, 246)    # Veritas Purple
                c_highlight = QColor(245, 166, 35) # Gold
                
            text_color_str = cfg.get("text_color", "white")
            outline_color_str = cfg.get("outline_color", "#333333")
            text_color = QColor(text_color_str)
            outline_color = QColor(outline_color_str)
            
            # 1. Perspective Transform Matrix (Subtle dynamic tilt around plate center)
            outer_bg_path = bg_path
            pre_plate_xform = painter.transform()
            painter.save()
            subtle_tilt_x = self.tilt_x * 0.18
            subtle_tilt_y = self.tilt_y * 0.18
            m13 = -subtle_tilt_x * 0.0006
            m23 = -subtle_tilt_y * 0.0006
            transform = QTransform(1.0, 0.0, m13,
                                    0.0, 1.0, m23,
                                    0.0, 0.0, 1.0)
            pad_l = 28
            pad_t = 24
            plate_w = int(w) - 96
            plate_h = int(h) - 96
            plate_center_x = pad_l + plate_w / 2.0
            plate_center_y = pad_t + plate_h / 2.0
            transform.translate(plate_center_x, plate_center_y)
            tilt_depth = 1.0 + (abs(subtle_tilt_x) + abs(subtle_tilt_y)) * 0.015
            transform.scale(tilt_depth, tilt_depth)
            transform.translate(-plate_center_x, -plate_center_y)
            painter.setTransform(transform, True)
            
            # Translate painter to place the plate inside the generous shadow margin
            painter.translate(pad_l, pad_t)
            post_plate_xform = painter.transform()
            plate_xform_inv, _plate_inv_ok = post_plate_xform.inverted()
            if not _plate_inv_ok:
                plate_xform_inv = None
            w = plate_w
            h = plate_h

            # Fast 60 FPS projective tilt: render 3d_glass_plate in affine space onto a reusable
            # offscreen QImage (preserving Qt glyph cache & SIMD gradients), then project ONCE.
            _outer_painter = painter
            _plate_buf_painter = None
            _plate_buf_img = None
            _plate_bleed = 14.0
            if (
                tpl == "3d_glass_plate"
                and (abs(m13) > 1e-9 or abs(m23) > 1e-9)
                and plate_w > 0
                and plate_h > 0
            ):
                _pb_dpr = 1.0
                try:
                    _pb_dpr = max(1.0, float(_outer_painter.device().devicePixelRatioF()))
                except Exception:
                    _pb_dpr = 1.0
                _pb_scale = max(0.25, float(scale) * _pb_dpr)
                _pb_w_px = max(1, int(math.ceil((plate_w + 2.0 * _plate_bleed) * _pb_scale)))
                _pb_h_px = max(1, int(math.ceil((plate_h + 2.0 * _plate_bleed) * _pb_scale)))
                _buf = getattr(self, "_plate_tilt_buf", None)
                if _buf is None or _buf.width() != _pb_w_px or _buf.height() != _pb_h_px:
                    _buf = QImage(_pb_w_px, _pb_h_px, QImage.Format_ARGB32_Premultiplied)
                    self._plate_tilt_buf = _buf
                _buf.fill(0)
                _plate_buf_img = _buf
                _plate_buf_painter = QPainter(_plate_buf_img)
                self._active_plate_buf_painter = _plate_buf_painter
                _plate_buf_painter.setRenderHint(QPainter.Antialiasing, True)
                _plate_buf_painter.setRenderHint(QPainter.TextAntialiasing, True)
                _plate_buf_painter.scale(_pb_scale, _pb_scale)
                _plate_buf_painter.translate(_plate_bleed, _plate_bleed)
                painter = _plate_buf_painter
            
            # Redefine rect and bg_path for the inset coordinate system
            rect = QRectF(0, 0, w, h)
            bg_path = get_shape_path(rect, shape, radius)
            
            # Pobieramy intensywność tła HUD
            hud_intensity = cfg.get("hud_3d_plate_intensity", 100) / 100.0
            
            # 2 & 3. Multi-layered Neon Glow + Glass Substrate (cached QImage for 60 FPS)
            if tpl == "3d_glass_plate" and w > 0 and h > 0:
                _l1_pad = 10.0
                _l1_dpr = 1.0
                try:
                    _l1_dpr = max(1.0, float(_outer_painter.device().devicePixelRatioF()))
                except Exception:
                    _l1_dpr = 1.0
                _l1_scale = max(0.25, float(scale) * _l1_dpr)
                _l1_glow_on = bool(cfg.get("glass_neon_glow_enabled", True))
                _l1_key = (
                    w, h, shape, radius, round(hud_intensity, 3),
                    neon_theme, _l1_glow_on, round(_l1_scale, 3),
                )
                if getattr(self, "_plate_layer1_cache_key", None) != _l1_key or getattr(self, "_plate_layer1_cache_img", None) is None:
                    _l1_w_px = max(1, int(math.ceil((w + 2.0 * _l1_pad) * _l1_scale)))
                    _l1_h_px = max(1, int(math.ceil((h + 2.0 * _l1_pad) * _l1_scale)))
                    _l1_img = QImage(_l1_w_px, _l1_h_px, QImage.Format_ARGB32_Premultiplied)
                    _l1_img.fill(0)
                    _l1p = QPainter(_l1_img)
                    try:
                        _l1p.setRenderHint(QPainter.Antialiasing, True)
                        _l1p.scale(_l1_scale, _l1_scale)
                        _l1p.translate(_l1_pad, _l1_pad)
                        _l1p.setOpacity(hud_intensity)
                        if _l1_glow_on:
                            glow_color1 = QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 15)
                            _l1p.setPen(QPen(glow_color1, 8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                            _l1p.drawPath(bg_path)
                            glow_color2 = QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 35)
                            _l1p.setPen(QPen(glow_color2, 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                            _l1p.drawPath(bg_path)
                            glow_color3 = QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 75)
                            _l1p.setPen(QPen(glow_color3, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                            _l1p.drawPath(bg_path)
                        glass_grad = QLinearGradient(0, 0, w, h)
                        glass_grad.setColorAt(0, QColor(255, 255, 255, 32))
                        glass_grad.setColorAt(0.4, QColor(255, 255, 255, 12))
                        glass_grad.setColorAt(0.8, QColor(255, 255, 255, 6))
                        glass_grad.setColorAt(1.0, QColor(255, 255, 255, 22))
                        _l1p.fillPath(bg_path, QBrush(glass_grad))
                    finally:
                        if _l1p.isActive():
                            _l1p.end()
                    self._plate_layer1_cache_key = _l1_key
                    self._plate_layer1_cache_img = _l1_img
                painter.drawImage(
                    QRectF(-_l1_pad, -_l1_pad, w + 2.0 * _l1_pad, h + 2.0 * _l1_pad),
                    self._plate_layer1_cache_img,
                )
            
            # Concentric water ripple waves (living water effect on the plate surface)
            if tpl == "3d_glass_plate" and cfg.get("water_ripples_enabled", True):
                painter.save()
                painter.setOpacity(hud_intensity)
                painter.setClipPath(bg_path)
                
                # Concentric waves at two distinct nodes on the surface
                centers = [(w * 0.35, h * 0.45, 0), (w * 0.7, h * 0.55, 40)]
                for cx, cy, phase in centers:
                    # Ripple cycle is 300 frames long (~5 seconds at 60 FPS)
                    frame_cycle = (self.anim_frame + phase) % 300
                    for ring in range(3):
                        # Each ring is separated by 45 frames
                        ring_frame = (frame_cycle - ring * 45)
                        if ring_frame > 0:
                            t = ring_frame / 300.0
                            # Expand radius from 10 to 180 pixels
                            radius_val = 10 + t * 180
                            # Opacity rises then fades to 0
                            alpha = int(40 * (1.0 - t) * math.sin(t * math.pi))
                            if alpha > 0:
                                painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), alpha), 1.5))
                                painter.setBrush(Qt.NoBrush)
                                # Flattened ellipse for 3D perspective
                                painter.drawEllipse(QPointF(cx, cy), radius_val, radius_val * 0.6)
                            
                painter.restore()
            
            # 4. Draw High-Detail Microcircuitry traces (Z14) + selectable plate badges
            show_micro = cfg.get("glass_microcircuitry_enabled", True)
            show_clk = cfg.get("hud_show_clk_in", True)
            show_l3 = cfg.get("hud_show_l3_data", True)
            show_ots = cfg.get("hud_show_secure_ots", True)
            if tpl == "3d_glass_plate" and (show_micro or show_clk or show_l3 or show_ots):
                painter.save()
                painter.setOpacity(hud_intensity)
                pulse_alpha = int(45 + 30 * math.sin(self.anim_frame * 0.15))
                gold_alpha = int(130 + 50 * math.sin(self.anim_frame * 0.15 + 1.0))
                trace_pen = QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), pulse_alpha), 0.9)
                gold_brush = QBrush(QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), gold_alpha))
                font_micro = create_font("Consolas", 5, bold=True)

                if show_micro:
                    painter.setPen(trace_pen)
                    for offset in [0, 4, 8]:
                        painter.drawLine(30 + offset, 45, 50 + offset, 45)
                        painter.drawLine(50 + offset, 45, 65 + offset, 60)
                        painter.drawLine(65 + offset, 60, 65 + offset, 110)
                    painter.setBrush(gold_brush)
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(QRectF(30, 43, 3, 3))
                    painter.drawEllipse(34, 43, 3, 3)
                    painter.drawEllipse(38, 43, 3, 3)
                    painter.drawEllipse(65, 112, 3, 3)
                    painter.drawEllipse(69, 112, 3, 3)
                    painter.drawEllipse(73, 112, 3, 3)
                    painter.setPen(trace_pen)
                    for offset in [0, 4, 8]:
                        painter.drawLine(int(w - 20 - offset), 38, int(w - 40 - offset), 38)
                        painter.drawLine(int(w - 40 - offset), 38, int(w - 55 - offset), 52)
                        painter.drawLine(int(w - 55 - offset), 52, int(w - 55 - offset), 85)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(gold_brush)
                    painter.drawEllipse(QRectF(w - 22, 36, 3, 3))
                    painter.drawEllipse(QRectF(w - 26, 36, 3, 3))
                    painter.drawEllipse(QRectF(w - 30, 36, 3, 3))
                    painter.drawEllipse(QRectF(w - 57, 87, 3, 3))
                    painter.drawEllipse(QRectF(w - 61, 87, 3, 3))
                    painter.drawEllipse(QRectF(w - 65, 87, 3, 3))

                    # Żywe impulsy świetlne (pakiety danych) wędrujące po ścieżkach mikro-obwodów
                    if cfg.get("glass_atmosphere_mist_enabled", True):
                        pkt_t = (self.anim_frame * 0.024) % 1.0
                        for i_p, off_p in enumerate((0, 4, 8)):
                            u_p = (pkt_t + i_p * 0.31) % 1.0
                            # Lewa szyna: (30+off,45) -> (50+off,45) -> (65+off,60) -> (65+off,110)
                            if u_p < 0.25:
                                f_s = u_p / 0.25
                                px_l, py_l = 30.0 + off_p + 20.0 * f_s, 45.0
                            elif u_p < 0.50:
                                f_s = (u_p - 0.25) / 0.25
                                px_l, py_l = 50.0 + off_p + 15.0 * f_s, 45.0 + 15.0 * f_s
                            else:
                                f_s = (u_p - 0.50) / 0.50
                                px_l, py_l = 65.0 + off_p, 60.0 + 50.0 * f_s
                            painter.setBrush(QBrush(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 110)))
                            painter.drawEllipse(QPointF(px_l, py_l), 2.8, 2.8)
                            painter.setBrush(QBrush(QColor(255, 255, 255, 230)))
                            painter.drawEllipse(QPointF(px_l, py_l), 1.05, 1.05)

                            # Prawa szyna: (w-20-off,38) -> (w-40-off,38) -> (w-55-off,52) -> (w-55-off,85)
                            u_r = (pkt_t + 0.5 + i_p * 0.29) % 1.0
                            if u_r < 0.28:
                                f_r = u_r / 0.28
                                px_r, py_r = (w - 20.0 - off_p) - 20.0 * f_r, 38.0
                            elif u_r < 0.56:
                                f_r = (u_r - 0.28) / 0.28
                                px_r, py_r = (w - 40.0 - off_p) - 15.0 * f_r, 38.0 + 14.0 * f_r
                            else:
                                f_r = (u_r - 0.56) / 0.44
                                px_r, py_r = (w - 55.0 - off_p), 52.0 + 33.0 * f_r
                            painter.setBrush(QBrush(QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), 110)))
                            painter.drawEllipse(QPointF(px_r, py_r), 2.6, 2.6)
                            painter.setBrush(QBrush(QColor(255, 252, 235, 230)))
                            painter.drawEllipse(QPointF(px_r, py_r), 1.0, 1.0)

                painter.setFont(font_micro)
                painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 140))
                if show_clk:
                    painter.drawText(30, 39, _hud_t("hud.plate_clk_in", "CLK_IN"))
                if show_l3:
                    painter.drawText(int(w - 58), 35, _hud_t("hud.plate_l3_data", "L3_DATA"))
                    painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 100), 0.7))
                    painter.drawLine(int(w - 60), 27, int(w - 60), 37)
                    painter.drawLine(int(w - 60), 27, int(w - 55), 27)
                    painter.drawLine(int(w - 28), 27, int(w - 24), 27)
                    painter.drawLine(int(w - 24), 27, int(w - 24), 37)

                if show_ots:
                    chip_rect = QRectF(35, h - 52, 14, 10)
                    painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 80), 1))
                    painter.setBrush(QBrush(QColor(6, 12, 24, 210)))
                    painter.drawRect(chip_rect)
                    painter.setPen(QPen(QColor(255, 255, 255, 120), 0.8))
                    for py in range(int(chip_rect.top() + 2), int(chip_rect.bottom() - 1), 3):
                        painter.drawLine(int(chip_rect.left() - 3), py, int(chip_rect.left()), py)
                        painter.drawLine(int(chip_rect.right()), py, int(chip_rect.right() + 3), py)
                    painter.setPen(trace_pen)
                    painter.drawLine(int(chip_rect.right() + 3), int(chip_rect.top() + 5), 85, int(chip_rect.top() + 5))
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(gold_brush)
                    painter.drawEllipse(QRectF(85, chip_rect.top() + 4, 3, 3))
                    painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 110))
                    painter.setFont(font_micro)
                    painter.drawText(35, int(h - 56), _hud_t("hud.plate_secure_ots", "SECURE_OTS"))

                painter.restore()
                
            # 5 & 6. Tech Grid + Beveled Frame Border + Embedded Digital Display Panel + LCD Grid
            display_rect = QRectF(18, 22, w - 36, h - 44)
            display_path = QPainterPath()
            display_path.addRoundedRect(display_rect, 6, 6)

            _shader_bg_live = (
                tpl == "3d_glass_plate"
                and bool(cfg.get("glass_plate_shader_bg_enabled", False))
                and shader_frame_has_ink(getattr(self, "_cached_shader_bg_img", None))
            )

            if tpl == "3d_glass_plate" and not _shader_bg_live and w > 0 and h > 0:
                _l2_dpr = 1.0
                try:
                    _l2_dpr = max(1.0, float(_outer_painter.device().devicePixelRatioF()))
                except Exception:
                    _l2_dpr = 1.0
                _l2_scale = max(0.25, float(scale) * _l2_dpr)
                _l2_grid_on = bool(cfg.get("glass_tech_grid_enabled", True))
                _l2_key = (
                    w, h, shape, radius, round(hud_intensity, 3),
                    neon_theme, _l2_grid_on, round(_l2_scale, 3),
                )
                if getattr(self, "_plate_layer2_cache_key", None) != _l2_key or getattr(self, "_plate_layer2_cache_img", None) is None:
                    _l2_w_px = max(1, int(math.ceil(w * _l2_scale)))
                    _l2_h_px = max(1, int(math.ceil(h * _l2_scale)))
                    _l2_img = QImage(_l2_w_px, _l2_h_px, QImage.Format_ARGB32_Premultiplied)
                    _l2_img.fill(0)
                    _l2p = QPainter(_l2_img)
                    try:
                        _l2p.setRenderHint(QPainter.Antialiasing, True)
                        _l2p.scale(_l2_scale, _l2_scale)
                        if _l2_grid_on:
                            _l2p.save()
                            _l2p.setOpacity(hud_intensity)
                            _l2p.setPen(QPen(QColor(255, 255, 255, 10), 0.5))
                            for x_grid in range(35, int(w), 35):
                                _l2p.drawLine(x_grid, 20, x_grid, int(h - 20))
                            for y_grid in range(25, int(h), 25):
                                _l2p.drawLine(20, y_grid, int(w - 20), y_grid)
                            _l2p.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 70), 0.8))
                            for ix, iy in [(70, 75), (w - 70, 75), (70, h - 75), (w - 70, h - 75)]:
                                _l2p.drawLine(int(ix - 4), int(iy), int(ix + 4), int(iy))
                                _l2p.drawLine(int(ix), int(iy - 4), int(ix), int(iy + 4))
                            _l2p.setPen(QPen(QColor(255, 255, 255, 45), 0.5))
                            for tx in range(25, int(w - 25), 10):
                                _l2p.drawLine(tx, 5, tx, 8)
                                _l2p.drawLine(tx, int(h - 8), tx, int(h - 5))
                            for ty in range(20, int(h - 20), 10):
                                _l2p.drawLine(5, ty, 8, ty)
                                _l2p.drawLine(int(w - 8), ty, int(w - 5), ty)
                            _l2p.restore()

                        _l2p.save()
                        _l2p.setOpacity(hud_intensity)
                        border_grad = QLinearGradient(0, 0, w, h)
                        border_grad.setColorAt(0, QColor(255, 255, 255, 180))
                        border_grad.setColorAt(0.3, QColor(255, 255, 255, 50))
                        border_grad.setColorAt(0.6, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 100))
                        border_grad.setColorAt(0.8, QColor(255, 255, 255, 40))
                        border_grad.setColorAt(1.0, QColor(255, 255, 255, 130))
                        _l2p.setPen(QPen(border_grad, 1.8))
                        _l2p.drawPath(bg_path)
                        _l2p.restore()

                        screen_grad = QLinearGradient(0, 22, 0, h - 22)
                        screen_grad.setColorAt(0, QColor(6, 12, 24, 235))
                        screen_grad.setColorAt(1, QColor(12, 24, 45, 245))
                        _l2p.fillPath(display_path, QBrush(screen_grad))

                        _l2p.save()
                        _l2p.setOpacity(hud_intensity)
                        screen_border = QLinearGradient(0, 22, w, h - 22)
                        screen_border.setColorAt(0, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 180))
                        screen_border.setColorAt(0.5, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 120))
                        screen_border.setColorAt(1, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 180))
                        _l2p.setPen(QPen(screen_border, 1.2))
                        _l2p.drawPath(display_path)
                        _l2p.setClipPath(display_path)
                        _l2p.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 15), 0.5))
                        for gy in range(25, int(h - 22), 8):
                            _l2p.drawLine(18, gy, int(w - 18), gy)
                        _l2p.restore()
                    finally:
                        if _l2p.isActive():
                            _l2p.end()
                    self._plate_layer2_cache_key = _l2_key
                    self._plate_layer2_cache_img = _l2_img
                painter.drawImage(QRectF(0, 0, w, h), self._plate_layer2_cache_img)
            elif tpl == "3d_glass_plate":
                if cfg.get("glass_tech_grid_enabled", True):
                    painter.save()
                    painter.setOpacity(hud_intensity)
                    painter.setPen(QPen(QColor(255, 255, 255, 10), 0.5))
                    for x_grid in range(35, int(w), 35):
                        painter.drawLine(x_grid, 20, x_grid, int(h - 20))
                    for y_grid in range(25, int(h), 25):
                        painter.drawLine(20, y_grid, int(w - 20), y_grid)
                    painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 70), 0.8))
                    for ix, iy in [(70, 75), (w - 70, 75), (70, h - 75), (w - 70, h - 75)]:
                        painter.drawLine(int(ix - 4), int(iy), int(ix + 4), int(iy))
                        painter.drawLine(int(ix), int(iy - 4), int(ix), int(iy + 4))
                    painter.setPen(QPen(QColor(255, 255, 255, 45), 0.5))
                    for tx in range(25, int(w - 25), 10):
                        painter.drawLine(tx, 5, tx, 8)
                        painter.drawLine(tx, int(h - 8), tx, int(h - 5))
                    for ty in range(20, int(h - 20), 10):
                        painter.drawLine(5, ty, 8, ty)
                        painter.drawLine(int(w - 8), ty, int(w - 5), ty)
                    painter.restore()

                painter.save()
                painter.setOpacity(hud_intensity)
                border_grad = QLinearGradient(0, 0, w, h)
                border_grad.setColorAt(0, QColor(255, 255, 255, 180))
                border_grad.setColorAt(0.3, QColor(255, 255, 255, 50))
                border_grad.setColorAt(0.6, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 100))
                border_grad.setColorAt(0.8, QColor(255, 255, 255, 40))
                border_grad.setColorAt(1.0, QColor(255, 255, 255, 130))
                painter.setPen(QPen(border_grad, 1.8))
                painter.drawPath(bg_path)
                painter.restore()

                screen_grad = QLinearGradient(0, 22, 0, h - 22)
                screen_grad.setColorAt(0, QColor(6, 12, 24, 235))
                screen_grad.setColorAt(1, QColor(12, 24, 45, 245))
                painter.fillPath(display_path, QBrush(screen_grad))
                shader_img = getattr(self, "_cached_shader_bg_img", None)
                if shader_frame_has_ink(shader_img):
                    painter.save()
                    painter.setClipPath(display_path)
                    op_pct = int(cfg.get("glass_plate_shader_opacity", 40))
                    op_pct = max(op_pct, 82)
                    painter.setOpacity(max(0.05, min(1.0, op_pct / 100.0)))
                    painter.drawImage(display_rect, shader_img)
                    painter.restore()

                painter.save()
                painter.setOpacity(hud_intensity)
                screen_border = QLinearGradient(0, 22, w, h - 22)
                screen_border.setColorAt(0, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 180))
                screen_border.setColorAt(0.5, QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 120))
                screen_border.setColorAt(1, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 180))
                painter.setPen(QPen(screen_border, 1.2))
                painter.drawPath(display_path)
                painter.setClipPath(display_path)
                painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 15), 0.5))
                for gy in range(25, int(h - 22), 8):
                    painter.drawLine(18, gy, int(w - 18), gy)
                painter.restore()

            # Matrix digital rain + CRT scanline inside display panel
            if tpl == "3d_glass_plate":
                painter.save()
                painter.setOpacity(hud_intensity)
                painter.setClipPath(display_path)
                    
                # MATRIX DIGITAL RAIN (Background Ambient Stream)
                if cfg.get("crt_scanlines_enabled", True) and hasattr(self, "matrix_streams") and self.matrix_streams:
                    painter.setFont(create_font("Consolas", 6, bold=True))
                    for stream in self.matrix_streams:
                        col_x = stream["x"]
                        if 22 <= col_x <= w - 22:
                            y_pos = stream["y"]
                            for char_idx, char in enumerate(stream["chars"]):
                                char_y = y_pos - char_idx * 10
                                if 24 <= char_y <= h - 36:
                                    if char_idx == 0:
                                        alpha = 110
                                        color = QColor(255, 255, 255, alpha)
                                    else:
                                        alpha = int(max(0, 90 * (1.0 - char_idx / stream["length"])))
                                        color = QColor(c_neon.red(), c_neon.green(), c_neon.blue(), int(alpha * 0.22))
                                    
                                    if alpha > 0:
                                        painter.setPen(color)
                                        painter.drawText(int(col_x), int(char_y), char)
                
                # Animated sweeping CRT scanline (60 FPS smooth)
                if cfg.get("crt_scanlines_enabled", True):
                    painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 10 if (self.anim_frame % 2 == 0) else 18), 1.2))
                    scanline_y = (self.anim_frame * 0.6) % int(display_rect.height()) + 22
                    painter.drawLine(18, int(scanline_y), int(w - 18), int(scanline_y))
                painter.restore()

                # Interactive mouse water ripples on 3D Glass Plate (exact cursor mapping, clipped to plate glass, below HUD text)
                if cfg.get("water_ripples_enabled", True) and hasattr(self, "ripple_trail") and self.ripple_trail:
                    self._draw_mouse_ripples(
                        painter,
                        bg_path,
                        w,
                        h,
                        accent_color=c_neon,
                        pre_xform=pre_plate_xform,
                        plate_xform_inv=plate_xform_inv,
                        opacity_scale=0.92 * max(0.45, hud_intensity),
                        feather_edges=False,
                    )

                # Unosząca się mgiełka atmosferyczna, kaustyki szkła, zawieszone iskry i detale optyczne 3D HUD
                if cfg.get("glass_atmosphere_mist_enabled", True):
                    _mist_energy = 0.0
                    try:
                        ae = getattr(parent, "audio_engine", None)
                        if ae is not None and hasattr(ae, "get_audio_energy"):
                            _mist_energy = float(ae.get_audio_energy() or 0.0)
                        elif ae is not None and getattr(ae, "u_waveform", None) is not None:
                            wf = ae.u_waveform
                            if len(wf) > 0:
                                _mist_energy = min(1.0, float(max(abs(float(v)) for v in wf[:64])) * 1.4)
                    except Exception:
                        _mist_energy = 0.0
                    self._paint_hud_atmospheric_mist(
                        painter,
                        display_rect,
                        display_path,
                        c_neon=c_neon,
                        c_accent=c_accent,
                        c_highlight=c_highlight,
                        hud_intensity=hud_intensity,
                        audio_energy=_mist_energy,
                    )
                    self._paint_hud_optical_details(
                        painter,
                        display_rect,
                        display_path,
                        c_neon=c_neon,
                        c_accent=c_accent,
                        c_highlight=c_highlight,
                        hud_intensity=hud_intensity,
                    )
            

            # Dynamic LED Indicators setup
            show_leds = (tpl == "3d_glass_plate") and cfg.get("hud_show_leds", True)
            is_offline = getattr(parent, 'is_offline', False) if parent else False
            sync_glow = int(140 + 110 * math.sin(self.anim_frame * 0.06))
            
            if neon_theme == "cyberpunk":
                g_r, g_g, g_b = 0, 255, 255
                o_r, o_g, o_b = 255, 0, 255
            elif neon_theme == "matrix":
                g_r, g_g, g_b = 57, 255, 20
                o_r, o_g, o_b = 0, 255, 150
            elif neon_theme == "outrun":
                g_r, g_g, g_b = 255, 150, 0
                o_r, o_g, o_b = 255, 0, 127
            elif neon_theme == "toxic":
                g_r, g_g, g_b = 204, 255, 0
                o_r, o_g, o_b = 255, 0, 127
            elif neon_theme == "icefire":
                g_r, g_g, g_b = 0, 191, 255
                o_r, o_g, o_b = 255, 69, 0
            elif neon_theme == "bitcoin":
                g_r, g_g, g_b = 247, 147, 26
                o_r, o_g, o_b = 255, 204, 0
            else: # veritas
                g_r, g_g, g_b = 46, 204, 113
                o_r, o_g, o_b = 245, 166, 35
            
            # Override SYNC LED to yellow when offline
            if is_offline:
                g_r, g_g, g_b = 255, 200, 0  # Żółty — tryb offline
            
            led_green = QColor(g_r, g_g, g_b, sync_glow)
            led_green_border = QColor(g_r, g_g, g_b, 200)
            
            # Orange/Magenta "ACT" LED: flashes quickly when active, or pulses
            seal_glow = int(140 + 110 * math.sin(self.anim_frame * 0.2))
            led_orange = QColor(o_r, o_g, o_b, seal_glow)
            led_orange_border = QColor(o_r, o_g, o_b, 200)
                
            # 7. Draw Display Text metrics / Cube Shader
            if tpl == "3d_glass_plate":
                painter.save()
                painter.setClipPath(display_path)

                font_block = create_font("Consolas", 8.8, bold=True)
                font_item = create_font("Consolas", 7.2, bold=True)
                font_data = create_font("Consolas", 6.8)
                font_small = create_font("Consolas", 5.5, bold=True)
                font_weather_big = create_font("Consolas", 9.5, bold=True)
                
                # 1. Header Bar: Title, LEDs, Swatch Time, Mode Toggles
                title_text = _hud_t("hud.plate_title", "🔱 VERITAS L3")
                metrics_title = QFontMetrics(font_small)
                title_w = metrics_title.horizontalAdvance(title_text)
                x_title_start = display_rect.left() + 6
                
                painter.setFont(font_small)
                painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 230))
                rect_title = QRectF(x_title_start, display_rect.top() + 6, title_w + 4, 14)
                painter.drawText(rect_title, Qt.AlignLeft | Qt.AlignVCenter, title_text)
                
                # Header Right: Swatch Beats (e.g. "@528")
                beats_val = parent._get_swatch_time() if cfg.get("hud_show_swatch", True) else ""
                beats_text = f"{beats_val}" if beats_val else ""
                if beats_text:
                    painter.setFont(font_small)
                    painter.setPen(QColor(c_accent.red(), c_accent.green(), c_accent.blue(), 230))
                    rect_beats = QRectF(display_rect.right() - 58, display_rect.top() + 6, 52, 14)
                    painter.drawText(rect_beats, Qt.AlignRight | Qt.AlignVCenter, beats_text)
                
                # Header Center: LEDs (SYNC, ACT, EQ Toggle, 3D Visualizer Mode)
                if show_leds:
                    led_y = display_rect.top() + 11
                    text_y_top = int(display_rect.top() + 6)
                    
                    # SYNC LED
                    led_x1 = x_title_start + title_w + 10
                    painter.setPen(QPen(led_green_border, 1))
                    painter.setBrush(QBrush(led_green))
                    painter.drawEllipse(QRectF(led_x1, led_y, 4, 4))
                    painter.setPen(QColor(220, 225, 235, 200))
                    painter.setFont(create_font("Consolas", 5.5, bold=True))
                    painter.drawText(QRect(int(led_x1 + 6), text_y_top, 22, 14), Qt.AlignLeft | Qt.AlignVCenter, _hud_t("hud.led_sync", "SYNC"))
                    
                    # ACT LED
                    led_x2 = led_x1 + 30
                    painter.setPen(QPen(led_orange_border, 1))
                    painter.setBrush(QBrush(led_orange))
                    painter.drawEllipse(QRectF(led_x2, led_y, 4, 4))
                    painter.setPen(QColor(220, 225, 235, 200))
                    painter.drawText(QRect(int(led_x2 + 6), text_y_top, 20, 14), Qt.AlignLeft | Qt.AlignVCenter, _hud_t("hud.led_act", "ACT"))

                    # Spectrum Visual Mode LED Switch (Clickable directly on widget)
                    spec_mode = cfg.get("spectrum_visual_mode", "wave")
                    audio_on = cfg.get("audio_reactive_enabled", True)
                    if not audio_on:
                        spec_mode = "off"
                        
                    led_x3 = led_x2 + 28
                    hover_op = self.button_hover_opacity.get("spectrum_mode_toggle", 0.0)
                    if hover_op == 0.0:
                        hover_op = self.button_hover_opacity.get("audio_toggle", 0.0)
                    
                    if spec_mode == "wave":
                        mode_label = _hud_t("hud.mode_wave", "WAVE")
                        m_led_col = QColor(0, 212, 255, sync_glow)
                        m_led_border = QColor(0, 212, 255, 230)
                        m_text_col = QColor(0, 255, 255)
                    elif spec_mode == "bars":
                        mode_label = _hud_t("hud.mode_bars", "BARS")
                        m_led_col = QColor(255, 180, 0, sync_glow)
                        m_led_border = QColor(255, 180, 0, 230)
                        m_text_col = QColor(255, 200, 50)
                    else: # off
                        mode_label = _hud_t("hud.mode_off", "OFF")
                        m_led_col = QColor(90, 100, 115, 120)
                        m_led_border = QColor(70, 80, 95, 150)
                        m_text_col = QColor(130, 140, 155)

                    # Pill highlight when hovered
                    if hover_op > 0:
                        btn_mode_rect = QRectF(led_x3 - 2, text_y_top - 1, 32, 16)
                        painter.setPen(QPen(QColor(m_led_border.red(), m_led_border.green(), m_led_border.blue(), int(120 * hover_op)), 1))
                        painter.setBrush(QBrush(QColor(m_led_border.red(), m_led_border.green(), m_led_border.blue(), int(30 * hover_op))))
                        painter.drawRoundedRect(btn_mode_rect, 3, 3)

                    painter.setPen(QPen(m_led_border, 1))
                    painter.setBrush(QBrush(m_led_col))
                    painter.drawEllipse(QRectF(led_x3, led_y, 4, 4))
                    painter.setPen(m_text_col)
                    painter.setFont(create_font("Consolas", 5.5, bold=True))
                    painter.drawText(QRect(int(led_x3 + 6), text_y_top, 26, 14), Qt.AlignLeft | Qt.AlignVCenter, mode_label)

                    # 3D Visualizer Mode Switcher (LCD / BG GFX / DUAL 3D) directly on widget header where arrow points
                    v_mode = cfg.get("glass_plate_visual_mode", "classic")
                    if cfg.get("glass_plate_dual_companion", False):
                        v_mode = "dual_3d"
                    elif cfg.get("glass_plate_shader_bg_enabled", False):
                        v_mode = "shader_bg"
                    else:
                        v_mode = "classic"
                        
                    led_x4 = led_x3 + 34
                    hover_v_op = self.button_hover_opacity.get("plate_visual_mode_toggle", 0.0)
                    
                    if v_mode == "shader_bg":
                        v_label = _hud_t("hud.mode_bg_gfx", "BG GFX")
                        v_led_col = QColor(255, 0, 128, sync_glow)
                        v_led_border = QColor(255, 0, 128, 230)
                        v_text_col = QColor(255, 120, 200)
                    elif v_mode == "dual_3d":
                        v_label = _hud_t("hud.mode_dual_3d", "DUAL 3D")
                        v_led_col = QColor(57, 255, 20, sync_glow)
                        v_led_border = QColor(57, 255, 20, 230)
                        v_text_col = QColor(100, 255, 150)
                    else: # classic
                        v_label = _hud_t("hud.mode_lcd", "LCD")
                        v_led_col = QColor(0, 212, 255, sync_glow)
                        v_led_border = QColor(0, 212, 255, 230)
                        v_text_col = QColor(0, 240, 255)
                        
                    if hover_v_op > 0:
                        btn_v_rect = QRectF(led_x4 - 2, text_y_top - 1, 44, 16)
                        painter.setPen(QPen(QColor(v_led_border.red(), v_led_border.green(), v_led_border.blue(), int(130 * hover_v_op)), 1))
                        painter.setBrush(QBrush(QColor(v_led_border.red(), v_led_border.green(), v_led_border.blue(), int(35 * hover_v_op))))
                        painter.drawRoundedRect(btn_v_rect, 3, 3)

                    painter.setPen(QPen(v_led_border, 1))
                    painter.setBrush(QBrush(v_led_col))
                    painter.drawEllipse(QRectF(led_x4, led_y, 4, 4))
                    painter.setPen(v_text_col)
                    painter.setFont(create_font("Consolas", 5.5, bold=True))
                    painter.drawText(QRect(int(led_x4 + 6), text_y_top, 38, 14), Qt.AlignLeft | Qt.AlignVCenter, v_label)

                    # P2P Mesh Telemetry LED Switcher / Indicator (behind LCD on top header)
                    if cfg.get("hud_show_mesh_telemetry", True):
                        v_width_offset = 46 if v_mode == "dual_3d" else (40 if v_mode == "shader_bg" else 46)
                        led_x5 = led_x4 + v_width_offset
                        hover_mesh_op = self.button_hover_opacity.get("mesh_toggle", 0.0)
                        
                        rt = getattr(parent, "_mesh_runtime", None)
                        if rt is None and hasattr(parent, "mesh_runtime"):
                            try:
                                rt = parent.mesh_runtime
                            except Exception:
                                rt = None
                        is_mesh_running = bool(rt and getattr(rt, "running", False))
                        
                        if is_mesh_running:
                            snap = rt.snapshot()
                            p_cnt = len(snap.get("peers") or [])
                            mesh_led_col = QColor(0, 229, 255, sync_glow)
                            mesh_led_border = QColor(0, 229, 255, 230)
                            mesh_text_col = QColor(0, 240, 255)
                            mesh_label = f"MESH ({p_cnt})" if p_cnt > 0 else _hud_t("hud.led_mesh", "MESH")
                        else:
                            mesh_led_col = QColor(90, 100, 115, 120)
                            mesh_led_border = QColor(70, 80, 95, 150)
                            mesh_text_col = QColor(130, 140, 155)
                            mesh_label = _hud_t("hud.led_mesh", "MESH")
                            
                        mesh_lbl_w = 44 if "(" in mesh_label else 28
                        if hover_mesh_op > 0:
                            btn_mesh_rect = QRectF(led_x5 - 2, text_y_top - 1, mesh_lbl_w + 8, 16)
                            painter.setPen(QPen(QColor(mesh_led_border.red(), mesh_led_border.green(), mesh_led_border.blue(), int(130 * hover_mesh_op)), 1))
                            painter.setBrush(QBrush(QColor(mesh_led_border.red(), mesh_led_border.green(), mesh_led_border.blue(), int(35 * hover_mesh_op))))
                            painter.drawRoundedRect(btn_mesh_rect, 3, 3)

                        painter.setPen(QPen(mesh_led_border, 1))
                        painter.setBrush(QBrush(mesh_led_col))
                        painter.drawEllipse(QRectF(led_x5, led_y, 4, 4))
                        painter.setPen(mesh_text_col)
                        painter.setFont(create_font("Consolas", 5.5, bold=True))
                        painter.drawText(QRect(int(led_x5 + 6), text_y_top, mesh_lbl_w, 14), Qt.AlignLeft | Qt.AlignVCenter, mesh_label)

                        # Glass Terminal / Mining LED (TERM)
                        led_x6 = led_x5 + mesh_lbl_w + 10
                        hover_term_op = self.button_hover_opacity.get("terminal_toggle", 0.0)
                        term_visible = bool(getattr(parent, "glass_terminal", None) and parent.glass_terminal.isVisible())
                        mc = getattr(parent, "mining_controller", None)
                        miner_on = bool(mc and mc.sessions.get("miner") and mc.sessions["miner"].is_running())
                        work_on = bool(mc and getattr(mc, "mode", "") == "work")
                        if work_on:
                            term_label = _hud_t("hud.led_term_work", "WORK")
                            term_led_col = QColor(241, 250, 140, sync_glow)
                            term_led_border = QColor(241, 250, 140, 230)
                            term_text_col = QColor(241, 250, 140)
                        elif miner_on or term_visible:
                            term_label = _hud_t("hud.led_term", "TERM")
                            term_led_col = QColor(80, 250, 123, sync_glow)
                            term_led_border = QColor(80, 250, 123, 230)
                            term_text_col = QColor(100, 255, 160)
                        else:
                            term_label = _hud_t("hud.led_term", "TERM")
                            term_led_col = QColor(90, 100, 115, 120)
                            term_led_border = QColor(70, 80, 95, 150)
                            term_text_col = QColor(130, 140, 155)
                        if hover_term_op > 0:
                            btn_term_rect = QRectF(led_x6 - 2, text_y_top - 1, 36, 16)
                            painter.setPen(QPen(QColor(term_led_border.red(), term_led_border.green(), term_led_border.blue(), int(130 * hover_term_op)), 1))
                            painter.setBrush(QBrush(QColor(term_led_border.red(), term_led_border.green(), term_led_border.blue(), int(35 * hover_term_op))))
                            painter.drawRoundedRect(btn_term_rect, 3, 3)
                        painter.setPen(QPen(term_led_border, 1))
                        painter.setBrush(QBrush(term_led_col))
                        painter.drawEllipse(QRectF(led_x6, led_y, 4, 4))
                        painter.setPen(term_text_col)
                        painter.setFont(create_font("Consolas", 5.5, bold=True))
                        painter.drawText(QRect(int(led_x6 + 6), text_y_top, 30, 14), Qt.AlignLeft | Qt.AlignVCenter, term_label)
                    else:
                        # Mesh off — nadal rysuj TERM po visual mode
                        led_x6 = led_x4 + (46 if v_mode == "dual_3d" else (40 if v_mode == "shader_bg" else 46))
                        hover_term_op = self.button_hover_opacity.get("terminal_toggle", 0.0)
                        term_visible = bool(getattr(parent, "glass_terminal", None) and parent.glass_terminal.isVisible())
                        mc = getattr(parent, "mining_controller", None)
                        miner_on = bool(mc and mc.sessions.get("miner") and mc.sessions["miner"].is_running())
                        work_on = bool(mc and getattr(mc, "mode", "") == "work")
                        if work_on:
                            term_label = _hud_t("hud.led_term_work", "WORK")
                            term_led_col = QColor(241, 250, 140, sync_glow)
                            term_led_border = QColor(241, 250, 140, 230)
                            term_text_col = QColor(241, 250, 140)
                        elif miner_on or term_visible:
                            term_label = _hud_t("hud.led_term", "TERM")
                            term_led_col = QColor(80, 250, 123, sync_glow)
                            term_led_border = QColor(80, 250, 123, 230)
                            term_text_col = QColor(100, 255, 160)
                        else:
                            term_label = _hud_t("hud.led_term", "TERM")
                            term_led_col = QColor(90, 100, 115, 120)
                            term_led_border = QColor(70, 80, 95, 150)
                            term_text_col = QColor(130, 140, 155)
                        if hover_term_op > 0:
                            btn_term_rect = QRectF(led_x6 - 2, text_y_top - 1, 36, 16)
                            painter.setPen(QPen(QColor(term_led_border.red(), term_led_border.green(), term_led_border.blue(), int(130 * hover_term_op)), 1))
                            painter.setBrush(QBrush(QColor(term_led_border.red(), term_led_border.green(), term_led_border.blue(), int(35 * hover_term_op))))
                            painter.drawRoundedRect(btn_term_rect, 3, 3)
                        painter.setPen(QPen(term_led_border, 1))
                        painter.setBrush(QBrush(term_led_col))
                        painter.drawEllipse(QRectF(led_x6, led_y, 4, 4))
                        painter.setPen(term_text_col)
                        painter.setFont(create_font("Consolas", 5.5, bold=True))
                        painter.drawText(QRect(int(led_x6 + 6), text_y_top, 30, 14), Qt.AlignLeft | Qt.AlignVCenter, term_label)

                # Reset klikalnych stref kopiowania (pieczęć / hashe bloków) na tej klatce
                self._hud_copy_zones = []

                # 2. Header-integrated ECM Gauge on Top Right (z pełnym marginesem wewnątrz display_rect)
                ecm_size = 32
                ecm_x = display_rect.right() - 52
                ecm_y = display_rect.top() + 24
                if cfg.get("hud_show_ecm", True):
                    ecm_val = parent.ecm_bar.value()
                    
                    # Dark circular backing
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(QColor(10, 15, 28, 200)))
                    painter.drawEllipse(QRectF(ecm_x, ecm_y, ecm_size, ecm_size))
                    
                    # Grey track
                    painter.setPen(QPen(QColor(255, 255, 255, 34), 2.5))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawEllipse(QRectF(ecm_x + 2, ecm_y + 2, ecm_size - 4, ecm_size - 4))
                    
                    # Arc
                    if ecm_val >= 85:
                        ecm_color = c_neon if neon_theme == "veritas" else c_accent
                    elif ecm_val >= 50:
                        ecm_color = c_highlight
                    else:
                        ecm_color = QColor(231, 76, 60)
                    
                    painter.setPen(QPen(ecm_color, 2.8))
                    span_angle = int(-360 * (ecm_val / 100.0) * 16)
                    painter.drawArc(QRectF(ecm_x + 2, ecm_y + 2, ecm_size - 4, ecm_size - 4), 90 * 16, span_angle)
                    
                    # Percentage text
                    painter.setFont(create_font("Consolas", 6.2, bold=True))
                    painter.setPen(QColor(255, 255, 255))
                    painter.drawText(QRectF(ecm_x, ecm_y, ecm_size, ecm_size), Qt.AlignCenter, f"{ecm_val}%")

                # L3_DATA (układ 5555): ścieżki ECM→szyna danych w pełni WEWNĄTRZ display_rect (bez przycinania na krawędzi)
                if cfg.get("hud_show_l3_data", True):
                    painter.save()
                    pulse_alpha = int(145 + 55 * math.sin(self.anim_frame * 0.15))
                    gold_alpha = int(185 + 45 * math.sin(self.anim_frame * 0.15 + 1.0))
                    trace_pen = QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), pulse_alpha), 1.0)
                    gold_brush = QBrush(QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), gold_alpha))
                    trace_x0 = ecm_x + ecm_size + 3.0
                    trace_x1 = display_rect.right() - 6.0
                    if trace_x1 > trace_x0 + 3.0:
                        ty_top = ecm_y + 8.0
                        ty_mid = ecm_y + 16.0
                        ty_bot = ecm_y + 24.0
                        painter.setPen(trace_pen)
                        painter.drawLine(QPointF(trace_x0 + 1.0, ty_top), QPointF(trace_x1, ty_top))
                        painter.drawLine(QPointF(trace_x0, ty_mid), QPointF(trace_x1, ty_mid))
                        painter.drawLine(QPointF(trace_x0 + 1.0, ty_bot), QPointF(trace_x1, ty_bot))
                        painter.setPen(Qt.NoPen)
                        painter.setBrush(gold_brush)
                        for py in (ty_top, ty_mid, ty_bot):
                            painter.drawEllipse(QRectF(trace_x1 - 1.3, py - 1.3, 2.6, 2.6))
                        painter.drawEllipse(QRectF(trace_x0 - 0.3, ty_top - 1.2, 2.4, 2.4))
                        painter.drawEllipse(QRectF(trace_x0 - 1.2, ty_mid - 1.2, 2.4, 2.4))
                        painter.drawEllipse(QRectF(trace_x0 - 0.3, ty_bot - 1.2, 2.4, 2.4))
                        if cfg.get("glass_atmosphere_mist_enabled", True):
                            for idx_b, py_b in enumerate((ty_top, ty_mid, ty_bot)):
                                ub = (self.anim_frame * 0.032 + idx_b * 0.33) % 1.0
                                bx_p = trace_x0 + ub * (trace_x1 - trace_x0)
                                painter.setBrush(QBrush(QColor(255, 255, 255, 225)))
                                painter.drawEllipse(QPointF(bx_p, py_b), 1.15, 1.15)
                    painter.setFont(create_font("Consolas", 5.2, bold=True))
                    painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 195))
                    badge_rect = QRectF(ecm_x - 5, ecm_y + ecm_size + 4, ecm_size + 10, 10)
                    painter.drawText(badge_rect, Qt.AlignCenter, _hud_t("hud.plate_l3_data", "L3_DATA"))
                    painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 115), 0.75))
                    bx_l = int(ecm_x - 5)
                    bx_r = int(ecm_x + ecm_size + 5)
                    by_t = int(ecm_y + ecm_size + 5)
                    by_b = int(ecm_y + ecm_size + 13)
                    painter.drawLine(bx_l, by_t, bx_l, by_b)
                    painter.drawLine(bx_l, by_b, bx_l + 4, by_b)
                    painter.drawLine(bx_r, by_t, bx_r, by_b)
                    painter.drawLine(bx_r, by_b, bx_r - 4, by_b)
                    painter.restore()

                # =========================================================================
                # 3. Clean Full-Width Metrics List (Exact aesthetic from reference)
                # =========================================================================
                y_offset = 24
                left_x = display_rect.left() + 10
                right_x = display_rect.right() - 10
                avail_w = display_rect.width() - 68  # leave clean clearance for ECM gauge & L3_DATA on right
                hud_shadow = self._hud_shadow_cfg(parent)  # sesja /7777: cień napisów HUD
                
                # 1. BLOCK / DUAL-CHAIN LINE (Dual Chain in 1 Line OR Single Chain)
                if cfg.get("hud_show_dual_chain", True):
                    painter.setFont(font_block)
                    h_a = parent.blockheight
                    h_b = getattr(parent, "blockheight_b", 0)
                    try:
                        h_a_i = int(h_a or 0)
                    except (TypeError, ValueError):
                        h_a_i = 0
                    h_a_str = str(h_a_i) if h_a_i > 0 else "—"
                    h_b_str = str(h_b) if (isinstance(h_b, int) and h_b > 0) else "—"
                    
                    from pyblock_quote import canonical_rail_label
                    name_a = canonical_rail_label("a", cfg.get("hud_chain_a_label", ""))
                    name_b = canonical_rail_label("b", cfg.get("hud_chain_b_label", ""))
                    
                    lbl_a = f"{name_a}: {h_a_str}"
                    lbl_sep = " | "
                    lbl_b = f"{name_b}: {h_b_str}"
                    
                    col_a = self._get_chain_color(cfg, "chain_a_color", c_neon, neon_theme, is_chain_a=True)
                    col_b = self._get_chain_color(cfg, "chain_b_color", c_highlight, neon_theme, is_chain_a=False)
                    col_sep = QColor(148, 163, 184, 195)
                    
                    f_blk_draw = create_font(font_block.family(), font_block.pointSizeF(), bold=True)
                    fm_b = QFontMetrics(f_blk_draw)
                    w_a = fm_b.width(lbl_a)
                    w_sep = fm_b.width(lbl_sep)
                    w_b = fm_b.width(lbl_b)
                    # Nie pozwól, by długie etykiety (np. 'XTB (Blake2b)' / 'BTC (SHA-256d)') nachodziły na wskaźnik ECM 80%
                    max_chain_w = max(80.0, float(avail_w - 8))
                    if (w_a + w_sep + w_b) > max_chain_w:
                        short_a = name_a.split("(", 1)[0].strip() or name_a
                        short_b = name_b.split("(", 1)[0].strip() or name_b
                        lbl_a = f"{short_a}: {h_a_str}"
                        lbl_b = f"{short_b}: {h_b_str}"
                        w_a = fm_b.width(lbl_a)
                        w_b = fm_b.width(lbl_b)
                    while (w_a + w_sep + w_b) > max_chain_w and f_blk_draw.pointSizeF() > 6.8:
                        f_blk_draw.setPointSizeF(f_blk_draw.pointSizeF() - 0.3)
                        fm_b = QFontMetrics(f_blk_draw)
                        w_a = fm_b.width(lbl_a)
                        w_sep = fm_b.width(lbl_sep)
                        w_b = fm_b.width(lbl_b)
                    
                    cur_x = left_x
                    self._draw_hud_text(painter, QRectF(cur_x, display_rect.top() + y_offset, w_a + 2, 16), Qt.AlignLeft | Qt.AlignVCenter, lbl_a, f_blk_draw, col_a, hud_shadow)
                    cur_x += w_a
                    
                    self._draw_hud_text(painter, QRectF(cur_x, display_rect.top() + y_offset, w_sep + 2, 16), Qt.AlignLeft | Qt.AlignVCenter, lbl_sep, f_blk_draw, col_sep, hud_shadow)
                    cur_x += w_sep
                    
                    self._draw_hud_text(painter, QRectF(cur_x, display_rect.top() + y_offset, w_b + 4, 16), Qt.AlignLeft | Qt.AlignVCenter, lbl_b, f_blk_draw, col_b, hud_shadow)
                    self._paint_chain_source_mark(painter, parent, cur_x + w_b + 10, display_rect.top() + y_offset + 3, left_x + avail_w)
                    
                    y_offset += 16
                elif cfg.get("hud_show_blockheight", True):
                    painter.setFont(font_block)
                    col_a = self._get_chain_color(cfg, "chain_a_color", c_highlight, neon_theme, is_chain_a=True)
                    h_show = parent.blockheight if int(getattr(parent, "blockheight", 0) or 0) > 0 else "—"
                    self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, avail_w, 16), Qt.AlignLeft | Qt.AlignVCenter, f"XBT: {h_show}", font_block, col_a, hud_shadow)
                    mark_x = left_x + painter.fontMetrics().width(f"XBT: {h_show}") + 8
                    self._paint_chain_source_mark(painter, parent, mark_x, display_rect.top() + y_offset + 3, left_x + avail_w)
                    y_offset += 16
                
                # 2. GLYPH: 7a76A10f
                if cfg.get("hud_show_glyph", True):
                    painter.setFont(font_item)
                    self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, avail_w, 15), Qt.AlignLeft | Qt.AlignVCenter, _hud_t("hud.plate_glyph", "GLYPH:  {glyph}", glyph=parent.current_glyph), font_item, c_accent, hud_shadow)
                    y_offset += 15
                
                # 3. SEAL: 0xc9bdbca81e57f1da (podniesiony kontrast + klikalne kopiowanie pełnej pieczęci)
                if cfg.get("hud_show_seal", True):
                    from pyblock_quote import format_seal_display
                    raw_seal = str(getattr(parent, "seal_id", "") or "").strip()
                    seal_display = format_seal_display(raw_seal, limit=22)
                    seal_rect = QRectF(left_x, display_rect.top() + y_offset, avail_w, 14)
                    painter.setFont(font_data)
                    self._draw_hud_text(painter, seal_rect, Qt.AlignLeft | Qt.AlignVCenter, _hud_t("hud.plate_seal", "SEAL:  {seal}", seal=seal_display), font_data, QColor(236, 242, 252, 242), hud_shadow)
                    if seal_display != "—" and raw_seal:
                        self._hud_copy_zones.append((seal_rect.translated(pad_l, pad_t), "Seal", raw_seal))
                    y_offset += 14

                # 4–5. Warstwa cenowa i opłaty (Cena CORE, katalog PyBLØCK, XTB last, Fees)
                show_price = bool(cfg.get("hud_show_pyblock_price", True) or cfg.get("hud_show_price_core", True) or (hasattr(cfg, "show_hud_price") and cfg.show_hud_price()))
                show_b2b_price = bool(cfg.get("hud_show_price_blake2b", False))
                show_xtb_price = bool(cfg.get("hud_show_price_xtb", True))
                show_fees = bool(cfg.get("hud_show_pyblock_fees", False) or (hasattr(cfg, "show_hud_fees") and cfg.show_hud_fees()))

                if (show_price or show_b2b_price or show_xtb_price) and hasattr(parent, "pyblock_data"):
                    pdata = parent.pyblock_data or {}
                    hud_offline = bool(pdata.get("is_offline", False) or getattr(parent, "is_offline", False))

                    # Cena BTC (SHA-256d)
                    if show_price:
                        price_val = pdata.get("price_usd_core") or pdata.get("price_usd", 0.0)
                        sats_val = pdata.get("sats_per_usd_core") or pdata.get("sats_per_usd", 0)
                        btc_attempted = bool(pdata.get("btc_price_attempted", False))
                        painter.setFont(font_item)
                        dual_on = cfg.get("hud_show_dual_chain", True) or show_b2b_price
                        prefix = "BTC" if dual_on else "CENA"
                        btc_col = c_highlight
                        if price_val > 0:
                            price_text = f"{prefix}:  ${price_val:,.0f} | {sats_val:,} SATS/$"
                        elif btc_attempted or hud_offline:
                            price_text = _hud_t("hud.plate_price_btc_unavailable", "BTC:  brak notowań") if dual_on else f"{prefix}:  brak notowań"
                            btc_col = QColor(160, 174, 192, 215)
                        else:
                            price_text = f"{prefix}:  ... (pobieranie)"
                        self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 15), Qt.AlignLeft | Qt.AlignVCenter, price_text, font_item, btc_col, hud_shadow)
                        y_offset += 15

                    # Katalog PyBLØCK: pokazujemy na głównym HUD wyłącznie gdy mamy realne sats/XBT (bez pustego „—”)
                    if show_b2b_price and hasattr(parent, "_has_pyblock_catalog_quote") and parent._has_pyblock_catalog_quote():
                        from pyblock_quote import format_catalog_sats_line
                        b2b_text = format_catalog_sats_line(
                            pdata.get("xtb_sats_per_coin"),
                            bool(pdata.get("xtb_quote_ok")),
                        )
                        painter.setFont(font_item)
                        self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 15), Qt.AlignLeft | Qt.AlignVCenter, b2b_text, font_item, QColor("#c084fc"), hud_shadow)
                        y_offset += 15

                    if show_xtb_price:
                        from pyblock_quote import nonkyc_fetch_enabled
                        price_xtb = pdata.get("price_usd_xtb", 0.0)
                        xtb_fetch_on = nonkyc_fetch_enabled(cfg)
                        xtb_attempted = bool(pdata.get("xtb_market_attempted", False))
                        try:
                            price_xtb_num = float(price_xtb or 0.0)
                        except (TypeError, ValueError):
                            price_xtb_num = 0.0
                        xtb_color = QColor("#fbbf24")
                        if price_xtb_num > 0:
                            xtb_text = _hud_t("hud.plate_price_xtb", "XBT:  ${price:,.2f}", price=price_xtb_num)
                        elif xtb_fetch_on and not xtb_attempted and not hud_offline:
                            xtb_text = _hud_t("hud.plate_price_xtb_fetching", "XBT:  ... (pobieranie)")
                            xtb_color = QColor(251, 191, 36, 190)
                        elif xtb_fetch_on:
                            xtb_text = _hud_t("hud.plate_price_xtb_unavailable", "XBT:  brak notowań")
                            xtb_color = QColor(160, 174, 192, 215)
                        else:
                            xtb_text = _hud_t("hud.plate_price_xtb_off", "XBT:  —")
                            xtb_color = QColor(148, 163, 184, 190)
                        painter.setFont(font_item)
                        self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 15), Qt.AlignLeft | Qt.AlignVCenter, xtb_text, font_item, xtb_color, hud_shadow)
                        y_offset += 15
                
                # Opłaty sieciowe (FEES)
                if show_fees and hasattr(parent, "pyblock_data"):
                    painter.setFont(font_item)
                    if parent.pyblock_data.get("fee_estimate_ok", True) is False:
                        fee_line = _hud_t("hud.plate_fees_unknown", "FEES:  — (szacunek niedostępny)")
                    else:
                        fee_fast = parent.pyblock_data.get("fee_fastest", 0)
                        fee_mid = parent.pyblock_data.get("fee_halfhour", 0)
                        fee_slow = parent.pyblock_data.get("fee_hour", 0)
                        fee_line = _hud_t("hud.plate_fees", "FEES:  {fast} | {mid} | {slow} sat/vB", fast=fee_fast, mid=fee_mid, slow=fee_slow)
                    self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 14), Qt.AlignLeft | Qt.AlignVCenter, fee_line, font_item, c_accent, hud_shadow)
                    y_offset += 14
                
                # 6. HALVING: 94,070 BLK (55.2%)
                if cfg.get("hud_show_pyblock_halving", True):
                    from pyblock_quote import bitcoin_halving_remaining
                    halving = bitcoin_halving_remaining(getattr(parent, "blockheight_b", 0))
                    painter.setFont(font_data)
                    if halving is None:
                        halving_line = "HALVING BTC: —"
                    else:
                        blocks_to_halving, progress_val = halving
                        halving_line = _hud_t("hud.plate_halving", "HALVING BTC:  {blocks:,} BLK ({progress:.1f}%)", blocks=blocks_to_halving, progress=progress_val)
                    self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 14), Qt.AlignLeft | Qt.AlignVCenter, halving_line, font_data, QColor(224, 234, 248, 232), hud_shadow)
                    y_offset += 14
                
                # 7. MEMPOOL: 91,363 txs | 39.4 MB
                if cfg.get("hud_show_pyblock_mempool", True) and hasattr(parent, "pyblock_data"):
                    txs = parent.pyblock_data.get("mempool_tx_count", 0)
                    vsize = parent.pyblock_data.get("mempool_vsize_mb", 0.0)
                    painter.setFont(font_item)
                    self._draw_hud_text(painter, QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 14), Qt.AlignLeft | Qt.AlignVCenter, _hud_t("hud.plate_mempool", "MEMPOOL:  {txs:,} txs | {vsize:.1f} MB", txs=txs, vsize=vsize), font_item, c_accent, hud_shadow)
                    y_offset += 14

                # 8. WEATHER: Torun  &  Wt 🌧️ 27/20° | Śr 🌧️ 21/16°  (with large 🌧️ 33/24° on right)
                if cfg.get("hud_show_weather", True) and hasattr(parent, "pyblock_data") and "weather" in parent.pyblock_data and parent.pyblock_data["weather"]:
                    wdata = parent.pyblock_data["weather"]
                    city = wdata.get("city", "Warszawa")
                    forecast = wdata.get("forecast", [])
                    lang = parent.config.get("language", "pl")
                    days_pl = ["Pn", "Wt", "Śr", "Cz", "Pt", "So", "Nd"]
                    days_en = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                    
                    # Left side: WEATHER: City
                    painter.setFont(font_item)
                    painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 238))
                    painter.drawText(QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 110, 14), Qt.AlignLeft | Qt.AlignVCenter, _hud_t("hud.plate_weather", "WEATHER: {city}", city=city))
                    
                    # Right side: Prominent Large Today's Weather 🌧️ 33/24°
                    if len(forecast) > 0:
                        day0 = forecast[0]
                        day0_icon = day0.get("icon", "☀️")
                        day0_max = day0.get("temp_max", 20)
                        day0_min = day0.get("temp_min", 10)
                        today_big_str = f"{day0_icon} {day0_max}/{day0_min}°"
                        painter.setFont(font_weather_big)
                        painter.setPen(c_highlight)
                        painter.drawText(QRectF(display_rect.right() - 120, display_rect.top() + y_offset - 2, 110, 20), Qt.AlignRight | Qt.AlignVCenter, today_big_str)
                    
                    y_offset += 14
                    
                    # Next 3 days forecast aligned to left edge: Nd 🌧️ 29/18° | Pn 🌧️ 23/18° | Wt ⛅ 25/16°
                    if len(forecast) > 1:
                        f_parts = []
                        for day in forecast[1:4]:
                            day_idx = day.get("day_idx", 0)
                            day_name = days_pl[day_idx] if lang == "pl" else days_en[day_idx]
                            icon = day.get("icon", "☀️")
                            t_max = day.get("temp_max", 20)
                            t_min = day.get("temp_min", 10)
                            f_parts.append(f"{day_name} {icon} {t_max}/{t_min}°")
                        
                        f_str = " | ".join(f_parts)
                        painter.setFont(font_data)
                        painter.setPen(QColor(226, 235, 248, 232))
                        w_line2_rect = QRectF(left_x, display_rect.top() + y_offset, display_rect.width() - 20, 14)
                        painter.drawText(w_line2_rect, Qt.AlignLeft | Qt.AlignVCenter, f_str)
                        y_offset += 14
                    else:
                        y_offset += 8
                
                # ── Block FX overlay (sesja /7777): wyładowania / granit per łańcuch ──
                self._paint_blockfx(painter, parent, display_rect, display_path, w, h)

                # 9. Multi-Mode Audio Spectrum Visualizer Setup
                spec_mode = cfg.get("spectrum_visual_mode", "bars")
                audio_on = cfg.get("audio_reactive_enabled", True)
                if not audio_on:
                    spec_mode = "off"
                    
                spec_active = (spec_mode != "off" and cfg.get("glass_data_waveform_enabled", True))
                user_spec_h = float(cfg.get("spectrum_bar_height", 25))
                spec_max_h = user_spec_h if (spec_active and spec_mode == "bars") else (user_spec_h * 0.6 if spec_active else 0.0)
                
                # 10. Customizable Watermark Lines (deduplikowane + czytelne skrócone hashe + kopiowanie po kliknięciu)
                if cfg.get("hud_show_watermark", True):
                    from pyblock_quote import abbreviate_hashes_for_hud, dedupe_hud_watermark_items
                    y_offset += 4
                    # Subtelna linia oddzielająca blok telemetrii od stopki kryptograficznej
                    painter.save()
                    div_grad = QLinearGradient(left_x, 0, right_x, 0)
                    div_grad.setColorAt(0.0, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 15))
                    div_grad.setColorAt(0.5, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 75))
                    div_grad.setColorAt(1.0, QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 15))
                    painter.setPen(QPen(QBrush(div_grad), 1.0))
                    painter.drawLine(QPointF(left_x, display_rect.top() + y_offset), QPointF(right_x, display_rect.top() + y_offset))
                    painter.restore()
                    y_offset += 5  # Margines przed blokiem watermarku
                    raw_wm_items = parent.render_watermark_lines_with_meta() if hasattr(parent, "render_watermark_lines_with_meta") else [(i+1, l, "left") for i, l in enumerate(parent.render_watermark_text().split('\n'))]
                    wm_items = dedupe_hud_watermark_items(raw_wm_items)
                    
                    # Resolve Watermark Color & Opacity
                    wm_color_key = cfg.get("hud_watermark_color", "neon_cyan")
                    wm_custom_hex = cfg.get("hud_watermark_custom_color", "#00d4ff")
                    wm_op_pct = cfg.get("hud_watermark_opacity", 85)
                    wm_alpha = int(255 * (wm_op_pct / 100.0))
                    
                    if wm_color_key == "neon_cyan":
                        wm_color = QColor(0, 212, 255, wm_alpha)
                    elif wm_color_key in ["gold", "amber"]:
                        wm_color = QColor(245, 166, 35, wm_alpha)
                    elif wm_color_key in ["magenta", "purple"]:
                        wm_color = QColor(255, 0, 127, wm_alpha)
                    elif wm_color_key in ["green", "matrix"]:
                        wm_color = QColor(0, 255, 65, wm_alpha)
                    elif wm_color_key == "white":
                        wm_color = QColor(255, 255, 255, wm_alpha)
                    elif wm_color_key == "sky_blue":
                        wm_color = QColor(56, 189, 248, wm_alpha)
                    elif wm_color_key == "electric_violet":
                        wm_color = QColor(167, 139, 250, wm_alpha)
                    elif wm_color_key in ["crimson", "red"]:
                        wm_color = QColor(255, 59, 48, wm_alpha)
                    elif wm_color_key in ["dim", "slate"]:
                        wm_color = QColor(148, 163, 184, int(wm_alpha * 0.75))
                    elif wm_color_key == "theme":
                        wm_color = QColor(c_accent.red(), c_accent.green(), c_accent.blue(), wm_alpha)
                    elif str(wm_color_key).startswith("#"):
                        try:
                            c_custom = QColor(wm_color_key)
                            wm_color = QColor(c_custom.red(), c_custom.green(), c_custom.blue(), wm_alpha)
                        except Exception:
                            wm_color = QColor(c_accent.red(), c_accent.green(), c_accent.blue(), wm_alpha)
                    else: # custom or fallback
                        try:
                            c_custom = QColor(wm_custom_hex)
                            wm_color = QColor(c_custom.red(), c_custom.green(), c_custom.blue(), wm_alpha)
                        except Exception:
                            wm_color = QColor(0, 212, 255, wm_alpha)

                    # Resolve Shadow / Glow parameters
                    wm_shadow_enabled = cfg.get("hud_watermark_shadow_enabled", True)
                    wm_shadow_style = cfg.get("hud_watermark_shadow_style", "drop_shadow")
                    wm_shadow_color_key = cfg.get("hud_watermark_shadow_color", "black")
                    wm_shadow_custom_hex = cfg.get("hud_watermark_shadow_custom_color", "#000000")
                    wm_shadow_op_pct = cfg.get("hud_watermark_shadow_opacity", 80)
                    wm_shadow_alpha = int(255 * (wm_shadow_op_pct / 100.0))
                    wm_off_x = float(cfg.get("hud_watermark_shadow_offset_x", 1.0))
                    wm_off_y = float(cfg.get("hud_watermark_shadow_offset_y", 1.0))
                    
                    if wm_shadow_color_key == "black":
                        wm_shadow_color = QColor(0, 0, 0, wm_shadow_alpha)
                    elif wm_shadow_color_key == "theme":
                        wm_shadow_color = QColor(c_accent.red(), c_accent.green(), c_accent.blue(), wm_shadow_alpha)
                    elif wm_shadow_color_key == "neon_cyan":
                        wm_shadow_color = QColor(0, 212, 255, wm_shadow_alpha)
                    elif wm_shadow_color_key == "gold":
                        wm_shadow_color = QColor(245, 166, 35, wm_shadow_alpha)
                    elif wm_shadow_color_key == "magenta":
                        wm_shadow_color = QColor(255, 0, 127, wm_shadow_alpha)
                    elif str(wm_shadow_color_key).startswith("#"):
                        try:
                            c_s_custom = QColor(wm_shadow_color_key)
                            wm_shadow_color = QColor(c_s_custom.red(), c_s_custom.green(), c_s_custom.blue(), wm_shadow_alpha)
                        except Exception:
                            wm_shadow_color = QColor(0, 0, 0, wm_shadow_alpha)
                    else:
                        try:
                            c_s_custom = QColor(wm_shadow_custom_hex)
                            wm_shadow_color = QColor(c_s_custom.red(), c_s_custom.green(), c_s_custom.blue(), wm_shadow_alpha)
                        except Exception:
                            wm_shadow_color = QColor(0, 0, 0, wm_shadow_alpha)

                    # Przygotuj skrócone, czytelne linie HUD + mapowanie pełnych hashy do tooltipów / kopiowania
                    hud_wm_rows = []
                    full_h_a = str(getattr(parent, "blockhash", "") or "").strip()
                    full_h_b = str(getattr(parent, "blockhash_b", "") or "").strip()
                    for line_num, raw_line, align_mode in wm_items:
                        disp_line = abbreviate_hashes_for_hud(raw_line)
                        copy_meta = None
                        low_line = raw_line.casefold()
                        if ("hash xbt" in low_line or "hash xtb" in low_line) and full_h_a and _is_valid_block_hash(full_h_a):
                            copy_meta = ("Hash XBT", full_h_a)
                        elif "hash btc" in low_line and full_h_b and _is_valid_block_hash(full_h_b):
                            copy_meta = ("Hash BTC", full_h_b)
                        elif full_h_a and full_h_a in raw_line and _is_valid_block_hash(full_h_a):
                            copy_meta = ("Hash XBT", full_h_a)
                        elif full_h_b and full_h_b in raw_line and _is_valid_block_hash(full_h_b):
                            copy_meta = ("Hash BTC", full_h_b)
                        hud_wm_rows.append((line_num, disp_line, align_mode, copy_meta))

                    # Czytelna czcionka i odstępy HUD (nigdy mikroskopijne 3.2 pt)
                    _wm_fs = max(5.6, float(cfg.get("wm_hud_font_size", 5.6)))
                    _wm_ls = max(11.5, float(cfg.get("wm_hud_line_step", 11.5)))
                    _wm_char_sp = float(cfg.get("wm_hud_letter_spacing", 0.0))
                    _wm_auto = bool(cfg.get("wm_hud_auto_fit", True))
                    font_base = create_font("Consolas", _wm_fs, bold=True)
                    if _wm_char_sp > 0:
                        font_base.setLetterSpacing(QFont.AbsoluteSpacing, _wm_char_sp)
                    target_w = max(40.0, float(right_x - left_x))
                    wm_draw_y = display_rect.top() + y_offset
                    line_step = _wm_ls

                    # Jednolity auto-fit dla wszystkich linii statycznych z czytelnym progiem minimalnym
                    if _wm_auto and hud_wm_rows:
                        fm_probe = QFontMetrics(font_base)
                        static_lines = [
                            l for n, l, _, _ in hud_wm_rows
                            if l.strip() and not _line_scrolls(cfg, n)
                        ]
                        if static_lines:
                            max_adv = max(fm_probe.horizontalAdvance(l) for l in static_lines)
                            if max_adv > target_w and max_adv > 0:
                                ratio = target_w / max_adv
                                new_pt = font_base.pointSizeF() * ratio
                                font_base.setPointSizeF(max(5.4, min(14.0, new_pt)))
                    
                    for line_num, line, align_mode, copy_meta in hud_wm_rows:
                        if not line:
                            continue
                        f_line = create_font(font_base.family(), font_base.pointSizeF(), bold=font_base.bold())
                        if _wm_char_sp > 0:
                            f_line.setLetterSpacing(QFont.AbsoluteSpacing, _wm_char_sp)
                        scrolling = _line_scrolls(cfg, line_num)
                        draw_line = line
                        if not scrolling:
                            while QFontMetrics(f_line).horizontalAdvance(draw_line) > target_w and f_line.pointSizeF() > 5.4:
                                cur_pt = f_line.pointSizeF() if f_line.pointSizeF() > 0 else _wm_fs
                                f_line.setPointSizeF(cur_pt - 0.1)
                            fm_cur = QFontMetrics(f_line)
                            if fm_cur.horizontalAdvance(draw_line) > target_w:
                                draw_line = fm_cur.elidedText(draw_line, Qt.ElideMiddle, int(target_w))
                            
                        painter.setFont(f_line)
                        row_h = max(12.0, line_step)
                        line_rect = QRectF(left_x, wm_draw_y, target_w, row_h)
                        if copy_meta is not None:
                            self._hud_copy_zones.append((line_rect.translated(pad_l, pad_t), copy_meta[0], copy_meta[1]))

                        if scrolling:
                            if wm_shadow_enabled and wm_shadow_style != "none":
                                painter.save()
                                painter.setPen(wm_shadow_color)
                                _paint_ticker_line(painter, line_rect.translated(wm_off_x, wm_off_y), draw_line)
                                painter.restore()
                            painter.setPen(wm_color)
                            _paint_ticker_line(painter, line_rect, draw_line)
                            wm_draw_y += line_step
                            continue
                        
                        # Set alignment flag for line
                        if align_mode == "center":
                            align_flag = Qt.AlignHCenter | Qt.AlignVCenter
                        elif align_mode == "right":
                            align_flag = Qt.AlignRight | Qt.AlignVCenter
                        else: # "left"
                            align_flag = Qt.AlignLeft | Qt.AlignVCenter
                        
                        # --- RYSOWANIE CIENIA / POŚWIATY (SHADOW & GLOW) ---
                        if wm_shadow_enabled and wm_shadow_style != "none":
                            painter.save()
                            if wm_shadow_style == "drop_shadow":
                                painter.setPen(wm_shadow_color)
                                painter.drawText(QRectF(left_x + wm_off_x, wm_draw_y + wm_off_y, target_w, row_h), align_flag, draw_line)
                            elif wm_shadow_style == "glow":
                                glow_col = QColor(wm_shadow_color.red(), wm_shadow_color.green(), wm_shadow_color.blue(), int(wm_shadow_alpha * 0.35))
                                painter.setPen(glow_col)
                                for gx, gy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]:
                                    painter.drawText(QRectF(left_x + gx, wm_draw_y + gy, target_w, row_h), align_flag, draw_line)
                            elif wm_shadow_style == "3d_offset":
                                col_step1 = QColor(wm_shadow_color.red(), wm_shadow_color.green(), wm_shadow_color.blue(), int(wm_shadow_alpha * 0.8))
                                col_step2 = QColor(wm_shadow_color.red(), wm_shadow_color.green(), wm_shadow_color.blue(), int(wm_shadow_alpha * 0.4))
                                painter.setPen(col_step2)
                                painter.drawText(QRectF(left_x + wm_off_x * 2.0, wm_draw_y + wm_off_y * 2.0, target_w, row_h), align_flag, draw_line)
                                painter.setPen(col_step1)
                                painter.drawText(QRectF(left_x + wm_off_x, wm_draw_y + wm_off_y, target_w, row_h), align_flag, draw_line)
                            elif wm_shadow_style == "outline":
                                painter.setPen(wm_shadow_color)
                                for ox in [-1, 0, 1]:
                                    for oy in [-1, 0, 1]:
                                        if ox != 0 or oy != 0:
                                            painter.drawText(QRectF(left_x + ox, wm_draw_y + oy, target_w, row_h), align_flag, draw_line)
                            painter.restore()
                        
                        # --- RYSOWANIE GŁÓWNEGO TEKSTU ---
                        painter.setPen(wm_color)
                        painter.drawText(line_rect, align_flag, draw_line)
                        wm_draw_y += line_step

                    # Przesunięcie wskaźnika pionowego y_offset poniżej całego bloku watermarku
                    y_offset = int(wm_draw_y - display_rect.top() + 6)

                    # Krótki toast potwierdzający skopiowanie hasha / pieczęci
                    if getattr(self, "_hud_copy_toast_text", "") and time.time() < getattr(self, "_hud_copy_toast_until", 0.0):
                        painter.save()
                        toast_font = create_font("Consolas", 5.8, bold=True)
                        painter.setFont(toast_font)
                        toast_txt = f"✓ {self._hud_copy_toast_text}"
                        tw = QFontMetrics(toast_font).horizontalAdvance(toast_txt) + 14
                        toast_rect = QRectF(display_rect.right() - tw - 8, display_rect.bottom() - 22, tw, 15)
                        painter.setPen(QPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 210), 0.9))
                        painter.setBrush(QBrush(QColor(6, 14, 28, 235)))
                        painter.drawRoundedRect(toast_rect, 4, 4)
                        painter.setPen(QColor(236, 250, 255))
                        painter.drawText(toast_rect, Qt.AlignCenter, toast_txt)
                        painter.restore()

                # 11. Multi-Mode Audio Spectrum Visualizer (Wave, Bars, Off) - ZAWSZE PONIŻEJ WATERMARKU
                if spec_active:
                    try:
                        lower_h_scale = max(0.4, min(3.0, float(cfg.get("glass_plate_lower_height_pct", 100) or 100) / 100.0))
                    except (TypeError, ValueError):
                        lower_h_scale = 1.0
                    wanted_h = (spec_max_h * lower_h_scale) if spec_mode == "bars" else (float(WAVE_SLOT_H) * lower_h_scale)
                    slot_top, slot_bottom = spectrum_slot_inside(
                        display_rect.top(), display_rect.bottom(),
                        display_rect.top() + y_offset, wanted_h,
                    )
                    spec_top_y = slot_top
                    # A. Classic Winamp-style Jumping Equalizer Bars with Falling Peak Dots
                    if spec_mode == "bars":
                        num_bars = int(cfg.get("spectrum_bar_count", 32) or 32)
                        if num_bars < 1:
                            num_bars = 32
                        bar_gap = cfg.get("spectrum_bar_gap", 2)
                        peak_decay = cfg.get("spectrum_peak_decay", 0.4)
                        try:
                            sensitivity = float(cfg.get("spectrum_sensitivity", 1.0) or 1.0)
                        except (TypeError, ValueError):
                            sensitivity = 1.0
                        max_height = max(1.0, slot_bottom - slot_top)
                        y_bottom = slot_bottom
                        
                        # Query spectrum
                        spectrum = None
                        if parent and hasattr(parent, "audio_engine") and parent.audio_engine:
                            try:
                                raw_spec = parent.audio_engine.get_raw_spectrum()
                                if raw_spec is not None and len(raw_spec) > 0:
                                    src_len = len(raw_spec)
                                    if src_len == num_bars:
                                        spectrum = raw_spec
                                    else:
                                        import numpy as np
                                        indices = np.linspace(0, src_len - 1, num_bars)
                                        spectrum = np.interp(indices, np.arange(src_len), raw_spec)
                            except Exception:
                                pass
                                
                        if not hasattr(self, "spec_peaks") or len(self.spec_peaks) != num_bars:
                            self.spec_peaks = [0.0] * num_bars
                            
                        has_real_signal = False
                        if spectrum is not None and len(spectrum) >= num_bars:
                            try:
                                import numpy as np
                                if np.max(spectrum) >= 0.01:
                                    has_real_signal = True
                            except Exception:
                                pass

                        amplitudes = []
                        for i in range(num_bars):
                            if has_real_signal:
                                spec_val = float(spectrum[i]) * sensitivity
                            else:
                                # Subtle ambient idle breathing animation when silent so HUD is never static
                                idle_t = self.anim_frame * 0.05 + i * 0.22
                                idle_h = (math.sin(idle_t) * 0.5 + 0.5) * (math.cos(self.anim_frame * 0.03 + i * 0.09) * 0.4 + 0.6)
                                spec_val = idle_h * 0.12  # ~3 pixels subtle pulsing height
                            amplitudes.append(spec_val)

                        bar_rects = layout_spectrum_bars(
                            left_x, right_x, y_bottom, max_height,
                            num_bars, bar_gap, amplitudes,
                        )
                        # Shared vertical bar gradient across all bars (1 allocation per frame instead of N)
                        spec_col = cfg.get("spectrum_color_scheme", "cyan_green")
                        grad = QLinearGradient(0.0, y_bottom, 0.0, y_bottom - max_height)
                        if spec_col == "fire":
                            grad.setColorAt(0, QColor(231, 76, 60, 200))
                            grad.setColorAt(0.5, QColor(230, 126, 34, 220))
                            grad.setColorAt(1.0, QColor(241, 196, 15, 240))
                        elif spec_col == "purple":
                            grad.setColorAt(0, QColor(142, 68, 173, 200))
                            grad.setColorAt(0.5, QColor(224, 86, 253, 220))
                            grad.setColorAt(1.0, QColor(255, 121, 205, 240))
                        elif spec_col == "gold":
                            grad.setColorAt(0, QColor(211, 84, 0, 200))
                            grad.setColorAt(0.5, QColor(243, 156, 18, 220))
                            grad.setColorAt(1.0, QColor(241, 196, 15, 240))
                        elif spec_col == "matrix":
                            grad.setColorAt(0, QColor(0, 110, 0, 200))
                            grad.setColorAt(0.5, QColor(0, 255, 65, 220))
                            grad.setColorAt(1.0, QColor(220, 255, 220, 240))
                        else:  # cyan_green
                            grad.setColorAt(0, QColor(0, 212, 255, 190))
                            grad.setColorAt(0.55, QColor(46, 204, 113, 210))
                            grad.setColorAt(1.0, QColor(255, 230, 0, 230))
                        shared_bar_brush = QBrush(grad)
                        idle_bar_brush = QBrush(QColor(100, 116, 139, 50))
                        cap_pen = QPen(QColor(255, 255, 255, 150), 0.6)
                        peak_pen = QPen(QColor(255, 255, 255, 220), 1)

                        for i, (bx, by, bar_width, h_val) in enumerate(bar_rects):
                            if h_val >= self.spec_peaks[i]:
                                self.spec_peaks[i] = h_val
                            else:
                                self.spec_peaks[i] = max(0.0, self.spec_peaks[i] - peak_decay)
                                
                            if h_val < 0.8:
                                # Cisza / spoczynek: subtelna 1-pikselowa linia bazowa
                                painter.setPen(Qt.NoPen)
                                painter.setBrush(idle_bar_brush)
                                painter.drawRect(QRectF(bx, y_bottom - 1.0, bar_width, 1.0))
                                continue
                                
                            bar_rect = QRectF(bx, by, bar_width, h_val)
                            painter.setPen(Qt.NoPen)
                            painter.setBrush(shared_bar_brush)
                            painter.drawRect(bar_rect)
                            
                            # White cap
                            painter.setPen(cap_pen)
                            painter.drawLine(QPointF(bx, by), QPointF(bx + bar_width, by))
                            
                            # Falling peak dot/line
                            peak_y = y_bottom - self.spec_peaks[i]
                            if self.spec_peaks[i] > 1.5 and peak_y < y_bottom - 2:
                                painter.setPen(peak_pen)
                                painter.drawLine(QPointF(bx, peak_y), QPointF(bx + bar_width, peak_y))

                    # B. Ascetic 3D Symmetrical Kaleidoscope Ribbon Oscilloscope
                    elif spec_mode == "wave":
                        wave_start_x = left_x
                        wave_end_x = right_x
                        wave_w = wave_end_x - wave_start_x
                        # Wykorzystaj pełną czystą komorę pod watermarkiem (proporcjonalnie skalowana)
                        chamber_top = float(display_rect.top() + y_offset + 2.0)
                        chamber_bottom = float(display_rect.bottom() - 6.0)
                        avail_wave_h = max(24.0, chamber_bottom - chamber_top)
                        w_slot_top, w_slot_bottom = spectrum_slot_inside(
                            display_rect.top(), display_rect.bottom(),
                            chamber_top, avail_wave_h,
                        )
                        if chamber_bottom > chamber_top + avail_wave_h:
                            extra = 0.5 * ((chamber_bottom - chamber_top) - avail_wave_h)
                            w_slot_top = chamber_top + extra
                            w_slot_bottom = w_slot_top + avail_wave_h

                        wave_data = getattr(parent.audio_engine, 'u_waveform', None) if (parent and hasattr(parent, 'audio_engine') and parent.audio_engine) else None

                        pts_rel, self._wave_gain, self._wave_mix, wave_peak, wave_env = compute_wave_geometry(
                            wave_data,
                            getattr(self, "_wave_gain", 1.0),
                            getattr(self, "_wave_mix", 0.0),
                            wave_w,
                            WAVE_HALF_AMP_PX * 2.0,
                            self.anim_frame
                        )

                        self._paint_symmetrical_3d_oscilloscope(
                            painter,
                            wave_start_x,
                            wave_end_x,
                            w_slot_top,
                            w_slot_bottom,
                            pts_rel,
                            c_neon=c_neon,
                            c_accent=c_accent,
                            c_highlight=c_highlight,
                            neon_theme=neon_theme,
                            spec_col=cfg.get("spectrum_color_scheme", "cyan_green"),
                        )

                # Subtelny ascetyczny uchwyt regulacji wysokości dolnej krawędzi (widoczny przy najechaniu / przeciąganiu)
                if getattr(self, "_resize_hover_bottom", False) or getattr(self, "_resizing_lower_height", False):
                    active_drag = bool(getattr(self, "_resizing_lower_height", False))
                    grip_w = 46.0 if active_drag else 34.0
                    grip_h = 3.0 if active_drag else 2.4
                    grip_rect = QRectF((w - grip_w) * 0.5, h - 10.5 - grip_h * 0.5, grip_w, grip_h)
                    painter.save()
                    painter.setPen(Qt.NoPen)
                    glow_rect = grip_rect.adjusted(-4.0, -2.5, 4.0, 2.5)
                    painter.setBrush(QBrush(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 110 if active_drag else 65)))
                    painter.drawRoundedRect(glow_rect, 3.0, 3.0)
                    painter.setBrush(QBrush(QColor(235, 250, 255, 240 if active_drag else 195)))
                    painter.drawRoundedRect(grip_rect, 1.5, 1.5)
                    painter.restore()

                painter.restore()
                
            elif tpl == "3d_cube":
                # Draw the rotating 3D Cube inside the HUD display panel
                # 1. 3D Projector Setup
                cx = w / 2.0
                cy = h / 2.0
                cube_scale = getattr(self, "cube_scale", 1.0)
                # Pulse animation: temporarily increase scale and vibrate on new block
                pulse_bonus = 0.0
                vibration = 0.0
                if getattr(self, 'cube_pulse_active', False):
                    progress = self.cube_pulse_frame / max(1, self.cube_pulse_duration)
                    pulse_bonus = 0.45 * math.sin(progress * math.pi)  # smooth in-out pulse
                    if progress < 0.6:
                        vibration = 3.5 * math.sin(self.anim_frame * 1.8) * (1.0 - progress)
                
                cx += vibration
                cy += vibration * 0.7
                
                sz_outer = 135.0 * (cube_scale + pulse_bonus)
                inner_scale_val = parent.config.get("cube_inner_scale", 64.0)
                sz_inner = inner_scale_val * (cube_scale + pulse_bonus)
                
                # Obrót niesie prędkość żelu. Kołysanie zostaje tylko jako menisk.
                ax = self.user_rot_x + 0.012 * math.sin(self.anim_frame * 0.008)
                ay = self.user_rot_y + 0.010 * math.sin(self.anim_frame * 0.011)
                az = 0.02 * math.sin(self.anim_frame * 0.008)
                
                bx = -self.user_rot_x - 0.12 * math.sin(self.anim_frame * 0.025)
                by = -self.user_rot_y - 0.15 * math.sin(self.anim_frame * 0.035)
                bz = -0.04 * math.sin(self.anim_frame * 0.012)
                
                # Vertices definition
                vertices_outer_base = [
                    (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                    (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)
                ]
                try:
                    from gel_prism import recipe_from_block, warp_unit_corners
                    rec = recipe_from_block(int(getattr(parent, "blockheight", 0) or 0))
                    self._gel_recipe = rec
                    vertices_outer_base = warp_unit_corners(
                        vertices_outer_base, self.anim_frame * 0.016, rec)
                except Exception:
                    self._gel_recipe = None
                
                # 3D Helper rotation & projection
                def rotate_and_project(v_list, rot_x, rot_y, rot_z, size):
                    proj = []
                    cx_rot, sx_rot = math.cos(rot_x), math.sin(rot_x)
                    cy_rot, sy_rot = math.cos(rot_y), math.sin(rot_y)
                    cz_rot, sz_rot = math.cos(rot_z), math.sin(rot_z)
                    
                    for vx, vy, vz in v_list:
                        # Scale first
                        x = vx * size
                        y = vy * size
                        z = vz * size
                        
                        # Rotate around X
                        y1 = y * cx_rot - z * sx_rot
                        z1 = y * sx_rot + z * cx_rot
                        
                        # Rotate around Y
                        x2 = x * cy_rot + z1 * sy_rot
                        z2 = -x * sy_rot + z1 * cy_rot
                        
                        # Rotate around Z
                        x3 = x2 * cz_rot - y1 * sz_rot
                        y3 = x2 * sz_rot + y1 * cz_rot
                        
                        # Perspective projection
                        camera_dist = 450.0
                        denom = camera_dist + z2
                        scale_proj = camera_dist / (denom if denom != 0 else 1.0)
                        
                        px = cx + x3 * scale_proj
                        py = cy + y3 * scale_proj
                        proj.append((px, py, z2))
                    return proj

                # 3D Helper for projecting cube shadow onto flat floor
                def project_shadow_vertices(v_list, rot_x, rot_y, rot_z, size):
                    shadow_proj = []
                    cx_rot, sx_rot = math.cos(rot_x), math.sin(rot_x)
                    cy_rot, sy_rot = math.cos(rot_y), math.sin(rot_y)
                    cz_rot, sz_rot = math.cos(rot_z), math.sin(rot_z)
                    
                    for vx, vy, vz in v_list:
                        x = vx * size
                        y = vy * size
                        z = vz * size
                        
                        # Rotate
                        y1 = y * cx_rot - z * sx_rot
                        z1 = y * sx_rot + z * cx_rot
                        x2 = x * cy_rot + z1 * sy_rot
                        z2 = -x * sy_rot + z1 * cy_rot
                        x3 = x2 * cz_rot - y1 * sz_rot
                        y3 = x2 * sz_rot + y1 * cz_rot
                        
                        # Shadow projection onto floor y = 175.0, light at y = -450.0
                        light_y = -450.0
                        fy = 175.0
                        denom_y = (y3 - light_y)
                        t = (fy - light_y) / (denom_y if denom_y != 0 else 1.0)
                        sh_x = x3 * t
                        sh_z = z2 * t
                        
                        # Perspective projection
                        camera_dist = 450.0
                        denom_proj = camera_dist + sh_z
                        sp = camera_dist / (denom_proj if denom_proj != 0 else 1.0)
                        
                        px = cx + sh_x * sp
                        py = cy + fy * sp
                        shadow_proj.append((px, py))
                    return shadow_proj

                # Project outer and inner vertices
                outer_projected = rotate_and_project(vertices_outer_base, ax, ay, az, sz_outer)
                inner_projected = rotate_and_project(vertices_outer_base, bx, by, bz, sz_inner)
                
                # Cube definitions
                faces = [
                    [0, 1, 2, 3],  # Face 0
                    [4, 5, 6, 7],  # Face 1
                    [0, 1, 5, 4],  # Face 2
                    [2, 3, 7, 6],  # Face 3
                    [0, 3, 7, 4],  # Face 4
                    [1, 2, 6, 5]   # Face 5
                ]
                
                # Calculate dynamic size based on cube scale and widget scale factor
                scale_val = parent.config.get("widget_scale_factor", 1.0) or 1.0
                face_sz = int(2.0 * sz_outer * scale_val)
                face_sz = max(10, face_sz)

                # Grab shader texture if blend is active OR inner lab cube is active
                shader_face_img = None
                blend_val = parent.config.get("cube_shader_blend", 0)
                inner_lab_cube_enabled = parent.config.get("cube_inner_is_lab_cube", True)
                
                if (blend_val > 0 or inner_lab_cube_enabled) and hasattr(self, "shader_widget") and self.shader_widget:
                    try:
                        active_preset = self.shader_widget.get_setting("preset", "1. Cyber Hologram")
                        is_entropy_field = (active_preset == "14. Entropy Field")
                        
                        import time as pytime
                        now = pytime.time()
                        if not hasattr(self, "_last_shader_grab_time"):
                            self._last_shader_grab_time = 0.0
                            self._cached_shader_face_img = None
                        
                        throttle_interval = 0.1 if is_entropy_field else 0.016
                        
                        if is_entropy_field and self._cached_shader_face_img is not None and (now - self._last_shader_grab_time < throttle_interval):
                            shader_face_img = self._cached_shader_face_img
                        else:
                            shader_img = self.shader_widget.grabFramebuffer()
                            if not shader_img.isNull():
                                sw = shader_img.width()
                                sh = shader_img.height()
                                
                                crop_w = min(sw, face_sz)
                                crop_h = min(sh, face_sz)
                                crop_x = max(0, (sw - crop_w) // 2)
                                crop_y = max(0, (sh - crop_h) // 2)
                                
                                grabbed_face = shader_img.copy(crop_x, crop_y, crop_w, crop_h)
                                if grabbed_face.width() != face_sz or grabbed_face.height() != face_sz:
                                    grabbed_face = grabbed_face.scaled(face_sz, face_sz, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                                
                                shader_face_img = grabbed_face
                                if is_entropy_field:
                                    self._cached_shader_face_img = shader_face_img
                                    self._last_shader_grab_time = now
                    except Exception as grab_err:
                        logging.error(f"Error grabbing shader framebuffer: {grab_err}")
                
                # Neon color theme selection z efektownym tęczowym przejściem przy pulsującej animacji
                if getattr(self, 'cube_pulse_active', False):
                    hue = int((self.anim_frame * 6) % 360)
                    color_cube = QColor.fromHsl(hue, 255, 140)
                    color_core = QColor.fromHsl((hue + 120) % 360, 255, 140)
                else:
                    color_cube = c_neon
                    color_core = c_accent
                
                # 1.5 Draw Tilted 3D Flower of Life Background (Static & Customizable)
                # Cień kostki (niżej) czyta flower_opacity także gdy kwiat jest wyłączony.
                # Przypisanie tylko w gałęzi flower_enabled zostawia lokal bez wartości.
                _flower_opacity_raw = parent.config.get("flower_opacity", 35)
                try:
                    flower_opacity = float(_flower_opacity_raw)
                except (TypeError, ValueError):
                    flower_opacity = 35.0
                flower_enabled = parent.config.get("flower_enabled", True)
                if flower_enabled:
                    painter.save()
                    
                    # Konfiguracja parametrów tła
                    flower_thickness = parent.config.get("flower_thickness", 1.2)
                    flower_tilt_deg = parent.config.get("flower_tilt", 65)
                    flower_scale_val = parent.config.get("flower_scale", 140.0)
                    flower_density = parent.config.get("flower_density", 2)
                    flower_yaw_deg = parent.config.get("flower_yaw", 0)
                    flower_horizon_val = parent.config.get("flower_horizon", 12.0)
                    flower_glow_enabled = parent.config.get("flower_glow", True)
                    flower_spheres_enabled = parent.config.get("flower_spheres", False)
                    flower_pulse_enabled = parent.config.get("flower_pulse", True)
                    flower_style = parent.config.get("flower_style", "solid")
                    flower_gradient_type = parent.config.get("flower_gradient_type", "radial")
                    
                    # Efekt organicznego pulsowania tła
                    if flower_pulse_enabled:
                        pulse_factor = 0.65 + 0.35 * math.sin(self.anim_frame * 0.05)
                    else:
                        pulse_factor = 1.0
                    
                    # Kąt pochylenia całego planu w radianach (Pitch & Yaw - ODWRÓCONY PITCH po horyzont)
                    tilt_rad = math.radians(flower_tilt_deg)
                    cos_t = math.cos(tilt_rad)
                    sin_t = math.sin(tilt_rad)
                    
                    yaw_rad = math.radians(flower_yaw_deg)
                    cos_y = math.cos(yaw_rad)
                    sin_y = math.sin(yaw_rad)
                    
                    # Generowanie siatki Flower of Life o żądanej gęstości
                    centers = []
                    for q in range(-flower_density, flower_density + 1):
                        r1 = max(-flower_density, -q - flower_density)
                        r2 = min(flower_density, -q + flower_density)
                        for r in range(r1, r2 + 1):
                            cx_node = q + r * 0.5
                            cy_node = r * math.sqrt(3) / 2.0
                            centers.append((cx_node, cy_node))
                    
                    # Rysujemy każde koło po transformacji 3D
                    for cx_node, cy_node in centers:
                        poly = QPolygonF()
                        projected_nodes_y = []
                        projected_nodes_x = []
                        projected_nodes_sp = []
                        
                        for i in range(37):
                            angle = math.radians(i * 10)
                            # Pozycja lokalna okręgu
                            lx = (cx_node + math.cos(angle)) * flower_scale_val
                            ly = (cy_node + math.sin(angle)) * flower_scale_val
                            
                            # Kąt natarcia (Yaw) na płaszczyźnie X-Y
                            rx = lx * cos_y - ly * sin_y
                            ry = lx * sin_y + ly * cos_y
                            
                            rz = 0.0
                            
                            # Odwrócone pochylenie w przestrzeni 3D (pitch) po horyzont (góra ekranu maleje)
                            y_tilted = ry * cos_t + rz * sin_t
                            z_tilted = -ry * sin_t + rz * cos_t
                            
                            # Rzutowanie perspektywiczne
                            cam_dist = 280.0
                            denom = cam_dist + z_tilted
                            sp = cam_dist / (denom if denom != 0 else 1.0)
                            
                            px = w / 2.0 + rx * sp
                            py = h / 2.0 + y_tilted * sp + flower_horizon_val
                            poly.append(QPointF(px, py))
                            
                            if i == 0:  # Środek dla kuli Flower of Life
                                # Rzutowanie środka kuli
                                rx_c = (cx_node * flower_scale_val) * cos_y - (cy_node * flower_scale_val) * sin_y
                                ry_c = (cx_node * flower_scale_val) * sin_y + (cy_node * flower_scale_val) * cos_y
                                y_tilted_c = ry_c * cos_t
                                z_tilted_c = -ry_c * sin_t
                                denom_c = cam_dist + z_tilted_c
                                sp_c = cam_dist / (denom_c if denom_c != 0 else 1.0)
                                px_c = w / 2.0 + rx_c * sp_c
                                py_c = h / 2.0 + y_tilted_c * sp_c + flower_horizon_val
                                projected_nodes_x.append(px_c)
                                projected_nodes_y.append(py_c)
                                projected_nodes_sp.append(sp_c)
                        
                        # Definiowanie gradientu kolorystycznego (od środka kostki na zewnątrz)
                        grad_color_start = QColor(color_cube.red(), color_cube.green(), color_cube.blue(), int(flower_opacity * 2.55 * pulse_factor))
                        grad_color_end = QColor(color_core.red(), color_core.green(), color_core.blue(), int(flower_opacity * 1.0 * pulse_factor))
                        
                        # Determine pen style
                        pen_style = Qt.SolidLine
                        if flower_style == "dashed":
                            pen_style = Qt.DashLine
                        elif flower_style == "dotted":
                            pen_style = Qt.DotLine
                            
                        # Determine brush/gradient
                        brush = None
                        if flower_gradient_type == "radial":
                            rad_grad = QRadialGradient(w / 2.0, h / 2.0 + flower_horizon_val, flower_scale_val * (flower_density + 0.5))
                            rad_grad.setColorAt(0.0, grad_color_start)
                            rad_grad.setColorAt(1.0, grad_color_end)
                            brush = QBrush(rad_grad)
                        elif flower_gradient_type == "linear":
                            lin_grad = QLinearGradient(w / 2.0, h / 2.0 - 150.0, w / 2.0, h / 2.0 + 150.0)
                            lin_grad.setColorAt(0.0, grad_color_start)
                            lin_grad.setColorAt(1.0, grad_color_end)
                            brush = QBrush(lin_grad)
                        else: # solid
                            brush = QBrush(grad_color_start)
                            
                        if flower_style == "nodes_only":
                            painter.save()
                            p_color = QColor(color_cube.red(), color_cube.green(), color_cube.blue(), int(flower_opacity * 2.55 * pulse_factor))
                            painter.setBrush(QBrush(p_color))
                            painter.setPen(Qt.NoPen)
                            for pt in poly:
                                painter.drawEllipse(pt, flower_thickness * 1.5, flower_thickness * 1.5)
                            painter.restore()
                        elif flower_style in ["solid", "dashed", "dotted"]:
                            # Renderowanie z efektem neonowego blasku (Glow)
                            if flower_glow_enabled:
                                glow_color = QColor(color_cube.red(), color_cube.green(), color_cube.blue(), int(flower_opacity * 0.45 * pulse_factor))
                                glow_pen = QPen(glow_color, flower_thickness * 3.0, pen_style, Qt.RoundCap, Qt.RoundJoin)
                                painter.setPen(glow_pen)
                                painter.drawPolyline(poly)
                                
                            # Normalne kreślenie linii z wybranym stylem pędzla/gradientu
                            base_pen = QPen(brush, flower_thickness, pen_style, Qt.RoundCap, Qt.RoundJoin)
                            painter.setPen(base_pen)
                            painter.drawPolyline(poly)
                        
                        # Opcjonalne rysowanie 3D kul (sfer) Flower of Life w węzłach
                        if flower_spheres_enabled and projected_nodes_y:
                            px_c = projected_nodes_x[0]
                            py_c = projected_nodes_y[0]
                            sp_c = projected_nodes_sp[0]
                            
                            # Obliczenie promienia kuli skalowanego perspektywą
                            sphere_r = max(2.0, 7.5 * sp_c * (flower_scale_val / 70.0) * 0.15)
                            
                            # Gradient 3D sfery (światło z lewej góry)
                            sphere_grad = QRadialGradient(px_c - sphere_r * 0.3, py_c - sphere_r * 0.3, sphere_r)
                            sphere_grad.setColorAt(0.0, QColor(255, 255, 255, int(flower_opacity * 2.55 * pulse_factor)))
                            sphere_grad.setColorAt(0.5, QColor(color_cube.red(), color_cube.green(), color_cube.blue(), int(flower_opacity * 2.0 * pulse_factor)))
                            sphere_grad.setColorAt(1.0, QColor(color_core.red() // 2, color_core.green() // 2, color_core.blue() // 2, int(flower_opacity * 0.4 * pulse_factor)))
                            
                            painter.setBrush(QBrush(sphere_grad))
                            painter.setPen(Qt.NoPen)
                            painter.drawEllipse(QPointF(px_c, py_c), sphere_r, sphere_r)
                            painter.setBrush(Qt.NoBrush)
                        
                    painter.restore()

                # 1.6 Draw Rotating Cube Shadow on Desktop Floor
                cube_shadow_enabled = parent.config.get("cube_shadow", True)
                if cube_shadow_enabled:
                    shadow_projected = project_shadow_vertices(vertices_outer_base, ax, ay, az, sz_outer)
                    
                    painter.save()
                    for face in faces:
                        poly = QPolygonF()
                        for vi in face:
                            poly.append(QPointF(shadow_projected[vi][0], shadow_projected[vi][1]))
                        # Wypełnienie cienia
                        painter.setBrush(QBrush(QColor(0, 0, 0, int(flower_opacity * 1.3))))
                        painter.setPen(Qt.NoPen)
                        painter.drawPolygon(poly)
                        
                        # Krawędzie cienia
                        painter.setPen(QPen(QColor(0, 0, 0, int(flower_opacity * 1.8)), 1.2))
                        painter.drawPolygon(poly)
                    painter.restore()

                # 2. Draw holographic connecting ray lines between inner and outer cubes
                painter.save()
                for idx in range(8):
                    opx, opy, _ = outer_projected[idx]
                    ipx, ipy, _ = inner_projected[idx]
                    ray_pen = QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 50), 0.8, Qt.DotLine)
                    painter.setPen(ray_pen)
                    painter.drawLine(QPointF(opx, opy), QPointF(ipx, ipy))
                painter.restore()

                # 3. Draw Inner Core Cube (depth-sorted faces with true 3D Shader Cube from LAB)
                painter.save()
                inner_faces_sorted = []
                for face_idx, face in enumerate(faces):
                    avg_z = sum(inner_projected[vi][2] for vi in face) / 4.0
                    inner_faces_sorted.append((avg_z, face_idx, face))
                inner_faces_sorted.sort(key=lambda item: item[0], reverse=True) # Back-to-front
                
                inner_lab_cube_enabled = parent.config.get("cube_inner_is_lab_cube", True)
                inner_blend = parent.config.get("cube_inner_shader_blend", 100) / 100.0
                
                for _, face_idx, face in inner_faces_sorted:
                    p0_x, p0_y, _ = inner_projected[face[0]]
                    p1_x, p1_y, _ = inner_projected[face[1]]
                    p2_x, p2_y, _ = inner_projected[face[2]]
                    p3_x, p3_y, _ = inner_projected[face[3]]
                    
                    cross_prod = (p1_x - p0_x) * (p2_y - p0_y) - (p1_y - p0_y) * (p2_x - p0_x)
                    is_front = (cross_prod < 0)
                    
                    pts = [QPointF(p0_x, p0_y), QPointF(p1_x, p1_y), QPointF(p2_x, p2_y), QPointF(p3_x, p3_y)]
                    poly = QPolygonF(pts)
                    
                    if inner_lab_cube_enabled and shader_face_img is not None and inner_blend > 0.0:
                        # 3D Quad projection of the live Shader LAB texture onto the inner cube face
                        cx_iq = sum(pt.x() for pt in pts) / 4.0
                        cy_iq = sum(pt.y() for pt in pts) / 4.0
                        pts_with_angles = []
                        for pt in pts:
                            angle = math.atan2(pt.y() - cy_iq, pt.x() - cx_iq)
                            pts_with_angles.append((pt, angle))
                        pts_with_angles.sort(key=lambda x: x[1])
                        ccw_pts = [item[0] for item in pts_with_angles]
                        
                        candidates = []
                        target_angles = [-2.356, -0.785, 0.785, 2.356]
                        for shift in range(4):
                            candidates.append(ccw_pts[shift:] + ccw_pts[:shift])
                        cw_pts = ccw_pts[::-1]
                        for shift in range(4):
                            candidates.append(cw_pts[shift:] + cw_pts[:shift])
                            
                        best_cand = None
                        min_score = 99999.0
                        for cand in candidates:
                            score = 0.0
                            for i in range(4):
                                cand_angle = math.atan2(cand[i].y() - cy_iq, cand[i].x() - cx_iq)
                                diff = abs(cand_angle - target_angles[i])
                                if diff > math.pi:
                                    diff = 2 * math.pi - diff
                                score += diff
                            if score < min_score:
                                min_score = score
                                best_cand = cand
                                
                        dest_pts = best_cand
                        
                        is_valid_quad = True
                        if not dest_pts or len(dest_pts) != 4:
                            is_valid_quad = False
                        else:
                            for i in range(4):
                                for j in range(i + 1, 4):
                                    if math.hypot(dest_pts[i].x() - dest_pts[j].x(), dest_pts[i].y() - dest_pts[j].y()) < 0.5:
                                        is_valid_quad = False
                                        break
                                if not is_valid_quad:
                                    break
                                    
                        success = False
                        trans = QTransform()
                        if is_valid_quad:
                            src_poly = QPolygonF([QPointF(0, 0), QPointF(face_sz, 0), QPointF(face_sz, face_sz), QPointF(0, face_sz)])
                            dest_poly = QPolygonF(dest_pts)
                            try:
                                res = QTransform.quadToQuad(src_poly, dest_poly, trans)
                                if isinstance(res, tuple) and len(res) == 2:
                                    success, trans = res
                                elif isinstance(res, bool):
                                    success = res
                            except TypeError:
                                try:
                                    res = QTransform.quadToQuad(src_poly, dest_poly)
                                    if isinstance(res, tuple) and len(res) == 2:
                                        success, trans = (res[0] if isinstance(res[0], bool) else res[1]), (res[1] if not isinstance(res[0], bool) else res[0])
                                except Exception:
                                    pass
                                    
                        if success:
                            painter.save()
                            opacity = (0.55 if not is_front else 0.95) * inner_blend
                            painter.setOpacity(opacity)
                            clip_path = QPainterPath()
                            clip_path.addPolygon(dest_poly)
                            painter.setClipPath(clip_path)
                            painter.setRenderHint(QPainter.SmoothPixmapTransform)
                            painter.setTransform(trans, combine=True)
                            painter.drawImage(0, 0, shader_face_img)
                            painter.restore()
                            
                            # Draw inner face border & glow
                            painter.save()
                            painter.setOpacity(0.7 if not is_front else 1.0)
                            painter.setPen(QPen(QColor(color_core.red(), color_core.green(), color_core.blue(), 220), 1.2))
                            painter.setBrush(Qt.NoBrush)
                            painter.drawPolygon(poly)
                            painter.restore()
                        else:
                            painter.setBrush(QBrush(QColor(color_core.red(), color_core.green(), color_core.blue(), 35)))
                            painter.setPen(QPen(QColor(color_core.red(), color_core.green(), color_core.blue(), 180), 1.0))
                            painter.drawPolygon(poly)
                    else:
                        # Fallback / standard core
                        painter.setBrush(QBrush(QColor(color_core.red(), color_core.green(), color_core.blue(), 25)))
                        painter.setPen(QPen(QColor(color_core.red(), color_core.green(), color_core.blue(), 180), 1.0))
                        painter.drawPolygon(poly)
                painter.restore()

                # Draw Central Glowing Core Sphere/Point
                painter.save()
                p_grad = QRadialGradient(cx, cy, 14.0 * cube_scale)
                p_grad.setColorAt(0.0, QColor(255, 255, 255, 255))
                p_grad.setColorAt(0.4, QColor(color_core.red(), color_core.green(), color_core.blue(), 200))
                p_grad.setColorAt(1.0, QColor(color_core.red(), color_core.green(), color_core.blue(), 0))
                painter.setBrush(QBrush(p_grad))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(QPointF(cx, cy), 14.0 * cube_scale, 14.0 * cube_scale)
                painter.restore()
                
                # 4. Jedna ściana = jeden panel. Tekstury bez fali i skanlinii w polu liter.
                face_data = build_cube_hud_faces(parent)
                pulse_active = getattr(self, 'cube_pulse_active', False)
                cache_key = (
                    face_sz,
                    color_cube.rgba(),
                    color_core.rgba(),
                    pulse_active,
                    tuple(tuple(l) for l in face_data)
                )
                
                if (not hasattr(self, '_face_textures') or 
                    len(self._face_textures) != 6 or 
                    self._face_textures[0].width() != face_sz or 
                    getattr(self, '_face_textures_cache_key', None) != cache_key):
                    
                    if not hasattr(self, '_face_textures') or len(self._face_textures) != 6 or self._face_textures[0].width() != face_sz:
                        self._face_textures = [QImage(face_sz, face_sz, QImage.Format_ARGB32_Premultiplied) for _ in range(6)]
                    
                    for idx, lines in enumerate(face_data):
                        img = self._face_textures[idx]
                        img.fill(Qt.transparent)
                        
                        img_painter = QPainter(img)
                        img_painter.setRenderHint(QPainter.Antialiasing)
                        img_painter.setRenderHint(QPainter.TextAntialiasing)
                        unit = face_sz / 200.0

                        def _u(value):
                            return value * unit

                        img_painter.fillRect(QRectF(0, 0, face_sz, face_sz), QBrush(QColor(4, 10, 12, 236)))
                        grid_alpha = 36 if pulse_active else 22
                        img_painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), grid_alpha), max(1.0, unit)))
                        grid_step = max(8.0, _u(20))
                        gx = _u(18)
                        while gx < _u(184):
                            img_painter.drawLine(QPointF(gx, _u(14)), QPointF(gx, _u(186)))
                            gx += grid_step
                        gy = _u(18)
                        while gy < _u(184):
                            img_painter.drawLine(QPointF(_u(14), gy), QPointF(_u(186), gy))
                            gy += grid_step
                        img_painter.fillRect(QRectF(_u(14), _u(44), _u(172), _u(138)), QBrush(QColor(3, 8, 10, 228)))

                        img_painter.setBrush(Qt.NoBrush)
                        img_painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 220), max(1.2, 1.35 * unit)))
                        img_painter.drawRoundedRect(QRectF(_u(6), _u(6), _u(188), _u(188)), _u(8), _u(8))
                        img_painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 255), max(1.4, 1.7 * unit)))
                        arm = _u(14)
                        for x0, y0, dir_x, dir_y in ((_u(10), _u(10), 1, 1), (_u(190), _u(10), -1, 1), (_u(10), _u(190), 1, -1), (_u(190), _u(190), -1, -1)):
                            img_painter.drawLine(QPointF(x0, y0), QPointF(x0 + arm * dir_x, y0))
                            img_painter.drawLine(QPointF(x0, y0), QPointF(x0, y0 + arm * dir_y))

                        # Rozmiar w pikselach obrazu, nie w punktach ekranu — metryki i rysunek się zgadzają.
                        title_px = max(12, int(round(16 * unit)))
                        body_px = max(11, int(round(13 * unit)))
                        font_title = create_font("Consolas", title_px, bold=True)
                        font_body = create_font("Consolas", body_px, bold=True)
                        font_title.setPixelSize(title_px)
                        font_body.setPixelSize(body_px)
                        title_fm = QFontMetrics(font_title)
                        body_fm = QFontMetrics(font_body)
                        text_x = _u(18)
                        inner_w = max(40, int(_u(164)))
                        title = title_fm.elidedText(str(lines[0] if lines else ""), Qt.ElideRight, inner_w)
                        img_painter.setFont(font_title)
                        img_painter.setPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 255))
                        img_painter.drawText(QRectF(text_x, _u(12), inner_w, _u(24)), Qt.AlignLeft | Qt.AlignVCenter, title)
                        img_painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 170), max(1.0, unit)))
                        img_painter.drawLine(QPointF(text_x, _u(40)), QPointF(text_x + inner_w, _u(40)))

                        img_painter.setFont(font_body)
                        img_painter.setPen(QColor(236, 246, 240, 250))
                        y_pos = _u(46)
                        row_h = _u(26)
                        for line in list(lines[1:6]):
                            shown = body_fm.elidedText(str(line), Qt.ElideRight, inner_w)
                            img_painter.drawText(QRectF(text_x, y_pos, inner_w, row_h), Qt.AlignLeft | Qt.AlignVCenter, shown)
                            y_pos += row_h

                        img_painter.end()
                    
                    self._face_textures_cache_key = cache_key
                
                face_textures = self._face_textures

                # 5. Draw Outer Cube faces (depth-sorted, with perspective QTransform projection)
                outer_faces_sorted = []
                for face_idx, face in enumerate(faces):
                    avg_z = sum(outer_projected[vi][2] for vi in face) / 4.0
                    outer_faces_sorted.append((avg_z, face_idx, face))
                outer_faces_sorted.sort(key=lambda item: item[0], reverse=True) # furthest first (Painter's Algorithm)
                
                for index, (avg_z, face_idx, face) in enumerate(outer_faces_sorted):
                    p0_x, p0_y, _ = outer_projected[face[0]]
                    p1_x, p1_y, _ = outer_projected[face[1]]
                    p2_x, p2_y, _ = outer_projected[face[2]]
                    p3_x, p3_y, _ = outer_projected[face[3]]
                    
                    # Trzy najbliższe ściany niosą panele. Dalsze zostają samym drutem,
                    # żeby tekst nie przebijał przez szkło.
                    is_front = (index >= 3)
                    if not is_front:
                        painter.save()
                        painter.setBrush(QBrush(QColor(0, 0, 0, 40)))
                        painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 150), 1.15))
                        painter.drawPolygon(QPolygonF([
                            QPointF(p0_x, p0_y), QPointF(p1_x, p1_y),
                            QPointF(p2_x, p2_y), QPointF(p3_x, p3_y),
                        ]))
                        painter.restore()
                        continue

                    # Find the correct upright mapping of destination points
                    pts = [QPointF(p0_x, p0_y), QPointF(p1_x, p1_y), QPointF(p2_x, p2_y), QPointF(p3_x, p3_y)]
                    cx_q = sum(pt.x() for pt in pts) / 4.0
                    cy_q = sum(pt.y() for pt in pts) / 4.0
                    
                    # Sort vertices by screen angle relative to centroid to align with Top-Left, Top-Right, Bottom-Right, Bottom-Left
                    pts_with_angles = []
                    for pt in pts:
                        angle = math.atan2(pt.y() - cy_q, pt.x() - cx_q)
                        pts_with_angles.append((pt, angle))
                    
                    pts_with_angles.sort(key=lambda x: x[1])
                    ccw_pts = [item[0] for item in pts_with_angles]
                    
                    # Generate all 8 cyclic/reverse-cyclic permutations
                    candidates = []
                    target_angles = [-2.356, -0.785, 0.785, 2.356]
                    
                    for shift in range(4):
                        candidates.append(ccw_pts[shift:] + ccw_pts[:shift])
                        
                    cw_pts = ccw_pts[::-1]
                    for shift in range(4):
                        candidates.append(cw_pts[shift:] + cw_pts[:shift])
                        
                    best_cand = None
                    min_score = 99999.0
                    for cand in candidates:
                        score = 0.0
                        for i in range(4):
                            cand_angle = math.atan2(cand[i].y() - cy_q, cand[i].x() - cx_q)
                            diff = abs(cand_angle - target_angles[i])
                            if diff > math.pi:
                                diff = 2 * math.pi - diff
                            score += diff
                        if score < min_score:
                            min_score = score
                            best_cand = cand
                            
                    dest_pts = best_cand
                    
                    # Validate dest_pts to avoid crashes on Windows (degenerate/collinear projections)
                    is_valid_quad = True
                    if not dest_pts or len(dest_pts) != 4:
                        is_valid_quad = False
                    else:
                        # 1. Near-duplicate points check (vertices overlapping)
                        epsilon = 0.5
                        for i in range(4):
                            for j in range(i + 1, 4):
                                dx = dest_pts[i].x() - dest_pts[j].x()
                                dy = dest_pts[i].y() - dest_pts[j].y()
                                if math.hypot(dx, dy) < epsilon:
                                    is_valid_quad = False
                                    break
                            if not is_valid_quad:
                                break
                        
                        # 2. Collinear points check (any 3 points on a line)
                        if is_valid_quad:
                            triangles = [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]
                            for i, j, k in triangles:
                                x1, y1 = dest_pts[i].x(), dest_pts[i].y()
                                x2, y2 = dest_pts[j].x(), dest_pts[j].y()
                                x3, y3 = dest_pts[k].x(), dest_pts[k].y()
                                tri_area = 0.5 * abs(x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
                                if tri_area < 2.0:
                                    is_valid_quad = False
                                    break
                                    
                        # 3. Overall area check
                        if is_valid_quad:
                            x0, y0 = dest_pts[0].x(), dest_pts[0].y()
                            x1, y1 = dest_pts[1].x(), dest_pts[1].y()
                            x2, y2 = dest_pts[2].x(), dest_pts[2].y()
                            x3, y3 = dest_pts[3].x(), dest_pts[3].y()
                            area = 0.5 * abs(x0*y1 - y0*x1 + x1*y2 - y1*x2 + x2*y3 - y2*x3 + x3*y0 - y3*x0)
                            if area < 10.0:
                                is_valid_quad = False
                                
                    success = False
                    trans = QTransform()
                    if is_valid_quad:
                        src_poly = QPolygonF([QPointF(0, 0), QPointF(face_sz, 0), QPointF(face_sz, face_sz), QPointF(0, face_sz)])
                        dest_poly = QPolygonF(dest_pts)
                        
                        # Dynamic call to quadToQuad based on PyQt5/PyQt6/PySide signature
                        try:
                            # PyQt5 signature: static method quadToQuad(one, two, trans) -> bool
                            res = QTransform.quadToQuad(src_poly, dest_poly, trans)
                            if isinstance(res, tuple):
                                if len(res) == 2:
                                    success, trans = res
                            elif isinstance(res, bool):
                                success = res
                        except TypeError:
                            # PySide2/PySide6/PyQt6: quadToQuad(one, two) -> (bool, QTransform) or (QTransform, bool)
                            try:
                                res = QTransform.quadToQuad(src_poly, dest_poly)
                                if isinstance(res, tuple) and len(res) == 2:
                                    if isinstance(res[0], bool):
                                        success, trans = res[0], res[1]
                                    elif isinstance(res[1], bool):
                                        success, trans = res[1], res[0]
                            except Exception:
                                pass
                                
                    if success:
                        painter.save()
                        opacity = 0.96
                        painter.setOpacity(opacity)
                        
                        # Clip drawing to the face polygon to prevent texture/text projection artifacts from leaking outside the face boundary
                        clip_path = QPainterPath()
                        clip_path.addPolygon(dest_poly)
                        painter.setClipPath(clip_path)
                        
                        painter.setRenderHint(QPainter.SmoothPixmapTransform)
                        painter.setTransform(trans, combine=True)
                        
                        blend_factor = blend_val / 100.0
                        face_names = ["front", "back", "top", "bottom", "left", "right"]
                        face_enabled = True
                        if face_idx < len(face_names):
                            face_enabled = parent.config.get(f"cube_shader_face_{face_names[face_idx]}", True)
                            
                        if shader_face_img is not None and blend_factor > 0.0 and face_enabled:
                            painter.save()
                            painter.setOpacity(1.0 - blend_factor)
                            painter.drawImage(0, 0, face_textures[face_idx])
                            painter.setOpacity(blend_factor)
                            painter.drawImage(0, 0, shader_face_img)
                            painter.restore()
                        else:
                            painter.drawImage(0, 0, face_textures[face_idx])
                            
                        painter.restore()
                        
                        # Draw face border when successfully textured
                        painter.save()
                        painter.setOpacity(1.0)
                        painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 200), 1.5))
                        painter.setBrush(Qt.NoBrush)
                        poly = QPolygonF([QPointF(p0_x, p0_y), QPointF(p1_x, p1_y), QPointF(p2_x, p2_y), QPointF(p3_x, p3_y)])
                        painter.drawPolygon(poly)
                        painter.restore()
                    else:
                        # Fallback: Draw untextured/dashed face border
                        painter.save()
                        painter.setOpacity(0.9)
                        painter.setPen(QPen(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 50), 1.0, Qt.DashLine))
                        painter.setBrush(Qt.NoBrush)
                        poly = QPolygonF([QPointF(p0_x, p0_y), QPointF(p1_x, p1_y), QPointF(p2_x, p2_y), QPointF(p3_x, p3_y)])
                        painter.drawPolygon(poly)
                        painter.restore()

                # 6. Draw glowing corner laser dots on all 8 outer vertices
                painter.save()
                painter.setPen(Qt.NoPen)
                for idx in range(8):
                    pt_x, pt_y, _ = outer_projected[idx]
                    painter.setBrush(QBrush(QColor(color_cube.red(), color_cube.green(), color_cube.blue(), 100)))
                    painter.drawEllipse(QRectF(pt_x - 3.5, pt_y - 3.5, 7, 7))
                    painter.setBrush(QBrush(QColor(255, 255, 255, 230)))
                    painter.drawEllipse(QRectF(pt_x - 1.5, pt_y - 1.5, 3, 3))
                painter.restore()
                
                # 7. Draw animated blockchain at the bottom
                self.draw_animated_blockchain(painter, parent, w, h, c_neon, c_accent, c_highlight, cx, cy, sz_outer, outer_projected, ax, ay, az)
                
                # 7b. Stopka pieczęci pod rzędem węzłów, skrócone hashe, bez wchodzenia w kostki.
                if cfg.get("chain_watermark_overlay_enabled", True) and cfg.get("hud_show_watermark", True):
                    painter.save()
                    if hasattr(parent, "render_watermark_lines_with_meta"):
                        raw_wm = parent.render_watermark_lines_with_meta()
                    elif hasattr(parent, "render_watermark_text"):
                        raw_wm = [(i + 1, line, "left") for i, line in enumerate(parent.render_watermark_text().split("\n"))]
                    else:
                        raw_wm = []
                    from pyblock_quote import abbreviate_hashes_for_hud, dedupe_hud_watermark_items
                    wm_items = dedupe_hud_watermark_items(raw_wm)
                    painter.setFont(create_font("Consolas", 6.0, bold=True))
                    wm_fm = QFontMetrics(painter.font())

                    cy_ref = cy if cy is not None else (h * 0.48)
                    cy_chain = cy_ref + (h - 35 - cy_ref) * 0.85
                    wm_y = cy_chain + 42.0
                    max_w = max(40, int(w - 20))
                    max_y = h - 8.0
                    for l_num, l_text, l_align in wm_items:
                        if not l_text:
                            continue
                        if wm_y + 12.0 > max_y:
                            break
                        disp = abbreviate_hashes_for_hud(str(l_text))
                        shown = wm_fm.elidedText(disp, Qt.ElideRight, max_w)
                        overlay_rect = QRectF(10, wm_y, max_w, 12)
                        if _line_scrolls(cfg, l_num):
                            painter.setPen(QColor(0, 0, 0, 160))
                            _paint_ticker_line(painter, overlay_rect.translated(1, 1), shown)
                            painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 210))
                            _paint_ticker_line(painter, overlay_rect, shown)
                            wm_y += 12.0
                            continue
                        if l_align == "center":
                            a_flag = Qt.AlignHCenter | Qt.AlignVCenter
                        elif l_align == "right":
                            a_flag = Qt.AlignRight | Qt.AlignVCenter
                        else:
                            a_flag = Qt.AlignLeft | Qt.AlignVCenter

                        painter.setPen(QColor(0, 0, 0, 170))
                        painter.drawText(overlay_rect.translated(1, 1), a_flag, shown)
                        painter.setPen(QColor(c_neon.red(), c_neon.green(), c_neon.blue(), 220))
                        painter.drawText(overlay_rect, a_flag, shown)
                        wm_y += 12.0
                    painter.restore()
            
            # 8. Glossy reflections & Moving Glare sweep
            if tpl == "3d_glass_plate" and cfg.get("glass_glossy_reflection_enabled", True):
                painter.save()
                painter.setOpacity(hud_intensity)
                painter.setClipPath(bg_path)
                
                # Corner shine
                reflection_path = QPainterPath()
                reflection_path.moveTo(0, 0)
                reflection_path.lineTo(w * 0.45, 0)
                reflection_path.lineTo(0, h * 0.45)
                reflection_path.closeSubpath()
                
                ref_grad = QLinearGradient(0, 0, w * 0.3, h * 0.3)
                ref_grad.setColorAt(0, QColor(255, 255, 255, 40))
                ref_grad.setColorAt(0.5, QColor(255, 255, 255, 12))
                ref_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
                painter.fillPath(reflection_path, QBrush(ref_grad))
                
                # Sweeping glare
                glare_x = (self.anim_frame * 2.0) % (w * 2.0) - w * 0.5
                glare_path = QPainterPath()
                glare_path.moveTo(glare_x, 0)
                glare_path.lineTo(glare_x + 30, 0)
                glare_path.lineTo(glare_x - 50, h)
                glare_path.lineTo(glare_x - 80, h)
                glare_path.closeSubpath()
                
                glare_grad = QLinearGradient(glare_x - 40, 0, glare_x + 10, h)
                glare_grad.setColorAt(0, QColor(255, 255, 255, 0))
                glare_grad.setColorAt(0.5, QColor(255, 255, 255, 20))
                glare_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
                painter.fillPath(glare_path, QBrush(glare_grad))
                
                painter.restore()

            # 8.5 Przedni welon mgiełki 3D, interaktywny refleks szafiru AR i pryzmatyczny rant szkła
            if tpl == "3d_glass_plate" and cfg.get("glass_atmosphere_mist_enabled", True):
                self._paint_hud_front_optical_sheen(
                    painter,
                    w,
                    h,
                    bg_path=bg_path,
                    display_rect=display_rect,
                    display_path=display_path,
                    c_neon=c_neon,
                    c_accent=c_accent,
                    c_highlight=c_highlight,
                    hud_intensity=hud_intensity,
                    pre_xform=pre_plate_xform,
                    plate_xform_inv=plate_xform_inv,
                )
                
            # Procedural fading electrical discharges (lightning) wrapping the plate edges
            if tpl == "3d_glass_plate" and hasattr(parent, "lightning_active") and parent.lightning_active:
                # Cache the paths on the first frame (or if not cached)
                # This ensures the shape of the lightning is stable during the discharge,
                # resolving the "nervous" / frantically jumping paths.
                if not hasattr(self, "_cached_lightning") or parent.lightning_frame <= 1:
                    self._cached_lightning = self._generate_all_lightning_paths(w, h)
                
                cache = self._cached_lightning
                top_p = cache["top_p"]
                right_p = cache["right_p"]
                bottom_p = cache["bottom_p"]
                left_p = cache["left_p"]
                sparks_paths = cache["sparks_paths"]
                jumping_arcs = cache["jumping_arcs"]
                sparks_particles = cache["sparks_particles"]
                
                fade = 1.0 - (parent.lightning_frame / parent.lightning_duration)
                fade = max(0.0, min(1.0, fade))
                flicker = 0.25 + 0.75 * (random.random() > 0.3)
                
                # Dynamic current color blending (sine-based flow between theme colors)
                t_color = parent.lightning_frame * 0.2
                blend_factor = 0.5 + 0.5 * math.sin(t_color)
                current_r = int(c_neon.red() * blend_factor + c_accent.red() * (1.0 - blend_factor))
                current_g = int(c_neon.green() * blend_factor + c_accent.green() * (1.0 - blend_factor))
                current_b = int(c_neon.blue() * blend_factor + c_accent.blue() * (1.0 - blend_factor))
                current_neon = QColor(current_r, current_g, current_b)
                
                # Render semi-transparent screen flash overlay on the display panel
                painter.save()
                flash_color = QColor(255, 255, 255, int(55 * fade * flicker))
                painter.fillPath(display_path, QBrush(flash_color))
                painter.restore()
                
                # Draw a flashing cyberpunk warning overlay during lightning event ("takie komunikaty w oknie")
                painter.save()
                painter.setClipPath(display_path)
                warn_color = QColor(255, 0, 100, int(220 * fade * flicker))
                banner_rect = QRectF(display_rect.left() + 10, display_rect.bottom() - 32, display_rect.width() - 20, 16)
                painter.setPen(QPen(warn_color, 1.0))
                painter.setBrush(QBrush(QColor(6, 12, 24, int(220 * fade))))
                painter.drawRoundedRect(banner_rect, 4, 4)
                
                painter.setFont(create_font("Consolas", 7, bold=True))
                painter.setPen(warn_color)
                warn_text = f"⚡ SYSTEM OVERLOAD: BLOCK #{parent.blockheight} DETECTED ⚡"
                painter.drawText(banner_rect, Qt.AlignCenter, warn_text)
                painter.restore()
                
                painter.save()
                painter.setRenderHint(QPainter.Antialiasing)
                
                # Jitter/vibration effect to represent high-energy hum
                jx = random.uniform(-1.2, 1.2)
                jy = random.uniform(-1.2, 1.2)
                painter.translate(jx, jy)
                
                # Define draw helper for multi-layered energy look (chromatic / manga style)
                def draw_energy_paths(paths_list, outer_width, inner_width):
                    # 1. Outer Neon Glow
                    outer_glow = QColor(current_neon.red(), current_neon.green(), current_neon.blue(), int(150 * fade * flicker))
                    pen_outer = QPen(outer_glow, outer_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                    painter.setPen(pen_outer)
                    painter.setBrush(Qt.NoBrush)
                    for path in paths_list:
                        painter.drawPath(path)
                        
                    # 2. Middle Neon Accent Glow (slightly offset / chromatic layer)
                    accent_glow = QColor(c_highlight.red(), c_highlight.green(), c_highlight.blue(), int(110 * fade * flicker))
                    pen_accent = QPen(accent_glow, outer_width * 0.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                    painter.setPen(pen_accent)
                    for path in paths_list:
                        painter.drawPath(path)
                        
                    # 3. Inner White Core
                    core_color = QColor(255, 255, 255, int(255 * fade))
                    pen_core = QPen(core_color, inner_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                    painter.setPen(pen_core)
                    for path in paths_list:
                        painter.drawPath(path)
                
                # Draw the main edges and jumping arcs
                all_primary_paths = [top_p, right_p, bottom_p, left_p] + jumping_arcs
                draw_energy_paths(all_primary_paths, 8.5, 1.8)
                
                # Draw the branches (slightly thinner for hierarchy)
                draw_energy_paths(sparks_paths, 5.0, 1.0)
                
                # Draw pre-generated floating glowing spark particles (fading in place for stability)
                for sx, sy, spark_size, sp_color in sparks_particles:
                    opacity = int(220 * fade * flicker)
                    if opacity > 0:
                        painter.save()
                        painter.setPen(Qt.NoPen)
                        # Outer soft glow of particle
                        painter.setBrush(QBrush(QColor(sp_color.red(), sp_color.green(), sp_color.blue(), int(opacity * 0.45))))
                        painter.drawEllipse(QPointF(sx, sy), spark_size * 2.2, spark_size * 2.2)
                        # Inner white core of particle
                        painter.setBrush(QBrush(QColor(255, 255, 255, opacity)))
                        painter.drawEllipse(QPointF(sx, sy), spark_size * 0.8, spark_size * 0.8)
                        painter.restore()
                
                painter.restore()

            rec = getattr(self, "_gel_recipe", None)
            if rec and outer_projected and faces:
                self._paint_gel_shell(painter, outer_projected, faces, rec)

            if _plate_buf_painter is not None:
                if _plate_buf_painter.isActive():
                    _plate_buf_painter.end()
                self._active_plate_buf_painter = None
                painter = _outer_painter
                painter.save()
                painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
                painter.drawImage(
                    QRectF(
                        -_plate_bleed,
                        -_plate_bleed,
                        plate_w + 2.0 * _plate_bleed,
                        plate_h + 2.0 * _plate_bleed,
                    ),
                    _plate_buf_img,
                )
                painter.restore()
                
            # Restore perspective transform & outer canvas clip path
            painter.restore()
            bg_path = outer_bg_path

        elif tpl == "minimalist":
            block_text = f"₿ {parent.blockheight}"
            beats_text = parent._get_swatch_time()
            glyph_text = parent.current_glyph
            
            painter.save()
            painter.translate(dx2, dy2)
            painter.setFont(get_scaled_font(9, bold=True))
            
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(15, 27, block_text)
            
            painter.setPen(QColor("#A0AEC0"))
            painter.drawText(95, 27, f"|  {beats_text}")
            
            painter.setPen(QColor("#CBD5E0"))
            painter.drawText(210, 27, f"|  {glyph_text}")
            painter.restore()
            
            btn_rects = self.get_buttons_rects()
            for btn_name, r in btn_rects.items():
                if btn_name in ["audio_toggle", "spectrum_mode_toggle", "plate_visual_mode_toggle", "mesh_toggle"]:
                    continue  # Rysowany osobno w dedykowanej sekcji poniżej
                hover_op = self.button_hover_opacity.get(btn_name, 0.0)
                is_clicked = (self.clicked_button == btn_name)
                
                if btn_name == "close":
                    c_normal = QColor("#A0AEC0")
                    c_hover = QColor(231, 76, 60)
                    char = "✕"
                elif btn_name == "settings":
                    c_normal = QColor("#A0AEC0")
                    c_hover = QColor(255, 255, 255)
                    char = "⚙"
                else:
                    c_normal = QColor("#A0AEC0")
                    c_hover = QColor("#CBD5E0")
                    char = "M"
                    
                # Interpolate color based on hover opacity
                color = QColor(
                    int(c_normal.red() + (c_hover.red() - c_normal.red()) * hover_op),
                    int(c_normal.green() + (c_hover.green() - c_normal.green()) * hover_op),
                    int(c_normal.blue() + (c_hover.blue() - c_normal.blue()) * hover_op),
                    int(c_normal.alpha() + (c_hover.alpha() - c_normal.alpha()) * hover_op)
                )
                
                painter.save()
                painter.translate(dx3, dy3)
                
                # Dynamic background alpha based on hover opacity
                bg_alpha = int(0 + 40 * hover_op)
                if is_clicked:
                    bg_alpha = 60
                
                painter.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), bg_alpha)))
                painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), int(30 + 50 * hover_op)), 1))
                painter.drawRoundedRect(QRectF(r), 3, 3)
                
                painter.setFont(create_font("Segoe UI", 9, bold=True))
                painter.setPen(color)
                painter.drawText(QRectF(r), Qt.AlignCenter, char)
                
                # Click ripples
                if hasattr(self, "button_ripples") and self.button_ripples:
                    for rip in self.button_ripples:
                        if rip["btn"] == btn_name:
                            painter.save()
                            clip_path = QPainterPath()
                            clip_path.addRoundedRect(QRectF(r), 3, 3)
                            painter.setClipPath(clip_path)
                            
                            cx = rip["x"] - dx3
                            cy = rip["y"] - dy3
                            ripple_color = QColor(255, 255, 255, int(130 * rip["alpha"]))
                            painter.setBrush(QBrush(ripple_color))
                            painter.setPen(Qt.NoPen)
                            painter.drawEllipse(QPointF(cx, cy), rip["radius"], rip["radius"])
                            painter.restore()
                            
                painter.restore()

        elif tpl == "cyberpunk":
            painter.save()
            painter.translate(dx2, dy2)
            font_title = get_scaled_font(10, bold=True)
            draw_shadowed_text(painter, 15, 25, f"₿ {parent.blockheight}", font_title, QColor("#ffff00"))
            
            font_sec = get_scaled_font(9)
            draw_shadowed_text(painter, 0, 0, parent._get_swatch_time(), font_sec, QColor("#00ffff"),
                               anchor_rect=QRectF(15, 10, w - 50, 20).translated(dx2, dy2),
                               align_flags=int(Qt.AlignRight | Qt.AlignVCenter))
            painter.restore()
            
            painter.save()
            painter.translate(dx1, dy1)
            painter.setPen(QPen(QColor("#ff00ff"), 1))
            painter.drawLine(15, 35, wi - 15, 35)
            painter.drawLine(15, 35, 20, 40)
            painter.drawLine(wi - 15, 35, wi - 20, 40)
            painter.restore()
            
            painter.save()
            painter.translate(dx3, dy3)
            font_glyph = get_scaled_font(20, bold=True)
            painter.setFont(font_glyph)
            painter.setPen(QColor("#ff00ff"))
            painter.drawText(17, 67, parent.current_glyph)
            painter.setPen(QColor("#00ffff"))
            painter.drawText(15, 65, parent.current_glyph)
            
            font_seal = get_scaled_font(8)
            seal_disp = parent.seal_id
            if len(seal_disp) > 18:
                seal_disp = seal_disp[:18] + "..."
            draw_shadowed_text(painter, 0, 0, seal_disp, font_seal, QColor("#00ff00"),
                               anchor_rect=QRectF(15, 50, w - 30, 20).translated(dx3, dy3),
                               align_flags=int(Qt.AlignRight | Qt.AlignVCenter))
            painter.restore()
            
            painter.save()
            painter.translate(dx1, dy1)
            painter.setBrush(QBrush(QColor(15, 10, 25, 200)))
            painter.setPen(QPen(QColor("#ff00ff"), 1.2))
            box_rect = QRectF(15, 85, wi - 30, 95)
            painter.drawRoundedRect(box_rect, 4, 4)
            
            # Cyberpunk Matrix Rain in the text box background
            if cfg.get("crt_scanlines_enabled", True) and hasattr(self, "matrix_streams") and self.matrix_streams:
                painter.save()
                box_path = QPainterPath()
                box_path.addRoundedRect(box_rect, 4, 4)
                painter.setClipPath(box_path)
                painter.setFont(create_font("Consolas", 6, bold=True))
                for stream in self.matrix_streams:
                    col_x = stream["x"]
                    if 16 <= col_x <= wi - 16:
                        y_pos = stream["y"]
                        for char_idx, char in enumerate(stream["chars"]):
                            char_y = y_pos - char_idx * 10
                            if 86 <= char_y <= 178:
                                if char_idx == 0:
                                    color = QColor(255, 255, 255, 110)
                                else:
                                    alpha = int(max(0, 90 * (1.0 - char_idx / stream["length"])))
                                    color = QColor(0, 255, 255, int(alpha * 0.15))
                                painter.setPen(color)
                                painter.drawText(int(col_x), int(char_y), char)
                painter.restore()
                
            painter.setPen(QPen(QColor("#00ffff"), 1.5))
            painter.drawLine(12, 82, 22, 82)
            painter.drawLine(12, 82, 12, 92)
            painter.drawLine(wi - 12, 183, wi - 22, 183)
            painter.drawLine(wi - 12, 183, wi - 12, 173)
            painter.restore()
            
            painter.save()
            painter.translate(dx2, dy2)
            font_watermark = get_scaled_font(8)
            w_text = parent.render_watermark_text()
            draw_shadowed_text(painter, 0, 0, w_text, font_watermark, QColor("#00ffff"),
                               anchor_rect=QRectF(23, 90, w - 110, 85).translated(dx2, dy2),
                               align_flags=int(Qt.AlignLeft | Qt.AlignTop))
            painter.restore()
            
            painter.save()
            painter.translate(dx3, dy3)
            qr_pix = parent.get_qr_pixmap(w_text, size=75)
            if qr_pix and cfg.get("watermark_style") == "qrcode":
                painter.drawPixmap(wi - 95, 95, 70, 70, qr_pix)
            painter.restore()
            
            self.draw_ecm_progress_bar_cyber(painter, 15, h - 18, w - 30, 10, dx1, dy1, dx3, dy3)

        elif tpl == "console":
            theme_color = QColor("#33ff33")
            
            # RYSOWANIE MATRIX DIGITAL RAIN W TLE KONSOLI
            if cfg.get("crt_scanlines_enabled", True) and hasattr(self, "matrix_streams") and self.matrix_streams:
                painter.save()
                painter.setClipPath(bg_path)
                painter.setFont(create_font("Consolas", 6, bold=True))
                for stream in self.matrix_streams:
                    col_x = stream["x"]
                    y_pos = stream["y"]
                    for char_idx, char in enumerate(stream["chars"]):
                        char_y = y_pos - char_idx * 10
                        if 0 <= char_y <= h:
                            if char_idx == 0:
                                color = QColor(255, 255, 255, 100)
                            else:
                                alpha = int(max(0, 90 * (1.0 - char_idx / stream["length"])))
                                color = QColor(theme_color.red(), theme_color.green(), theme_color.blue(), int(alpha * 0.12))
                            painter.setPen(color)
                            painter.drawText(int(col_x), int(char_y), char)
                painter.restore()

            lines = [
                "VERITAS TERMINAL L3 - BOOT SUCCESSFUL",
                f"BLOCK:     {parent.blockheight}",
                f"BEATS:     {parent._get_swatch_time()}",
                f"GLYPH:     {parent.current_glyph}",
                f"SEAL:      {parent.seal_id[:20]}...",
                "------------------------------------",
                "STAMP DATA:"
            ]
            w_text = parent.render_watermark_text()
            for w_line in w_text.split("\n"):
                lines.append(f"  {w_line}")
                
            is_blink = (int(time.time() * 2) % 2 == 0)
            if is_blink:
                lines[-1] += "_"
            else:
                lines[-1] += " "
                
            painter.save()
            painter.translate(dx2, dy2)
            font_console = get_scaled_font(8)
            
            y_offset = 25
            for line in lines:
                if not line.startswith("  ") and not line.startswith("-") and "BOOT" not in line:
                    disp = "> " + line
                else:
                    disp = "  " + line
                draw_shadowed_text(painter, 15, y_offset, disp, font_console, theme_color)
                y_offset += 15
            painter.restore()
            
            self.draw_ecm_progress_bar_console(painter, 15, h - 22, w - 30, 8, dx1, dy1, dx3, dy3, theme_color)

        elif tpl == "compact":
            painter.save()
            painter.translate(dx2, dy2)
            font_title = get_scaled_font(9, bold=True)
            draw_shadowed_text(painter, 12, 20, f"₿ {parent.blockheight}", font_title, QColor("#FFB300"))
            
            font_sec = get_scaled_font(8)
            draw_shadowed_text(painter, 0, 0, parent._get_swatch_time(), font_sec, QColor("#8899AA"),
                               anchor_rect=QRectF(12, 8, w - 45, 16).translated(dx2, dy2),
                               align_flags=int(Qt.AlignRight | Qt.AlignVCenter))
            painter.restore()
            
            painter.save()
            painter.translate(dx3, dy3)
            font_glyph = get_scaled_font(14, bold=True)
            draw_shadowed_text(painter, 12, 45, parent.current_glyph, font_glyph, QColor("#00D4FF"))
            
            font_seal = get_scaled_font(7)
            seal_disp = parent.seal_id
            if len(seal_disp) > 12:
                seal_disp = seal_disp[:12] + "..."
            draw_shadowed_text(painter, 0, 0, seal_disp, font_seal, QColor(128, 128, 128),
                               anchor_rect=QRectF(12, 35, w - 24, 16).translated(dx3, dy3),
                               align_flags=int(Qt.AlignRight | Qt.AlignVCenter))
            painter.restore()
            
            painter.save()
            painter.translate(dx1, dy1)
            painter.setBrush(QBrush(QColor(0, 0, 0, 45)))
            painter.setPen(QPen(QColor(255, 255, 255, 15), 1))
            painter.drawRoundedRect(12, 60, wi - 24, 65, 5, 5)
            painter.restore()
            
            painter.save()
            painter.translate(dx2, dy2)
            font_watermark = get_scaled_font(7)
            w_text = parent.render_watermark_text()
            draw_shadowed_text(painter, 0, 0, w_text, font_watermark, QColor(0, 212, 255, 180),
                               anchor_rect=QRectF(18, 64, w - 85, 57).translated(dx2, dy2),
                               align_flags=int(Qt.AlignLeft | Qt.AlignTop))
            painter.restore()
            
            painter.save()
            painter.translate(dx3, dy3)
            qr_pix = parent.get_qr_pixmap(w_text, size=50)
            if qr_pix and cfg.get("watermark_style") == "qrcode":
                painter.drawPixmap(wi - 68, 68, 50, 50, qr_pix)
            painter.restore()
            
            self.draw_ecm_progress_bar(painter, 12, h - 16, w - 24, 8, dx1, dy1, dx3, dy3)
        else:  # classic
            painter.save()
            painter.translate(dx2, dy2)
            font_title = get_scaled_font(10, bold=True)
            draw_shadowed_text(painter, 15, 25, f"₿ {parent.blockheight}", font_title, QColor("#FFB300"))
            
            font_sec = get_scaled_font(9)
            draw_shadowed_text(painter, 0, 0, parent._get_swatch_time(), font_sec, QColor("#8899AA"),
                               anchor_rect=QRectF(15, 10, w - 50, 20).translated(dx2, dy2),
                               align_flags=int(Qt.AlignRight | Qt.AlignVCenter))
            painter.restore()
            
            painter.save()
            painter.translate(dx1, dy1)
            painter.setPen(QColor(255, 255, 255, 20))
            painter.drawLine(15, 35, wi - 15, 35)
            painter.restore()
            
            painter.save()
            painter.translate(dx3, dy3)
            font_glyph = get_scaled_font(20, bold=True)
            draw_shadowed_text(painter, 15, 65, parent.current_glyph, font_glyph, QColor("#00D4FF"))
            
            font_seal = get_scaled_font(8)
            seal_disp = parent.seal_id
            if len(seal_disp) > 18:
                seal_disp = seal_disp[:18] + "..."
            draw_shadowed_text(painter, 0, 0, seal_disp, font_seal, QColor(128, 128, 128),
                               anchor_rect=QRectF(15, 50, w - 30, 20).translated(dx3, dy3),
                               align_flags=int(Qt.AlignRight | Qt.AlignVCenter))
            painter.restore()
            
            painter.save()
            painter.translate(dx1, dy1)
            painter.setBrush(QBrush(QColor(0, 0, 0, 45)))
            painter.setPen(QPen(QColor(255, 255, 255, 15), 1))
            painter.drawRoundedRect(15, 85, wi - 30, 95, 6, 6)
            painter.restore()
            
            painter.save()
            painter.translate(dx2, dy2)
            font_watermark = get_scaled_font(8)
            w_text = parent.render_watermark_text()
            draw_shadowed_text(painter, 0, 0, w_text, font_watermark, QColor(0, 212, 255, 180),
                               anchor_rect=QRectF(23, 90, w - 110, 85).translated(dx2, dy2),
                               align_flags=int(Qt.AlignLeft | Qt.AlignTop))
            painter.restore()
            
            painter.save()
            painter.translate(dx3, dy3)
            qr_pix = parent.get_qr_pixmap(w_text, size=75)
            if qr_pix and cfg.get("watermark_style") == "qrcode":
                painter.drawPixmap(wi - 95, 95, 70, 70, qr_pix)
            painter.restore()
            
            self.draw_ecm_progress_bar(painter, 15, h - 18, w - 30, 10, dx1, dy1, dx3, dy3)

        # ── Frame ripples render (sesja /7777): kręgi wody na rantcie ──
        if (tpl == "3d_glass_plate" and cfg.get("frame_ripples_enabled", True)
                and hasattr(self, "frame_ripple_trail") and self.frame_ripple_trail):
            pal_fx = parent.get_theme_palette()
            # Gdy główne kręgi wodne są aktywne, rant dodaje tylko subtelny okrągły akcent (zero owalnych artefaktów)
            rim_scale = 0.35 if cfg.get("water_ripples_enabled", True) else 1.0
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing, True)
            for rip in self.frame_ripple_trail:
                a = max(0.0, min(1.0, float(rip["age"])))
                sa = a * a * (3.0 - 2.0 * a) * rim_scale
                if sa <= 0.01:
                    continue
                center = QPointF(float(rip["x"]), float(rip["y"]))
                rad = max(1.0, float(rip["radius"]))
                ring = QColor(pal_fx["c_neon"].red(), pal_fx["c_neon"].green(),
                              pal_fx["c_neon"].blue(), int(145 * sa))
                painter.setPen(QPen(ring, 1.4))
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(center, rad, rad)
                painter.setPen(QPen(QColor(255, 255, 255, int(85 * sa)), 0.85))
                painter.drawEllipse(center, rad * 0.58, rad * 0.58)
            painter.restore()

        # Draw Ambient Sparks particles (floating neon sparks)
        if tpl in ["glass_shadow", "3d_glass_plate", "cyberpunk", "3d_cube", "shader_cube"] and hasattr(self, "ambient_particles") and self.ambient_particles:
            painter.save()
            painter.setClipPath(bg_path)
            if tpl == "cyberpunk":
                spark_color_base = QColor(255, 0, 255)
            elif tpl in ["3d_cube", "shader_cube"]:
                if getattr(self, 'cube_pulse_active', False):
                    hue = int((self.anim_frame * 6) % 360)
                    spark_color_base = QColor.fromHsl(hue, 255, 140)
                else:
                    spark_color_base = QColor(0, 212, 255)
            elif tpl == "3d_glass_plate":
                neon_theme = cfg.get("glass_neon_theme", "veritas")
                if neon_theme == "cyberpunk": spark_color_base = QColor(255, 0, 255)
                elif neon_theme == "matrix": spark_color_base = QColor(57, 255, 20)
                elif neon_theme == "outrun": spark_color_base = QColor(255, 0, 127)
                elif neon_theme == "toxic": spark_color_base = QColor(204, 255, 0)
                elif neon_theme == "icefire": spark_color_base = QColor(0, 191, 255)
                elif neon_theme == "bitcoin": spark_color_base = QColor(247, 147, 26)
                else: spark_color_base = QColor(0, 212, 255)
            else:
                spark_color_base = QColor(0, 212, 255)
                
            for p in self.ambient_particles:
                alpha = int(180 * p["alpha"])
                color = QColor(spark_color_base.red(), spark_color_base.green(), spark_color_base.blue(), alpha)
                painter.setPen(Qt.NoPen)
                
                # Glowing halo
                glow_color = QColor(spark_color_base.red(), spark_color_base.green(), spark_color_base.blue(), int(alpha * 0.35))
                painter.setBrush(QBrush(glow_color))
                painter.drawEllipse(QRectF(p["x"] - p["size"], p["y"] - p["size"], p["size"] * 2, p["size"] * 2))
                
                # Core
                painter.setBrush(QBrush(color))
                painter.drawEllipse(QRectF(p["x"] - p["size"] * 0.5, p["y"] - p["size"] * 0.5, p["size"], p["size"]))
            painter.restore()

        # Draw buttons for non-minimalist / non-circle / non-3d-cube / non-3d-glass-plate templates
        if tpl not in ["minimalist", "3d_cube", "shader_cube", "3d_glass_plate"]:
            btn_rects = self.get_buttons_rects()
            hovered = self.get_hovered_button(self.hover_pos)
            
            # Determine color palettes based on active theme
            if tpl == "cyberpunk":
                c_close_bg_hover = QColor(231, 76, 60, 60)
                c_close_text_hover = QColor(231, 76, 60)
                c_close_bg_normal = QColor(231, 76, 60, 30)
                c_close_text_normal = QColor(231, 76, 60, 200)
                c_close_border = QColor(255, 0, 255, 80)

                c_set_bg_hover = QColor(0, 255, 255, 60)
                c_set_text_hover = QColor(0, 255, 255)
                c_set_bg_normal = QColor(0, 255, 255, 20)
                c_set_text_normal = QColor(0, 255, 255, 200)
                c_set_border = QColor(255, 0, 255, 80)

                c_mon_bg_hover = QColor(255, 0, 128, 60)
                c_mon_text_hover = QColor(255, 0, 128)
                c_mon_bg_normal = QColor(255, 0, 128, 30)
                c_mon_text_normal = QColor(255, 0, 128, 200)
                c_mon_border = QColor(0, 255, 255, 80)
            elif tpl == "console":
                c_close_bg_hover = QColor(231, 76, 60, 60)
                c_close_text_hover = QColor(231, 76, 60)
                c_close_bg_normal = QColor(231, 76, 60, 30)
                c_close_text_normal = QColor(231, 76, 60, 200)
                c_close_border = QColor(0, 255, 65, 80)

                c_set_bg_hover = QColor(0, 255, 65, 60)
                c_set_text_hover = QColor(0, 255, 65)
                c_set_bg_normal = QColor(0, 255, 65, 20)
                c_set_text_normal = QColor(0, 255, 65, 200)
                c_set_border = QColor(0, 255, 65, 80)

                c_mon_bg_hover = QColor(0, 255, 65, 60)
                c_mon_text_hover = QColor(0, 255, 65)
                c_mon_bg_normal = QColor(0, 255, 65, 30)
                c_mon_text_normal = QColor(0, 255, 65, 200)
                c_mon_border = QColor(0, 255, 65, 80)
            else: # glass_shadow, classic
                c_close_bg_hover = QColor(231, 76, 60, 80)
                c_close_text_hover = QColor(231, 76, 60)
                c_close_bg_normal = QColor(231, 76, 60, 40)
                c_close_text_normal = QColor(231, 76, 60, 200)
                c_close_border = QColor(231, 76, 60, 100)

                c_set_bg_hover = QColor(255, 255, 255, 40)
                c_set_text_hover = QColor(255, 255, 255)
                c_set_bg_normal = QColor(255, 255, 255, 20)
                c_set_text_normal = QColor(255, 255, 255, 200)
                c_set_border = QColor(255, 255, 255, 50)

                c_mon_bg_hover = QColor(0, 212, 255, 60)
                c_mon_text_hover = QColor(0, 212, 255)
                c_mon_bg_normal = QColor(0, 212, 255, 30)
                c_mon_text_normal = QColor(0, 212, 255, 200)
                c_mon_border = QColor(0, 212, 255, 80)
            
            for btn_name, r in btn_rects.items():
                if btn_name in ["audio_toggle", "spectrum_mode_toggle", "plate_visual_mode_toggle", "mesh_toggle"]:
                    continue  # Rysowany osobno w dedykowanej sekcji nagłówka / paska
                hover_op = self.button_hover_opacity.get(btn_name, 0.0)
                is_clicked = (self.clicked_button == btn_name)
                
                if btn_name == "close":
                    bg_norm, bg_hov = c_close_bg_normal, c_close_bg_hover
                    text_norm, text_hov = c_close_text_normal, c_close_text_hover
                    border_color = c_close_border
                    char = "✕"
                elif btn_name == "settings":
                    bg_norm, bg_hov = c_set_bg_normal, c_set_bg_hover
                    text_norm, text_hov = c_set_text_normal, c_set_text_hover
                    border_color = c_set_border
                    char = "⚙ Ustawienia"
                elif btn_name == "monitor":
                    bg_norm, bg_hov = c_mon_bg_normal, c_mon_bg_hover
                    text_norm, text_hov = c_mon_text_normal, c_mon_text_hover
                    border_color = c_mon_border
                    char = "EEV Monitor"
                else:
                    bg_norm, bg_hov = c_set_bg_normal, c_set_bg_hover
                    text_norm, text_hov = c_set_text_normal, c_set_text_hover
                    border_color = c_set_border
                    char = btn_name.capitalize()
                    
                # Płynna interpolacja kolorów tła i tekstu na bazie hover_op
                bg_color = QColor(
                    int(bg_norm.red() + (bg_hov.red() - bg_norm.red()) * hover_op),
                    int(bg_norm.green() + (bg_hov.green() - bg_norm.green()) * hover_op),
                    int(bg_norm.blue() + (bg_hov.blue() - bg_norm.blue()) * hover_op),
                    int(bg_norm.alpha() + (bg_hov.alpha() - bg_norm.alpha()) * hover_op)
                )
                text_color = QColor(
                    int(text_norm.red() + (text_hov.red() - text_norm.red()) * hover_op),
                    int(text_norm.green() + (text_hov.green() - text_norm.green()) * hover_op),
                    int(text_norm.blue() + (text_hov.blue() - text_norm.blue()) * hover_op),
                    int(text_norm.alpha() + (text_hov.alpha() - text_norm.alpha()) * hover_op)
                )
                
                painter.save()
                painter.translate(dx3, dy3)
                
                # Zewnętrzny neonowy glow dla hover
                if hover_op > 0:
                    glow_pen = QPen(QColor(border_color.red(), border_color.green(), border_color.blue(), int(95 * hover_op)), 1.5)
                    painter.setPen(glow_pen)
                    painter.setBrush(Qt.NoBrush)
                    painter.drawRoundedRect(QRectF(r).adjusted(-1, -1, 1, 1), 4.5, 4.5)
                    
                painter.setBrush(QBrush(bg_color))
                painter.setPen(QPen(border_color, 1))
                painter.drawRoundedRect(QRectF(r), 4, 4)
                
                painter.setFont(create_font("Segoe UI", 8, bold=True))
                painter.setPen(text_color)
                painter.drawText(QRectF(r), Qt.AlignCenter, char)
                
                # Fale kliknięcia (Click Ripples)
                if hasattr(self, "button_ripples") and self.button_ripples:
                    for rip in self.button_ripples:
                        if rip["btn"] == btn_name:
                            painter.save()
                            clip_path = QPainterPath()
                            clip_path.addRoundedRect(QRectF(r), 4, 4)
                            painter.setClipPath(clip_path)
                            
                            cx = rip["x"] - dx3
                            cy = rip["y"] - dy3
                            ripple_color = QColor(255, 255, 255, int(130 * rip["alpha"]))
                            painter.setBrush(QBrush(ripple_color))
                            painter.setPen(Qt.NoPen)
                            painter.drawEllipse(QPointF(cx, cy), rip["radius"], rip["radius"])
                            painter.restore()
                            
                painter.restore()



        # ─── Animated Stamping Progress Bar (overlay at widget bottom) ───
        parent = self.window()
        if parent and hasattr(parent, 'stamp_progress_active'):
            if parent.stamp_progress_active:
                self.stamp_bar_opacity = min(1.0, self.stamp_bar_opacity + 0.08)
            else:
                self.stamp_bar_opacity = max(0.0, self.stamp_bar_opacity - 0.03)

            if self.stamp_bar_opacity > 0.01:
                painter.save()
                painter.resetTransform()  # Draw in physical (unscaled) coordinates

                bar_h = 6
                bar_y = self.height() - bar_h
                bar_w = self.width()
                alpha_base = int(220 * self.stamp_bar_opacity)

                # Background track
                painter.setBrush(QBrush(QColor(0, 0, 0, int(120 * self.stamp_bar_opacity))))
                painter.setPen(Qt.NoPen)
                painter.drawRect(0, bar_y, bar_w, bar_h)

                # Fill
                if parent.stamp_progress_max > 0:
                    fill_ratio = parent.stamp_progress_val / parent.stamp_progress_max
                else:
                    fill_ratio = 0.0
                fill_w = int(bar_w * fill_ratio)

                # Pulsating gradient
                pulse = 0.5 + 0.5 * math.sin(self.anim_frame * 0.15)
                r1 = int(0 + 245 * pulse)
                g1 = int(212 - 46 * pulse)
                b1 = int(255 - 220 * pulse)

                grad = QLinearGradient(0, bar_y, fill_w, bar_y)
                grad.setColorAt(0.0, QColor(r1, g1, b1, alpha_base))
                grad.setColorAt(1.0, QColor(0, 212, 255, alpha_base))
                painter.setBrush(QBrush(grad))
                painter.drawRect(0, bar_y, fill_w, bar_h)

                # Tiny text label
                if parent.stamp_progress_text:
                    painter.setFont(create_font("Consolas", 7))
                    painter.setPen(QColor(255, 255, 255, alpha_base))
                    label = f"{parent.stamp_progress_text} ({parent.stamp_progress_val}/{parent.stamp_progress_max})"
                    painter.drawText(QRectF(4, bar_y - 14, bar_w - 8, 14), Qt.AlignLeft | Qt.AlignBottom, label)

                painter.restore()

class EEVMonitorPanel(QWidget):
    """Panel monitorujący parametry EEV oraz symulator BCI."""
    def __init__(self, parent_widget: TimechainWidgetQt):
        super().__init__(parent_widget)
        self.parent_widget = parent_widget
        self.bci_labels = []
        self.eev_labels = []
        self.attention_metric = 0.60
        self.setMinimumHeight(260)
        self.init_ui()
        self.apply_theme_stylesheet()

    def init_ui(self):
        self.main_frame = QFrame(self)
        self.main_frame.setObjectName("MainFrame")

        layout = QVBoxLayout(self.main_frame)
        
        # Tytuł sekcji
        self.title_lbl = QLabel("Veritas L3 Epistemic Monitor", self)
        self.title_lbl.setFont(create_font("Segoe UI", 10, bold=True))
        layout.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel("(BCI & EEV Simulator — Proof-of-Concept)", self)
        self.subtitle_lbl.setFont(create_font("Segoe UI", 8, italic=True))
        layout.addWidget(self.subtitle_lbl)

        # Zakładka EEV i BCI
        self.tabs = QTabWidget(self)
        configure_unclipped_tabs(self.tabs)

        # TAB 1: EEV Metrics
        eev_tab = QWidget()
        eev_layout = QVBoxLayout(eev_tab)
        
        eev = self.parent_widget.eev
        self.mt_bar = self._create_metric_bar("Masa Temporalna (M_T)", int(eev.M_T * 100), eev_layout)
        self.me_bar = self._create_metric_bar("Masa Epistemiczna (M_E)", int(min(1.0, eev.M_E) * 100), eev_layout)
        self.friction_bar = self._create_metric_bar("Tarcie Topologiczne (F)", int(eev.F_XYZW * 100), eev_layout)
        self.dissonance_bar = self._create_metric_bar("Dysonans Epistemiczny (D)", int(eev.D_epistemic * 100), eev_layout)
        self.uncertainty_bar = self._create_metric_bar("Niepewność Ścieżki (U_path)", int((eev.U_path / 0.55) * 100), eev_layout)
        
        self.tabs.addTab(eev_tab, "EEV State")

        # TAB 2: BCI Emulator
        bci_tab = QWidget()
        bci_layout = QVBoxLayout(bci_tab)
        
        # Suwak Gamma
        self.gamma_slider = self._create_slider("Gamma Band (Aktywacja)", 60, bci_layout, self.update_bci)
        # Suwak Alpha
        self.alpha_slider = self._create_slider("Alpha Band (Tłumienie)", 40, bci_layout, self.update_bci)
        # Suwak wysiłku
        self.effort_slider = self._create_slider("Cognitive Effort", 70, bci_layout, self.update_bci)
        
        # Wyświetlanie Attention Metric
        self.attention_lbl = QLabel("Attention Focus (Pi_attention): 0.60", self)
        self.attention_lbl.setFont(create_font("Consolas", 8))
        bci_layout.addWidget(self.attention_lbl)

        self.tabs.addTab(bci_tab, "BCI Emulator")

        layout.addWidget(self.tabs)

        # Zamknięcie monitora
        self.btn_close = QPushButton("Close Panel", self)
        self.btn_close.setFont(create_font("Segoe UI", 8, bold=True))
        self.btn_close.clicked.connect(self.parent_widget.collapse_monitor)
        layout.addWidget(self.btn_close)

        # Layout głównego panelu
        window_layout = QVBoxLayout(self)
        window_layout.setContentsMargins(0, 5, 0, 0)
        window_layout.addWidget(self.main_frame)

    def _create_metric_bar(self, label_text: str, default_val: int, layout: QVBoxLayout) -> QProgressBar:
        lbl = QLabel(label_text, self)
        lbl.setFont(create_font("Segoe UI", 7))
        layout.addWidget(lbl)
        self.eev_labels.append(lbl)
        
        bar = QProgressBar(self)
        bar.setValue(default_val)
        bar.setTextVisible(True)
        bar.setFont(create_font("Consolas", 7))
        layout.addWidget(bar)
        return bar

    def _create_slider(self, label_text: str, default_val: int, layout: QVBoxLayout, callback) -> QSlider:
        lbl = QLabel(label_text, self)
        lbl.setFont(create_font("Segoe UI", 7))
        layout.addWidget(lbl)
        self.bci_labels.append(lbl)

        slider = QSlider(Qt.Horizontal, self)
        slider.setMinimum(0)
        slider.setMaximum(100)
        slider.setValue(default_val)
        slider.valueChanged.connect(callback)
        layout.addWidget(slider)
        return slider

    def apply_theme_stylesheet(self):
        parent = self.parent_widget
        palette = parent.get_theme_palette()
        
        bg_frame = palette["bg_css"]
        border_color = palette["border_css"]
        title_color = palette["hex_neon"]
        subtitle_color = palette["hex_accent"]
        tab_bg = "rgba(255, 255, 255, 0.06)"
        tab_selected_bg = palette["hover_css"]
        tab_selected_color = "#FFFFFF"
        tab_selected_border = palette["border_css"]
        chunk_color = palette["hex_neon"]
        handle_color = palette["hex_accent"]
        btn_bg = palette["hover_css"]
        btn_border = palette["border_css"]
        btn_text = palette["hex_accent"]
        btn_hover_bg = palette["checked_css"]

        self.main_frame.setStyleSheet(f"""
            QFrame#MainFrame {{
                background-color: {bg_frame};
                border: 1px solid {border_color};
                border-radius: 8px;
            }}
        """)
        
        self.title_lbl.setStyleSheet(f"color: {title_color}; background: transparent; border: none;")
        self.subtitle_lbl.setStyleSheet(f"color: {subtitle_color}; background: transparent; border: none;")
        
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 1px solid {border_color};
                background: transparent;
            }}
            QTabBar::tab {{
                background: {tab_bg};
                color: {subtitle_color};
                padding: 5px;
                border-radius: 4px;
                margin-right: 2px;
            }}
            QTabBar::tab:selected {{
                background: {tab_selected_bg};
                color: {tab_selected_color};
                border: 1px solid {tab_selected_border};
            }}
        """)
        
        slider_qss = f"""
            QSlider::groove:horizontal {{
                border: 1px solid {border_color};
                height: 4px;
                background: {tab_bg};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {handle_color};
                border: none;
                width: 10px;
                height: 10px;
                margin: -3px 0;
                border-radius: 5px;
            }}
        """
        self.gamma_slider.setStyleSheet(slider_qss)
        self.alpha_slider.setStyleSheet(slider_qss)
        self.effort_slider.setStyleSheet(slider_qss)
        
        bar_qss = f"""
            QProgressBar {{
                border: none;
                border-radius: 2px;
                background-color: {tab_bg};
                color: {subtitle_color};
                text-align: right;
                height: 8px;
            }}
            QProgressBar::chunk {{
                background-color: {chunk_color};
                border-radius: 2px;
            }}
        """
        self.mt_bar.setStyleSheet(bar_qss)
        self.me_bar.setStyleSheet(bar_qss)
        self.friction_bar.setStyleSheet(bar_qss)
        self.dissonance_bar.setStyleSheet(bar_qss)
        self.uncertainty_bar.setStyleSheet(bar_qss)
        
        for lbl in self.bci_labels:
            lbl.setStyleSheet(f"color: {subtitle_color}; background: transparent; border: none;")
            
        for lbl in self.eev_labels:
            lbl.setStyleSheet(f"color: {subtitle_color}; background: transparent; border: none;")
            
        # Attention Label status
        if self.attention_metric < 0.35:
            self.attention_lbl.setStyleSheet("color: #E74C3C; background: transparent; border: none;")
        else:
            self.attention_lbl.setStyleSheet(f"color: {title_color}; background: transparent; border: none;")
            
        self.btn_close.setStyleSheet(f"""
            QPushButton {{
                background-color: {btn_bg};
                color: {btn_text};
                border: 1px solid {btn_border};
                border-radius: 4px;
                padding: 4px;
            }}
            QPushButton:hover {{
                background-color: {btn_hover_bg};
            }}
        """)

    def update_bci(self):
        """Aktualizacja precyzji wariacyjnej (Pi_attention) na podstawie stanu BCI."""
        self.gamma_power = self.gamma_slider.value() / 100.0
        self.alpha_power = max(0.01, self.alpha_slider.value() / 100.0)
        self.cognitive_effort = self.effort_slider.value() / 100.0
        
        # Formuła spektralna BCI
        self.attention_metric = self.gamma_power / (self.alpha_power + self.gamma_power)
        self.parent_widget.attention_metric = self.attention_metric
        
        self.attention_lbl.setText(f"Attention Focus (Pi_attention): {self.attention_metric:.2f}")
        
        # Uaktualnienie niepewności wektora EEV w czasie rzeczywistym
        self.parent_widget.eev.U_path = max(0.01, (1.0 - self.attention_metric) * 0.55)
        self.parent_widget.eev.D_epistemic = max(0.01, self.cognitive_effort * 0.15)
        self.parent_widget.eev.M_E = max(0.01, 1.0 - self.parent_widget.eev.U_path * 0.5)
        
        # Aplikujemy dynamicznie zmieniony styl dla attention_lbl i reszty panelu
        self.apply_theme_stylesheet()
        self.update_eev_display()

    def update_eev_display(self):
        """Uaktualnia stan wszystkich pasków postępu na podstawie wektora EEV."""
        eev = self.parent_widget.eev
        self.mt_bar.setValue(int(eev.M_T * 100))
        self.me_bar.setValue(int(min(1.0, eev.M_E) * 100))
        self.friction_bar.setValue(int(eev.F_XYZW * 100))
        self.dissonance_bar.setValue(int(eev.D_epistemic * 100))
        self.uncertainty_bar.setValue(int((eev.U_path / 0.55) * 100))

_CURRENT_LANG = "pl"

# P3 (2026-08-26): snapshot ORYGINAŁÓW załatanych metod Qt — klucz do idempotencji.
# Dawniej każda zmiana języka nawijała NOWĄ warstwę wrapperów (orig_* łapał poprzedni
# wrapper) → narzut rósł z liczbą przełączeń i mnożył się na każdym setText/drawText.
_QT_TRANSLATION_PATCH_ORIGINALS = {}


def _restore_qt_translation_patches():
    """Przywraca oryginalne metody Qt po monkey-patch i18n.

    FIX (2026-08-26) — dwa pułapki PyQt5, potwierdzone empirycznie:
    1. setattr(cls, attr, getattr(cls, attr)) — POBIERANY deskryptor traci bindowanie
       ("first argument of unbound method must have type 'QWidget'").
    2. delattr(cls, attr) — usuwa METODĘ WLASNĄ klasy bezpowrotnie (PyQt5 nie ma
       MRO-fallbacku po usunięciu wpisu; 'QTabWidget' object has no attribute 'addTab').
    Rozwiązanie: snapshot SUROWEGO wpisu z cls.__dict__ (bez protokołu deskryptora)
    dla atrybutów własnych + delattr dla cieni na atrybutach dziedziczonych.
    """
    for (cls, attr), (had_own, raw) in list(_QT_TRANSLATION_PATCH_ORIGINALS.items()):
        try:
            if had_own and raw is not None:
                setattr(cls, attr, raw)
            else:
                try:
                    delattr(cls, attr)
                except AttributeError:
                    pass
        except Exception as e:
            logging.warning(f"[i18n] Nie udało się przywrócić {getattr(cls, '__name__', '?')}.{attr}: {e}")
    _QT_TRANSLATION_PATCH_ORIGINALS.clear()


def patch_qt_translations(lang_code: str):
    global _CURRENT_LANG
    _CURRENT_LANG = lang_code
        
    import PyQt5.QtWidgets as qw
    import PyQt5.QtGui as qg

    # P3 FIX (2026-08-26): idempotencja + zero-overhead dla języka źródłowego.
    if lang_code == "pl":
        # 'pl' = teksty źródłowe, _t() zwraca je bez zmian → zdejmij wrappery całkowicie.
        if _QT_TRANSLATION_PATCH_ORIGINALS:
            _restore_qt_translation_patches()
        return
    if _QT_TRANSLATION_PATCH_ORIGINALS:
        # Już załatane (przełączenie między językami obcymi): świeże _CURRENT_LANG
        # wystarczy — bez re-wrappingu (koniec kumulacji warstw).
        return
    
    PL_TO_EN = {
        # Context Menu & Submenus
        "🎨 Szablon (Motyw)": "🎨 Template (Theme)",
        "Klasyczny (Wszystko)": "Classic (All)",
        "Minimalistyczny": "Minimalist",
        "Cyberpunk/Neon": "Cyberpunk/Neon",
        "Terminal/Konsola": "Terminal/Console",
        "Kompaktowy": "Compact",
        "Transparentny / Animowany (Glass)": "Transparent / Animated (Glass)",
        "Szklana płytka 3D": "3D Glass Plate",
        "Kryształ 3D (Cube)": "3D Crystal (Cube)",
        "📐 Kształt widgetu": "📐 Widget Shape",
        "Zaokrąglony prostokąt": "Rounded Rectangle",
        "Kapsułka (Pill)": "Capsule (Pill)",
        "Sześciokąt (Hexagon)": "Hexagon",
        "Koło (Circle)": "Circle",
        "Klasyczny prostokąt": "Classic Rectangle",
        "🎨 Kolorystyka neonów": "🎨 Neon Color Theme",
        "🔱 Veritas Cyan (Standard)": "🔱 Veritas Cyan (Standard)",
        "📟 Matrix Terminal (Green/Mint)": "📟 Matrix Terminal (Green/Mint)",
        "❄️ Ice & Fire (Blue/Orange/Violet)": "❄️ Ice & Fire (Blue/Orange/Violet)",
        "🌅 Outrun Sunset (Pink/Orange/Gold)": "🌅 Outrun Sunset (Pink/Orange/Gold)",
        "🔮 Cyberpunk Neon (Pink/Cyan)": "🔮 Cyberpunk Neon (Pink/Cyan)",
        "☣️ Toxic Acid (Lime/Purple/Magenta)": "☣️ Toxic Acid (Lime/Purple/Magenta)",
        "⚙️ Konfiguracja Timechain": "⚙️ Timechain Configuration",
        "📁 Kierunek wejścia bloku": "📁 Block Entrance Direction",
        "⬅️ Z prawej do lewej (Standard)": "⬅️ Right to Left (Standard)",
        "➡️ Z lewej do prawej": "➡️ Left to Right",
        "🗂️ Rozmiar mini-bloków": "🗂️ Mini-Block Size",
        "Mały (20px)": "Small (20px)",
        "Średni (24px, Standard)": "Medium (24px, Standard)",
        "Duży (30px)": "Large (30px)",
        "🔮 Styl łańcucha": "🔮 Chain Style",
        "Klasyczne kostki": "Classic Cubes",
        "Wąskie płytki (Neon)": "Narrow Plates (Neon)",
        "Hybrydowy (Kostki + Aura)": "Hybrid (Cubes + Aura)",
        "🔢 Liczba bloków w łańcuchu": "🔢 Block Count in Chain",
        "🔄 Oś obrotu kostki": "🔄 Cube Rotation Axis",
        "Tylko Y (Standard)": "Y-Only (Standard)",
        "Pełny XYZ (Dynamiczny)": "Full XYZ (Dynamic)",
        "↩️ Kierunek obrotu": "↩️ Rotation Direction",
        "Zgodnie z ruchem wskazówek (CW)": "Clockwise (CW)",
        "Przeciwnie do wskazówek (CCW)": "Counter-Clockwise (CCW)",
        "⚙ Ustawienia...": "⚙ Settings...",
        "🕹 GFX Gpu Shader Lab...": "🕹 GFX GPU Shader Lab...",
        "Ustawienia stempla PDF...": "PDF Stamp Settings...",
        "Zapisz stempel...": "Save stamp...",
        "Zamknij": "Close",
        "⚡ Szybki zrzut (PNG)": "⚡ Quick Capture (PNG)",
        "🎬 Szybki zapis (GIF, 5s)": "🎬 Quick Record (GIF, 5s)",
        "🔱 Veritas Seal Info...": "🔱 Veritas Seal Info...",
        "Ostempluj plik z dysku...": "Stamp file from disk...",
        "Generuj sam ładunek OP_RETURN...": "Generate standalone OP_RETURN payload...",
        "Kopiuj tekst": "Copy text",
        "Portfel Dual-Chain (Intent Desk)...": "Dual-Chain Wallet (Intent Desk)...",
        "Uruchom PyBlock (w Glass Terminal)...": "Run PyBlock (in Glass Terminal)...",
        "Uruchom PyBlockMiner (w Glass Terminal)...": "Run PyBlockMiner (in Glass Terminal)...",
        "Otwórz Glass Terminal (PyBlock / Miner)...": "Open Glass Terminal (PyBlock / Miner)...",
        "Uruchom PyBlock (w konsoli)...": "Run PyBlock (in console)...",
        
        # Dialog Titles
        "Ustawienia - Timechain Widget v": "Settings - Timechain Widget v",
        "Harmonogram Bicia Zegara (Kurant Scheduler)": "Chime Schedule (Kurant Scheduler)",
        "Masowe stemplowanie": "Batch Sealing",
        "Wyślij do OTS": "Submit to OTS",
        "Błąd OTS": "OTS Error",
        "Weryfikacja TSR": "TSR Verification",
        "Błąd weryfikacji": "Verification Error",
        "Oznacz znaczkiem czasowym RFC 3161": "Timestamp with RFC 3161",
        "Veritas Seal Info": "Veritas Seal Info",
        "Status Epistemiczny Protokołu": "Protocol Epistemic Status",
        "Gotowość Protokołu (v10.3)": "Protocol Readiness (v10.3)",
        "Droga do Mainnetu": "Road to Mainnet",
        "Ustawienia stempla PDF": "PDF Stamp Settings",
        "Wybierz plik": "Select file",
        
        # Tabs
        "Szablon i Wygląd": "Template & Appearance",
        "Przechwytywanie": "Capture",
        "Dane i Integracje": "Data & Integrations",
        "Veritas": "Veritas",
        "Kurant Dźwięków": "Sound Kurant",
        "O programie": "About",
        
        # Settings Labels & Buttons
        "Język:": "Language:",
        "Kreator Szablonu": "Template Creator",
        "Przykłady...": "Samples...",
        "Data...": "Date...",
        "Czas...": "Time...",
        "Separator...": "Separator...",
        "Specjalne...": "Special...",
        "Reset": "Reset",
        "Wygląd i Opcje": "Appearance & Options",
        "Czcionka:": "Font:",
        "Rozmiar:": "Size:",
        "Pogrubienie": "Bold",
        "Kursywa": "Italic",
        "Kolor tekstu": "Text color",
        "Kolor cienia": "Shadow color",
        "Użyj cienia": "Use shadow",
        "Grubość:": "Thickness:",
        "Styl:": "Style:",
        "Kierunek:": "Direction:",
        "Obrys": "Outline",
        "Cień 3D": "3D Shadow",
        "Prawy-Dół": "Down-Right",
        "Lewy-Dół": "Down-Left",
        "Prawy-Góra": "Up-Right",
        "Lewy-Góra": "Up-Left",
        "Generuj glif:": "Generate glyph:",
        "Wstaw": "Insert",
        "Wyświetlaj pełny hash bloku": "Display full block hash",
        "Zablokuj pozycję": "Lock position",
        "Zawsze na wierzchu": "Always on top",
        "Skróty Klawiszowe": "Hotkeys",
        "Cały ekran (PNG/MP4/GIF): Ctrl + Shift + 1 / 2 / 3\nZaznaczony obszar (PNG/MP4/GIF): Ctrl + Alt + 1 / 2 / 3": "Full Screen (PNG/MP4/GIF): Ctrl + Shift + 1 / 2 / 3\nSelected Region (PNG/MP4/GIF): Ctrl + Alt + 1 / 2 / 3",
        "Opcje Przechwytywania": "Capture Options",
        "Przechwytywany monitor:": "Capture monitor:",
        "Wszystkie ekrany": "All screens",
        " (Główny)": " (Primary)",
        "Ukryj widget podczas przechwytywania": "Hide widget on capture",
        "Opcje Nagrywania": "Recording Options",
        "Długość wideo (s):": "Video duration (s):",
        "Długość GIF (s):": "GIF duration (s):",
        "Lokalizacja i Nazwa Plików": "File Location & Naming",
        "Zmień...": "Change...",
        "Używaj prefiksu w nazwie pliku:": "Use prefix in filename:",
        "Znak Wodny (Odcisk Widgeta)": "Watermark (Widget Imprint)",
        "Linia 1": "Line 1",
        "Linia 2": "Line 2",
        "Linia 3": "Line 3",
        "Krycie (%):": "Opacity (%):",
        "Kąt (°):": "Angle (°):",
        "Styl:": "Style:",
        "Kafelki": "Tiled",
        "Aranżowany": "Arranged",
        "Pojedynczy (skalowany)": "Single (scaled)",
        "Wyrównany w pionie": "Vertical Stack",
        "Kod QR": "QR Code",
        "Liczba:": "Count:",
        "Użyj cienia": "Use shadow",
        "Skaluj automatycznie (rozmiar, kąt)": "Auto-scale (size, angle)",
        "Rozmiar QR Kodu:": "QR Code Size:",
        "Pozycja QR Kodu:": "QR Code Position:",
        "Środek": "Center",
        "Górny-Lewy": "Top-Left",
        "Górny-Prawy": "Top-Right",
        "Dolny-Lewy": "Bottom-Left",
        "Dolny-Prawy": "Bottom-Right",
        "Wycisz dźwięki": "Mute sounds",
        "Głośność:": "Volume:",
        "Włącza dźwiękowe potwierdzenie wykonania stempla/zrzutu.": "Enables sound confirmations for stamp/capture actions.",
        "Dźwięk sukcesu:": "Success sound:",
        "Dźwięk błędu:": "Error sound:",
        "Typ komunikatu:": "Message type:",
        "Pełny (L3)": "Full (L3)",
        "Tylko wysokość bloku": "Block height only",
        "Brak (cichy stempel)": "None (silent stamp)",
        "Włącz cykliczne bicie zegara (Scheduler)": "Enable cyclic clock chiming (Scheduler)",
        "Tryb bicia zegara:": "Chime mode:",
        "Dźwięk cykliczny:": "Cyclic sound:",
        "Godzina bicia codziennego (HH:MM):": "Daily chime time (HH:MM):",
        "Interwał minutnika (minuty):": "Timer interval (minutes):",
        "Dla testu (co minutę)": "For testing (every minute)",
        "Co 30 minut": "Every 30 minutes",
        "Co godzinę": "Hourly",
        "Codziennie o godzinie": "Daily at specified time",
        "Minutnik (Określony interwał)": "Countdown timer (interval)",
        "Dni bicia (Pon-Ndz):": "Chime days (Mon-Sun):",
        
        # OpenTimestamps & Node & OP_RETURN
        "Integracja OpenTimestamps": "OpenTimestamps Integration",
        "Włącz OpenTimestamps (OTS)": "Enable OpenTimestamps (OTS)",
        "URL kalendarza OTS:": "OTS Calendar URL:",
        "Automatycznie wysyłaj do kalendarza po przechwyceniu": "Auto-submit to calendar after capture",
        "Własny Węzeł ₿itcoina": "Custom ₿itcoin Node",
        "Użyj własnego węzła": "Use custom node",
        "RPC URL:": "RPC URL:",
        "Użytkownik:": "User:",
        "Hasło:": "Password:",
        "Integracja z PyBlock": "PyBlock Integration",
        "Komenda uruchamiająca PyBlock:": "Command to run PyBlock:",
        "Włącz OP_RETURN (PSBT)": "Enable OP_RETURN (PSBT)",
        "Prefix payloadu:": "Payload prefix:",
        "Użyj własnego węzła (watch-only)": "Use own node (watch-only)",
        "Fee (sat/vB):": "Fee (sat/vB):",
        "Automatyczny broadcast (wymaga privkey)": "Auto-broadcast (requires privkey)",
        "Maksymalny rozmiar (bajtów):": "Maximum size (bytes):",
        
        # RFC 3161 Section
        "<b>Kwalifikowany Znacznik Czasu (RFC 3161)</b>": "<b>Qualified Trusted Timestamp (RFC 3161)</b>",
        "Włącz Kwalifikowany Znacznik Czasu (RFC 3161)": "Enable Qualified Trusted Timestamp (RFC 3161)",
        "Adres serwera TSA:": "TSA Server URL:",
        "Certyfikat CA (TSR):": "CA Certificate (TSR):",
        "Wybierz plik certyfikatu CA (.crt / .pem)": "Choose CA certificate file (.crt / .pem)",
        "Przeglądaj...": "Browse...",
        "Zweryfikuj TSR": "Verify TSR",
        "Pobierz TSR teraz": "Get TSR now",
        
        # Veritas Tab
        "<b>Zasady i Parametry Pieczęci Veritas</b>": "<b>Veritas Seal Rules & Parameters</b>",
        "Dołącz Veritas Epistemic Seal do każdego watermarku": "Include Veritas Epistemic Seal in every watermark",
        "Zawsze dołączaj Veritas Seal do każdego watermarku": "Always include Veritas Seal in every watermark",
        "Epistemic Tag (np. zweryfikowano w sądzie):": "Epistemic Tag (e.g. verified in court):",
        "Wymuś dołączenie pieczęci": "Force seal inclusion",
        "Włącz wizualny podpis asymetryczny (BIP-86 Taproot)": "Enable visual asymmetric signature (BIP-86 Taproot)",
        "Kryptograficzne Profile Tożsamości": "Cryptographic Identity Profiles",
        "Zarządzaj profilami tożsamości...": "Manage identity profiles...",
        "Aktywny profil:": "Active profile:",
        "Stosuj automatyczne dopasowanie kolorów paska do statusu weryfikacji": "Apply auto status bar color matching based on validation",
        "Połączenie OK (Bitcoin):": "Connection OK (Bitcoin):",
        "Błąd połączenia:": "Connection Error:",
        
        # About Tab
        "Autor: Wojciech 'adepthus' Durmaj": "Author: Wojciech 'adepthus' Durmaj",
        "Bitcoin:": "Bitcoin:",
        "PayNym:": "PayNym:",
        "Aplikacja służąca do trwałego osadzania dowodu istnienia danych w czasie (timestamping)...": "A tool for permanently timestamping data by linking it to the public Bitcoin timechain...",
        "Do Czego Służy Timechain Widget?": "What is the Timechain Widget for?",
        "Czym Jest i Jak Działa 'Glif'?": "What is a 'Glyph' and How Does It Work?",
        "Zależności Systemowe": "System Dependencies",
        "Pokaż kod QR o projekcie": "Show QR Code about project",
        
        # Settings Bottom Buttons
        "Zapisz": "Save",
        "Anuluj": "Cancel",
        "Ustawienia zapisane pomyślnie.": "Settings saved successfully.",
        
        # Veritas Profile Dialog
        "Zarządzanie Profilami Tożsamości (BIP-86)": "Identity Profile Management (BIP-86)",
        "Nowy Profil": "New Profile",
        "Usuń Profil": "Delete Profile",
        "Generuj Mnemonik": "Generate Mnemonic",
        "Zapisz Profil": "Save Profile",
        "Klucz Publiczny (x-only):": "Public Key (x-only):",
        "Odpis Glifu: ": "Glyph Representation: ",
        "Wpisz 12 słów mnemonika (BIP-39)...": "Enter 12-word mnemonic (BIP-39)...",
        
        # Standalone OP_RETURN
        "Generator ładunku OP_RETURN (BIP-86 / SHA-256)": "OP_RETURN Payload Generator (BIP-86 / SHA-256)",
        "Wybierz plik do zakotwiczenia:": "Select file to anchor:",
        "Oblicz Hash": "Compute Hash",
        "Wygeneruj transakcję PSBT": "Generate PSBT Transaction",
        "Zapisz plik transakcji (.psbt)": "Save transaction file (.psbt)",
        "Zapisz surowy ładunek (.txt)": "Save raw payload (.txt)",
        "Rozgłoś przez węzeł": "Broadcast via node",
        
        # PDF Seal Dialog
        "Konfigurator Pieczęci PDF Veritas": "Veritas PDF Seal Configurator",
        "Styl pieczęci:": "Seal style:",
        "Przezroczystość:": "Opacity:",
        "Rozmiar czcionki:": "Font size:",
        "Kąt pieczęci (stopnie):": "Seal angle (degrees):",
        "Kolor pieczęci:": "Seal color:",
        "Dodaj cień pod tekstem": "Add text shadow",
        "Zastosuj i stempluj": "Apply and stamp",
        
        # HUD / Canvas text
        "Brak połączenia": "No connection",
        "Wysokość Bloku:": "Block Height:",
        "Hasz Bloku:": "Block Hash:",
        "Glif:": "Glyph:",
        "Szablon:": "Template:",
        "Status:": "Status:",
        "Wyszukiwanie bloku...": "Searching block...",
        
        # Prompts & Warnings
        "Sukces!": "Success!",
        "Błąd": "Error",
        "Ostrzeżenie": "Warning",
        "Weryfikacja zakończona": "Verification completed",
        "Informacja": "Information",
        "Nie udało się wysłać pliku do kalendarza OTS.": "Failed to submit file to OTS calendar.",
        "Wyjątek podczas weryfikacji:": "Exception during verification:",
        "Wyjątek podczas wysyłania:": "Exception during submission:",
        "Oznaczono pomyślnie!": "Stamped successfully!",
        "Plik dowodu TSR został zapisany jako:": "TSR proof file saved as:",
        
        # Added missing items
        "Wszystkie pliki (*.*)": "All files (*.*)",
        "Pliki TSR (*.tsr)": "TSR Files (*.tsr)",
        "Wybierz plik TSR (RFC 3161)": "Select TSR File (RFC 3161)",
        "Wybierz plik powiązany": "Select associated file",
        "Wybierz plik do oznaczania znackiem czasowym": "Select file to timestamp",
        "Wybierz plik do oznaczania znaczkiem czasowym": "Select file to timestamp",
        "Pliki certyfikatów (*.crt *.pem *.der *.cer);;Wszystkie pliki (*.*)": "Certificate files (*.crt *.pem *.der *.cer);;All files (*.*)",
        "Wybierz certyfikat CA TSA": "Select TSA CA Certificate",
    }
    
    try:
        from i18n_engine import set_language as i18n_set_lang, _t as i18n_t
        i18n_set_lang(lang_code)
    except Exception:
        i18n_t = None

    def _t(text: str) -> str:
        if _CURRENT_LANG == "pl":
            return text
        if not isinstance(text, str):
            return text
        if i18n_t is not None:
            try:
                translated = i18n_t(text, default=None)
                if translated and translated != text:
                    return translated
            except Exception:
                pass
        if _CURRENT_LANG == "en" and text in PL_TO_EN:
            return PL_TO_EN[text]
        # Partial matches
        if _CURRENT_LANG == "en":
            if text.startswith("Ustawienia - Timechain Widget v"):
                return text.replace("Ustawienia - Timechain Widget v", "Settings - Timechain Widget v")
            if text.startswith("Błąd weryfikacji:\n\n"):
                return text.replace("Błąd weryfikacji:\n\n", "Verification error:\n\n")
            if text.startswith("Sukces!\n\nStatus: "):
                return text.replace("Sukces!\n\nStatus: ", "Success!\n\nStatus: ")
        return text

    # Snapshot ORYGINAŁÓW przed łataniem (docieramy tu TYLKO gdy dict jest pusty).
    # SUROWY wpis z __dict__ (bez __get__ deskryptora) — dopiero on da się
    # bezpiecznie odtworzyć przez setattr (patrz _restore_qt_translation_patches).
    for _cls, _attr in [
        (qw.QWidget, "setWindowTitle"),
        (qw.QLabel, "__init__"), (qw.QLabel, "setText"),
        (qw.QPushButton, "__init__"), (qw.QPushButton, "setText"),
        (qw.QCheckBox, "__init__"), (qw.QCheckBox, "setText"),
        (qw.QRadioButton, "__init__"), (qw.QRadioButton, "setText"),
        (qw.QGroupBox, "__init__"), (qw.QGroupBox, "setTitle"),
        (qw.QAction, "__init__"), (qw.QAction, "setText"),
        (qw.QTabWidget, "addTab"), (qw.QTabWidget, "insertTab"),
        (qw.QMenu, "__init__"), (qw.QMenu, "setTitle"), (qw.QMenu, "addAction"),
        (qw.QMessageBox, "information"), (qw.QMessageBox, "warning"),
        (qw.QMessageBox, "critical"), (qw.QMessageBox, "question"),
        (qg.QPainter, "drawText"),
    ]:
        _QT_TRANSLATION_PATCH_ORIGINALS[(_cls, _attr)] = (
            _attr in vars(_cls), vars(_cls).get(_attr),
        )

    # QWidget window title
    orig_setWindowTitle = qw.QWidget.setWindowTitle
    def new_setWindowTitle(self, title):
        orig_setWindowTitle(self, _t(title))
    qw.QWidget.setWindowTitle = new_setWindowTitle

    # QLabel
    orig_QLabel_init = qw.QLabel.__init__
    def new_QLabel_init(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (_t(args[0]),) + args[1:]
        orig_QLabel_init(self, *args, **kwargs)
    qw.QLabel.__init__ = new_QLabel_init
    
    orig_QLabel_setText = qw.QLabel.setText
    def new_QLabel_setText(self, text):
        orig_QLabel_setText(self, _t(text))
    qw.QLabel.setText = new_QLabel_setText

    # QPushButton
    orig_QPushButton_init = qw.QPushButton.__init__
    def new_QPushButton_init(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (_t(args[0]),) + args[1:]
        orig_QPushButton_init(self, *args, **kwargs)
    qw.QPushButton.__init__ = new_QPushButton_init
    
    orig_QPushButton_setText = qw.QPushButton.setText
    def new_QPushButton_setText(self, text):
        orig_QPushButton_setText(self, _t(text))
    qw.QPushButton.setText = new_QPushButton_setText

    # QCheckBox
    orig_QCheckBox_init = qw.QCheckBox.__init__
    def new_QCheckBox_init(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (_t(args[0]),) + args[1:]
        orig_QCheckBox_init(self, *args, **kwargs)
    qw.QCheckBox.__init__ = new_QCheckBox_init
    
    orig_QCheckBox_setText = qw.QCheckBox.setText
    def new_QCheckBox_setText(self, text):
        orig_QCheckBox_setText(self, _t(text))
    qw.QCheckBox.setText = new_QCheckBox_setText

    # QRadioButton
    orig_QRadioButton_init = qw.QRadioButton.__init__
    def new_QRadioButton_init(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (_t(args[0]),) + args[1:]
        orig_QRadioButton_init(self, *args, **kwargs)
    qw.QRadioButton.__init__ = new_QRadioButton_init
    
    orig_QRadioButton_setText = qw.QRadioButton.setText
    def new_QRadioButton_setText(self, text):
        orig_QRadioButton_setText(self, _t(text))
    qw.QRadioButton.setText = new_QRadioButton_setText

    # QGroupBox
    orig_QGroupBox_init = qw.QGroupBox.__init__
    def new_QGroupBox_init(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (_t(args[0]),) + args[1:]
        orig_QGroupBox_init(self, *args, **kwargs)
    qw.QGroupBox.__init__ = new_QGroupBox_init
    
    orig_QGroupBox_setTitle = qw.QGroupBox.setTitle
    def new_QGroupBox_setTitle(self, title):
        orig_QGroupBox_setTitle(self, _t(title))
    qw.QGroupBox.setTitle = new_QGroupBox_setTitle

    # QAction
    orig_QAction_init = qw.QAction.__init__
    def new_QAction_init(self, *args, **kwargs):
        new_args = list(args)
        for i in range(min(len(new_args), 3)):
            if isinstance(new_args[i], str):
                new_args[i] = _t(new_args[i])
        orig_QAction_init(self, *new_args, **kwargs)
    qw.QAction.__init__ = new_QAction_init
    
    orig_QAction_setText = qw.QAction.setText
    def new_QAction_setText(self, text):
        orig_QAction_setText(self, _t(text))
    qw.QAction.setText = new_QAction_setText

    # QTabWidget
    orig_QTabWidget_addTab = qw.QTabWidget.addTab
    def new_QTabWidget_addTab(self, widget, label):
        return orig_QTabWidget_addTab(self, widget, _t(label))
    qw.QTabWidget.addTab = new_QTabWidget_addTab

    orig_QTabWidget_insertTab = qw.QTabWidget.insertTab
    def new_QTabWidget_insertTab(self, index, widget, label):
        return orig_QTabWidget_insertTab(self, index, widget, _t(label))
    qw.QTabWidget.insertTab = new_QTabWidget_insertTab

    # QMenu
    orig_QMenu_init = qw.QMenu.__init__
    def new_QMenu_init(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (_t(args[0]),) + args[1:]
        orig_QMenu_init(self, *args, **kwargs)
    qw.QMenu.__init__ = new_QMenu_init
    
    orig_QMenu_setTitle = qw.QMenu.setTitle
    def new_QMenu_setTitle(self, title):
        orig_QMenu_setTitle(self, _t(title))
    qw.QMenu.setTitle = new_QMenu_setTitle

    orig_QMenu_addAction = qw.QMenu.addAction
    def new_QMenu_addAction(self, *args):
        new_args = list(args)
        if new_args and isinstance(new_args[0], str):
            new_args[0] = _t(new_args[0])
        elif len(new_args) > 1 and isinstance(new_args[1], str):
            new_args[1] = _t(new_args[1])
        return orig_QMenu_addAction(self, *new_args)
    qw.QMenu.addAction = new_QMenu_addAction

    # QMessageBox
    orig_QMessageBox_information = qw.QMessageBox.information
    @staticmethod
    def new_QMessageBox_information(parent, title, text, *args, **kwargs):
        return orig_QMessageBox_information(parent, _t(title), _t(text), *args, **kwargs)
    qw.QMessageBox.information = new_QMessageBox_information

    orig_QMessageBox_warning = qw.QMessageBox.warning
    @staticmethod
    def new_QMessageBox_warning(parent, title, text, *args, **kwargs):
        return orig_QMessageBox_warning(parent, _t(title), _t(text), *args, **kwargs)
    qw.QMessageBox.warning = new_QMessageBox_warning

    orig_QMessageBox_critical = qw.QMessageBox.critical
    @staticmethod
    def new_QMessageBox_critical(parent, title, text, *args, **kwargs):
        return orig_QMessageBox_critical(parent, _t(title), _t(text), *args, **kwargs)
    qw.QMessageBox.critical = new_QMessageBox_critical

    orig_QMessageBox_question = qw.QMessageBox.question
    @staticmethod
    def new_QMessageBox_question(parent, title, text, *args, **kwargs):
        return orig_QMessageBox_question(parent, _t(title), _t(text), *args, **kwargs)
    qw.QMessageBox.question = new_QMessageBox_question

    # QPainter.drawText
    orig_QPainter_drawText = qg.QPainter.drawText
    def new_QPainter_drawText(self, *args):
        new_args = list(args)
        for i in range(len(new_args)):
            if isinstance(new_args[i], str):
                new_args[i] = _t(new_args[i])
        return orig_QPainter_drawText(self, *new_args)
    qg.QPainter.drawText = new_QPainter_drawText

def main():
    # Globalny hook wyjątków dopiero przy starcie aplikacji (nie przy imporcie modułu).
    install_global_excepthook()
    # Na Windows z uruchomionym -X faulthandler, wyjątek SEH 0x8001010d (RPC_E_CANTCALLOUT_ININPUTSYNCCALL
    # z UIAutomationCore.dll) wywołuje zrzut stosu wszystkich wątków bez trzymania GIL.
    # Ograniczenie zrzutu do bieżącego wątku (all_threads=False) zapobiega wyścigowi na ramkach
    # wątków roboczych (AudioEngine / APIFetchThread).
    if sys.platform == "win32":
        try:
            import faulthandler
            if faulthandler.is_enabled():
                faulthandler.enable(file=sys.stderr, all_threads=False)
        except Exception:
            pass
    # Aplikacja lokalizacji przed inicjalizacją interfejsu
    try:
        from timechain_config import ConfigManager
        cfg = ConfigManager()
        lang = cfg.get("language", "pl")
        patch_qt_translations(lang)
    except Exception as translation_err:
        logging.error(f"Nie udało się zaaplikować tłumaczeń językowych: {translation_err}")

    if not HAS_PYQT:
        # Pokaż monit informacyjny w terminalu
        print("=" * 60, file=sys.stderr)
        print("BŁĄD INICJALIZACJI VERITAS TIMECHAIN WIDGET (PyQt5)", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print(IMPORT_ERROR_MSG, file=sys.stderr)
        print("\nAby zainstalować brakującą bibliotekę PyQt5, wpisz w terminalu:", file=sys.stderr)
        print("    pip install PyQt5", file=sys.stderr)
        print("\nMożesz także uruchomić podstawową wersję aplikacji (opartą na Tkinter):", file=sys.stderr)
        print("    python3 timechain_app.py", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        
        # Próba pokazania okna graficznego Tkinter
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Brak PyQt5 - Veritas L3",
                f"{IMPORT_ERROR_MSG}\n\n"
                "Aby uruchomić wersję Qt widgetu, zainstaluj PyQt5:\n"
                "pip install PyQt5\n\n"
                "Albo uruchom wersję podstawową:\n"
                "python3 timechain_app.py"
            )
        except Exception as tk_err:
            logging.error(f"Nie można wyświetlić okna Tkinter: {tk_err}")
        sys.exit(1)
    # Rozwiązanie konfliktu PyQt5 z OpenCV (cv2) na wszystkich platformach
    if "QT_QPA_PLATFORM_PLUGIN_PATH" in os.environ:
        if "cv2" in os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"].lower():
            del os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"]
            if sys.platform == 'win32':
                try:
                    import PyQt5
                    pyqt_dir = os.path.dirname(PyQt5.__file__)
                    for sub in ["Qt5/plugins", "Qt/plugins", "Qt5", "plugins"]:
                        plugin_dir = os.path.join(pyqt_dir, *sub.split("/"))
                        if os.path.isdir(plugin_dir):
                            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = plugin_dir
                            break
                except Exception:
                    pass

    # FIX (audyt 2026-06): jawna polityka skalowania High-DPI PRZED stworzeniem
    # QApplication. Bez tego, na układzie 2 monitorów o RÓŻNYCH skalach DPI Windows
    # (np. monitor 1080x1920 @100% + monitor 4K 3840x2160 @150%/200%), domyślne
    # zachowanie Qt5 dla łamanych (non-integer) współczynników DPI bywa
    # niedeterministyczne między wersjami/platformami — to klasyczny, dobrze znany
    # powód "okno renderuje się/skaluje inaczej po przeniesieniu na inny ekran".
    # PassThrough = używaj realnego współczynnika skali ekranu bez zaokrąglania go
    # do najbliższej liczby całkowitej (Qt 5.14+; PyQt5>=5.15 z requirements.txt to ma).
    try:
        if hasattr(Qt, 'HighDpiScaleFactorRoundingPolicy'):
            QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except Exception as dpi_err:
        logging.warning(f"Nie udało się ustawić HighDpiScaleFactorRoundingPolicy: {dpi_err}")
    try:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        
        # Bezpieczne ustawienie formatu powierzchni z kanałem alpha
        try:
            from PyQt5.QtGui import QSurfaceFormat
            fmt = QSurfaceFormat()
            fmt.setAlphaBufferSize(8)
            QSurfaceFormat.setDefaultFormat(fmt)
            QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
        except Exception as gl_err:
            logging.warning(f"OpenGL alpha format fallback: {gl_err}")
    except Exception as dpi_err:
        logging.warning(f"Nie udało się ustawić atrybutów High-DPI/OpenGL: {dpi_err}")

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    celtic_icon_path = get_asset_path("celtic_knot.png")
    if os.path.exists(celtic_icon_path):
        app.setWindowIcon(QIcon(celtic_icon_path))
    widget = TimechainWidgetQt()
    widget.show()
    widget._connect_screen_changed()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()

