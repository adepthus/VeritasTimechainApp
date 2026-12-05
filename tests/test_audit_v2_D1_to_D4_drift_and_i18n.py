#!/usr/bin/env python3
import pytest

from veritas_engine import compute_q_score, compute_ecm_confidence, THIResult, compute_thi_friction
from i18n_engine import I18nEngine

def test_audit_v2_D1_q_score_formula_and_bounds():
    """D1: Q-Score formula is numerically stable, bounded in [0, 1), and scales with normalized stake."""
    # Zero stake or no timechain gives 0.0
    assert compute_q_score(0.2, 0.0, 1.0, True, 0.9) == 0.0
    assert compute_q_score(0.2, 0.5, 1.0, False, 0.9) == 0.0
    
    # Valid positive inputs give bounded score
    q_low = compute_q_score(0.2, 0.0001, 1.0, True, 0.9)
    q_high = compute_q_score(0.2, 0.05, 1.0, True, 0.9)
    assert 0.0 < q_low < q_high < 1.0

def test_audit_v2_D2_existential_threshold():
    """D2: THIResult.is_existential activates at threshold >= 0.95."""
    r_sub = THIResult(0.1, 0.1, 0.1, 0.1, 0.5, sigmoid_friction=0.94)
    r_ex = THIResult(0.1, 0.1, 0.1, 0.1, 0.5, sigmoid_friction=0.95)
    r_sup = THIResult(0.1, 0.1, 0.1, 0.1, 0.5, sigmoid_friction=0.99)
    
    assert r_sub.is_existential is False
    assert r_ex.is_existential is True
    assert r_sup.is_existential is True

def test_audit_v2_D3_ecm_confidence_base_semantics():
    """D3: compute_ecm_confidence returns 0 without data, base 50% with data, and tier bonuses."""
    assert compute_ecm_confidence(has_data=False) == 0
    assert compute_ecm_confidence(has_data=True) == 50
    assert compute_ecm_confidence(has_data=True, use_custom_node=True) == 70
    assert compute_ecm_confidence(has_data=True, use_custom_node=True, ots_enabled=True, opreturn_enabled=True) == 100

def test_audit_v2_D4_i18n_node_headers_distinct_in_all_locales():
    """D4: node_core_hdr_a and node_core_hdr_b exist and are distinct in all 7 locale files."""
    i18n = I18nEngine.get_instance()
    for lang in ["pl", "en", "de", "fr", "es", "nl", "sv"]:
        hdr_a = i18n.translate("settings.node_core_hdr_a", lang=lang)
        hdr_b = i18n.translate("settings.node_core_hdr_b", lang=lang)
        assert hdr_a is not None and len(hdr_a) > 5
        assert hdr_b is not None and len(hdr_b) > 5
        assert hdr_a != hdr_b, f"Headers A and B are identical in {lang}"
