# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — Configuration Manager & Shared Constants
"""
import os
import sys
import json
import logging
import threading
import time
import hashlib
import hmac
from typing import Any, Dict, List, Optional

# --- Metadata ---
APP_VERSION = "21.7.0"  # Unified QT version (Experimental Build)
APP_CODENAME = "Thermodynamic Alignment [Qt Eksperymentalna]"
CONFIG_FILENAME = "timechain_config_v15.json"
VERITAS_PROTOCOL_VERSION = "v10.3"

# Public author identity (not keys — donation / PayNym payment code only)
AUTHOR_NAME = "Wojciech 'adepthus' Durmaj"
AUTHOR_BTC_ADDRESS = "1Lov3hsvRsMP8rjJfiKmKHnTBwXp1j7Dam"
AUTHOR_PAYNYM = (
    "PM8TJLSewczcreb4LYPbpUUvGrWTELxi8wHxkWJQATvRWDDZbMze13FZ91KUkQ8MFwpgh3RG63acgQcJzYr92Avb4sAtK4KJyV22Kn2z9xeJDQK13Qy2"
)
AUTHOR_MOTTO = (
    "TRUTH as PATTERN -> IDENTITY as INTENTION -> TIME as EVOLUTION => REINFORCED HONESTY"
)

# --- Suwerenność Węzła (edukacja, nie twardy lock) ---
# Oba łańcuchy to Bitcoin, dwie warstwy od początku:
#   L1-A ticker XBT: Blake2b, węzeł Bitcoin Knots (header v2 od 961640).
#     Portfel desktop: Shrike (github.com/privkeyio/shrike), fork Sparrow.
#     Portfel w węźle: wbudowany wallet Knots, SIGHASH_UNIFIED (0x21).
#   L1-B ticker BTC: Bitcoin Core, SHA-256d (mempool.space).
# Last XBT (XBT/USDT, dawniej BTCB2/USDT) pochodzi z publicznego tickera NonKYC.
# Katalog wynajmu PyBLØCK zostaje osobnym kursem implikowanym (sats/XBT).
TICKER_L1A = "XBT"
TICKER_L1B = "BTC"
CHAIN_A_NAME = "XBT (Blake2b)"
CHAIN_B_NAME = "BTC (SHA-256d)"
#   L1-A: XBT — czysta UTXO (mempool.guide / Knots, datacarrier=0)
#   L1-B: BTC — SHA-256d z narzutem OP_RETURN (mempool.space)
# Po cutoverze publiczne mempoole OFF (chyba że allow_public_mempool_telemetry).
# Pełna suwerenność = własny węzeł / Electrum.
# Cutover uruchamia warstwę edukacyjną w HUD, nie odcina tipa.
import datetime as _dt
SOVEREIGNTY_CUTOVER_DATE = _dt.datetime(2026, 9, 1, 0, 0, 0)


def get_asset_path(filename: str) -> str:
    """
    Zwraca poprawną bezwzględną ścieżkę do zasobu statycznego (np. 'celtic_knot.png'),
    działającą w środowisku deweloperskim oraz w zamrożonym pakiecie PyInstaller (sys._MEIPASS).
    """
    if hasattr(sys, "_MEIPASS"):
        p = os.path.join(sys._MEIPASS, filename)
        if os.path.exists(p):
            return p
    try:
        from veritas_desktop._paths import repo_root as _pkg_repo_root
        base_dir = str(_pkg_repo_root())
    except ImportError:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    p = os.path.join(base_dir, filename)
    if os.path.exists(p):
        return p
    if os.path.exists(filename):
        return os.path.abspath(filename)
    return p


def get_sovereignty_status(now: Optional["_dt.datetime"] = None) -> Dict[str, Any]:
    """
    Stan ery edukacyjnej suwerenności.
    {"active": bool, "days_remaining": int, "cutover_date": datetime}
    active=True oznacza: HUD przypomina o własnym węźle; publiczne mempoole
    L1-A / L1-B są zablokowane, dopóki config.allow_public_mempool_telemetry=True.
    """
    now = now or _dt.datetime.now()
    delta = SOVEREIGNTY_CUTOVER_DATE - now
    active = delta.total_seconds() <= 0
    days_remaining = 0 if active else max(0, delta.days + (1 if delta.seconds > 0 else 0))
    return {
        "active": active,
        "days_remaining": days_remaining,
        "cutover_date": SOVEREIGNTY_CUTOVER_DATE
    }

# --- Veritas Protocol Visual Identity ---
VERITAS_COLORS = {
    "gold": "#F5A623",       # Truth / Prawda
    "deep_blue": "#1A2332",  # Timechain / Depth
    "cyan": "#00D4FF",       # Verification / Weryfikacja
    "dark_bg": "#0D1117",    # Dark mode background
    "green_ok": "#2ECC71",   # Valid / Zweryfikowane
    "red_alert": "#E74C3C",  # Invalid / Alert
    "purple": "#8B5CF6",     # Governance / VoicePower
}

# --- Shared Widget Appearance Mappings ---
WIDGET_SHAPES = {
    "rounded_rect": "Zaokrąglony prostokąt",
    "crystal_prism": "💎 3D Kryształ (Crystal Prism)",
    "crystal_block": "✨ 3D Kryształowy Blok (Crystal Block)",
    "crystal_hologram": "🔮 Holograficzny Kryształ Demoscenowy",
    "pill": "Kapsułka (Pill)",
    "hexagon": "Sześciokąt (Hexagon)",
    "circle": "Koło (Circle)",
    "rect": "Klasyczny prostokąt"
}

WIDGET_TEMPLATES = {
    "3d_glass_plate": "Szklana płytka 3D",
    "3d_cube": "Kryształ 3D (Cube)",
    "shader_cube": "Kostka 3D GPU Shader (LAB)",
    "glass_shadow": "Transparentny / Animowany (Glass)",
    "cyberpunk": "Cyberpunk/Neon",
    "console": "Terminal/Konsola",
    "compact": "Kompaktowy",
    "minimalist": "Minimalistyczny"
}


def _is_windows() -> bool:
    return sys.platform == 'win32'

# --- Dependency Availability Management ---
_OPTIONAL_DEPENDENCIES: Dict[str, bool] = {
    'requests': False,
    'mss': False,
    'cv2': False,
    'numpy': False,
    'pynput': False,
    'pyperclip': False,
    'screeninfo': False,
    'qrcode': False,
    'opentimestamps': False,
    'cryptography': False,
    'keyring': False,
    'simpleaudio': False
}

_IMPORT_ERRORS: Dict[str, str] = {}

try:
    import requests
    _OPTIONAL_DEPENDENCIES['requests'] = True
except Exception as e:
    _IMPORT_ERRORS['requests'] = f"{type(e).__name__}: {e}"

try:
    import mss
    _OPTIONAL_DEPENDENCIES['mss'] = True
except Exception as e:
    _IMPORT_ERRORS['mss'] = f"{type(e).__name__}: {e}"

try:
    import cv2
    _OPTIONAL_DEPENDENCIES['cv2'] = True
except Exception as e:
    _IMPORT_ERRORS['cv2'] = f"{type(e).__name__}: {e}"

try:
    import numpy as np
    _OPTIONAL_DEPENDENCIES['numpy'] = True
except Exception as e:
    _IMPORT_ERRORS['numpy'] = f"{type(e).__name__}: {e}"

try:
    from pynput import keyboard
    _OPTIONAL_DEPENDENCIES['pynput'] = True
except Exception as e:
    _IMPORT_ERRORS['pynput'] = f"{type(e).__name__}: {e}"

try:
    import pyperclip
    _OPTIONAL_DEPENDENCIES['pyperclip'] = True
except Exception as e:
    _IMPORT_ERRORS['pyperclip'] = f"{type(e).__name__}: {e}"

try:
    from screeninfo import get_monitors
    _OPTIONAL_DEPENDENCIES['screeninfo'] = True
except Exception as e:
    _IMPORT_ERRORS['screeninfo'] = f"{type(e).__name__}: {e}"

try:
    import qrcode
    _OPTIONAL_DEPENDENCIES['qrcode'] = True
except Exception as e:
    _IMPORT_ERRORS['qrcode'] = f"{type(e).__name__}: {e}"

try:
    import opentimestamps
    _OPTIONAL_DEPENDENCIES['opentimestamps'] = True
except Exception as e:
    _IMPORT_ERRORS['opentimestamps'] = f"{type(e).__name__}: {e}"

try:
    from cryptography.fernet import Fernet
    _OPTIONAL_DEPENDENCIES['cryptography'] = True
except Exception as e:
    _IMPORT_ERRORS['cryptography'] = f"{type(e).__name__}: {e}"

try:
    import keyring
    _OPTIONAL_DEPENDENCIES['keyring'] = True
except Exception as e:
    _IMPORT_ERRORS['keyring'] = f"{type(e).__name__}: {e}"

# Rozszerzenie C (_simpleaudio) w pakiecie simpleaudio wywołuje PyMem_Free() bez
# pobrania GIL (PyGILState_Ensure) w natywnym wątku WinMM/ALSA, co w Pythonie 3.12+
# (per-interpreter pymalloc / tstate->interp) powoduje natychmiastowy segfault
# 0xC0000005 (-1073741819) po zakończeniu odtwarzania bufora.
if sys.version_info < (3, 12) and not sys.platform.startswith("win"):
    try:
        import simpleaudio
        _OPTIONAL_DEPENDENCIES['simpleaudio'] = True
    except Exception as e:
        _IMPORT_ERRORS['simpleaudio'] = f"{type(e).__name__}: {e}"
else:
    _OPTIONAL_DEPENDENCIES['simpleaudio'] = False


class ConfigManager:
    """Zarządza ładowaniem, zapisywaniem i migracją konfiguracji aplikacji."""
    _last_instance_ref = None

    @classmethod
    def last_instance(cls) -> Optional["ConfigManager"]:
        """Ostatnio utworzona konfiguracja (polityka Tor dla modułów bez jawnego config)."""
        ref = cls._last_instance_ref
        return ref() if ref is not None else None

    def __init__(self, filename: str = CONFIG_FILENAME):
        import weakref
        ConfigManager._last_instance_ref = weakref.ref(self)
        self.config_path = self._get_config_path(filename)
        self._config_lock = threading.Lock()
        # FIX (audyt zewnętrzny): _get_legacy_system_key() (słaby fallback oparty na
        # username+hostname+zahardkodowanej soli) już zawsze logował logging.critical()
        # przy każdym użyciu — ale log to za mało: zwykły użytkownik nigdy go nie
        # zobaczy. Ta flaga pozwala GUI pokazać jednorazowe, widoczne ostrzeżenie
        # zamiast polegać wyłącznie na pliku logu.
        self.security_fallback_used = False
        self._keyring_profile_keys = set()
        self.config = self._load()
        self._migrate_public_mempool_telemetry_default()
        if self.config.get("_migrated_allow_public_mempool_telemetry") and self.config.get("allow_public_mempool_telemetry") is True:
            try:
                self.save()
            except Exception:
                pass
        if self._migrate_nonkyc_opt_in():
            try:
                self.save()
            except Exception:
                pass

    def _get_config_path(self, filename: str) -> str:
        try:
            base_path = (os.getenv('APPDATA') if _is_windows() else os.path.expanduser("~"))
            if not base_path:
                base_path = os.path.expanduser("~")
            app_dir = os.path.join(base_path, ".TimechainWidget")
            os.makedirs(app_dir, exist_ok=True)
            return os.path.join(app_dir, filename)
        except OSError as e:
            logging.error(f"Nie można utworzyć katalogu konfiguracyjnego: {e}")
            return filename

    def get_default_config(self) -> Dict[str, Any]:
        try:
            import locale
            sys_lang = locale.getlocale()[0] or "en"
            default_lang = "pl" if sys_lang.startswith("pl") else "en"
        except Exception:
            default_lang = "en"
        return {
            "version": APP_VERSION, "language": default_lang, "first_run_completed": False, "allow_public_mempool_telemetry": True, "fetch_btc_price": True, "fetch_xtb_price": False, "fetch_xtb_price_opt_in": False, "hud_show_price_xtb": True, "node_rpc_allow_insecure_ssl": False, "app_mode": "full", "line_1_enabled": True, "prompt_line_1": "'adepthus-was-here' '@' 'timechain'", "line_2_enabled": True, "prompt_line_2": "d MMMM yyyy HH:mm | '₿eattime' @ | 'XBT:' %blockheight%", "line_3_enabled": True, "prompt_line_3": "'Hash XBT:' %hash%", "line_4_enabled": True, "prompt_line_4": "'Seal:' %seal% | 'UTXO:' %utxo%", "line_5_enabled": True, "prompt_line_5": "'BTC:' %blockheight_b% | 'Hash BTC:' %hash_b%", "line_6_enabled": False, "prompt_line_6": "dd.MM.yyyy HH:mm:ss 'Beattime' @ 'XBT:' %blockheight%", "generate_glyphs": True, "glyph_seed": "adepthus-was-here", "glyph_type": "text", "glyph_private_key": "", "glyph_public_key": "", "active_glyph_profile": "Domyślny", "glyph_profiles": [{"name": "Domyślny", "glyph_type": "text", "glyph_seed": "adepthus-was-here", "glyph_private_key": "", "glyph_public_key": ""}], "font_family": "Segoe UI", "base_font_size": 15, "font_weight": "bold", "font_slant": "roman", "text_color": "white", "use_outline": True, "outline_color": "#333333", "outline_thickness": 2, "shadow_style": "outline", "shadow_direction": "down-right", "line_1_align": "left", "line_2_align": "left", "line_3_align": "left", "line_4_align": "left", "line_5_align": "left", "line_6_align": "left", "lock_position": False, "always_on_top": True, "display_full_hash": False, "capture_folder": os.path.join(os.path.expanduser("~"), "Timechain_Captures"), "capture_filename_prefix": "timechain_capture_%blockheight%_", "use_capture_filename_prefix": True, "hide_widget_on_capture": True, "capture_screen": "Wszystkie ekrany", "watermark_style": "tiled", "watermark_arranged_count": 5, "watermark_opacity": 30, "watermark_angle": 30, "watermark_use_shadow": False, "watermark_auto_scale": True, "watermark_qr_code_size": 150, "watermark_qr_position": "center", "video_duration": 10, "gif_duration": 7, "auto_color_inversion": False, "brightness_threshold": 128, "data_fetch_interval_s": 60, "use_custom_node": False, "custom_node_url": "http://127.0.0.1:8332", "custom_node_user": "", "custom_node_pass": "", "dual_chain_enabled": False, "chain_a_name": "XBT (Blake2b)", "chain_a_mempool_url": "https://mempool.guide", "chain_b_name": "BTC (SHA-256d)", "chain_b_mempool_url": "https://mempool.space", "use_custom_node_b": False, "custom_node_b_url": "http://127.0.0.1:8333", "custom_node_b_user": "", "custom_node_b_pass": "", "pyblock_command": "python -m pyblock" if _is_windows() else "pyblock", "last_position": "+100+100", "about_show_qr_code": True, "about_qr_code_size": 120, "veritas_include_seal": False, "veritas_epistemic_tag": "", "status_bar_color_ok": "#F5A623", "status_bar_color_err": "#E74C3C", "veritas_always_seal": False, "auto_update_check": False, "ots_enabled": False, "ots_calendar_url": "https://a.pool.opentimestamps.org", "ots_auto_submit": True, "rfc3161_enabled": False, "rfc3161_server_url": "https://freetsa.org/tsr", "rfc3161_ca_cert": "", "flower_enabled": True, "flower_opacity": 35, "flower_thickness": 1.2, "flower_tilt": 65, "flower_scale": 70, "flower_density": 2, "flower_yaw": 0, "flower_horizon": 12, "flower_glow": True, "flower_spheres": False, "flower_pulse": True, "cube_shadow": True, "flower_shadow_opacity": 45, "opreturn_enabled": False, "opreturn_payload_prefix": "VERITAS:", "opreturn_max_bytes": 80, "opreturn_use_bitcoin_core": False, "bitcoin_core_rpc_url": "http://127.0.0.1:8332", "bitcoin_core_rpc_user": "", "bitcoin_core_rpc_pass": "", "opreturn_fee_sat_per_vb": 15,             "hud_show_sovereignty_countdown": True,

            # ── Block FX (sesja /7777): efekty "znaleziono blok" per łańcuch ──
            "blockfx_a_enabled": True,
            "blockfx_a_theme": "lightning",   # lightning|fire|water|wind|granite
            "blockfx_a_complexity": 3,        # 1..5 (COMPLEXITY_PRESETS)
            "blockfx_a_duration_ms": 1400,
            "blockfx_a_color_mode": "theme",  # theme|chain
            "blockfx_b_enabled": True,
            "blockfx_b_theme": "granite",
            "blockfx_b_complexity": 3,
            "blockfx_b_duration_ms": 1600,
            "blockfx_b_color_mode": "chain",
            "granite_variant": "grey",        # grey|red|black|green
            "granite_hold_ms": 2200,
            "granite_engrave_text": True,

            # ── Cień napisów HUD (niezależny lub zsynchronizowany z watermarkiem)
            "hud_text_shadow_enabled": False,
            "hud_text_shadow_style": "drop",  # drop|glow|offset|outline
            "hud_text_shadow_angle": 135,     # knob 0-359 (0=prawo, CW)
            "hud_text_shadow_distance": 2,
            "hud_text_shadow_sync_watermark": True,

            # ── Płynne skalowanie hover (min↔max, interpolacja w anim_tick)
            "hover_scale_enabled": False,
            "hover_scale_min": 1.0,
            "hover_scale_max": 1.20,
            "hover_scale_speed": 0.18,

            # ── Frame ripples (sesja /7777): kręgi wody pod kursorem na rantcie
            "frame_ripples_enabled": True, "bci_gate_enabled": False, "weather_geoip_enabled": False, "weather_city_default": "Warszawa",
            "tor_enabled": False, "tor_proxy_host": "127.0.0.1", "tor_proxy_port": 9050,
            "use_electrum_fallback": True, "electrum_host": "127.0.0.1", "electrum_port": 50001, "electrum_ssl": False,
            "use_electrum_b_fallback": True, "electrum_b_host": "127.0.0.1", "electrum_b_port": 50002, "electrum_b_ssl": False,
            "custom_explorer_tx_template": "https://mempool.guide/tx/{txid}",
            "custom_explorer_addr_template": "https://mempool.guide/address/{address}",
            "custom_explorer_block_template": "https://mempool.guide/block/{block}",
            "custom_explorer_b_tx_template": "https://mempool.space/tx/{txid}",
            "custom_explorer_b_addr_template": "https://mempool.space/address/{address}",
            "custom_explorer_b_block_template": "https://mempool.space/block/{block}",
            "widget_shape": "rounded_rect", "widget_template": "3d_glass_plate", "widget_corner_radius": 12,
            "shadow_3d_enabled": True, "shadow_dynamic_mouse": True, "shadow_global_cursor_tracking": True, "shadow_ambient_orbit": True, "shadow_distance": 20, "shadow_blur_radius": 36, "shadow_dynamic_sensitivity": 1.0,

            "watermark_include_line1": True, "watermark_include_line2": True, "watermark_include_line3": True, "watermark_include_line4": True, "watermark_include_line5": True, "watermark_include_line6": True,
            "cube_watermark_face_enabled": True, "chain_watermark_overlay_enabled": True,

            "offline_utxo_txid": "", "offline_utxo_vout": 0,
            "kurant_sound_success": "sovereign_chime", "kurant_sound_error": "error_buzz",
            "kurant_repeat_count": 1, "kurant_message_type": "full_l3",
            "kurant_volume": 80,
            # Dźwięki per-łańcuch (Dual-Chain Audio: Blake2b & Core) z obsługą .wav i .mp3
            "kurant_chain_a_enabled": True,
            "kurant_chain_a_source_type": "preset",  # "preset" | "file"
            "kurant_chain_a_preset": "synth_cyberpunk_bass",
            "kurant_chain_a_file_path": "",
            "kurant_chain_a_volume": 80,
            "kurant_chain_b_enabled": True,
            "kurant_chain_b_source_type": "preset",  # "preset" | "file"
            "kurant_chain_b_preset": "sovereign_chime",
            "kurant_chain_b_file_path": "",
            "kurant_chain_b_volume": 80,
            "kurant_scheduler_enabled": False,
            "kurant_scheduler_mode": "co_godzine",
            "kurant_scheduler_preset": "big_ben",
            "kurant_scheduler_daily_time": "12:00",
            "kurant_scheduler_interval_minutes": 15,
            "kurant_scheduler_weekdays": "1,1,1,1,1,1,1",
            "kurant_scheduler_target_block": 0,
            "kurant_scheduler_block_interval": 0,
            # Kurant Subtractive Synthesizer Studio Defaults
            "kurant_synth_preset": "synth_sovereign_lead",
            "kurant_synth_vco1_wave": "sawtooth",
            "kurant_synth_vco1_octave": 0,
            "kurant_synth_vco1_detune": -4.0,
            "kurant_synth_vco1_vol": 80,
            "kurant_synth_vco2_wave": "square",
            "kurant_synth_vco2_octave": 0,
            "kurant_synth_vco2_detune": 4.0,
            "kurant_synth_vco2_vol": 70,
            "kurant_synth_vco_mix": 50,
            "kurant_synth_noise_level": 2,
            "kurant_synth_filter_type": "lowpass",
            "kurant_synth_filter_cutoff": 2800,
            "kurant_synth_filter_resonance": 2.2,
            "kurant_synth_filter_drive": 1.3,
            "kurant_synth_filter_env_amount": 65,
            "kurant_synth_vcf_attack": 15,
            "kurant_synth_vcf_decay": 350,
            "kurant_synth_vcf_sustain": 25,
            "kurant_synth_vcf_release": 400,
            "kurant_synth_vca_attack": 8,
            "kurant_synth_vca_decay": 400,
            "kurant_synth_vca_sustain": 50,
            "kurant_synth_vca_release": 600,
            "kurant_synth_lfo_shape": "sine",
            "kurant_synth_lfo_rate": 4.5,
            "kurant_synth_lfo_depth": 15,
            "kurant_synth_lfo_target": "cutoff",
            "kurant_synth_delay_time": 280,
            "kurant_synth_delay_feedback": 35,
            "kurant_synth_base_freq": 440.0,
            "kurant_synth_duration": 1.8,
            "cube_shader_blend": 0,
            "audio_rotation_enabled": False,
            "quiet_hours_enabled": True,
            "quiet_hours_start": "22:00",
            "quiet_hours_end": "07:00",
            "flower_style": "solid",
            "flower_gradient_type": "radial",
            "widget_scale_factor": 1.0,
            "desktop_wallpaper_mode": False,
            # ── Wygaszacz Ekranu (GPU Shader Screensaver) ──
            "screensaver_enabled": False,
            "screensaver_idle_minutes": 5,
            "screensaver_preset_mode": "cycle",
            "screensaver_specific_preset": "4. Matrix Code Cube",
            "screensaver_cycle_interval_sec": 30,
            "screensaver_show_hud": True,
            "screensaver_audio_reactive": True,
            # ── Glass Terminal + Mining Work Mode (PyBlock / PyBlockMiner) ──
            "pyblock_miner_command": "pyblockMiner",
            "glass_terminal_open": False,
            "glass_terminal_x": None,
            "glass_terminal_y": None,
            "glass_terminal_w": 740,
            "glass_terminal_h": 440,
            "screensaver_mining_work_mode": True,
            "screensaver_mining_autostart_miner": True,
            "screensaver_mining_autostart_pyblock": False,
            "screensaver_mining_pause_on_wake": False,
            "mining_work_mode_active": False,
            # ── Notary-First & Dual-Chain Intent Wallet ──
            "notary_first_mode": True,
            "hot_wallet_opt_in": False,
            "dual_wallet_default_intent": "notary",
            "dual_wallet_allow_soft_sign": False,
            "dual_wallet_protect_confirm_word": "CHRONIE",
            "3d_tilt_enabled": True,
            "water_ripples_enabled": True,
            "crt_scanlines_enabled": True,
            "glass_microcircuitry_enabled": True,
            "glass_tech_grid_enabled": True,
            "glass_data_waveform_enabled": True,
            "audio_reactive_enabled": False,
            "glass_neon_glow_enabled": True,
            "glass_glossy_reflection_enabled": True,
            "glass_atmosphere_mist_enabled": True,
            "glass_neon_theme": "veritas",
            "transparent_bg_enabled": True,
            "use_background_plate": False,
            "plate_background_color": "#111827",
            "hud_show_extra_modules": True,
            "hud_show_dual_chain": True,
            "hud_show_blockheight": False,
            "hud_chain_a_label": CHAIN_A_NAME,
            "hud_chain_b_label": CHAIN_B_NAME,
            "chain_a_color": "theme",
            "chain_a_color_custom": "#a855f7",
            "chain_b_color": "theme",
            "chain_b_color_custom": "#f5a623",
            "hud_show_glyph": True,
            "hud_show_seal": True,
            "hud_show_swatch": True,
            "hud_show_watermark": True,
            "hud_show_leds": True,
            "hud_show_ecm": True,
            "hud_show_clk_in": True,
            "hud_show_l3_data": True,
            "hud_show_secure_ots": True,
            "hud_show_pyblock_price": True,
            "hud_show_price_core": True,
            "hud_show_price_blake2b": False,
            "line_1_scroll": False,
            "line_2_scroll": False,
            "line_3_scroll": False,
            "line_4_scroll": False,
            "line_5_scroll": False,
            "line_6_scroll": False,
            "hud_show_pyblock_fees": False,
            "hud_show_market_layer": False,
            "hud_show_pyblock_halving": True,
            "hud_show_pyblock_mempool": True,
            "hud_show_weather": True,
            "hud_show_mesh_telemetry": True,
            "mesh_auto_gossip_on_stamp": True,
            "mesh_peer_score_threshold": 0.5,
            "hud_watermark_color": "neon_cyan",
            "hud_watermark_custom_color": "#00d4ff",
            "hud_watermark_opacity": 85,
            "hud_watermark_shadow_enabled": True,
            "hud_watermark_shadow_style": "drop_shadow",
            "hud_watermark_shadow_color": "black",
            "hud_watermark_shadow_custom_color": "#000000",
            "hud_watermark_shadow_opacity": 80,
            "hud_watermark_shadow_offset_x": 1.0,
            "hud_watermark_shadow_offset_y": 1.0,
            "hud_watermark_shadow_blur": 2.0,
            # ── Watermark HUD: czcionka + odstępy (sesja /8888) ──
            "wm_hud_font_size": 5.3,
            "wm_hud_line_step": 10.5,
            "wm_hud_letter_spacing": 0.0,
            "wm_hud_auto_fit": True,
            "wm_hud_line_padding": 8,
            "spectrum_visual_mode": "bars",
            "spectrum_sensitivity": 1.0,
            "spectrum_bar_height": 25,
            # Multi-source audio bus / crossfader
            "audio_mix_mode": "sum",
            "audio_master_gain": 1.0,
            "audio_src_loopback_enabled": True,
            "audio_src_loopback_gain": 1.0,
            "audio_src_mic_enabled": False,
            "audio_src_mic_gain": 0.0,
            "audio_src_synthetic_enabled": False,
            "audio_src_synthetic_gain": 0.35,
            "audio_src_external_enabled": True,
            "audio_src_external_gain": 1.0,
            "audio_src_app_internal_enabled": True,
            "audio_src_app_internal_gain": 0.55,
            "hud_mod_blockheight_enabled": False, "hud_mod_blockheight_line": 1, "hud_mod_blockheight_pos": 1, "hud_mod_blockheight_align": "left",
            "hud_mod_seal_enabled": False, "hud_mod_seal_line": 3, "hud_mod_seal_pos": 1, "hud_mod_seal_align": "left",
            "hud_mod_price_enabled": False, "hud_mod_price_line": 1, "hud_mod_price_pos": 2, "hud_mod_price_align": "left",
            "hud_mod_fees_enabled": False, "hud_mod_fees_line": 1, "hud_mod_fees_pos": 3, "hud_mod_fees_align": "left",
            "hud_mod_halving_enabled": False, "hud_mod_halving_line": 2, "hud_mod_halving_pos": 1, "hud_mod_halving_align": "left",
            "hud_mod_mempool_enabled": False, "hud_mod_mempool_line": 2, "hud_mod_mempool_pos": 2, "hud_mod_mempool_align": "left",
            "hud_mod_weather_enabled": False, "hud_mod_weather_line": 3, "hud_mod_weather_pos": 1, "hud_mod_weather_align": "left",
            "hud_3d_plate_intensity": 100,
            "module_warp_active": True,
            "module_optics_active": True,
            "module_fx_active": True,
            "cube_shader_face_front": True,
            "cube_shader_face_back": True,
            "cube_shader_face_top": True,
            "cube_shader_face_bottom": True,
            "cube_shader_face_left": True,
            "cube_shader_face_right": True,
            "cube_inner_is_lab_cube": True,
            "cube_inner_scale": 26.0,
            "cube_inner_shader_blend": 100,
            "preset_rotation_mode": "sequential",
            "preset_rotation_interval": 12.0,
            "preset_transition_type": "cycle_all",
            "preset_transition_duration": 1.5,
            "preset_rotation_chain": [],
            # ── Rotacja: losuj knoby + krosownicę przy każdej zmianie presetu (sesja /8888)
            "rotation_randomize_knobs": False,
            "mesh_enabled": False,
            "mesh_port": 18333,
            "mesh_listen_lan": False,
            "mesh_node_id": "",
            "glass_plate_visual_mode": "classic",
            "glass_plate_shader_bg_enabled": False,
            "glass_plate_dual_companion": False,
            "glass_plate_shader_opacity": 40,
            "glass_plate_lower_height_pct": 100,
            "gfx_resolution_scale": 1.0,
            "raytracing_mode": "auto",
            "palette_custom_active": False,
            "palette_color_a": "#00ffd4",
            "palette_color_b": "#ff007f",
            "palette_color_c": "#39ff14",
            "milkdrop_zoom": 0.0,
            "milkdrop_spin": 0.0,
            "milkdrop_wave": 0.0,
            "milkdrop_flow": 0.0,
            "palette_cycle_speed": 1.0,
            # ── Default LFO routing (sesja /8888 D2): LFO1→morph, LFO2→hue ──
            # bez tego knoby LFO1/LFO2 są martwe (źródła bez konsumenta)
            "shader_cube_matrix_patches": [
                ["LFO 1 (Sinus)", "morph", 0.25],
                ["LFO 2 (Piła/Sawtooth)", "hue", 0.15],
            ],
            "kalejdoskop_active": False,
            "kalejdoskop_sides": 6,
            "kalejdoskop_mirrors": True,
            "kalejdoskop_prisms": 1.0,
            "kalejdoskop_speed": 0.3,
            "kalejdoskop_transition_dur": 1.2
        }

    # Z1: prefiksy rozpoznawane jako zaszyfrowane/zabezpieczone wartości na dysku.
    ENCRYPTED_PREFIXES = ("enc:", "encv2:", "keyring:")

    @staticmethod
    def _profile_privkey_keyring_name(profile_name: Any, index: int = 0) -> str:
        """Zwraca unikalny klucz OS Keyring dla klucza prywatnego konkretnego profilu."""
        raw = str(profile_name or "").strip()
        if not raw:
            raw = f"profile_{index}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
        return f"glyph_private_key:{digest}"

    def _remember_profile_keyring_key(self, key_name: str) -> None:
        if not key_name:
            return
        known = getattr(self, "_keyring_profile_keys", None)
        if known is None:
            known = set()
            self._keyring_profile_keys = known
        known.add(str(key_name))

    def _collect_profile_keyring_keys(self) -> List[str]:
        """Zbiera wszystkie znane klucze OS Keyring profili (z RAM i pliku config na dysku)."""
        keys = set(getattr(self, "_keyring_profile_keys", None) or ())

        def _scan_profiles(profiles_obj: Any) -> None:
            if not isinstance(profiles_obj, list):
                return
            seen = set()
            for idx, p in enumerate(profiles_obj):
                if not isinstance(p, dict):
                    continue
                kname = self._profile_privkey_keyring_name(p.get("name"), idx)
                if kname in seen:
                    kname = self._profile_privkey_keyring_name(f"{p.get('name', '')}#{idx}", idx)
                seen.add(kname)
                keys.add(kname)
                priv = p.get("glyph_private_key")
                if isinstance(priv, str) and priv.startswith("keyring:"):
                    ref_name = priv[len("keyring:"):]
                    if ref_name:
                        keys.add(ref_name)

        cfg = getattr(self, "config", None)
        if isinstance(cfg, dict):
            _scan_profiles(cfg.get("glyph_profiles"))

        cfg_path = getattr(self, "config_path", None)
        if cfg_path and os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    disk_cfg = json.load(f)
                if isinstance(disk_cfg, dict):
                    _scan_profiles(disk_cfg.get("glyph_profiles"))
            except Exception:
                pass

        return sorted(keys)

    def _get_legacy_system_key(self) -> bytes:
        """Stara metoda derywacji klucza (v21.4.0 i wcześniejsze).
        Sól jest zahardkodowana w publicznym repo — to TYLKO obfuskacja, nie kryptografia.
        Zachowana wyłącznie do deszyfrowania starych configów przy migracji.
        Nowe zapisy NIE używają tego klucza — brak .keyfile/Fernet = fail-closed."""
        import getpass
        import socket
        import hashlib
        raw = f"{getpass.getuser()}:{socket.gethostname()}:VeritasSaltKey2026"
        return hashlib.sha256(raw.encode('utf-8')).digest()

    def _get_fernet_key(self) -> bytes:
        """Pobiera lub generuje losowy klucz Fernet, chroniony plikiem o uprawnieniach 0600.
        Zapis jest TOCTOU-safe: O_CREAT|O_EXCL gwarantuje, że uprawnienia są ustawione
        atomowo w momencie tworzenia pliku, bez okna czasowego z domyślnymi prawami."""
        base_path = os.getenv('APPDATA') if _is_windows() else os.path.expanduser("~")
        if not base_path:
            # FIX (audyt 2026-06): os.getenv('APPDATA') może wrócić None (np. zablokowane
            # środowisko korporacyjne / usługa systemowa bez profilu) — bez tego fallbacku
            # os.path.join(None, ...) rzuca TypeError i crashuje generowanie klucza, zanim
            # cokolwiek to złapie. _get_config_path() już miał ten fallback; tu go nie było.
            base_path = os.path.expanduser("~")
        key_dir = os.path.join(base_path, ".TimechainWidget")
        os.makedirs(key_dir, exist_ok=True)
        key_file = os.path.join(key_dir, ".keyfile")

        if os.path.exists(key_file):
            try:
                with open(key_file, 'rb') as f:
                    return f.read().strip()
            except OSError as e:
                logging.error(f"Nie można odczytać .keyfile: {e}")

        if not _OPTIONAL_DEPENDENCIES['cryptography']:
            logging.critical("Brak 'cryptography' — generowanie klucza Fernet niemożliwe. Odmowa (fail-closed), bez derywacji user:host.")
            self.security_fallback_used = True
            raise RuntimeError("Brak biblioteki cryptography — nie utworzono nowego sekretu konfiguracji.")

        new_key = Fernet.generate_key()
        try:
            # O_EXCL: jeśli plik powstał w międzyczasie (wyścig z innym procesem/wątkiem),
            # rzuci FileExistsError — wtedy odczytujemy istniejący plik, nie nadpisujemy go.
            fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as f:
                f.write(new_key)
            
            # Windows ACL protection
            if _is_windows():
                try:
                    import subprocess
                    # Remove inheritance
                    subprocess.run(["icacls", key_file, "/inheritance:r"], capture_output=True)
                    
                    # Grant Full access to the current user only
                    username = None
                    try:
                        username = os.getlogin()
                    except Exception:
                        pass
                    if not username:
                        username = os.getenv('USERNAME')
                        
                    if username:
                        subprocess.run(["icacls", key_file, "/grant:r", f"{username}:(F)"], capture_output=True)
                except Exception as acl_err:
                    logging.warning(f"Nie można ustawić Windows ACL na .keyfile: {acl_err}")
            return new_key
        except FileExistsError:
            try:
                with open(key_file, 'rb') as f:
                    return f.read().strip()
            except OSError as e:
                logging.critical(f"Wyścig przy tworzeniu .keyfile i błąd odczytu: {e}. Odmowa (fail-closed), bez derywacji user:host.")
                self.security_fallback_used = True
                raise RuntimeError("Nie można odczytać .keyfile — nowy sekret nie zostanie zapisany.") from e
        except OSError as e:
            logging.critical(f"Błąd atomowego zapisu .keyfile: {e}. Odmowa (fail-closed), bez derywacji user:host.")
            self.security_fallback_used = True
            raise RuntimeError("Nie można utworzyć .keyfile — nowy sekret nie zostanie zapisany.") from e

    def _encrypt_value(self, key_name: str, data: str) -> str:
        """Szyfruje wartość pola `key_name`. Identyfikator w Keyringu jest parametryzowany
        nazwą pola, żeby różne sekrety (RPC pass, glyph_seed...) nie nadpisywały się wzajemnie."""
        if _OPTIONAL_DEPENDENCIES['keyring']:
            try:
                keyring.set_password("TimechainWidget", key_name, data)
                return f"keyring:{key_name}"
            except Exception as e:
                logging.warning(f"Zapis do Keyring nie powiódł się dla '{key_name}': {e}. Fallback na Fernet.")

        if _OPTIONAL_DEPENDENCIES['cryptography']:
            try:
                f = Fernet(self._get_fernet_key())
                return "encv2:" + f.encrypt(data.encode('utf-8')).decode('ascii')
            except Exception as e:
                logging.error(f"Szyfrowanie Fernet dla '{key_name}' nie powiodło się: {e}")

        logging.critical(
            f"BEZPIECZEŃSTWO: Brak bezpiecznych modułów szyfrujących (keyring i cryptography). "
            f"Zapis wrażliwego pola '{key_name}' na dysku został zablokowany."
        )
        return ""

    def _decrypt_value(self, enc_str: str) -> Optional[str]:
        """Deszyfruje wartość, rozpoznając prefiks (keyring: / encv2: / enc:).
        FIX: w razie porażki zwraca teraz None (nie pusty string "") — poprzednio
        "" był nie do odróżnienia od "użytkownik faktycznie ma pusty sekret", więc
        _load() bezwarunkowo wstawiał "" do loaded_config i przy najbliższym save()
        (który mógł zostać wymuszony z zupełnie INNEGO, niepowiązanego powodu, np.
        brakującego nowego klucza configu po aktualizacji) TRWALE nadpisywał
        prawdziwy, zaszyfrowany sekret na dysku pustym stringiem — nieodwracalna
        utrata klucza/hasła przy zwykłej, przejściowej awarii usługi Keyring
        (np. DBus/SecretService niedostępne przy starcie systemu)."""
        import base64
        if enc_str.startswith("keyring:"):
            key_name = enc_str[len("keyring:"):]
            if _OPTIONAL_DEPENDENCIES['keyring']:
                try:
                    val = keyring.get_password("TimechainWidget", key_name)
                    if val is not None:
                        return val
                except Exception as e:
                    logging.error(f"Odczyt z Keyring nie powiódł się dla '{key_name}': {e}")
            return None

        if enc_str.startswith("encv2:"):
            if _OPTIONAL_DEPENDENCIES['cryptography']:
                blob = enc_str[len("encv2:"):].encode('ascii')
                try:
                    f = Fernet(self._get_fernet_key())
                    return f.decrypt(blob).decode('utf-8')
                except Exception as e:
                    logging.warning(f"Deszyfrowanie Fernet (encv2) kluczem .keyfile nie powiodło się: {e}")
                try:
                    import base64 as _b64
                    legacy_raw = self._get_legacy_system_key()
                    f_legacy = Fernet(_b64.urlsafe_b64encode(legacy_raw))
                    return f_legacy.decrypt(blob).decode('utf-8')
                except Exception as e:
                    logging.critical(f"Deszyfrowanie Fernet (encv2) nie powiodło się (w tym klucz legacy): {e}")
            return None

        if enc_str.startswith("enc:"):
            try:
                key = self._get_legacy_system_key()
                cipher = base64.b64decode(enc_str[len("enc:"):].encode('utf-8'))
                plain = bytearray(b ^ key[i % len(key)] for i, b in enumerate(cipher))
                return plain.decode('utf-8')
            except Exception as e:
                logging.error(f"Deszyfrowanie starego formatu XOR (enc:) nie powiodło się: {e}")
                return None

        return enc_str

    def _load(self) -> Dict[str, Any]:
        defaults = self.get_default_config()
        if not os.path.exists(self.config_path):
            self.save(defaults)
            return defaults
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
            updated = False

            # Migracja starych ustawień do profilu Domyślny (przed wypełnieniem domyślnych wartości!)
            if "glyph_profiles" not in loaded_config or not loaded_config["glyph_profiles"]:
                old_type = loaded_config.get("glyph_type", "text")
                old_seed = loaded_config.get("glyph_seed", "adepthus-was-here")
                old_priv = loaded_config.get("glyph_private_key", "")
                old_pub = loaded_config.get("glyph_public_key", "")
                loaded_config["glyph_profiles"] = [
                    {
                        "name": "Domyślny",
                        "glyph_type": old_type,
                        "glyph_seed": old_seed,
                        "glyph_private_key": old_priv,
                        "glyph_public_key": old_pub
                    }
                ]
                loaded_config["active_glyph_profile"] = "Domyślny"
                updated = True

            market_layer_was_absent = "hud_show_market_layer" not in loaded_config
            for key, value in defaults.items():
                if key not in loaded_config:
                    loaded_config[key] = value
                    updated = True
            if market_layer_was_absent:
                loaded_config["hud_show_market_layer"] = False
                loaded_config["hud_show_pyblock_price"] = True
                loaded_config["hud_show_price_core"] = True
                loaded_config["hud_show_price_blake2b"] = False
                loaded_config["hud_show_pyblock_fees"] = False
                updated = True

            # Drop retired "classic" template and any unknown key → glass HUD
            tpl = loaded_config.get("widget_template")
            if tpl not in WIDGET_TEMPLATES:
                loaded_config["widget_template"] = "3d_glass_plate"
                updated = True

            # Migracja starego eksploratora Bitcoin Purity na mempool.guide
            for k in ["chain_a_mempool_url", "custom_explorer_tx_template", "custom_explorer_addr_template", "custom_explorer_block_template"]:
                v = loaded_config.get(k)
                if isinstance(v, str) and "bitcoinpurity.org" in v:
                    loaded_config[k] = v.replace("https://mempool.bitcoinpurity.org", "https://mempool.guide").replace("http://mempool.bitcoinpurity.org", "https://mempool.guide")
                    if "/tx/" in loaded_config[k] and "/pl/" not in loaded_config[k]:
                        loaded_config[k] = loaded_config[k].replace("/tx/", "/tx/{txid}").replace("{txid}{txid}", "{txid}")
                    if "/address/" in loaded_config[k] and "/pl/" not in loaded_config[k]:
                        loaded_config[k] = loaded_config[k].replace("/address/", "/address/{address}").replace("{address}{address}", "{address}")
                    if "/block/" in loaded_config[k] and "/pl/" not in loaded_config[k]:
                        loaded_config[k] = loaded_config[k].replace("/block/", "/block/{block}").replace("{block}{block}", "{block}")
                    updated = True

            # Ticker: L1-A = XBT (Blake2b / Knots), L1-B = BTC (SHA-256d / Core).
            _old_a = (
                "L1-A", "L1-A (BIP-110 Purity)", "Purity", "BIP-110",
                "BITCOIN", "Bitcoin", "BITCOIN (Blake2b)", "BITCOIN (B2B)",
                "BITCOIN (B2B — Blake2b)", "Bitcoin Blake2b",
                "XTB", "XTB (Blake2b)",
            )
            _old_b = (
                "L1-B", "L1-B (Core Standard)", "Core", "CORE",
                "CORE (SHA-256d)", "Bitcoin Core",
            )
            if loaded_config.get("chain_a_name") in _old_a:
                loaded_config["chain_a_name"] = CHAIN_A_NAME
                updated = True
            if loaded_config.get("chain_b_name") in _old_b:
                loaded_config["chain_b_name"] = CHAIN_B_NAME
                updated = True
            if loaded_config.get("hud_chain_a_label") in _old_a:
                loaded_config["hud_chain_a_label"] = CHAIN_A_NAME
                updated = True
            if loaded_config.get("hud_chain_b_label") in _old_b:
                loaded_config["hud_chain_b_label"] = CHAIN_B_NAME
                updated = True
            try:
                from pyblock_quote import truthful_prompt_template
                for _i in range(1, 7):
                    _k = f"prompt_line_{_i}"
                    _pl = loaded_config.get(_k)
                    if isinstance(_pl, str):
                        _new = truthful_prompt_template(_pl)
                        if _new != _pl:
                            loaded_config[_k] = _new
                            updated = True
            except Exception:
                logging.debug("[Config] migracja etykiet stempla pominięta", exc_info=True)
            _pl5 = loaded_config.get("prompt_line_5")
            if isinstance(_pl5, str) and "CORE (SHA-256d)" in _pl5:
                loaded_config["prompt_line_5"] = _pl5.replace("CORE (SHA-256d)", TICKER_L1B)
                updated = True
            
            # Decrypt sensitive fields (Z1: rozpoznaje enc: / encv2: / keyring:)
            sensitive_keys = ["custom_node_pass", "custom_node_b_pass", "bitcoin_core_rpc_pass", "glyph_seed", "glyph_private_key"]
            for key in sensitive_keys:
                val = loaded_config.get(key)
                if isinstance(val, str) and val.startswith(self.ENCRYPTED_PREFIXES):
                    decrypted = self._decrypt_value(val)
                    if decrypted is None:
                        # FIX: deszyfrowanie nie powiodło się (np. przejściowa awaria
                        # Keyringa) — zostawiamy oryginalną, zaszyfrowaną wartość
                        # nietkniętą zamiast wstawiać "" do loaded_config. Jeśli save()
                        # i tak wykona się niżej (z innego powodu), zapisze z powrotem
                        # ten sam, wciąż-zaszyfrowany string, a nie pustkę.
                        logging.warning(f"Klucz '{key}' pozostaje zaszyfrowany w tej sesji — deszyfrowanie nie powiodło się, oryginał zachowany.")
                        continue
                    if val.startswith("enc:"):
                        # Stary, słaby format — wymuszamy natychmiastowy zapis nowym standardem,
                        # nie czekamy do następnego ręcznego "Apply" w Ustawieniach.
                        updated = True
                    loaded_config[key] = decrypted
                    
            # Decrypt profile private keys (wsteczna kompatybilność z legacy keyring:glyph_private_key)
            profiles = loaded_config.get("glyph_profiles", [])
            for idx, p in enumerate(profiles):
                if not isinstance(p, dict):
                    continue
                self._remember_profile_keyring_key(self._profile_privkey_keyring_name(p.get("name"), idx))
                priv = p.get("glyph_private_key")
                if isinstance(priv, str) and priv.startswith(self.ENCRYPTED_PREFIXES):
                    if priv.startswith("keyring:"):
                        self._remember_profile_keyring_key(priv[len("keyring:"):])
                    decrypted_priv = self._decrypt_value(priv)
                    if decrypted_priv is None:
                        logging.warning(f"Klucz prywatny profilu '{p.get('name', '?')}' pozostaje zaszyfrowany w tej sesji — oryginał zachowany.")
                        continue
                    if priv.startswith("enc:") or priv == "keyring:glyph_private_key":
                        updated = True
                    p["glyph_private_key"] = decrypted_priv
                    
            # Synchronizacja języka z silnikiem i18n
            try:
                from i18n_engine import set_language
                cfg_lang = loaded_config.get("language", "pl")
                set_language(cfg_lang)
            except Exception as e_i18n:
                logging.debug(f"[Config] Błąd synchronizacji języka i18n: {e_i18n}")

            if updated:
                self.save(loaded_config)
            return loaded_config
        except (json.JSONDecodeError, TypeError, IOError) as e:
            logging.error(f"Błąd odczytu konfiguracji: {e}. Przywracanie domyślnych.")
            try:
                if os.path.exists(self.config_path):
                    import shutil
                    shutil.copy2(self.config_path, self.config_path + ".bak")
                    logging.info(f"Utworzono kopię zapasową uszkodzonego pliku konfiguracji w {self.config_path}.bak")
            except Exception as backup_err:
                logging.error(f"Nie udało się utworzyć kopii zapasowej uszkodzonej konfiguracji: {backup_err}")
            self.save(defaults)
            return defaults


    def _migrate_nonkyc_opt_in(self) -> bool:
        """MIGRATE_NONKYC_OPT_IN_2026_10_06: last XBT z api.nonkyc.io ujawnia IP giełdzie.

        Pobieranie jest wyłącznie świadomym opt-in. Krótko obowiązujące domyślne True
        było dopisywane do zapisanego configu bez decyzji użytkownika (merge domyślnych
        przy _load), więc samo fetch_xtb_price=True nic nie znaczy. Honorujemy je tylko
        ze znacznikiem fetch_xtb_price_opt_in=True, który ustawia wyłącznie zapis okna
        Ustawień z zaznaczonym checkboxem. Brak znacznika → OFF. Zwraca True, gdy zmieniono.
        """
        try:
            if self.config.get("fetch_xtb_price") and self.config.get("fetch_xtb_price_opt_in") is not True:
                self.config["fetch_xtb_price"] = False
                self.config["fetch_xtb_price_opt_in"] = False
                return True
        except Exception:
            pass
        return False

    def nonkyc_fetch_enabled(self) -> bool:
        """Zapytanie do NonKYC tylko przy świadomym opt-in (patrz _migrate_nonkyc_opt_in)."""
        return bool(self.get("fetch_xtb_price", False)) and self.get("fetch_xtb_price_opt_in", False) is True

    def _migrate_public_mempool_telemetry_default(self) -> None:
        """MIGRATE_PUBLIC_MEMPOOL_TELEMETRY_2026_09_20: False default from security patch starved tip without own node."""
        try:
            if self.config.get("allow_public_mempool_telemetry") is False:
                # Only auto-flip when user is not on own-node hard path.
                if not bool(self.config.get("use_custom_node", False)):
                    self.config["allow_public_mempool_telemetry"] = True
                    self.config["_migrated_allow_public_mempool_telemetry"] = True
        except Exception:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        with self._config_lock:
            return self.config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        with self._config_lock:
            self.config[key] = value

    def save(self, config_data: Optional[Dict[str, Any]] = None, *, write_keyring: bool = True) -> None:
        with self._config_lock:
            data_to_save = config_data if config_data is not None else self.config
            disk_data = data_to_save.copy()
            # Głęboka kopia profili do zapisu na dysku, aby nie zaszyfrować kluczy w pamięci RAM
            if "glyph_profiles" in disk_data:
                import copy
                disk_data["glyph_profiles"] = copy.deepcopy(disk_data["glyph_profiles"])
                if write_keyring:
                    seen_profile_keys = set()
                    for idx, p in enumerate(disk_data["glyph_profiles"]):
                        if not isinstance(p, dict):
                            continue
                        priv = p.get("glyph_private_key")
                        if priv and isinstance(priv, str) and not priv.startswith(self.ENCRYPTED_PREFIXES):
                            kname = self._profile_privkey_keyring_name(p.get("name"), idx)
                            if kname in seen_profile_keys:
                                kname = self._profile_privkey_keyring_name(f"{p.get('name', '')}#{idx}", idx)
                            seen_profile_keys.add(kname)
                            self._remember_profile_keyring_key(kname)
                            p["glyph_private_key"] = self._encrypt_value(kname, priv)
                        elif isinstance(priv, str) and priv.startswith("keyring:"):
                            self._remember_profile_keyring_key(priv[len("keyring:"):])

            if write_keyring:
                sensitive_keys = ["custom_node_pass", "custom_node_b_pass", "bitcoin_core_rpc_pass", "glyph_seed", "glyph_private_key"]
                for key in sensitive_keys:
                    val = disk_data.get(key)
                    if val and isinstance(val, str) and not val.startswith(self.ENCRYPTED_PREFIXES):
                        disk_data[key] = self._encrypt_value(key, val)

            # Automatyczna kopia zapasowa przy zmianach wersji (max 3 kopie rotacyjne)
            if os.path.exists(self.config_path):
                try:
                    with open(self.config_path, 'r', encoding='utf-8') as f_old:
                        old_data = json.load(f_old)
                    old_ver = old_data.get("version", "")
                    new_ver = disk_data.get("version", APP_VERSION)
                    if old_ver and old_ver != new_ver:
                        backup_path = self.config_path + f".backup_{old_ver}"
                        import shutil
                        shutil.copy2(self.config_path, backup_path)
                        logging.info(f"Kopia zapasowa konfiguracji v{old_ver} → {backup_path}")
                        # Rotacja: zachowaj max 3 backupy
                        import glob
                        backups = sorted(glob.glob(self.config_path + ".backup_*"))
                        while len(backups) > 3:
                            os.remove(backups.pop(0))
                except Exception as bk_err:
                    logging.warning(f"Nie udało się utworzyć kopii zapasowej konfiguracji: {bk_err}")

            # Atomowy zapis: plik tymczasowy → os.replace() (odporny na crash/power loss)
            # Na Windows NTFS dodano pętlę ponawiania przy chwilowych blokadach (antywirus/indeksator)
            tmp_path = self.config_path + ".tmp"
            try:
                with open(tmp_path, 'w', encoding='utf-8') as f:
                    json.dump(disk_data, f, indent=4, ensure_ascii=False)
                
                replaced = False
                last_err = None
                for attempt in range(5):
                    try:
                        os.replace(tmp_path, self.config_path)
                        replaced = True
                        break
                    except (PermissionError, OSError) as pe:
                        last_err = pe
                        time.sleep(0.02 * (attempt + 1))
                if not replaced and last_err:
                    raise last_err
            except (IOError, OSError) as e:
                logging.error(f"Nie udało się zapisać konfiguracji: {e}")
                # Cleanup orphaned tmp file
                try:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                except OSError:
                    pass

    # =========================================================================
    # SEKCYJA A: UX SAFETY NET & GEOMETRY RECOVERY
    # =========================================================================

    @staticmethod
    def clamp_geometry_to_screens(x: int, y: int, width: int = 450, height: int = 450,
                                  default_x: int = 100, default_y: int = 100) -> tuple:
        """
        Weryfikuje czy zadane współrzędne (x, y) mieszczą się w obrębie przynajmniej jednego
        podłączonego monitora (obsługa odpięcia zewnętrznego monitora / zmiany rozdzielczości).
        Jeśli okno wyleciało poza pulpit, przywraca bezpieczną pozycję (default_x, default_y)
        lub centruje na monitorze głównym.
        """
        try:
            from PyQt5.QtWidgets import QApplication
            app = QApplication.instance()
            if app is not None:
                screens = app.screens()
                for screen in screens:
                    geo = screen.availableGeometry()
                    # Sprawdź czy przynajmniej 50x50 pikseli okna jest widoczne na monitorze
                    if geo.intersects(geo.__class__(x, y, max(50, width), max(50, height))):
                        # Dociągnij do granic ekranu, aby okno nie było schowane poza krawędź
                        clamped_x = max(geo.left(), min(x, geo.right() - min(width, geo.width())))
                        clamped_y = max(geo.top(), min(y, geo.bottom() - min(height, geo.height())))
                        return int(clamped_x), int(clamped_y)

                # Jeśli żaden monitor nie zawiera współrzędnych (np. okno na odpiętym ekranie)
                if screens:
                    primary_geo = screens[0].availableGeometry()
                    center_x = primary_geo.left() + (primary_geo.width() - width) // 2
                    center_y = primary_geo.top() + (primary_geo.height() - height) // 2
                    return int(max(primary_geo.left(), center_x)), int(max(primary_geo.top(), center_y))
        except Exception as e:
            logging.debug(f"[UX Safety Net] clamp_geometry_to_screens fallback: {e}")

        # Fallback czysto liczbowy
        if x < -500 or x > 10000 or y < -500 or y > 10000:
            return default_x, default_y
        return max(0, x), max(0, y)

    def reset_layout_geometry_to_defaults(self) -> bool:
        """
        Przywraca domyślne pozycje, geometrie okien i stan dokowania (Factory Layout Reset).
        Bezpieczne: NIE modyfikuje kluczy tożsamości, profili BIP-39, bazy pieczęci ani haseł.
        """
        try:
            self.set("last_position", "+100+100")
            self.set("window_width", 450)
            self.set("window_height", 450)
            self.set("widget_scale_factor", 1.0)
            self.set("lock_position", False)
            self.set("always_on_top", True)
            self.set("hud_floating_state", False)
            self.set("shader_lab_geometry", "")
            self.save()
            logging.info("[UX Safety Net] Przywrócono fabryczny układ geometrii i pozycji okien.")
            return True
        except Exception as e:
            logging.error(f"[UX Safety Net] Błąd podczas resetu layoutu: {e}")
            return False

    def is_first_run(self) -> bool:
        """Zwraca True, jeśli jest to pierwsze uruchomienie aplikacji przez użytkownika."""
        return not bool(self.get("first_run_completed", False))

    def set_first_run_completed(self, mode: str = "full") -> None:
        """Oznacza zakończenie onboardingu pierwszego uruchomienia i ustawia wybrany profil."""
        self.set("first_run_completed", True)
        if mode in ("legal", "notary"):
            self.set("app_mode", "legal")
            self.set("widget_template", "glass_shadow")  # Transparentny / Animowany (Glass) jako standard notarialny
        elif mode == "widget":
            self.set("app_mode", "widget")
            self.set("widget_template", "minimalist")
        elif mode == "full":
            self.set("app_mode", "full")
            self.set("widget_template", "3d_glass_plate")
        self.save()

    def get_app_mode(self) -> str:
        """Zwraca aktywny tryb pracy: 'full' (pełne laboratorium GFX) lub 'legal' (tylko dokumenty / notariusz)."""
        return str(self.get("app_mode", "full"))

    def set_app_mode(self, mode: str) -> None:
        """Ustawia tryb pracy aplikacji ('full', 'legal', 'widget')."""
        if mode in ("legal", "notary"):
            self.set("app_mode", "legal")
            self.set("widget_template", "glass_shadow")  # Transparentny / Animowany (Glass) jako standard
            self.save()
        elif mode in ("full", "widget"):
            self.set("app_mode", mode)
            self.save()

    # =========================================================================
    # SEKCYJA B: DURESS PASSPHRASE & PANIC WIPE (B.5)
    # =========================================================================

    def setup_duress_passphrase(self, duress_passphrase: str, action: str = "decoy") -> bool:
        """
        Konfiguruje hasło pod przymusem (Duress PIN / Passphrase).
        action: 'decoy' (atrapowa tożsamość) lub 'panic_wipe' (natychmiastowe zniszczenie kluczy).
        """
        if not duress_passphrase:
            self.set("duress_enabled", False)
            self.set("duress_salt", "")
            self.set("duress_hash", "")
            self.set("duress_action", "decoy")
            self.save()
            return True

        from duress_lock import hash_secret
        self.set("duress_enabled", True)
        self.set("duress_salt", "")
        self.set("duress_hash", hash_secret(duress_passphrase))
        self.set("duress_action", action if action in ("decoy", "panic_wipe") else "decoy")
        self.save()
        return True

    def is_duress_passphrase(self, passphrase: str) -> bool:
        """Stałoczasowe sprawdzenie, czy podane hasło jest hasłem pod przymusem."""
        if not self.get("duress_enabled", False) or not passphrase:
            return False
        from duress_lock import verify_secret
        return verify_secret(passphrase, str(self.get("duress_hash", "") or ""),
                             str(self.get("duress_salt", "") or ""))

    _DURESS_SECRET_KEYS = (
        "glyph_private_key", "glyph_public_key",
        "custom_node_user", "custom_node_pass",
        "custom_node_b_user", "custom_node_b_pass",
        "bitcoin_core_rpc_user", "bitcoin_core_rpc_pass",
        "offline_utxo_txid",
    )
    _DURESS_SECRET_SUFFIXES = ("_pass", "_password", "_private_key", "_secret", "_mnemonic", "_xprv", "_nsec")
    DURESS_DECOY_SEED = "veritas-timechain-guest"

    def _scrub_secrets_in_memory(self) -> None:
        """Usuwa z RAM wszystkie sekrety i profile tożsamości, zostawia wyłącznie profil 'Gość'."""
        guest = {
            "name": "Gość", "glyph_type": "text", "glyph_seed": self.DURESS_DECOY_SEED,
            "glyph_private_key": "", "glyph_public_key": "",
        }
        with self._config_lock:
            for key in list(self.config.keys()):
                if key in self._DURESS_SECRET_KEYS or key.endswith(self._DURESS_SECRET_SUFFIXES):
                    self.config[key] = ""
            self.config["offline_utxo_vout"] = 0
            self.config["glyph_type"] = "text"
            self.config["glyph_seed"] = self.DURESS_DECOY_SEED
            self.config["glyph_profiles"] = [guest]
            self.config["active_glyph_profile"] = "Gość"

    def _delete_keyring_secrets(self=None, extra_keys: Optional[List[str]] = None) -> None:
        if not _OPTIONAL_DEPENDENCIES.get('keyring'):
            return
        key_names = [
            "custom_node_pass",
            "custom_node_b_pass",
            "bitcoin_core_rpc_pass",
            "glyph_seed",
            "glyph_private_key",
        ]
        if self is not None and hasattr(self, "_collect_profile_keyring_keys"):
            key_names.extend(self._collect_profile_keyring_keys())
        if extra_keys:
            key_names.extend(extra_keys)
        for key_name in dict.fromkeys(k for k in key_names if k):
            try:
                keyring.delete_password("TimechainWidget", key_name)
            except Exception:
                pass

    @staticmethod
    def _secure_delete_file(path: str) -> bool:
        """Nadpisuje plik w miejscu losowymi bajtami (fsync), potem usuwa."""
        try:
            size = os.path.getsize(path)
            if size:
                with open(path, "r+b") as f:
                    f.write(os.urandom(size))
                    f.flush()
                    os.fsync(f.fileno())
            os.remove(path)
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False

    def _duress_data_dirs(self) -> List[str]:
        """Wszystkie znane lokalizacje .TimechainWidget (APPDATA i katalog domowy) + identities/ + audit_trail/ + PSBT."""
        bases = [os.path.dirname(os.path.abspath(self.config_path))]
        appdata = os.getenv('APPDATA')
        if appdata and os.path.isabs(appdata):
            bases.append(os.path.join(appdata, ".TimechainWidget"))
        bases.append(os.path.join(os.path.expanduser("~"), ".TimechainWidget"))
        try:
            from identity_engine import VeritasIdentityManager
            bases.append(VeritasIdentityManager.IDENTITIES_DIR)
        except Exception:
            pass
        try:
            from audit_trail import VeritasAuditTrail
            default_audit = getattr(VeritasAuditTrail, "DEFAULT_LOG_PATH", "")
            if default_audit:
                bases.append(os.path.dirname(os.path.abspath(default_audit)))
        except Exception:
            pass

        extra_dirs = []
        cap_folder = self.get("capture_folder", "") if isinstance(getattr(self, "config", None), dict) else ""
        for cap_base in (cap_folder, os.path.join(os.path.expanduser("~"), "Timechain_Captures")):
            if cap_base:
                extra_dirs.append(os.path.join(cap_base, "PSBT"))

        out, seen = [], set()
        for b in bases:
            for d in (b, os.path.join(b, "identities"), os.path.join(b, "audit_trail"), os.path.join(b, "PSBT")):
                norm = os.path.normcase(os.path.normpath(d))
                if norm not in seen and os.path.isdir(d):
                    seen.add(norm)
                    out.append(d)
        for d in extra_dirs:
            norm = os.path.normcase(os.path.normpath(d))
            if norm not in seen and os.path.isdir(d):
                seen.add(norm)
                out.append(d)
        return out

    def _wipe_config_backups(self) -> int:
        """Kopie konfiguracji (.backup_*, .bak, .tmp) mogą trzymać realne sekrety."""
        import glob
        count = 0
        for pattern in (".backup_*", ".bak", ".tmp"):
            for path in glob.glob(glob.escape(self.config_path) + pattern):
                count += int(self._secure_delete_file(path))
        return count

    def _panic_wipe_files(self) -> Dict[str, int]:
        """Nadpisuje i usuwa pliki konfiguracji, tożsamości (.tcidentity), backupów, .keyfile, audit_trail i PSBT."""
        cfg_base = os.path.basename(self.config_path)
        stats = {
            "config_files": 0,
            "identity_files": 0,
            "key_files": 0,
            "audit_files": 0,
            "psbt_files": 0,
        }
        for d in self._duress_data_dirs():
            dir_name_low = os.path.basename(os.path.normpath(d)).lower()
            try:
                names = os.listdir(d)
            except OSError:
                continue
            for name in names:
                path = os.path.join(d, name)
                if not os.path.isfile(path):
                    continue
                low = name.lower()
                if name.endswith((".tcidentity", ".tcbackup")):
                    stats["identity_files"] += int(self._secure_delete_file(path))
                elif name == ".keyfile":
                    stats["key_files"] += int(self._secure_delete_file(path))
                elif name.startswith(cfg_base) or name.startswith("timechain_config"):
                    stats["config_files"] += int(self._secure_delete_file(path))
                elif low == "veritas_onchain_audit.jsonl" or (dir_name_low == "audit_trail" and low.endswith(".jsonl")):
                    stats["audit_files"] += int(self._secure_delete_file(path))
                elif low.endswith(".psbt") or "psbt" in low or dir_name_low == "psbt":
                    stats["psbt_files"] += int(self._secure_delete_file(path))
        return stats

    _DURESS_TELLTALE_DISK_KEYS = (
        "duress_enabled",
        "duress_hash",
        "duress_salt",
        "duress_action",
    )

    def handle_duress_trigger(self) -> str:
        """Wykonuje zdefiniowaną procedurę pod przymusem (Decoy vs Panic Wipe).

        decoy: sekrety i profile znikają z RAM i z JSON (oraz jego kopii zapasowych),
               z pliku JSON na dysku usuwane są zdradzające pola duress (plausible deniability);
               pliki .tcidentity i prawdziwe klucze w OS Keyring zostają nietknięte.
        panic_wipe: dodatkowo usuwa klucze OS Keyring oraz nadpisuje i usuwa konfigurację,
               tożsamości, .keyfile, rejestr audit_trail i artefakty PSBT.
        """
        # Celowo bez logowania: wpis w pliku logu zdradziłby obserwatorowi użycie duress.
        action = self.get("duress_action", "decoy")

        if action == "panic_wipe":
            profile_keyring_keys = self._collect_profile_keyring_keys()
            self._scrub_secrets_in_memory()
            self._delete_keyring_secrets(extra_keys=profile_keyring_keys)
            self._panic_wipe_files()
            try:
                from identity_engine import VeritasIdentityManager
                VeritasIdentityManager.execute_panic_wipe(wipe_identities=True, wipe_keyfile=True)
            except Exception:
                pass
            return "wiped"

        # Tryb decoy: plausible deniability — NIE niszczymy OS Keyring ani .tcidentity,
        # a na dysk zapisujemy czystą konfigurację bez zdradzających pól duress_*.
        self._scrub_secrets_in_memory()
        with self._config_lock:
            decoy_disk_data = dict(self.config)
        for telltale in self._DURESS_TELLTALE_DISK_KEYS:
            decoy_disk_data.pop(telltale, None)

        if os.path.exists(self.config_path):
            self._secure_delete_file(self.config_path)
        self.save(decoy_disk_data, write_keyring=False)
        self._wipe_config_backups()
        return "decoy"

    # =========================================================================
    # SEKCYJA C: SIEĆ, TOR & EKSPLORATORY BLOKÓW (C.1, C.4)
    # =========================================================================

    def market_layer_enabled(self) -> bool:
        """Włącznik warstwy rynkowej (cena/fee) z edukacją: dowód > kurs."""
        return bool(self.get("hud_show_market_layer", False))

    def show_hud_price(self) -> bool:
        return (
            bool(self.get("hud_show_pyblock_price", True))
            or bool(self.get("hud_show_price_core", True))
            or bool(self.get("hud_show_price_blake2b", False))
            or bool(self.get("hud_show_price_xtb", True))
            or self.market_layer_enabled()
        )

    def get_gfx_resolution_scale(self) -> float:
        """Zwraca mnożnik rozdzielczości renderowania GFX (1.0 = natywna, 0.75, 0.5, 0.35)."""
        val = self.get("gfx_resolution_scale", 1.0)
        try:
            if str(val).lower() == "auto":
                return 1.0
            scale = float(val)
            return max(0.25, min(1.0, scale))
        except (ValueError, TypeError):
            return 1.0

    def get_raytracing_mode(self) -> str:
        """Zwraca aktywny tryb Ray Tracingu ('auto', 'ultra_rt', 'high', 'standard', 'eco')."""
        return str(self.get("raytracing_mode", "auto")).lower()

    def set_raytracing_mode(self, mode: str) -> None:
        """Ustawia tryb Ray Tracingu i zapisuje konfigurację."""
        m = str(mode).lower().strip()
        if m not in ["auto", "ultra_rt", "ultra", "high", "standard", "medium", "eco", "low"]:
            m = "auto"
        self.set("raytracing_mode", m)
        self.save()

    def show_hud_fees(self) -> bool:
        return self.market_layer_enabled() or bool(self.get("hud_show_pyblock_fees", False))

    def get_chain_sound_config(self, chain: str) -> dict:
        """Zwraca słownik konfiguracji dźwięku dla wskazanego łańcucha ('a'/'blake2b' lub 'b'/'core')."""
        c = "a" if str(chain).lower() in ["a", "blake2b", "l1-a", "l1_a"] else "b"
        return {
            "enabled": bool(self.get(f"kurant_chain_{c}_enabled", True)),
            "source_type": str(self.get(f"kurant_chain_{c}_source_type", "preset")),
            "preset": str(self.get(f"kurant_chain_{c}_preset", "synth_cyberpunk_bass" if c == "a" else "sovereign_chime")),
            "file_path": str(self.get(f"kurant_chain_{c}_file_path", "")),
            "volume": int(self.get(f"kurant_chain_{c}_volume", 80)),
        }

    def get_tor_proxy_url(self) -> Optional[str]:
        """Zwraca skonfigurowany URL proxy Tor SOCKS5 (np. socks5h://127.0.0.1:9050) lub None."""
        if not self.get("tor_enabled", False):
            return None
        host = self.get("tor_proxy_host", "127.0.0.1")
        port = self.get("tor_proxy_port", 9050)
        return f"socks5h://{host}:{port}"

    def get_requests_session(self, timeout: Optional[int] = None) -> Any:
        """Tworzy instancję requests.Session z uwzględnieniem konfiguracji Tora."""
        import requests
        session = requests.Session()
        proxy_url = self.get_tor_proxy_url()
        if proxy_url:
            session.proxies = {"http": proxy_url, "https": proxy_url}
        return session

    def get_explorer_tx_url(self, txid: str) -> str:
        """Zwraca pełny URL transakcji w skonfigurowanym eksploratorze bloków Łańcucha A."""
        tpl = str(self.get("custom_explorer_tx_template", "https://mempool.guide/tx/{txid}"))
        return tpl.format(txid=txid.strip())

    def get_explorer_addr_url(self, address: str) -> str:
        """Zwraca pełny URL adresu w skonfigurowanym eksploratorze bloków Łańcucha A."""
        tpl = str(self.get("custom_explorer_addr_template", "https://mempool.guide/address/{address}"))
        return tpl.format(address=address.strip())

    def get_explorer_block_url(self, block: Any) -> str:
        """Zwraca pełny URL bloku w skonfigurowanym eksploratorze bloków Łańcucha A."""
        tpl = str(self.get("custom_explorer_block_template", "https://mempool.guide/block/{block}"))
        return tpl.format(block=str(block).strip())

    def get_explorer_b_tx_url(self, txid: str) -> str:
        """Zwraca pełny URL transakcji w skonfigurowanym eksploratorze bloków Łańcucha B (Core)."""
        tpl = str(self.get("custom_explorer_b_tx_template", "https://mempool.space/tx/{txid}"))
        return tpl.format(txid=txid.strip())

    def get_explorer_b_addr_url(self, address: str) -> str:
        """Zwraca pełny URL adresu w skonfigurowanym eksploratorze bloków Łańcucha B (Core)."""
        tpl = str(self.get("custom_explorer_b_addr_template", "https://mempool.space/address/{address}"))
        return tpl.format(address=address.strip())

    def get_explorer_b_block_url(self, block: Any) -> str:
        """Zwraca pełny URL bloku w skonfigurowanym eksploratorze bloków Łańcucha B (Core)."""
        tpl = str(self.get("custom_explorer_b_block_template", "https://mempool.space/block/{block}"))
        return tpl.format(block=str(block).strip())

    # Aliasy metod
    save_config = save


# Alias dla spójności architektonicznej
TimechainConfig = ConfigManager




