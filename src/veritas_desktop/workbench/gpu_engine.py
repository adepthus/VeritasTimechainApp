# -*- coding: utf-8 -*-
"""
Veritas Protocol — GPU Performance Optimizer & Adaptive Degradation Engine (v1.0)
==================================================================================
Wykrywa wydajność układu graficznego oraz zarządza automatyczną ścieżką degradacji:
  - Klasyfikacja układów GPU (Ultra / High / Medium / Low / Software)
  - Automatyczne obniżanie kroków raymarchingu (32 / 64 / 128) na słabszych maszynach
  - Skalowanie wewnętrznej rozdzielczości bufora FBO (0.5x / 0.75x / 1.0x)
  - Filtrowanie rotacji presetów na słabym GPU (pomijanie ciężkich fraktali 4D)
  - Monitorowanie FPS w czasie rzeczywistym i ochrona przed freeze'em UI.
"""

import time
import logging
from typing import Dict, Any, List, Optional
from collections import deque


SOFTWARE_RENDERERS = [
    "llvmpipe", "softpipe", "swrast", "swiftshader", "microsoft basic render", "software rasterizer"
]

LOW_POWER_GPU_TOKENS = [
    "intel hd", "intel uhd", "intel gma", "mali", "adreno", "powervr", "radeon r2", "radeon r3", "radeon r4", "radeon r5"
]

HIGH_POWER_GPU_TOKENS = [
    "rtx", "geforce gtx", "radeon rx", "quadro", "apple m", "titan", "tesla"
]

# Kanoniczne profile Ray Tracingu i Raymarchingu dla różnych klas kart graficznych
RAYTRACE_PROFILES: Dict[str, Dict[str, Any]] = {
    "eco": {
        "id": "eco",
        "label": "🔋 Eco (32 kroki • Zintegrowane GPU / Oszczędzanie)",
        "max_raymarch_steps": 32,
        "fbo_scale": 0.65,
        "enable_raytracing": False,
        "ray_bounces": 1,
        "shadow_rays": False,
        "precision": 0.002,
        "target_fps": 30,
        "message": "Profil Eco: 32 kroki raymarchingu, 65% bufora FBO (energooszczędny)."
    },
    "standard": {
        "id": "standard",
        "label": "⚖️ Standard (64 kroki • Płynne 60 FPS)",
        "max_raymarch_steps": 64,
        "fbo_scale": 0.85,
        "enable_raytracing": False,
        "ray_bounces": 1,
        "shadow_rays": False,
        "precision": 0.001,
        "target_fps": 60,
        "message": "Profil Standard: 64 kroki raymarchingu, 85% skali bufora FBO."
    },
    "high": {
        "id": "high",
        "label": "💎 Wysoka PBR (128 kroków • Cienie i Okluzja)",
        "max_raymarch_steps": 128,
        "fbo_scale": 1.0,
        "enable_raytracing": True,
        "ray_bounces": 1,
        "shadow_rays": True,
        "precision": 0.0002,
        "target_fps": 60,
        "message": "Profil Wysoki PBR: 128 kroków, cienie wolumetryczne i analityczna okluzja SDF."
    },
    "ultra_rt": {
        "id": "ultra_rt",
        "label": "🔥 Ultra Ray Tracing (256 kroków • Multi-Bounce • RTX/RX)",
        "max_raymarch_steps": 256,
        "fbo_scale": 1.0,
        "enable_raytracing": True,
        "ray_bounces": 2,
        "shadow_rays": True,
        "precision": 0.00005,
        "target_fps": 60,
        "message": "Profil Ultra Ray Tracing: 256 kroków, promienie wtórne (multi-bounce), precyzja 10⁻⁵ i miękkie cienie."
    }
}


class FPSMonitor:
    """Monitoruje płynność renderowania i oblicza kroczącą średnią FPS."""

    def __init__(self, window_size: int = 45):
        self.window_size = window_size
        self.frame_times = deque(maxlen=window_size)
        self.last_timestamp = time.perf_counter()

    def record_frame(self) -> float:
        now = time.perf_counter()
        dt = now - self.last_timestamp
        self.last_timestamp = now
        if dt > 0:
            self.frame_times.append(dt)
        return self.get_fps()

    def get_fps(self) -> float:
        if not self.frame_times:
            return 60.0
        avg_dt = sum(self.frame_times) / len(self.frame_times)
        return round(1.0 / avg_dt, 1) if avg_dt > 0 else 60.0


class GPUPerformanceOptimizer:
    """Silnik klasyfikacji GPU i adaptacyjnej degradacji parametrów GLSL."""

    @staticmethod
    def is_integrated_or_software_gpu(renderer: str) -> bool:
        r_low = (renderer or "").lower()
        if any(token in r_low for token in SOFTWARE_RENDERERS):
            return True
        if any(token in r_low for token in LOW_POWER_GPU_TOKENS):
            return True
        return False

    @classmethod
    def detect_tier(cls, renderer: str, vendor: str = "") -> str:
        """
        Klasyfikuje sprzęt graficzny do profilu: 'ultra', 'high', 'medium', 'low'.
        """
        r_clean = (renderer or "").lower().replace("(r)", "").replace("(tm)", "").replace("  ", " ").strip()
        v_clean = (vendor or "").lower().replace("(r)", "").replace("(tm)", "").replace("  ", " ").strip()

        # 1. Renderery czysto software'owe
        if any(token in r_clean for token in SOFTWARE_RENDERERS):
            return "low"

        # 2. Układy zintegrowane starszej generacji
        if any(token in r_clean for token in LOW_POWER_GPU_TOKENS):
            return "low"

        # 3. Nowożytne zintegrowane (np. Intel Iris Xe)
        if "iris" in r_clean or "vega" in r_clean or "radeon graphics" in r_clean:
            return "medium"

        # 4. Wydajne dedykowane karty
        if any(token in r_clean for token in HIGH_POWER_GPU_TOKENS) or "nvidia" in v_clean:
            if any(t in r_clean for t in [
                "rtx 20", "rtx 30", "rtx 40", "rtx 50", "quadro rtx",
                "rx 7", "rx 6", "rx 8",
                "m1 max", "m1 ultra", "m2 max", "m2 ultra", "m3", "m4", "titan"
            ]):
                return "ultra"
            return "high"

        return "medium"

    @classmethod
    def resolve_raytracing_profile(cls, mode: str = "auto", detected_tier: str = "medium", current_fps: float = 60.0) -> Dict[str, Any]:
        """
        Rozstrzyga parametry Ray Tracingu na podstawie wyboru użytkownika lub automatycznej detekcji sprzętu.
        Obsługiwane tryby: 'auto', 'ultra_rt', 'ultra', 'high', 'standard', 'eco', 'low'.
        """
        m = (mode or "auto").lower().strip()
        
        if m in ["ultra_rt", "ultra"]:
            res = dict(RAYTRACE_PROFILES["ultra_rt"])
            res["resolved_from"] = "manual_ultra"
            return res
        elif m == "high":
            res = dict(RAYTRACE_PROFILES["high"])
            res["resolved_from"] = "manual_high"
            return res
        elif m in ["standard", "medium"]:
            res = dict(RAYTRACE_PROFILES["standard"])
            res["resolved_from"] = "manual_standard"
            return res
        elif m in ["eco", "low"]:
            res = dict(RAYTRACE_PROFILES["eco"])
            res["resolved_from"] = "manual_eco"
            return res

        # Tryb 'auto' (detekcja dynamiczna w locie na podstawie GPU tier i FPS)
        if detected_tier == "ultra" and current_fps >= 40.0:
            res = dict(RAYTRACE_PROFILES["ultra_rt"])
            res["resolved_from"] = "auto_detected_ultra_rt"
            res["message"] = f"Wykryto GPU klasy Ultra ({current_fps:.0f} FPS): aktywowano profil Ultra Ray Tracing (256 kroków, promienie wtórne)."
            return res
        elif detected_tier in ["ultra", "high"] and current_fps >= 30.0:
            res = dict(RAYTRACE_PROFILES["high"])
            res["resolved_from"] = "auto_detected_high"
            res["message"] = f"Wykryto GPU dedykowane High ({current_fps:.0f} FPS): aktywowano profil Wysoki PBR (128 kroków)."
            return res
        elif detected_tier == "medium" and current_fps >= 24.0:
            res = dict(RAYTRACE_PROFILES["standard"])
            res["resolved_from"] = "auto_detected_standard"
            return res
        else:
            res = dict(RAYTRACE_PROFILES["eco"])
            res["resolved_from"] = "auto_fallback_eco"
            return res

    @classmethod
    def get_adaptive_lod_settings(cls, tier: str, current_fps: float = 60.0) -> Dict[str, Any]:
        """
        Zwraca optymalne nastawy raymarchingu i bufora FBO dla bieżącej wydajności (wsteczna zgodność).
        """
        # Jeśli FPS spada poniżej 24 FPS, wkracza agresywna degradacja
        if current_fps < 24.0 or tier == "low":
            return {
                "tier": "low",
                "max_raymarch_steps": 32,
                "fbo_scale": 0.65,
                "enable_volumetric_shadows": False,
                "filter_heavy_fractals": True,
                "target_fps": 30,
                "message": "Tryb oszczędzania GPU: zredukowano raymarch (32 kroki) i przeskalowano FBO do 65%."
            }
        elif current_fps < 45.0 or tier == "medium":
            return {
                "tier": "medium",
                "max_raymarch_steps": 64,
                "fbo_scale": 0.85,
                "enable_volumetric_shadows": True,
                "filter_heavy_fractals": False,
                "target_fps": 60,
                "message": "Zrównoważony profil GPU: 64 kroki raymarchingu, 85% skali FBO."
            }
        else:
            return {
                "tier": tier,
                "max_raymarch_steps": 128,
                "fbo_scale": 1.0,
                "enable_volumetric_shadows": True,
                "filter_heavy_fractals": False,
                "target_fps": 60,
                "message": "Pełna wierność wizualna (Ultra): 128 kroków raymarchingu, 100% natywnej rozdzielczości."
            }
