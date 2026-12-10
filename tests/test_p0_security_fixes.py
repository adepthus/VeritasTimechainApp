# -*- coding: utf-8 -*-
"""
Fail-closed regression tests for all 11 P0 security blockers (P0.1 .. P0.11)
identified during the Layer 3 security audit (P0).
"""
from __future__ import annotations

import base64
import builtins
import hashlib
import io
import json
import os
import re
import sys
import types
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


_QAPP = None


def _ensure_qapp():
    global _QAPP
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    _QAPP = app
    return app


def _make_taproot_address_and_key():
    from embit import ec, script as embit_script
    priv_bytes = bytes.fromhex("11" * 32)
    priv = ec.PrivateKey(priv_bytes)
    pub = priv.get_public_key()
    xonly = pub.xonly()
    sc = embit_script.Script(b"\x51\x20" + xonly)
    return sc.address(), priv_bytes, xonly, pub


# =============================================================================
# P0.1: capture_engine.py — out.release() BEFORE _post_stamp_actions()
# =============================================================================

def test_p0_1_video_worker_releases_writer_before_post_stamp(tmp_path, monkeypatch):
    import capture_engine

    events = []
    out_file = str(tmp_path / "capture.mp4")

    class _FakeWriter:
        def __init__(self, path, fourcc, fps, size):
            events.append(("init", path))

        def write(self, frame):
            events.append(("write", None))

        def release(self):
            events.append(("release", None))

    class _FakeShot:
        size = (4, 4)
        bgra = b"\x00" * (4 * 4 * 4)

    class _FakeMSS:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def grab(self, bbox):
            return _FakeShot()

    fake_cv2 = types.SimpleNamespace(
        VideoWriter=_FakeWriter,
        VideoWriter_fourcc=lambda *a: 0,
        cvtColor=lambda arr, code: arr,
        COLOR_RGB2BGR=0,
    )
    fake_mss = types.SimpleNamespace(mss=lambda: _FakeMSS())

    monkeypatch.setitem(sys.modules, "cv2", fake_cv2)
    monkeypatch.setitem(sys.modules, "mss", fake_mss)
    monkeypatch.setattr(capture_engine, "cv2", fake_cv2, raising=False)
    monkeypatch.setattr(capture_engine, "mss", fake_mss, raising=False)
    monkeypatch.setattr(
        capture_engine.PillowWatermarkEngine,
        "add_watermark",
        staticmethod(lambda img, *a, **kw: img),
    )

    # Make loop run exactly one frame by advancing time on second check
    times = iter([1000.0, 1000.1, 1010.0])
    monkeypatch.setattr(capture_engine.time, "time", lambda: next(times, 1010.0))
    monkeypatch.setattr(capture_engine.time, "sleep", lambda _s: None)

    cfg = {"video_duration": 1}
    cm = capture_engine.CaptureManager(
        config=cfg,
        get_watermark_text_func=lambda: "VERITAS",
        get_data_snapshot_func=lambda: {"blockheight": 900000, "hash_full": "00" * 32},
        get_current_glyph_func=lambda: "V",
        get_current_seal_id_func=lambda: "SEAL-1",
        on_success_func=lambda fp, kind: events.append(("success", fp)),
        on_error_func=lambda err: events.append(("error", err)),
        on_progress_func=lambda *a: None,
    )
    monkeypatch.setattr(cm, "_get_capture_filename", lambda _ext: out_file)
    monkeypatch.setattr(cm, "_get_capture_bbox", lambda _reg: {"left": 0, "top": 0, "width": 4, "height": 4})
    monkeypatch.setattr(cm, "_post_stamp_actions", lambda fp: events.append(("post_stamp", fp)))

    cm._video_worker()

    names = [e[0] for e in events]
    assert "error" not in names, f"Unexpected error in _video_worker: {events}"
    assert "release" in names and "post_stamp" in names
    assert names.count("release") == 1, "VideoWriter.release() must be called exactly once (out = None before finally)"
    assert names.index("release") < names.index("post_stamp"), (
        f"P0.1 violation: out.release() must occur BEFORE _post_stamp_actions(); order was {names}"
    )


# =============================================================================
# P0.2: timechain_app_qt.py — PDF fail-closed verification + RichText escaping
# =============================================================================

def test_p0_2_verify_pdf_file_fail_closed_and_html_escaping(tmp_path, monkeypatch):
    _ensure_qapp()
    import timechain_app_qt
    from PyQt5.QtWidgets import QMessageBox

    captured = []
    ctx_events = []

    def _fake_exec(self):
        captured.append((self.windowTitle(), self.text()))
        return QMessageBox.Ok

    monkeypatch.setattr(QMessageBox, "exec_", _fake_exec)

    _, priv_bytes, xonly, _ = _make_taproot_address_and_key()
    orig_hash = hashlib.sha256(b"original-pdf-content").digest()

    import veritas_engine as ve
    from signature_utils import sign_schnorr_digest
    valid_sig = sign_schnorr_digest(priv_bytes, orig_hash)

    xmp_by_path = {}

    class _FakeStream:
        def __init__(self, raw: bytes):
            self._raw = raw

        def read_bytes(self):
            return self._raw

    class _FakePDF:
        def __init__(self, path: str):
            self._path = path
            self.Root = {"/Metadata": _FakeStream(xmp_by_path[path])}

        def __enter__(self):
            ctx_events.append(("enter", self._path))
            return self

        def __exit__(self, exc_type, exc, tb):
            ctx_events.append(("exit", self._path))
            return False

    fake_pikepdf = types.SimpleNamespace(open=lambda path: _FakePDF(str(path)))
    monkeypatch.setitem(sys.modules, "pikepdf", fake_pikepdf)

    def _write_pdf_with_xmp(path: Path, *, seal: str, sig_hex: str, include_sig: bool = True):
        sig_block = (
            f"<veritas:public_key>{xonly.hex()}</veritas:public_key>"
            f"<veritas:file_sha256>{orig_hash.hex()}</veritas:file_sha256>"
            f"<veritas:signature>{sig_hex}</veritas:signature>"
            if include_sig
            else ""
        )
        xmp = (
            '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
            '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
            '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            '<rdf:Description xmlns:veritas="http://veritas.local/ns">'
            f"<veritas:seal>{seal}</veritas:seal>"
            "<veritas:blockheight>900000</veritas:blockheight>"
            "<veritas:hash>abcd</veritas:hash>"
            "<veritas:glyph><b>GLYPH</b></veritas:glyph>"
            f"{sig_block}"
            "</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end=\"w\"?>"
        ).encode("utf-8")
        path.write_bytes(b"%PDF-1.7\n%forged-body-bytes\n%%EOF\n")
        xmp_by_path[str(path)] = xmp

    host = types.SimpleNamespace()
    verify_pdf = timechain_app_qt.TimechainWidgetQt._verify_pdf_file.__get__(host)

    orig_qmb_init = QMessageBox.__init__
    monkeypatch.setattr(QMessageBox, "__init__", lambda self, parent=None: orig_qmb_init(self, None))
    monkeypatch.setattr(ve, "verify_proof_signature", lambda pk, sig, digest: sig == valid_sig and digest == orig_hash)

    # 1) Valid XMP sig + XSS injection payload -> MUST NOT claim green full PDF verify, MUST escape HTML, MUST use `with`
    pdf1 = tmp_path / "valid_xmp_xss.pdf"
    _write_pdf_with_xmp(pdf1, seal="<img src=x onerror=alert(1)>", sig_hex=valid_sig.hex(), include_sig=True)
    verify_pdf(str(pdf1))

    assert ("enter", str(pdf1)) in ctx_events and ("exit", str(pdf1)) in ctx_events, (
        "P0.2: pikepdf.open() must be used as a context manager (`with pikepdf.open(...) as pdf:`)"
    )
    assert len(captured) == 1
    _title, html_text = captured[-1]
    assert "ZWERYFIKOWANY POPRAWNIE" not in html_text, "P0.2: PDF body must NEVER be marked fully verified from XMP alone"
    assert "NIEZWERYFIKOWANA" in html_text
    assert "#F5A623" in html_text
    assert "<img src=x" not in html_text, "P0.2: Untrusted XMP field was not HTML-escaped!"
    assert "&lt;img src=x onerror=alert(1)&gt;" in html_text
    assert "&lt;b&gt;GLYPH&lt;/b&gt;" in html_text

    # 2) Invalid XMP signature -> RED fail-closed
    pdf2 = tmp_path / "bad_sig.pdf"
    bad_sig = bytes([valid_sig[0] ^ 0xFF]) + valid_sig[1:]
    _write_pdf_with_xmp(pdf2, seal="SEAL-BAD", sig_hex=bad_sig.hex(), include_sig=True)
    verify_pdf(str(pdf2))
    _title, html_text2 = captured[-1]
    assert "#E74C3C" in html_text2
    assert "FAIL-CLOSED" in html_text2

    # 3) Missing XMP signature -> RED fail-closed
    pdf3 = tmp_path / "missing_sig.pdf"
    _write_pdf_with_xmp(pdf3, seal="SEAL-NOSIG", sig_hex="", include_sig=False)
    verify_pdf(str(pdf3))
    _title, html_text3 = captured[-1]
    assert "#E74C3C" in html_text3
    assert "FAIL-CLOSED" in html_text3


def test_p0_2_verify_png_file_escapes_html(tmp_path, monkeypatch):
    _ensure_qapp()
    from PIL import Image, PngImagePlugin
    from PyQt5.QtWidgets import QMessageBox
    import timechain_app_qt

    captured = []
    orig_qmb_init = QMessageBox.__init__
    monkeypatch.setattr(QMessageBox, "__init__", lambda self, parent=None: orig_qmb_init(self, None))
    monkeypatch.setattr(QMessageBox, "exec_", lambda self: (captured.append(self.text()), QMessageBox.Ok)[1])

    png_path = tmp_path / "xss.png"
    img = Image.new("RGB", (8, 8), (10, 20, 30))
    info = PngImagePlugin.PngInfo()
    info.add_text("veritas_seal", "<script>alert('xss')</script>")
    info.add_text("veritas_glyph", "<a href='http://evil'>click</a>")
    img.save(str(png_path), "PNG", pnginfo=info)

    host = types.SimpleNamespace()
    verify_png = timechain_app_qt.TimechainWidgetQt._verify_png_file.__get__(host)
    verify_png(str(png_path))

    assert len(captured) == 1
    assert "<script>" not in captured[0]
    assert "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;" in captured[0]
    assert "<a href=" not in captured[0]


# =============================================================================
# P0.3: qt_dialogs.py — VeritasNotaryDeskDialog fail-closed verification
# =============================================================================

def test_p0_3_notary_desk_verification_fail_closed(tmp_path, monkeypatch):
    _ensure_qapp()
    import qt_dialogs
    import timestamp_engine
    from signature_utils import sign_schnorr

    _, priv_bytes, xonly, _ = _make_taproot_address_and_key()

    cfg = {
        "capture_folder": str(tmp_path),
        "use_custom_node": False,
        "glyph_public_key": xonly.hex(),
        "glyph_private_key": priv_bytes.hex(),
    }
    dlg = qt_dialogs.VeritasNotaryDeskDialog(cfg, file_paths=None, parent=None)

    try:
        # Helper to run _select_file_for_verification on a given path
        def run_verify(fpath: Path):
            monkeypatch.setattr(
                qt_dialogs.QFileDialog,
                "getOpenFileName",
                staticmethod(lambda *a, **kw: (str(fpath), "")),
            )
            dlg._select_file_for_verification()
            return dlg.lbl_verify_status_banner.text(), dlg.lbl_verify_status_banner.styleSheet(), dlg.txt_verify_details.toPlainText()

        # 1) No sidecar proof files -> YELLOW warning banner (NOT green!)
        f_plain = tmp_path / "no_proof.txt"
        f_plain.write_bytes(b"unsealed document bytes")
        banner, style, details = run_verify(f_plain)
        assert "#78350f" in style, f"Expected YELLOW warning when no proofs exist, got: {style}"
        assert "#064e3b" not in style

        # 2) .veritas.json hash mismatch -> RED fail banner
        f_tampered = tmp_path / "tampered.txt"
        f_tampered.write_bytes(b"modified content after sealing")
        (tmp_path / "tampered.veritas.json").write_text(
            json.dumps({
                "seal_id": "VERITAS-TEST-1",
                "timestamp_utc": "2026-11-30T00:00:00Z",
                "file_sha256": "00" * 32,
                "file_blake2b": "00" * 64,
            }),
            encoding="utf-8",
        )
        banner, style, details = run_verify(f_tampered)
        assert "#7f1d1d" in style, f"Expected RED fail banner on hash mismatch, got: {style}"
        assert "NIEUDANA" in banner

        # 3) Matching SHA-256 + INVALID Schnorr signature -> RED fail banner
        f_badsig = tmp_path / "badsig.txt"
        data_bs = b"document with forged schnorr sig"
        f_badsig.write_bytes(data_bs)
        sha_bs = hashlib.sha256(data_bs).hexdigest()
        valid_sig = sign_schnorr(priv_bytes, sha_bs.encode("utf-8"))
        forged_sig = bytes([valid_sig[0] ^ 0xFF]) + valid_sig[1:]
        (tmp_path / "badsig.veritas.json").write_text(
            json.dumps({
                "seal_id": "VERITAS-BADSIG",
                "timestamp_utc": "2026-11-30T00:00:00Z",
                "file_sha256": sha_bs,
                "identity_public_key": xonly.hex(),
                "schnorr_signature": forged_sig.hex(),
            }),
            encoding="utf-8",
        )
        banner, style, details = run_verify(f_badsig)
        assert "#7f1d1d" in style, f"Expected RED fail banner on invalid Schnorr sig, got: {style}"
        assert "NIEPRAWIDŁOWY" in details or "BŁĄD" in details

        # 4) Matching SHA-256 + VALID Schnorr signature -> GREEN banner
        f_good = tmp_path / "good.txt"
        data_good = b"authentic sealed document"
        f_good.write_bytes(data_good)
        sha_good = hashlib.sha256(data_good).hexdigest()
        sig_good = sign_schnorr(priv_bytes, sha_good.encode("utf-8"))
        (tmp_path / "good.veritas.json").write_text(
            json.dumps({
                "seal_id": "VERITAS-GOOD",
                "timestamp_utc": "2026-11-30T00:00:00Z",
                "file_sha256": sha_good,
                "identity_public_key": xonly.hex(),
                "schnorr_signature": sig_good.hex(),
            }),
            encoding="utf-8",
        )
        banner, style, details = run_verify(f_good)
        assert "#064e3b" in style, f"Expected GREEN banner on valid proof + Schnorr sig, got: {style}"
        assert "ZWERYFIKOWANY POPRAWNIE" in details

        # 5) Present .ots proof MUST actually call verify_ots_file(ots_path, file_path, ...) in correct argument order!
        f_ots = tmp_path / "with_ots.txt"
        f_ots.write_bytes(b"ots test content")
        ots_file = tmp_path / "with_ots.txt.ots"
        ots_file.write_bytes(b"invalid-ots-bytes")

        calls = []

        def _spy_verify_ots(ots_p, file_p, **kw):
            calls.append((ots_p, file_p))
            return False, "ODRZUCONO (fail-closed): pending/invalid OTS"

        monkeypatch.setattr(timestamp_engine, "verify_ots_file", _spy_verify_ots)
        banner, style, details = run_verify(f_ots)
        assert len(calls) == 1
        assert calls[0] == (str(ots_file), str(f_ots)), (
            f"P0.3: verify_ots_file called with wrong argument order: {calls[0]}"
        )
        assert "#7f1d1d" in style, "Expected RED banner when OTS verification fails"

        # 6) When verify_ots_file succeeds -> GREEN banner
        monkeypatch.setattr(timestamp_engine, "verify_ots_file", lambda o, f, **kw: (True, "OK block 900000"))
        banner, style, details = run_verify(f_ots)
        assert "#064e3b" in style

        # 7) _stream_file_hashes matches hashlib exactly (SHA-256 + Blake2b-256)
        s_sha, s_blake, s_sz = dlg._stream_file_hashes(str(f_good), chunk_size=7)
        assert s_sha == hashlib.sha256(data_good).hexdigest()
        assert s_blake == hashlib.blake2b(data_good, digest_size=32).hexdigest()
        assert s_sz == len(data_good)

        # 8) _open_output_folder uses QDesktopServices.openUrl (Windows-safe, no xdg-open)
        opened_urls = []
        from PyQt5.QtGui import QDesktopServices
        monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda url: (opened_urls.append(url), True)[1]))
        dlg._open_output_folder()
        assert len(opened_urls) == 1
        assert opened_urls[0].isLocalFile()
    finally:
        dlg.close()


# =============================================================================
# P0.4: timestamp_engine.py — RFC 3161 fail-closed & OTS empty/pending rejection
# =============================================================================

def test_p0_4_rfc3161_strict_fail_closed(tmp_path, monkeypatch):
    import shutil
    import subprocess
    import timestamp_engine

    doc = tmp_path / "doc.bin"
    doc.write_bytes(b"veritas rfc3161 test payload")
    digest = hashlib.sha256(doc.read_bytes()).digest()

    # Craft a fake DER blob with SHA-256 OID + 0x04 0x20 <digest> (used to fool naive scanner!)
    sha256_oid = bytes([0x60, 0x86, 0x48, 0x01, 0x65, 0x03, 0x04, 0x02, 0x01])
    fake_tsr_bytes = b"\x30\x40" + sha256_oid + b"\x05\x00\x04\x20" + digest + b"\x00" * 16
    tsr = tmp_path / "doc.bin.tsr"
    tsr.write_bytes(fake_tsr_bytes)

    # 1) OpenSSL missing -> MUST return False (never fall back to naive OID match)
    monkeypatch.setattr(shutil, "which", lambda _cmd: None)
    ok, msg = timestamp_engine.verify_rfc3161_file(str(tsr), str(doc))
    assert ok is False, f"P0.4 violation: returned True without OpenSSL! ({msg})"

    # 2) OpenSSL present, but rejects signature -> MUST return False
    monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/bin/openssl")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: types.SimpleNamespace(returncode=1, stdout="", stderr="Verification: FAILED"),
    )
    ok, msg = timestamp_engine.verify_rfc3161_file(str(tsr), str(doc))
    assert ok is False, f"P0.4 violation: returned True when OpenSSL rejected TSA signature! ({msg})"

    # 3) Non-DER .tsr -> MUST return False
    bad_tsr = tmp_path / "not_der.tsr"
    bad_tsr.write_bytes(b"<html>not a tsr</html>")
    ok, msg = timestamp_engine.verify_rfc3161_file(str(bad_tsr), str(doc))
    assert ok is False

    # 4) OpenSSL returns Verification: OK -> returns True
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: types.SimpleNamespace(returncode=0, stdout="Verification: OK\nTime stamp: Nov 30 2026", stderr=""),
    )
    ok, msg = timestamp_engine.verify_rfc3161_file(str(tsr), str(doc))
    assert ok is True


def test_p0_4_ots_rejects_empty_and_pending_attestations(tmp_path, monkeypatch):
    pytest.importorskip("opentimestamps")
    import opentimestamps
    from opentimestamps.core.timestamp import DetachedTimestampFile
    from opentimestamps.core.op import OpSHA256
    from opentimestamps.core.notary import PendingAttestation, BitcoinBlockHeaderAttestation
    import timestamp_engine

    doc = tmp_path / "evidence.txt"
    doc.write_bytes(b"veritas ots fail-closed test")

    def _serialize(detached: DetachedTimestampFile, out_path: Path):
        with open(out_path, "wb") as f:
            ctx = opentimestamps.core.serialize.StreamSerializationContext(f)
            detached.serialize(ctx)

    # 1) 0 attestations -> MUST fail closed (False)
    with open(doc, "rb") as f:
        det_empty = DetachedTimestampFile.from_fd(OpSHA256(), f)
    ots_empty = tmp_path / "empty.ots"
    ots_empty.write_bytes(b"placeholder-for-deserialized-0-attestation-ots")
    with monkeypatch.context() as mp:
        mp.setattr(DetachedTimestampFile, "deserialize", classmethod(lambda cls, ctx: det_empty))
        ok, msg = timestamp_engine.verify_ots_file(str(ots_empty), str(doc))
    assert ok is False, f"P0.4 violation: 0-attestation OTS returned True! ({msg})"

    # 2) Pending-only attestation -> MUST fail closed (False)
    with open(doc, "rb") as f:
        det_pending = DetachedTimestampFile.from_fd(OpSHA256(), f)
    det_pending.timestamp.attestations.add(PendingAttestation("https://alice.btc.calendar.opentimestamps.org"))
    ots_pending = tmp_path / "pending.ots"
    _serialize(det_pending, ots_pending)
    ok, msg = timestamp_engine.verify_ots_file(str(ots_pending), str(doc))
    assert ok is False, f"P0.4 violation: pending-only OTS returned True! ({msg})"

    # 3) BitcoinBlockHeaderAttestation against WRONG file -> MUST fail closed (False)
    with open(doc, "rb") as f:
        det_btc = DetachedTimestampFile.from_fd(OpSHA256(), f)
    det_btc.timestamp.attestations.add(BitcoinBlockHeaderAttestation(850000))
    ots_btc = tmp_path / "confirmed.ots"
    _serialize(det_btc, ots_btc)

    other_doc = tmp_path / "other.txt"
    other_doc.write_bytes(b"different content")
    ok_wrong, _ = timestamp_engine.verify_ots_file(str(ots_btc), str(other_doc))
    assert ok_wrong is False

    # 4) BitcoinBlockHeaderAttestation against matching file (no node_url) -> True with caveat
    ok_match, msg_match = timestamp_engine.verify_ots_file(str(ots_btc), str(doc))
    assert ok_match is True
    assert "850000" in msg_match


def test_p0_4_submit_to_rfc3161_https_nonce_and_der_check(tmp_path, monkeypatch):
    import timestamp_engine

    doc = tmp_path / "file.txt"
    doc.write_bytes(b"timestamp me")

    # 1) Plain HTTP to remote host MUST be blocked
    posted = []

    class _FakeSession:
        def post(self, url, data=None, headers=None, timeout=None, **kw):
            posted.append((url, data))
            return types.SimpleNamespace(status_code=200, content=b"\x30\x05\x02\x01\x00\x05\x00")

    monkeypatch.setattr(timestamp_engine, "get_http_session", lambda url, cfg=None: _FakeSession())
    assert timestamp_engine.submit_to_rfc3161(str(doc), "http://tsa.example.com/tsr") is None
    assert len(posted) == 0

    # 2) Non-DER response MUST NOT write .tsr
    class _HtmlSession:
        def post(self, url, data=None, headers=None, timeout=None, **kw):
            return types.SimpleNamespace(status_code=200, content=b"<html>error</html>")

    monkeypatch.setattr(timestamp_engine, "get_http_session", lambda url, cfg=None: _HtmlSession())
    assert timestamp_engine.submit_to_rfc3161(str(doc), "https://tsa.example.com/tsr") is None
    assert not (tmp_path / "file.txt.tsr").exists()

    # 3) Valid HTTPS + DER response includes random 64-bit nonce (two TSQs differ)
    monkeypatch.setattr(timestamp_engine, "get_http_session", lambda url, cfg=None: _FakeSession())
    res1 = timestamp_engine.submit_to_rfc3161(str(doc), "https://tsa.example.com/tsr")
    res2 = timestamp_engine.submit_to_rfc3161(str(doc), "https://tsa.example.com/tsr")
    assert res1 is not None and res2 is not None
    assert len(posted) == 2
    assert posted[0][1][0] == 0x30
    assert posted[0][1] != posted[1][1], "P0.4: TimeStampReq must include a random nonce"


def test_p0_4_rpc_calls_pass_tls_verify(monkeypatch):
    import timestamp_engine

    seen_verify = []

    class _FakeSess:
        def post(self, url, json=None, auth=None, timeout=None, verify=None, **kw):
            seen_verify.append((json.get("method"), verify))
            method = json.get("method")
            if method == "getblockcount":
                return types.SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"result": 900000})
            if method == "walletcreatefundedpsbt":
                return types.SimpleNamespace(status_code=200, json=lambda: {"result": {"psbt": "cHNidP8=", "fee": 0.00001}})
            if method == "walletprocesspsbt":
                return types.SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"result": {"psbt": "signed"}})
            if method == "finalizepsbt":
                return types.SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"result": {"hex": "02000000"}})
            if method == "sendrawtransaction":
                return types.SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"result": "aa" * 32})
            return types.SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"result": None})

    monkeypatch.setattr(timestamp_engine, "get_http_session", lambda url, cfg=None: _FakeSess())

    timestamp_engine.bitcoin_rpc_call("https://node.example.com:8332", "u", "p", "getblockcount")
    timestamp_engine.generate_opreturn_psbt("VERITAS", node_url="https://node.example.com:8332", node_user="u", node_pass="p")
    timestamp_engine.broadcast_via_core("cHNidP8=", "https://node.example.com:8332", "u", "p")

    assert len(seen_verify) == 5
    for method, verify_val in seen_verify:
        assert verify_val is True, f"P0.4/P1.3: RPC call {method} did not enforce verify=True on remote HTTPS!"


# =============================================================================
# P0.5: nostr_gossip.py — Tor proxy wiring, no fake True, NIP-01 OK, bech32
# =============================================================================

def test_p0_5_nostr_tor_proxy_and_nip11(monkeypatch):
    import nostr_gossip

    pool = nostr_gossip.NostrRelayPool(
        relays=["wss://relay.damus.io"],
        tor_proxy="socks5://127.0.0.1:9050",
    )
    assert pool._resolve_tor_proxy("wss://relay.damus.io") == "socks5h://127.0.0.1:9050"
    assert pool._ws_proxy_kwargs("wss://relay.damus.io") == {
        "http_proxy_host": "127.0.0.1",
        "http_proxy_port": 9050,
        "proxy_type": "socks5h",
    }
    # Localhost bypasses Tor proxy
    assert pool._resolve_tor_proxy("ws://127.0.0.1:8080") is None

    ws_calls = []
    http_calls = []

    class _FakeWS:
        def send(self, _m): pass
        def settimeout(self, _t): pass
        def recv(self): return '["EOSE","ping_test"]'
        def close(self): pass

    fake_ws_mod = types.SimpleNamespace(
        create_connection=lambda url, **kw: (ws_calls.append((url, kw)), _FakeWS())[1]
    )
    monkeypatch.setitem(sys.modules, "websocket", fake_ws_mod)

    import requests
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, **kw: (
            http_calls.append((url, kw)),
            types.SimpleNamespace(status_code=200, json=lambda: {"software": "strfry", "version": "1.0", "supported_nips": [1]}),
        )[1],
    )

    pool.ping_relay("wss://relay.damus.io")
    assert len(ws_calls) == 1
    assert ws_calls[0][1].get("http_proxy_host") == "127.0.0.1"
    assert ws_calls[0][1].get("http_proxy_port") == 9050
    assert ws_calls[0][1].get("proxy_type") == "socks5h"

    assert len(http_calls) == 1
    assert http_calls[0][1].get("proxies") == {
        "http": "socks5h://127.0.0.1:9050",
        "https": "socks5h://127.0.0.1:9050",
    }

    # ConfigManager.last_instance() fallback when tor_proxy=None and tor_enabled=True
    import timechain_config
    fake_cfg = types.SimpleNamespace(get_tor_proxy_url=lambda: "socks5h://127.0.0.1:9150")
    monkeypatch.setattr(timechain_config.ConfigManager, "last_instance", classmethod(lambda cls: fake_cfg))
    pool_fallback = nostr_gossip.NostrRelayPool(relays=["wss://nos.today"], tor_proxy=None)
    assert pool_fallback._resolve_tor_proxy("wss://nos.today") == "socks5h://127.0.0.1:9150"


def test_p0_5_nostr_no_fake_true_without_websocket_and_nip01_ok(monkeypatch):
    import nostr_gossip

    pool = nostr_gossip.NostrRelayPool(relays=["wss://relay.damus.io"])
    ev = {"id": "ab" * 32, "pubkey": "11" * 32, "created_at": 1700000000, "kind": 30078, "tags": [], "content": "x", "sig": "22" * 64}

    # 1) Missing websocket-client -> MUST return False (NO fake True!)
    real_import = builtins.__import__

    def _block_ws(name, *a, **kw):
        if name == "websocket":
            raise ImportError("No module named 'websocket'")
        return real_import(name, *a, **kw)

    monkeypatch.delitem(sys.modules, "websocket", raising=False)
    monkeypatch.setattr(builtins, "__import__", _block_ws)
    res_missing = pool.publish_event(ev)
    assert res_missing == {"wss://relay.damus.io": False}, f"P0.5 violation: fake True on missing websocket-client: {res_missing}"
    assert pool.stats["wss://relay.damus.io"].failed_count >= 1
    monkeypatch.setattr(builtins, "__import__", real_import)

    # 2) NIP-01 OK responses: rejected / mismatched id / accepted
    def _run_with_reply(reply_json: str):
        class _FakeWS:
            def send(self, _m): pass
            def recv(self): return reply_json
            def close(self): pass

        fake_ws = types.SimpleNamespace(create_connection=lambda url, **kw: _FakeWS())
        monkeypatch.setitem(sys.modules, "websocket", fake_ws)
        return pool.publish_event(ev)

    assert _run_with_reply(json.dumps(["OK", ev["id"], False, "rate-limited"])) == {"wss://relay.damus.io": False}
    assert _run_with_reply(json.dumps(["OK", "ff" * 32, True, ""])) == {"wss://relay.damus.io": False}
    assert _run_with_reply(json.dumps(["OK", ev["id"], True, ""])) == {"wss://relay.damus.io": True}


def test_p0_5_nostr_bech32_npub_encoding():
    from embit import bech32
    pub_bytes = bytes.fromhex("11" * 32)
    data5 = bech32.convertbits(pub_bytes, 8, 5, True)
    npub = bech32.bech32_encode(bech32.Encoding.BECH32, "npub", data5)
    assert isinstance(npub, str) and npub.startswith("npub1")


# =============================================================================
# P0.6: timechain_config.py — Per-profile OS Keyring isolation
# =============================================================================

def test_p0_6_per_profile_keyring_isolation_and_wipe(tmp_path, monkeypatch):
    import timechain_config

    store = {}

    class _MockKeyring:
        def set_password(self, service, key, val):
            store[(service, key)] = val

        def get_password(self, service, key):
            return store.get((service, key))

        def delete_password(self, service, key):
            store.pop((service, key), None)

    monkeypatch.setattr(timechain_config, "keyring", _MockKeyring(), raising=False)
    monkeypatch.setitem(timechain_config._OPTIONAL_DEPENDENCIES, "keyring", True)

    appdata1 = tmp_path / "appdata1"
    appdata1.mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(appdata1))
    monkeypatch.setenv("HOME", str(appdata1))
    monkeypatch.setenv("USERPROFILE", str(appdata1))

    cm = timechain_config.ConfigManager()
    cfg_path = cm.config_path

    alice_priv = "aa" * 32
    bob_priv = "bb" * 32
    cm.set("glyph_profiles", [
        {"name": "Alice", "glyph_type": "text", "glyph_seed": "a", "glyph_private_key": alice_priv, "glyph_public_key": "11" * 32},
        {"name": "Bob", "glyph_type": "text", "glyph_seed": "b", "glyph_private_key": bob_priv, "glyph_public_key": "22" * 32},
    ])
    cm.save()

    on_disk = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    p_refs = [p["glyph_private_key"] for p in on_disk["glyph_profiles"]]
    assert p_refs[0].startswith("keyring:glyph_private_key:")
    assert p_refs[1].startswith("keyring:glyph_private_key:")
    assert p_refs[0] != p_refs[1], "P0.6 violation: distinct profiles shared the same OS Keyring key!"

    # Reload from disk — both profiles recover their OWN distinct private keys
    cm2 = timechain_config.ConfigManager()
    reloaded = {p["name"]: p["glyph_private_key"] for p in cm2.get("glyph_profiles", [])}
    assert reloaded["Alice"] == alice_priv
    assert reloaded["Bob"] == bob_priv

    # Legacy backward compatibility: keyring:glyph_private_key still decrypts & migrates on save
    appdata2 = tmp_path / "appdata2"
    legacy_dir = appdata2 / ".TimechainWidget"
    legacy_dir.mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(appdata2))
    monkeypatch.setenv("HOME", str(appdata2))
    monkeypatch.setenv("USERPROFILE", str(appdata2))

    legacy_priv = "cc" * 32
    store[("TimechainWidget", "glyph_private_key")] = legacy_priv
    legacy_path = legacy_dir / timechain_config.CONFIG_FILENAME
    legacy_path.write_text(
        json.dumps({
            "glyph_profiles": [
                {"name": "LegacyUser", "glyph_type": "text", "glyph_seed": "x", "glyph_private_key": "keyring:glyph_private_key", "glyph_public_key": "33" * 32}
            ]
        }),
        encoding="utf-8",
    )
    cm_legacy = timechain_config.ConfigManager()
    assert cm_legacy.get("glyph_profiles")[0]["glyph_private_key"] == legacy_priv
    migrated_disk = json.loads(legacy_path.read_text(encoding="utf-8"))
    assert migrated_disk["glyph_profiles"][0]["glyph_private_key"].startswith("keyring:glyph_private_key:")

    # _delete_keyring_secrets wipes all per-profile keyring entries
    cm2._delete_keyring_secrets()
    alice_k = p_refs[0][len("keyring:"):]
    bob_k = p_refs[1][len("keyring:"):]
    assert ("TimechainWidget", alice_k) not in store
    assert ("TimechainWidget", bob_k) not in store
    assert ("TimechainWidget", "glyph_private_key") not in store


# =============================================================================
# P0.7: notary_first_mode & hot_wallet_opt_in runtime enforcement
# =============================================================================

def test_p0_7_wallet_dialog_notary_first_and_hot_wallet_opt_in():
    _ensure_qapp()
    from PyQt5.QtCore import Qt
    from dual_chain_wallet import DualChainIntent
    from dual_chain_wallet_dialog import VeritasDualChainWalletDialog

    # 1) Default fail-closed config: notary_first_mode=True, hot_wallet_opt_in=False
    cfg_default = {"notary_first_mode": True, "hot_wallet_opt_in": False, "dual_wallet_allow_soft_sign": True}
    dlg = VeritasDualChainWalletDialog(parent=None, config=cfg_default)
    try:
        assert dlg._intent == DualChainIntent.NOTARY, "P0.7: notary_first_mode=True must default to NOTARY"
        assert dlg._soft_sign is False, "P0.7: hot_wallet_opt_in=False must force _soft_sign=False"
        assert dlg.chk_soft.isEnabled() is False, "P0.7: chk_soft must be disabled when hot_wallet_opt_in=False"
        assert dlg.chk_soft.isChecked() is False

        # Programmatic toggle attempt MUST remain blocked
        dlg._on_soft_toggled(Qt.Checked)
        assert dlg._soft_sign is False
        assert dlg.chk_soft.isChecked() is False
    finally:
        dlg.close()

    # 2) Explicit opt-in: notary_first_mode=False, hot_wallet_opt_in=True
    cfg_optin = {"notary_first_mode": False, "hot_wallet_opt_in": True}
    dlg2 = VeritasDualChainWalletDialog(parent=None, config=cfg_optin)
    try:
        assert dlg2._intent == DualChainIntent.MONEY
        assert dlg2.chk_soft.isEnabled() is True
    finally:
        dlg2.close()


def test_p0_7_sign_and_broadcast_hot_wallet_gate(monkeypatch):
    import sign_and_broadcast as sab
    import timechain_config

    monkeypatch.setattr(timechain_config.ConfigManager, "last_instance", classmethod(lambda cls: None))
    seed = bytes(range(64))

    # Fail-closed by default
    with pytest.raises(sab.HotWalletOptInError):
        sab.derive_taproot_key(seed)

    with pytest.raises(sab.HotWalletOptInError):
        sab.derive_taproot_key(seed, config={"hot_wallet_opt_in": False})

    # Explicit parameter opt-in succeeds
    k1 = sab.derive_taproot_key(seed, allow_hot_wallet=True)
    assert len(k1.secret) == 32

    # Explicit config opt-in succeeds
    k2 = sab.derive_taproot_key(seed, config={"hot_wallet_opt_in": True})
    assert k2.secret == k1.secret


# =============================================================================
# P0.8: dual_chain_wallet.py — FINAL confirm word bypass blocked + dust check
# =============================================================================

def test_p0_8_final_confirm_word_no_bypass_empty_addr_and_dust():
    from dual_chain_wallet import (
        DualChainIntent,
        IntentPreflightRequest,
        P2TR_DUST_LIMIT_SATS,
        preflight_final_version,
        run_preflight,
        validate_intent_preflight,
    )

    valid_bc1p, _, _, _ = _make_taproot_address_and_key()

    # 1) Empty confirm word in validate_intent_preflight MUST fail (no FINAL_CONFIRM_WORD_DEFAULT bypass!)
    req_empty = IntentPreflightRequest(
        intent=DualChainIntent.FINAL,
        address=valid_bc1p,
        op_return_payload="VERITAS:SEAL:123",
        balance_btc_sats=10_000,
        balance_xtb_sats=10_000,
        fee_btc_sats=500,
        fee_xtb_sats=500,
        final_confirm_word="",
        protect_confirm_word="",
    )
    rep_empty = validate_intent_preflight(req_empty)
    assert rep_empty.ok is False, "P0.8 violation: empty confirm word bypassed FINAL preflight!"

    # 2) Empty confirm word in run_preflight(FINAL) MUST fail
    rep_run_empty = run_preflight(
        DualChainIntent.FINAL,
        address=valid_bc1p,
        op_return_payload="VERITAS:SEAL:123",
        balance_btc_sats=10_000,
        balance_xtb_sats=10_000,
        fee_btc_sats=500,
        fee_xtb_sats=500,
        final_confirm_word="",
        protect_confirm_word="",
    )
    assert rep_run_empty.ok is False, "P0.8 violation: run_preflight(FINAL) bypassed empty confirm word!"

    # 3) Explicit "FINAL" or "OSTATNIA" succeeds
    req_ok = IntentPreflightRequest(
        intent=DualChainIntent.FINAL,
        address=valid_bc1p,
        op_return_payload="VERITAS:SEAL:123",
        balance_btc_sats=10_000,
        balance_xtb_sats=10_000,
        fee_btc_sats=500,
        fee_xtb_sats=500,
        final_confirm_word="FINAL",
    )
    assert validate_intent_preflight(req_ok).ok is True

    # 4) Empty address in preflight_final_version MUST fail
    rep_no_addr = preflight_final_version(
        address="",
        btc_address="",
        xtb_address="",
        op_return_payload="VERITAS:SEAL:123",
        balance_btc_sats=10_000,
        balance_xtb_sats=10_000,
        fee_btc_sats=500,
        fee_xtb_sats=500,
        confirm_word="FINAL",
    )
    assert rep_no_addr.ok is False, "P0.8 violation: empty address passed preflight_final_version!"

    # 5) P2TR dust threshold (< 330 sats rejected, >= 330 sats accepted)
    assert P2TR_DUST_LIMIT_SATS == 330
    rep_dust = run_preflight(
        DualChainIntent.MONEY,
        address=valid_bc1p,
        amount_sats=329,
        fee_sats=500,
        replay_ack=True,
    )
    assert rep_dust.ok is False, "P0.8 violation: sub-dust P2TR amount (329 sats) passed run_preflight!"

    rep_min_ok = run_preflight(
        DualChainIntent.MONEY,
        address=valid_bc1p,
        amount_sats=330,
        fee_sats=500,
        replay_ack=True,
        tip_a=900_000,
        tip_b=900_000,
    )
    assert rep_min_ok.ok is True


# =============================================================================
# P0.9: signature_utils.py — raw 32-byte fallback without Rust core
# =============================================================================

def test_p0_9_signature_utils_raw_bytes_without_rust(monkeypatch):
    import signature_utils

    monkeypatch.setattr(signature_utils, "_RUST_CORE_AVAILABLE", False)
    monkeypatch.setattr(signature_utils, "_vc", None)

    _, priv_bytes, xonly, pub_obj = _make_taproot_address_and_key()
    msg = b"veritas-notary-p0-9-no-rust"

    sig = signature_utils.sign_schnorr(priv_bytes, msg)
    assert isinstance(sig, bytes) and len(sig) == 64

    # Verify with 32-byte x-only pubkey, 33-byte SEC pubkey, and ec.PublicKey object
    assert signature_utils.verify_schnorr(xonly, msg, sig) is True
    assert signature_utils.verify_schnorr(pub_obj.sec(), msg, sig) is True
    assert signature_utils.verify_schnorr(pub_obj, msg, sig) is True
    assert signature_utils.verify_schnorr(xonly, b"tampered", sig) is False

    # Wrong key length -> fail closed with ValueError
    with pytest.raises(ValueError):
        signature_utils.sign_schnorr(b"\x01" * 16, msg)


# =============================================================================
# P0.10: hwi_engine.py — change-spoofing, missing UTXO, underfunded, OP_PUSHDATA1
# =============================================================================

def _build_test_psbt(
    *,
    input_values,
    outputs,
    change_derivation=None,
):
    from embit import psbt as embit_psbt, script as embit_script, transaction as embit_tx
    from embit.psbt import DerivationPath

    vins = [
        embit_tx.TransactionInput(bytes([i + 1]) * 32, i)
        for i in range(len(input_values))
    ]
    vouts = [
        embit_tx.TransactionOutput(val, embit_script.Script(sc_bytes))
        for val, sc_bytes in outputs
    ]
    tx = embit_tx.Transaction(version=2, vin=vins, vout=vouts, locktime=0)
    p = embit_psbt.PSBT(tx)

    _, _, xonly, pub_obj = _make_taproot_address_and_key()
    p2tr_sc = embit_script.Script(b"\x51\x20" + xonly)

    for i, val in enumerate(input_values):
        if val is not None:
            p.inputs[i].witness_utxo = embit_tx.TransactionOutput(val, p2tr_sc)

    if change_derivation is not None:
        out_idx, fp_bytes, path_list = change_derivation
        p.outputs[out_idx].bip32_derivations[pub_obj] = DerivationPath(fp_bytes, path_list)

    return base64.b64encode(p.serialize()).decode("ascii")


def test_p0_10_hwi_psbt_change_spoofing_utxo_underfunded_and_pushdata1():
    import hwi_engine
    from veritas_engine import build_op_return_script

    _, _, xonly, _ = _make_taproot_address_and_key()
    p2tr_bytes = b"\x51\x20" + xonly
    hardened = 0x80000000
    internal_path = [86 | hardened, 0 | hardened, 0 | hardened, 1, 0]

    # 1) Change-spoofing: /1/0 path with WRONG master fingerprint -> NOT change, treated as recipient!
    psbt_spoof = _build_test_psbt(
        input_values=[10_000],
        outputs=[(9_000, p2tr_bytes)],
        change_derivation=(0, bytes.fromhex("deadbeef"), internal_path),
    )
    res_spoof = hwi_engine.inspect_psbt_transaction(psbt_spoof, expected_master_fingerprint="11223344")
    assert res_spoof["parse_ok"] is True
    assert res_spoof["change_outputs"] == [], "P0.10 violation: spoofed fingerprint classified as change!"
    assert len(res_spoof["recipients"]) == 1
    assert len(res_spoof["unverified_change_outputs"]) == 1
    assert any("change-spoofing" in w for w in res_spoof["warnings"])

    # 2) No expected_master_fingerprint provided -> conservative (NOT change, flagged unverified)
    res_nofp = hwi_engine.inspect_psbt_transaction(psbt_spoof, expected_master_fingerprint=None)
    assert res_nofp["change_outputs"] == []
    assert len(res_nofp["recipients"]) == 1
    assert len(res_nofp["unverified_change_outputs"]) == 1

    # 3) Matching master_fingerprint -> verified change output
    res_legit = hwi_engine.inspect_psbt_transaction(psbt_spoof, expected_master_fingerprint="deadbeef")
    assert len(res_legit["change_outputs"]) == 1
    assert res_legit["recipients"] == []
    assert res_legit["unverified_change_outputs"] == []

    # 4) Missing UTXO on one of multiple inputs -> all_inputs_valued=False AND parse_ok=False
    psbt_missing_utxo = _build_test_psbt(
        input_values=[10_000, None],
        outputs=[(9_000, p2tr_bytes)],
    )
    res_missing = hwi_engine.inspect_psbt_transaction(psbt_missing_utxo)
    assert res_missing["all_inputs_valued"] is False
    assert res_missing["parse_ok"] is False

    # 5) Underfunded PSBT (in_sum < out_sum) -> underfunded=True, deficit_sat=3000, parse_ok=False
    psbt_under = _build_test_psbt(
        input_values=[5_000],
        outputs=[(8_000, p2tr_bytes)],
    )
    res_under = hwi_engine.inspect_psbt_transaction(psbt_under)
    assert res_under["underfunded"] is True
    assert res_under["deficit_sat"] == 3_000
    assert res_under["parse_ok"] is False

    # 6) OP_PUSHDATA1 (80-byte OP_RETURN payload: 0x6a 0x4c 0x50 <80 bytes>)
    payload_80 = b"V" * 80
    op_ret_script = build_op_return_script(payload_80)
    assert op_ret_script[:3] == b"\x6a\x4c\x50"
    psbt_pd1 = _build_test_psbt(
        input_values=[10_000],
        outputs=[(0, op_ret_script), (9_000, p2tr_bytes)],
    )
    res_pd1 = hwi_engine.inspect_psbt_transaction(psbt_pd1)
    assert res_pd1["parse_ok"] is True
    assert res_pd1["op_return_payload"] == payload_80.decode("ascii")
    assert res_pd1["op_return_payloads"][0]["payload_hex"] == payload_80.hex()


# =============================================================================
# P0.11: Packaging, dependencies, NOTICE, installer path, ABI regex, gate flags
# =============================================================================

def test_p0_11_packaging_manifest_spec_and_scripts():
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib  # type: ignore

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    proj = pyproject["project"]
    assert proj["version"] == "21.7.0"
    assert proj["license"] == {"text": "Apache-2.0"}

    deps = proj["dependencies"]
    assert any(d.lower().startswith("veritas-lite>=1.2.2") for d in deps), (
        "Single Source of Truth: veritas-lite>=1.2.2,<2.0.0 must be pinned in pyproject dependencies"
    )
    for req_pkg in ("pikepdf", "reportlab", "opentimestamps", "keyring"):
        assert any(d.lower().startswith(req_pkg) for d in deps), f"Missing {req_pkg} in pyproject dependencies"

    opt_deps = proj["optional-dependencies"]
    assert any(d.lower().startswith("veritas-lite>=1.2.2") for d in opt_deps.get("lite", []))
    assert any(d.lower().startswith("veritas-lite[pqc]>=1.2.2") for d in opt_deps.get("pqc", []))
    assert not any(d.lower().startswith("simpleaudio") for d in opt_deps.get("full", []))

    # requirements.txt: pinned veritas-lite active; no simpleaudio or tkinterdnd2
    req_lines = [
        ln.strip()
        for ln in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    assert any(ln.lower().startswith("veritas-lite>=1.2.2") for ln in req_lines), (
        "Single Source of Truth: veritas-lite>=1.2.2,<2.0.0 must be active in requirements.txt"
    )
    for banned in ("simpleaudio", "tkinterdnd2"):
        assert not any(ln.lower().startswith(banned) for ln in req_lines), (
            f"P0.11: {banned} must not be an active dependency in requirements.txt"
        )

    # requirements-core.txt includes veritas-lite and Notary Desk essentials
    core_text = (ROOT / "requirements-core.txt").read_text(encoding="utf-8").lower()
    for pkg in ("veritas-lite>=1.2.2", "pikepdf", "reportlab", "opentimestamps", "keyring"):
        assert pkg in core_text, f"P0.11: {pkg} missing from requirements-core.txt"

    # timechain.spec: NOTICE in datas + veritas_lite + required hiddenimports + single veritas_core binary logic
    spec_text = (ROOT / "timechain.spec").read_text(encoding="utf-8")
    assert '"NOTICE"' in spec_text and '"LICENSE"' in spec_text
    for mod in (
        "veritas_lite",
        "veritas_lite.pqc_core",
        "veritas_lite.stream",
        "veritas_lite._stream_merkle",
        "veritas_lite.extensions",
        "veritas_desktop.ai.veritas_ai_receipt",
        "veritas_desktop.ai.veritas_check",
        "veritas_desktop.ai.veritas_iteration_loop",
        "pikepdf",
        "reportlab",
        "opentimestamps",
        "keyring",
        "hwilib",
        "mss",
    ):
        assert f'"{mod}"' in spec_text, f"P0.11: {mod} missing from timechain.spec hiddenimports"
    assert "_selected_core" in spec_text

    # scripts/07_verify_build.bat checks scripts\06_installer.iss (not root installer.iss)
    bat_text = (ROOT / "scripts" / "07_verify_build.bat").read_text(encoding="utf-8")
    assert r'"scripts\06_installer.iss"' in bat_text
    assert not re.search(r"(?m)^\s+installer\.iss\s*$", bat_text)

    # Unified 21.7.0 version across build ps1 and installer iss
    iss_text = (ROOT / "scripts" / "06_installer.iss").read_text(encoding="utf-8")
    assert '#define MyAppVersion "21.7.0"' in iss_text
    ps1_text = (ROOT / "scripts" / "02_build_windows11.ps1").read_text(encoding="utf-8")
    assert '$BuildVer = "21.7.0"' in ps1_text

    # check_frozen_abi.py matches cp39 as well as cp312/cp313
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_frozen_abi
    assert check_frozen_abi._TAG.findall("veritas_core.cp39-win_amd64.pyd") == ["39"]
    assert check_frozen_abi._TAG.findall("veritas_core.cp313-win_amd64.pyd") == ["313"]

    # veritas_integrity_gate.py exposes --require-signature and --require-canonical-mass
    gate_text = (ROOT / "scripts" / "veritas_integrity_gate.py").read_text(encoding="utf-8")
    assert "--require-signature" in gate_text
    assert "--require-canonical-mass" in gate_text
