# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — GPU Shader Screensaver Engine
======================================================
Pełnoekranowy wygaszacz ekranu z demoscene shaderami GPU, nakładką
telemetryczną HUD (Bitcoin / Timechain / Halving / Swatch Beat / Mempool)
oraz inteligentną detekcją bezczynności systemu operacyjnego (Windows API).
"""

import os
import sys
import time
import logging
import ctypes
from pathlib import Path
from typing import Optional, List, Dict, Any

if not getattr(sys, "frozen", False):
    _src_dir = str(Path(__file__).resolve().parents[2])
    if _src_dir not in sys.path:
        sys.path.insert(0, _src_dir)
import veritas_desktop as _veritas_desktop  # noqa: E402
_veritas_desktop.install_legacy_import_aliases()

from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QRectF, QSize, pyqtSignal, QObject
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QApplication, QShortcut, QStackedLayout, QDialog,
    QComboBox, QCheckBox, QSpinBox, QPushButton, QGroupBox, QRadioButton
)
from PyQt5.QtGui import (
    QColor, QPainter, QBrush, QPen, QFont, QLinearGradient,
    QRadialGradient, QCursor, QKeyEvent, QMouseEvent, QPaintEvent, QWindow
)

from shader_presets import PRESETS, get_preset_names, ShaderPresetManager


def set_windows_sleep_inhibition(enable: bool):
    """Zapobiega uśpieniu systemu Windows 11 lub wygaszeniu monitora podczas działania wygaszacza."""
    if sys.platform == 'win32':
        try:
            ES_CONTINUOUS = 0x80000000
            ES_SYSTEM_REQUIRED = 0x00000001
            ES_DISPLAY_REQUIRED = 0x00000002
            kernel32 = ctypes.windll.kernel32
            kernel32.SetThreadExecutionState.argtypes = [ctypes.c_uint]
            kernel32.SetThreadExecutionState.restype = ctypes.c_uint
            if enable:
                kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED)
            else:
                kernel32.SetThreadExecutionState(ES_CONTINUOUS)
        except Exception as e:
            logging.debug(f"SetThreadExecutionState error (Windows 11): {e}")


def get_system_idle_time_ms() -> int:
    """Zwraca czas bezczynności użytkownika w milisekundach (czas od ostatniego ruchu myszą lub wciśnięcia klawisza).
    Wieloplatformowa obsługa:
      1. Windows 11 / 10 (64-bit & 32-bit): GetLastInputInfo + GetTickCount64 z obsługą zawijania DWORD
      2. Linux X11: XScreenSaverQueryInfo (libXss.so.1)
      3. Fallback: 0 (zarządca użyje wtedy wewnętrznego licznika aktywności aplikacji)
    """
    if sys.platform == 'win32':
        try:
            class LASTINPUTINFO(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]

            lii = LASTINPUTINFO()
            lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
            user32 = ctypes.windll.user32
            user32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
            user32.GetLastInputInfo.restype = ctypes.c_bool

            if user32.GetLastInputInfo(ctypes.byref(lii)):
                kernel32 = ctypes.windll.kernel32
                if hasattr(kernel32, "GetTickCount64"):
                    kernel32.GetTickCount64.restype = ctypes.c_ulonglong
                    now_tick = kernel32.GetTickCount64()
                else:
                    kernel32.GetTickCount.restype = ctypes.c_uint
                    now_tick = kernel32.GetTickCount()

                # lii.dwTime to uint32; bezpieczna arytmetyka modularna 2^32 chroni przed zawijaniem
                diff = ((now_tick & 0xFFFFFFFF) - lii.dwTime) & 0xFFFFFFFF
                return max(0, int(diff))
        except Exception as e:
            logging.debug(f"Błąd GetLastInputInfo (Windows 11): {e}")

    elif sys.platform.startswith('linux'):
        try:
            class XScreenSaverInfo(ctypes.Structure):
                _fields_ = [
                    ("window", ctypes.c_ulong),
                    ("state", ctypes.c_int),
                    ("kind", ctypes.c_int),
                    ("til_or_since", ctypes.c_ulong),
                    ("idle", ctypes.c_ulong),
                    ("eventMask", ctypes.c_ulong)
                ]

            x11 = ctypes.cdll.LoadLibrary('libX11.so.6')
            xss = ctypes.cdll.LoadLibrary('libXss.so.1')
            
            x11.XOpenDisplay.restype = ctypes.c_void_p
            x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
            dpy = x11.XOpenDisplay(None)
            if dpy:
                x11.XDefaultRootWindow.restype = ctypes.c_ulong
                x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
                root = x11.XDefaultRootWindow(dpy)
                
                info = XScreenSaverInfo()
                xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(XScreenSaverInfo)]
                xss.XScreenSaverQueryInfo.restype = ctypes.c_int
                
                if xss.XScreenSaverQueryInfo(dpy, root, ctypes.byref(info)) != 0:
                    idle_ms = int(info.idle)
                    x11.XCloseDisplay(dpy)
                    return max(0, idle_ms)
                x11.XCloseDisplay(dpy)
        except Exception as e:
            logging.debug(f"Błąd XScreenSaverQueryInfo (Linux): {e}")

    return 0


class VeritasScreensaverHUD(QWidget):
    """Przezroczysta nakładka telemetryczna HUD rysowana na pełnym ekranie nad shaderem OpenGL."""

    def __init__(self, parent_screensaver):
        super().__init__(parent_screensaver)
        self.screensaver = parent_screensaver
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.visible_hud = True
        self.preset_badge_alpha = 255
        self.fade_timer = QTimer(self)
        self.fade_timer.timeout.connect(self._on_fade_tick)

    def trigger_preset_badge_fade(self):
        self.preset_badge_alpha = 255
        if not self.fade_timer.isActive():
            self.fade_timer.start(50)

    def _on_fade_tick(self):
        # Subtelne zanikanie plakietki presetu po zmianie (zostaje na poziomie 140)
        if self.preset_badge_alpha > 150:
            self.preset_badge_alpha = max(150, self.preset_badge_alpha - 5)
            self.update()
        else:
            self.fade_timer.stop()

    def paintEvent(self, event: QPaintEvent):
        if not self.visible_hud:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w = self.width()
        h = self.height()

        # Read live telemetry snapshot
        net_data = getattr(self.screensaver, "net_data", {})
        price = float(net_data.get("price", 0.0) or 0.0)
        txs = float(net_data.get("txs", 0.0) or 0.0)
        fee = float(net_data.get("fee", 0.0) or 0.0)
        blockheight = int(net_data.get("blockheight", 0) or 0)
        blockheight_b = int(net_data.get("blockheight_b", 0) or 0)
        halving_pct = float(net_data.get("halving_pct", 0.0) or 0.0)
        swatch_beat = float(net_data.get("swatch_beat", 0.0) or 0.0)

        c_neon = QColor(0, 212, 255)
        c_gold = QColor(245, 166, 35)
        c_green = QColor(46, 204, 113)

        # ── 1. NAROŻNIKI CYBERPUNKOWE (Ramka celownika HUD) ──
        pen_corner = QPen(QColor(0, 212, 255, 120), 2)
        painter.setPen(pen_corner)
        c_len = 35
        m = 25
        # Top-Left
        painter.drawLine(m, m, m + c_len, m)
        painter.drawLine(m, m, m, m + c_len)
        # Top-Right
        painter.drawLine(w - m, m, w - m - c_len, m)
        painter.drawLine(w - m, m, w - m, m + c_len)
        # Bottom-Left
        painter.drawLine(m, h - m, m + c_len, h - m)
        painter.drawLine(m, h - m, m, h - m - c_len)
        # Bottom-Right
        painter.drawLine(w - m, h - m, w - m - c_len, h - m)
        painter.drawLine(w - m, h - m, w - m, h - m - c_len)

        # ── 2. LEWY GÓRNY PANEL: CZAS, SWATCH, BLOK, HALVING ──
        now_utc = time.strftime("%H:%M:%S UTC", time.gmtime())
        now_local = time.strftime("%Y-%m-%d  %H:%M:%S", time.localtime())
        swatch_str = f"@{swatch_beat:.2f} .beat" if swatch_beat > 0 else f"@{int(time.time() % 86400 / 86.4):03d} .beat"

        # Tło panelu lewego
        box_w = 340
        box_h = 135
        painter.setBrush(QBrush(QColor(10, 16, 28, 190)))
        painter.setPen(QPen(QColor(0, 212, 255, 70), 1))
        painter.drawRoundedRect(m + 15, m + 15, box_w, box_h, 8, 8)

        # Akcent boczny
        painter.setBrush(QBrush(c_neon))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(m + 15, m + 23, 4, 32, 2, 2)

        # Napisy lewe
        painter.setFont(QFont("Consolas", 10, QFont.Bold))
        painter.setPen(QColor(0, 212, 255, 240))
        painter.drawText(m + 28, m + 36, "VERITAS TIMECHAIN // SCREENSAVER")

        painter.setFont(QFont("Consolas", 15, QFont.Bold))
        painter.setPen(QColor(255, 255, 255, 245))
        painter.drawText(m + 28, m + 60, now_local)

        painter.setFont(QFont("Consolas", 9, QFont.Normal))
        painter.setPen(QColor(180, 200, 220, 200))
        painter.drawText(m + 28, m + 80, f"{now_utc}   |   CHRONO: {swatch_str}")

        # Chain block header (prefer BTC height when present; display dual-chain when both are live)
        painter.setPen(c_gold)
        if blockheight_b > 0 and blockheight > 0:
            blk_line = f"BTC #{blockheight_b:,} | XTB #{blockheight:,}"
        elif blockheight_b > 0:
            blk_line = f"BITCOIN BLK: #{blockheight_b:,}"
        elif blockheight > 0:
            blk_line = f"XTB BLK: #{blockheight:,}"
        else:
            blk_line = "BITCOIN BLK: —"
        painter.drawText(m + 28, m + 104, blk_line)

        # Mini pasek halvingu
        bar_x = m + 28
        bar_y = m + 115
        bar_w = box_w - 30
        bar_h = 7
        painter.setBrush(QBrush(QColor(20, 30, 45, 220)))
        painter.setPen(QPen(QColor(0, 212, 255, 50), 1))
        painter.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 3, 3)

        fill_w = int(bar_w * (max(0.0, min(100.0, halving_pct)) / 100.0))
        if fill_w > 0:
            grad = QLinearGradient(bar_x, 0, bar_x + fill_w, 0)
            grad.setColorAt(0.0, QColor(0, 212, 255, 220))
            grad.setColorAt(1.0, QColor(245, 166, 35, 240))
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(bar_x, bar_y, fill_w, bar_h, 3, 3)

        painter.setFont(QFont("Consolas", 7, QFont.Bold))
        painter.setPen(QColor(255, 255, 255, 220))
        painter.drawText(bar_x + bar_w + 8, bar_y + 7, f"{halving_pct:.1f}%")

        # ── 3. PRAWY GÓRNY PANEL: CENA, SATS/$, MEMPOOL, OPŁATY ──
        r_box_w = 320
        r_box_h = 135
        r_x = w - m - 15 - r_box_w
        r_y = m + 15

        painter.setBrush(QBrush(QColor(10, 16, 28, 190)))
        painter.setPen(QPen(QColor(245, 166, 35, 70), 1))
        painter.drawRoundedRect(r_x, r_y, r_box_w, r_box_h, 8, 8)

        # Akcent boczny prawy
        painter.setBrush(QBrush(c_gold))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r_x + r_box_w - 6, r_y + 23, 4, 32, 2, 2)

        sats_per_dollar = int(100_000_000 / price) if price > 0 else 0
        painter.setFont(QFont("Consolas", 10, QFont.Bold))
        painter.setPen(QColor(245, 166, 35, 240))
        painter.drawText(r_x + 18, r_y + 36, "TELEMETRIA SIECI BITCOIN")

        painter.setFont(QFont("Consolas", 18, QFont.Bold))
        painter.setPen(QColor(255, 255, 255, 250))
        painter.drawText(r_x + 18, r_y + 64, f"${price:,.2f}")

        painter.setFont(QFont("Consolas", 9, QFont.Normal))
        painter.setPen(c_green)
        painter.drawText(r_x + 18, r_y + 86, f"{sats_per_dollar:,} SATS / USD")

        painter.setPen(QColor(180, 200, 220, 220))
        painter.drawText(r_x + 18, r_y + 108, f"OPŁATA: {fee:.1f} sat/vB   |   TXS: {int(txs):,}")
        painter.setPen(QColor(0, 212, 255, 180))
        painter.drawText(r_x + 18, r_y + 124, "L2 / OTS: Potwierdzone kryptograficznie")

        # ── 3b. PANEL MINING WORK MODE (lewy dolny nad badge) ──
        mining_snap = {}
        try:
            parent_win = getattr(self.screensaver, "parent_window", None)
            mc = getattr(parent_win, "mining_controller", None) if parent_win else None
            if mc is not None:
                mining_snap = mc.snapshot()
        except Exception:
            mining_snap = {}
        if mining_snap:
            mode = str(mining_snap.get("mode", "interactive")).upper()
            miner = mining_snap.get("miner", {}) or {}
            pyb = mining_snap.get("pyblock", {}) or {}
            miner_on = bool(miner.get("running"))
            pyb_on = bool(pyb.get("running"))
            uptime = int(miner.get("uptime_sec") or 0)
            m_box_w = 340
            m_box_h = 78
            m_x = m + 15
            m_y = h - m - 75 - 10 - m_box_h - 12
            painter.setBrush(QBrush(QColor(10, 16, 28, 200)))
            painter.setPen(QPen(QColor(241, 250, 140, 90), 1))
            painter.drawRoundedRect(m_x, m_y, m_box_w, m_box_h, 8, 8)
            painter.setBrush(QBrush(QColor(241, 250, 140)))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(m_x + 8, m_y + 14, 4, 28, 2, 2)
            painter.setFont(QFont("Consolas", 9, QFont.Bold))
            painter.setPen(QColor(241, 250, 140, 240))
            painter.drawText(m_x + 22, m_y + 28, f"MINING // {mode}")
            painter.setFont(QFont("Consolas", 10, QFont.Bold))
            painter.setPen(c_green if miner_on else QColor(160, 180, 200, 200))
            miner_txt = f"PyBlockMiner: {'ACTIVE' if miner_on else 'idle'}"
            if miner_on and uptime:
                miner_txt += f"  ↑{uptime}s"
            painter.drawText(m_x + 22, m_y + 48, miner_txt)
            painter.setFont(QFont("Consolas", 8, QFont.Normal))
            painter.setPen(QColor(0, 212, 255, 210) if pyb_on else QColor(140, 160, 180, 180))
            painter.drawText(m_x + 22, m_y + 66, f"PyBlock: {'ON' if pyb_on else 'off'}   |   Screensaver → WORK MODE")

        # ── 4. DOLNY PANEL CENTRALNY: AKTUALNY PRESET I KONTROLA ──
        preset_name = self.screensaver.current_preset_name
        category_name = ShaderPresetManager.infer_category(preset_name)

        badge_w = 640
        badge_h = 75
        badge_x = (w - badge_w) // 2
        badge_y = h - m - badge_h - 10

        # Półprzezroczysty kapsel z dynamicznym alpha
        b_alpha = self.preset_badge_alpha
        painter.setBrush(QBrush(QColor(8, 14, 24, int(190 * (b_alpha / 255.0)))))
        painter.setPen(QPen(QColor(0, 212, 255, int(80 * (b_alpha / 255.0))), 1))
        painter.drawRoundedRect(badge_x, badge_y, badge_w, badge_h, 10, 10)

        # Ikona / kropka aktywności rotacji
        rot_color = QColor(46, 204, 113, b_alpha) if self.screensaver.rotation_active else QColor(241, 196, 15, b_alpha)
        painter.setBrush(QBrush(rot_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(badge_x + 20, badge_y + 22, 10, 10)

        # Kategoria i Tytuł Presetu
        painter.setFont(QFont("Consolas", 8, QFont.Bold))
        painter.setPen(QColor(0, 212, 255, int(200 * (b_alpha / 255.0))))
        painter.drawText(badge_x + 38, badge_y + 24, category_name.upper())

        painter.setFont(QFont("Consolas", 13, QFont.Bold))
        painter.setPen(QColor(255, 255, 255, b_alpha))
        painter.drawText(badge_x + 38, badge_y + 44, preset_name)

        # Legenda klawiszowa
        rot_status = "ROTACJA: WŁ." if self.screensaver.rotation_active else "ROTACJA: PAUZA"
        legend = f"[{rot_status}]  •  [← / →]: Zmiana presetu  •  [Spacja]: Pauza  •  [H]: Ukryj HUD  •  [ESC / Mysz]: Wyjście"
        painter.setFont(QFont("Consolas", 8, QFont.Normal))
        painter.setPen(QColor(160, 180, 200, int(180 * (b_alpha / 255.0))))
        painter.drawText(badge_x + 38, badge_y + 63, legend)


class VeritasScreensaverWindow(QWidget):
    """Główne pełnoekranowe okno wygaszacza ekranu GPU Shader z dynamiczną telemetrią."""

    closed = pyqtSignal()

    def __init__(self, parent_window=None, initial_preset: Optional[str] = None, is_preview: bool = False):
        super().__init__(None)
        self.parent_window = parent_window
        self.is_preview = is_preview
        self.setWindowTitle("Veritas Timechain Screensaver")
        
        # Flagi okna (pełny ekran lub zagnieżdżony podgląd na Windows 11)
        if not self.is_preview:
            self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(Qt.SubWindow | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        
        # Pobieranie listy presetów
        self.all_preset_names = list(PRESETS.keys())
        if not self.all_preset_names:
            self.all_preset_names = ["1. Cyber Hologram", "4. Matrix Code Cube"]

        # Wczytanie konfiguracji (z parent_window lub niezależnego ConfigManager dla trybu standalone Windows 11)
        self.config = None
        if self.parent_window and hasattr(self.parent_window, "config"):
            self.config = self.parent_window.config
        else:
            try:
                from timechain_config import ConfigManager
                self.config = ConfigManager()
            except Exception:
                self.config = None

        # Wybór początkowego presetu
        if initial_preset and initial_preset in self.all_preset_names:
            self.current_index = self.all_preset_names.index(initial_preset)
        else:
            self.current_index = 0
            if self.config:
                spec = self.config.get("screensaver_specific_preset")
                if spec and spec in self.all_preset_names:
                    self.current_index = self.all_preset_names.index(spec)

        self.current_preset_name = self.all_preset_names[self.current_index]
        self.rotation_active = True
        self._initial_mouse_pos = QCursor.pos()

        # Inicjalizacja silnika OpenGL
        from shader_visualizer import ShaderOpenGLWidget
        self.gl_widget = ShaderOpenGLWidget(self)
        self.gl_widget.scale_factor = 1.05
        
        # Przekazanie silnika audio z aplikacji głównej
        if self.parent_window and getattr(self.parent_window, "audio_engine", None):
            self.gl_widget.audio_engine = self.parent_window.audio_engine
        
        # Live network telemetry state (zero stale placeholder defaults)
        self.net_data = {
            "price": 0.0,
            "price_xtb": 0.0,
            "txs": 0.0,
            "fee": 0.0,
            "weight": 0.0,
            "blockheight": 0,
            "blockheight_b": 0,
            "halving_pct": 0.0,
            "swatch_beat": 0.0,
            "ecm": 85.0,
            "ots_levels": 8.0,
        }
        self.fetch_telemetry()

        # Nakładka HUD
        self.hud = VeritasScreensaverHUD(self)
        if self.is_preview or (self.config and not self.config.get("screensaver_show_hud", True)):
            self.hud.visible_hud = False

        # Układ warstwowy: OpenGL na spodzie, nakładka HUD na wierzchu
        layout = QStackedLayout(self)
        layout.setStackingMode(QStackedLayout.StackAll)
        layout.addWidget(self.gl_widget)
        layout.addWidget(self.hud)
        self.setLayout(layout)
        self.hud.raise_()

        # Załadowanie początkowego presetu
        self.apply_preset(self.current_preset_name)

        # Timer rotacji presetów
        interval_sec = 30
        if self.config:
            interval_sec = max(5, self.config.get("screensaver_cycle_interval_sec", 30))
            if self.config.get("screensaver_preset_mode") == "specific":
                self.rotation_active = False

        self.rotation_timer = QTimer(self)
        self.rotation_timer.timeout.connect(self.rotate_next_preset)
        if self.rotation_active:
            QTimer.singleShot(900, self._maybe_start_preset_cycle)

        # Timer odświeżania telemetrii i zegara HUD
        self.hud_timer = QTimer(self)
        self.hud_timer.timeout.connect(self._on_hud_tick)
        self.hud_timer.start(250)

        # Windows 11: Zabezpieczenie przed uśpieniem i ukrycie kursora myszy
        if not self.is_preview:
            set_windows_sleep_inhibition(True)
            try:
                QApplication.setOverrideCursor(QCursor(Qt.BlankCursor))
            except Exception:
                pass
            self.setCursor(Qt.BlankCursor)

    def _maybe_start_preset_cycle(self):
        """Na AMD nie cyklujemy 256 shaderów — Adrenalin AV po ~20 kompilacjach."""
        if getattr(self.gl_widget, "_gl_lite_compose", False):
            self.rotation_active = False
            logging.info("[Screensaver] AMD: preset cycle disabled (OpenGL compile budget)")
            return
        interval_sec = 30
        if self.config:
            interval_sec = max(5, self.config.get("screensaver_cycle_interval_sec", 30))
        if self.rotation_active:
            self.rotation_timer.start(interval_sec * 1000)

    def _on_hud_tick(self):
        self.fetch_telemetry()
        self.hud.update()

    def fetch_telemetry(self):
        """Sync live telemetry from the main application window or compute Swatch clock standalone."""
        if self.parent_window:
            try:
                p_data = getattr(self.parent_window, "pyblock_data", None)
                if isinstance(p_data, dict):
                    self.net_data["price"] = float(p_data.get("price_usd_core") or p_data.get("price_usd") or 0.0)
                    self.net_data["price_xtb"] = float(p_data.get("price_usd_xtb") or 0.0)
                    self.net_data["txs"] = float(p_data.get("mempool_tx_count") or 0.0)
                    fee_ok = p_data.get("fee_estimate_ok", True) is not False
                    self.net_data["fee"] = float(p_data.get("fee_fastest") or 0.0) if fee_ok else 0.0
                    self.net_data["weight"] = float(p_data.get("mempool_vsize_mb") or 0.0)

                if hasattr(self.parent_window, "blockheight"):
                    self.net_data["blockheight"] = int(getattr(self.parent_window, "blockheight", 0) or 0)
                if hasattr(self.parent_window, "blockheight_b"):
                    self.net_data["blockheight_b"] = int(getattr(self.parent_window, "blockheight_b", 0) or 0)

                from pyblock_quote import bitcoin_halving_remaining
                h_rem = bitcoin_halving_remaining(self.net_data.get("blockheight_b", 0))
                self.net_data["halving_pct"] = float(h_rem[1]) if h_rem else 0.0

                if hasattr(self.parent_window, "_get_swatch_time"):
                    swatch_raw = self.parent_window._get_swatch_time()
                    clean = str(swatch_raw or "").replace("@", "").replace(".beat", "").strip()
                    if clean:
                        try:
                            self.net_data["swatch_beat"] = float(clean)
                        except (ValueError, TypeError) as err:
                            logging.debug("Invalid swatch value %r: %s", swatch_raw, err)

                if hasattr(self.parent_window, "ecm_bar") and self.parent_window.ecm_bar is not None:
                    self.net_data["ecm"] = float(self.parent_window.ecm_bar.value())
            except (RuntimeError, ValueError, TypeError, AttributeError) as e:
                logging.debug("Error syncing screensaver telemetry: %s", e)
        else:
            # Compute live Swatch .beat time when launched standalone
            now = time.time()
            bmt_seconds = (now + 3600) % 86400  # Biel Meantime = UTC + 1h
            self.net_data["swatch_beat"] = round(bmt_seconds / 86.4, 2)

    def apply_preset(self, preset_name: str):
        """Aplikuje wybrany shader preset do renderera OpenGL."""
        self.current_preset_name = preset_name
        code = PRESETS.get(preset_name)
        if not code:
            all_p = ShaderPresetManager.load_all_presets()
            pdata = all_p.get(preset_name, {})
            code = pdata.get("shader", {}).get("glsl_code", "")

        self.gl_widget.active_preset_name = preset_name
        self.gl_widget.current_fs_code = code
        if getattr(self.gl_widget, "_gl_paused", False):
            self.gl_widget._pending_preset = preset_name
            self.hud.trigger_preset_badge_fade()
            self.hud.update()
            return
        if self.gl_widget.context():
            try:
                self.gl_widget.makeCurrent()
                self.gl_widget.compile_current_shader()
                self.gl_widget.doneCurrent()
            except Exception as e:
                logging.debug(f"apply_preset compile error: {e}")
        self.gl_widget.update()
        self.hud.trigger_preset_badge_fade()
        self.hud.update()

    def rotate_next_preset(self):
        """Przełącza na kolejny preset z listy."""
        if not self.all_preset_names:
            return
        self.current_index = (self.current_index + 1) % len(self.all_preset_names)
        self.apply_preset(self.all_preset_names[self.current_index])

    def rotate_prev_preset(self):
        """Przełącza na poprzedni preset z listy."""
        if not self.all_preset_names:
            return
        self.current_index = (self.current_index - 1) % len(self.all_preset_names)
        self.apply_preset(self.all_preset_names[self.current_index])

    def toggle_rotation(self):
        """Pauzuje lub wznawia automatyczną rotację presetów."""
        self.rotation_active = not self.rotation_active
        if self.rotation_active:
            interval_sec = 30
            if self.config:
                interval_sec = max(5, self.config.get("screensaver_cycle_interval_sec", 30))
            self.rotation_timer.start(interval_sec * 1000)
        else:
            self.rotation_timer.stop()
        self.hud.trigger_preset_badge_fade()
        self.hud.update()

    def toggle_hud(self):
        """Włącza/wyłącza widoczność nakładki HUD."""
        self.hud.visible_hud = not self.hud.visible_hud
        self.hud.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.is_preview:
            return
        if not hasattr(self, "_initial_mouse_pos") or self._initial_mouse_pos is None:
            self._initial_mouse_pos = event.globalPos()
            return
        # Próg tolerancji 35px dla myszy gamingowych o wysokim DPI / polling rate na Windows 11
        current_pos = event.globalPos()
        dist = (current_pos - self._initial_mouse_pos).manhattanLength()
        if dist > 35:
            self.close()

    def mousePressEvent(self, event: QMouseEvent):
        if self.is_preview:
            return
        self.close()

    def keyPressEvent(self, event: QKeyEvent):
        if self.is_preview:
            return
        key = event.key()
        if key in (Qt.Key_Left, Qt.Key_A):
            self.rotate_prev_preset()
        elif key in (Qt.Key_Right, Qt.Key_D):
            self.rotate_next_preset()
        elif key in (Qt.Key_Space, Qt.Key_P):
            self.toggle_rotation()
        elif key == Qt.Key_H:
            self.toggle_hud()
        else:
            self.close()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "hud") and self.hud:
            self.hud.setGeometry(self.rect())
            self.hud.raise_()

    def closeEvent(self, event):
        self.rotation_timer.stop()
        self.hud_timer.stop()
        if not self.is_preview:
            try:
                QApplication.restoreOverrideCursor()
            except Exception:
                pass
            self.setCursor(Qt.ArrowCursor)
            set_windows_sleep_inhibition(False)
        self.closed.emit()
        if self.parent_window:
            try:
                self.parent_window.show()
                self.parent_window.showNormal()
                self.parent_window.raise_()
                self.parent_window.activateWindow()
                if sys.platform == "win32":
                    try:
                        import ctypes
                        hwnd = int(self.parent_window.winId())
                        ctypes.windll.user32.BringWindowToTop(hwnd)
                        ctypes.windll.user32.SetForegroundWindow(hwnd)
                    except Exception:
                        pass
            except Exception as e:
                logging.warning(f"Błąd przywracania parent_window: {e}")
        super().closeEvent(event)


class VeritasScreensaverManager(QObject):
    """Zarządca wygaszacza ekranu działający w tle aplikacji z hybrydową detekcją bezczynności."""

    screensaver_started = pyqtSignal()
    screensaver_stopped = pyqtSignal()

    def __init__(self, main_window):
        super().__init__(main_window)
        self.main_window = main_window
        self.active_window: Optional[VeritasScreensaverWindow] = None
        self.last_app_activity_ts = time.time()
        
        # Zapobiegaj zamykaniu aplikacji przy zamykaniu okna wygaszacza
        app = QApplication.instance()
        if app:
            app.setQuitOnLastWindowClosed(False)
            app.installEventFilter(self)

        # Timer monitorujący bezczynność (sprawdza co 2 sekundy)
        self.idle_check_timer = QTimer(self)
        self.idle_check_timer.timeout.connect(self._check_idle_threshold)
        self.idle_check_timer.start(2000)

    def eventFilter(self, watched, event):
        # 2: KeyPress, 5: MouseButtonPress, 6: MouseButtonRelease, 12: Paint, etc.
        etype = event.type()
        if etype in (2, 5, 6, 7, 31): # KeyPress, MouseButtonPress, MouseButtonRelease, MouseMove, Wheel
            self.last_app_activity_ts = time.time()
        return super().eventFilter(watched, event)

    def is_active(self) -> bool:
        return self.active_window is not None and self.active_window.isVisible()

    def launch(self, initial_preset: Optional[str] = None):
        """Uruchamia pełnoekranowy wygaszacz ekranu natychmiast."""
        if self.is_active():
            if initial_preset and self.active_window:
                self.active_window.apply_preset(initial_preset)
            return

        self.active_window = VeritasScreensaverWindow(self.main_window, initial_preset=initial_preset)
        self.active_window.closed.connect(self._on_screensaver_closed)

        # Windows 11 Multi-Monitor: Wybierz monitor, na którym znajduje się kursor myszy
        app = QApplication.instance()
        if app:
            cursor_pos = QCursor.pos()
            screen = app.screenAt(cursor_pos) or app.primaryScreen()
            if screen:
                self.active_window.setGeometry(screen.geometry())

        self.active_window.showFullScreen()
        self.screensaver_started.emit()
        logging.info("Veritas Screensaver: Wygaszacz ekranu został uruchomiony.")

    def close(self):
        """Zamyka aktywny wygaszacz ekranu."""
        if self.active_window:
            self.active_window.close()
            self.active_window = None

    def toggle(self):
        """Przełącza stan wygaszacza ekranu (uruchom / zamknij)."""
        if self.is_active():
            self.close()
        else:
            self.launch()

    def _on_screensaver_closed(self):
        self.active_window = None
        self.last_app_activity_ts = time.time()
        self.screensaver_stopped.emit()
        logging.info("Veritas Screensaver: Wygaszacz ekranu został zamknięty.")
        if self.main_window:
            try:
                self.main_window.show()
                self.main_window.showNormal()
                self.main_window.raise_()
                self.main_window.activateWindow()
                if sys.platform == "win32":
                    try:
                        import ctypes
                        hwnd = int(self.main_window.winId())
                        ctypes.windll.user32.BringWindowToTop(hwnd)
                        ctypes.windll.user32.SetForegroundWindow(hwnd)
                    except Exception:
                        pass
            except Exception as e:
                logging.warning(f"Błąd przywracania widgetu głównego: {e}")

    def _check_idle_threshold(self):
        """Sprawdza, czy czas bezczynności przekroczył próg określony w konfiguracji."""
        if self.is_active():
            return

        if not self.main_window or not hasattr(self.main_window, "config"):
            return

        cfg = self.main_window.config
        if not cfg.get("screensaver_enabled", False):
            return

        idle_mins = cfg.get("screensaver_idle_minutes", 5)
        if idle_mins <= 0:
            return

        threshold_ms = idle_mins * 60 * 1000

        # Hybrydowa detekcja: systemowa (Windows/Linux X11) oraz wewnątrz-aplikacyjna
        sys_idle_ms = get_system_idle_time_ms()
        app_idle_ms = int((time.time() - self.last_app_activity_ts) * 1000)

        # Jeśli system operacyjny zwraca realną bezczynność całego pulpitu,
        # aktywność użytkownika w dowolnym oknie resetuje licznik.
        if sys_idle_ms > 0:
            eff_idle_ms = min(sys_idle_ms, app_idle_ms)
        else:
            eff_idle_ms = app_idle_ms

        if eff_idle_ms >= threshold_ms:
            logging.info(f"Veritas Screensaver: Wykryto bezczynność {eff_idle_ms // 1000}s >= {threshold_ms // 1000}s. Uruchamianie wygaszacza.")
            self.launch()


class VeritasScreensaverConfigDialog(QDialog):
    """Natywny dialog konfiguracyjny wygaszacza ekranu (Windows 11 / Linux).
    Wywoływany przy uruchomieniu z flagą /c w Windows 11 lub z poziomu menu aplikacji.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Veritas Timechain Screensaver — Ustawienia Windows 11")
        self.setFixedSize(560, 480)
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
        
        # Wczytaj konfigurację
        try:
            from timechain_config import ConfigManager
            self.config = ConfigManager()
        except Exception:
            self.config = None

        self.init_ui()
        self.apply_theme()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Nagłówek
        lbl_title = QLabel("🌌 VERITAS TIMECHAIN SCREENSAVER 256")
        lbl_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #00ffd4; font-family: 'Segoe UI', sans-serif;")
        layout.addWidget(lbl_title)

        lbl_desc = QLabel("Konfiguracja wygaszacza ekranu GPU z Master Bankiem 268 presetów dla Windows 11.")
        lbl_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")
        layout.addWidget(lbl_desc)

        # Sekcja: Tryb odtwarzania presetów
        grp_mode = QGroupBox("Tryb odtwarzania shaderów")
        v_mode = QVBoxLayout(grp_mode)
        
        self.radio_cycle = QRadioButton("🔄 Cykliczna rotacja wszystkich 268 presetów (145 BPM)")
        self.radio_specific = QRadioButton("🎯 Wybrany pojedynczy preset z Master Banku:")
        
        mode_val = self.config.get("screensaver_preset_mode", "cycle") if self.config else "cycle"
        self.radio_cycle.setChecked(mode_val == "cycle")
        self.radio_specific.setChecked(mode_val == "specific")
        
        self.combo_presets = QComboBox()
        for name in list(PRESETS.keys()):
            cat = ShaderPresetManager.infer_category(name)
            self.combo_presets.addItem(f"[{cat[:3]}] {name}", name)
            
        cur_specific = self.config.get("screensaver_specific_preset", "1. Cyber Hologram") if self.config else "1. Cyber Hologram"
        idx = self.combo_presets.findData(cur_specific)
        if idx >= 0:
            self.combo_presets.setCurrentIndex(idx)
            
        v_mode.addWidget(self.radio_cycle)
        v_mode.addWidget(self.radio_specific)
        v_mode.addWidget(self.combo_presets)
        layout.addWidget(grp_mode)

        # Sekcja: Parametry czasowe
        grp_time = QGroupBox("Parametry rotacji i bezczynności")
        h_time = QHBoxLayout(grp_time)

        lbl_rot = QLabel("Czas rotacji presetu (sek):")
        self.spin_rot = QSpinBox()
        self.spin_rot.setRange(5, 600)
        self.spin_rot.setValue(int(self.config.get("screensaver_cycle_interval_sec", 30)) if self.config else 30)
        
        lbl_idle = QLabel("Czas bezczynności (min):")
        self.spin_idle = QSpinBox()
        self.spin_idle.setRange(1, 120)
        self.spin_idle.setValue(int(self.config.get("screensaver_idle_minutes", 5)) if self.config else 5)

        h_time.addWidget(lbl_rot)
        h_time.addWidget(self.spin_rot)
        h_time.addSpacing(15)
        h_time.addWidget(lbl_idle)
        h_time.addWidget(self.spin_idle)
        layout.addWidget(grp_time)

        # Sekcja: Opcje wizualne i audio
        self.chk_hud = QCheckBox("Pokazuj nakładkę telemetryczną HUD (Bitcoin / Halving / Swatch Beat)")
        self.chk_hud.setChecked(bool(self.config.get("screensaver_show_hud", True)) if self.config else True)
        layout.addWidget(self.chk_hud)

        self.chk_audio = QCheckBox("Reaktywność na muzykę trance 145 BPM (Kick, Rolling Bassline, Sweeps)")
        self.chk_audio.setChecked(bool(self.config.get("screensaver_audio_reactive", True)) if self.config else True)
        layout.addWidget(self.chk_audio)

        self.chk_mining_work = QCheckBox("Wygaszacz → tryb pracy kopania (autostart PyBlockMiner)")
        self.chk_mining_work.setChecked(
            bool(self.config.get("screensaver_mining_work_mode", True)) if self.config else True
        )
        layout.addWidget(self.chk_mining_work)

        self.chk_mining_pause = QCheckBox("Po wybudzeniu zatrzymaj minera (pause on wake)")
        self.chk_mining_pause.setChecked(
            bool(self.config.get("screensaver_mining_pause_on_wake", False)) if self.config else False
        )
        layout.addWidget(self.chk_mining_pause)

        layout.addStretch()

        # Dolne przyciski
        h_btns = QHBoxLayout()
        btn_test = QPushButton("▶ Przetestuj (Pełny ekran)")
        btn_test.clicked.connect(self._on_test_clicked)

        btn_save = QPushButton("Zapisz")
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._on_save_clicked)

        btn_cancel = QPushButton("Anuluj")
        btn_cancel.clicked.connect(self.reject)

        h_btns.addWidget(btn_test)
        h_btns.addStretch()
        h_btns.addWidget(btn_cancel)
        h_btns.addWidget(btn_save)
        layout.addLayout(h_btns)

    def apply_theme(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0b111e;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid rgba(0, 255, 212, 0.3);
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                color: #00ffd4;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 4px;
            }
            QComboBox, QSpinBox {
                background-color: #141e30;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 5px;
                padding: 5px 8px;
            }
            QComboBox:hover, QSpinBox:hover {
                border-color: #00ffd4;
            }
            QCheckBox, QRadioButton {
                color: #cbd5e1;
                font-size: 12px;
                spacing: 6px;
            }
            QPushButton {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 7px 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0f766e;
                border-color: #00ffd4;
                color: #ffffff;
            }
        """)

    def _on_test_clicked(self):
        sel_preset = self.combo_presets.currentData() if self.radio_specific.isChecked() else None
        win = VeritasScreensaverWindow(initial_preset=sel_preset)
        win.showFullScreen()

    def _on_save_clicked(self):
        if self.config:
            self.config.set("screensaver_preset_mode", "specific" if self.radio_specific.isChecked() else "cycle")
            sel_preset = self.combo_presets.currentData()
            if sel_preset:
                self.config.set("screensaver_specific_preset", sel_preset)
            self.config.set("screensaver_cycle_interval_sec", self.spin_rot.value())
            self.config.set("screensaver_idle_minutes", self.spin_idle.value())
            self.config.set("screensaver_show_hud", self.chk_hud.isChecked())
            self.config.set("screensaver_audio_reactive", self.chk_audio.isChecked())
            if hasattr(self, "chk_mining_work"):
                self.config.set("screensaver_mining_work_mode", self.chk_mining_work.isChecked())
            if hasattr(self, "chk_mining_pause"):
                self.config.set("screensaver_mining_pause_on_wake", self.chk_mining_pause.isChecked())
            self.config.save()
        self.accept()


def run_standalone_screensaver():
    """Obsługa standardowego protokołu wygaszaczy ekranu Windows 11 (.scr) oraz bezpośredniego uruchomienia."""
    # 1. Włącz obsługę High-DPI dla Windows 11 (Per-Monitor v2, ekrany 4K, skalowanie 125%-200%)
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    if sys.platform == 'win32':
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("VeritasTimechainScreensaver")

    args = sys.argv[1:]
    mode = "run"
    parent_hwnd = None

    if args:
        first_arg = args[0].lower().strip()
        # Windows 11 standard screensaver arguments: /s, /c, /p <hwnd> or /c:<hwnd>
        if first_arg.startswith(("/s", "-s")):
            mode = "run"
        elif first_arg.startswith(("/c", "-c")):
            mode = "config"
            if ":" in first_arg:
                try: parent_hwnd = int(first_arg.split(":")[1])
                except Exception: pass
            elif len(args) > 1:
                try: parent_hwnd = int(args[1])
                except Exception: pass
        elif first_arg.startswith(("/p", "-p")):
            mode = "preview"
            if ":" in first_arg:
                try: parent_hwnd = int(first_arg.split(":")[1])
                except Exception: pass
            elif len(args) > 1:
                try: parent_hwnd = int(args[1])
                except Exception: pass
        elif first_arg in ("/h", "-h", "--help"):
            print("Veritas Timechain GPU Shader Screensaver (Windows 11 / Linux)")
            print("Użycie:")
            print("  screensaver.py /s          - Pełny ekran (ScreenSaver Mode)")
            print("  screensaver.py /c          - Ustawienia wygaszacza (Config Dialog)")
            print("  screensaver.py /p <HWND>   - Podgląd w oknie Windows Settings")
            return

    if mode == "config":
        dlg = VeritasScreensaverConfigDialog()
        dlg.exec_()
        return

    elif mode == "preview" and parent_hwnd:
        try:
            # W Windows 11 podgląd osadzany jest w oknie dialogowym ustawień
            from PyQt5.QtGui import QWindow
            container = QWindow.fromWinId(parent_hwnd)
            win = VeritasScreensaverWindow(parent_window=None, is_preview=True)
            win.setWindowFlags(Qt.SubWindow | Qt.FramelessWindowHint)
            if hasattr(win, "hud") and win.hud:
                win.hud.visible_hud = False
            preview_container = QWidget.createWindowContainer(container)
            win.setParent(preview_container)
            win.setGeometry(0, 0, container.width(), container.height())
            win.show()
            app.exec_()
            return
        except Exception as e:
            logging.error(f"Błąd trybu podglądu Windows 11: {e}")
            return

    else:
        # Tryb pełnoekranowy (domyślny)
        win = VeritasScreensaverWindow(parent_window=None)
        
        # Windows 11 Multi-Monitor: Uruchom na aktywnym ekranie (tam gdzie kursor myszy)
        cursor_pos = QCursor.pos()
        screen = app.screenAt(cursor_pos) or app.primaryScreen()
        if screen:
            win.setGeometry(screen.geometry())
            
        win.showFullScreen()
        app.exec_()
        return_to_widget()


def return_to_widget():
    """Przywraca działający widget lub uruchamia go, gdy wygaszacz kończy pracę w trybie standalone."""
    # 1. Jeśli na Windows: spróbuj znaleźć istniejące okno widgetu i przenieść na wierzch
    if sys.platform == "win32":
        try:
            import ctypes
            EnumWindows = ctypes.windll.user32.EnumWindows
            EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            GetWindowText = ctypes.windll.user32.GetWindowTextW
            GetWindowTextLength = ctypes.windll.user32.GetWindowTextLengthW
            IsWindowVisible = ctypes.windll.user32.IsWindowVisible
            SetForegroundWindow = ctypes.windll.user32.SetForegroundWindow
            ShowWindow = ctypes.windll.user32.ShowWindow

            found_hwnd = []
            def foreach_window(hwnd, lParam):
                if IsWindowVisible(hwnd):
                    length = GetWindowTextLength(hwnd)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        GetWindowText(hwnd, buff, length + 1)
                        title = buff.value
                        if "Veritas" in title or "Timechain" in title:
                            found_hwnd.append(hwnd)
                return True

            EnumWindows(EnumWindowsProc(foreach_window), 0)
            if found_hwnd:
                for h in found_hwnd:
                    ShowWindow(h, 9)  # SW_RESTORE
                    SetForegroundWindow(h)
                return
        except Exception as e:
            logging.debug(f"Błąd szukania okna widgetu: {e}")

    # 2. Jeśli na Linux: spróbuj użyć wmctrl
    if sys.platform.startswith("linux"):
        try:
            import subprocess
            res = subprocess.run(["wmctrl", "-a", "Veritas"], capture_output=True)
            if res.returncode == 0:
                return
        except Exception:
            pass

    # 3. Jeśli widget nie był uruchomiony w tle, uruchom go (run.py)
    try:
        from veritas_desktop._paths import repo_root as _pkg_repo_root
        base_dir = str(_pkg_repo_root())
        run_py = os.path.join(base_dir, "run.py")
        if os.path.exists(run_py):
            import subprocess
            subprocess.Popen([sys.executable, run_py], cwd=base_dir)
            logging.info(f"Przywrócono widget: uruchomiono {run_py}")
    except Exception as e:
        logging.error(f"Nie udało się uruchomić widgeta: {e}")


if __name__ == "__main__":
    run_standalone_screensaver()
