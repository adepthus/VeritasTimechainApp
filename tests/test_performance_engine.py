# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Performance & Engine Optimization (Section E) Test Suite
==================================================================================
Testuje moduły wydajnościowe silnika:
  1. Leniwe ładowanie 128 presetów shaderów (LazyPresetDict)
  2. Trwały cache kompilacji shaderów OpenGL (ShaderCompilationCache)
  3. Klasyfikacja GPU i adaptacyjna degradacja (GPUPerformanceOptimizer & FPSMonitor)
  4. Profilowanie CPU silnika audio i Zero-Cost Silence (AudioCPUProfiler)
"""

import os
import numpy as np
import pytest

from shader_presets import ShaderPresetManager, LazyPresetDict, PRESETS
from shader_cache import ShaderCompilationCache
from gpu_engine import GPUPerformanceOptimizer, FPSMonitor
from audio_reactive import AudioEngine, AudioCPUProfiler


# ── 1. Leniwe Ładowanie Presetów Shaderów ─────────────────────────────────────

def test_lazy_preset_dict_on_demand_initialization():
    """Weryfikuje leniwą inicjalizację Schema 2.0 bez wstępnej alokacji pamięci."""
    sample_builtins = {
        "001. Neon Wave": "void main() { gl_FragColor = vec4(1.0); }",
        "002. Cyber Core": "void main() { gl_FragColor = vec4(0.0); }"
    }
    user_presets = {}

    lazy_dict = LazyPresetDict(ShaderPresetManager, sample_builtins, user_presets)
    assert len(lazy_dict) == 2
    assert "001. Neon Wave" in lazy_dict
    assert "002. Cyber Core" in lazy_dict

    # Przed dostępem surowy słownik ma wartość None (brak zaalokowanego obiektu)
    assert dict.__getitem__(lazy_dict, "001. Neon Wave") is None

    # Po dostępie obiekt Schema 2.0 zostaje wygenerowany i scache'owany
    preset_1 = lazy_dict["001. Neon Wave"]
    assert preset_1["format_version"] == "2.0"
    assert preset_1["metadata"]["name"] == "001. Neon Wave"
    assert dict.__getitem__(lazy_dict, "001. Neon Wave") is not None


def test_shader_preset_manager_load_all_presets_returns_lazy_dict():
    """Weryfikuje, że load_all_presets zwraca LazyPresetDict z 64 presetami Master Bank."""
    presets = ShaderPresetManager.load_all_presets()
    assert isinstance(presets, LazyPresetDict)
    assert len(presets) >= 64
    
    first_key = list(presets.keys())[0]
    first_preset = presets[first_key]
    assert first_preset["metadata"]["is_builtin"] is True
    assert "glsl_code" in first_preset["shader"]


# ── 2. Trwały Cache Kompilacji Shaderów ───────────────────────────────────────

def test_shader_compilation_cache_lifecycle(tmp_path):
    """Testuje zapis, odczyt i unieważnianie wpisów w trwałym cache'u shaderów."""
    cache_path = str(tmp_path / "test_shader_cache.json")
    cache = ShaderCompilationCache(cache_file=cache_path)

    fs_code = "void main() { gl_FragColor = vec4(0.5, 0.8, 1.0, 1.0); }"
    renderer = "NVIDIA GeForce RTX 4090/PCIe/SSE2"

    # Początkowo brak w cache
    found, valid = cache.is_shader_known_good(fs_code, renderer)
    assert found is False

    # Zapisz udaną kompilację
    cache.record_compilation_result(fs_code, is_valid=True, renderer=renderer)

    # Odczytaj z cache
    found, valid = cache.is_shader_known_good(fs_code, renderer)
    assert found is True
    assert valid is True

    # Sprawdź statystyki
    stats = cache.get_stats()
    assert stats["total_cached"] == 1
    assert stats["valid_shaders"] == 1

    # Nowy renderer unieważnia trafienie (brak w cache)
    found2, _ = cache.is_shader_known_good(fs_code, "Mesa Intel UHD Graphics 620")
    assert found2 is False

    # Czyszczenie cache
    cache.clear_cache()
    assert cache.get_stats()["total_cached"] == 0


# ── 3. Klasyfikacja GPU i Adaptacyjna Degradacja ──────────────────────────────

def test_gpu_tier_detection():
    """Weryfikuje poprawność klasyfikacji sprzętu GPU (Ultra, High, Medium, Low)."""
    assert GPUPerformanceOptimizer.detect_tier("llvmpipe (LLVM 12.0.0, 256 bits)", "Mesa") == "low"
    assert GPUPerformanceOptimizer.detect_tier("Intel(R) HD Graphics 4000", "Intel Open Source") == "low"
    assert GPUPerformanceOptimizer.detect_tier("Intel(R) Iris(R) Xe Graphics", "Intel") == "medium"
    assert GPUPerformanceOptimizer.detect_tier("NVIDIA GeForce GTX 1080/PCIe/SSE2", "NVIDIA Corporation") == "high"
    assert GPUPerformanceOptimizer.detect_tier("NVIDIA GeForce RTX 4080/PCIe/SSE2", "NVIDIA Corporation") == "ultra"
    assert GPUPerformanceOptimizer.detect_tier("Apple M1 Max", "Apple") == "ultra"


def test_gpu_adaptive_lod_settings():
    """Weryfikuje nastawy raymarchingu dla słabszych GPU lub przy spadku FPS."""
    # 1. Słabe GPU / niski FPS -> ograniczenie do 32 kroków i 65% FBO
    low_lod = GPUPerformanceOptimizer.get_adaptive_lod_settings("low", current_fps=20.0)
    assert low_lod["max_raymarch_steps"] == 32
    assert low_lod["fbo_scale"] == 0.65
    assert low_lod["filter_heavy_fractals"] is True

    # 2. Wysokie GPU i stabilne 60 FPS -> 128 kroków i 100% FBO
    ultra_lod = GPUPerformanceOptimizer.get_adaptive_lod_settings("ultra", current_fps=60.0)
    assert ultra_lod["max_raymarch_steps"] == 128
    assert ultra_lod["fbo_scale"] == 1.0
    assert ultra_lod["filter_heavy_fractals"] is False


def test_fps_monitor():
    """Testuje obliczanie średniej liczby klatek na sekundę."""
    monitor = FPSMonitor(window_size=10)
    assert monitor.get_fps() == 60.0


# ── 4. Profilowanie CPU Silnika Audio (Zero-Cost Silence) ─────────────────────

@pytest.mark.skipif(os.environ.get("VERITAS_AUDIO_TESTS") != "1",
                    reason="R6: wymaga prawdziwego backendu audio — ustaw VERITAS_AUDIO_TESTS=1")
def test_audio_cpu_profiler_and_silence_bypass():
    """Weryfikuje zerowy koszt CPU (Zero-Cost Silence) i metryki profilera."""
    engine = AudioEngine()
    
    # 1. Przetwarzanie czystej ciszy (zera w PCM)
    silent_pcm = np.zeros(512, dtype=np.float32)
    res_silent = engine._process_pcm_frame(silent_pcm)
    assert res_silent["bass"] == 0.0
    assert res_silent["treble"] == 0.0

    stats = engine.get_profiling_stats()
    assert stats["frames_processed"] >= 1
    assert stats["silent_bypasses"] >= 1
    assert stats["silent_bypass_percent"] == 100.0

    # 2. Przetwarzanie aktywnego sygnału audio (sinusoida)
    t = np.linspace(0, 1, 512, endpoint=False)
    active_pcm = (np.sin(2 * np.pi * 100 * t) * 0.8).astype(np.float32)
    res_active = engine._process_pcm_frame(active_pcm)
    assert res_active["bass"] > 0.0

    stats2 = engine.get_profiling_stats()
    assert stats2["frames_processed"] >= 2
    assert stats2["avg_fft_time_us"] > 0.0
