# -*- coding: utf-8 -*-
"""
Test Suite — Veritas Sovereign Notary Desk & Onboarding Modes
============================================================
Weryfikacja:
- Naprawy błędu UnboundLocalError przy renderowaniu przycisków w TimechainApp
- Kreatora pierwszego uruchomienia VeritasWelcomeWizardDialog z 3 trybami:
  (1) Ascetic Notary Desk (Tryb Notarialny / Prawny)
  (2) Full Sovereign Suite (Pełne Laboratorium GFX)
  (3) Ascetic Minimalist Widget (Minimalistyczny Widget)
- Natywnego Biurka Notariusza VeritasNotaryDeskDialog (hashowanie, stemplowanie, weryfikacja, rejestr)
"""
import os
import tempfile
import hashlib
import json
import pytest
from unittest.mock import MagicMock, patch

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QPoint, QRect
from PyQt5.QtGui import QPainter, QPixmap

from timechain_config import ConfigManager
from qt_dialogs import VeritasWelcomeWizardDialog, VeritasNotaryDeskDialog
import timechain_app_qt


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_button_rendering_no_unbound_local_error(qapp):
    """Weryfikuje, że pętla rysowania przycisków w _render_canvas nie rzuca błędu UnboundLocalError."""
    app_win = timechain_app_qt.TimechainWidgetQt()
    canvas = app_win.canvas_widget
    for tpl in ["3d_glass_plate", "glass_shadow", "minimalist", "classic_hud"]:
        app_win.config.set("widget_template", tpl)
        pix = QPixmap(300, 300)
        pix.fill(Qt.transparent)
        painter = QPainter(pix)
        try:
            # Wywołanie _render_canvas nie może rzucić wyjątku UnboundLocalError
            canvas._render_canvas(painter, app_win, tpl)
        finally:
            painter.end()
    app_win.close()


def test_welcome_wizard_modes(qapp):
    """Weryfikuje 3 tryby pracy w kreatorze powitalnym pierwszego startu."""
    cfg = ConfigManager()
    wizard = VeritasWelcomeWizardDialog(cfg)

    # 1. Sprawdzenie obecności 3 kart
    assert hasattr(wizard, "rb_legal")
    assert hasattr(wizard, "rb_full")
    assert hasattr(wizard, "rb_widget")

    # 2. Wybór trybu Notarialnego / Prawnego
    wizard.rb_legal.setChecked(True)
    wizard.finish_wizard()
    assert wizard.selected_mode == "legal"
    assert cfg.get("widget_template") == "glass_shadow"  # Transparentny / Animowany (Glass) jako standard

    # 3. Wybór trybu Widgetu
    wizard.rb_widget.setChecked(True)
    wizard.finish_wizard()
    assert wizard.selected_mode == "widget"
    assert cfg.get("widget_template") == "minimalist"

    # 4. Wybór trybu Pełnego
    wizard.rb_full.setChecked(True)
    wizard.finish_wizard()
    assert wizard.selected_mode == "full"
    assert cfg.get("widget_template") == "3d_glass_plate"

    # 5. Sprawdzenie apply_app_mode na TimechainWidgetQt
    app_win = timechain_app_qt.TimechainWidgetQt()
    try:
        app_win.apply_app_mode("legal")
        assert app_win.config.get("app_mode") == "legal"
        assert app_win.config.get("widget_template") == "glass_shadow"
    finally:
        app_win.close()


def test_notary_desk_dialog_workflow(qapp):
    """Weryfikuje pełny przepływ pracy w ascetycznym Biurku Notariusza."""
    cfg = ConfigManager()
    
    # Tworzymy plik tymczasowy do testowego ostemplowania
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
        tf.write(b"VERITAS_SOVEREIGN_NOTARY_TEST_CONTENT_12345")
        test_file_path = tf.name

    try:
        dialog = VeritasNotaryDeskDialog(cfg, [test_file_path])
        assert dialog.table_files.rowCount() == 1
        
        # Obliczony hash SHA-256
        expected_sha = hashlib.sha256(b"VERITAS_SOVEREIGN_NOTARY_TEST_CONTENT_12345").hexdigest()
        assert dialog.table_files.item(0, 3).text() == expected_sha

        # Wykonanie znakowania (z mockowanym submit_to_ots)
        with patch("timestamp_engine.submit_to_ots", return_value=test_file_path + ".ots"):
            with patch("sound_engine.KurantSoundResonator.play_preset"):
                dialog._execute_notarization_batch()

        # Sprawdzenie czy powstał plik dowodowy JSON
        proof_path = os.path.splitext(test_file_path)[0] + ".veritas.json"
        assert os.path.exists(proof_path)
        with open(proof_path, "r", encoding="utf-8") as pf:
            pdata = json.load(pf)
            assert pdata["file_sha256"] == expected_sha
            assert "VERITAS-" in pdata["seal_id"]

        # Weryfikacja pliku w weryfikatorze
        with patch("PyQt5.QtWidgets.QFileDialog.getOpenFileName", return_value=(test_file_path, "")):
            dialog._select_file_for_verification()
            assert "ZGODNA" in dialog.txt_verify_details.toPlainText()
            assert "WERYFIKACJA ZAKOŃCZONA" in dialog.lbl_verify_status_banner.text()

        # Sprzątanie
        if os.path.exists(proof_path):
            os.remove(proof_path)
    finally:
        if os.path.exists(test_file_path):
            os.remove(test_file_path)
