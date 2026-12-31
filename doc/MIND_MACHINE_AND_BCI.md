# Mind Machine AVS & BCI / EEG Adapter (`avs_mind_machine.py` · `bci_adapter.py`)

> **License:** CC-BY-4.0 (documentation) · Apache-2.0 (code)  
> **Modules:** `src/veritas_desktop/workbench/avs_mind_machine.py`, `src/veritas_desktop/notary/bci_adapter.py`, `src/veritas_desktop/ui/notary_widget/bci_avs_dialog.py`

---

## 1. Overview & Epistemic / Safety Boundaries

Veritas Notary Desktop ships two optional, 100% offline laboratory & acoustic modules that run locally with zero cloud telemetry:

1. **Mind Machine / Audio-Visual Entrainment (AVS) Synthesizer (`avs_mind_machine.py`):** deterministic, phase-continuous stereo `numpy` audio engine generating binaural beats, isochronic raised-cosine pulses, hybrid ambient sessions, 16-bit PCM `.wav` exports, and an optional `19.2 kHz` **AudioStrobe** LED control carrier for compatible hardware glasses (e.g., Kasina, Procyon, MindSpa).
2. **BCI / EEG Spectral Adapter (`bci_adapter.py`):** unified acquisition & Welch/FFT band-power analyzer supporting optional **BrainFlow** headsets (`Muse 2`, `Muse S`, `OpenBCI Cyton 8-ch`, `Cyton+Daisy 16-ch`, `Ganglion 4-ch`) alongside a built-in, zero-hardware pure-`numpy` **Synthetic EEG** simulator, with privacy-first `VERITAS-STREAM-V1` sealing.

### Mandatory Safety & Epistemic Boundaries (`[B]`)

- **Photosensitive Epilepsy Gate (`PhotosensitiveSafetyError`):** Photic / strobe stimulation (`3–30 Hz` LED / AudioStrobe glasses) can trigger seizures in individuals with photosensitive epilepsy or neurological sensitivity. The `19.2 kHz` AudioStrobe carrier is **OFF by default (`enable_audiostrobe=False`)** and fails closed with `PhotosensitiveSafetyError` unless `photosensitive_acknowledged=True` is explicitly confirmed. Pressing **`Esc`** or **`STOP`** halts playback immediately.
- **Biometric Privacy by Default (`BCI_PRIVACY_NOTICE`):** Raw EEG waveforms are sensitive biometric data. When sealing a BCI session into an EOS-closed `VERITAS-STREAM-V1` log, **raw microvolt arrays stay strictly in RAM** — only aggregated band powers (`delta`, `theta`, `alpha`, `beta`, `gamma` in $\mu\text{V}^2$) and the cryptographic digest `raw_sha256` of each epoch window are written to disk.
- **Epistemic Boundary (`BCI_EPISTEMIC_NOTICE`, `dM_verifiability / dM_irreversibility = 0`):** EEG readings are physical surface potentials subject to EMG/motion artifacts and the **Analog Hole**. Spectral heuristics (such as `alpha/beta` or `beta/(alpha+theta)`) are **never** clinical diagnoses, proof of consciousness, or semantic truth; sealed streams remain strictly `UNVERIFIED`.

---

## 2. How to Launch in the Desktop UI

You can open the **Mind Machine AVS & BCI/EEG Studio** from three places:
1. **HUD Right-Click Menu:** Right-click the main Timechain HUD → **`🧠 Mind Machine, BCI & Moduły v1.3`** → **`🎧 Mind Machine AVS & BCI/EEG Studio...`**
2. **Settings Window:** Open **`Ustawienia` → `Veritas` tab** → card **`🧠 Mind Machine AVS, BCI/EEG & Podpisy Wykonalne`** → **`🎧 Mind Machine & BCI/EEG`**
3. **Notary Widget:** Open **`Veritas Notary Widget` → `Seal` tab** → **`BCI / Mind Machine...`**

---

## 3. Mind Machine AVS Modes & Built-In Presets

### Synthesis Modes
| Mode | Acoustic / Hardware Mechanism | Recommended Output |
|---|---|---|
| **`binaural`** | Left channel plays phase-continuous carrier $f_c$; right channel plays $f_c + \Delta f(t)$ (linear or constant beat ramp) | Stereo headphones required |
| **`isochronic`** | Both channels carry $f_c$ modulated by a click-free raised-cosine pulse envelope at $\Delta f(t)$ | Headphones or stereo speakers |
| **`hybrid`** | Combines stereo binaural offset $\Delta f(t)$, gentle isochronic envelope, and low-gain filtered ambient bed | Stereo headphones |
| **`AudioStrobe` (`19.2 kHz`, opt-in)** | Injects an amplitude-modulated `19,200 Hz` ultrasonic reference tone (`44.1 / 48 kHz` sample rate) decoded by hardware AudioStrobe glasses | AudioStrobe decoder + explicit medical safety ack |

### Built-In Presets (`AVS_PRESETS`)
| Preset ID | Target Band & Beat $\Delta f$ | Default Mode | Carrier $f_c$ |
|---|---|---|---|
| `delta_rest` | **Delta** (`3.5 Hz → 2.5 Hz`) | `binaural` | `160 Hz` |
| `theta_meditation` | **Theta** (`7.0 Hz → 6.0 Hz`) | `hybrid` | `200 Hz` |
| `alpha_calm` | **Alpha** (`10.0 Hz`) | `binaural` | `220 Hz` |
| `smr_steady` | **SMR** (`14.0 Hz` sensorimotor rhythm) | `isochronic` | `240 Hz` |
| `beta_focus` | **Beta** (`16.0 Hz → 18.0 Hz`) | `isochronic` | `260 Hz` |
| `ramp_alpha_to_theta` | **Alpha → Theta Ramp** (`11.0 Hz → 5.5 Hz`) | `hybrid` | `210 Hz` |

---

## 4. BCI / EEG Profiles & Closed-Loop Pacing

| Profile ID | Hardware / Backend | Sampling Rate | Channels |
|---|---|---|---|
| `synthetic` | Built-in pure-`numpy` EEG simulator (or `brainflow.SYNTHETIC_BOARD` if installed) — **works out of the box with zero hardware** | `256 Hz` | `Fp1, Fp2, TP9, TP10` |
| `muse_2` / `muse_s` | Interaxon Muse 2 / Muse S via optional `pip install brainflow` (BLE) | `256 Hz` | `TP9, AF7, AF8, TP10` |
| `openbci_cyton` | OpenBCI Cyton 8-ch via optional `brainflow` (USB Serial dongle) | `250 Hz` | `CH1..CH8` |
| `openbci_cyton_daisy` | OpenBCI Cyton + Daisy 16-ch via optional `brainflow` | `125 Hz` | `CH1..CH16` |
| `openbci_ganglion` | OpenBCI Ganglion 4-ch via optional `brainflow` (BLE) | `200 Hz` | `CH1..CH4` |

### Closed-Loop Adaptation (`compute_closed_loop_target_hz`)
When paired with a live or synthetic `BciSession`, `compute_closed_loop_target_hz(current_band_powers, goal_band="alpha", current_beat_hz=...)` smoothly nudges the next AVS entrainment step (`max_step_hz <= 0.5 Hz`, clamped to `[1.5, 30.0] Hz`) toward the operator-selected target band without abrupt frequency jumps.

---

## 5. Minimal Python SDK Example (Offline WAV Export & Sealed BCI Stream)

```python
from veritas_desktop.workbench.avs_mind_machine import config_from_preset, export_avs_wav
from veritas_desktop.notary.bci_adapter import BciSession

# 1. Render a 60-second Alpha (10 Hz) binaural WAV offline (AudioStrobe stays safely OFF)
cfg = config_from_preset("alpha_calm", duration_s=60.0)
wav_info = export_avs_wav("alpha_session.wav", cfg)
print("WAV SHA-256:", wav_info["wav_sha256"])

# 2. Read a privacy-preserving spectral summary from the zero-hardware synthetic EEG board
with BciSession(profile="synthetic") as bci:
    epoch = bci.capture_epoch(duration_s=1.0)
    print("Dominant band:", epoch.dominant_band, "| raw_sha256:", epoch.raw_sha256)
```
