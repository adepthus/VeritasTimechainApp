# -*- coding: utf-8 -*-
"""Comprehensive tests for Camera QR Scanner, CMOS Auxiliary Entropy, Live Capture, and Widget GUI upgrades.

100% deterministic & headless — uses synthetic QR images, synthetic camera frames,
and mock sensor JSONL streams (no physical webcam or COM hardware required).
"""
from __future__ import annotations

import json
import os
import secrets
import sys
from pathlib import Path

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
from veritas_desktop.notary.live_capture import (  # noqa: E402
    ANALOG_HOLE_NOTICE,
    LiveSealedCaptureSession,
    parse_sensor_jsonl_lines,
)
from veritas_desktop.signing.airgap_qr import (  # noqa: E402
    AirGapQRCodec,
    AirGapQRFrameCollector,
    CameraQRScanner,
    classify_veritas_qr_payload,
    generate_qr_image_pil,
    qr_scanner_available,
)
from veritas_desktop.signing.entropy_engine import (  # noqa: E402
    VeritasEntropyHarvester,
    harvest_camera_entropy_seed,
)


def _vl_version_tuple() -> tuple[int, int, int]:
    parts = str(getattr(_vl, "__version__", "0.0.0")).split(".")[:3]
    return int(parts[0]), int(parts[1]), int(parts[2])


def _pil_qr_to_bgr(data: str):
    import numpy as np

    pil_img = generate_qr_image_pil(data, box_size=6, border=4).convert("RGB")
    arr = np.asarray(pil_img, dtype=np.uint8)
    return arr[:, :, ::-1].copy()


# ── 1. Air-Gap QR Frame Collector, Classifier & Camera/Image Decoder ─────────

def test_airgap_qr_collector_reassembly_and_fail_closed_conflicts() -> None:
    psbt_b64 = "cHNidP8BAHECAAAA" + ("A1B2C3D4" * 45)
    frames = AirGapQRCodec.encode_psbt_to_qr_frames(psbt_b64, chunk_size=120)
    assert len(frames) >= 3

    col = AirGapQRFrameCollector()
    # Out-of-order with duplicate scan (add last frame first, then all preceding frames)
    st1 = col.add_frame(frames[-1])
    assert st1["complete"] is False
    assert st1["collected"] == 1
    assert st1["total"] == len(frames)

    st_dup = col.add_frame(frames[-1])
    assert st_dup["duplicate"] is True
    assert st_dup["collected"] == 1

    for f in frames[:-1]:
        st = col.add_frame(f)
    assert st["complete"] is True
    assert st["payload"] == psbt_b64

    # Conflicting chunk for same index MUST fail closed
    col_conflict = AirGapQRFrameCollector()
    col_conflict.add_frame("p1of2 AAA")
    with pytest.raises(ValueError, match="Konflikt"):
        col_conflict.add_frame("p1of2 BBB")

    # Inconsistent total MUST fail closed
    col_total = AirGapQRFrameCollector()
    col_total.add_frame("p1of2 AAA")
    with pytest.raises(ValueError, match="Niespójna"):
        col_total.add_frame("p2of3 BBB")

    # Out-of-range index MUST fail closed
    with pytest.raises(ValueError):
        AirGapQRFrameCollector().add_frame("p5of3 AAA")


def test_qr_payload_classifier_variants_and_base64_case_preservation() -> None:
    # 1. PSBT
    c_psbt = classify_veritas_qr_payload("cHNidP8BAHECAAAA")
    assert c_psbt["kind"] == "psbt"

    # 2. Compact sha256: PQC pin
    c_fp = classify_veritas_qr_payload("SHA256:" + "AB" * 32)
    assert c_fp["kind"] == "pqc_pin"
    assert c_fp["expected_pqc_pubkey"] == "sha256:" + "ab" * 32

    # 3. 3456-char Base64 ML-DSA-87 pubkey preserves exact case
    mixed_b64 = ("AbCdEfGh" * 432)
    assert len(mixed_b64) == 3456
    c_ml = classify_veritas_qr_payload(mixed_b64)
    assert c_ml["kind"] == "pqc_pin"
    assert c_ml["expected_pqc_pubkey"] == mixed_b64

    # 4. Veritas JSON Receipt
    receipt_json = json.dumps(
        {
            "seal_id": "blake2b_" + "1" * 64,
            "bundle_digest": "2" * 64,
            "pubkey_xonly": "3" * 64,
            "pqc_pubkey_fingerprint": "sha256:" + "4" * 64,
        }
    )
    c_rcpt = classify_veritas_qr_payload(receipt_json)
    assert c_rcpt["kind"] == "veritas_receipt"
    assert c_rcpt["fields"]["expected_pubkey"] == "3" * 64
    assert c_rcpt["fields"]["expected_pqc_pubkey"] == "sha256:" + "4" * 64

    # 5. veritas:// URI
    c_uri = classify_veritas_qr_payload(
        f"veritas://verify?pubkey={'a'*64}&pqc_pubkey=sha256:{'b'*64}&seal_id=blake2b_{'c'*64}"
    )
    assert c_uri["kind"] == "veritas_uri"
    assert c_uri["fields"]["expected_pubkey"] == "a" * 64
    assert c_uri["fields"]["expected_pqc_pubkey"] == "sha256:" + "b" * 64


def test_camera_qr_scanner_and_image_scan_end_to_end(tmp_path: Path) -> None:
    if not qr_scanner_available():
        pytest.skip("Optional cv2/numpy not installed")

    # 1) Multi-frame animated Air-Gap PSBT scan via synthetic camera frames
    psbt_b64 = "cHNidP8BAHECAAAA" + ("VeritasAirGapPSBT" * 16)
    frames = AirGapQRCodec.encode_psbt_to_qr_frames(psbt_b64, chunk_size=110)
    assert len(frames) >= 3
    bgr_frames = [_pil_qr_to_bgr(f) for f in reversed(frames)]
    it = iter(bgr_frames)

    with CameraQRScanner(frame_provider=lambda: next(it, None)) as scanner:
        final_status = None
        for _ in range(len(bgr_frames)):
            _frame, st = scanner.step()
            assert st is not None
            if st.get("complete"):
                final_status = st
                break
    assert final_status is not None
    assert final_status["payload"] == psbt_b64
    assert final_status["classified"]["kind"] == "psbt"

    # 2) Image file QR scan via NotaryController (including Unicode filename on Windows)
    receipt_payload = json.dumps(
        {
            "bundle_digest": "e" * 64,
            "expected_pubkey": "f" * 64,
            "expected_pqc_pubkey": "sha256:" + "9" * 64,
        }
    )
    qr_img_path = tmp_path / "pokwitowanie_źródło.png"
    generate_qr_image_pil(receipt_payload, box_size=6, border=4).save(str(qr_img_path))

    ctrl = NotaryController()
    res = ctrl.scan_qr_image(str(qr_img_path))
    assert res["complete"] is True
    assert res["classified"]["kind"] == "veritas_receipt"
    assert res["classified"]["fields"]["expected_pubkey"] == "f" * 64
    assert res["classified"]["fields"]["expected_pqc_pubkey"] == "sha256:" + "9" * 64


# ── 2. Camera CMOS Auxiliary Entropy ─────────────────────────────────────────

def test_camera_cmos_auxiliary_entropy_bounds_and_csprng_mixing() -> None:
    # Static identical frames MUST NOT inflate estimated entropy
    h_static = VeritasEntropyHarvester()
    zero_frame = b"\x00" * 4096
    b1 = h_static.add_sensor_frame_bytes(zero_frame)
    b2 = h_static.add_sensor_frame_bytes(zero_frame)
    assert b1 <= 16.0
    assert b2 <= 16.0

    # Noisy CMOS-like differential frames produce valid 32 B HKDF-SHA512 CSPRNG-mixed seed
    noisy_frames = [secrets.token_bytes(2048) for _ in range(6)]
    it = iter(noisy_frames)
    ctrl = NotaryController()
    res = ctrl.harvest_camera_entropy(frame_count=6, frame_provider=lambda: next(it, None))
    assert len(res["seed_hex"]) == 64
    assert res["frames_sampled"] == 6
    assert res["csprng_mixed"] is True
    assert res["estimated_sensor_bits"] > 0.0
    assert "AUXILIARY_ENTROPY" in res["notice"]

    # Deterministic m/8374' derivation works directly with the harvested seed
    k_info, _priv = ctrl.derive_keypair(res["seed_hex"], account=0, role=0, index=0)
    assert k_info.derivation_path == "m/8374'/0'/0'/0/0"

    # Too few frames fails closed
    one_it = iter([secrets.token_bytes(64)])
    with pytest.raises(RuntimeError):
        harvest_camera_entropy_seed(frame_count=4, frame_provider=lambda: next(one_it, None))


# ── 3. Live Sealed Camera & Sensor Capture -> VERITAS-STREAM-V1 ──────────────

def test_live_camera_capture_direct_and_ring_buffer_verified_eos(tmp_path: Path) -> None:
    if not qr_scanner_available():
        pytest.skip("Optional cv2/numpy not installed")
    import numpy as np

    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()
    anchor_hash = "a" * 64

    # 1) Direct camera frame capture with Time-Sandwich lower bound + accompanying bundle
    synthetic_frames = [
        np.full((64, 96, 3), fill_value=(i * 37) % 255, dtype=np.uint8) for i in range(4)
    ]
    it1 = iter(synthetic_frames)
    out_stream = tmp_path / "cam_direct.stream.json"
    res = ctrl.seal_live_camera_capture(
        str(out_stream),
        stream_id="cam-witness-01",
        privkey_hex=priv_hex,
        max_frames=4,
        interval_s=0.0,
        checkpoint_interval=2,
        anchor_after_block_hash=anchor_hash,
        also_write_bundle=True,
        ai_claim="Live bench test capture",
        frame_provider=lambda: next(it1, None),
    )
    assert res.verified_ok is True
    assert res.eos_sealed is True
    assert res.chunk_count == 4
    assert res.anchor_after_block_hash == anchor_hash
    assert res.bundle_path is not None and Path(res.bundle_path).is_file()
    assert ANALOG_HOLE_NOTICE in res.analog_hole_notice

    # Verify sealed stream via NotaryController.audit_stream_file
    audit = ctrl.audit_stream_file(
        res.stream_path,
        require_eos=True,
        expected_pubkey=key_info.pubkey_xonly,
    )
    assert audit.ok is True
    assert audit.count == 4

    # Verify accompanying bundle via NotaryController.verify_bundle (state MUST stay UNVERIFIED)
    vr = ctrl.verify_bundle(
        res.bundle_path,
        content_path=res.stream_path,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
    )
    assert vr.ok is True
    assert vr.epistemic_mass is not None
    assert vr.epistemic_mass.verifiability.state == "UNVERIFIED"

    # 2) 0-disk RAM Ring-Buffer (Dashcam) mode: 7 frames ingested, keep only last 3
    ring_frames = [
        np.full((48, 64, 3), fill_value=(i * 29) % 255, dtype=np.uint8) for i in range(7)
    ]
    it2 = iter(ring_frames)
    out_ring = tmp_path / "cam_ring.stream.json"
    res_ring = ctrl.seal_live_camera_capture(
        str(out_ring),
        stream_id="cam-dashcam-01",
        privkey_hex=priv_hex,
        max_frames=7,
        interval_s=0.0,
        ring_buffer_size=3,
        also_write_bundle=False,
        frame_provider=lambda: next(it2, None),
    )
    assert res_ring.ring_buffer_used is True
    assert res_ring.dropped_ring_items == 4
    assert res_ring.chunk_count == 3
    assert res_ring.eos_sealed is True
    assert ctrl.audit_stream_file(res_ring.stream_path, require_eos=True).ok is True


def test_external_sensor_jsonl_sealing_and_strict_rejection(tmp_path: Path) -> None:
    ctrl = NotaryController()
    key_info, priv_hex = ctrl.generate_keypair()

    # Valid cold-chain / lab telemetry JSONL
    sensor_file = tmp_path / "coldchain.jsonl"
    sensor_file.write_text(
        "\n".join(
            [
                '{"temp_c": 4.1, "humidity_pct": 52.0, "unit": "lab-fridge-1"}',
                '{"temp_c": 4.3, "humidity_pct": 51.8, "unit": "lab-fridge-1"}',
                '{"temp_c": 4.2, "humidity_pct": 51.9, "unit": "lab-fridge-1"}',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    out_stream = tmp_path / "coldchain.stream.json"
    res = ctrl.seal_sensor_telemetry_file(
        str(sensor_file),
        str(out_stream),
        stream_id="coldchain-epoch-1",
        sensor_id="ds18b20-01",
        privkey_hex=priv_hex,
        also_write_bundle=True,
    )
    assert res.verified_ok is True
    assert res.chunk_count == 3
    assert res.eos_sealed is True
    assert ctrl.audit_stream_file(
        res.stream_path, require_eos=True, expected_pubkey=key_info.pubkey_xonly
    ).ok is True

    # Fail-closed on NaN and duplicate keys in sensor JSONL
    with pytest.raises(ValueError):
        parse_sensor_jsonl_lines(['{"temp_c": NaN}'])
    with pytest.raises(ValueError):
        parse_sensor_jsonl_lines(['{"temp_c": 4.1, "temp_c": 99.0}'])

    # Hybrid PQC (ML-DSA-87 on v1.3.0, or SLH-DSA-SHA2-128s) sensor sealing when backend installed
    target_alg = "ML-DSA-87" if _vl_version_tuple() >= (1, 3, 0) else "SLH-DSA-SHA2-128s"
    if ctrl.pqc_backend_name(alg=target_alg) is not None:
        pqc_pub, pqc_priv = ctrl.generate_pqc_keypair(alg=target_alg)
        fp = ctrl.pqc_pubkey_fingerprint(pqc_pub, alg=target_alg)
        pqc_stream = tmp_path / "sensor_pqc.stream.json"
        res_pqc = ctrl.seal_sensor_telemetry_file(
            str(sensor_file),
            str(pqc_stream),
            stream_id="coldchain-pqc-1",
            sensor_id="ds18b20-01",
            privkey_hex=priv_hex,
            pqc_privkey_hex=pqc_priv,
            pqc_pubkey=pqc_pub,
            pqc_alg=target_alg,
            also_write_bundle=True,
        )
        assert res_pqc.pqc_alg == target_alg
        assert res_pqc.pqc_pubkey == pqc_pub
        # Verify stream with exact pubkey (and compact sha256: pin on v1.3.0)
        pin_to_check = fp if _vl_version_tuple() >= (1, 3, 0) else pqc_pub
        assert (
            ctrl.audit_stream_file(
                res_pqc.stream_path,
                require_eos=True,
                require_pqc=True,
                expected_pubkey=key_info.pubkey_xonly,
                expected_pqc_pubkey=pin_to_check,
            ).ok
            is True
        )


# ── 4. Offscreen Qt Smoke Test for New Widget Controls & Dialogs ─────────────

def test_notary_widget_new_camera_qr_pins_and_pqc_controls_offscreen() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qt_compat import QApplication, QLineEdit
    from notary_widget.camera_dialogs import CameraQRScannerDialog, LiveCaptureDialog
    from notary_widget.widget import NotaryWidget

    app = QApplication.instance() or QApplication([])
    w = NotaryWidget(compact=False)
    try:
        # Existing 5-tab contract preserved
        assert w.tabs.count() == 5
        assert [w.tabs.tabText(i) for i in range(5)] == [
            "Seal",
            "Verify",
            "Batch & Anchor",
            "Chains",
            "Keys",
        ]

        # Verify tab: new pin inputs + QR scan button + fail-closed default
        assert w.chk_verify_fail_closed_unpinned.isChecked() is True
        w.apply_scanned_qr_result(
            {
                "complete": True,
                "collected": 1,
                "total": 1,
                "payload": "{}",
                "classified": {
                    "kind": "veritas_receipt",
                    "fields": {
                        "expected_pubkey": "1" * 64,
                        "expected_pqc_pubkey": "sha256:" + "2" * 64,
                        "expected_verifier_pubkeys": ["3" * 64],
                    },
                },
            }
        )
        assert w.edit_verify_expected_pk.text() == "1" * 64
        assert w.edit_verify_expected_pqc_pk.text() == "sha256:" + "2" * 64
        assert w.edit_verify_verifier_pks.text() == "3" * 64
        assert w.chk_req_pqc.isChecked() is True

        # Keys tab: PQC algorithm selector + fingerprint field + camera CMOS entropy hook
        assert w.combo_pqc_alg.count() >= 1
        assert w.edit_seed_hex.echoMode() == QLineEdit.Password
        w._on_camera_entropy_ready(
            {"seed_hex": "ab" * 32, "frames_sampled": 8, "estimated_sensor_bits": 64.0}
        )
        assert w.edit_seed_hex.text() == "ab" * 32
        w._action_derive_key()
        assert w.edit_key_path.text() == "m/8374'/0'/0'/0/0"

        # Dialogs instantiate cleanly offscreen
        qr_dlg = CameraQRScannerDialog(w.controller, parent=w)
        qr_dlg.close()
        qr_dlg.deleteLater()

        cap_dlg = LiveCaptureDialog(w.controller, privkey_hex="11" * 32, parent=w)
        assert cap_dlg.combo_mode.count() == 4
        cap_dlg.close()
        cap_dlg.deleteLater()
    finally:
        w.close()
        w.deleteLater()
        app.processEvents()
