# -*- coding: utf-8 -*-
"""Mind Machine / Audio-Visual Entrainment (AVS) Synthesizer & AudioStrobe Engine.

License: Apache-2.0 (see LICENSE and NOTICE).

Synthesizes deterministic, phase-continuous, anti-click stereo audio sessions using pure `numpy`:
  - `binaural`   : Stereo binaural beats (L = f_c, R = f_c + df(t); headphones required).
  - `isochronic` : Raised-cosine amplitude-modulated pulses at df(t) (speakers or headphones).
  - `hybrid`     : Binaural offset + gentle isochronic envelope + optional soft pink-ish bed.
  - Optional `AudioStrobe` 19.2 kHz LED control carrier (compatible with Kasina / Procyon /
    MindSpa AudioStrobe glasses via standard stereo audio jack).

MANDATORY MEDICAL SAFETY GATE:
  Photic / strobe stimulation (3-30 Hz LED / AudioStrobe) can trigger seizures in people
  with photosensitive epilepsy. AudioStrobe is OFF by default and fails closed with
  `PhotosensitiveSafetyError` unless `photosensitive_acknowledged=True` is passed explicitly.
"""
from __future__ import annotations

import hashlib
import math
import os
import secrets
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

import numpy as np

PHOTOSENSITIVE_EPILEPSY_WARNING = (
    "OSTRZEŻENIE MEDYCZNE (EPILEPSJA FOTOGENNA): Stymulacja świetlna (okulary AudioStrobe / "
    "LED / impulsy świetlne 3–30 Hz) może wywołać napad padaczkowy u osób z epilepsją fotogenną "
    "lub podatnością neurologiczną. Tryb świetlny AudioStrobe jest DOMYŚLNIE WYŁĄCZONY i wymaga "
    "świadomego potwierdzenia (photosensitive_acknowledged=True). Naciśnij STOP / Esc przy jakimkolwiek dyskomforcie."
)

AUDIOSTROBE_CARRIER_HZ = 19200.0
VALID_AVS_MODES = frozenset({"binaural", "isochronic", "hybrid"})

AVS_PRESETS: Dict[str, Dict[str, Any]] = {
    "delta_rest": {
        "label": "Delta Rest (2.5 Hz — głęboki relaks)",
        "mode": "binaural",
        "carrier_hz": 160.0,
        "beat_start_hz": 3.5,
        "beat_end_hz": 2.5,
        "ambient_noise_gain": 0.08,
    },
    "theta_meditation": {
        "label": "Theta Meditation (6.0 Hz — głęboka medytacja)",
        "mode": "hybrid",
        "carrier_hz": 200.0,
        "beat_start_hz": 7.0,
        "beat_end_hz": 6.0,
        "ambient_noise_gain": 0.06,
    },
    "alpha_calm": {
        "label": "Alpha Calm Focus (10.0 Hz — spokojna koncentracja)",
        "mode": "binaural",
        "carrier_hz": 220.0,
        "beat_start_hz": 10.0,
        "beat_end_hz": 10.0,
        "ambient_noise_gain": 0.04,
    },
    "smr_steady": {
        "label": "SMR Steady (14.0 Hz — stabilny rytm sensomotoryczny)",
        "mode": "isochronic",
        "carrier_hz": 240.0,
        "beat_start_hz": 14.0,
        "beat_end_hz": 14.0,
        "ambient_noise_gain": 0.03,
    },
    "beta_focus": {
        "label": "Beta Active Focus (18.0 Hz — aktywne skupienie)",
        "mode": "isochronic",
        "carrier_hz": 260.0,
        "beat_start_hz": 16.0,
        "beat_end_hz": 18.0,
        "ambient_noise_gain": 0.02,
    },
    "ramp_alpha_to_theta": {
        "label": "Ramp Alpha -> Theta (11.0 Hz -> 5.5 Hz)",
        "mode": "hybrid",
        "carrier_hz": 210.0,
        "beat_start_hz": 11.0,
        "beat_end_hz": 5.5,
        "ambient_noise_gain": 0.06,
    },
}


class PhotosensitiveSafetyError(ValueError):
    """Raised fail-closed when AudioStrobe/photic output is requested without explicit acknowledgment."""


@dataclass(frozen=True)
class AvsSessionConfig:
    """Validated parameters for a deterministic stereo AVS Mind Machine session."""

    mode: str = "binaural"
    carrier_hz: float = 220.0
    beat_start_hz: float = 10.0
    beat_end_hz: float = 10.0
    duration_s: float = 10.0
    sample_rate: int = 44100
    master_gain: float = 0.65
    ambient_noise_gain: float = 0.04
    fade_s: float = 0.5
    enable_audiostrobe: bool = False
    audiostrobe_gain: float = 0.22
    audiostrobe_alternate_eyes: bool = False
    photosensitive_acknowledged: bool = False
    noise_seed: int = 1337

    def validate(self) -> None:
        if self.mode not in VALID_AVS_MODES:
            raise ValueError(f"Nieznany tryb AVS={self.mode!r}; dozwolone: {sorted(VALID_AVS_MODES)}")
        if not math.isfinite(self.carrier_hz) or not (60.0 <= self.carrier_hz <= 1000.0):
            raise ValueError("carrier_hz musi należeć do zakresu [60, 1000] Hz.")
        for lbl, val in (("beat_start_hz", self.beat_start_hz), ("beat_end_hz", self.beat_end_hz)):
            if not math.isfinite(val) or not (0.5 <= val <= 40.0):
                raise ValueError(f"{lbl} musi należeć do zakresu [0.5, 40.0] Hz.")
        if not math.isfinite(self.duration_s) or not (0.25 <= self.duration_s <= 3600.0):
            raise ValueError("duration_s musi należeć do zakresu [0.25, 3600.0] s.")
        if self.sample_rate not in (44100, 48000):
            raise ValueError("sample_rate musi wynosić 44100 lub 48000 Hz (wymagane dla czystej syntezy i AudioStrobe 19.2 kHz).")
        if not (0.05 <= self.master_gain <= 0.95):
            raise ValueError("master_gain musi należeć do zakresu [0.05, 0.95].")
        if not (0.0 <= self.ambient_noise_gain <= 0.35):
            raise ValueError("ambient_noise_gain musi należeć do zakresu [0.0, 0.35].")
        if self.enable_audiostrobe:
            if not self.photosensitive_acknowledged:
                raise PhotosensitiveSafetyError(
                    "Odmowa włączenia AudioStrobe 19.2 kHz: wymagane jawne potwierdzenie "
                    "ostrzeżenia o epilepsji fotogennej (photosensitive_acknowledged=True). "
                    + PHOTOSENSITIVE_EPILEPSY_WARNING
                )
            if not (0.05 <= self.audiostrobe_gain <= 0.35):
                raise ValueError("audiostrobe_gain musi należeć do zakresu [0.05, 0.35].")


@dataclass(frozen=True)
class AvsRenderResult:
    """Metadata of a rendered deterministic stereo WAV session."""

    wav_path: str
    wav_sha256: str
    mode: str
    carrier_hz: float
    beat_start_hz: float
    beat_end_hz: float
    duration_s: float
    sample_rate: int
    frame_count: int
    audiostrobe_enabled: bool
    peak_amplitude: float
    safety_notice: str = PHOTOSENSITIVE_EPILEPSY_WARNING


def config_from_preset(
    preset_name: str,
    *,
    duration_s: float = 10.0,
    enable_audiostrobe: bool = False,
    photosensitive_acknowledged: bool = False,
    **overrides: Any,
) -> AvsSessionConfig:
    if preset_name not in AVS_PRESETS:
        raise ValueError(f"Nieznany preset AVS={preset_name!r}; dostępne: {sorted(AVS_PRESETS.keys())}")
    base = dict(AVS_PRESETS[preset_name])
    base.pop("label", None)
    base.update(
        duration_s=duration_s,
        enable_audiostrobe=enable_audiostrobe,
        photosensitive_acknowledged=photosensitive_acknowledged,
    )
    base.update(overrides)
    cfg = AvsSessionConfig(**base)
    cfg.validate()
    return cfg


def _soft_pink_noise(n_samples: int, seed: int) -> np.ndarray:
    """Generate deterministic mild pink-weighted ambient noise via FFT 1/sqrt(f) shaping."""
    rng = np.random.default_rng(int(seed))
    white = rng.standard_normal(n_samples)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n_samples, d=1.0)
    shaping = np.ones_like(freqs)
    shaping[1:] = 1.0 / np.sqrt(np.maximum(freqs[1:], 1e-6))
    shaping[0] = 0.0
    pink = np.fft.irfft(spec * shaping, n=n_samples)
    peak = float(np.max(np.abs(pink))) or 1.0
    return (pink / peak).astype(np.float64)


def synthesize_avs_stereo(config: AvsSessionConfig) -> np.ndarray:
    """Synthesize phase-continuous float32 stereo audio `(n_samples, 2)` in `[-0.95, 0.95]`."""
    config.validate()
    sr = int(config.sample_rate)
    n_samples = max(1, int(round(config.duration_s * sr)))
    t = np.arange(n_samples, dtype=np.float64) / float(sr)

    # Phase-continuous linear frequency ramp: integral of f_beat(t) dt
    f0 = float(config.beat_start_hz)
    f1 = float(config.beat_end_hz)
    dur = max(float(config.duration_s), 1e-6)
    slope = (f1 - f0) / dur
    beat_phase = 2.0 * math.pi * (f0 * t + 0.5 * slope * (t ** 2))
    carrier_phase = 2.0 * math.pi * float(config.carrier_hz) * t

    if config.mode == "binaural":
        left = np.sin(carrier_phase)
        right = np.sin(carrier_phase + beat_phase)
    elif config.mode == "isochronic":
        # Smooth raised-cosine isochronic pulse envelope in [0, 1]
        env = (0.5 * (1.0 - np.cos(beat_phase))) ** 2
        carrier = np.sin(carrier_phase)
        left = carrier * env
        right = carrier * env
    else:  # hybrid
        env = 0.45 + 0.55 * ((0.5 * (1.0 - np.cos(beat_phase))) ** 1.5)
        left = np.sin(carrier_phase) * env
        right = np.sin(carrier_phase + beat_phase) * env

    if config.ambient_noise_gain > 0.0:
        n_left = _soft_pink_noise(n_samples, config.noise_seed)
        n_right = _soft_pink_noise(n_samples, config.noise_seed + 1)
        left = left * (1.0 - config.ambient_noise_gain) + n_left * config.ambient_noise_gain
        right = right * (1.0 - config.ambient_noise_gain) + n_right * config.ambient_noise_gain

    left = left * float(config.master_gain)
    right = right * float(config.master_gain)

    # Optional 19.2 kHz AudioStrobe LED modulation carrier (ONLY after photosensitive ack!)
    if config.enable_audiostrobe:
        as_carrier = np.sin(2.0 * math.pi * AUDIOSTROBE_CARRIER_HZ * t)
        led_l = 0.5 * (1.0 + np.sin(beat_phase))
        if config.audiostrobe_alternate_eyes:
            led_r = 0.5 * (1.0 + np.sin(beat_phase + math.pi))
        else:
            led_r = led_l
        g = float(config.audiostrobe_gain)
        left = left + (as_carrier * led_l * g)
        right = right + (as_carrier * led_r * g)

    # Anti-click cosine fade-in / fade-out
    fade_samples = min(n_samples // 4, max(1, int(round(config.fade_s * sr))))
    if fade_samples > 1:
        ramp = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fade_samples)))
        left[:fade_samples] *= ramp
        right[:fade_samples] *= ramp
        left[-fade_samples:] *= ramp[::-1]
        right[-fade_samples:] *= ramp[::-1]

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo)))
    if peak > 0.95:
        stereo = stereo * (0.95 / peak)
    return stereo.astype(np.float32)


def export_avs_wav(
    config: AvsSessionConfig,
    out_wav_path: str,
    *,
    overwrite: bool = False,
) -> AvsRenderResult:
    """Render stereo 16-bit PCM WAV atomically and return its SHA-256 and session metadata."""
    stereo = synthesize_avs_stereo(config)
    out_abs = Path(out_wav_path).expanduser().resolve()
    if out_abs.exists():
        if out_abs.is_dir():
            raise IsADirectoryError(f"Ścieżka docelowa jest katalogiem: {out_abs}")
        if not overwrite:
            raise FileExistsError(f"Plik docelowy już istnieje (wymagane overwrite=True): {out_abs}")
    out_abs.parent.mkdir(parents=True, exist_ok=True)

    pcm16 = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype("<i2")
    raw_frames = pcm16.tobytes()

    tmp = out_abs.parent / f".{out_abs.name}.{secrets.token_hex(8)}.tmp"
    try:
        with wave.open(str(tmp), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(int(config.sample_rate))
            wf.writeframes(raw_frames)
        os.replace(str(tmp), str(out_abs))
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise

    h = hashlib.sha256()
    with open(out_abs, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)

    return AvsRenderResult(
        wav_path=str(out_abs),
        wav_sha256=h.hexdigest(),
        mode=config.mode,
        carrier_hz=float(config.carrier_hz),
        beat_start_hz=float(config.beat_start_hz),
        beat_end_hz=float(config.beat_end_hz),
        duration_s=float(config.duration_s),
        sample_rate=int(config.sample_rate),
        frame_count=int(stereo.shape[0]),
        audiostrobe_enabled=bool(config.enable_audiostrobe),
        peak_amplitude=round(float(np.max(np.abs(stereo))), 4),
    )


def compute_closed_loop_target_hz(
    bci_metrics: Mapping[str, Any],
    *,
    goal_band: str = "alpha",
    current_beat_hz: float = 10.0,
    max_step_hz: float = 1.5,
) -> float:
    """Smoothly adjust AVS beat frequency from live BCI dominant frequency toward a target band.

    Strictly bounded to `[1.0, 30.0]` Hz with step capped at `max_step_hz` to avoid sudden jumps.
    """
    goal_centers = {
        "delta": 2.5,
        "theta": 6.0,
        "alpha": 10.0,
        "smr": 14.0,
        "beta": 18.0,
    }
    if goal_band not in goal_centers:
        raise ValueError(f"Nieznane pasmo docelowe={goal_band!r}; dozwolone: {sorted(goal_centers.keys())}")
    goal_hz = goal_centers[goal_band]
    dom = float(bci_metrics.get("dominant_hz") or current_beat_hz)
    # Blend current dominant frequency 30% toward desired band center, clamped by max_step_hz
    desired = 0.7 * float(current_beat_hz) + 0.3 * (0.5 * dom + 0.5 * goal_hz)
    delta = max(-float(max_step_hz), min(float(max_step_hz), desired - float(current_beat_hz)))
    next_hz = max(1.0, min(30.0, float(current_beat_hz) + delta))
    return round(next_hz, 2)


def play_avs_wav_async(wav_path: str) -> str:
    """Play a rendered stereo WAV asynchronously via `sounddevice` or Windows stdlib `winsound`."""
    p = Path(wav_path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Plik WAV nie istnieje: {p}")
    try:
        import sounddevice as sd

        with wave.open(str(p), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        if ch > 1:
            arr = arr.reshape(-1, ch)
        sd.stop()
        sd.play(arr, sr)
        return "sounddevice"
    except ImportError:
        pass

    try:
        import winsound

        winsound.PlaySound(str(p), winsound.SND_FILENAME | winsound.SND_ASYNC)
        return "winsound"
    except ImportError as exc:
        raise RuntimeError(
            "Brak backendu odtwarzania na żywo (`sounddevice` / `winsound`). Plik WAV został zapisany na dysku."
        ) from exc


def stop_avs_playback() -> None:
    """Immediately halt any active AVS audio playback (panic / Esc stop)."""
    try:
        import sounddevice as sd

        sd.stop()
    except Exception:
        pass
    try:
        import winsound

        winsound.PlaySound(None, 0)
    except Exception:
        pass
