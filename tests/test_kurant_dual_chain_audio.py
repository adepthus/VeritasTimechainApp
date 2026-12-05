# -*- coding: utf-8 -*-
"""
Unit tests for Kurant Dual-Chain Audio configuration, .wav / .mp3 playback,
and unified UX/UI in SettingsDialog.
"""

import os
import tempfile
import pytest
from unittest.mock import patch, MagicMock

from timechain_config import ConfigManager
from sound_engine import KurantSoundResonator, play_audio_file
from qt_dialogs import PyQtSettingsDialog


def test_dual_chain_sound_config_defaults():
    """Weryfikuje domyślne ustawienia konfiguracji dźwięku dla łańcuchów A i B."""
    cfg = ConfigManager()
    
    # Chain A: Blake2b
    assert cfg.get("kurant_chain_a_enabled", True) is True
    assert cfg.get("kurant_chain_a_source_type", "preset") == "preset"
    assert cfg.get("kurant_chain_a_preset", "synth_cyberpunk_bass") == "synth_cyberpunk_bass"
    assert cfg.get("kurant_chain_a_file_path", "") == ""
    assert cfg.get("kurant_chain_a_volume", 80) == 80
    
    # Chain B: Core
    assert cfg.get("kurant_chain_b_enabled", True) is True
    assert cfg.get("kurant_chain_b_source_type", "preset") == "preset"
    assert cfg.get("kurant_chain_b_preset", "sovereign_chime") == "sovereign_chime"
    assert cfg.get("kurant_chain_b_file_path", "") == ""
    assert cfg.get("kurant_chain_b_volume", 80) == 80

    # Helper get_chain_sound_config
    cfg_a = cfg.get_chain_sound_config("a")
    assert cfg_a["enabled"] is True
    assert cfg_a["preset"] == "synth_cyberpunk_bass"
    assert cfg_a["volume"] == 80

    cfg_b = cfg.get_chain_sound_config("core")
    assert cfg_b["enabled"] is True
    assert cfg_b["preset"] == "sovereign_chime"
    assert cfg_b["volume"] == 80


def test_play_audio_file_validation():
    """Weryfikuje walidację plików audio (.wav, .mp3) i obsługę błędów."""
    # Nieistniejący plik
    assert play_audio_file("/sciezka/ktora/nie/istnieje/sound.wav") is False

    # Nieobsługiwany format
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
        tf.write(b"not an audio")
        tmp_txt = tf.name
    try:
        assert play_audio_file(tmp_txt) is False
    finally:
        os.remove(tmp_txt)

    # Poprawny plik WAV (pusty nagłówek RIFF do testu walidacji)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tf.write(b"RIFF....WAVEfmt ....data....")
        tmp_wav = tf.name
    try:
        with patch("subprocess.run") as mock_sub:
            res = play_audio_file(tmp_wav, volume_factor=0.7)
            assert res is True
    finally:
        os.remove(tmp_wav)

    # Poprawny plik MP3
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
        tf.write(b"ID3fake_mp3_content")
        tmp_mp3 = tf.name
    try:
        with patch("subprocess.run") as mock_sub:
            res = play_audio_file(tmp_mp3, volume_factor=0.5)
            assert res is True
    finally:
        os.remove(tmp_mp3)


def test_kurant_sound_resonator_play_chain_sound():
    """Weryfikuje logikę routingu dźwięków per-łańcuch w KurantSoundResonator."""
    cfg = ConfigManager()
    KurantSoundResonator.config = cfg

    # 1. Łańcuch A wyłączony
    cfg.set("kurant_chain_a_enabled", False)
    with patch.object(KurantSoundResonator, "play_preset") as mock_preset:
        KurantSoundResonator.play_chain_sound("a")
        mock_preset.assert_not_called()

    # 2. Łańcuch A włączony, preset
    cfg.set("kurant_chain_a_enabled", True)
    cfg.set("kurant_chain_a_source_type", "preset")
    cfg.set("kurant_chain_a_preset", "synth_cyberpunk_bass")
    with patch.object(KurantSoundResonator, "play_preset") as mock_preset:
        KurantSoundResonator.play_chain_sound("a")
        mock_preset.assert_called_once()
        args, kwargs = mock_preset.call_args
        assert args[0] == "synth_cyberpunk_bass"

    # 3. Łańcuch B włączony, plik audio (.mp3)
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
        tf.write(b"ID3...")
        tmp_mp3 = tf.name
    try:
        cfg.set("kurant_chain_b_enabled", True)
        cfg.set("kurant_chain_b_source_type", "file")
        cfg.set("kurant_chain_b_file_path", tmp_mp3)
        with patch("sound_engine.play_audio_file", return_value=True) as mock_file_play:
            KurantSoundResonator.play_chain_sound("b")
            mock_file_play.assert_called_once()
            args, _ = mock_file_play.call_args
            assert args[0] == tmp_mp3
    finally:
        os.remove(tmp_mp3)


def test_settings_dialog_dual_chain_ui(qapp):
    """Weryfikuje integrację UX/UI dla konfiguracji dźwięków łańcuchów w PyQtSettingsDialog."""
    cfg = ConfigManager()
    dlg = PyQtSettingsDialog(cfg)

    # Sprawdź obecność kontrolek
    assert hasattr(dlg, "chk_chain_a_enable")
    assert hasattr(dlg, "combo_chain_a_source")
    assert hasattr(dlg, "combo_chain_a_preset")
    assert hasattr(dlg, "edit_chain_a_file")
    assert hasattr(dlg, "slider_chain_a_vol")
    assert hasattr(dlg, "btn_test_chain_a")

    assert hasattr(dlg, "chk_chain_b_enable")
    assert hasattr(dlg, "combo_chain_b_source")
    assert hasattr(dlg, "combo_chain_b_preset")
    assert hasattr(dlg, "edit_chain_b_file")
    assert hasattr(dlg, "slider_chain_b_vol")
    assert hasattr(dlg, "btn_test_chain_b")

    # Reaktywność: przełączenie źródła na plik
    dlg.combo_chain_a_source.setCurrentIndex(dlg.combo_chain_a_source.findData("file"))
    assert dlg.combo_chain_a_preset.isEnabled() is False
    assert dlg.edit_chain_a_file.isEnabled() is True
    assert dlg.btn_browse_a.isEnabled() is True

    # Reaktywność: wyłączenie łańcucha
    dlg.chk_chain_a_enable.setChecked(False)
    assert dlg.combo_chain_a_source.isEnabled() is False
    assert dlg.slider_chain_a_vol.isEnabled() is False
    assert dlg.btn_test_chain_a.isEnabled() is False

    # Zapis ustawień
    dlg.chk_chain_a_enable.setChecked(True)
    dlg.slider_chain_a_vol.setValue(65)
    dlg.edit_chain_a_file.setText("/path/to/custom_sound.wav")
    dlg.save_settings()

    cfg = dlg.config
    assert cfg.get("kurant_chain_a_enabled") is True
    assert cfg.get("kurant_chain_a_volume") == 65
    assert cfg.get("kurant_chain_a_file_path") == "/path/to/custom_sound.wav"

    dlg.close()
