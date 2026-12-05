#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Testy jednostkowe i integracyjne dla Telemetrii P2P Mesh na HUD, Live Customizera,
nadajnika/odtwarzacza VSAF Stream, eksportu Dual-Proof, HWI Wizarda oraz koordynatora Multi-Sig.
"""
import json
import pytest
from unittest.mock import MagicMock
from PyQt5.QtWidgets import QApplication, QWidget

from timechain_config import ConfigManager

@pytest.fixture(autouse=True)
def qapp():
    return QApplication.instance() or QApplication([])


def test_p2p_mesh_config_defaults(tmp_path):
    """Weryfikacja domyślnych kluczy konfiguracji dla P2P Mesh na HUD."""
    cfg_file = str(tmp_path / "test_config.json")
    cfg = ConfigManager(filename=cfg_file)
    assert cfg.get("hud_show_mesh_telemetry") is True
    assert cfg.get("mesh_auto_gossip_on_stamp") is True
    assert cfg.get("mesh_peer_score_threshold") == 0.5


def test_p2p_mesh_customizer_registration():
    """Weryfikacja obecności modułu Telemetrii P2P Mesh w Live Customizerze."""
    from qt_customizer import LiveCustomizerDialog
    mock_main = MagicMock()
    mock_main.config = ConfigManager()
    dlg = LiveCustomizerDialog(mock_main)
    item_keys = [k for k, _ in dlg.hud_items]
    assert "hud_show_mesh_telemetry" in item_keys


def test_stream_broadcaster_and_player_dialogs(tmp_path):
    """Weryfikacja działania nadajnika VSAF i weryfikatora strumienia."""
    from qt_dialogs import PyQtStreamBroadcasterDialog, PyQtStreamPlayerDialog
    
    cfg_file = str(tmp_path / "cfg.json")
    cfg = ConfigManager(filename=cfg_file)
    mock_main = MagicMock()
    mock_main.config = cfg
    mock_main.blockheight = 961638
    mock_main.blockheight_b = 964288
    
    # Inicjalizacja Broadcastera
    b_dlg = PyQtStreamBroadcasterDialog(parent=mock_main, config=cfg)
    assert b_dlg.windowTitle() == "🌊 Veritas Stream Broadcaster (VSAF v1.0)"
    
    # Utworzenie pliku testowego i strumieniowanie
    test_file = str(tmp_path / "sample_data.bin")
    with open(test_file, "wb") as fp:
        fp.write(b"VERITAS_TIMECHAIN_STREAMING_TEST_PAYLOAD_" * 100)
        
    b_dlg.edit_file.setText(test_file)
    b_dlg._on_toggle_stream()
    assert b_dlg.encryptor is not None
    assert len(b_dlg.encryptor.get_current_rolling_hash_hex()) == 64
    
    # Inicjalizacja Playera
    p_dlg = PyQtStreamPlayerDialog(parent=mock_main, config=cfg)
    assert p_dlg.windowTitle() == "▶️ Odtwarzacz i Weryfikator Strumienia VSAF"


def test_dual_proof_export_dialog(tmp_path):
    """Weryfikacja formatu eksportu paczki dowodowej Dual-Chain (.veritas.json)."""
    from qt_dialogs import PyQtDualProofExportDialog
    
    cfg_file = str(tmp_path / "cfg.json")
    cfg = ConfigManager(filename=cfg_file)
    mock_main = MagicMock()
    mock_main.config = cfg
    mock_main.blockheight = 961638
    mock_main.blockheight_b = 964288
    mock_main.seal_id = "0x4a9f81bc20d7e311"
    
    d_dlg = PyQtDualProofExportDialog(parent=mock_main, config=cfg)
    payload_str = d_dlg.preview.toPlainText()
    data = json.loads(payload_str)
    
    assert "veritas_protocol_version" in data
    assert "dual_seal_id" in data
    assert "chain_a" in data
    assert "chain_b" in data
    assert "timestamp_utc" in data


def test_hwi_wizard_and_multisig_dialogs(tmp_path):
    """Weryfikacja dialogów HWI USB i koordynatora Multi-Sig."""
    from qt_dialogs import PyQtHWIDeviceWizard, PyQtMultiSigCoordinatorDialog
    
    cfg_file = str(tmp_path / "cfg.json")
    cfg = ConfigManager(filename=cfg_file)
    mock_main = MagicMock()
    mock_main.config = cfg
    
    # HWI Wizard
    hwi_dlg = PyQtHWIDeviceWizard(parent=mock_main, config=cfg)
    assert hwi_dlg.table.rowCount() >= 1
    
    # MultiSig Coordinator
    msig_dlg = PyQtMultiSigCoordinatorDialog(parent=mock_main, config=cfg)
    # Deterministyczny, wyłącznie testowy PSBT 2-of-3 P2WSH (1 wejście 100000 sat -> 99000 sat).
    # Klucze z publicznych etykiet sha256('veritas-test-fixture-key-{1,2,3}'), poprzednia tx fikcyjna,
    # brak realnych środków. Zastępuje obcięty fixture 'cHNidP8BAFICAAAA...' (parser słusznie odrzucał:
    # 'Failed to read 82 bytes').
    # Jeden podpis z dwóch wymaganych -> status '1 / 2'.
    msig_dlg.edit_psbt.setPlainText("cHNidP8BAFICAAAAAbn+89tIR1NZVfYQY7PAkUCnXHL0GXCMaY71YVUIGz9aAAAAAAD9////AbiCAQAAAAAAFgAU/Ws4lPGfAC1e9yPlaru8E2gCdSYAAAAAAAEBK6CGAQAAAAAAIgAg6h169vD1UoyHKep58K9NFp+/lDkVaYGbT19NSZMuwLQiAgKqgkrtQJtKCQnHEItcvEeIJpUS8ZW3tQgUapO9uleS1UcwRAIgR0CA8PnS9sE1Ivw6nwYLgA1/8w3qkWYwec2Ga31Bp2UCIEfI6z0r8vqlDojZqW7xHXE1WaWJ0FbJ9+19KM8g2zTQAQEFaVIhAqqCSu1Am0oJCccQi1y8R4gmlRLxlbe1CBRqk726V5LVIQOW6EpQAZrlidy1iY00iwd9P9RP/BbnGcjZ6vtOu8BfHyED2+aMAiJr5D1ZTp1AdsvFpuO5j3FMOOCJ7Z4MFf341YFTrgAA")
    msig_dlg._on_inspect()
    assert ("1/2" in msig_dlg.lbl_status.text() or "1 / 2" in msig_dlg.lbl_status.text())
