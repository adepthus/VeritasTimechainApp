# -*- coding: utf-8 -*-
"""
Testy weryfikujące tryb Ray Tracingu i klasyfikację GPU w Veritas Timechain Suite.
"""

import pytest
from gpu_engine import GPUPerformanceOptimizer, RAYTRACE_PROFILES
from timechain_config import ConfigManager


def test_raytracing_profiles_resolution():
    """Weryfikuje poprawne mapowanie profili Ray Tracingu na parametry shaderów."""
    # Ultra Ray Tracing (256 kroków, promienie wtórne, wysoka precyzja)
    ultra = GPUPerformanceOptimizer.resolve_raytracing_profile("ultra_rt")
    assert ultra["max_raymarch_steps"] == 256
    assert ultra["enable_raytracing"] is True
    assert ultra["ray_bounces"] == 2
    assert ultra["shadow_rays"] is True
    assert ultra["precision"] == 0.00005
    assert ultra["fbo_scale"] == 1.0

    # High PBR (128 kroków)
    high = GPUPerformanceOptimizer.resolve_raytracing_profile("high")
    assert high["max_raymarch_steps"] == 128
    assert high["enable_raytracing"] is True
    assert high["ray_bounces"] == 1
    assert high["shadow_rays"] is True

    # Standard (64 kroki)
    std = GPUPerformanceOptimizer.resolve_raytracing_profile("standard")
    assert std["max_raymarch_steps"] == 64
    assert std["enable_raytracing"] is False
    assert std["shadow_rays"] is False

    # Eco (32 kroki)
    eco = GPUPerformanceOptimizer.resolve_raytracing_profile("eco")
    assert eco["max_raymarch_steps"] == 32
    assert eco["fbo_scale"] == 0.65


def test_auto_detection_raytracing_resolution():
    """Weryfikuje zachowanie trybu Auto w zależności od wykrytej klasy GPU i FPS."""
    # Karta klasy Ultra (RTX 4090 / RX 7900) z 60 FPS -> aktywuje Ultra Ray Tracing
    res_ultra = GPUPerformanceOptimizer.resolve_raytracing_profile("auto", detected_tier="ultra", current_fps=60.0)
    assert res_ultra["max_raymarch_steps"] == 256
    assert res_ultra["enable_raytracing"] is True
    assert res_ultra["ray_bounces"] == 2
    assert "auto_detected_ultra_rt" in res_ultra["resolved_from"]

    # Karta dedykowana High (GTX 1080) -> aktywuje High PBR
    res_high = GPUPerformanceOptimizer.resolve_raytracing_profile("auto", detected_tier="high", current_fps=50.0)
    assert res_high["max_raymarch_steps"] == 128
    assert res_high["enable_raytracing"] is True

    # Karta zintegrowana Medium (Intel Iris Xe) -> aktywuje Standard (64 kroki)
    res_med = GPUPerformanceOptimizer.resolve_raytracing_profile("auto", detected_tier="medium", current_fps=30.0)
    assert res_med["max_raymarch_steps"] == 64

    # Spadek płynności na słabym GPU -> fallback do Eco (32 kroki)
    res_low = GPUPerformanceOptimizer.resolve_raytracing_profile("auto", detected_tier="low", current_fps=18.0)
    assert res_low["max_raymarch_steps"] == 32


def test_gpu_hardware_tokens_detection():
    """Weryfikuje poprawność rozpoznawania flagowych kart RTX, Radeon i Apple Silicon."""
    assert GPUPerformanceOptimizer.detect_tier("NVIDIA GeForce RTX 4090/PCIe/SSE2", "NVIDIA Corporation") == "ultra"
    assert GPUPerformanceOptimizer.detect_tier("NVIDIA GeForce RTX 3080 Laptop GPU", "NVIDIA Corporation") == "ultra"
    assert GPUPerformanceOptimizer.detect_tier("AMD Radeon RX 7900 XTX", "AMD") == "ultra"
    assert GPUPerformanceOptimizer.detect_tier("Apple M3 Max", "Apple") == "ultra"
    assert GPUPerformanceOptimizer.detect_tier("Apple M4 Ultra", "Apple") == "ultra"
    assert GPUPerformanceOptimizer.detect_tier("NVIDIA Quadro RTX 6000", "NVIDIA Corporation") == "ultra"

    # Klasa High
    assert GPUPerformanceOptimizer.detect_tier("NVIDIA GeForce GTX 1070/PCIe/SSE2", "NVIDIA Corporation") == "high"
    assert GPUPerformanceOptimizer.detect_tier("AMD Radeon RX 580 Series", "AMD") == "high"

    # Klasa Medium i Low
    assert GPUPerformanceOptimizer.detect_tier("Intel(R) Iris(R) Xe Graphics", "Intel") == "medium"
    assert GPUPerformanceOptimizer.detect_tier("Intel(R) HD Graphics 4400", "Intel") == "low"
    assert GPUPerformanceOptimizer.detect_tier("llvmpipe (LLVM 15.0.7, 256 bits)", "Mesa") == "low"


def test_timechain_config_raytracing_mode():
    """Weryfikuje obsługę konfiguracji raytracing_mode w ConfigManagerze."""
    cfg = ConfigManager()
    assert cfg.get_raytracing_mode() == "auto"

    cfg.set_raytracing_mode("ultra_rt")
    assert cfg.get_raytracing_mode() == "ultra_rt"

    cfg.set_raytracing_mode("eco")
    assert cfg.get_raytracing_mode() == "eco"

    # Przywrócenie domyślnego
    cfg.set_raytracing_mode("auto")
    assert cfg.get_raytracing_mode() == "auto"


def test_shader_visualizer_raytrace_uniforms_declared(qapp):
    """Weryfikuje obecność uniformów ray tracingu w procedurze kompilacji shadera."""
    from shader_visualizer import ShaderOpenGLWidget
    from shader_presets import PRESETS

    w = ShaderOpenGLWidget(None)
    w.current_fs_code = PRESETS["1. Cyber Hologram"]
    err = w.compile_current_shader()
    assert err == "", f"Błąd kompilacji shadera: {err}"

    # Weryfikacja deklaracji w kodzie źródłowym modułu
    with open("src/veritas_desktop/workbench/shader_visualizer.py", "r", encoding="utf-8") as f:
        src = f.read()
    assert "uniform float u_raytrace_mode;" in src
    assert "uniform float u_ray_bounces;" in src
    assert "uniform float u_shadow_rays;" in src
    assert "uniform float u_ray_precision;" in src


def test_flagship_3d_presets_consume_raytracing_uniforms():
    """Weryfikuje, że flagowe shadery 3D realnie odczytują uniformy Ray Tracingu."""
    from shader_presets import PRESETS

    flagships = [
        "3. Golden Satoshi Monolith ₿",
        "8. Sovereign ₿ Coin PBR 3D",
        "29. Liquid Gold Mercury Ocean",
        "30. Raytraced Crystal Prism Chamber",
        "62. BTC / XTB Dual-Chain Helix 3D",
        "63. Zero-Knowledge Cryptographic Dome",
        "65. Sovereign Black Hole Horizon ₿",
        "66. Quantum Sapphire Tesseract 4D",
        "67. Obsidian Chrono-Astrolabe 3D",
        "68. Molten Gold Basalt Canyon",
        "69. Cathedral of Light: Glass Vault",
        "70. Liquid Chrome & Gold Lotus 3D",
    ]
    for name in flagships:
        code = PRESETS[name]
        assert "u_raytrace_mode" in code, f"{name} missing u_raytrace_mode"
        assert "u_ray_bounces" in code, f"{name} missing u_ray_bounces"
        assert "u_raymarch_steps" in code, f"{name} missing u_raymarch_steps"

