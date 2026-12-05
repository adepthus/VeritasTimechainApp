# -*- coding: utf-8 -*-
"""
Veritas Timechain — Multi-Source Audio Reactive Engine
======================================================
Magistrala sygnałów (Audio Signal Bus) z crossfaderem / mikserem.

Źródła (domyślne):
  - loopback   : system audio / monitor (WASAPI / Pulse / PipeWire)
  - mic        : mikrofon fizyczny (opcjonalnie)
  - synthetic  : proceduralny fallback / overlay
  - external   : telemetria / injekcja z innych modułów app (przyszłość)
  - app_internal : dźwięki wewnętrzne app (chimes)

Każde źródło ma niezależny gain, enable, własne widmo i poziomy.
Master bus robi ważoną sumę (crossfade) przed ekspozycją uniforms
dla spektrometru / shaderów / HUD.
"""

from __future__ import annotations

import sys
import threading
import time
import atexit
import logging
import platform
import re
import warnings
from typing import Dict, Optional, Any, List
from collections import deque

import numpy as np

try:
    import veritas_core as _vc
    _RUST_CORE_AVAILABLE = True
except ImportError:
    try:
        import os, sys
        _rust_target = os.path.join(os.path.dirname(__file__), "crates", "veritas_core", "target", "release")
        if os.path.exists(_rust_target) and _rust_target not in sys.path:
            sys.path.insert(0, _rust_target)
        import veritas_core as _vc
        _RUST_CORE_AVAILABLE = True
    except Exception:
        _vc = None
        _RUST_CORE_AVAILABLE = False

# Zabezpieczenie przed IndexError w soundcard/pulseaudio.py na systemach bez sys.argv[1]
if len(sys.argv) < 2:
    sys.argv.append("timechain")

try:
    import soundcard as sc
    SOUNDCARD_AVAILABLE = True
except Exception:
    SOUNDCARD_AVAILABLE = False

# FIX: okazjonalny "data discontinuity in recording" jest normalny w desktopowym
# audio soft-realtime i nie powinien zalewać konsoli.
warnings.filterwarnings("ignore", message=".*data discontinuity in recording.*")
try:
    if SOUNDCARD_AVAILABLE and hasattr(sc, "SoundcardRuntimeWarning"):
        warnings.filterwarnings("ignore", category=sc.SoundcardRuntimeWarning)
except Exception:
    pass


# ---------------------------------------------------------------------------
#  Loopback picker — follow the REAL default playback device
# ---------------------------------------------------------------------------
_DEVICE_GENERIC_TOKENS = frozenset({
    "high", "definition", "audio", "device", "devices",
    "speaker", "speakers", "microphone", "mic", "loopback",
    "default", "analog", "digital", "output", "input",
    "the", "and", "of", "for", "wasapi", "mmdevapi",
    "sound", "card", "driver", "controller", "endpoint",
})
_LOOPBACK_PREFER = ("headphone", "headset", "słuchawk", "sluchawk", "earphone", "bluetooth")
_LOOPBACK_DEPRIORITIZE = (
    "hdmi", "display", "monitor", "nvidia",
    "amd high definition", "u24", "intel display",
)
_STEREO_MIX_MARKERS = ("stereo mix", "mieszanka stereo")
_SPEAKER_RECHECK_S = 5.0


def _device_name(obj) -> str:
    return (getattr(obj, "name", None) or "") if obj is not None else ""


def _tokenize_device_name(name: str) -> set:
    tokens = re.findall(r"[a-z0-9]+", (name or "").lower())
    return {t for t in tokens if t not in _DEVICE_GENERIC_TOKENS and len(t) >= 2}


def _name_match_score(loopback_name: str, speaker_name: str) -> int:
    a = (loopback_name or "").lower().strip()
    b = (speaker_name or "").lower().strip()
    if not a or not b:
        return 0
    if a == b:
        return 1000
    if a in b or b in a:
        return 500 + min(len(a), len(b))
    overlap = _tokenize_device_name(a) & _tokenize_device_name(b)
    if len(overlap) >= 2:
        return 100 + 10 * len(overlap)
    return 0


def _loopback_rank_score(name: str) -> int:
    n = (name or "").lower()
    score = 0
    if any(p in n for p in _LOOPBACK_PREFER):
        score += 100
    if any(p in n for p in _LOOPBACK_DEPRIORITIZE):
        score -= 100
    if any(p in n for p in _STEREO_MIX_MARKERS):
        score += 50
    return score


# ---------------------------------------------------------------------------
#  AudioSource — pojedyncze źródło na magistrali
# ---------------------------------------------------------------------------
class AudioSource:
    """Opisuje jedno źródło sygnału na magistrali."""

    __slots__ = (
        "source_id", "name", "enabled", "gain", "solo", "mute",
        "u_bass", "u_mid", "u_treble", "u_beat",
        "u_waveform", "u_spectrum",
        "last_update", "priority",
    )

    def __init__(
        self,
        source_id: str,
        name: str,
        enabled: bool = True,
        gain: float = 1.0,
        priority: int = 0,
    ):
        self.source_id = source_id
        self.name = name
        self.enabled = enabled
        self.gain = float(np.clip(gain, 0.0, 4.0))
        self.solo = False
        self.mute = False
        self.priority = priority

        self.u_bass = 0.0
        self.u_mid = 0.0
        self.u_treble = 0.0
        self.u_beat = 0.0
        self.u_waveform = np.zeros(64, dtype=np.float32)
        self.u_spectrum = np.zeros(32, dtype=np.float32)
        self.last_update = 0.0

    def set_gain(self, gain: float) -> None:
        self.gain = float(np.clip(gain, 0.0, 4.0))

    def is_active(self) -> bool:
        return self.enabled and not self.mute and self.gain > 1e-4

    def apply_frame(
        self,
        bass: float = 0.0,
        mid: float = 0.0,
        treble: float = 0.0,
        beat: float = 0.0,
        waveform: Optional[np.ndarray] = None,
        spectrum: Optional[np.ndarray] = None,
        attack: float = 0.7,
        decay: float = 0.30,
    ) -> None:
        """Aktualizuje stan źródła (natychmiastowy atak, sprężysty decay)."""
        self.u_bass = self.u_bass * (1.0 - attack) + float(bass) * attack
        self.u_mid = self.u_mid * (1.0 - attack) + float(mid) * attack
        self.u_treble = self.u_treble * (1.0 - attack) + float(treble) * attack
        self.u_beat = max(float(beat), max(0.0, self.u_beat - 0.10))

        if waveform is not None and len(waveform) == 64:
            self.u_waveform = waveform.astype(np.float32)
        if spectrum is not None and len(spectrum) == 32:
            sp = spectrum.astype(np.float32)
            self.u_spectrum = np.where(
                sp >= self.u_spectrum,
                sp,
                self.u_spectrum * (1.0 - decay) + sp * decay,
            ).astype(np.float32)
        self.last_update = time.time()

    def decay(self, factor: float = 0.80) -> None:
        """Wygasza źródło gdy brak nowych ramek."""
        self.u_bass *= factor
        self.u_mid *= factor
        self.u_treble *= factor
        self.u_beat = max(0.0, self.u_beat - 0.10)
        self.u_waveform *= factor
        self.u_spectrum = self.u_spectrum * (factor * 0.9)
        self.u_spectrum[self.u_spectrum < 0.005] = 0.0

    def snapshot(self) -> Dict[str, Any]:
        return {
            "id": self.source_id,
            "name": self.name,
            "enabled": self.enabled,
            "gain": self.gain,
            "solo": self.solo,
            "mute": self.mute,
            "bass": float(self.u_bass),
            "mid": float(self.u_mid),
            "treble": float(self.u_treble),
            "beat": float(self.u_beat),
            "last_update": self.last_update,
        }


class AudioCPUProfiler:
    """Mierzy czas wykonywania obliczeń FFT i wskaźnik pominięć w ciszy (Zero-Cost Silence)."""

    def __init__(self):
        self.frames_processed = 0
        self.silent_bypasses = 0
        self.total_fft_time_us = 0.0
        self.last_fft_time_us = 0.0

    def record_silent_frame(self):
        self.frames_processed += 1
        self.silent_bypasses += 1

    def record_active_frame(self, duration_us: float):
        self.frames_processed += 1
        self.total_fft_time_us += duration_us
        self.last_fft_time_us = duration_us

    def get_stats(self) -> Dict[str, Any]:
        active_frames = self.frames_processed - self.silent_bypasses
        avg_time = (self.total_fft_time_us / active_frames) if active_frames > 0 else 0.0
        bypass_pct = (self.silent_bypasses / self.frames_processed * 100.0) if self.frames_processed > 0 else 0.0
        return {
            "frames_processed": self.frames_processed,
            "silent_bypasses": self.silent_bypasses,
            "silent_bypass_percent": round(bypass_pct, 1),
            "avg_fft_time_us": round(avg_time, 2),
            "last_fft_time_us": round(self.last_fft_time_us, 2)
        }


# ---------------------------------------------------------------------------
#  AudioEngine — magistrala + capture + master mix
# ---------------------------------------------------------------------------
class AudioEngine(threading.Thread):
    """
    Multi-source Audio Signal Bus.

    Public API (kompatybilne wstecz + nowe):
      - get_uniforms() / get_raw_spectrum()  → master bus
      - set_source_gain(id, gain)
      - set_source_enabled(id, enabled)
      - inject_signal(...)                   → telemetria / zewnętrzne źródła
      - list_sources()
      - get_source_snapshot(id)
      - get_profiling_stats()                → telemetria wydajnościowa CPU
    """

    DEFAULT_SOURCES = (
        ("loopback", "System / Loopback", True, 1.0, 10),
        ("mic", "Mikrofon", False, 0.0, 5),
        ("synthetic", "Synthetic Overlay", False, 0.35, 1),
        ("external", "Telemetry / External", True, 1.0, 20),
        ("app_internal", "App Internal (chimes etc.)", True, 0.55, 15),
    )

    def __init__(self):
        super().__init__()
        self.daemon = True
        self.running = False
        self._stop_event = threading.Event()
        try:
            atexit.register(self.stop)
        except Exception:
            pass
        self.profiler = AudioCPUProfiler()

        # --- Master uniforms (to co czyta widget / shader) ---
        self.u_bass = 0.0
        self.u_mid = 0.0
        self.u_treble = 0.0
        self.u_beat = 0.0
        self.u_waveform = np.zeros(64, dtype=np.float32)
        self.u_spectrum = np.zeros(32, dtype=np.float32)

        # State AGC / beat (dla primary capture)
        self.bass_avg = 0.1
        self.max_peak_history = 0.1
        self.last_beat_time = 0.0
        self.cooldown = 0.280

        # FFT precalc
        self.samplerate = 44100
        self.buf_len = 512
        self.num_bands = 32
        self.hanning_window = np.hanning(self.buf_len).astype(np.float32)
        self.freqs = np.fft.rfftfreq(self.buf_len, d=1.0 / self.samplerate)

        self.band_matrix = np.zeros((len(self.freqs), self.num_bands), dtype=np.float32)
        log_centers = np.logspace(np.log10(28.0), np.log10(16500.0), self.num_bands)
        for i, fc in enumerate(log_centers):
            bw = fc * 0.28
            f_min, f_max = max(15.0, fc - bw), fc + bw
            idx = (self.freqs >= f_min) & (self.freqs <= f_max)
            eq_tilt = 1.0 + (i / float(self.num_bands)) * 1.5
            if np.any(idx):
                w = np.maximum(0.0, 1.0 - np.abs(self.freqs[idx] - fc) / bw)
                sum_w = np.sum(np.maximum(0.01, w))
                self.band_matrix[idx, i] = (w / sum_w) * eq_tilt
            else:
                closest = np.argmin(np.abs(self.freqs - fc))
                self.band_matrix[closest, i] = eq_tilt

        self.bass_bins = (self.freqs >= 20) & (self.freqs <= 220)
        self.mid_bins = (self.freqs > 220) & (self.freqs <= 3800)
        self.treble_bins = (self.freqs > 3800) & (self.freqs <= 16000)

        self._preview_bass_avg = 0.1
        self._preview_last_beat_time = 0.0
        self._preview_u_beat = 0.0

        self.lock = threading.Lock()

        # --- Multi-source bus ---
        self.sources: Dict[str, AudioSource] = {}
        for sid, name, en, gain, prio in self.DEFAULT_SOURCES:
            self.sources[sid] = AudioSource(sid, name, enabled=en, gain=gain, priority=prio)

        # Crossfade / mix mode: "sum" | "max" | "priority"
        self.mix_mode = "sum"
        # Global master gain
        self.master_gain = 1.0
        # Soft ceiling po mixie (anti-clip)
        self.master_ceiling = 1.0

        # External inject queue (thread-safe, telemetria)
        self._inject_queue: deque = deque(maxlen=64)

        # force_synthetic flag (kompatybilność)
        self.force_synthetic = False

        # Opcjonalny drugi wątek mic
        self._mic_thread: Optional[threading.Thread] = None
        self._mic_running = False

    # ------------------------------------------------------------------
    #  Public control API
    # ------------------------------------------------------------------
    def list_sources(self) -> List[Dict[str, Any]]:
        with self.lock:
            return [s.snapshot() for s in self.sources.values()]

    def get_source_snapshot(self, source_id: str) -> Optional[Dict[str, Any]]:
        with self.lock:
            s = self.sources.get(source_id)
            return s.snapshot() if s else None

    def set_source_gain(self, source_id: str, gain: float) -> bool:
        with self.lock:
            s = self.sources.get(source_id)
            if not s:
                return False
            s.set_gain(gain)
            return True

    def set_source_enabled(self, source_id: str, enabled: bool) -> bool:
        with self.lock:
            s = self.sources.get(source_id)
            if not s:
                return False
            s.enabled = bool(enabled)
            return True

    def set_source_mute(self, source_id: str, mute: bool) -> bool:
        with self.lock:
            s = self.sources.get(source_id)
            if not s:
                return False
            s.mute = bool(mute)
            return True

    def set_source_solo(self, source_id: str, solo: bool) -> bool:
        with self.lock:
            s = self.sources.get(source_id)
            if not s:
                return False
            s.solo = bool(solo)
            return True

    def set_mix_mode(self, mode: str) -> None:
        if mode in ("sum", "max", "priority"):
            self.mix_mode = mode

    def set_master_gain(self, gain: float) -> None:
        self.master_gain = float(np.clip(gain, 0.0, 4.0))

    def register_source(
        self,
        source_id: str,
        name: str,
        enabled: bool = True,
        gain: float = 1.0,
        priority: int = 0,
    ) -> AudioSource:
        """Rejestruje nowe źródło (np. przyszły stream sieciowy)."""
        with self.lock:
            src = AudioSource(source_id, name, enabled=enabled, gain=gain, priority=priority)
            self.sources[source_id] = src
            return src

    def inject_signal(
        self,
        source_id: str = "external",
        *,
        spectrum: Optional[np.ndarray] = None,
        waveform: Optional[np.ndarray] = None,
        bass: Optional[float] = None,
        mid: Optional[float] = None,
        treble: Optional[float] = None,
        beat: Optional[float] = None,
        pcm: Optional[np.ndarray] = None,
        auto_enable: bool = True,
    ) -> bool:
        """
        Telemetry / external injection API.

        Inne moduły app (Nostr, HWI events, chimes, przyszłe streamy)
        mogą pchać ramki sygnału bez blokowania wątku capture.

        Można podać:
          - gotowe spectrum (32) + levels
          - albo surowy PCM (mono float32) → automatyczny FFT
        """
        try:
            self._inject_queue.append(
                {
                    "source_id": source_id,
                    "spectrum": None if spectrum is None else np.asarray(spectrum, dtype=np.float32).copy(),
                    "waveform": None if waveform is None else np.asarray(waveform, dtype=np.float32).copy(),
                    "bass": bass,
                    "mid": mid,
                    "treble": treble,
                    "beat": beat,
                    "pcm": None if pcm is None else np.asarray(pcm, dtype=np.float32).copy(),
                    "auto_enable": auto_enable,
                    "ts": time.time(),
                }
            )
            return True
        except Exception as e:
            logging.debug(f"[Audio Bus] inject_signal failed: {e}")
            return False

    # ------------------------------------------------------------------
    #  Internal: process inject queue + mix bus
    # ------------------------------------------------------------------
    def _drain_inject_queue(self) -> None:
        while self._inject_queue:
            try:
                frame = self._inject_queue.popleft()
            except IndexError:
                break
            sid = frame.get("source_id", "external")
            with self.lock:
                if sid not in self.sources:
                    self.sources[sid] = AudioSource(sid, f"Injected:{sid}", enabled=True, gain=1.0, priority=25)
                src = self.sources[sid]
                if frame.get("auto_enable", True):
                    src.enabled = True

            # PCM → FFT path
            pcm = frame.get("pcm")
            spectrum = frame.get("spectrum")
            waveform = frame.get("waveform")
            bass = frame.get("bass")
            mid = frame.get("mid")
            treble = frame.get("treble")
            beat = frame.get("beat")

            if pcm is not None and (spectrum is None or bass is None):
                try:
                    levels = self._analyze_pcm_block(pcm)
                    spectrum = levels["spectrum"] if spectrum is None else spectrum
                    waveform = levels["waveform"] if waveform is None else waveform
                    bass = levels["bass"] if bass is None else bass
                    mid = levels["mid"] if mid is None else mid
                    treble = levels["treble"] if treble is None else treble
                    beat = levels["beat"] if beat is None else beat
                except Exception as e:
                    logging.debug(f"[Audio Bus] PCM analyze failed: {e}")

            with self.lock:
                src = self.sources.get(sid)
                if src is None:
                    continue
                src.apply_frame(
                    bass=float(bass or 0.0),
                    mid=float(mid or 0.0),
                    treble=float(treble or 0.0),
                    beat=float(beat or 0.0),
                    waveform=waveform,
                    spectrum=spectrum,
                )

    def _analyze_pcm_block(self, mono_data: np.ndarray) -> Dict[str, Any]:
        """Wspólna analiza PCM → spectrum + levels (używana przez capture i inject)."""
        n = len(mono_data)
        if n == 0:
            return {
                "bass": 0.0, "mid": 0.0, "treble": 0.0, "beat": 0.0,
                "waveform": np.zeros(64, dtype=np.float32),
                "spectrum": np.zeros(32, dtype=np.float32),
            }

        if n >= 512:
            audio_buffer = mono_data[-512:].astype(np.float32)
        else:
            audio_buffer = np.zeros(512, dtype=np.float32)
            audio_buffer[-n:] = mono_data

        raw_peak = float(np.max(np.abs(audio_buffer)))
        is_silent = raw_peak < 0.001

        if is_silent:
            if hasattr(self, 'profiler'):
                self.profiler.record_silent_frame()
            return {
                "bass": 0.0, "mid": 0.0, "treble": 0.0, "beat": 0.0,
                "waveform": np.zeros(64, dtype=np.float32),
                "spectrum": np.zeros(32, dtype=np.float32),
            }

        start_t = time.perf_counter()

        if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_analyze_audio_frame"):
            try:
                rust_res = _vc.py_analyze_audio_frame(audio_buffer.tolist(), int(self.samplerate))
                wf = np.array(rust_res["waveform"], dtype=np.float32)
                sp = np.array(rust_res["spectrum"], dtype=np.float32)
                if hasattr(self, 'profiler'):
                    duration_us = (time.perf_counter() - start_t) * 1_000_000.0
                    self.profiler.record_active_frame(duration_us)
                return {
                    "bass": float(rust_res["bass"]),
                    "mid": float(rust_res["mid"]),
                    "treble": float(rust_res["treble"]),
                    "beat": float(rust_res["beat"]),
                    "waveform": wf,
                    "spectrum": sp,
                }
            except Exception:
                pass

        gain = 1.0 / max(raw_peak * 1.05, 0.005)
        norm_factor = min(gain, 8.0)
        normalized_buf = np.clip(audio_buffer * norm_factor, -1.0, 1.0)

        windowed = normalized_buf * self.hanning_window
        fft_complex = np.fft.rfft(windowed)
        fft_mag = np.abs(fft_complex) / 256.0

        bass_energy = float(np.mean(fft_mag[self.bass_bins])) if np.any(self.bass_bins) else 0.0
        mid_energy = float(np.mean(fft_mag[self.mid_bins])) if np.any(self.mid_bins) else 0.0
        treble_energy = float(np.mean(fft_mag[self.treble_bins])) if np.any(self.treble_bins) else 0.0

        bass_val = float(np.clip(bass_energy * 3.5, 0.0, 1.0))
        mid_val = float(np.clip(mid_energy * 4.0, 0.0, 1.0))
        treble_val = float(np.clip(treble_energy * 4.5, 0.0, 1.0))

        recent = normalized_buf[-128:]
        crossings = np.where((recent[:-1] < 0) & (recent[1:] >= 0))[0]
        start_idx = crossings[0] if (len(crossings) > 0 and crossings[0] < 64) else 0
        window_slice = recent[start_idx: start_idx + 64]
        if len(window_slice) == 64:
            waveform_64 = window_slice.astype(np.float32)
        else:
            idx_pts = np.linspace(0, len(recent) - 1, 64)
            waveform_64 = np.interp(idx_pts, np.arange(len(recent)), recent).astype(np.float32)

        band_powers = np.dot(fft_mag, self.band_matrix)
        db = 20.0 * np.log10(np.maximum(band_powers, 1e-5))
        spectrum_hires = np.clip((db + 50.0) / 45.0, 0.0, 1.0).astype(np.float32)

        beat_val = 1.0 if bass_val > 0.55 else 0.0

        if hasattr(self, 'profiler'):
            duration_us = (time.perf_counter() - start_t) * 1_000_000.0
            self.profiler.record_active_frame(duration_us)

        return {
            "bass": bass_val,
            "mid": mid_val,
            "treble": treble_val,
            "beat": beat_val,
            "waveform": waveform_64,
            "spectrum": spectrum_hires,
        }

    def get_profiling_stats(self) -> Dict[str, Any]:
        """Zwraca metryki wydajnościowe CPU silnika audio."""
        if hasattr(self, 'profiler'):
            return self.profiler.get_stats()
        return {}

    # Alias metody dla kompatybilności API
    _process_pcm_frame = _analyze_pcm_block

    def _mix_bus(self) -> None:
        """
        Master mix wszystkich aktywnych źródeł.
        Modes:
          sum      — ważona suma (crossfade / true mix)
          max      — peak hold (najgłośniejsze pasmo wygrywa)
          priority — najwyższy priority aktywnego źródła dominuje
        """
        active: List[AudioSource] = []
        any_solo = False
        for s in self.sources.values():
            if s.solo and s.is_active():
                any_solo = True
                break

        for s in self.sources.values():
            if not s.is_active():
                continue
            if any_solo and not s.solo:
                continue
            active.append(s)

        if not active:
            self.u_bass *= 0.75
            self.u_mid *= 0.75
            self.u_treble *= 0.75
            self.u_beat = max(0.0, self.u_beat - 0.12)
            self.u_waveform *= 0.75
            self.u_spectrum = self.u_spectrum * 0.70
            self.u_spectrum[self.u_spectrum < 0.004] = 0.0
            return

        if self.mix_mode == "priority":
            active.sort(key=lambda x: x.priority, reverse=True)
            top = active[0]
            g = top.gain * self.master_gain
            self.u_bass = float(np.clip(top.u_bass * g, 0.0, self.master_ceiling))
            self.u_mid = float(np.clip(top.u_mid * g, 0.0, self.master_ceiling))
            self.u_treble = float(np.clip(top.u_treble * g, 0.0, self.master_ceiling))
            self.u_beat = float(np.clip(top.u_beat * min(g, 1.5), 0.0, 1.0))
            self.u_waveform = (top.u_waveform * g).astype(np.float32)
            self.u_spectrum = np.clip(top.u_spectrum * g, 0.0, self.master_ceiling).astype(np.float32)
            return

        total_w = sum(s.gain for s in active) or 1.0
        mix_spec = np.zeros(32, dtype=np.float32)
        mix_wave = np.zeros(64, dtype=np.float32)
        mix_bass = mix_mid = mix_treble = mix_beat = 0.0

        if self.mix_mode == "max":
            for s in active:
                g = s.gain
                mix_bass = max(mix_bass, s.u_bass * g)
                mix_mid = max(mix_mid, s.u_mid * g)
                mix_treble = max(mix_treble, s.u_treble * g)
                mix_beat = max(mix_beat, s.u_beat * min(g, 1.5))
                mix_spec = np.maximum(mix_spec, s.u_spectrum * g)
                if s.u_bass * g >= mix_bass * 0.98:
                    mix_wave = s.u_waveform * g
        else:  # "sum"
            for s in active:
                w = s.gain / total_w
                mix_bass += s.u_bass * w
                mix_mid += s.u_mid * w
                mix_treble += s.u_treble * w
                mix_beat = max(mix_beat, s.u_beat * min(s.gain, 1.5))
                mix_spec += s.u_spectrum * w
                mix_wave += s.u_waveform * w

        g_master = self.master_gain
        self.u_bass = float(np.clip(mix_bass * g_master, 0.0, self.master_ceiling))
        self.u_mid = float(np.clip(mix_mid * g_master, 0.0, self.master_ceiling))
        self.u_treble = float(np.clip(mix_treble * g_master, 0.0, self.master_ceiling))
        self.u_beat = float(np.clip(mix_beat, 0.0, 1.0))
        self.u_waveform = np.clip(mix_wave * g_master, -1.0, 1.0).astype(np.float32)
        self.u_spectrum = np.clip(mix_spec * g_master, 0.0, self.master_ceiling).astype(np.float32)

    # ------------------------------------------------------------------
    #  Loopback device selection (follow default OUTPUT, not first HDMI)
    # ------------------------------------------------------------------
    def _default_speaker(self):
        if not SOUNDCARD_AVAILABLE or not hasattr(sc, "default_speaker"):
            return None
        try:
            return sc.default_speaker()
        except Exception as e:
            logging.debug(f"[Audio Engine] default_speaker() failed: {e}")
            return None

    def _try_speaker_as_recorder(self, speaker):
        """Use speaker.recorder only if that API actually exists and opens."""
        if speaker is None or not callable(getattr(speaker, "recorder", None)):
            return None
        try:
            with speaker.recorder(samplerate=self.samplerate, blocksize=512 * 4):
                return speaker
        except Exception as e:
            logging.debug(f"[Audio Engine] speaker.recorder probe failed: {e}")
            return None

    def _pick_loopback_device(self, log_scan: bool = False):
        """Pick capture that follows the current default playback device.

        Order:
          1. sc.default_speaker() (name of current Windows default output)
          2. isloopback mic whose name best matches that speaker
             (substring both ways, then token overlap >= 2)
          3. speaker.recorder only if it actually opens
          4. remaining loopbacks ranked: headphones/headset/bluetooth first,
             HDMI/display/monitor/nvidia/AMD HD/u24 last
          5. stereo mix / mieszanka stereo
          6. default microphone (never if a loopback already existed)
        Returns (device, speaker_name, kind).
        """
        speaker = self._default_speaker()
        speaker_name = _device_name(speaker)
        mics = []
        loopbacks = []
        if SOUNDCARD_AVAILABLE:
            try:
                mics = list(sc.all_microphones(include_loopback=True) or [])
            except Exception as e:
                logging.debug(f"[Audio Engine] all_microphones failed: {e}")
                mics = []
            for m in mics:
                try:
                    if getattr(m, "isloopback", False):
                        loopbacks.append(m)
                except Exception:
                    continue

        cand_names = [_device_name(m) or "?" for m in loopbacks]
        if log_scan:
            logging.info(
                "[Audio Engine] Default speaker: %s | Loopback candidates: %s",
                speaker_name or "(none)",
                ", ".join(cand_names) if cand_names else "(none)",
            )

        chosen = None
        kind = None

        # 2. Name-match loopback ↔ default speaker
        if speaker_name and loopbacks:
            best, best_score = None, 0
            for m in loopbacks:
                score = _name_match_score(_device_name(m), speaker_name)
                if score > best_score:
                    best, best_score = m, score
            if best is not None and best_score > 0:
                chosen, kind = best, "loopback"

        # 3. speaker.recorder only if the API works
        if chosen is None:
            probed = self._try_speaker_as_recorder(speaker)
            if probed is not None:
                chosen, kind = probed, "speaker_recorder"

        # 4. Rank remaining loopbacks (prefer headphones, deprioritize HDMI)
        if chosen is None and loopbacks:
            ranked = sorted(
                enumerate(loopbacks),
                key=lambda pair: (_loopback_rank_score(_device_name(pair[1])), -pair[0]),
                reverse=True,
            )
            chosen, kind = ranked[0][1], "loopback"

        # 5. Stereo mix / mieszanka stereo among any remaining mics
        if chosen is None:
            for m in mics:
                n = _device_name(m).lower()
                if any(p in n for p in _STEREO_MIX_MARKERS):
                    chosen, kind = m, "stereo_mix"
                    break

        # 6. Physical default mic only when no loopback existed
        if chosen is None and not loopbacks:
            try:
                dm = sc.default_microphone() if SOUNDCARD_AVAILABLE else None
                if dm is not None:
                    chosen, kind = dm, "mic"
            except Exception as e:
                logging.debug(f"[Audio Engine] Default mic fallback failed: {e}")

        if chosen is not None:
            logging.info(
                "[Audio Engine] Chosen capture: %s (%s) | Default speaker: %s",
                _device_name(chosen) or repr(chosen),
                kind,
                speaker_name or "(none)",
            )
            with self.lock:
                if "loopback" in self.sources:
                    if kind == "mic":
                        self.sources["loopback"].name = f"Mic fallback: {_device_name(chosen)}"
                    else:
                        self.sources["loopback"].name = _device_name(chosen) or "System / Loopback"
        return chosen, speaker_name, kind

    # ------------------------------------------------------------------
    #  Capture thread
    # ------------------------------------------------------------------
    def run(self):
        self.running = True

        if getattr(self, "force_synthetic", False):
            logging.info("[Audio Engine] force_synthetic is True — running in procedural synthetic mode.")
            self._run_synthetic()
            return

        if platform.system() == "Windows":
            try:
                import ctypes
                COINIT_MULTITHREADED = 0x0
                ctypes.windll.ole32.CoInitializeEx(None, COINIT_MULTITHREADED)
            except Exception as com_err:
                logging.warning(f"[Audio Engine] CoInitializeEx nie powiodło się: {com_err}")

        samplerate = self.samplerate
        logged_scan = False
        had_device = False

        while self.running and not self._stop_event.is_set():
            mic, speaker_name, _kind = self._pick_loopback_device(log_scan=not logged_scan)
            logged_scan = True

            if mic is None:
                if not had_device:
                    logging.info("[Audio Engine] Audio engine running in synthetic fallback mode.")
                    self._run_synthetic()
                    return
                logging.warning("[Audio Engine] No capture device after reconnect — retrying")
                if self._stop_event.wait(0.5):
                    break
                continue

            had_device = True
            try:
                with mic.recorder(samplerate=samplerate, blocksize=512 * 4) as recorder:
                    last_speaker_check = time.monotonic()
                    while self.running and not self._stop_event.is_set():
                        now = time.monotonic()
                        if now - last_speaker_check >= _SPEAKER_RECHECK_S:
                            last_speaker_check = now
                            current_name = _device_name(self._default_speaker())
                            if current_name and current_name != speaker_name:
                                logging.info(
                                    "[Audio Engine] Default output changed: %s -> %s — reopening matching loopback",
                                    speaker_name or "(none)",
                                    current_name,
                                )
                                break

                        self._drain_inject_queue()

                        p_chunk = getattr(recorder, "_pending_chunk", None)
                        if p_chunk is not None and hasattr(p_chunk, "__len__"):
                            ch = getattr(recorder, "channels", 2) or 2
                            if len(p_chunk) > 1024 * ch:
                                recorder._pending_chunk = p_chunk[-1024 * ch:]

                        data = recorder.record(numframes=512)
                        if data is None or len(data) == 0:
                            self._decay_to_silence()
                            if self._stop_event.wait(0.01):
                                break
                            continue

                        if data.ndim > 1:
                            mono_data = np.mean(data, axis=1)
                        else:
                            mono_data = data

                        self._process_audio_block(mono_data, samplerate)
            except Exception as recorder_err:
                if self._stop_event.is_set():
                    break
                logging.warning(f"[Audio Engine] Recorder exception / reconnecting: {recorder_err}")
                self._decay_to_silence()
                if self._stop_event.wait(0.5):
                    break

    def _decay_to_silence(self):
        """Wygasza primary + mix gdy brak sygnału z capture."""
        with self.lock:
            if "loopback" in self.sources:
                self.sources["loopback"].decay(0.80)
            self._mix_bus()

    def _process_audio_block(self, mono_data, samplerate):
        try:
            n = len(mono_data)
            if n == 0:
                return

            if n >= 512:
                self.audio_buffer = mono_data[-512:].astype(np.float32)
            else:
                if not hasattr(self, "audio_buffer") or len(self.audio_buffer) != 512:
                    self.audio_buffer = np.zeros(512, dtype=np.float32)
                self.audio_buffer = np.roll(self.audio_buffer, -n)
                self.audio_buffer[-n:] = mono_data

            raw_peak = float(np.max(np.abs(self.audio_buffer)))
            is_silent = (raw_peak < 0.001)

            if not is_silent:
                if raw_peak > self.max_peak_history:
                    self.max_peak_history = self.max_peak_history * 0.30 + raw_peak * 0.70
                else:
                    self.max_peak_history = max(0.005, self.max_peak_history * 0.985 + raw_peak * 0.015)

                gain = 1.0 / max(self.max_peak_history * 1.02, 0.005)
                norm_factor = min(gain, 8.0)
                normalized_buf = np.clip(self.audio_buffer * norm_factor, -1.0, 1.0)

                rust_analyzed = False
                if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_analyze_audio_frame"):
                    try:
                        rust_res = _vc.py_analyze_audio_frame(self.audio_buffer.tolist(), int(samplerate))
                        bass_val = float(rust_res["bass"])
                        mid_val = float(rust_res["mid"])
                        treble_val = float(rust_res["treble"])
                        waveform_64 = np.array(rust_res["waveform"], dtype=np.float32)
                        spectrum_hires = np.array(rust_res["spectrum"], dtype=np.float32)
                        self.bass_avg = self.bass_avg * 0.82 + bass_val * 0.18
                        now = time.time()
                        beat_active = False
                        if bass_val > max(0.15, self.bass_avg * 1.25) and (now - self.last_beat_time) > self.cooldown:
                            self.last_beat_time = now
                            beat_active = True
                        rust_analyzed = True
                    except Exception:
                        rust_analyzed = False

                if not rust_analyzed:
                    windowed = normalized_buf * self.hanning_window
                    fft_complex = np.fft.rfft(windowed)
                    fft_mag = np.abs(fft_complex) / 256.0

                    bass_energy = float(np.mean(fft_mag[self.bass_bins])) if np.any(self.bass_bins) else 0.0
                    mid_energy = float(np.mean(fft_mag[self.mid_bins])) if np.any(self.mid_bins) else 0.0
                    treble_energy = float(np.mean(fft_mag[self.treble_bins])) if np.any(self.treble_bins) else 0.0

                    bass_val = float(np.clip(bass_energy * 3.5, 0.0, 1.0))
                    mid_val = float(np.clip(mid_energy * 4.0, 0.0, 1.0))
                    treble_val = float(np.clip(treble_energy * 4.5, 0.0, 1.0))

                    self.bass_avg = self.bass_avg * 0.82 + bass_val * 0.18
                    now = time.time()
                    beat_active = False
                    if bass_val > max(0.15, self.bass_avg * 1.25) and (now - self.last_beat_time) > self.cooldown:
                        self.last_beat_time = now
                        beat_active = True

                    recent = normalized_buf[-128:]
                    crossings = np.where((recent[:-1] < 0) & (recent[1:] >= 0))[0]
                    start_idx = crossings[0] if (len(crossings) > 0 and crossings[0] < 64) else 0
                    window_slice = recent[start_idx: start_idx + 64]
                    if len(window_slice) == 64:
                        waveform_64 = window_slice.astype(np.float32)
                    else:
                        idx_pts = np.linspace(0, len(recent) - 1, 64)
                        waveform_64 = np.interp(idx_pts, np.arange(len(recent)), recent).astype(np.float32)

                    band_powers = np.dot(fft_mag, self.band_matrix)
                    db = 20.0 * np.log10(np.maximum(band_powers, 1e-5))
                    spectrum_hires = np.clip((db + 50.0) / 45.0, 0.0, 1.0).astype(np.float32)
            else:
                self.max_peak_history = max(0.005, self.max_peak_history * 0.992)
                bass_val = 0.0
                mid_val = 0.0
                treble_val = 0.0
                beat_active = False
                waveform_64 = np.zeros(64, dtype=np.float32)
                spectrum_hires = np.zeros(self.num_bands, dtype=np.float32)

            with self.lock:
                src = self.sources.get("loopback")
                if src is not None:
                    src.apply_frame(
                        bass=bass_val,
                        mid=mid_val,
                        treble=treble_val,
                        beat=1.0 if beat_active else 0.0,
                        waveform=waveform_64,
                        spectrum=spectrum_hires,
                    )

                syn = self.sources.get("synthetic")
                if syn is not None and syn.is_active():
                    t = time.time()
                    sb = 0.15 + 0.55 * max(0.0, np.sin(t * np.pi * 2.083))
                    sm = 0.12 + 0.30 * max(0.0, np.sin(t * np.pi * 4.0))
                    st = 0.10 + 0.25 * max(0.0, np.sin(t * np.pi * 6.0))
                    spec_s = np.zeros(32, dtype=np.float32)
                    for i in range(7):
                        spec_s[i] = min(1.0, sb * (1.0 - i * 0.08))
                    for i in range(7, 21):
                        spec_s[i] = min(1.0, sm * 0.85)
                    for i in range(21, 32):
                        spec_s[i] = min(1.0, st * 0.75)
                    syn.apply_frame(bass=sb, mid=sm, treble=st, spectrum=spec_s, attack=0.35, decay=0.4)

                self._mix_bus()

        except Exception as proc_err:
            logging.exception(f"[Audio Engine] Błąd w _process_audio_block: {proc_err}")

    def _run_synthetic(self):
        t = 0.0
        while self.running and not self._stop_event.is_set():
            if self._stop_event.wait(0.016):
                break
            t += 0.016

            self._drain_inject_queue()

            bass_pulse = 0.1 + 0.9 * max(0.0, np.sin(t * np.pi * 2.083))
            noise = np.random.rand() * 0.15
            bass_val = bass_pulse + noise

            mid_val = 0.2 + 0.4 * max(0.0, np.sin(t * np.pi * 4.0)) + np.random.rand() * 0.1
            treble_val = 0.15 + 0.35 * max(0.0, np.sin(t * np.pi * 6.0)) + np.random.rand() * 0.1

            self.bass_avg = self.bass_avg * 0.95 + bass_val * 0.05
            now = time.time()
            beat_active = False
            if bass_val > max(0.15, self.bass_avg * 1.85) and (now - self.last_beat_time) > self.cooldown:
                self.last_beat_time = now
                beat_active = True

            x = np.linspace(0, 4 * np.pi, 64)
            wave = np.sin(x + t * 10.0) * 0.5 + (np.random.rand(64) - 0.5) * 0.1
            wave = np.clip(wave, -1.0, 1.0).astype(np.float32)

            spec_synth = np.zeros(32, dtype=np.float32)
            for i in range(32):
                phase = i / 32.0
                spec_synth[i] = max(0.05, min(1.0, (bass_val * (1.0 - phase) + treble_val * phase) * 0.8))

            with self.lock:
                self.u_bass = float(bass_val)
                self.u_mid = float(mid_val)
                self.u_treble = float(treble_val)
                self.u_beat = 1.0 if beat_active else (self.u_beat * 0.85)
                self.u_waveform = wave
                self.u_spectrum = spec_synth

                if "synthetic" in self.sources:
                    syn = self.sources["synthetic"]
                    sb = float(bass_val)
                    sm = float(mid_val)
                    st = float(treble_val)
                    spec_s = np.zeros(32, dtype=np.float32)
                    for i in range(8):
                        spec_s[i] = min(1.0, sb * 0.8)
                    for i in range(8, 20):
                        spec_s[i] = min(1.0, sm * 0.6)
                    for i in range(20, 32):
                        spec_s[i] = min(1.0, st * 0.75)
                    syn.apply_frame(bass=sb, mid=sm, treble=st, spectrum=spec_s, attack=0.35, decay=0.4)

                self._mix_bus()

    def get_uniforms(self, force_synthetic: bool = None) -> Dict[str, Any]:
        if force_synthetic is None:
            force_synthetic = getattr(self, "force_synthetic", False)

        with self.lock:
            if force_synthetic:
                now = time.time()
                t = now
                bass_pulse = 0.1 + 0.9 * max(0.0, np.sin(t * np.pi * 2.083))
                import math
                noise = (math.sin(t * 13.37) % 1.0) * 0.15
                bass_val = bass_pulse + noise
                mid_val = 0.2 + 0.4 * max(0.0, np.sin(t * np.pi * 4.0))
                treble_val = 0.15 + 0.35 * max(0.0, np.sin(t * np.pi * 6.0))
                u_beat = 1.0 if (math.sin(t * np.pi * 2.083) > 0.85) else 0.0

                x = np.linspace(0, 4 * np.pi, 64)
                wave = np.sin(x + t * 10.0) * 0.5
                wave = np.clip(wave, -1.0, 1.0).astype(np.float32)

                spec_synth = np.zeros(32, dtype=np.float32)
                for i in range(32):
                    phase = i / 32.0
                    spec_synth[i] = max(0.05, min(1.0, (bass_val * (1.0 - phase) + treble_val * phase) * 0.8))

                return {
                    "u_bass": float(bass_val),
                    "u_mid": float(mid_val),
                    "u_treble": float(treble_val),
                    "u_beat": float(u_beat),
                    "u_waveform": wave,
                    "u_spectrum": spec_synth,
                }

            return {
                "u_bass": float(self.u_bass),
                "u_mid": float(self.u_mid),
                "u_treble": float(self.u_treble),
                "u_beat": float(self.u_beat),
                "u_waveform": self.u_waveform.copy(),
                "u_spectrum": self.u_spectrum.copy(),
            }

    def get_raw_spectrum(self):
        """Zwraca master spectrum z magistrali (po crossfade)."""
        with self.lock:
            return self.u_spectrum.copy()

    def get_bus_debug(self) -> Dict[str, Any]:
        """Debug / HUD: stan całej magistrali."""
        with self.lock:
            return {
                "mix_mode": self.mix_mode,
                "master_gain": self.master_gain,
                "sources": [s.snapshot() for s in self.sources.values()],
                "master": {
                    "bass": float(self.u_bass),
                    "mid": float(self.u_mid),
                    "treble": float(self.u_treble),
                    "beat": float(self.u_beat),
                },
            }

    def stop(self):
        self.running = False
        self._mic_running = False
        self._stop_event.set()
