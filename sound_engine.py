# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — Pure Python Audio Synthesizer & Playback Engine
========================================================================
Generuje i odtwarza sygnały rezonansowe bez zewnętrznych zależności binarnych.
"""
import os
import sys
import time
import math
import struct
import shutil
import tempfile
import logging
import datetime
import subprocess
import threading
from typing import Optional

from timechain_config import _OPTIONAL_DEPENDENCIES

try:
    import veritas_core as _vc
    _RUST_CORE_AVAILABLE = True
except ImportError:
    try:
        import sys, os
        _rust_target = os.path.join(os.path.dirname(__file__), "crates", "veritas_core", "target", "release")
        if os.path.exists(_rust_target) and _rust_target not in sys.path:
            sys.path.insert(0, _rust_target)
        import veritas_core as _vc
        _RUST_CORE_AVAILABLE = True
    except Exception:
        _vc = None
        _RUST_CORE_AVAILABLE = False

# Konfiguracja logowania
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Jednorazowa flaga ostrzeżenia o braku backendu audio
_AUDIO_BACKEND_WARNED = False

def apply_chime_compressor(
    samples: list,
    threshold: float = 0.55,
    ratio: float = 4.5,
    knee: float = 0.1,
    makeup_gain: float = 1.15,
    soft_clip: bool = True
) -> list:
    """
    Stosuje dynamiczny kompresor i miękki limiter (soft-knee compression / tanh soft-clipping)
    do próbek audio dzwonu/kurantu (akceleracja Rust veritas_core).
    """
    if _RUST_CORE_AVAILABLE and _vc is not None:
        try:
            return _vc.apply_chime_compressor(samples, threshold, ratio, knee, makeup_gain, soft_clip)
        except Exception:
            pass

    out = [0.0] * len(samples)
    for i, s in enumerate(samples):
        abs_s = abs(s)
        if abs_s <= (threshold - knee / 2.0):
            compressed_abs = abs_s
        elif abs_s >= (threshold + knee / 2.0):
            over = abs_s - threshold
            compressed_abs = threshold + (over / ratio)
        else:
            x = abs_s - threshold + knee / 2.0
            compressed_abs = abs_s + ((1.0 / ratio - 1.0) * (x ** 2)) / (2.0 * knee)
            
        compressed = math.copysign(compressed_abs, s) * makeup_gain
        
        # Soft-clipping via tanh (eliminuje twardy przester 16-bit PCM)
        if soft_clip:
            compressed = math.tanh(compressed)
            
        out[i] = compressed
    return out

def apply_chime_envelope(
    samples: list,
    sample_rate: int = 44100,
    attack_time: float = 0.008,    # Narastanie ataku w s (np. 8ms usuwa przester na starcie uderzenia)
    decay_mult: float = 1.0,       # Mnożnik czasu wygaszania rezonansu
    sustain_level: float = 0.0,    # Poziom wybrzmiewania sustain
) -> list:
    """
    Kształtuje obwiednię dźwięku (ADSR / Attack-Decay-Sustain) dla dzwonów i chimes (akceleracja Rust).
    """
    if _RUST_CORE_AVAILABLE and _vc is not None:
        try:
            return _vc.apply_chime_envelope(samples, sample_rate, attack_time, decay_mult, sustain_level)
        except Exception:
            pass

    n = len(samples)
    if n == 0:
        return []
    
    attack_samples = int(sample_rate * attack_time)
    out = [0.0] * n
    
    for i in range(n):
        # 1. Płynne narastanie ataku (cosinusowy ramp 0.0 -> 1.0)
        if i < attack_samples and attack_samples > 0:
            env_attack = 0.5 * (1.0 - math.cos(math.pi * (i / attack_samples)))
        else:
            env_attack = 1.0
            
        # 2. Wykładowy profil wygaszania z uwzględnieniem mnożnika decay_mult
        progress = i / float(n)
        env_decay = math.exp(-3.0 * (progress / max(0.1, decay_mult)))
        
        envelope = env_attack * (env_decay * (1.0 - sustain_level) + sustain_level)
        out[i] = samples[i] * envelope
        
    return out

def generate_bell_samples(
    frequency: float,
    duration: float,
    sample_rate: int = 44100,
    bell_type: str = "standard",
    attack_time: float = 0.008,
    decay_mult: float = 1.0,
    compressor_enabled: bool = True
) -> list:
    """
    Generuje listę floatów reprezentujących próbki dźwiękowe dzwonu z wyprofilowaną obwiednią i kompresją.
    Łączy składowe harmoniczne z różnym czasem wygaszania (envelope decay).
    """
    num_samples = int(sample_rate * duration)
    samples = [0.0] * num_samples
    
    # Składniki widmowe dzwonu (mnożnik częstotliwości, amplituda, tempo wygaszania)
    if bell_type == "big_ben":
        # Model dzwonu Big Ben (głęboki, powolny hum i wyrazisty nominal)
        partials = [
            (0.5, 0.45, 0.9),   # Hum (oktawa w dół)
            (1.0, 0.6, 1.4),    # Prime (fundamentalna)
            (1.2, 0.35, 2.0),   # Tierce (tercja mała, tworzy mroczny/dysonansowy bell tone)
            (1.5, 0.3, 2.4),    # Quint (kwinta)
            (2.0, 0.25, 2.8),   # Nominal (oktawa w górę)
            (3.0, 0.15, 3.8),   # Supernominal
            (4.0, 0.1, 5.0)     # Overtone
        ]
    elif bell_type == "horror":
        # Model dzwonu z horroru (silnie rozstrojony, głęboki, niepokojący)
        partials = [
            (0.48, 0.55, 0.7),  # Rozstrojony Hum (bardzo długi)
            (1.0, 0.65, 1.1),   # Prime
            (1.19, 0.5, 1.4),   # Wyrazista tercja mała (napięcie/horror)
            (1.56, 0.4, 2.0),   # Rozstrojona kwinta
            (1.98, 0.3, 2.5),   # Nominal
            (2.65, 0.22, 3.2),  # Dysharmoniczny overtone
            (3.14, 0.15, 4.5)   # Wysoki, ostry pisk
        ]
    else:  # standard grandfather clock / old clock
        partials = [
            (0.5, 0.4, 1.0),    # Hum
            (1.0, 0.6, 1.6),    # Prime
            (1.2, 0.3, 2.2),    # Tierce
            (1.5, 0.25, 2.6),   # Quint
            (2.0, 0.2, 3.2)     # Nominal
        ]
        
    for i in range(num_samples):
        t = i / sample_rate
        val = 0.0
        for freq_mult, amp, decay_rate in partials:
            decay = math.exp(-decay_rate * t / duration)
            val += amp * decay * math.sin(2 * math.pi * frequency * freq_mult * t)
        samples[i] = val
        
    # Kształtowanie obwiedni ataku/roz wybrzmiewania (ADSR)
    samples = apply_chime_envelope(samples, sample_rate, attack_time=attack_time, decay_mult=decay_mult)
    
    # Kompresor i miękki limiter przeciw przesterowaniom
    if compressor_enabled:
        samples = apply_chime_compressor(samples, threshold=0.55, ratio=4.5)
        
    return samples

def apply_spooky_echo(samples: list, sample_rate: int = 44100) -> list:
    """
    Nakłada pogłos i echo typu horror (multi-tap feedback delay) w czystym Pythonie.
    Wydłuża sygnał o ogon echa i normalizuje końcowy sygnał bez przesterowań.
    """
    # 3 linie opóźniające (tapy) o czasach w milisekundach (dla głębi i horrorowej przestrzeni)
    delay_1 = int(sample_rate * 0.38)  # ~380ms
    delay_2 = int(sample_rate * 0.57)  # ~570ms
    delay_3 = int(sample_rate * 0.83)  # ~830ms
    
    # Dodajemy 3 sekundy ogona dla echa
    tail_len = int(sample_rate * 3.0)
    out_samples = samples + [0.0] * tail_len
    
    for i in range(len(out_samples)):
        # Tap 1 feedback (0.42)
        if i >= delay_1:
            out_samples[i] += out_samples[i - delay_1] * 0.42
        # Tap 2 feedback (0.32)
        if i >= delay_2:
            out_samples[i] += out_samples[i - delay_2] * 0.32
        # Tap 3 feedback (0.22)
        if i >= delay_3:
            out_samples[i] += out_samples[i - delay_3] * 0.22
            
    # Soft limiter przeciw przesterowaniu echa
    out_samples = apply_chime_compressor(out_samples, threshold=0.6, ratio=4.0)
        
    return out_samples

# ─── Moduł Syntezatora Subtraktywnego (VCO, VCF, ADSR, LFO) ───────────────────

def apply_state_variable_filter(
    samples: list,
    sample_rate: int = 44100,
    filter_type: str = "lowpass",   # lowpass, highpass, bandpass, notch
    cutoff_hz: float = 2400.0,
    resonance: float = 2.0,         # Q factor (0.1 .. 8.0)
    filter_env: Optional[list] = None,
    env_amount: float = 0.0,        # -1.0 .. 1.0
    drive: float = 1.0,
) -> list:
    """
    Filtr o zmiennych stanach (Chamberlin State Variable Filter / SVF).
    Obsługuje filtry Low-Pass, High-Pass, Band-Pass i Notch z nasyceniem drive
    oraz dynamiczną modulacją odcięcia przez obwiednię VCF.
    """
    n = len(samples)
    if n == 0:
        return []
    out = [0.0] * n
    
    low = 0.0
    band = 0.0
    q_inv = 1.0 / max(0.1, min(10.0, resonance))
    
    for i in range(n):
        s_in = samples[i]
        if drive > 1.0:
            s_in = math.tanh(s_in * drive)
            
        cur_cutoff = cutoff_hz
        if filter_env is not None and i < len(filter_env):
            env_val = filter_env[i]
            if env_amount >= 0:
                cur_cutoff += env_amount * (18000.0 - cutoff_hz) * env_val
            else:
                cur_cutoff += env_amount * (cutoff_hz - 30.0) * env_val
        cur_cutoff = max(30.0, min(18000.0, cur_cutoff))
        
        # Obliczenie współczynnika F1 (stabilny w granicach Nyquista)
        f1 = 2.0 * math.sin(math.pi * min(0.45, cur_cutoff / sample_rate))
        
        hp = s_in - low - q_inv * band
        band = band + f1 * hp
        low = low + f1 * band
        
        # Miękkie zabezpieczenie stanów wewnętrznych przed niekontrolowaną oscylacją
        band = max(-4.0, min(4.0, band))
        low = max(-4.0, min(4.0, low))
        
        if filter_type == "lowpass":
            out[i] = low
        elif filter_type == "highpass":
            out[i] = hp
        elif filter_type == "bandpass":
            out[i] = band
        elif filter_type == "notch":
            out[i] = hp + low
        else:
            out[i] = low
            
    return out

def generate_adsr_envelope(
    num_samples: int,
    sample_rate: int = 44100,
    attack_s: float = 0.01,
    decay_s: float = 0.3,
    sustain_level: float = 0.3,
    release_s: float = 0.4,
) -> list:
    """
    Kształtuje pełną, klasyczną obwiednię 4-fazową ADSR (Attack, Decay, Sustain, Release)
    z wygładzaniem cosinusowym na ataku i wykładniczym wybrzmiewaniem.
    """
    if num_samples <= 0:
        return []
    
    attack_len = int(max(1, attack_s * sample_rate))
    decay_len = int(max(1, decay_s * sample_rate))
    release_len = int(max(1, release_s * sample_rate))
    
    sustain_start = attack_len + decay_len
    release_start = max(sustain_start, num_samples - release_len)
    
    env = [0.0] * num_samples
    for i in range(num_samples):
        if i < attack_len:
            # Płynne narastanie ataku (0.0 -> 1.0)
            env[i] = 0.5 * (1.0 - math.cos(math.pi * (i / attack_len)))
        elif i < sustain_start:
            # Wykładnicze opadanie do poziomu sustain
            t_decay = (i - attack_len) / max(1, decay_len)
            decay_curve = math.exp(-3.0 * t_decay)
            env[i] = sustain_level + (1.0 - sustain_level) * decay_curve
        elif i < release_start:
            # Utrzymanie poziomu wybrzmiewania (Sustain)
            env[i] = sustain_level
        else:
            # Wykładnicze zwalnianie (Release) do zera
            t_rel = (i - release_start) / max(1, (num_samples - release_start))
            env[i] = sustain_level * math.exp(-4.0 * t_rel)
            
    return env

def generate_lfo_signal(
    num_samples: int,
    sample_rate: int = 44100,
    rate_hz: float = 4.0,
    shape: str = "sine",  # sine, triangle, square, saw, random
    depth: float = 0.5,
) -> list:
    """
    Generuje przebieg oscylatora niskich częstotliwości (LFO) do modulacji wysokości dźwięku, odcięcia lub amplitudy.
    """
    if num_samples <= 0 or depth <= 0.0001:
        return [0.0] * num_samples
        
    out = [0.0] * num_samples
    sh_val = 0.0
    sh_step = int(max(1, sample_rate / max(0.1, rate_hz)))
    
    for i in range(num_samples):
        t = i / sample_rate
        phase = (t * rate_hz) % 1.0
        
        if shape == "sine":
            v = math.sin(2 * math.pi * phase)
        elif shape == "triangle":
            v = 2.0 * abs(2.0 * phase - 1.0) - 1.0
        elif shape == "square":
            v = 1.0 if phase < 0.5 else -1.0
        elif shape == "saw":
            v = 2.0 * phase - 1.0
        elif shape == "random":
            if i % sh_step == 0:
                # Deterministyczny pseudo-szum Sample & Hold
                sh_val = math.sin(i * 12.9898 + t * 78.233)
            v = sh_val
        else:
            v = math.sin(2 * math.pi * phase)
            
        out[i] = v * depth
    return out

def apply_subtractive_synth_delay(samples: list, sample_rate: int = 44100, delay_time: float = 0.25, feedback: float = 0.35) -> list:
    """
    Nakłada efekt analogowego echa taśmowego (Tape Echo Delay) z tłumieniem wysokich tonów.
    """
    if delay_time <= 0.005 or feedback <= 0.01:
        return samples
        
    delay_samples = int(sample_rate * min(1.5, delay_time))
    tail_len = int(sample_rate * min(2.5, delay_time * 4.0))
    out = samples + [0.0] * tail_len
    
    for i in range(delay_samples, len(out)):
        delayed_sample = out[i - delay_samples]
        out[i] += delayed_sample * feedback
        
    return out

# ─── Biblioteka Presetów Syntezatora Subtraktywnego ───────────────────────────

SYNTH_PRESETS = {
    "synth_sovereign_lead": {
        "name": "🎛️ Sovereign Lead (Analog Warm Saw/Square)",
        "vco1_wave": "sawtooth", "vco1_octave": 0, "vco1_detune": -4.0, "vco1_vol": 0.8,
        "vco2_wave": "square", "vco2_octave": 0, "vco2_detune": 4.0, "vco2_vol": 0.7,
        "vco_mix": 0.5, "noise_level": 0.02,
        "filter_type": "lowpass", "filter_cutoff": 2800.0, "filter_resonance": 2.2, "filter_drive": 1.3, "filter_env_amount": 0.65,
        "vcf_attack": 0.015, "vcf_decay": 0.35, "vcf_sustain": 0.25, "vcf_release": 0.4,
        "vca_attack": 0.008, "vca_decay": 0.4, "vca_sustain": 0.5, "vca_release": 0.6,
        "lfo_rate": 4.5, "lfo_depth": 0.15, "lfo_shape": "sine", "lfo_target": "cutoff",
        "delay_time": 0.28, "delay_feedback": 0.35, "dur": 1.8, "freq": 440.0,
    },
    "synth_cyberpunk_bass": {
        "name": "⚡ Cyberpunk Bass (Punchy Sub-Acid Pluck)",
        "vco1_wave": "square", "vco1_octave": -1, "vco1_detune": 0.0, "vco1_vol": 0.9,
        "vco2_wave": "sawtooth", "vco2_octave": -2, "vco2_detune": 6.0, "vco2_vol": 0.7,
        "vco_mix": 0.4, "noise_level": 0.0,
        "filter_type": "lowpass", "filter_cutoff": 1400.0, "filter_resonance": 3.8, "filter_drive": 2.0, "filter_env_amount": 0.85,
        "vcf_attack": 0.005, "vcf_decay": 0.18, "vcf_sustain": 0.05, "vcf_release": 0.2,
        "vca_attack": 0.004, "vca_decay": 0.25, "vca_sustain": 0.1, "vca_release": 0.25,
        "lfo_rate": 8.0, "lfo_depth": 0.0, "lfo_shape": "triangle", "lfo_target": "cutoff",
        "delay_time": 0.0, "delay_feedback": 0.0, "dur": 1.0, "freq": 110.0,
    },
    "synth_crystal_bell": {
        "name": "💎 Crystal Glass Bell (Ethereal FM Shimmer)",
        "vco1_wave": "sine", "vco1_octave": 1, "vco1_detune": 0.0, "vco1_vol": 0.85,
        "vco2_wave": "triangle", "vco2_octave": 2, "vco2_detune": 8.0, "vco2_vol": 0.6,
        "vco_mix": 0.45, "noise_level": 0.04,
        "filter_type": "bandpass", "filter_cutoff": 3600.0, "filter_resonance": 2.8, "filter_drive": 1.0, "filter_env_amount": 0.4,
        "vcf_attack": 0.005, "vcf_decay": 0.8, "vcf_sustain": 0.1, "vcf_release": 1.2,
        "vca_attack": 0.005, "vca_decay": 0.9, "vca_sustain": 0.15, "vca_release": 1.5,
        "lfo_rate": 3.2, "lfo_depth": 0.25, "lfo_shape": "sine", "lfo_target": "pitch",
        "delay_time": 0.38, "delay_feedback": 0.45, "dur": 2.8, "freq": 880.0,
    },
    "synth_analog_pad": {
        "name": "🌌 Cosmic Ambient Pad (Slow Attack Warm Pad)",
        "vco1_wave": "sawtooth", "vco1_octave": 0, "vco1_detune": -8.0, "vco1_vol": 0.75,
        "vco2_wave": "sawtooth", "vco2_octave": 0, "vco2_detune": 8.0, "vco2_vol": 0.75,
        "vco_mix": 0.5, "noise_level": 0.03,
        "filter_type": "lowpass", "filter_cutoff": 1800.0, "filter_resonance": 1.8, "filter_drive": 1.1, "filter_env_amount": 0.5,
        "vcf_attack": 0.35, "vcf_decay": 0.8, "vcf_sustain": 0.6, "vcf_release": 1.0,
        "vca_attack": 0.25, "vca_decay": 0.6, "vca_sustain": 0.7, "vca_release": 1.2,
        "lfo_rate": 1.2, "lfo_depth": 0.4, "lfo_shape": "triangle", "lfo_target": "cutoff",
        "delay_time": 0.42, "delay_feedback": 0.5, "dur": 3.2, "freq": 330.0,
    },
    "synth_chiptune_arp": {
        "name": "👾 8-Bit Chiptune (Retro Pulse Wave)",
        "vco1_wave": "square", "vco1_octave": 0, "vco1_detune": 0.0, "vco1_vol": 0.9,
        "vco2_wave": "triangle", "vco2_octave": 1, "vco2_detune": 0.0, "vco2_vol": 0.4,
        "vco_mix": 0.3, "noise_level": 0.0,
        "filter_type": "lowpass", "filter_cutoff": 8000.0, "filter_resonance": 1.0, "filter_drive": 1.0, "filter_env_amount": 0.1,
        "vcf_attack": 0.001, "vcf_decay": 0.1, "vcf_sustain": 0.8, "vcf_release": 0.1,
        "vca_attack": 0.002, "vca_decay": 0.12, "vca_sustain": 0.6, "vca_release": 0.15,
        "lfo_rate": 12.0, "lfo_depth": 0.3, "lfo_shape": "square", "lfo_target": "pitch",
        "delay_time": 0.15, "delay_feedback": 0.25, "dur": 0.8, "freq": 587.33,
    },
    "synth_temple_bowl": {
        "name": "🧘 Temple Singing Bowl (Deep Meditative Resonator)",
        "vco1_wave": "sine", "vco1_octave": -1, "vco1_detune": 0.0, "vco1_vol": 0.95,
        "vco2_wave": "sine", "vco2_octave": 0, "vco2_detune": 3.0, "vco2_vol": 0.6,
        "vco_mix": 0.35, "noise_level": 0.01,
        "filter_type": "bandpass", "filter_cutoff": 880.0, "filter_resonance": 4.5, "filter_drive": 1.0, "filter_env_amount": 0.2,
        "vcf_attack": 0.1, "vcf_decay": 1.5, "vcf_sustain": 0.3, "vcf_release": 2.0,
        "vca_attack": 0.08, "vca_decay": 1.8, "vca_sustain": 0.35, "vca_release": 2.5,
        "lfo_rate": 0.8, "lfo_depth": 0.2, "lfo_shape": "sine", "lfo_target": "amp",
        "delay_time": 0.5, "delay_feedback": 0.4, "dur": 4.0, "freq": 216.0,
    },
    "synth_westminster_modern": {
        "name": "🔔 Westminster Glockenspiel (Harmonic Carillon Bell)",
        "vco1_wave": "triangle", "vco1_octave": 1, "vco1_detune": 0.0, "vco1_vol": 0.85,
        "vco2_wave": "sine", "vco2_octave": 2, "vco2_detune": 5.0, "vco2_vol": 0.5,
        "vco_mix": 0.4, "noise_level": 0.02,
        "filter_type": "lowpass", "filter_cutoff": 4200.0, "filter_resonance": 2.0, "filter_drive": 1.1, "filter_env_amount": 0.5,
        "vcf_attack": 0.005, "vcf_decay": 0.6, "vcf_sustain": 0.15, "vcf_release": 1.0,
        "vca_attack": 0.004, "vca_decay": 0.7, "vca_sustain": 0.2, "vca_release": 1.2,
        "lfo_rate": 2.5, "lfo_depth": 0.1, "lfo_shape": "sine", "lfo_target": "cutoff",
        "delay_time": 0.32, "delay_feedback": 0.35, "dur": 2.5, "freq": 523.25,
    },
    "synth_horror_drone": {
        "name": "💀 Horror Drone (Dark Menacing Sub-Drone)",
        "vco1_wave": "sawtooth", "vco1_octave": -2, "vco1_detune": -12.0, "vco1_vol": 0.9,
        "vco2_wave": "noise", "vco2_octave": 0, "vco2_detune": 0.0, "vco2_vol": 0.35,
        "vco_mix": 0.3, "noise_level": 0.15,
        "filter_type": "bandpass", "filter_cutoff": 400.0, "filter_resonance": 4.0, "filter_drive": 2.5, "filter_env_amount": 0.7,
        "vcf_attack": 0.2, "vcf_decay": 1.2, "vcf_sustain": 0.4, "vcf_release": 1.8,
        "vca_attack": 0.15, "vca_decay": 1.5, "vca_sustain": 0.5, "vca_release": 2.0,
        "lfo_rate": 0.4, "lfo_depth": 0.6, "lfo_shape": "saw", "lfo_target": "pitch",
        "delay_time": 0.65, "delay_feedback": 0.55, "dur": 3.8, "freq": 65.41,
    }
}

class SubtractiveSynthVoice:
    """Kompletny syntezator subtraktywny (VCO dual-oscillator, VCF SVF, podwójne ADSR, LFO, Echo)."""
    
    @staticmethod
    def _osc_sample(wave: str, freq: float, t: float, phase_offset: float = 0.0) -> float:
        total_phase = (t * freq + phase_offset) % 1.0
        if wave == "sine":
            return math.sin(2.0 * math.pi * total_phase)
        elif wave == "sawtooth":
            return 2.0 * total_phase - 1.0
        elif wave == "square":
            return 1.0 if total_phase < 0.5 else -1.0
        elif wave == "triangle":
            return 2.0 * abs(2.0 * total_phase - 1.0) - 1.0
        elif wave == "sub_sine":
            return math.sin(math.pi * total_phase)
        elif wave == "noise":
            # Pseudo-szum algorytmiczny
            return (math.sin(t * 12345.67) * 43758.5453) % 2.0 - 1.0
        return math.sin(2.0 * math.pi * total_phase)

    @classmethod
    def synthesize_samples(
        cls,
        frequency: float = 440.0,
        duration: float = 1.5,
        sample_rate: int = 44100,
        # VCO 1
        vco1_wave: str = "sawtooth",
        vco1_octave: int = 0,
        vco1_detune: float = -4.0,
        vco1_vol: float = 0.8,
        # VCO 2
        vco2_wave: str = "square",
        vco2_octave: int = 0,
        vco2_detune: float = 4.0,
        vco2_vol: float = 0.7,
        vco_mix: float = 0.5,
        noise_level: float = 0.02,
        # VCF
        filter_type: str = "lowpass",
        filter_cutoff: float = 2800.0,
        filter_resonance: float = 2.2,
        filter_drive: float = 1.3,
        filter_env_amount: float = 0.65,
        # VCF ADSR
        vcf_attack: float = 0.015,
        vcf_decay: float = 0.35,
        vcf_sustain: float = 0.25,
        vcf_release: float = 0.4,
        # VCA ADSR
        vca_attack: float = 0.008,
        vca_decay: float = 0.4,
        vca_sustain: float = 0.5,
        vca_release: float = 0.6,
        # LFO
        lfo_rate: float = 4.5,
        lfo_depth: float = 0.15,
        lfo_shape: str = "sine",
        lfo_target: str = "cutoff",  # cutoff, pitch, amp
        # Delay & FX
        delay_time: float = 0.28,
        delay_feedback: float = 0.35,
        compressor_enabled: bool = True,
        volume: float = 0.8,
    ) -> list:
        num_samples = int(sample_rate * duration)
        if num_samples <= 0:
            return []

        # Akceleracja Rust (veritas_core::dsp) — superszybka synteza subtraktywna
        if _RUST_CORE_AVAILABLE and hasattr(_vc, "py_synthesize_subtractive"):
            try:
                rust_samples = _vc.py_synthesize_subtractive(
                    frequency=frequency,
                    duration=duration,
                    sample_rate=sample_rate,
                    vco1_wave=vco1_wave,
                    vco1_octave=float(vco1_octave),
                    vco1_detune=float(vco1_detune),
                    vco1_vol=float(vco1_vol),
                    vco2_wave=vco2_wave,
                    vco2_octave=float(vco2_octave),
                    vco2_detune=float(vco2_detune),
                    vco2_vol=float(vco2_vol),
                    vco_mix=float(vco_mix),
                    noise_level=float(noise_level),
                    filter_type=filter_type,
                    filter_cutoff=float(filter_cutoff),
                    filter_resonance=float(filter_resonance),
                    filter_drive=float(filter_drive),
                    filter_env_amount=float(filter_env_amount),
                    vcf_attack=float(vcf_attack),
                    vcf_decay=float(vcf_decay),
                    vcf_sustain=float(vcf_sustain),
                    vcf_release=float(vcf_release),
                    vca_attack=float(vca_attack),
                    vca_decay=float(vca_decay),
                    vca_sustain=float(vca_sustain),
                    vca_release=float(vca_release),
                    lfo_rate=float(lfo_rate),
                    lfo_depth=float(lfo_depth),
                    lfo_shape=lfo_shape,
                    lfo_target=lfo_target,
                    delay_time=float(delay_time),
                    delay_feedback=float(delay_feedback),
                    volume=float(volume),
                )
                if compressor_enabled:
                    return cls._apply_master_compressor(rust_samples)
                return rust_samples
            except Exception:
                pass  # Bezpieczny fallback do czystego Pythona
            
        # 1. Generacja przebiegu LFO
        lfo_signal = generate_lfo_signal(num_samples, sample_rate, lfo_rate, lfo_shape, lfo_depth)
        
        # 2. Generacja obwiedni VCF i VCA
        vcf_envelope = generate_adsr_envelope(num_samples, sample_rate, vcf_attack, vcf_decay, vcf_sustain, vcf_release)
        vca_envelope = generate_adsr_envelope(num_samples, sample_rate, vca_attack, vca_decay, vca_sustain, vca_release)
        
        # Obliczenie częstotliwości bazowych dla oscylatorów
        freq1_base = frequency * (2.0 ** vco1_octave) * (2.0 ** (vco1_detune / 1200.0))
        freq2_base = frequency * (2.0 ** vco2_octave) * (2.0 ** (vco2_detune / 1200.0))
        
        raw_samples = [0.0] * num_samples
        
        # 3. Mieszanie oscylatorów VCO 1 + VCO 2 + Noise z modulacją LFO
        for i in range(num_samples):
            t = i / sample_rate
            lfo_mod = lfo_signal[i]
            
            # Modulacja wysokości (Vibrato)
            f1 = freq1_base * (1.0 + lfo_mod * 0.05) if lfo_target == "pitch" else freq1_base
            f2 = freq2_base * (1.0 + lfo_mod * 0.05) if lfo_target == "pitch" else freq2_base
            
            s1 = cls._osc_sample(vco1_wave, f1, t) * vco1_vol
            s2 = cls._osc_sample(vco2_wave, f2, t) * vco2_vol
            s_noise = (math.sin(t * 9876.54) * 12345.67) % 2.0 - 1.0 if noise_level > 0.001 else 0.0
            
            # Balans miksu VCO1 / VCO2
            osc_mixed = (1.0 - vco_mix) * s1 + vco_mix * s2 + noise_level * s_noise
            raw_samples[i] = osc_mixed
            
        # 4. Modulacja odcięcia filtra VCF przez LFO
        dynamic_cutoff = filter_cutoff
        if lfo_target == "cutoff":
            # Wzbogacamy obwiednię o modulację LFO
            vcf_envelope_mod = [max(0.0, vcf_envelope[i] + lfo_signal[i] * 0.5) for i in range(num_samples)]
        else:
            vcf_envelope_mod = vcf_envelope
            
        # 5. Filtracja rezonansowa (VCF SVF)
        filtered_samples = apply_state_variable_filter(
            raw_samples,
            sample_rate=sample_rate,
            filter_type=filter_type,
            cutoff_hz=dynamic_cutoff,
            resonance=filter_resonance,
            filter_env=vcf_envelope_mod,
            env_amount=filter_env_amount,
            drive=filter_drive
        )
        
        # 6. Aplikacja obwiedni amplitudy (VCA) i modulacji Tremolo
        out_samples = [0.0] * num_samples
        for i in range(num_samples):
            amp_mod = max(0.0, 1.0 + lfo_signal[i]) if lfo_target == "amp" else 1.0
            out_samples[i] = filtered_samples[i] * vca_envelope[i] * amp_mod * volume
            
        # 7. Efekt Delay / Echo
        if delay_time > 0.005 and delay_feedback > 0.01:
            out_samples = apply_subtractive_synth_delay(out_samples, sample_rate, delay_time, delay_feedback)
            
        # 8. Kompresor i Soft Limiter
        if compressor_enabled:
            out_samples = apply_chime_compressor(out_samples, threshold=0.6, ratio=4.0)
            
        return out_samples

def generate_wav_bytes(
    frequency: float,
    duration: float,
    volume: float = 0.5,
    sample_rate: int = 44100,
    wave_type: str = "sine",
    attack_time: float = 0.008,
    decay_mult: float = 1.0,
    compressor_enabled: bool = True
) -> bytes:
    """
    Generuje surowe bajty pliku WAV (PCM 16-bit, Mono) dla określonej częstotliwości i czasu z kompresją dynamiczną i obwiednią ADSR.
    Wspiera dzwony fizyczne, proste oscylatory oraz zaawansowane presety syntezatora subtraktywnego.
    """
    data = bytearray()
    
    if wave_type in SYNTH_PRESETS:
        p = SYNTH_PRESETS[wave_type]
        raw_samples = SubtractiveSynthVoice.synthesize_samples(
            frequency=frequency if frequency > 0 else p.get("freq", 440.0),
            duration=duration if duration > 0 else p.get("dur", 1.5),
            sample_rate=sample_rate,
            vco1_wave=p.get("vco1_wave", "sawtooth"),
            vco1_octave=p.get("vco1_octave", 0),
            vco1_detune=p.get("vco1_detune", 0.0),
            vco1_vol=p.get("vco1_vol", 0.8),
            vco2_wave=p.get("vco2_wave", "square"),
            vco2_octave=p.get("vco2_octave", 0),
            vco2_detune=p.get("vco2_detune", 0.0),
            vco2_vol=p.get("vco2_vol", 0.7),
            vco_mix=p.get("vco_mix", 0.5),
            noise_level=p.get("noise_level", 0.02),
            filter_type=p.get("filter_type", "lowpass"),
            filter_cutoff=p.get("filter_cutoff", 2800.0),
            filter_resonance=p.get("filter_resonance", 2.2),
            filter_drive=p.get("filter_drive", 1.3),
            filter_env_amount=p.get("filter_env_amount", 0.65),
            vcf_attack=p.get("vcf_attack", 0.015),
            vcf_decay=p.get("vcf_decay", 0.35),
            vcf_sustain=p.get("vcf_sustain", 0.25),
            vcf_release=p.get("vcf_release", 0.4),
            vca_attack=p.get("vca_attack", 0.008),
            vca_decay=p.get("vca_decay", 0.4),
            vca_sustain=p.get("vca_sustain", 0.5),
            vca_release=p.get("vca_release", 0.6),
            lfo_rate=p.get("lfo_rate", 4.5),
            lfo_depth=p.get("lfo_depth", 0.15),
            lfo_shape=p.get("lfo_shape", "sine"),
            lfo_target=p.get("lfo_target", "cutoff"),
            delay_time=p.get("delay_time", 0.28),
            delay_feedback=p.get("delay_feedback", 0.35),
            compressor_enabled=compressor_enabled,
            volume=volume
        )
        for val_sample in raw_samples:
            value = int(val_sample * 32767)
            value = max(-32768, min(32767, value))
            data.extend(struct.pack('<h', value))
            
    elif wave_type in ["big_ben", "grandfather_clock", "horror_bell"]:
        bell_kind = "big_ben" if wave_type == "big_ben" else ("horror" if wave_type == "horror_bell" else "standard")
        raw_samples = generate_bell_samples(frequency, duration, sample_rate, bell_kind, attack_time=attack_time, decay_mult=decay_mult, compressor_enabled=compressor_enabled)
        processed_samples = apply_spooky_echo(raw_samples, sample_rate)
        
        for val_sample in processed_samples:
            value = int(volume * val_sample * 32767)
            value = max(-32768, min(32767, value))
            data.extend(struct.pack('<h', value))
    else:
        num_samples = int(sample_rate * duration)
        raw_samples = [0.0] * num_samples
        for i in range(num_samples):
            t = i / sample_rate
            
            if wave_type == "sine":
                val_sample = math.sin(2 * math.pi * frequency * t)
            elif wave_type == "square":
                val_sample = 1.0 if math.sin(2 * math.pi * frequency * t) >= 0 else -1.0
            elif wave_type == "sawtooth":
                val_sample = 2.0 * (t * frequency - math.floor(0.5 + t * frequency))
            else:  # triangle
                val_sample = 2.0 * abs(2.0 * (t * frequency - math.floor(0.5 + t * frequency))) - 1.0
            raw_samples[i] = val_sample
            
        raw_samples = apply_chime_envelope(raw_samples, sample_rate, attack_time=attack_time, decay_mult=decay_mult)
        if compressor_enabled:
            raw_samples = apply_chime_compressor(raw_samples, threshold=0.55, ratio=4.5)
            
        for val_sample in raw_samples:
            value = int(volume * val_sample * 32767)
            value = max(-32768, min(32767, value))
            data.extend(struct.pack('<h', value))
            
    # Tworzenie standardowego nagłówka WAV (RIFF/WAVE fmt)
    header = bytearray(44)
    header[0:4] = b'RIFF'
    file_size = 36 + len(data)
    header[4:8] = struct.pack('<I', file_size)
    header[8:12] = b'WAVE'
    header[12:16] = b'fmt '
    header[16:20] = struct.pack('<I', 16)  # Rozmiar subchunku fmt (16 dla PCM)
    header[20:22] = struct.pack('<H', 1)   # AudioFormat (1 = PCM)
    header[22:24] = struct.pack('<H', 1)   # Liczba kanałów (1 = Mono)
    header[24:28] = struct.pack('<I', sample_rate)
    byte_rate = sample_rate * 2            # SampleRate * NumChannels * BitsPerSample/8
    header[28:32] = struct.pack('<I', byte_rate)
    header[32:34] = struct.pack('<H', 2)   # BlockAlign
    header[34:36] = struct.pack('<H', 16)  # BitsPerSample
    header[36:40] = b'data'
    header[40:44] = struct.pack('<I', len(data))
    
    return bytes(header + data)

def generate_repeated_wav_bytes(frequency: float, duration: float, volume: float = 0.5, sample_rate: int = 44100, wave_type: str = "sine", repeatability: int = 1) -> bytes:
    """Generuje połączone bajty pliku WAV zawierające dźwięk powtórzony N razy."""
    single_wav = generate_wav_bytes(frequency, duration, volume, sample_rate=sample_rate, wave_type=wave_type)
    if repeatability <= 1:
        return single_wav
        
    raw_pcm = single_wav[44:]
    repeated_pcm = raw_pcm * repeatability
    
    header = bytearray(44)
    header[0:4] = b'RIFF'
    file_size = 36 + len(repeated_pcm)
    header[4:8] = struct.pack('<I', file_size)
    header[8:12] = b'WAVE'
    header[12:16] = b'fmt '
    header[16:20] = struct.pack('<I', 16)
    header[20:22] = struct.pack('<H', 1)
    header[22:24] = struct.pack('<H', 1)
    header[24:28] = struct.pack('<I', sample_rate)
    byte_rate = sample_rate * 2
    header[28:32] = struct.pack('<I', byte_rate)
    header[32:34] = struct.pack('<H', 2)
    header[34:36] = struct.pack('<H', 16)
    header[36:40] = b'data'
    header[40:44] = struct.pack('<I', len(repeated_pcm))
    
    return bytes(header + repeated_pcm)

_AUDIO_PLAYBACK_PLAYER = None
_AUDIO_PLAYBACK_PLAYER_CHECKED = False

def play_sound_async(frequency: float, duration: float, volume: float = 0.5, wave_type: str = "sine", repeatability: int = 1) -> None:
    """Uruchamia odtwarzanie dźwięku w osobnym wątku, aby nie blokować GUI."""
    if getattr(KurantSoundResonator, "suspend_gl", False):
        return
    def worker():
        try:
            wav_data = generate_repeated_wav_bytes(frequency, duration, volume, wave_type=wave_type, repeatability=repeatability)
            
            # 1. Próba na systemie Windows (winsound — bezpieczne natywnie w wątkach Pythona 3.12+)
            if sys.platform == 'win32':
                try:
                    import winsound
                    winsound.PlaySound(wav_data, winsound.SND_MEMORY)
                    return
                except Exception as e:
                    logging.warning(f"Odtwarzanie winsound nie powiodło się: {e}")

            # 2. Próba za pomocą simpleaudio (tylko gdy bezpieczne ABI — w Pythonie 3.12+
            # _simpleaudio.pyd woła PyMem_Free bez GIL z wątku C, co powoduje 0xC0000005)
            if _OPTIONAL_DEPENDENCIES.get('simpleaudio') and sys.version_info < (3, 12):
                try:
                    import simpleaudio as sa
                    raw_pcm = wav_data[44:]
                    play_obj = sa.play_buffer(raw_pcm, 1, 2, 44100)
                    play_obj.wait_done()
                    return
                except Exception as e:
                    logging.warning(f"Odtwarzanie simpleaudio nie powiodło się: {e}")

            # 3. Próba na systemie Linux/Mac (aplay, paplay, pw-play, play, afplay)
            if sys.platform != 'win32':
                global _AUDIO_PLAYBACK_PLAYER, _AUDIO_PLAYBACK_PLAYER_CHECKED
                if not _AUDIO_PLAYBACK_PLAYER_CHECKED:
                    for player in ['aplay', 'paplay', 'pw-play', 'play', 'afplay']:
                        if shutil.which(player):
                            _AUDIO_PLAYBACK_PLAYER = player
                            break
                    _AUDIO_PLAYBACK_PLAYER_CHECKED = True
                
                if _AUDIO_PLAYBACK_PLAYER:
                    played = False
                    
                    # afplay (macOS) nie wspiera stdin — zachowujemy tempfile jako fallback
                    if _AUDIO_PLAYBACK_PLAYER == 'afplay':
                        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_f:
                            tmp_f.write(wav_data)
                            tmp_path = tmp_f.name
                        try:
                            subprocess.run([_AUDIO_PLAYBACK_PLAYER, tmp_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            played = True
                        except Exception as e:
                            logging.warning(f"Błąd odtwarzacza systemowego {_AUDIO_PLAYBACK_PLAYER}: {e}")
                        finally:
                            try:
                                os.remove(tmp_path)
                            except OSError:
                                pass
                    else:
                        # Streaming przez stdin pipe — eliminuje zapis tymczasowych plików .wav na dysk
                        try:
                            proc = subprocess.Popen(
                                [_AUDIO_PLAYBACK_PLAYER, "-"],
                                stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL
                            )
                            proc.communicate(input=wav_data)
                            played = (proc.returncode == 0)
                        except Exception as e:
                            logging.warning(f"Błąd odtwarzacza systemowego {_AUDIO_PLAYBACK_PLAYER} (stdin pipe): {e}")
                    
                    if played:
                        return
            
            # 4. Ostateczny fallback - systemowy beep
            global _AUDIO_BACKEND_WARNED
            if not _AUDIO_BACKEND_WARNED:
                logging.warning("[AUDIO] No playback backend available. Falling back to system beep. This warning will not be repeated.")
                _AUDIO_BACKEND_WARNED = True
            if sys.platform == 'win32':
                import winsound
                winsound.Beep(int(frequency), int(duration * 1000))
            else:
                sys.stdout.write('\a')
                sys.stdout.flush()
        except Exception as ex:
            logging.error(f"Błąd krytyczny w wątku odtwarzacza audio: {ex}")

    threading.Thread(target=worker, daemon=True).start()

def is_quiet_hours_active(config) -> bool:
    """Sprawdza, czy aktualnie obowiązuje cisza nocna."""
    if not config or not config.get("quiet_hours_enabled", True):
        return False
        
    start_str = config.get("quiet_hours_start", "22:00")
    end_str = config.get("quiet_hours_end", "07:00")
    
    try:
        sh, sm = map(int, start_str.split(":"))
        eh, em = map(int, end_str.split(":"))
        
        now = datetime.datetime.now().time()
        start_time = datetime.time(sh, sm)
        end_time = datetime.time(eh, em)
        
        if start_time <= end_time:
            # Zakres w obrębie jednego dnia
            return start_time <= now <= end_time
        else:
            # Zakres zawija się przez północ
            return now >= start_time or now <= end_time
    except Exception as e:
        logging.error(f"Błąd sprawdzania ciszy nocnej: {e}")
        return False

class KurantSoundResonator:
    """
    Zarządza predefiniowanymi profilami dźwiękowymi "kurantu" Veritas.
    Integruje fizyczne modele dzwonów zegarowych oraz zaawansowane presety syntezatora subtraktywnego.
    """
    config = None
    suspend_gl = False
    PRESETS = {
        # Klasyczne dzwony i rezonatory fizyczne
        "sovereign_chime": {"name": "🔔 Sovereign Chime (Dzwon Klasyczny)", "freq": 880.0, "dur": 1.2, "vol": 0.5, "type": "sine"},
        "resonance_pulse": {"name": "💫 Resonance Pulse (Puls Rezonansowy)", "freq": 110.0, "dur": 1.5, "vol": 0.7, "type": "sine"},
        "axiom_beep": {"name": "📟 Axiom Beep (Konsola Kwantowa)", "freq": 1800.0, "dur": 0.15, "vol": 0.4, "type": "triangle"},
        "error_buzz": {"name": "⚠️ Error Buzz (Brzęczyk Ostrzegawczy)", "freq": 90.0, "dur": 0.5, "vol": 0.6, "type": "square"},
        "big_ben": {"name": "🕰️ Big Ben (Dzwon Wieżowy Westminster)", "freq": 164.81, "dur": 3.0, "vol": 0.6, "type": "big_ben"},
        "grandfather_clock": {"name": "⏳ Grandfather Clock (Zegar Wahadłowy)", "freq": 220.0, "dur": 2.5, "vol": 0.6, "type": "grandfather_clock"},
        "horror_bell": {"name": "🕯️ Horror Bell (Mroczny Dzwon Katedralny)", "freq": 82.41, "dur": 4.0, "vol": 0.7, "type": "horror_bell"},
        # Nowoczesne presety syntezatora subtraktywnego
        "synth_sovereign_lead": {"name": "🎛️ Synth: Sovereign Lead (Analog Warm)", "freq": 440.0, "dur": 1.8, "vol": 0.7, "type": "synth_sovereign_lead"},
        "synth_cyberpunk_bass": {"name": "⚡ Synth: Cyberpunk Bass (Acid Pluck)", "freq": 110.0, "dur": 1.0, "vol": 0.8, "type": "synth_cyberpunk_bass"},
        "synth_crystal_bell": {"name": "💎 Synth: Crystal Glass Bell (Ethereal FM)", "freq": 880.0, "dur": 2.8, "vol": 0.65, "type": "synth_crystal_bell"},
        "synth_analog_pad": {"name": "🌌 Synth: Cosmic Ambient Pad (Slow Sweep)", "freq": 330.0, "dur": 3.2, "vol": 0.7, "type": "synth_analog_pad"},
        "synth_chiptune_arp": {"name": "👾 Synth: 8-Bit Chiptune (Retro Pulse)", "freq": 587.33, "dur": 0.8, "vol": 0.75, "type": "synth_chiptune_arp"},
        "synth_temple_bowl": {"name": "🧘 Synth: Temple Singing Bowl (Meditative)", "freq": 216.0, "dur": 4.0, "vol": 0.7, "type": "synth_temple_bowl"},
        "synth_westminster_modern": {"name": "🔔 Synth: Westminster Glockenspiel (Carillon)", "freq": 523.25, "dur": 2.5, "vol": 0.7, "type": "synth_westminster_modern"},
        "synth_horror_drone": {"name": "💀 Synth: Horror Drone (Dark Sub-Resonator)", "freq": 65.41, "dur": 3.8, "vol": 0.8, "type": "synth_horror_drone"},
        "synth_custom": {"name": "🛠️ Własny Syntezator (Custom Synth Studio)", "freq": 440.0, "dur": 1.8, "vol": 0.8, "type": "synth_custom"},
        "silence": {"name": "🔇 Brak dźwięku (Cisza)", "freq": 0.0, "dur": 0.0, "vol": 0.0, "type": "sine"}
    }

    @classmethod
    def get_custom_synth_params_from_config(cls, cfg) -> dict:
        """Pobiera parametry syntezy z konfiguracji aplikacji."""
        if not cfg:
            return SYNTH_PRESETS.get("synth_sovereign_lead", {}).copy()
            
        return {
            "vco1_wave": cfg.get("kurant_synth_vco1_wave", "sawtooth"),
            "vco1_octave": int(cfg.get("kurant_synth_vco1_octave", 0)),
            "vco1_detune": float(cfg.get("kurant_synth_vco1_detune", -4.0)),
            "vco1_vol": float(cfg.get("kurant_synth_vco1_vol", 80)) / 100.0,
            "vco2_wave": cfg.get("kurant_synth_vco2_wave", "square"),
            "vco2_octave": int(cfg.get("kurant_synth_vco2_octave", 0)),
            "vco2_detune": float(cfg.get("kurant_synth_vco2_detune", 4.0)),
            "vco2_vol": float(cfg.get("kurant_synth_vco2_vol", 70)) / 100.0,
            "vco_mix": float(cfg.get("kurant_synth_vco_mix", 50)) / 100.0,
            "noise_level": float(cfg.get("kurant_synth_noise_level", 2)) / 100.0,
            "filter_type": cfg.get("kurant_synth_filter_type", "lowpass"),
            "filter_cutoff": float(cfg.get("kurant_synth_filter_cutoff", 2800)),
            "filter_resonance": float(cfg.get("kurant_synth_filter_resonance", 2.2)),
            "filter_drive": float(cfg.get("kurant_synth_filter_drive", 1.3)),
            "filter_env_amount": float(cfg.get("kurant_synth_filter_env_amount", 65)) / 100.0,
            "vcf_attack": float(cfg.get("kurant_synth_vcf_attack", 15)) / 1000.0,
            "vcf_decay": float(cfg.get("kurant_synth_vcf_decay", 350)) / 1000.0,
            "vcf_sustain": float(cfg.get("kurant_synth_vcf_sustain", 25)) / 100.0,
            "vcf_release": float(cfg.get("kurant_synth_vcf_release", 400)) / 1000.0,
            "vca_attack": float(cfg.get("kurant_synth_vca_attack", 8)) / 1000.0,
            "vca_decay": float(cfg.get("kurant_synth_vca_decay", 400)) / 1000.0,
            "vca_sustain": float(cfg.get("kurant_synth_vca_sustain", 50)) / 100.0,
            "vca_release": float(cfg.get("kurant_synth_vca_release", 600)) / 1000.0,
            "lfo_shape": cfg.get("kurant_synth_lfo_shape", "sine"),
            "lfo_rate": float(cfg.get("kurant_synth_lfo_rate", 4.5)),
            "lfo_depth": float(cfg.get("kurant_synth_lfo_depth", 15)) / 100.0,
            "lfo_target": cfg.get("kurant_synth_lfo_target", "cutoff"),
            "delay_time": float(cfg.get("kurant_synth_delay_time", 280)) / 1000.0,
            "delay_feedback": float(cfg.get("kurant_synth_delay_feedback", 35)) / 100.0,
            "freq": float(cfg.get("kurant_synth_base_freq", 440.0)),
            "dur": float(cfg.get("kurant_synth_duration", 1.8)),
        }

    @classmethod
    def play_custom_synth(cls, synth_dict: dict, repeatability: int = 1, volume_factor: float = 1.0) -> None:
        """Odtwarza na żywo niestandardowy dźwięk ze słownika parametrów syntezatora."""
        if getattr(cls, "suspend_gl", False):
            return
        if cls.config and is_quiet_hours_active(cls.config):
            logging.info("Quiet hours active. Silencing custom synth playback.")
            return

        KurantSoundResonator.last_play_time = time.time()
        
        def worker():
            try:
                freq = float(synth_dict.get("freq", 440.0))
                dur = float(synth_dict.get("dur", 1.5))
                raw_samples = SubtractiveSynthVoice.synthesize_samples(
                    frequency=freq,
                    duration=dur,
                    vco1_wave=synth_dict.get("vco1_wave", "sawtooth"),
                    vco1_octave=int(synth_dict.get("vco1_octave", 0)),
                    vco1_detune=float(synth_dict.get("vco1_detune", 0.0)),
                    vco1_vol=float(synth_dict.get("vco1_vol", 0.8)),
                    vco2_wave=synth_dict.get("vco2_wave", "square"),
                    vco2_octave=int(synth_dict.get("vco2_octave", 0)),
                    vco2_detune=float(synth_dict.get("vco2_detune", 0.0)),
                    vco2_vol=float(synth_dict.get("vco2_vol", 0.7)),
                    vco_mix=float(synth_dict.get("vco_mix", 0.5)),
                    noise_level=float(synth_dict.get("noise_level", 0.02)),
                    filter_type=synth_dict.get("filter_type", "lowpass"),
                    filter_cutoff=float(synth_dict.get("filter_cutoff", 2800.0)),
                    filter_resonance=float(synth_dict.get("filter_resonance", 2.2)),
                    filter_drive=float(synth_dict.get("filter_drive", 1.3)),
                    filter_env_amount=float(synth_dict.get("filter_env_amount", 0.65)),
                    vcf_attack=float(synth_dict.get("vcf_attack", 0.015)),
                    vcf_decay=float(synth_dict.get("vcf_decay", 0.35)),
                    vcf_sustain=float(synth_dict.get("vcf_sustain", 0.25)),
                    vcf_release=float(synth_dict.get("vcf_release", 0.4)),
                    vca_attack=float(synth_dict.get("vca_attack", 0.008)),
                    vca_decay=float(synth_dict.get("vca_decay", 0.4)),
                    vca_sustain=float(synth_dict.get("vca_sustain", 0.5)),
                    vca_release=float(synth_dict.get("vca_release", 0.6)),
                    lfo_rate=float(synth_dict.get("lfo_rate", 4.5)),
                    lfo_depth=float(synth_dict.get("lfo_depth", 0.15)),
                    lfo_shape=synth_dict.get("lfo_shape", "sine"),
                    lfo_target=synth_dict.get("lfo_target", "cutoff"),
                    delay_time=float(synth_dict.get("delay_time", 0.28)),
                    delay_feedback=float(synth_dict.get("delay_feedback", 0.35)),
                    compressor_enabled=True,
                    volume=0.8 * volume_factor
                )
                
                # Pakowanie do WAV
                pcm_data = bytearray()
                for s in raw_samples:
                    v = int(s * 32767)
                    v = max(-32768, min(32767, v))
                    pcm_data.extend(struct.pack('<h', v))
                    
                repeated_pcm = pcm_data * max(1, repeatability)
                header = bytearray(44)
                header[0:4] = b'RIFF'
                header[4:8] = struct.pack('<I', 36 + len(repeated_pcm))
                header[8:12] = b'WAVE'
                header[12:16] = b'fmt '
                header[16:20] = struct.pack('<I', 16)
                header[20:22] = struct.pack('<H', 1)
                header[22:24] = struct.pack('<H', 1)
                header[24:28] = struct.pack('<I', 44100)
                header[28:32] = struct.pack('<I', 44100 * 2)
                header[32:34] = struct.pack('<H', 2)
                header[34:36] = struct.pack('<H', 16)
                header[36:40] = b'data'
                header[40:44] = struct.pack('<I', len(repeated_pcm))
                
                wav_bytes = bytes(header + repeated_pcm)
                
                # Odtwarzanie WAV przez standardowy backend
                if sys.platform == 'win32':
                    import winsound
                    winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)
                else:
                    global _AUDIO_PLAYBACK_PLAYER, _AUDIO_PLAYBACK_PLAYER_CHECKED
                    if not _AUDIO_PLAYBACK_PLAYER_CHECKED:
                        for player in ['aplay', 'paplay', 'pw-play', 'play', 'afplay']:
                            if shutil.which(player):
                                _AUDIO_PLAYBACK_PLAYER = player
                                break
                        _AUDIO_PLAYBACK_PLAYER_CHECKED = True
                    if _AUDIO_PLAYBACK_PLAYER:
                        if _AUDIO_PLAYBACK_PLAYER == 'afplay':
                            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_f:
                                tmp_f.write(wav_bytes)
                                tmp_path = tmp_f.name
                            try:
                                subprocess.run([_AUDIO_PLAYBACK_PLAYER, tmp_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            finally:
                                try: os.remove(tmp_path)
                                except OSError: pass
                        else:
                            proc = subprocess.Popen([_AUDIO_PLAYBACK_PLAYER, "-"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            proc.communicate(input=wav_bytes)
            except Exception as e:
                logging.error(f"Błąd odtwarzania custom synth: {e}")

        threading.Thread(target=worker, daemon=True).start()

    @classmethod
    def play_preset(cls, preset_key: str, repeatability: int = 1, volume_factor: float = 1.0) -> None:
        """Odtwarza wybrany preset dźwiękowy z zadaną powtarzalnością."""
        if getattr(cls, "suspend_gl", False):
            return
        if cls.config and is_quiet_hours_active(cls.config):
            logging.info(f"Quiet hours active. Silencing preset playback for '{preset_key}'")
            return
            
        if preset_key not in cls.PRESETS or preset_key == "silence":
            return

        if preset_key == "synth_custom":
            params = cls.get_custom_synth_params_from_config(cls.config)
            cls.play_custom_synth(params, repeatability=repeatability, volume_factor=volume_factor)
            return
        
        cfg = cls.PRESETS[preset_key]
        KurantSoundResonator.last_play_time = time.time()
        play_sound_async(
            frequency=cfg["freq"],
            duration=cfg["dur"],
            volume=cfg["vol"] * volume_factor,
            wave_type=cfg["type"],
            repeatability=repeatability
        )

    @classmethod
    def play_chain_sound(cls, chain: str, volume_factor: float = 1.0) -> None:
        """
        Odtwarza skonfigurowany dźwięk dla wskazanego łańcucha:
        - 'a' / 'blake2b': XTB (L1-A, Blake2b)
        - 'b' / 'core': Bitcoin Core SHA-256d (L1-B)
        Obsługuje wbudowane presety oraz zewnętrzne pliki audio .wav i .mp3.
        """
        cfg = cls.config
        if getattr(cls, "suspend_gl", False):
            logging.info("[Kurant Chain Sound] AMD/GL: skip playback")
            return
        if not cfg:
            return

        c_key = "a" if str(chain).lower() in ["a", "blake2b", "l1-a", "l1_a"] else "b"
        enabled = bool(cfg.get(f"kurant_chain_{c_key}_enabled", True))
        if not enabled:
            return

        src_type = str(cfg.get(f"kurant_chain_{c_key}_source_type", "preset"))
        ch_vol_pct = int(cfg.get(f"kurant_chain_{c_key}_volume", 80))
        eff_vol = (ch_vol_pct / 100.0) * volume_factor

        if src_type == "file":
            fpath = str(cfg.get(f"kurant_chain_{c_key}_file_path", "")).strip()
            if fpath and os.path.isfile(fpath):
                if play_audio_file(fpath, volume_factor=eff_vol):
                    return
            logging.info(f"[Kurant Chain Sound] Plik '{fpath}' niedostępny, używam presetu awaryjnego.")

        preset_k = str(cfg.get(
            f"kurant_chain_{c_key}_preset",
            "synth_cyberpunk_bass" if c_key == "a" else "sovereign_chime"
        ))
        cls.play_preset(preset_k, repeatability=1, volume_factor=eff_vol)


def play_audio_file(file_path: str, volume_factor: float = 1.0) -> bool:
    """
    Asynchronicznie odtwarza zewnętrzny plik audio (.wav lub .mp3) z uwzględnieniem
    regulacji głośności, ciszy nocnej i wieloplatformowych backendów audio.
    Zwraca True, jeśli plik istnieje, jest obsługiwany i uruchomiono proces odtwarzania.
    """
    if getattr(KurantSoundResonator, "suspend_gl", False):
        logging.info("[Audio File] AMD/GL: skip playback")
        return False
    if not file_path or not os.path.isfile(file_path):
        logging.warning(f"[Audio File] Plik nie istnieje lub brak ścieżki: '{file_path}'")
        return False

    ext = os.path.splitext(file_path)[1].lower()
    if ext not in [".wav", ".wave", ".mp3"]:
        logging.warning(f"[Audio File] Nieobsługiwany format pliku audio ({ext}): '{file_path}'")
        return False

    if KurantSoundResonator.config and is_quiet_hours_active(KurantSoundResonator.config):
        logging.info(f"Quiet hours active. Wyciszam odtwarzanie pliku: '{file_path}'")
        return False

    KurantSoundResonator.last_play_time = time.time()
    vol_pct = max(0, min(100, int(volume_factor * 100)))

    def worker():
        try:
            if sys.platform == 'win32':
                if ext in [".wav", ".wave"]:
                    import winsound
                    winsound.PlaySound(file_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                else:
                    import ctypes
                    alias = f"veritas_media_{int(time.time()*1000)}"
                    winmm = ctypes.windll.winmm
                    mci_open = f'open "{file_path}" type mpegvideo alias {alias}'
                    winmm.mciSendStringW(mci_open, None, 0, None)
                    mci_vol = f'setaudio {alias} volume to {int(vol_pct * 10)}'
                    winmm.mciSendStringW(mci_vol, None, 0, None)
                    winmm.mciSendStringW(f'play {alias}', None, 0, None)
            elif sys.platform == 'darwin':
                cmd = ["afplay", file_path, "-v", str(max(0.0, min(1.0, volume_factor)))]
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                # Linux (mpv, ffplay, paplay, pw-play, aplay, cvlc)
                player_found = False
                if shutil.which("mpv"):
                    subprocess.run(["mpv", "--no-video", f"--volume={vol_pct}", file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    player_found = True
                elif shutil.which("ffplay"):
                    subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", str(vol_pct), file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    player_found = True
                elif ext in [".wav", ".wave"] and shutil.which("paplay"):
                    pa_vol = int((vol_pct / 100.0) * 65536)
                    subprocess.run(["paplay", f"--volume={pa_vol}", file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    player_found = True
                elif ext in [".wav", ".wave"] and shutil.which("pw-play"):
                    subprocess.run(["pw-play", f"--volume={volume_factor:.2f}", file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    player_found = True
                elif ext in [".wav", ".wave"] and shutil.which("aplay"):
                    subprocess.run(["aplay", "-q", file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    player_found = True
                elif shutil.which("cvlc"):
                    subprocess.run(["cvlc", "--play-and-exit", file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    player_found = True

                if not player_found:
                    logging.warning(f"[Audio File] Brak dostępnego odtwarzacza CLI dla: '{file_path}'")
        except Exception as e:
            logging.error(f"[Audio File] Błąd odtwarzania pliku audio '{file_path}': {e}")

    threading.Thread(target=worker, daemon=True).start()
    return True

class ChimeScheduler(threading.Thread):
    """
    Wątek działający w tle, odpowiedzialny za cykliczne bicie zegara (Kurantu).
    Uruchamia odtwarzanie wybranego dźwięku na podstawie konfiguracji.
    """
    def __init__(self, config_manager, block_height_fn=None):
        super().__init__(daemon=True)
        self.config = config_manager
        KurantSoundResonator.config = config_manager
        self.block_height_fn = block_height_fn
        self.running = True
        self.last_played_minute = None
        self.last_interval_play_time = time.time()
        self.last_played_block = None
        # FIX: time.sleep(5) blokował natychmiastowe zamknięcie wątku po stop() —
        # do 5s opóźnienia przy zamykaniu aplikacji. threading.Event().wait(timeout)
        # zachowuje się jak sleep, ale przerywa się od razu, gdy stop() ustawi event.
        self._stop_event = threading.Event()
        
    def run(self):
        logging.info("Kurant Scheduler Thread started.")
        while self.running:
            try:
                # Krótki sen, aby móc szybko zareagować na zatrzymanie wątku
                if self._stop_event.wait(timeout=5):
                    break
                
                if not self.config.get("kurant_scheduler_enabled", False):
                    continue
                    
                preset = self.config.get("kurant_scheduler_preset", "big_ben")
                repeat_count = self.config.get("kurant_repeat_count", 1)
                vol_pct = self.config.get("kurant_volume", 80)
                
                # --- 1. Sprawdzenie warunków blokowych ---
                if self.block_height_fn:
                    try:
                        current_block = self.block_height_fn()
                        if isinstance(current_block, int) and current_block > 0:
                            if current_block != self.last_played_block:
                                target_block = self.config.get("kurant_scheduler_target_block", 0)
                                block_interval = self.config.get("kurant_scheduler_block_interval", 0)
                                
                                trigger_block = False
                                if target_block > 0 and current_block == target_block:
                                    trigger_block = True
                                elif block_interval > 0 and (current_block % block_interval == 0):
                                    trigger_block = True
                                    
                                if trigger_block:
                                    logging.info(f"ChimeScheduler: block trigger height={current_block} (target: {target_block}, interval: {block_interval})")
                                    self.last_played_block = current_block
                                    KurantSoundResonator.play_preset(preset, repeatability=repeat_count, volume_factor=vol_pct / 100.0)
                            # Zapamiętujemy ostatni blok tak czy siak, by uniknąć wywoływania przy pierwszym starcie
                            if self.last_played_block is None:
                                self.last_played_block = current_block
                    except Exception as block_err:
                        logging.error(f"Error checking block trigger in scheduler: {block_err}")
                
                # --- 2. Sprawdzenie warunków czasowych (harmonogram tygodniowy i tryby) ---
                now = datetime.datetime.now()
                
                # Walidacja dni tygodnia (weekly pattern builder)
                weekdays_str = self.config.get("kurant_scheduler_weekdays", "1,1,1,1,1,1,1")
                active_days = [d == "1" for d in weekdays_str.split(",")]
                current_day_idx = now.weekday()  # 0 = Poniedziałek, 6 = Niedziela
                
                if current_day_idx < len(active_days) and not active_days[current_day_idx]:
                    continue  # Wyłączone bicie czasowe w ten dzień tygodnia!
                
                current_time_str = now.strftime("%Y-%m-%d %H:%M")
                if current_time_str == self.last_played_minute:
                    continue
                    
                mode = self.config.get("kurant_scheduler_mode", "co_godzine")
                should_play = False
                
                if mode == "every_minute":
                    should_play = True
                elif mode == "co_30min":
                    if now.minute in [0, 30]:
                        should_play = True
                elif mode == "co_godzine":
                    if now.minute == 0:
                        should_play = True
                elif mode == "daily":
                    daily_time = self.config.get("kurant_scheduler_daily_time", "12:00")
                    current_hhmm = now.strftime("%H:%M")
                    if current_hhmm == daily_time:
                        should_play = True
                elif mode == "timer":
                    interval = self.config.get("kurant_scheduler_interval_minutes", 15)
                    elapsed = (time.time() - self.last_interval_play_time) / 60.0
                    if elapsed >= interval:
                        should_play = True
                        
                if should_play:
                    logging.info(f"ChimeScheduler: triggering preset '{preset}' (mode: {mode})")
                    self.last_played_minute = current_time_str
                    self.last_interval_play_time = time.time()
                    
                    if now.minute == 0:
                        hr_12 = now.hour % 12
                        chime_repeats = 12 if hr_12 == 0 else hr_12
                    else:
                        chime_repeats = repeat_count
                        
                    def play_strikes():
                        for i in range(chime_repeats):
                            if not self.running:
                                break
                            KurantSoundResonator.play_preset(preset, repeatability=1, volume_factor=vol_pct / 100.0)
                            if i < chime_repeats - 1:
                                time.sleep(1.3)
                                
                    threading.Thread(target=play_strikes, daemon=True).start()
            except Exception as e:
                logging.error(f"Error in ChimeScheduler loop: {e}")
                if self._stop_event.wait(timeout=5):
                    break
                
    def reset_timer(self):
        self.last_interval_play_time = time.time()
        self.last_played_minute = None
        
    def stop(self):
        self.running = False
        self._stop_event.set()
