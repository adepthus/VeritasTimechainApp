# -*- coding: utf-8 -*-
"""Comprehensive tests for BrainFlow BCI/EEG adapter, Mind Machine AVS synthesizer, and GUI dialog.

100% deterministic & zero physical hardware required — verifies pure-numpy synthetic EEG
spectral band extraction, biometric privacy digests, photosensitive-epilepsy fail-closed gate,
binaural / isochronic / hybrid / AudioStrobe 19.2 kHz spectral synthesis, closed-loop BCI->AVS
tuning, VERITAS-STREAM-V1 sealing (with optional PQC), and offscreen Qt dialog smoke tests.
"""
from __future__ import annotations

import json
import math
import os
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
for _p in (str(SRC), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import veritas_desktop  # noqa: E402

veritas_desktop.install_legacy_import_aliases()

import _veritas_lite_bridge  # noqa: E402

_vl = _veritas_lite_bridge.ensure_veritas_lite()

from notary_widget.controller import NotaryController  # noqa: E402
from veritas_desktop.notary.bci_adapter import (  # noqa: E402
    BCI_BOARD_PROFILES,
    BCI_EPISTEMIC_NOTICE,
    BCI_PRIVACY_NOTICE,
    BciSession,
    brainflow_available,
    compute_eeg_band_powers,
)
from veritas_desktop.notary.veritas_stream_engine import (  # noqa: E402
    VeritasStreamDecryptor,
    VeritasStreamEncryptor,
)
from veritas_desktop.workbench.avs_mind_machine import (  # noqa: E402
    AUDIOSTROBE_CARRIER_HZ,
    AVS_PRESETS,
    AvsSessionConfig,
    PhotosensitiveSafetyError,
    compute_closed_loop_target_hz,
    config_from_preset,
    export_avs_wav,
    synthesize_avs_stereo,
)


def _vl_version_tuple() -> tuple[int, int, int]:
    parts = str(getattr(_vl, "__version__", "0.0.0")).split(".")[:3]
    return int(parts[0]), int(parts[1]), int(parts[2])


# ── 1. BCI / EEG Spectral DSP & Synthetic BrainFlow Adapter ──────────────────

def test_eeg_band_power_fft_accuracy_and_nan_rejection() -> None:
    fs = 256.0
    t = np.arange(int(fs * 2.0)) / fs

    # Pure 10 Hz Alpha sine wave
    alpha_sig = np.vstack([np.sin(2.0 * math.pi * 10.0 * t) for _ in range(4)])
    m_alpha = compute_eeg_band_powers(alpha_sig, sampling_rate_hz=fs)
    assert m_alpha["band_powers_rel"]["alpha"] > 0.85
    assert 9.0 <= m_alpha["dominant_hz"] <= 11.0
    assert m_alpha["relaxation_index"] > 0.80

    # Pure 20 Hz Beta sine wave
    beta_sig = np.vstack([np.sin(2.0 * math.pi * 20.0 * t) for _ in range(4)])
    m_beta = compute_eeg_band_powers(beta_sig, sampling_rate_hz=fs)
    assert m_beta["band_powers_rel"]["beta"] > 0.85
    assert 19.0 <= m_beta["dominant_hz"] <= 21.0
    assert m_beta["attention_index"] > 0.80

    # Pure 6 Hz Theta sine wave
    theta_sig = np.sin(2.0 * math.pi * 6.0 * t)
    m_theta = compute_eeg_band_powers(theta_sig, sampling_rate_hz=fs)
    assert m_theta["band_powers_rel"]["theta"] > 0.85

    # NaN / Inf samples MUST fail closed
    bad = alpha_sig.copy()
    bad[0, 10] = float("nan")
    with pytest.raises(ValueError, match="NaN"):
        compute_eeg_band_powers(bad, sampling_rate_hz=fs)


def test_bci_synthetic_session_profiles_privacy_and_vsaf_interop(tmp_path: Path) -> None:
    # Ready-made profiles for synthetic, Muse, and OpenBCI
    for expected_profile in (
        "synthetic",
        "muse_2",
        "muse_s",
        "openbci_cyton",
        "openbci_cyton_daisy",
        "openbci_ganglion",
    ):
        assert expected_profile in BCI_BOARD_PROFILES

    # Hardware profiles fail closed cleanly when optional `brainflow` is absent
    if not brainflow_available():
        with pytest.raises(RuntimeError, match="brainflow"):
            with BciSession(profile="muse_2"):
                pass

    # Deterministic synthetic modes separate alpha_relax vs beta_focus cleanly
    with BciSession(profile="synthetic", synthetic_mode="alpha_relax", seed=42, prefer_brainflow=False) as s_a:
        ep_a = s_a.read_epoch(window_s=1.0)
    with BciSession(profile="synthetic", synthetic_mode="beta_focus", seed=42, prefer_brainflow=False) as s_b:
        ep_b = s_b.read_epoch(window_s=1.0)

    assert ep_a.band_powers_rel["alpha"] > ep_a.band_powers_rel["beta"]
    assert ep_b.band_powers_rel["beta"] > ep_b.band_powers_rel["alpha"]
    assert ep_b.attention_index > ep_a.attention_index
    assert len(ep_a.raw_sha256) == 64

    # Biometric privacy: telemetry dict carries raw_eeg_sha256 + band summaries, NEVER raw waveform arrays
    td = ep_a.to_telemetry_dict()
    assert td["raw_eeg_sha256"] == ep_a.raw_sha256
    assert "raw_samples" not in td
    assert BCI_EPISTEMIC_NOTICE in td["epistemic_notice"]
    assert BCI_PRIVACY_NOTICE in td["privacy_notice"]

    # Feeds directly into VeritasStreamEncryptor.process_chunk(..., bci_attention=...)
    master = os.urandom(32)
    enc = VeritasStreamEncryptor(master, stream_context_name="BciVSAFTest")
    hdr = enc.write_header({"profile": "synthetic"})
    frame = enc.process_chunk(b"eeg-epoch-payload", is_final=True, bci_attention=ep_b.attention_index)
    dec = VeritasStreamDecryptor(master, stream_context_name="BciVSAFTest")
    dec.parse_header(hdr)
    pt, meta = dec.process_frame(frame)
    assert pt == b"eeg-epoch-payload"
    assert abs(meta["bci_attention"] - round(ep_b.attention_index, 2)) <= 0.01

    # Seal BCI session into VERITAS-STREAM-V1 + signed bundle via NotaryController
    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()
    out_stream = tmp_path / "bci_synthetic.stream.json"
    res = ctrl.seal_bci_session(
        str(out_stream),
        stream_id="bci-alpha-01",
        privkey_hex=priv_hex,
        profile="synthetic",
        epochs=4,
        window_s=0.5,
        synthetic_mode="alpha_relax",
        anchor_after_block_hash="b" * 64,
        also_write_bundle=True,
        seed=7,
    )
    assert res.verified_ok is True
    assert res.eos_sealed is True
    assert res.source_kind == "bci_eeg"
    assert res.chunk_count == 4
    assert res.bundle_path is not None and Path(res.bundle_path).is_file()

    audit = ctrl.audit_stream_file(
        res.stream_path, require_eos=True, expected_pubkey=key_info.pubkey_xonly
    )
    assert audit.ok is True
    vr = ctrl.verify_bundle(res.bundle_path, content_path=res.stream_path)
    assert vr.ok is True
    assert vr.epistemic_mass is not None
    assert vr.epistemic_mass.verifiability.state == "UNVERIFIED"

    # Hybrid PQC BCI sealing when PQC backend installed (ML-DSA-87 on v1.3.0)
    target_alg = "ML-DSA-87" if _vl_version_tuple() >= (1, 3, 0) else "SLH-DSA-SHA2-128s"
    if ctrl.pqc_backend_name(alg=target_alg) is not None:
        pqc_pub, pqc_priv = ctrl.generate_pqc_keypair(alg=target_alg)
        pqc_out = tmp_path / "bci_pqc.stream.json"
        res_pqc = ctrl.seal_bci_session(
            str(pqc_out),
            stream_id="bci-pqc-01",
            privkey_hex=priv_hex,
            pqc_privkey_hex=pqc_priv,
            pqc_pubkey=pqc_pub,
            pqc_alg=target_alg,
            profile="synthetic",
            epochs=2,
            window_s=0.5,
            also_write_bundle=True,
            seed=9,
        )
        assert res_pqc.pqc_alg == target_alg
        assert (
            ctrl.audit_stream_file(
                res_pqc.stream_path,
                require_eos=True,
                require_pqc=True,
                expected_pubkey=key_info.pubkey_xonly,
                expected_pqc_pubkey=pqc_pub,
            ).ok
            is True
        )


# ── 2. Mind Machine / AVS Synthesizer, AudioStrobe Safety Gate & WAV Seal ────

def test_avs_photosensitive_safety_gate_and_audiostrobe_spectrum() -> None:
    # AudioStrobe WITHOUT photosensitive_acknowledged=True MUST fail closed
    cfg_unsafe = AvsSessionConfig(
        mode="binaural",
        carrier_hz=220.0,
        beat_start_hz=10.0,
        beat_end_hz=10.0,
        duration_s=1.0,
        enable_audiostrobe=True,
        photosensitive_acknowledged=False,
    )
    with pytest.raises(PhotosensitiveSafetyError):
        synthesize_avs_stereo(cfg_unsafe)

    # Audio-only binaural: L peaks at 220 Hz, R peaks at 230 Hz, zero 19.2 kHz AudioStrobe energy
    sr = 44100
    cfg_bin = AvsSessionConfig(
        mode="binaural",
        carrier_hz=220.0,
        beat_start_hz=10.0,
        beat_end_hz=10.0,
        duration_s=1.0,
        sample_rate=sr,
        ambient_noise_gain=0.0,
        enable_audiostrobe=False,
    )
    stereo_bin = synthesize_avs_stereo(cfg_bin)
    assert stereo_bin.shape == (sr, 2)
    assert float(np.max(np.abs(stereo_bin))) <= 0.95

    freqs = np.fft.rfftfreq(sr, d=1.0 / sr)
    spec_l = np.abs(np.fft.rfft(stereo_bin[:, 0]))
    spec_r = np.abs(np.fft.rfft(stereo_bin[:, 1]))
    assert abs(float(freqs[int(np.argmax(spec_l))]) - 220.0) <= 2.0
    assert abs(float(freqs[int(np.argmax(spec_r))]) - 230.0) <= 2.0

    as_mask = (freqs >= AUDIOSTROBE_CARRIER_HZ - 100.0) & (freqs <= AUDIOSTROBE_CARRIER_HZ + 100.0)
    energy_off = float(np.max(spec_l[as_mask]))

    # With photosensitive_acknowledged=True, 19.2 kHz AudioStrobe carrier is cleanly present
    cfg_as = AvsSessionConfig(
        mode="binaural",
        carrier_hz=220.0,
        beat_start_hz=10.0,
        beat_end_hz=10.0,
        duration_s=1.0,
        sample_rate=sr,
        ambient_noise_gain=0.0,
        enable_audiostrobe=True,
        photosensitive_acknowledged=True,
    )
    stereo_as = synthesize_avs_stereo(cfg_as)
    assert float(np.max(np.abs(stereo_as))) <= 0.95
    spec_as = np.abs(np.fft.rfft(stereo_as[:, 0]))
    energy_on = float(np.max(spec_as[as_mask]))
    assert energy_on > energy_off * 100.0


def test_avs_presets_wav_export_sealing_and_closed_loop_bounds(tmp_path: Path) -> None:
    # Verify all built-in presets synthesize cleanly without clipping
    for preset_name in AVS_PRESETS:
        cfg = config_from_preset(preset_name, duration_s=0.5)
        stereo = synthesize_avs_stereo(cfg)
        assert stereo.ndim == 2 and stereo.shape[1] == 2
        assert float(np.max(np.abs(stereo))) <= 0.95

    # Deterministic WAV export + bundle sealing via NotaryController
    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()
    wav_path = tmp_path / "alpha_session.wav"
    out = ctrl.render_avs_session(
        str(wav_path),
        preset="ramp_alpha_to_theta",
        duration_s=1.0,
        also_seal_bundle=True,
        privkey_hex=priv_hex,
    )
    rnd = out["render"]
    seal = out["seal"]
    assert Path(rnd.wav_path).is_file()
    assert len(rnd.wav_sha256) == 64
    with wave.open(rnd.wav_path, "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 44100
        assert wf.getnframes() == 44100

    assert seal is not None
    vr = ctrl.verify_bundle(
        seal.bundle_path,
        content_path=rnd.wav_path,
        expected_pubkey=key_info.pubkey_xonly,
    )
    assert vr.ok is True

    # Closed-loop BCI -> AVS target frequency stays bounded and step-clamped
    nxt_up = compute_closed_loop_target_hz({"dominant_hz": 35.0}, goal_band="beta", current_beat_hz=10.0, max_step_hz=1.5)
    assert 10.0 <= nxt_up <= 11.5
    nxt_down = compute_closed_loop_target_hz({"dominant_hz": 1.0}, goal_band="delta", current_beat_hz=10.0, max_step_hz=1.5)
    assert 8.5 <= nxt_down <= 10.0


# ── 3. Offscreen Qt Smoke Test for BciAvsDialog & NotaryWidget Hook ──────────

def test_bci_avs_dialog_and_notary_widget_offscreen_smoke() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qt_compat import QApplication
    from notary_widget.bci_avs_dialog import BciAvsDialog
    from notary_widget.widget import NotaryWidget

    app = QApplication.instance() or QApplication([])
    w = NotaryWidget(compact=False)
    try:
        assert w.tabs.count() == 5
        assert [w.tabs.tabText(i) for i in range(5)] == [
            "Seal",
            "Verify",
            "Batch & Anchor",
            "Chains",
            "Keys",
        ]
        assert hasattr(w, "btn_seal_bci_avs")

        dlg = BciAvsDialog(w.controller, privkey_hex="11" * 32, parent=w)
        try:
            assert dlg.tabs.count() == 2
            # Photosensitive safety defaults MUST be OFF
            assert dlg.chk_audiostrobe.isChecked() is False
            assert dlg.chk_epilepsy_ack.isChecked() is False

            # Simulate preview render + closed-loop tuning
            rows = w.controller.sample_bci_preview(profile="synthetic", epochs=2, window_s=0.5, seed=123)
            dlg._render_bci_preview(rows)
            assert "epoka #0" in dlg.txt_bci_out.toPlainText()
            dlg._apply_closed_loop_from_bci()
            assert 1.0 <= dlg.spin_beat_start.value() <= 30.0
        finally:
            dlg.close()
            dlg.deleteLater()
    finally:
        w.close()
        w.deleteLater()
        app.processEvents()
