# -*- coding: utf-8 -*-
"""Testy jednostkowe formalnej dekompozycji masy epistemicznej M_E = (M_irreversibility, M_verifiability).

Weryfikuje wszystkie 5 nadrzędnych wymagań formalizacji (doc/EPISTEMIC_MASS_FORMAL_SPEC.md):
  1. Monotoniczność M_irreversibility względem liczby potwierdzeń bloków (Δh), opłaty i fidelity bondu,
     przy jednoczesnym zwracaniu obiektu dwuskładnikowego (nigdy pojedynczego skalara prawdy).
  2. Niezależność M_verifiability od wysokości bloku, głębokości potwierdzeń, Dual-Rail Finality
     ('Ostatnia Wersja') oraz wielkości fidelity bondu (ΔM_verifiability = 0).
  3. Odrzucanie przez veritas_ai_verify pakietów prezentujących pojedynczy skalar epistemic_mass
     bez dekompozycji na m_irreversibility i m_verifiability.
  4. Wymóg jawnego dowodu zewnętrznego (niepuste mechanism + evidence_ref) dla przejścia ze stanu
     UNVERIFIED do SETTLED_BY_ORACLE lub SETTLED_BY_CONSENSUS (oraz odrzucanie prób derywacji z PoW / Dual-Rail).
  5. Jawny komunikat ostrzegawczy UNVERIFIED_CONTENT_NOTICE w paczce JSON, raporcie weryfikacji i CLI
     dla stanu UNVERIFIED, niezależnie od wysokości M_irreversibility.
"""
from __future__ import annotations

import hashlib
import json

import pytest
from embit import ec

from signature_utils import sign_schnorr
from veritas_ai_bundle import (
    build_ai_bundle,
    build_dual_rail_final_l1,
    build_epistemic_mass_section,
)
from veritas_ai_verify import (
    main as verify_main,
    validate_epistemic_mass_section,
    verify_bundle_dict,
)
import math
import os
import re

import veritas_engine
from veritas_engine import (
    IRREVERSIBILITY_PARAMS_V1,
    UNVERIFIED_CONTENT_NOTICE,
    EpistemicMass,
    VerifiabilityState,
    compute_epistemic_mass,
    compute_irreversibility_mass,
    format_epistemic_mass_hud,
    format_epistemic_mass_report,
)

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PRIV = bytes.fromhex("B7E151628AED2A6ABF7158809CF4F3C762E7160F38B4DA56A784D9045190CFEF")
TXID_BTC = "8ac1d82192257e534e98340106f71b54c3398228796acc3db62de5c95840fc8e"
TXID_XTB = "b2b1111192257e534e98340106f71b54c3398228796acc3db62de5c95840f999"
CANONICAL_PAYLOAD = "VERITAS:200c4cb3aa24289d:7a76A10f:a0a95fa1"


# ─── 1. Monotoniczność M_irreversibility i struktura dwuskładnikowa ──────────

def test_requirement_1_irreversibility_monotonicity_and_two_component_type():
    m0 = compute_epistemic_mass(confirmations_btc=0, fee_sats=500)
    m1 = compute_epistemic_mass(confirmations_btc=1, fee_sats=500)
    m6 = compute_epistemic_mass(confirmations_btc=6, fee_sats=500)
    m144 = compute_epistemic_mass(confirmations_btc=144, fee_sats=500)
    m1000 = compute_epistemic_mass(confirmations_btc=1000, fee_sats=500)

    # Zawsze zwraca dwuskładnikowy obiekt EpistemicMass (nigdy pojedynczy float/int)
    for m in (m0, m1, m6, m144, m1000):
        assert isinstance(m, EpistemicMass)
        assert not isinstance(m, (int, float))
        irrev, verif = m.as_tuple()
        assert isinstance(irrev, float) and irrev >= 0.0
        assert verif == VerifiabilityState.UNVERIFIED.value

    # Ścisła monotoniczność względem potwierdzeń bloków: ∂M_irrev / ∂Δh > 0
    assert 0.0 <= m0.m_irreversibility < m1.m_irreversibility < m6.m_irreversibility < m144.m_irreversibility < m1000.m_irreversibility

    # Monotoniczność względem Dual-Rail Finality i Fidelity Bond
    m_dual = compute_epistemic_mass(
        confirmations_btc=144,
        confirmations_xtb=144,
        dual_rail_final=True,
        fee_sats=4242,
    )
    m_dual_bonded = compute_epistemic_mass(
        confirmations_btc=144,
        confirmations_xtb=144,
        dual_rail_final=True,
        fee_sats=4242,
        fidelity_bond_sats=10_000_000,
    )
    assert m144.m_irreversibility < m_dual.m_irreversibility < m_dual_bonded.m_irreversibility


# ─── 2. Niezależność M_verifiability od wysokości bloku, Dual-Rail i bondu ───

def test_requirement_2_verifiability_orthogonal_to_pow_dual_rail_and_bond():
    # Nawet przy ekstremalnej głębokości bloku, aktywnym Dual-Rail Finality i ogromnym Fidelity Bondzie,
    # M_verifiability pozostaje ściśle UNVERIFIED (ΔM_verifiability = 0).
    extreme_pow = compute_epistemic_mass(
        anchor_height_btc=100_000,
        tip_height_btc=952_038,
        anchor_height_xtb=961_640,
        tip_height_xtb=970_000,
        dual_rail_final=True,
        fee_sats=500_000,
        fidelity_bond_sats=1_000_000_000,  # 10 BTC bond
    )
    assert extreme_pow.m_irreversibility > 25.0
    assert extreme_pow.m_verifiability == VerifiabilityState.UNVERIFIED.value
    assert extreme_pow.warning_unverified is True

    # Sprawdzenie w sekcji paczki veritas_ai_bundle dla Dual-Rail Finality ("Ostatnia Wersja")
    l1_dual = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xtb_txid=TXID_XTB,
        op_return_payload=CANONICAL_PAYLOAD,
        btc_fee_sats=5000,
        xtb_fee_sats=5000,
    )
    em_dict = build_epistemic_mass_section(
        seal={"height_a": 962100, "height_b": 952038},
        l1=l1_dual,
        confirmations_btc=5000,
        confirmations_xtb=5000,
        fidelity_bond_sats=50_000_000,
    )
    assert em_dict["m_irreversibility"]["dual_rail_final"] is True
    assert em_dict["m_irreversibility"]["fidelity_bond_sats"] == 50_000_000
    assert em_dict["m_irreversibility"]["score"] > 10.0
    assert em_dict["m_verifiability"]["state"] == "UNVERIFIED"
    assert em_dict["m_verifiability"]["mechanism"] is None
    assert em_dict["m_verifiability"]["evidence_ref"] is None
    assert UNVERIFIED_CONTENT_NOTICE in em_dict["m_verifiability"]["notice"]


# ─── 3. Odrzucanie pojedynczego skalara epistemic_mass w veritas_ai_verify ───

@pytest.mark.parametrize("scalar_value", [0.99, 100, "HIGH_TRUTH", True, [0.95]])
def test_requirement_3_rejects_single_scalar_epistemic_mass(tmp_path, scalar_value):
    doc = tmp_path / "claim.txt"
    doc.write_bytes(b"Unverified claim anchored in PoW\n")

    bundle = build_ai_bundle(content_path=str(doc))
    bundle["epistemic_mass"] = scalar_value

    errs, _ = verify_bundle_dict(bundle, str(doc))
    assert any("niedozwolony pojedynczy skalar" in e for e in errs)

    # Również słownik bez podziału na m_irreversibility i m_verifiability musi zostać odrzucony
    bundle["epistemic_mass"] = {"score": 0.99, "truth": True}
    errs_partial, _ = verify_bundle_dict(bundle, str(doc))
    assert any("brak wymaganej dekompozycji" in e for e in errs_partial)


# ─── 4. Wymóg dowodu dla SETTLED_* oraz zakaz derywacji z PoW / Dual-Rail ────

def test_requirement_4_settled_requires_valid_external_evidence(tmp_path):
    doc = tmp_path / "settled_claim.txt"
    doc.write_bytes(b"Claim requiring oracle or consensus verification\n")

    # A) W silniku: próba ustawienia SETTLED_BY_ORACLE bez dowodu cofa stan do UNVERIFIED (fail-closed)
    em_no_proof = compute_epistemic_mass(
        confirmations_btc=100,
        dual_rail_final=True,
        verifiability_state=VerifiabilityState.SETTLED_BY_ORACLE,
        verifiability_evidence=None,
    )
    assert em_no_proof.m_verifiability == VerifiabilityState.UNVERIFIED.value
    assert em_no_proof.warning_unverified is True

    # B) W weryfikatorze paczki: ręcznie spreparowany SETTLED_BY_ORACLE lub SETTLED_BY_CONSENSUS
    #    bez niepustego mechanism i evidence_ref jest odrzucany
    for settled_state in ("SETTLED_BY_ORACLE", "SETTLED_BY_CONSENSUS"):
        bad_bundle = build_ai_bundle(content_path=str(doc))
        bad_bundle["epistemic_mass"]["m_verifiability"] = {
            "state": settled_state,
            "mechanism": "",
            "evidence_ref": None,
            "notice": "fake settled",
        }
        errs, _ = verify_bundle_dict(bad_bundle, str(doc))
        assert any(f"stan {settled_state} wymaga niepustego 'mechanism' oraz 'evidence_ref'" in e for e in errs)

    # C) Próba wyprowadzenia SETTLED_BY_ORACLE z samego Dual-Rail Finality lub wysokości bloku jest odrzucana
    for forbidden_mech, forbidden_ref in [
        ("dual_rail_final", "txid:btc+xtb"),
        ("block_height", "height:952038"),
        ("proof_of_work", "confirmations:1000"),
        ("fidelity_bond", "bond:10btc"),
    ]:
        forged = build_ai_bundle(content_path=str(doc))
        forged["epistemic_mass"]["m_verifiability"] = {
            "state": "SETTLED_BY_ORACLE",
            "mechanism": forbidden_mech,
            "evidence_ref": forbidden_ref,
            "notice": "derived from PoW",
        }
        errs_forged, _ = validate_epistemic_mass_section(forged["epistemic_mass"])
        assert any("niedozwolona próba wyprowadzenia stanu" in e for e in errs_forged)

    # D) Poprawny zewnętrzny dowód (schemat verifiability_evidence v1 z podpisami BIP-340
    #    związanymi z bundle_digest — bitvm_fraud_proof, voice_power_kuhnian_window, CHALLENGED)
    from veritas_ai_bundle import compute_bundle_digest
    from veritas_engine import sign_challenge_evidence, sign_settlement_evidence

    claimant_priv = bytes.fromhex("11" * 32)
    verifier_1_priv = bytes.fromhex("22" * 32)
    verifier_2_priv = bytes.fromhex("33" * 32)
    claimant_pk = ec.PrivateKey(claimant_priv).get_public_key().xonly().hex()
    verifier_pk_1 = ec.PrivateKey(verifier_1_priv).get_public_key().xonly().hex()
    verifier_pk_2 = ec.PrivateKey(verifier_2_priv).get_public_key().xonly().hex()
    res_hash = "44" * 32
    ev_ref_64 = "55" * 32

    valid_oracle_bundle = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": claimant_pk},
        confirmations_btc=144,
    )
    oracle_bd = compute_bundle_digest(valid_oracle_bundle)
    oracle_ev = sign_settlement_evidence(
        "SETTLED_BY_ORACLE",
        bundle_digest=oracle_bd,
        mechanism="bitvm_fraud_proof",
        evidence_ref=ev_ref_64,
        resolution_hash=res_hash,
        signer_privkeys=[verifier_1_priv],
    )
    valid_oracle_bundle["epistemic_mass"] = build_epistemic_mass_section(
        seal=valid_oracle_bundle["seal"],
        l1=valid_oracle_bundle["l1"],
        confirmations_btc=144,
        verifiability_state="SETTLED_BY_ORACLE",
        verifiability_evidence=oracle_ev,
        claimant_pubkey=claimant_pk,
        bundle_digest=oracle_bd,
    )
    errs_ok, notes_ok = verify_bundle_dict(valid_oracle_bundle, str(doc))
    assert errs_ok == []
    assert valid_oracle_bundle["epistemic_mass"]["m_verifiability"]["state"] == "SETTLED_BY_ORACLE"
    assert any("m_verifiability=SETTLED_BY_ORACLE" in n for n in notes_ok)

    # E) Zasada Anti-Self-Certification: autor roszczenia (claimant_pubkey) NIE może sam
    #    jednostronnie przenieść własnego twierdzenia do SETTLED_BY_ORACLE ani SETTLED_BY_CONSENSUS
    em_self_cert = compute_epistemic_mass(
        confirmations_btc=144,
        verifiability_state="SETTLED_BY_ORACLE",
        claimant_pubkey=claimant_pk,
        verifiability_evidence={
            "mechanism": "bitvm_fraud_proof",
            "evidence_ref": ev_ref_64,
            "verifier_pubkeys": [claimant_pk],
            "resolution_hash": res_hash,
        },
    )
    assert em_self_cert.m_verifiability == VerifiabilityState.UNVERIFIED.value

    forged_self_cert = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": claimant_pk},
    )
    forged_self_cert["epistemic_mass"]["m_verifiability"] = {
        "state": "SETTLED_BY_ORACLE",
        "mechanism": "bitvm_fraud_proof",
        "evidence_ref": ev_ref_64,
        "verifier_pubkeys": [claimant_pk],
        "resolution_hash": res_hash,
        "notice": "self certified",
    }
    errs_self, _ = verify_bundle_dict(forged_self_cert, str(doc))
    assert any("Anti-Self-Certification" in e for e in errs_self)

    # F) multiparty_witness_quorum wymaga M >= 2 niezależnych kluczy (różnych od claimant_pubkey)
    forged_quorum_1 = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": claimant_pk},
    )
    forged_quorum_1["epistemic_mass"]["m_verifiability"] = {
        "state": "SETTLED_BY_ORACLE",
        "mechanism": "multiparty_witness_quorum",
        "evidence_ref": ev_ref_64,
        "verifier_pubkeys": [claimant_pk, verifier_pk_1],  # tylko 1 niezależny klucz!
        "resolution_hash": res_hash,
        "notice": "quorum too small",
    }
    errs_q1, _ = verify_bundle_dict(forged_quorum_1, str(doc))
    assert any("multiparty_witness_quorum" in e and "M >= 2" in e for e in errs_q1)

    # G) SETTLED_BY_CONSENSUS wymaga mechanism="voice_power_kuhnian_window", window_blocks >= 144
    #    oraz quorum_pubkeys z >= 2 niezależnymi kuratorami podpisanymi BIP-340
    valid_consensus = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": claimant_pk},
        confirmations_btc=200,
    )
    cons_bd = compute_bundle_digest(valid_consensus)
    cons_ev = sign_settlement_evidence(
        "SETTLED_BY_CONSENSUS",
        bundle_digest=cons_bd,
        mechanism="voice_power_kuhnian_window",
        evidence_ref=ev_ref_64,
        window_blocks=144,
        signer_privkeys=[verifier_1_priv, verifier_2_priv],
    )
    valid_consensus["epistemic_mass"] = build_epistemic_mass_section(
        seal=valid_consensus["seal"],
        l1=valid_consensus["l1"],
        confirmations_btc=200,
        verifiability_state="SETTLED_BY_CONSENSUS",
        verifiability_evidence=cons_ev,
        claimant_pubkey=claimant_pk,
        bundle_digest=cons_bd,
    )
    errs_cons_ok, _ = verify_bundle_dict(valid_consensus, str(doc))
    assert errs_cons_ok == []
    assert valid_consensus["epistemic_mass"]["m_verifiability"]["state"] == "SETTLED_BY_CONSENSUS"

    bad_consensus = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": claimant_pk},
    )
    bad_consensus["epistemic_mass"]["m_verifiability"] = {
        "state": "SETTLED_BY_CONSENSUS",
        "mechanism": "voice_power_kuhnian_window",
        "evidence_ref": ev_ref_64,
        "window_blocks": 100,  # < 144
        "quorum_pubkeys": [claimant_pk, verifier_pk_1],  # tylko 1 niezależny kurator
        "notice": "bad consensus",
    }
    errs_bad_cons, _ = verify_bundle_dict(bad_consensus, str(doc))
    assert any("window_blocks" in e for e in errs_bad_cons)
    assert any("quorum_pubkeys" in e for e in errs_bad_cons)

    # H) CHALLENGED wymaga challenge_txid (64-hex) lub counter_seal_id + challenger_pubkey + ważny BIP-340 challenger_sig
    valid_challenged = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": claimant_pk},
    )
    chal_bd = compute_bundle_digest(valid_challenged)
    chal_ev = sign_challenge_evidence(
        verifier_1_priv,
        bundle_digest=chal_bd,
        challenge_txid="66" * 32,
    )
    valid_challenged["epistemic_mass"] = build_epistemic_mass_section(
        seal=valid_challenged["seal"],
        l1=valid_challenged["l1"],
        verifiability_state="CHALLENGED",
        verifiability_evidence=chal_ev,
        claimant_pubkey=claimant_pk,
        bundle_digest=chal_bd,
    )
    errs_chal_ok, _ = verify_bundle_dict(valid_challenged, str(doc))
    assert errs_chal_ok == []
    assert valid_challenged["epistemic_mass"]["m_verifiability"]["state"] == "CHALLENGED"


# ─── 5. Jawny komunikat przy UNVERIFIED w JSON, raporcie i CLI ───────────────

def test_requirement_5_explicit_unverified_warning_regardless_of_irreversibility(tmp_path, capsys):
    doc = tmp_path / "high_irrev_unverified.txt"
    data = b"High PoW commitment, unverified content semantics\n"
    doc.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()

    priv = ec.PrivateKey(PRIV)
    sig = sign_schnorr(priv, sha.encode("utf-8")).hex()
    xonly = priv.get_public_key().xonly().hex()

    l1_dual = build_dual_rail_final_l1(
        btc_txid=TXID_BTC,
        xtb_txid=TXID_XTB,
        op_return_payload=CANONICAL_PAYLOAD,
        btc_fee_sats=21210,
        xtb_fee_sats=21210,
    )
    bundle = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": xonly},
        seal={
            "seal_id": f"VERITAS-{sha[:8].upper()}-1760000000",
            "height_a": 962100,
            "hash_a": "aa" * 32,
            "height_b": 952038,
            "hash_b": "bb" * 32,
        },
        l1=l1_dual,
        confirmations_btc=10_000,
        confirmations_xtb=10_000,
        fidelity_bond_sats=100_000_000,
        signatures={"schnorr_hex": sig},
    )

    # Mimo ogromnego M_irreversibility, pole notice w JSON zawiera jawne ostrzeżenie
    assert bundle["epistemic_mass"]["m_irreversibility"]["score"] > 20.0
    assert bundle["epistemic_mass"]["m_verifiability"]["state"] == "UNVERIFIED"
    assert bundle["epistemic_mass"]["m_verifiability"]["notice"] == UNVERIFIED_CONTENT_NOTICE

    # Raport tekstowy i HUD wypisują oba składniki osobno oraz ostrzeżenie
    report_txt = format_epistemic_mass_report(bundle["epistemic_mass"])
    assert "[1] M_irreversibility" in report_txt
    assert "[2] M_verifiability   : UNVERIFIED" in report_txt
    assert UNVERIFIED_CONTENT_NOTICE in report_txt

    hud_txt = format_epistemic_mass_hud(bundle["epistemic_mass"])
    assert "IRREV=" in hud_txt
    assert "VERIF=UNVERIFIED [PoW ≠ Truth]" in hud_txt

    # CLI veritas_ai_verify zawsze wypisuje oba składniki osobno i ostrzeżenie dla UNVERIFIED
    bundle_path = tmp_path / "high_irrev_bundle.json"
    bundle_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

    rc = verify_main([
        str(bundle_path),
        "--content",
        str(doc),
        "--require-signature",
        "--require-dual-rail-final",
    ])
    assert rc == 0
    captured = capsys.readouterr().out
    assert "M_irreversibility" in captured
    assert "M_verifiability   : UNVERIFIED" in captured
    assert UNVERIFIED_CONTENT_NOTICE in captured


# ─── 6. Prezentacja w UI Notary Desk (qt_dialogs.VeritasNotaryDeskDialog) ────

def test_requirement_6_notary_desk_ui_displays_two_separate_fields(tmp_path):
    import os
    from unittest.mock import patch
    from PyQt5.QtWidgets import QApplication
    from qt_dialogs import VeritasNotaryDeskDialog
    from timechain_config import ConfigManager

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])

    doc = tmp_path / "notary_ui_check.txt"
    doc.write_bytes(b"Notary Desk UI two-component epistemic mass check\n")

    cfg = ConfigManager()
    dlg = VeritasNotaryDeskDialog(cfg, [str(doc)])
    try:
        assert hasattr(dlg, "lbl_notary_m_irrev")
        assert hasattr(dlg, "lbl_notary_m_verif")
        assert "Masa nieodwracalności (M_irreversibility)" in dlg.lbl_notary_m_irrev.text()
        assert "Stan weryfikowalności (M_verifiability: UNVERIFIED — PoW ≠ Prawda)" in dlg.lbl_notary_m_verif.text()

        with patch("timestamp_engine.submit_to_ots", return_value=str(doc) + ".ots"):
            with patch("sound_engine.KurantSoundResonator.play_preset"):
                dlg._execute_notarization_batch()

        seal_log = dlg.txt_seal_log.toPlainText()
        assert "Masa nieodwracalności (M_irreversibility)" in seal_log
        assert "Stan weryfikowalności (M_verifiability: UNVERIFIED — PoW ≠ Prawda)" in seal_log

        with patch("PyQt5.QtWidgets.QFileDialog.getOpenFileName", return_value=(str(doc), "")):
            dlg._select_file_for_verification()
            verify_rep = dlg.txt_verify_details.toPlainText()
            assert "Masa nieodwracalności (M_irreversibility)" in verify_rep
            assert "Stan weryfikowalności (M_verifiability: UNVERIFIED — PoW ≠ Prawda)" in verify_rep
    finally:
        dlg.close()
        _ = app


# ─── 7. Kanoniczna definicja Δh = max(0, h_tip − h_anchor) i parametry v1 ────

def test_delta_h_formula_pinned_numerically():
    score_eq, det_eq = compute_irreversibility_mass(anchor_height_btc=952_038, tip_height_btc=952_038)
    assert det_eq["confirmations_btc"] == 0
    assert score_eq == 0.0

    score_below, det_below = compute_irreversibility_mass(anchor_height_btc=952_038, tip_height_btc=952_000)
    assert det_below["confirmations_btc"] == 0
    assert score_below == 0.0

    score_144, det_144 = compute_irreversibility_mass(anchor_height_btc=952_038, tip_height_btc=952_182)
    assert det_144["confirmations_btc"] == 144
    assert score_144 == pytest.approx(math.log(145))
    assert compute_irreversibility_mass(confirmations_btc=144)[0] == pytest.approx(score_144)

    score_dual, det_dual = compute_irreversibility_mass(
        anchor_height_btc=100, tip_height_btc=106,
        anchor_height_xtb=200, tip_height_xtb=203,
        dual_rail_final=True, fee_sats=4242, fidelity_bond_sats=1_000_000,
    )
    expected = 1.5 * (
        math.log(1 + 6) + math.log(1 + 3)
        + 0.25 * math.log(1 + 4242 / 1000)
        + 1.50 * math.log(1 + 1_000_000 / 100_000)
    )
    assert (det_dual["confirmations_btc"], det_dual["confirmations_xtb"]) == (6, 3)
    assert score_dual == pytest.approx(expected)
    assert det_dual["params_version"] == IRREVERSIBILITY_PARAMS_V1.version


def test_lowering_tip_lowers_irreversibility():
    high = compute_epistemic_mass(anchor_height_btc=900_000, tip_height_btc=900_100)
    low = compute_epistemic_mass(anchor_height_btc=900_000, tip_height_btc=900_010)
    assert low.m_irreversibility < high.m_irreversibility


def test_spec_philosophy_and_code_agree_on_delta_h_and_params():
    with open(os.path.join(_REPO, "doc", "EPISTEMIC_MASS_FORMAL_SPEC.md"), encoding="utf-8") as f:
        spec = f.read()
    with open(os.path.join(_REPO, "PHILOSOPHY.md"), encoding="utf-8") as f:
        philo = f.read()

    assert r"\Delta h_B = \max(0, h_{\text{tip}, B} - h_{\text{anchor}, B})$" in spec
    assert r"\Delta h_A = \max(0, h_{\text{tip}, A} - h_{\text{anchor}, A})$" in spec
    assert r"\Delta h_B = \max(0, h_{\text{tip},B} - h_{\text{anchor},B})$" in philo
    for doc_text in (spec, philo):
        assert not re.search(r"h_\{\\text\{anchor\}?,? ?[AB]\}?\}? ?\+ ?1", doc_text)

    p = IRREVERSIBILITY_PARAMS_V1
    assert (p.gamma_dual, p.gamma_single, p.fee_weight, p.fee_scale_sats, p.bond_weight, p.bond_scale_sats) == (
        1.50, 1.00, 0.25, 1000.0, 1.50, 100_000.0,
    )
    assert r"0.25 \cdot \ln\left(1 + \frac{F_{\text{sats}}}{1000}\right)" in spec
    assert r"1.50 \cdot \ln\left(1 + \frac{B_{\text{sats}}}{100\,000}\right)" in spec
    assert "IRREVERSIBILITY_PARAMS_V1" in spec and "IRREVERSIBILITY_PARAMS_V1" in philo
    assert "indeksem porządkującym" in spec and "indeksem porządkującym" in philo


def test_bundle_confirmations_fields_carry_delta_h():
    em_rpc = build_epistemic_mass_section(l1={"txid": TXID_BTC, "confirmations": 6})
    assert em_rpc["m_irreversibility"]["confirmations_btc"] == 5

    em_no_tip = build_epistemic_mass_section(seal={"height_b": 952_038})
    assert em_no_tip["m_irreversibility"]["confirmations_btc"] == 0

    em_tip = build_epistemic_mass_section(seal={"height_b": 952_038}, tip_height_btc=952_048)
    assert em_tip["m_irreversibility"]["confirmations_btc"] == 10
    assert em_tip["m_irreversibility"]["params_version"] == "irreversibility_params_v1"
    assert em_tip["m_irreversibility"]["depth_convention"] == "delta_h = max(0, h_tip - h_anchor)"


# ─── 8. Granica zaufania SETTLED_* (EXTERNAL_TRUST_NOTICE) ───────────────────

def test_settled_report_and_hud_state_external_mechanism_dependency():
    from veritas_engine import sign_settlement_evidence

    claimant_pk = ec.PrivateKey(bytes.fromhex("11" * 32)).get_public_key().xonly().hex()
    verifier_priv = bytes.fromhex("22" * 32)
    content_sha = "cc" * 32
    ev = sign_settlement_evidence(
        "SETTLED_BY_ORACLE",
        content_sha256=content_sha,
        mechanism="level0_bonded_oracle",
        evidence_ref="55" * 32,
        resolution_hash="44" * 32,
        signer_privkeys=[verifier_priv],
    )
    em = compute_epistemic_mass(
        confirmations_btc=144,
        verifiability_state="SETTLED_BY_ORACLE",
        claimant_pubkey=claimant_pk,
        content_sha256=content_sha,
        verifiability_evidence=ev,
    )
    assert em.m_verifiability == "SETTLED_BY_ORACLE"
    d = em.to_dict()
    assert "depends on external mechanism level0_bonded_oracle" in d["m_verifiability"]["trust_boundary"]
    assert "does not authorize verifiers" in d["m_verifiability"]["trust_boundary"]
    assert "depends on external mechanism level0_bonded_oracle" in format_epistemic_mass_report(d)
    assert "[depends on external mechanism: level0_bonded_oracle]" in format_epistemic_mass_hud(d)
    assert not hasattr(veritas_engine, "TRUSTED_VERIFIER_PUBKEYS")


# ─── 9. Kompatybilność wsteczna: LEGACY_NONCANONICAL ─────────────────────────

def _legacy_signed_bundle(tmp_path):
    doc = tmp_path / "legacy_claim.txt"
    data = b"Legacy bundle without two-component epistemic mass\n"
    doc.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    priv = ec.PrivateKey(PRIV)
    bundle = build_ai_bundle(
        content_path=str(doc),
        identity={"name": "curator", "taproot_xonly": priv.get_public_key().xonly().hex()},
        signatures={"schnorr_hex": sign_schnorr(priv, sha.encode("utf-8")).hex()},
    )
    del bundle["epistemic_mass"]
    return bundle, doc


def test_legacy_bundle_reported_noncanonical_and_not_mapped(tmp_path, capsys):
    bundle, doc = _legacy_signed_bundle(tmp_path)
    errs, notes = verify_bundle_dict(bundle, str(doc), require_signature=True)
    assert errs == []
    assert "epistemic_mass_status=LEGACY_NONCANONICAL" in notes
    assert any("podpis Schnorr OK" in n for n in notes)
    assert not any("m_irreversibility=" in n for n in notes)
    assert "epistemic_mass" not in bundle

    bundle_path = tmp_path / "legacy_bundle.json"
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
    assert verify_main([str(bundle_path), "--content", str(doc)]) == 0
    out = capsys.readouterr().out
    assert "epistemic_mass_status: LEGACY_NONCANONICAL" in out
    assert "[1] M_irreversibility" not in out
    assert "M_verifiability   :" not in out


def test_legacy_bundle_fails_with_require_canonical_mass(tmp_path, capsys):
    bundle, doc = _legacy_signed_bundle(tmp_path)
    errs, _ = verify_bundle_dict(bundle, str(doc), require_canonical_mass=True)
    assert any("LEGACY_NONCANONICAL" in e for e in errs)

    bundle_path = tmp_path / "legacy_bundle.json"
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
    assert verify_main([str(bundle_path), "--content", str(doc), "--require-canonical-mass"]) == 1
    assert "LEGACY_NONCANONICAL" in capsys.readouterr().out

    canonical = build_ai_bundle(content_path=str(doc))
    errs_ok, notes_ok = verify_bundle_dict(canonical, str(doc), require_canonical_mass=True)
    assert errs_ok == []
    assert "epistemic_mass_status=CANONICAL" in notes_ok


@pytest.mark.parametrize("key,value", [("mass", 0.93), ("truth", True), ("truth_score", 0.99)])
def test_single_scalar_mass_or_truth_field_rejected(tmp_path, key, value):
    bundle, doc = _legacy_signed_bundle(tmp_path)
    bundle[key] = value
    errs, _ = verify_bundle_dict(bundle, str(doc))
    assert any(e.startswith(f"{key}: niedozwolony pojedynczy skalar") for e in errs)


def test_canonical_paths_never_call_legacy_decay(tmp_path, monkeypatch):
    assert "LEGACY" in veritas_engine.compute_legacy_epistemic_mass_decay.__doc__
    assert "NON-CANONICAL" in veritas_engine.compute_legacy_epistemic_mass_decay.__doc__

    def _boom(*_a, **_k):
        raise AssertionError("canonical path called compute_legacy_epistemic_mass_decay")

    monkeypatch.setattr(veritas_engine, "compute_legacy_epistemic_mass_decay", _boom)
    em = compute_epistemic_mass(confirmations_btc=10, fee_sats=500, fidelity_bond_sats=100_000)
    section = build_epistemic_mass_section(
        l1=build_dual_rail_final_l1(btc_txid=TXID_BTC, xtb_txid=TXID_XTB, op_return_payload=CANONICAL_PAYLOAD),
        confirmations_btc=10,
        confirmations_xtb=10,
    )
    doc = tmp_path / "canonical.txt"
    doc.write_bytes(b"canonical\n")
    bundle = build_ai_bundle(content_path=str(doc), confirmations_btc=3)
    errs, _ = verify_bundle_dict(bundle, str(doc), require_canonical_mass=True)
    assert em.m_irreversibility > 0 and section["m_irreversibility"]["score"] > 0
    assert errs == []
