# -*- coding: utf-8 -*-
"""Regression tests for live dual-chain RT telemetry across Shader Cube HUD,
Shader Lab, Screensaver, and TimechainWidgetQt push/seal paths.
"""

from __future__ import annotations

import types

import pytest
from PyQt5.QtWidgets import QApplication, QWidget

from pyblock_quote import bitcoin_halving_remaining
from screensaver import VeritasScreensaverWindow
from shader_visualizer import ShaderOpenGLWidget, VeritasShaderLabDialog
from timechain_app_qt import TimechainWidgetQt
from veritas_engine import generate_deterministic_seal_id, generate_dual_seal_id


class _Cfg:
    def __init__(self, data=None):
        self._data = dict(data or {})

    def get(self, key, default=None):
        return self._data.get(key, default)


class _DummyAudio:
    def get_uniforms(self, force_synthetic=None):
        return {
            "u_bass": 0.0,
            "u_mid": 0.0,
            "u_treble": 0.0,
            "u_beat": 0.0,
            "u_waveform": [0.0] * 64,
            "u_spectrum": [0.0] * 32,
        }

    def get_raw_spectrum(self):
        return [0.0] * 32

    def stop(self):
        pass


class _DummyEcmBar:
    def __init__(self, val: int = 85):
        self._val = val

    def value(self) -> int:
        return self._val


class _MainWinMock(QWidget):
    def __init__(self):
        super().__init__()
        self.config = _Cfg({"glass_neon_theme": "veritas", "dual_chain_enabled": True})
        self.blockheight = 0
        self.blockheight_b = 0
        self.blockhash = ""
        self.blockhash_b = ""
        self.seal_id = ""
        self.current_glyph = ""
        self.pyblock_data = {}
        self.audio_engine = _DummyAudio()
        self.ecm_bar = _DummyEcmBar(90)
        self._swatch = "@420"

    def _get_swatch_time(self) -> str:
        return self._swatch


def test_shader_stamp_texture_reflects_live_mutations_and_no_stale_defaults(qapp):
    parent_win = _MainWinMock()
    glw = ShaderOpenGLWidget()
    glw.timer.stop()
    glw.parent_window = parent_win
    try:
        assert glw.update_stamp_texture() is True
        assert glw.texture_image is not None and not glw.texture_image.isNull()
        assert (glw.texture_image.width(), glw.texture_image.height()) == (512, 512)
        assert glw._last_stamp_telemetry["sats_per_usd"] == 0

        empty_blob = "\n".join([glw._last_stamp_subtitle, *glw._last_stamp_items])
        for stale in (
            "100,000,000",
            "145,000",
            "28.0",
            "0x7048e01cc73566b7",
            "@560",
            "BITCOIN L1 PROOF-OF-WORK",
        ):
            assert stale not in empty_blob

        # Populate live dual-chain telemetry
        parent_win.blockheight = 985100
        parent_win.blockheight_b = 979250
        parent_win.blockhash = "aa" * 32
        parent_win.blockhash_b = "bb" * 32
        parent_win.seal_id = "0x1234567890abcdef"
        parent_win.current_glyph = "7a76A10f"
        parent_win.pyblock_data = {
            "price_usd": 92500.0,
            "price_usd_core": 92500.0,
            "sats_per_usd": 1081,
            "sats_per_usd_core": 1081,
            "price_usd_xtb": 615.42,
            "mempool_tx_count": 73210,
            "fee_fastest": 14,
            "fee_estimate_ok": True,
            "mempool_vsize_mb": 48.2,
        }

        assert glw.update_stamp_texture() is True
        live_blob = "\n".join([glw._last_stamp_subtitle, *glw._last_stamp_items])
        assert "BTC #979,250" in glw._last_stamp_subtitle
        assert "XTB #985,100" in glw._last_stamp_subtitle
        assert "$92,500" in live_blob
        assert "1,081" in live_blob
        assert "XTB $615.42" in live_blob
        assert "73,210 TXS" in live_blob
        assert "14.0 sat/vB" in live_blob
        assert "0x1234567890abcdef" in live_blob
        assert "bbbbbbbbbbbb...bbbbbbbb" in live_blob
    finally:
        glw.timer.stop()
        glw.close()
        parent_win.close()


def test_shader_stamp_signature_invalidates_on_live_deltas_with_frozen_time(qapp):
    parent_win = _MainWinMock()
    parent_win.blockheight = 985000
    parent_win.blockheight_b = 979000
    parent_win.blockhash = "11" * 32
    parent_win.blockhash_b = "22" * 32
    parent_win.seal_id = "0xabcdef1234567890"
    parent_win.current_glyph = "G0"
    parent_win.pyblock_data = {
        "price_usd_core": 80000.0,
        "price_usd_xtb": 600.00,
        "mempool_tx_count": 50000,
        "fee_fastest": 10,
        "fee_estimate_ok": True,
    }

    glw = ShaderOpenGLWidget()
    glw.timer.stop()
    glw.parent_window = parent_win
    glw.time = 10.0  # Keep int(self.time) frozen across mutations
    try:
        sig0 = glw._compute_stamp_signature()

        parent_win.blockheight_b = 979001
        sig1 = glw._compute_stamp_signature()
        assert sig1 != sig0

        parent_win.pyblock_data["mempool_tx_count"] = 51234
        sig2 = glw._compute_stamp_signature()
        assert sig2 != sig1

        parent_win.pyblock_data["fee_fastest"] = 25
        sig3 = glw._compute_stamp_signature()
        assert sig3 != sig2

        parent_win.pyblock_data["price_usd_xtb"] = 602.75
        sig4 = glw._compute_stamp_signature()
        assert sig4 != sig3

        parent_win.blockhash = "33" * 32
        sig5 = glw._compute_stamp_signature()
        assert sig5 != sig4

        parent_win.blockhash_b = "44" * 32
        sig6 = glw._compute_stamp_signature()
        assert sig6 != sig5
    finally:
        glw.timer.stop()
        glw.close()
        parent_win.close()


def test_shader_lab_reopen_restarts_timers_and_updates_telemetry(qapp):
    parent_win = _MainWinMock()
    parent_win.blockheight = 980000
    parent_win.blockheight_b = 975000
    parent_win.blockhash = "11" * 32
    parent_win.blockhash_b = "22" * 32
    parent_win.seal_id = "0xaaaabbbbccccdddd"
    parent_win.current_glyph = "G1"
    parent_win.pyblock_data = {
        "price_usd_core": 84000.0,
        "price_usd_xtb": 610.00,
        "mempool_tx_count": 40000,
        "fee_fastest": 8,
        "fee_estimate_ok": True,
        "mempool_vsize_mb": 18.0,
    }

    dlg = VeritasShaderLabDialog(parent_win)
    try:
        dlg.show()
        QApplication.processEvents()
        assert dlg.net_data_timer.isActive()
        assert dlg.telemetry_timer.isActive()

        dlg.close()
        QApplication.processEvents()
        assert not dlg.net_data_timer.isActive()
        assert not dlg.telemetry_timer.isActive()

        # Mutate parent telemetry while dialog is closed
        parent_win.blockheight = 980123
        parent_win.blockheight_b = 975456
        parent_win.pyblock_data = {
            "price_usd_core": 105420.0,
            "price_usd_xtb": 642.15,
            "mempool_tx_count": 55443,
            "fee_fastest": 19,
            "fee_estimate_ok": True,
            "mempool_vsize_mb": 22.5,
        }

        # Reopen singleton dialog: showEvent must restart timers & pull live data immediately
        dlg.show()
        QApplication.processEvents()
        assert dlg.net_data_timer.isActive()
        assert dlg.telemetry_timer.isActive()
        assert dlg.net_data["blockheight"] == 980123
        assert dlg.net_data["blockheight_b"] == 975456
        assert dlg.net_data["price"] == pytest.approx(105420.0)
        assert dlg.net_data["price_xtb"] == pytest.approx(642.15)
        assert dlg.net_data["txs"] == pytest.approx(55443.0)
        assert dlg.net_data["fee"] == pytest.approx(19.0)

        expected_halving = bitcoin_halving_remaining(975456)[1]
        assert dlg.net_data["halving_pct"] == pytest.approx(expected_halving)

        lbl_txt = dlg.lbl_telemetry.text()
        assert "#975,456" in lbl_txt
        assert "#980,123" in lbl_txt
        assert "$105,420" in lbl_txt
        assert "55,443" in lbl_txt
        assert "19.0 sat/vB" in lbl_txt
    finally:
        dlg.close()
        if getattr(dlg, "gl_widget", None) is not None:
            dlg.gl_widget.timer.stop()
        parent_win.close()


def test_screensaver_fetch_telemetry_uses_canonical_keys_and_swatch(qapp):
    standalone = VeritasScreensaverWindow(None, initial_preset="1. Cyber Hologram", is_preview=True)
    try:
        standalone.hud_timer.stop()
        standalone.rotation_timer.stop()
        standalone.gl_widget.timer.stop()
        assert standalone.net_data["blockheight"] == 0
        assert standalone.net_data["txs"] == 0.0
        assert standalone.net_data["fee"] == 0.0
        assert standalone.net_data["halving_pct"] == 0.0
    finally:
        standalone.close()

    parent_win = _MainWinMock()
    parent_win.blockheight = 981000
    parent_win.blockheight_b = 976000
    parent_win._swatch = "@777"
    parent_win.ecm_bar = _DummyEcmBar(95)
    parent_win.pyblock_data = {
        "price_usd_core": 99123.0,
        "price_usd_xtb": 631.50,
        "mempool_tx_count": 64321,
        "fee_fastest": 17,
        "fee_estimate_ok": True,
        "mempool_vsize_mb": 31.4,
    }

    win = VeritasScreensaverWindow(parent_win, initial_preset="1. Cyber Hologram", is_preview=True)
    try:
        win.hud_timer.stop()
        win.rotation_timer.stop()
        win.gl_widget.timer.stop()

        assert win.net_data["price"] == pytest.approx(99123.0)
        assert win.net_data["price_xtb"] == pytest.approx(631.50)
        assert win.net_data["txs"] == pytest.approx(64321.0)
        assert win.net_data["fee"] == pytest.approx(17.0)
        assert win.net_data["blockheight"] == 981000
        assert win.net_data["blockheight_b"] == 976000
        assert win.net_data["swatch_beat"] == pytest.approx(777.0)
        assert win.net_data["ecm"] == pytest.approx(95.0)
        assert win.net_data["halving_pct"] == pytest.approx(bitcoin_halving_remaining(976000)[1])

        parent_win.blockheight_b = 976500
        parent_win._swatch = "@888"
        parent_win.pyblock_data["mempool_tx_count"] = 70001
        parent_win.pyblock_data["fee_fastest"] = 22
        win.fetch_telemetry()

        assert win.net_data["blockheight_b"] == 976500
        assert win.net_data["txs"] == pytest.approx(70001.0)
        assert win.net_data["fee"] == pytest.approx(22.0)
        assert win.net_data["swatch_beat"] == pytest.approx(888.0)
        assert win.net_data["halving_pct"] == pytest.approx(bitcoin_halving_remaining(976500)[1])
    finally:
        win.close()
        parent_win.close()


def test_update_live_data_preserves_dual_chain_seal_id_and_pushes_views(qapp):
    fetched = []
    companion_updated = []
    canvas_updated = []

    deleted_widget = QWidget()
    deleted_widget.deleteLater()
    QApplication.processEvents()

    host = types.SimpleNamespace(
        config=_Cfg({"dual_chain_enabled": True, "glyph_type": "text", "glyph_seed": "adepthus-test"}),
        blockheight=985000,
        blockhash="aa" * 32,
        blockheight_b=979000,
        blockhash_b="bb" * 32,
        current_glyph="",
        glyph_seed="",
        seal_id="",
        update_ecm_bar=lambda: None,
        adjust_window_size=lambda: None,
        _shader_lab_dialog=types.SimpleNamespace(fetch_parent_net_data=lambda: fetched.append(True)),
        floating_companion_3d=types.SimpleNamespace(gl_widget=types.SimpleNamespace(update=lambda: companion_updated.append(True))),
        canvas_widget=types.SimpleNamespace(
            update=lambda: None,
            shader_widget=deleted_widget,
        ),
    )

    TimechainWidgetQt.update_live_data(host)
    expected_dual = generate_dual_seal_id(
        host.blockheight, host.blockhash, host.blockheight_b, host.blockhash_b, host.current_glyph, "L3"
    )
    single_only = generate_deterministic_seal_id(
        host.blockheight, host.blockhash, host.current_glyph, "L3"
    )
    assert host.seal_id == expected_dual
    assert host.seal_id != single_only

    # Deleted shader_widget must be safely skipped, while live Lab & Companion are updated
    TimechainWidgetQt._push_live_telemetry_to_shader_views(host)
    assert fetched == [True]
    assert companion_updated == [True]

    # When canvas shader_widget is alive & visible, it also receives update()
    visible_sw = types.SimpleNamespace(isVisible=lambda: True, update=lambda: canvas_updated.append(True))
    host.canvas_widget.shader_widget = visible_sw
    TimechainWidgetQt._push_live_telemetry_to_shader_views(host)
    assert canvas_updated == [True]
