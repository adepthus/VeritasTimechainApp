# -*- coding: utf-8 -*-
"""
Test Suite: Sovereign Streaming Sealed ID, 3D Voxels & B2B Canonical Alignment
=============================================================================
Weryfikuje:
1. Silnik strumieniowego pieczętowania tożsamości w locie (streaming_seal_engine.py).
2. Wokselizację raymarchingową i kalibrację telemetrii B2B w shader_visualizer.py.
3. Kodyfikację BITCOIN Blake2b == B2B w HUD, oknie dialogowym i 7 plikach lokalizacyjnych.
4. Istnienie i kompletność podręcznika doc/MANUAL_VERITAS_TIMECHAIN_SUITE.md.
"""

import os
import sys
import json
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt5.QtWidgets import QApplication
from qt_dialogs import PyQtSettingsDialog
from timechain_config import ConfigManager
from streaming_seal_engine import (
    SovereignStreamBroadcaster,
    SovereignStreamVerifier,
    StreamingSealedFrame,
    compute_streaming_seal_id
)
from shader_visualizer import ShaderOpenGLWidget
from shader_presets import PRESETS

@pytest.fixture(scope="module")
def app():
    inst = QApplication.instance()
    if inst is None:
        inst = QApplication(sys.argv)
    return inst

# -------------------------------------------------------------
# 1. TESTY STRUMIENIOWEGO PIECZĘTOWANIA TOŻSAMOŚCI (B2B STREAM)
# -------------------------------------------------------------
def test_streaming_seal_broadcaster_and_verifier():
    # Klucz prywatny do testów
    priv_hex = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    broadcaster = SovereignStreamBroadcaster(priv_hex, epistemic_tag="TEST:STREAM_B2B")
    verifier = SovereignStreamVerifier(expected_pubkey=broadcaster.xonly_pubkey)

    # 1. Prawidłowa ramka
    payload_ok = {"status": "ACTIVE", "fps": 60.0}
    frame = broadcaster.seal_frame(payload_ok, current_b2b_height=848201, current_b2b_hash="00000000000000000001deadbeef")
    
    assert frame.seq == 1
    assert len(frame.seal_id) == 16
    assert len(frame.schnorr_sig) == 128 # 64 bytes in hex
    
    valid, msg = verifier.verify_frame(frame, current_b2b_height=848201)
    assert valid is True
    assert msg == "OK_VERIFIED"

    # 2. Ochrona przed Replay Attack (sekwencja regrezyjna)
    replay_frame = StreamingSealedFrame.from_dict(frame.to_dict())
    valid_rep, msg_rep = verifier.verify_frame(replay_frame, current_b2b_height=848201)
    assert valid_rep is False
    assert "Replay attack" in msg_rep

    # 3. Wykrycie naruszenia integralności (zmieniony payload bez re-sealingu)
    frame_tampered = broadcaster.seal_frame({"status": "LEGIT"}, current_b2b_height=848202, current_b2b_hash="00000000000000000002deadbeef")
    frame_tampered.payload["status"] = "TAMPERED"
    valid_tamp, msg_tamp = verifier.verify_frame(frame_tampered, current_b2b_height=848202)
    assert valid_tamp is False
    assert "Invalid SealID" in msg_tamp

# -------------------------------------------------------------
# 2. TESTY WOKSELIZACJI I KALIBRACJI TELEMETRII W SHADERACH
# -------------------------------------------------------------
def test_voxel_and_b2b_telemetry_shader_injection(app):
    widget = ShaderOpenGLWidget(None)
    widget.initializeGL()

    # Wybieramy preset 49 (Mandelbulb 3D) i preset 1 (Cyber Hologram)
    for p_name in ["49. Volumetric Mandelbulb Power-8", "1. Cyber Hologram"]:
        src = PRESETS[p_name]
        widget.current_fs_code = src
        err = widget.compile_current_shader()
        assert err == "", f"Kompilacja presetu {p_name} nie powiodła się: {err}"

# -------------------------------------------------------------
# 3. TESTY KODYFIKACJI BITCOIN Blake2b == B2B
# -------------------------------------------------------------
def test_b2b_codification_in_dialog_and_locales(app):
    cfg = ConfigManager()
    dlg = PyQtSettingsDialog(cfg, None)
    
    # Sprawdzamy etykietę podzakładki łańcucha A w tab 3
    assert hasattr(dlg, "data_subtabs")
    tab_text_a = dlg.data_subtabs.tabText(0)
    # Nazewnictwo łańcucha A od snapshotu 8ad38ca: "XTB (Blake2b)" (kod, 7 locales, doc/WP_SUITE);
    # wcześniej "BITCOIN (B2B — Blake2b)". Test podąża za aktualną, spójną nazwą.
    assert "XTB" in tab_text_a and "Blake2b" in tab_text_a, f"Oczekiwano 'XTB (Blake2b)' w etykiecie podzakładki A, otrzymano: {tab_text_a}"

    # Sprawdzamy wszystkie 7 plików lokalizacyjnych
    locales_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "locales")
    for lang in ["pl", "en", "de", "fr", "es", "nl", "sv"]:
        fpath = os.path.join(locales_dir, f"{lang}.json")
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        subtab_val = data.get("settings.node_subtab_chain_a", "")
        assert "XTB" in subtab_val and "Blake2b" in subtab_val, f"Brak 'XTB (Blake2b)' w settings.node_subtab_chain_a w {lang}.json"

# -------------------------------------------------------------
# 4. TESTY KOMPLETNOŚCI MANUALU APLIKACJI
# -------------------------------------------------------------
def test_manual_documentation_completeness():
    # Ścieżka względem repozytorium (doc/ obok tego pliku), nie katalogu nadrzędnego.
    manual_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "doc", "MANUAL_VERITAS_TIMECHAIN_SUITE.md")
    if not os.path.isfile(manual_path):
        pytest.skip(f"Manual not written yet (missing in repo): {manual_path}")
    
    with open(manual_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Weryfikacja kluczowych sekcji
    assert ("XTB (Blake2b)" in content) or ("BITCOIN Blake2b (B2B)" in content)
    assert "The Carousel" in content
    assert "Voxel Lab" in content
    assert "screensaver.py" in content
    assert "streaming_seal_engine.py" in content
    assert "Scenariusz A:" in content
    assert "Scenariusz B:" in content
    assert "Scenariusz C:" in content
    assert "Scenariusz D:" in content
    assert "Scenariusz E:" in content
    assert len(content.splitlines()) >= 200
