import os
import sys
import json
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PyQt5.QtWidgets import QApplication
from qt_dialogs import PyQtSettingsDialog
from timechain_config import ConfigManager

@pytest.fixture(scope="module")
def app():
    inst = QApplication.instance()
    if inst is None:
        inst = QApplication(sys.argv)
    return inst

def test_veritas_tab_no_road_to_mainnet(app):
    cfg = ConfigManager()
    dlg = PyQtSettingsDialog(cfg, None)
    
    # Ensure obsolete road to mainnet is completely gone
    assert not hasattr(dlg, "hdr_road")
    assert not hasattr(dlg, "group_road")
    
    # Check that text does not appear in dialog widgets
    for lbl in dlg.findChildren(object):
        txt = getattr(lbl, "text", lambda: "")()
        assert "Droga do Sovereign Mainnet" not in str(txt)
        assert "Phase Z: Mainnet" not in str(txt)

def test_veritas_tab_components_exist(app):
    cfg = ConfigManager()
    dlg = PyQtSettingsDialog(cfg, None)
    
    # Left column: Watermark & Notary Desk
    assert hasattr(dlg, "hdr_v_wm")
    assert hasattr(dlg, "chk_inc_seal")
    assert hasattr(dlg, "chk_always_seal")
    assert hasattr(dlg, "tag_input")
    assert hasattr(dlg, "hdr_notary_hub")
    assert hasattr(dlg, "btn_open_notary_widget")
    assert hasattr(dlg, "btn_open_notary")
    assert hasattr(dlg, "btn_quick_verify")
    assert hasattr(dlg, "hdr_mind_lab")
    assert hasattr(dlg, "btn_open_bci_avs")
    assert hasattr(dlg, "btn_open_live_stream")
    assert hasattr(dlg, "btn_open_capability")
    assert hasattr(dlg, "btn_open_domain_pack")
    
    # Right column: OTS, RFC 3161, OP_RETURN
    assert hasattr(dlg, "hdr_ots")
    assert hasattr(dlg, "chk_ots_enable")
    assert hasattr(dlg, "chk_ots_auto")
    assert hasattr(dlg, "ots_url_input")
    assert hasattr(dlg, "btn_ots_verify")
    assert hasattr(dlg, "btn_ots_submit")
    
    assert hasattr(dlg, "hdr_rfc")
    assert hasattr(dlg, "chk_rfc_enable")
    assert hasattr(dlg, "rfc_url_input")
    assert hasattr(dlg, "rfc_ca_input")
    assert hasattr(dlg, "btn_browse_ca")
    assert hasattr(dlg, "btn_rfc_verify")
    assert hasattr(dlg, "btn_rfc_submit")
    
    assert hasattr(dlg, "hdr_opr")
    assert hasattr(dlg, "chk_opr_enable")
    assert hasattr(dlg, "opr_pfx_input")
    assert hasattr(dlg, "spin_fee")
    assert hasattr(dlg, "chk_opr_core")
    assert hasattr(dlg, "ots_warning_lbl")

def test_veritas_tab_translations_sync():
    locales_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "locales")
    expected_languages = ["pl", "en", "de", "fr", "es", "nl", "sv"]
    
    required_keys = [
        "settings.veritas_wm_hdr",
        "settings.veritas_inc_seal_chk",
        "settings.veritas_always_seal_chk",
        "settings.veritas_epistemic_tag_lbl",
        "settings.veritas_notary_hub_hdr",
        "settings.veritas_open_notary_btn",
        "settings.veritas_quick_verify_btn",
        "settings.veritas_ots_hdr",
        "settings.veritas_ots_enable_chk",
        "settings.veritas_ots_auto_chk",
        "settings.veritas_ots_verify_btn",
        "settings.veritas_ots_submit_btn",
        "settings.veritas_rfc_hdr",
        "settings.veritas_rfc_verify_btn",
        "settings.veritas_rfc_submit_btn",
        "settings.veritas_opr_hdr",
    ]
    
    for lang in expected_languages:
        fpath = os.path.join(locales_dir, f"{lang}.json")
        assert os.path.isfile(fpath), f"Locale file missing: {fpath}"
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k in required_keys:
            assert k in data, f"Missing key {k} in {lang}.json"
            assert len(data[k].strip()) > 0, f"Empty translation for {k} in {lang}.json"

def test_ots_warning_toggle(app):
    cfg = ConfigManager()
    dlg = PyQtSettingsDialog(cfg, None)
    dlg.show()
    app.processEvents()
    
    # OP_RETURN enabled, OTS disabled -> warning visible
    dlg.chk_opr_enable.setChecked(True)
    dlg.chk_ots_enable.setChecked(False)
    assert not dlg.ots_warning_lbl.isHidden()
    
    # Both enabled -> warning hidden
    dlg.chk_opr_enable.setChecked(True)
    dlg.chk_ots_enable.setChecked(True)
    assert dlg.ots_warning_lbl.isHidden()
    
    # Both disabled -> warning hidden
    dlg.chk_opr_enable.setChecked(False)
    dlg.chk_ots_enable.setChecked(False)
    assert dlg.ots_warning_lbl.isHidden()


def test_veritas_tab_no_raw_latex_or_v103_overclaims(app):
    cfg = ConfigManager()
    dlg = PyQtSettingsDialog(cfg, None)

    for w in dlg.tab_veritas.findChildren(object):
        txt = str(getattr(w, "text", lambda: "")())
        assert "$M_E$" not in txt
        assert "\\text{block}" not in txt
        assert "Veritas v10.3" not in txt
        assert "halucynacjami AI" not in txt
        assert "Kwalifikowany Znacznik Czasu" not in txt
