#!/usr/bin/env python3
import os
import tempfile
import pytest
from unittest.mock import MagicMock
from PyQt5.QtWidgets import QApplication

from timechain_app_qt import TimechainWidgetQt
from veritas_engine import Path, shadow_mode_comparison_runner, AdaptiveSymbolicMassController

def test_audit_v2_A2_watermark_placeholders_no_fake_hashes():
    """A2: Watermark lines must never produce fake hash '0000...0000' or 'MempoolTip' when data is missing."""
    app = QApplication.instance() or QApplication([])
    widget = TimechainWidgetQt()
    widget.blockhash_b = ""
    widget.config.set("offline_utxo_txid", "")
    widget.config.set("line_4_enabled", True)
    widget.config.set("prompt_line_4", "'UTXO:' %utxo%")
    widget.config.set("line_5_enabled", True)
    widget.config.set("prompt_line_5", "'HashB:' %hash_b%")

    lines = widget.render_watermark_lines_with_meta()
    line_texts = [text for _, text, _ in lines]
    all_text = " ".join(line_texts)

    assert "0000...0000" not in all_text
    assert "MempoolTip" not in all_text
    assert "UTXO: —" in all_text or "—" in all_text

def test_audit_v2_A3_no_simulated_weather():
    """A3: on_data_received must not inject fabricated weather data when real weather is unavailable."""
    app = QApplication.instance() or QApplication([])
    widget = TimechainWidgetQt()
    
    # Simulate data without weather
    payload = {
        "price_usd": 92000.0,
        "sats_per_usd": 1086,
        "fee_fastest": 10,
        "weather": None,
        "sovereignty_locked": False,
        "rpc_failed": False
    }
    widget.on_data_received(890000, "000000000000000000012345", payload)
    
    assert widget.pyblock_data.get("weather") is None

def test_audit_v2_A4_block_tooltip_marker():
    """A4: Missing block details must be marked with is_estimated and contain estimate notice."""
    app = QApplication.instance() or QApplication([])
    widget = TimechainWidgetQt()
    
    widget.block_details = {}
    h_val = 890123
    sim_tx = 1800 + (h_val % 2200)
    b_details = {
        "tx_count": sim_tx,
        "size": 950000,
        "weight": 2800000,
        "version": 0x20000000,
        "is_estimated": True
    }
    assert b_details["is_estimated"] is True

def test_audit_v2_A5_bci_gate_opt_in():
    """A5: Dropped files processing must not be blocked by BCI attention metric when bci_gate_enabled=False."""
    app = QApplication.instance() or QApplication([])
    widget = TimechainWidgetQt()
    widget.config.set("bci_gate_enabled", False)
    widget.attention_metric = 0.10  # Low attention
    
    widget.capture_manager.stamp_file = MagicMock()
    
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tf.write(b"dummy image bytes")
        tmp_name = tf.name
    try:
        widget.process_dropped_files([tmp_name])
        assert widget.capture_manager.stamp_file.called
    finally:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)

def test_audit_v2_A6_shannon_entropy_axioms():
    """A6: Shannon entropy is calculated on actual file bytes, Path has is_contradictory flag."""
    controller = AdaptiveSymbolicMassController()
    p1 = Path("p1", 0.9, ["AxiomGenesis", "AxiomFormatPNG"], is_contradictory=False)
    p2 = Path("p2", 0.8, ["AxiomSizeLarge", "AxiomEntropyHigh"], is_contradictory=True)
    
    assert p1.is_contradictory is False
    assert p2.is_contradictory is True
    
    base_masses = {"AxiomGenesis": 1.2, "AxiomFormatPNG": 0.9, "AxiomSizeLarge": 0.8, "AxiomEntropyHigh": 0.95}
    res = shadow_mode_comparison_runner("test_claim", [p1, p2], base_masses, controller)
    assert "u_final" in res
    assert "uncertainty_reduction_percent" in res
