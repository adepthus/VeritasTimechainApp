# -*- coding: utf-8 -*-
"""Faza 0–1 naprawy: język itemData, mempoole edukacyjne, warstwa rynkowa, HWI pre-flight, OP_RETURN 80 B."""
import pytest
from unittest.mock import MagicMock

from timestamp_engine import public_chain_apis_allowed, generate_opreturn_psbt
from timechain_config import ConfigManager, APP_VERSION
from hwi_engine import inspect_psbt_transaction, sign_psbt_with_hardware_wallet, enumerate_hardware_wallets
from veritas_engine import build_op_return_script
from node_engine import SovereignNodeClient
from qt_dialogs import fill_language_combo, language_code_from_combo, UI_LANGUAGE_CHOICES


def test_public_mempools_gated_after_cutover():
    """Po cutoverze publiczne mempoole OFF; opt-in allow_public_telemetry odblokowuje."""
    assert public_chain_apis_allowed(False, True) is False
    assert public_chain_apis_allowed(True, True) is False
    assert public_chain_apis_allowed(False, False) is True
    assert public_chain_apis_allowed(False, True, True) is True

def test_market_layer_hidden_by_default():
    cfg = ConfigManager()
    assert cfg.get("hud_show_market_layer", False) is False
    assert cfg.get("hud_show_price_core", True) is True
    assert cfg.get("hud_show_price_blake2b", False) is False
    assert cfg.get("hud_show_pyblock_fees", False) is False
    assert cfg.show_hud_price() is True
    assert cfg.show_hud_fees() is False
    cfg.set("hud_show_price_core", False)
    cfg.set("hud_show_pyblock_price", False)
    cfg.set("hud_show_price_xtb", False)
    assert cfg.show_hud_price() is False
    cfg.set("hud_show_market_layer", True)
    assert cfg.show_hud_price() is True
    assert cfg.show_hud_fees() is True


def test_language_combo_itemdata_not_currenttext(qapp):
    from PyQt5.QtWidgets import QComboBox
    cb = QComboBox()
    fill_language_combo(cb, "en")
    assert language_code_from_combo(cb) == "en"
    assert cb.currentData() == "en"
    assert {c for c, _ in UI_LANGUAGE_CHOICES} == {"pl", "en", "es", "fr", "de", "nl", "sv"}
    fill_language_combo(cb, "pl")
    assert language_code_from_combo(cb) == "pl"


def test_inspect_psbt_exposes_gui_aliases():
    res = inspect_psbt_transaction("not-a-psbt")
    assert "fee_sat" in res
    assert "fee_sats" in res
    assert "recipients" in res
    assert "parse_ok" in res
    assert res["parse_ok"] is False


def test_sign_psbt_requires_preflight_approval():
    with pytest.raises(PermissionError):
        sign_psbt_with_hardware_wallet(MagicMock(), "cHNidP8B", inspection_approved=False)


def test_enumerate_hardware_wallets_alias():
    assert callable(enumerate_hardware_wallets)
    assert enumerate_hardware_wallets() == [] or isinstance(enumerate_hardware_wallets(), list)


def test_opreturn_rejects_over_80_bytes():
    with pytest.raises(ValueError):
        build_op_return_script(b"x" * 81)
    with pytest.raises(ValueError):
        generate_opreturn_psbt("x" * 81, max_bytes=83)


def test_estimatesmartfee_fail_does_not_invent_one_sat():
    client = SovereignNodeClient("http://127.0.0.1:8332", "u", "p")
    def boom(*_a, **_k):
        raise RuntimeError("rpc down")
    client.rpc_call = boom
    res = client.estimatesmartfee(6)
    assert res["ok"] is False
    assert res["feerate_sat_vb"] is None


def test_app_version_is_unified():
    assert APP_VERSION == "21.6.0"
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "21.6.0"' in text
