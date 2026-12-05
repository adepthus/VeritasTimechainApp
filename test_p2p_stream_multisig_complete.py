# -*- coding: utf-8 -*-
"""
Test Suite: P2P Mesh, Veritas Stream Engine, and Multi-Sig Coordinator UX/UI
=============================================================================
Weryfikacja poprawności działania interfejsów Qt i modułów bazowych:
  1. PyQtMeshMonitorDialog (węzły, statystyki, broadcast pieczęci, tabele, stan Noise NK)
  2. PyQtStreamBroadcasterDialog (generowanie VSAF v1.0, live telemetry, rolling hash matrix, zapis do pliku)
  3. PyQtStreamPlayerDialog (weryfikacja integralności AAD, parsowanie klatek, eksport danych)
  4. PyQtMultiSigCoordinatorDialog (analiza PSBT, 3 karty sygnatariuszy, kworum 2-of-3, Air-Gap QR, finalizacja)
"""

import os
import sys
import tempfile
import pytest
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# Inicjalizacja instancji QApplication dla testów bezgłowych (offscreen)
app = QApplication.instance()
if app is None:
    app = QApplication(["--platform", "offscreen", sys.argv[0]])

from qt_dialogs import (
    PyQtMeshMonitorDialog,
    PyQtStreamBroadcasterDialog,
    PyQtStreamPlayerDialog,
    PyQtMultiSigCoordinatorDialog,
    PyQtDualProofExportDialog,
    PyQtHWIDeviceWizard
)
from mesh_runtime import MeshRuntime
from veritas_stream_engine import VeritasStreamEncryptor, VeritasStreamDecryptor
from multisig_engine import parse_psbt_info, finalize_psbt
from airgap_qr import AirGapQRCodec, generate_qr_pixmap


class DummyParent:
    """Mock obiektu TimechainApp dla testów jednostkowych."""
    def __init__(self):
        self.blockheight = 961638
        self.blockheight_b = 964291
        self.blockhash = "000000000000000000002e54f5ee1567dca91a3e169d983e30786956a617ca5f"
        self.blockhash_b = "000000000000000000015ed08c23cb5dbe948213e6491207121e1d512e02cdc3"
        self.seal_id = "0x4a9f81bc20d7e311"
        self.current_swatch_beat = "@509"
        self.config = {
            "mesh_port": 18333,
            "mesh_listen_lan": False,
            "mesh_autostart": False
        }
        self.mesh_runtime = MeshRuntime(self.config, dry_run=True)

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, val):
        self.config[key] = val

    def save(self):
        pass


def test_mesh_monitor_dialog():
    parent = DummyParent()
    dlg = PyQtMeshMonitorDialog(parent=parent, runtime=parent.mesh_runtime)
    
    assert dlg.tabs.count() == 3
    assert dlg.card_nodes.lbl_val.text() is not None
    assert dlg.card_sessions.lbl_val.text() is not None
    assert dlg.card_port.lbl_val.text() == "18333"

    # Start dry-run mesh
    dlg._on_start()
    assert parent.mesh_runtime.running is True
    dlg.refresh()
    assert "AKTYWNY" in dlg.badge_status.text()

    # Add peer manually
    dlg.edit_addr.setText("192.168.1.100")
    dlg._on_add()
    dlg.refresh()
    assert dlg.table.rowCount() >= 1

    # Broadcast seal
    dlg._on_broadcast_seal()
    snap = parent.mesh_runtime.snapshot()
    assert snap["gossip"]["total_events"] >= 1

    # Stop mesh
    dlg._on_stop()
    assert parent.mesh_runtime.running is False
    dlg.close()


def test_stream_broadcaster_dialog():
    parent = DummyParent()
    dlg = PyQtStreamBroadcasterDialog(parent=parent)

    assert "Veritas" in dlg.windowTitle()
    assert dlg.lbl_rolling_hash is not None
    assert dlg.badge_status.text() == "● GOTOWY DO NADAWANIA"

    # Start live stream
    dlg._on_toggle_stream()
    assert dlg.is_streaming is True
    assert "STRUMIENIOWANIE" in dlg.badge_status.text()
    assert dlg.encryptor is not None

    # Simulate ticks
    dlg._on_live_tick()
    dlg._on_live_tick()
    assert dlg._emitted_chunks >= 2
    assert len(dlg._stream_buffer) > 0

    # Stop stream
    dlg._on_toggle_stream()
    assert dlg.is_streaming is False
    assert "ZAKOŃCZONY" in dlg.badge_status.text()

    # Save to temp file
    with tempfile.NamedTemporaryFile(suffix=".vsaf", delete=False) as tf:
        temp_vsaf_path = tf.name

    try:
        with open(temp_vsaf_path, "wb") as f:
            f.write(dlg._stream_buffer)
        assert os.path.getsize(temp_vsaf_path) > 0
    finally:
        if os.path.exists(temp_vsaf_path):
            os.remove(temp_vsaf_path)
    dlg.close()


def test_stream_player_dialog():
    # Przygotuj plik .vsaf
    key = b"veritas_desktop_session_master_key"
    import hashlib
    master_key = hashlib.sha256(key).digest()
    encryptor = VeritasStreamEncryptor(master_key, stream_context_name="TestPlayerStream")
    
    hdr = encryptor.write_header({"source": "pytest", "chain_a": 961638})
    f1 = encryptor.process_chunk(b"Hello Veritas World Frame 1", is_final=False, live_blockheight=961638)
    f2 = encryptor.process_chunk(b"Hello Veritas World Frame 2", is_final=True, live_blockheight=961638)
    full_stream = hdr + f1 + f2

    with tempfile.NamedTemporaryFile(suffix=".vsaf", delete=False) as tf:
        tf.write(full_stream)
        temp_vsaf_path = tf.name

    try:
        dlg = PyQtStreamPlayerDialog()
        dlg.edit_path.setText(temp_vsaf_path)
        dlg._on_verify()

        assert "100% ZWERYFIKOWANY" in dlg.lbl_verdict.text()
        assert dlg.table.rowCount() == 2
        assert dlg.table.item(0, 4).text() == "✓ ZGODNY"
        assert dlg.table.item(0, 5).text() == "✓ POPRAWNY"
        dlg.close()
    finally:
        if os.path.exists(temp_vsaf_path):
            os.remove(temp_vsaf_path)


def test_multisig_coordinator_dialog():
    dlg = PyQtMultiSigCoordinatorDialog()
    
    # Deterministyczny, wyłącznie testowy PSBT 2-of-3 P2WSH (1 wejście 100000 sat -> 99000 sat).
    # Klucze z publicznych etykiet sha256('veritas-test-fixture-key-{1,2,3}'), poprzednia tx fikcyjna,
    # brak realnych środków. Zastępuje obcięty fixture 'cHNidP8BAFICAAAA...' (parser słusznie odrzucał:
    # 'Failed to read 82 bytes').
    # Dwa podpisy (kworum 2-of-3) -> finalizacja możliwa.
    mock_psbt = "cHNidP8BAFICAAAAAbn+89tIR1NZVfYQY7PAkUCnXHL0GXCMaY71YVUIGz9aAAAAAAD9////AbiCAQAAAAAAFgAU/Ws4lPGfAC1e9yPlaru8E2gCdSYAAAAAAAEBK6CGAQAAAAAAIgAg6h169vD1UoyHKep58K9NFp+/lDkVaYGbT19NSZMuwLQiAgKqgkrtQJtKCQnHEItcvEeIJpUS8ZW3tQgUapO9uleS1UcwRAIgR0CA8PnS9sE1Ivw6nwYLgA1/8w3qkWYwec2Ga31Bp2UCIEfI6z0r8vqlDojZqW7xHXE1WaWJ0FbJ9+19KM8g2zTQASICA5boSlABmuWJ3LWJjTSLB30/1E/8FucZyNnq+067wF8fRzBEAiBZln+H++1gPkVTJwz04lQ+r8teHzLJOsXUZFrJVwXWIQIgMiVwR8nx1O/3kHICtlNeLj4u6ncP5aLlbfi7XK/hFL8BAQVpUiECqoJK7UCbSgkJxxCLXLxHiCaVEvGVt7UIFGqTvbpXktUhA5boSlABmuWJ3LWJjTSLB30/1E/8FucZyNnq+067wF8fIQPb5owCImvkPVlOnUB2y8Wm47mPcUw44IntngwV/fjVgVOuAAA="
    dlg.edit_psbt.setPlainText(mock_psbt)
    dlg._on_inspect()

    assert dlg._current_psbt_info is not None
    assert dlg.card_s1.lbl_badge.text() is not None
    assert dlg.card_s2.lbl_badge.text() is not None
    assert dlg.card_s3.lbl_badge.text() is not None

    # Test AirGap QR frames
    frames = AirGapQRCodec.encode_psbt_to_qr_frames(mock_psbt)
    assert len(frames) >= 1
    pix = generate_qr_pixmap(frames[0], size=100)
    assert pix is not None

    # Test finalize function
    ok, raw, msg = finalize_psbt(mock_psbt)
    assert ok is True
    assert len(raw) > 0
    dlg.close()


def test_dual_proof_and_hwi_dialogs():
    parent = DummyParent()
    dlg_proof = PyQtDualProofExportDialog(parent=parent)
    assert "veritas_protocol_version" in dlg_proof.preview.toPlainText()
    dlg_proof.close()

    dlg_hwi = PyQtHWIDeviceWizard(parent=parent)
    assert dlg_hwi.table.rowCount() >= 1
    dlg_hwi.close()

def test_finalize_psbt_rejects_tampered_signature():
    """Fail-closed: zmodyfikowany podpis częściowy blokuje finalizację."""
    import pytest
    pytest.importorskip("embit")
    from embit.psbt import PSBT
    p = PSBT.from_base64("cHNidP8BAFICAAAAAbn+89tIR1NZVfYQY7PAkUCnXHL0GXCMaY71YVUIGz9aAAAAAAD9////AbiCAQAAAAAAFgAU/Ws4lPGfAC1e9yPlaru8E2gCdSYAAAAAAAEBK6CGAQAAAAAAIgAg6h169vD1UoyHKep58K9NFp+/lDkVaYGbT19NSZMuwLQiAgKqgkrtQJtKCQnHEItcvEeIJpUS8ZW3tQgUapO9uleS1UcwRAIgR0CA8PnS9sE1Ivw6nwYLgA1/8w3qkWYwec2Ga31Bp2UCIEfI6z0r8vqlDojZqW7xHXE1WaWJ0FbJ9+19KM8g2zTQASICA5boSlABmuWJ3LWJjTSLB30/1E/8FucZyNnq+067wF8fRzBEAiBZln+H++1gPkVTJwz04lQ+r8teHzLJOsXUZFrJVwXWIQIgMiVwR8nx1O/3kHICtlNeLj4u6ncP5aLlbfi7XK/hFL8BAQVpUiECqoJK7UCbSgkJxxCLXLxHiCaVEvGVt7UIFGqTvbpXktUhA5boSlABmuWJ3LWJjTSLB30/1E/8FucZyNnq+067wF8fIQPb5owCImvkPVlOnUB2y8Wm47mPcUw44IntngwV/fjVgVOuAAA=")
    pub = next(iter(p.inputs[0].partial_sigs))
    sig = bytearray(p.inputs[0].partial_sigs[pub])
    sig[10] ^= 0x01  # bajt wewnątrz wartości r podpisu DER
    p.inputs[0].partial_sigs[pub] = bytes(sig)
    ok, raw, msg = finalize_psbt(p.to_base64())
    assert ok is False
    assert raw == ""
    info = parse_psbt_info(p.to_base64())
    assert info["is_finalizable"] is False
