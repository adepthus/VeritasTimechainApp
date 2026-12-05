# -*- coding: utf-8 -*-
"""
Test Suite — Subtractive Synthesizer & Kurant Studio
=====================================================
Weryfikacja:
- Filtra rezonansowego SVF (Chamberlin State Variable Filter: LPF, HPF, BPF, Notch, Drive)
- 4-fazowej obwiedni ADSR (VCA & VCF)
- Generatora LFO z różnymi kształtami fal (Sine, Tri, Square, Saw, S&H)
- Wszystkich presetów syntezatora subtraktywnego (Sovereign Lead, Cyberpunk Bass, etc.)
- Odtwarzacza i rezonatora KurantSoundResonator (presety i tryb Custom)
- Wizualnego widgetu SynthEnvelopePreviewWidget i integracji z PyQtSettingsDialog
"""
import math
import struct
import pytest
from unittest.mock import MagicMock, patch

from PyQt5.QtWidgets import QApplication
import sound_engine
from sound_engine import (
    apply_state_variable_filter,
    generate_adsr_envelope,
    generate_lfo_signal,
    apply_subtractive_synth_delay,
    SubtractiveSynthVoice,
    SYNTH_PRESETS,
    KurantSoundResonator,
    generate_wav_bytes,
)
from timechain_config import ConfigManager
from qt_dialogs import PyQtSettingsDialog, SynthEnvelopePreviewWidget


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_svf_filter_modes_and_saturation():
    """Weryfikuje filtry SVF (LPF, HPF, BPF, Notch) oraz nasycenie Drive."""
    sample_rate = 44100
    dur = 0.05
    n = int(sample_rate * dur)
    # Sygnał testowy: suma niskiej (100 Hz) i wysokiej (8000 Hz) częstotliwości
    samples = [
        math.sin(2 * math.pi * 100 * (i / sample_rate)) + math.sin(2 * math.pi * 8000 * (i / sample_rate))
        for i in range(n)
    ]
    
    # 1. Lowpass
    lp = apply_state_variable_filter(samples, sample_rate, filter_type="lowpass", cutoff_hz=1000.0, resonance=1.5, drive=1.2)
    assert len(lp) == n
    assert not any(math.isnan(x) or math.isinf(x) for x in lp)
    
    # 2. Highpass
    hp = apply_state_variable_filter(samples, sample_rate, filter_type="highpass", cutoff_hz=3000.0, resonance=1.5)
    assert len(hp) == n
    assert not any(math.isnan(x) or math.isinf(x) for x in hp)

    # 3. Bandpass
    bp = apply_state_variable_filter(samples, sample_rate, filter_type="bandpass", cutoff_hz=2000.0, resonance=3.0)
    assert len(bp) == n

    # 4. Notch
    notch = apply_state_variable_filter(samples, sample_rate, filter_type="notch", cutoff_hz=1000.0, resonance=2.0)
    assert len(notch) == n


def test_adsr_envelope_phases():
    """Weryfikuje fazy Attack, Decay, Sustain, Release w obwiedni ADSR."""
    sample_rate = 1000
    n = 1000  # 1 sekunda
    # Atak: 100ms, Decay: 200ms, Sustain: 0.4 (40%), Release: 300ms
    env = generate_adsr_envelope(n, sample_rate=sample_rate, attack_s=0.1, decay_s=0.2, sustain_level=0.4, release_s=0.3)
    
    assert len(env) == n
    assert env[0] >= 0.0
    # Koniec ataku powinien osiągać ~1.0
    assert max(env) > 0.95
    # W fazie sustain wartość powinna być bliska 0.4
    sustain_idx = 400
    assert abs(env[sustain_idx] - 0.4) < 0.05
    # Na samym końcu wybrzmiewania wartość powinna spaść do blisko zera
    assert env[-1] < 0.1


def test_lfo_shapes_and_bounds():
    """Weryfikuje generator LFO dla różnych kształtów fal."""
    n = 500
    for shape in ["sine", "triangle", "square", "saw", "random"]:
        sig = generate_lfo_signal(n, sample_rate=44100, rate_hz=5.0, shape=shape, depth=0.3)
        assert len(sig) == n
        assert max(sig) <= 0.3001
        assert min(sig) >= -0.3001


def test_subtractive_synth_all_presets_wav_generation():
    """Weryfikuje generowanie próbek i nagłówków WAV dla każdego presetu syntezatora."""
    assert len(SYNTH_PRESETS) >= 8
    
    for key, p in SYNTH_PRESETS.items():
        wav = generate_wav_bytes(frequency=p.get("freq", 440.0), duration=0.1, volume=0.5, wave_type=key)
        assert len(wav) > 44
        assert wav[:4] == b'RIFF'
        assert wav[8:12] == b'WAVE'
        # Sprawdzenie czy próbki nie są puste / przesterowane
        pcm_bytes = wav[44:]
        shorts = struct.unpack(f'<{len(pcm_bytes)//2}h', pcm_bytes)
        assert len(shorts) > 0
        assert max(shorts) <= 32767
        assert min(shorts) >= -32768


def test_kurant_sound_resonator_presets_and_custom():
    """Weryfikuje rezonator KurantSoundResonator ze wszystkimi presetami i trybem Custom."""
    # Presety powinny zawierać zarówno klasyczne dzwony, jak i syntezatory
    assert "sovereign_chime" in KurantSoundResonator.PRESETS
    assert "synth_sovereign_lead" in KurantSoundResonator.PRESETS
    assert "synth_cyberpunk_bass" in KurantSoundResonator.PRESETS
    assert "synth_custom" in KurantSoundResonator.PRESETS

    # Test odtwarzania mockowanego
    with patch("sound_engine.play_sound_async") as mock_play, patch(
        "sound_engine.is_quiet_hours_active", return_value=False
    ):
        KurantSoundResonator.play_preset("synth_sovereign_lead")
        assert mock_play.called


def test_settings_dialog_kurant_synth_ui(qapp):
    """Weryfikuje budowę interfejsu studia syntezatora w oknie dialogowym ustawień."""
    cfg = ConfigManager()
    dialog = PyQtSettingsDialog(cfg)

    assert hasattr(dialog, "synth_preview_widget")
    assert isinstance(dialog.synth_preview_widget, SynthEnvelopePreviewWidget)
    assert hasattr(dialog, "combo_synth_preset")
    assert hasattr(dialog, "slider_synth_cutoff")
    assert hasattr(dialog, "slider_synth_vca_a")

    # Sprawdzenie słownika parametrów syntezy
    synth_dict = dialog.get_current_synth_dict()
    assert "vco1_wave" in synth_dict
    assert "filter_cutoff" in synth_dict
    assert "vca_attack" in synth_dict
    assert "lfo_rate" in synth_dict

    # Symulacja wyboru presetu
    dialog.combo_synth_preset.setCurrentIndex(dialog.combo_synth_preset.findData("synth_cyberpunk_bass"))
    assert dialog.slider_synth_cutoff.value() == 1400

    # Test symulacji live preview
    with patch("sound_engine.KurantSoundResonator.play_custom_synth") as mock_custom:
        dialog.test_synth_live()
        assert mock_custom.called


def test_settings_dialog_spacebar_playback(qapp):
    """Weryfikuje odsłuchiwanie dźwięku syntezatora po naciśnięciu klawisza Spacji."""
    from PyQt5.QtGui import QKeyEvent
    from PyQt5.QtCore import QEvent, Qt

    cfg = ConfigManager()
    dialog = PyQtSettingsDialog(cfg)

    with patch.object(dialog, "test_synth_live") as mock_live:
        # Symulacja naciśnięcia spacji
        key_event = QKeyEvent(QEvent.KeyPress, Qt.Key_Space, Qt.NoModifier)
        dialog.keyPressEvent(key_event)
        assert mock_live.called
