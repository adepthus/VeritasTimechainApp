# -*- coding: utf-8 -*-
"""BrainFlow BCI / EEG Adapter with Zero-Hardware Synthetic Fallback.

License: Apache-2.0 (see LICENSE and NOTICE).

Provides a unified offline EEG acquisition & spectral band-power interface for:
  - `synthetic`           : native `brainflow.BoardIds.SYNTHETIC_BOARD` when `brainflow` is installed,
                            or built-in deterministic pure-`numpy` multi-channel EEG simulator.
  - `muse_2` / `muse_s`   : Interaxon Muse 2 / Muse S (via optional `brainflow` BLE).
  - `openbci_cyton`       : OpenBCI Cyton 8-ch (via optional `brainflow` serial).
  - `openbci_cyton_daisy` : OpenBCI Cyton + Daisy 16-ch (via optional `brainflow` serial).
  - `openbci_ganglion`    : OpenBCI Ganglion 4-ch (via optional `brainflow` BLE).

Epistemic & Biometric Privacy Boundaries:
  - EEG potentials are physical voltage telemetry subject to EMG/motion artifacts and the Analog Hole.
  - They NEVER establish semantic truth, consciousness, or clinical diagnosis (`UNVERIFIED`).
  - Raw microvolt samples are hashed locally (`raw_sha256`) and NOT exported in plaintext
    to `VERITAS-STREAM-V1` by default (privacy-first biometric posture).
"""
from __future__ import annotations

import datetime
import hashlib
import math
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Tuple

import numpy as np

BCI_EPISTEMIC_NOTICE = (
    "BCI_EPISTEMIC_NOTICE: EEG readings are raw microvolt potentials subject to EMG/motion "
    "artifacts and the Analog Hole. Spectral ratios (e.g. attention_index) are signal heuristics "
    "only — NEVER clinical diagnoses, proof of semantic truth, or measurement of consciousness "
    "(dM_verifiability / dM_irreversibility = 0; state remains UNVERIFIED)."
)

BCI_PRIVACY_NOTICE = (
    "BCI_PRIVACY_NOTICE: Raw EEG waveforms are sensitive biometric data. By default only "
    "aggregated spectral band powers and raw_sha256 digests are committed to VERITAS-STREAM-V1; "
    "raw microvolt arrays stay strictly local in RAM."
)

EEG_BANDS_HZ: Dict[str, Tuple[float, float]] = {
    "delta": (0.5, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 13.0),
    "beta": (13.0, 30.0),
    "gamma": (30.0, 45.0),
}

BCI_BOARD_PROFILES: Dict[str, Dict[str, Any]] = {
    "synthetic": {
        "label": "Synthetic EEG (bez fizycznego sprzętu / BrainFlow SYNTHETIC_BOARD)",
        "brainflow_attr": "SYNTHETIC_BOARD",
        "sampling_rate_hz": 256,
        "channels": ("Fp1", "Fp2", "TP9", "TP10"),
        "requires_serial": False,
        "requires_mac": False,
    },
    "muse_2": {
        "label": "Muse 2 (BLE — wymaga brainflow)",
        "brainflow_attr": "MUSE_2_BOARD",
        "sampling_rate_hz": 256,
        "channels": ("TP9", "AF7", "AF8", "TP10"),
        "requires_serial": False,
        "requires_mac": False,
    },
    "muse_s": {
        "label": "Muse S / Athena (BLE — wymaga brainflow)",
        "brainflow_attr": "MUSE_S_BOARD",
        "sampling_rate_hz": 256,
        "channels": ("TP9", "AF7", "AF8", "TP10"),
        "requires_serial": False,
        "requires_mac": False,
    },
    "openbci_cyton": {
        "label": "OpenBCI Cyton 8-ch (Serial COM — wymaga brainflow)",
        "brainflow_attr": "CYTON_BOARD",
        "sampling_rate_hz": 250,
        "channels": tuple(f"CH{i}" for i in range(1, 9)),
        "requires_serial": True,
        "requires_mac": False,
    },
    "openbci_cyton_daisy": {
        "label": "OpenBCI Cyton + Daisy 16-ch (Serial COM — wymaga brainflow)",
        "brainflow_attr": "CYTON_DAISY_BOARD",
        "sampling_rate_hz": 125,
        "channels": tuple(f"CH{i}" for i in range(1, 17)),
        "requires_serial": True,
        "requires_mac": False,
    },
    "openbci_ganglion": {
        "label": "OpenBCI Ganglion 4-ch (BLE — wymaga brainflow)",
        "brainflow_attr": "GANGLION_BOARD",
        "sampling_rate_hz": 200,
        "channels": ("CH1", "CH2", "CH3", "CH4"),
        "requires_serial": False,
        "requires_mac": False,
    },
}

SYNTHETIC_MODES: Dict[str, Dict[str, float]] = {
    "alpha_relax": {"delta": 6.0, "theta": 8.0, "alpha": 28.0, "beta": 7.0, "gamma": 3.0},
    "theta_deep": {"delta": 8.0, "theta": 26.0, "alpha": 10.0, "beta": 5.0, "gamma": 2.0},
    "beta_focus": {"delta": 5.0, "theta": 6.0, "alpha": 9.0, "beta": 27.0, "gamma": 7.0},
    "mixed": {"delta": 10.0, "theta": 12.0, "alpha": 16.0, "beta": 14.0, "gamma": 5.0},
}


@dataclass(frozen=True)
class BciEpochSummary:
    """Privacy-preserving spectral summary of one captured EEG epoch."""

    epoch_index: int
    profile: str
    backend: str
    captured_at_utc: str
    sampling_rate_hz: float
    channel_count: int
    sample_count: int
    band_powers_rel: Dict[str, float]
    band_powers_abs: Dict[str, float]
    dominant_hz: float
    attention_index: float
    relaxation_index: float
    raw_sha256: str
    epistemic_notice: str = BCI_EPISTEMIC_NOTICE
    privacy_notice: str = BCI_PRIVACY_NOTICE

    def to_telemetry_dict(self) -> Dict[str, Any]:
        """Serialize strictly finite, biometric-safe telemetry dict for `VERITAS-STREAM-V1`."""
        return {
            "epoch_index": int(self.epoch_index),
            "profile": self.profile,
            "backend": self.backend,
            "captured_at_utc": self.captured_at_utc,
            "sampling_rate_hz": round(float(self.sampling_rate_hz), 3),
            "channel_count": int(self.channel_count),
            "sample_count": int(self.sample_count),
            "band_powers_rel": {k: round(float(v), 6) for k, v in self.band_powers_rel.items()},
            "dominant_hz": round(float(self.dominant_hz), 3),
            "attention_index": round(float(self.attention_index), 4),
            "relaxation_index": round(float(self.relaxation_index), 4),
            "raw_eeg_sha256": self.raw_sha256,
            "epistemic_notice": self.epistemic_notice,
            "privacy_notice": self.privacy_notice,
        }


def brainflow_available() -> bool:
    """Return True iff optional `brainflow` package is importable."""
    try:
        import brainflow  # noqa: F401
        from brainflow.board_shim import BoardIds, BoardShim  # noqa: F401

        return True
    except ImportError:
        return False


def compute_eeg_band_powers(
    samples_2d: np.ndarray,
    *,
    sampling_rate_hz: float,
) -> Dict[str, Any]:
    """Compute Hann-windowed FFT band powers (`delta..gamma`), dominant frequency, and heuristic ratios.

    Pure `numpy` implementation (zero `scipy` dependency). Input shape: `(n_channels, n_samples)` or `(n_samples,)`.
    """
    arr = np.asarray(samples_2d, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if arr.ndim != 2 or arr.shape[0] < 1 or arr.shape[1] < 16:
        raise ValueError(
            f"Oczekiwano macierzy EEG o kształcie (kanały>=1, próbki>=16), otrzymano {arr.shape}."
        )
    if not np.all(np.isfinite(arr)):
        raise ValueError("Próbki EEG zawierają niefinityczne wartości (NaN / Inf).")
    fs = float(sampling_rate_hz)
    if not math.isfinite(fs) or fs <= 0.0:
        raise ValueError(f"sampling_rate_hz musi być > 0, otrzymano {sampling_rate_hz!r}.")

    n_samples = arr.shape[1]
    centered = arr - np.mean(arr, axis=1, keepdims=True)
    window = np.hanning(n_samples)
    win_norm = float(np.sum(window ** 2)) or 1.0
    spec = np.fft.rfft(centered * window[None, :], axis=1)
    psd = (np.abs(spec) ** 2) / (fs * win_norm)
    mean_psd = np.mean(psd, axis=0)
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / fs)

    abs_powers: Dict[str, float] = {}
    for band_name, (lo, hi) in EEG_BANDS_HZ.items():
        mask = (freqs >= lo) & (freqs < hi)
        if np.any(mask):
            val = float(np.sum(mean_psd[mask]))
        else:
            val = 0.0
        abs_powers[band_name] = max(0.0, val)

    total = sum(abs_powers.values())
    if total > 0.0:
        rel_powers = {k: v / total for k, v in abs_powers.items()}
    else:
        rel_powers = {k: 0.0 for k in abs_powers}

    band_mask = (freqs >= 0.5) & (freqs <= 45.0)
    if np.any(band_mask):
        sub_freqs = freqs[band_mask]
        sub_psd = mean_psd[band_mask]
        dominant_hz = float(sub_freqs[int(np.argmax(sub_psd))])
    else:
        dominant_hz = 0.0

    # Heuristic spectral ratios clamped cleanly into [0.0, 1.0] (NOT clinical diagnostics)
    eps = 1e-12
    att_raw = rel_powers["beta"] / (rel_powers["theta"] + rel_powers["alpha"] + eps)
    rel_raw = rel_powers["alpha"] / (rel_powers["beta"] + rel_powers["gamma"] + eps)
    attention_index = float(att_raw / (1.0 + att_raw))
    relaxation_index = float(rel_raw / (1.0 + rel_raw))

    return {
        "band_powers_abs": abs_powers,
        "band_powers_rel": rel_powers,
        "dominant_hz": dominant_hz,
        "attention_index": max(0.0, min(1.0, attention_index)),
        "relaxation_index": max(0.0, min(1.0, relaxation_index)),
    }


def _generate_synthetic_eeg_window(
    *,
    n_channels: int,
    n_samples: int,
    sampling_rate_hz: float,
    t_offset_s: float,
    mode: str,
    rng: np.random.Generator,
) -> np.ndarray:
    """Generate realistic multi-channel synthetic microvolt EEG for zero-hardware dev & testing."""
    weights = SYNTHETIC_MODES.get(mode, SYNTHETIC_MODES["alpha_relax"])
    t = t_offset_s + np.arange(n_samples, dtype=np.float64) / float(sampling_rate_hz)
    out = np.zeros((n_channels, n_samples), dtype=np.float64)

    band_freqs = {
        "delta": (1.8, 3.1),
        "theta": (5.5, 6.8),
        "alpha": (9.8, 10.6),
        "beta": (17.5, 22.0),
        "gamma": (36.0, 41.0),
    }
    for ch in range(n_channels):
        sig = np.zeros(n_samples, dtype=np.float64)
        for band, amp in weights.items():
            f1, f2 = band_freqs[band]
            ph1 = float(rng.uniform(0.0, 2.0 * math.pi))
            ph2 = float(rng.uniform(0.0, 2.0 * math.pi))
            sig += amp * 0.65 * np.sin(2.0 * math.pi * f1 * t + ph1)
            sig += amp * 0.35 * np.sin(2.0 * math.pi * f2 * t + ph2)
        # Light sensor thermal white noise (~2 uV rms)
        sig += rng.normal(0.0, 2.0, size=n_samples)
        out[ch] = sig
    return out


class BciSession:
    """Unified EEG acquisition session backed by `brainflow` or deterministic `numpy` synthetic fallback."""

    def __init__(
        self,
        *,
        profile: str = "synthetic",
        serial_port: str = "",
        mac_address: str = "",
        synthetic_mode: str = "alpha_relax",
        seed: Optional[int] = None,
        prefer_brainflow: bool = True,
    ) -> None:
        if profile not in BCI_BOARD_PROFILES:
            raise ValueError(
                f"Nieznany profil BCI={profile!r}; dozwolone: {sorted(BCI_BOARD_PROFILES.keys())}"
            )
        if synthetic_mode not in SYNTHETIC_MODES:
            raise ValueError(
                f"Nieznany synthetic_mode={synthetic_mode!r}; dozwolone: {sorted(SYNTHETIC_MODES.keys())}"
            )
        self.profile = profile
        self.profile_meta = BCI_BOARD_PROFILES[profile]
        self.serial_port = str(serial_port or "").strip()
        self.mac_address = str(mac_address or "").strip()
        self.synthetic_mode = synthetic_mode
        self._prefer_brainflow = bool(prefer_brainflow)
        self._rng = np.random.default_rng(seed)

        self._board = None
        self._eeg_channels: List[int] = []
        self._sampling_rate_hz: float = float(self.profile_meta["sampling_rate_hz"])
        self._backend_name: str = "synthetic-numpy"
        self._t_offset_s: float = 0.0
        self._epoch_counter: int = 0
        self._opened: bool = False

    @property
    def backend_name(self) -> str:
        return self._backend_name

    @property
    def sampling_rate_hz(self) -> float:
        return self._sampling_rate_hz

    def open(self) -> None:
        if self._opened:
            return
        use_bf = brainflow_available() and (
            self.profile != "synthetic" or self._prefer_brainflow
        )
        if self.profile != "synthetic" and not use_bf:
            raise RuntimeError(
                f"Profil sprzętowy '{self.profile}' wymaga pakietu `brainflow` (pip install brainflow). "
                "Do pracy bez fizycznego sprzętu wybierz profil 'synthetic'."
            )
        if use_bf:
            from brainflow.board_shim import BoardIds, BoardShim, BrainFlowInputParams

            params = BrainFlowInputParams()
            if self.serial_port:
                params.serial_port = self.serial_port
            if self.mac_address:
                params.mac_address = self.mac_address
            if self.profile_meta["requires_serial"] and not self.serial_port:
                raise ValueError(
                    f"Profil '{self.profile}' wymaga podania portu szeregowego (np. COM3 / /dev/ttyUSB0)."
                )
            board_id = getattr(BoardIds, self.profile_meta["brainflow_attr"]).value
            board = BoardShim(board_id, params)
            board.prepare_session()
            board.start_stream()
            self._board = board
            self._eeg_channels = list(BoardShim.get_eeg_channels(board_id))
            self._sampling_rate_hz = float(BoardShim.get_sampling_rate(board_id))
            self._backend_name = f"brainflow:{self.profile_meta['brainflow_attr']}"
        else:
            self._board = None
            self._eeg_channels = list(range(len(self.profile_meta["channels"])))
            self._sampling_rate_hz = float(self.profile_meta["sampling_rate_hz"])
            self._backend_name = f"synthetic-numpy:{self.synthetic_mode}"
        self._opened = True

    def close(self) -> None:
        if self._board is not None:
            try:
                self._board.stop_stream()
            except Exception:
                pass
            try:
                self._board.release_session()
            except Exception:
                pass
            self._board = None
        self._opened = False

    def __enter__(self) -> "BciSession":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def read_epoch(self, *, window_s: float = 1.0, realtime_sleep: bool = False) -> BciEpochSummary:
        """Capture one EEG window, compute spectral band powers + raw_sha256, and return summary."""
        if not self._opened:
            raise RuntimeError("Sesja BCI nie jest otwarta (wywołaj open() lub użyj `with BciSession(...)`).")
        win_s = float(window_s)
        if not math.isfinite(win_s) or win_s < 0.1 or win_s > 30.0:
            raise ValueError("window_s musi należeć do zakresu [0.1, 30.0] s.")
        n_samples = max(32, int(round(win_s * self._sampling_rate_hz)))

        if self._board is not None:
            time.sleep(win_s)
            data = self._board.get_current_board_data(n_samples)
            if data is None or data.shape[1] < 16:
                raise RuntimeError("Urządzenie BrainFlow nie dostarczyło wystarczającej liczby próbek EEG.")
            eeg_arr = np.asarray(data[self._eeg_channels, :], dtype=np.float64)
        else:
            if realtime_sleep:
                time.sleep(win_s)
            eeg_arr = _generate_synthetic_eeg_window(
                n_channels=len(self._eeg_channels),
                n_samples=n_samples,
                sampling_rate_hz=self._sampling_rate_hz,
                t_offset_s=self._t_offset_s,
                mode=self.synthetic_mode,
                rng=self._rng,
            )
            self._t_offset_s += win_s

        raw_hash = hashlib.sha256(np.ascontiguousarray(eeg_arr, dtype=np.float64).tobytes()).hexdigest()
        metrics = compute_eeg_band_powers(eeg_arr, sampling_rate_hz=self._sampling_rate_hz)

        idx = self._epoch_counter
        self._epoch_counter += 1
        ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        return BciEpochSummary(
            epoch_index=idx,
            profile=self.profile,
            backend=self._backend_name,
            captured_at_utc=ts_utc,
            sampling_rate_hz=self._sampling_rate_hz,
            channel_count=int(eeg_arr.shape[0]),
            sample_count=int(eeg_arr.shape[1]),
            band_powers_rel=metrics["band_powers_rel"],
            band_powers_abs=metrics["band_powers_abs"],
            dominant_hz=metrics["dominant_hz"],
            attention_index=metrics["attention_index"],
            relaxation_index=metrics["relaxation_index"],
            raw_sha256=raw_hash,
        )
