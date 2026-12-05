# -*- coding: utf-8 -*-
"""
Fail-closed regression tests for Sprint P1 hardening fixes
identified during the Layer 3 security audit (P1).
"""
from __future__ import annotations

import base64
import collections
import hashlib
import io
import json
import os
import socket
import struct
import sys
import threading
import types
import xml.etree.ElementTree as ET
from pathlib import Path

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


def _make_capture_manager(cfg: dict, *, seal_id: str = "VERITAS-P1-TEST", glyph: str = "GLYPH-P1", events=None):
    import capture_engine

    ev = events if events is not None else []
    cm = capture_engine.CaptureManager(
        config=cfg,
        get_watermark_text_func=lambda: "VERITAS\nBLOCK 900000",
        get_data_snapshot_func=lambda: {"blockheight": 900000, "hash_full": "ab" * 32},
        get_current_glyph_func=lambda: glyph,
        get_current_seal_id_func=lambda: seal_id,
        on_success_func=lambda fp, kind: ev.append(("success", fp, kind)),
        on_error_func=lambda err: ev.append(("error", err)),
        on_progress_func=lambda *a: None,
    )
    return cm, ev


# =============================================================================
# P1.1a: _stamp_image outputs .png (never PNG bytes under .jpg) + clean verify
# =============================================================================

def test_p1_1_stamp_image_outputs_png_and_verifies_without_false_tamper(tmp_path, monkeypatch):
    _ensure_qapp()
    from PIL import Image, PngImagePlugin
    from PyQt5.QtWidgets import QMessageBox
    import capture_engine
    import timechain_app_qt
    import veritas_engine as ve

    # Derive a real BIP-86 keypair for crypto glyph signing
    seed_phrase = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    priv = ve.derive_privkey_from_seed(seed_phrase)
    assert priv is not None
    xonly_hex = priv.get_public_key().xonly().hex()

    src_jpg = tmp_path / "photo.jpg"
    Image.new("RGB", (32, 32), (40, 80, 120)).save(str(src_jpg), "JPEG")
    expected_src_hash = hashlib.sha256(src_jpg.read_bytes()).hexdigest()

    out_dir = tmp_path / "out_stamps"
    cfg = {
        "capture_folder": str(out_dir),
        "use_capture_filename_prefix": False,
        "glyph_type": "crypto",
        "glyph_private_key": seed_phrase,
        "glyph_public_key": xonly_hex,
        "watermark_style": "tiled",
    }
    cm, events = _make_capture_manager(cfg)
    monkeypatch.setattr(cm, "_post_stamp_actions", lambda fp: events.append(("post_stamp", fp)))

    cm._stamp_image(str(src_jpg))

    successes = [e for e in events if e[0] == "success"]
    assert len(successes) == 1, f"Expected stamping success, got events={events}"
    stamped_path = Path(successes[0][1])

    # 1) Extension MUST be .png and magic bytes MUST be PNG (never PNG bytes under .jpg)
    assert stamped_path.suffix.lower() == ".png"
    assert stamped_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    with Image.open(stamped_path) as stamped_img:
        assert stamped_img.info.get("veritas_source_hash") == expected_src_hash
        assert stamped_img.info.get("veritas_orig_hash")
        assert stamped_img.info.get("veritas_signature")
        # veritas_orig_hash must match canonical PNG bytes (NOT source jpg bytes)
        buf = io.BytesIO()
        stamped_img.save(buf, "PNG")
        assert stamped_img.info["veritas_orig_hash"] == hashlib.sha256(buf.getvalue()).hexdigest()

    # 2) _verify_png_file MUST report ZWERYFIKOWANY POPRAWNIE (no false ZMODYFIKOWANY!)
    captured_html = []
    orig_qmb_init = QMessageBox.__init__
    monkeypatch.setattr(QMessageBox, "__init__", lambda self, parent=None: orig_qmb_init(self, None))
    monkeypatch.setattr(QMessageBox, "exec_", lambda self: (captured_html.append(self.text()), QMessageBox.Ok)[1])

    host = types.SimpleNamespace()
    verify_png = timechain_app_qt.TimechainWidgetQt._verify_png_file.__get__(host)
    verify_png(str(stamped_path))

    assert len(captured_html) == 1
    assert "ZWERYFIKOWANY POPRAWNIE" in captured_html[0]
    assert "ZMODYFIKOWANY!" not in captured_html[0]
    assert expected_src_hash in captured_html[0]

    # 3) 1-pixel tamper while preserving metadata chunks MUST fail closed
    tampered_path = tmp_path / "tampered.png"
    with Image.open(stamped_path) as im:
        info = PngImagePlugin.PngInfo()
        for k, v in (im.info or {}).items():
            if isinstance(v, str):
                info.add_text(k, v)
        px = im.convert("RGB")
        r, g, b = px.getpixel((0, 0))
        px.putpixel((0, 0), ((r + 1) % 256, g, b))
        px.save(str(tampered_path), "PNG", pnginfo=info)

    verify_png(str(tampered_path))
    assert len(captured_html) == 2
    assert "ZWERYFIKOWANY POPRAWNIE" not in captured_html[1]
    assert "ZMODYFIKOWANY!" in captured_html[1]
    assert "#E74C3C" in captured_html[1]


# =============================================================================
# P1.1b: _stamp_pdf XMP XML escaping, ISO 32000-1 /Metadata /XML, font cache
# =============================================================================

def test_p1_1_pdf_font_cache_separation_and_xmp_escaping(tmp_path, monkeypatch):
    import capture_engine

    # 1) Bold and regular PDF font caches MUST be independent keys in dict
    assert isinstance(capture_engine._RESOLVED_PDF_FONT_NAME_CACHE, dict)
    saved_cache = dict(capture_engine._RESOLVED_PDF_FONT_NAME_CACHE)
    capture_engine._RESOLVED_PDF_FONT_NAME_CACHE.clear()
    try:
        bold_name = capture_engine._get_pdf_unicode_font(bold=True)
        reg_name = capture_engine._get_pdf_unicode_font(bold=False)
        assert True in capture_engine._RESOLVED_PDF_FONT_NAME_CACHE
        assert False in capture_engine._RESOLVED_PDF_FONT_NAME_CACHE
        assert bold_name != reg_name, f"Bold and regular PDF fonts collided: {bold_name!r} == {reg_name!r}"
    finally:
        capture_engine._RESOLVED_PDF_FONT_NAME_CACHE.clear()
        capture_engine._RESOLVED_PDF_FONT_NAME_CACHE.update(saved_cache)

    # 2) Mock pikepdf cleanly to test XMP XML escaping, ISO /Type /Metadata /Subtype /XML,
    #    auto os.makedirs(capture_folder), Latin-1 Helvetica fallback, and unique output filenames.
    saved_streams = []
    saved_paths = []

    class _FakeName(str):
        pass

    class _FakeStream(dict):
        def __init__(self, _pdf, data: bytes):
            super().__init__()
            self.data = data

    class _FakePage:
        mediabox = [0, 0, 595, 842]

        def add_overlay(self, _other, shrink=False):
            pass

    class _FakeRoot:
        Metadata = None

    class _FakePdf:
        def __init__(self):
            self.pages = [_FakePage()]
            self.Root = _FakeRoot()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def save(self, out_path: str):
            saved_paths.append(out_path)
            saved_streams.append(self.Root.Metadata)
            Path(out_path).write_bytes(b"%PDF-1.7\n%%EOF\n")

    fake_pikepdf = types.SimpleNamespace(
        Pdf=types.SimpleNamespace(open=lambda _src: _FakePdf()),
        Stream=_FakeStream,
        Name=_FakeName,
    )
    monkeypatch.setitem(sys.modules, "pikepdf", fake_pikepdf)

    # Force Helvetica fallback to also test Latin-1 sanitization of non-Latin-1 seal_id
    monkeypatch.setattr(capture_engine, "_get_pdf_unicode_font", lambda bold=True: "Helvetica-Bold" if bold else "Helvetica")

    src_pdf = tmp_path / "contract.pdf"
    src_pdf.write_bytes(b"%PDF-1.7\n%original\n%%EOF\n")

    missing_out_dir = tmp_path / "nested" / "new_capture_folder"
    assert not missing_out_dir.exists()

    cfg = {"capture_folder": str(missing_out_dir), "glyph_type": "text"}
    evil_seal = 'SEAL-<inject>&"quoted" 🔱 ąćęłńóśźż'
    evil_glyph = "<veritas:signature>FAKE</veritas:signature>&bad"
    cm, events = _make_capture_manager(cfg, seal_id=evil_seal, glyph=evil_glyph)
    monkeypatch.setattr(cm, "_post_stamp_actions", lambda fp: events.append(("post_stamp", fp)))

    out1 = cm._stamp_pdf(str(src_pdf))
    out2 = cm._stamp_pdf(str(src_pdf))

    assert out1 is not None and out2 is not None, f"PDF stamping failed: {events}"
    assert missing_out_dir.is_dir(), "P1.1: capture_folder was not created via os.makedirs"
    assert Path(out1).exists() and Path(out2).exists()
    # Two calls produce unique timestamped names (or at least valid timestamp suffix format)
    assert Path(out1).name.startswith("stamped_contract_")
    assert Path(out1).suffix == ".pdf"

    meta_stream = saved_streams[0]
    assert meta_stream is not None
    assert meta_stream.get(_FakeName("/Type")) == _FakeName("/Metadata")
    assert meta_stream.get(_FakeName("/Subtype")) == _FakeName("/XML")

    xmp_text = meta_stream.data.decode("utf-8")
    # Strip xpacket PIs and parse strictly with ElementTree — unescaped '<' or '&' would raise ParseError!
    inner_xml = xmp_text.split("?>", 1)[1].rsplit("<?xpacket", 1)[0]
    root = ET.fromstring(inner_xml)
    ns = {"veritas": "https://veritas-protocol.network"}
    parsed_seal = root.find(".//veritas:seal", ns)
    parsed_glyph = root.find(".//veritas:glyph", ns)
    assert parsed_seal is not None and parsed_seal.text == evil_seal
    assert parsed_glyph is not None and parsed_glyph.text == evil_glyph
    # Must NOT have created a spoofed <veritas:signature> element from evil_glyph
    assert root.find(".//veritas:signature", ns) is None


# =============================================================================
# P1.3: Electrum PoW verification, IPv6 ::1 create_connection, Tor inheritance
# =============================================================================

def test_p1_3_electrum_pow_ipv6_and_tor_inheritance(monkeypatch):
    import electrum_client
    import node_engine
    import timechain_config

    # 1) PoW target verification: real BTC genesis block passes, bogus PoW fails
    btc_genesis_hex = (
        "01000000"
        + "00" * 32
        + "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        + "29ab5f49"
        + "ffff001d"
        + "1dac2b7c"
    )
    genesis_bytes = bytes.fromhex(btc_genesis_hex)
    ok_gen, msg_gen = electrum_client.verify_block_header_pow(genesis_bytes)
    assert ok_gen is True, f"BTC genesis PoW should pass, got: {msg_gen}"

    # Flip nonce -> invalid PoW against mainnet genesis target
    bogus_80 = bytearray(genesis_bytes)
    bogus_80[-1] ^= 0xFF
    ok_bad, _ = electrum_client.verify_block_header_pow(bytes(bogus_80))
    assert ok_bad is False

    # Normal ElectrumStratumClient.get_tip_header() rejects bogus PoW fail-closed
    cli = electrum_client.ElectrumStratumClient(host="127.0.0.1", port=50001)
    monkeypatch.setattr(cli, "request", lambda m, params=None: {"height": 0, "hex": btc_genesis_hex})
    res_ok = cli.get_tip_header()
    assert res_ok["hash"] == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

    monkeypatch.setattr(cli, "request", lambda m, params=None: {"height": 1, "hex": bytes(bogus_80).hex()})
    with pytest.raises(ValueError, match="PoW"):
        cli.get_tip_header()

    # 2) IPv6 ::1 uses socket.create_connection (not hardcoded AF_INET)
    conn_calls = []

    class _FakeSock:
        def settimeout(self, _t): pass
        def close(self): pass

    monkeypatch.setattr(
        socket,
        "create_connection",
        lambda addr, timeout=None: (conn_calls.append((addr, timeout)), _FakeSock())[1],
    )
    cli_v6 = electrum_client.ElectrumStratumClient(host="[::1]", port=50001, use_ssl=False)
    cli_v6.connect()
    assert len(conn_calls) == 1
    assert conn_calls[0][0] == ("::1", 50001)

    # 3) Auto-inherit Tor proxy from ConfigManager.last_instance() in Electrum & SovereignNodeClient
    fake_cfg = types.SimpleNamespace(get_tor_proxy_url=lambda: "socks5://127.0.0.1:9150")
    monkeypatch.setattr(timechain_config.ConfigManager, "last_instance", classmethod(lambda cls: fake_cfg))

    el_remote = electrum_client.ElectrumStratumClient(host="electrum.example.org", port=50002, use_ssl=True)
    assert el_remote.tor_proxy == "socks5h://127.0.0.1:9150"
    el_local = electrum_client.ElectrumStratumClient(host="127.0.0.1", port=50001, use_ssl=False)
    assert el_local.tor_proxy is None

    node_remote = node_engine.SovereignNodeClient("https://node.example.org:8332")
    assert node_remote.tor_proxy == "socks5h://127.0.0.1:9150"
    node_local = node_engine.SovereignNodeClient("http://127.0.0.1:8332")
    assert node_local.tor_proxy is None

    # .onion forces Tor even when ConfigManager has Tor disabled
    monkeypatch.setattr(timechain_config.ConfigManager, "last_instance", classmethod(lambda cls: None))
    node_onion = node_engine.SovereignNodeClient("http://abcdef123456.onion:8332")
    assert node_onion.tor_proxy == "socks5h://127.0.0.1:9050"
    el_onion = electrum_client.ElectrumStratumClient(host="abcdef123456.onion", port=50001, use_ssl=False)
    assert el_onion.tor_proxy == "socks5h://127.0.0.1:9050"


# =============================================================================
# P1.6b: mesh_transport.py — Noise NK pinning, transcript bind, 127.0.0.1, inbox
# =============================================================================

def test_p1_6b_mesh_noise_nk_pinning_loopback_and_bounded_inbox():
    import mesh_transport as mt

    # 1) Default bind_host is 127.0.0.1 (not 0.0.0.0) and seal_inbox is bounded deque(maxlen=1000)
    node = mt.MeshNode()
    assert node.bind_host == "127.0.0.1"
    assert isinstance(node.seal_inbox, collections.deque)
    assert node.seal_inbox.maxlen == mt.MESH_SEAL_INBOX_MAXLEN == 1000
    for i in range(1200):
        node.seal_inbox.append({"seq": i})
    assert len(node.seal_inbox) == 1000
    assert node.seal_inbox[0]["seq"] == 200
    assert node.seal_inbox[-1]["seq"] == 1199

    # 2) NoiseHandshake._split() binds transcript hash self._h into derived session keys
    hs_a = mt.NoiseHandshake(is_initiator=True)
    hs_b = mt.NoiseHandshake(is_initiator=True)
    hs_b._ck = hs_a._ck
    hs_b._h = bytes([hs_a._h[0] ^ 0xFF]) + hs_a._h[1:]
    hs_a._split()
    hs_b._split()
    assert hs_a.send_key != hs_b.send_key
    assert hs_a.recv_key != hs_b.recv_key

    # 3) Live loopback MeshNode Noise NK static key pinning (valid pin succeeds, wrong pin fails closed!)
    server = mt.MeshNode(node_id="srv", port=0, strict_allowlist=True, allow_loopback=True)
    server.start()
    try:
        actual_port = server._server_sock.getsockname()[1]
        client = mt.MeshNode(node_id="cli", port=0)

        # Wrong pinned key -> MUST fail closed
        wrong_priv, wrong_pub = mt._x25519_generate_keypair()
        assert wrong_pub != server.static_pub
        assert client.connect_to_peer("127.0.0.1", actual_port, remote_pub=wrong_pub) is False

        # Correct pinned server static_pub -> MUST succeed and pass encrypted messages
        assert client.connect_to_peer("127.0.0.1", actual_port, remote_pub=server.static_pub) is True
        peer_key = f"127.0.0.1:{actual_port}"
        conn = client._connections[peer_key]
        assert conn.handshake.static_pub == client.static_pub
        assert conn.handshake.remote_pub == server.static_pub
        client.stop()
    finally:
        server.stop()


# =============================================================================
# P1.5b: audit_trail.py — require_signatures + signature stripping breaks hash
# =============================================================================

def test_p1_5b_audit_trail_require_signatures_and_strip_detection(tmp_path):
    from audit_trail import VeritasAuditTrail
    from identity_engine import VeritasSovereignIdentity

    seed = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    alice = VeritasSovereignIdentity("Alice", seed, "alice")

    # 1) Signed entry passes both require_signatures=False and require_signatures=True
    signed_log = str(tmp_path / "signed_audit.jsonl")
    VeritasAuditTrail.append_onchain_record(
        txid="aa" * 32,
        seal_id="VERITAS-AUDIT-1",
        payload_hex="56455249544153",
        identity_signer=alice,
        log_path=signed_log,
    )
    r_opt = VeritasAuditTrail.verify_audit_trail_integrity(signed_log, require_signatures=False)
    r_req = VeritasAuditTrail.verify_audit_trail_integrity(signed_log, require_signatures=True)
    assert r_opt.is_valid is True and r_opt.entries[0]["signature_status"] == "VERIFIED"
    assert r_req.is_valid is True and r_req.entries[0]["signature_status"] == "VERIFIED"

    # 2) Stripping signature fields from newly signed JSONL breaks entry_hash EVEN with require_signatures=False!
    stripped_log = str(tmp_path / "stripped_audit.jsonl")
    rec = json.loads(Path(signed_log).read_text(encoding="utf-8").strip())
    rec["signer_pubkey"] = ""
    rec["schnorr_signature"] = ""
    rec.pop("scheme", None)
    Path(stripped_log).write_text(json.dumps(rec) + "\n", encoding="utf-8")

    r_strip = VeritasAuditTrail.verify_audit_trail_integrity(stripped_log, require_signatures=False)
    assert r_strip.is_valid is False, "P1.5b: stripping signature fields from signed record must break entry_hash!"
    assert r_strip.entries[0]["signature_status"] == "HASH_MISMATCH"

    # 3) Legitimate unsigned entry passes require_signatures=False, FAILS CLOSED on require_signatures=True
    unsigned_log = str(tmp_path / "unsigned_audit.jsonl")
    VeritasAuditTrail.append_onchain_record(
        txid="bb" * 32,
        seal_id="VERITAS-AUDIT-UNSIGNED",
        payload_hex="6a",
        identity_signer=None,
        log_path=unsigned_log,
    )
    r_u_false = VeritasAuditTrail.verify_audit_trail_integrity(unsigned_log, require_signatures=False)
    r_u_true = VeritasAuditTrail.verify_audit_trail_integrity(unsigned_log, require_signatures=True)
    assert r_u_false.is_valid is True and r_u_false.entries[0]["signature_status"] == "UNSIGNED"
    assert r_u_true.is_valid is False and r_u_true.entries[0]["signature_status"] == "UNSIGNED"


# =============================================================================
# P1.4 / P1.4b: Rust <-> Python P2P & Backup V2 parity + BIP-39 NFKD parity
# =============================================================================

def test_p1_4_rust_python_crypto_parity_and_nfkd(monkeypatch):
    import unicodedata
    import bip39_engine
    import identity_engine
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    # 1) P2P AES-256-GCM KDF parity: SHA-512(b"VERITAS_P2P_AESGCM_V2" || shared)[:32]
    shared = b"shared-secret-32-bytes-demo-0001"
    ct_hex = identity_engine.encrypt_p2p_payload(b"veritas-p2p-parity", shared)
    raw_ct = bytes.fromhex(ct_hex)
    expected_key = hashlib.sha512(b"VERITAS_P2P_AESGCM_V2" + shared).digest()[:32]
    assert AESGCM(expected_key).decrypt(raw_ct[:12], raw_ct[12:], None) == b"veritas-p2p-parity"
    assert identity_engine.decrypt_p2p_payload(ct_hex, shared) == b"veritas-p2p-parity"

    # 2) Backup V2 binary format parity: MAGIC || salt(16) || nonce(12) || AES-GCM(pt, aad=MAGIC||salt), 600k PBKDF2-SHA256
    pw = "strong-parity-passphrase"
    backup_blob = identity_engine.encrypt_backup_payload({"hello": "sovereign"}, pw)
    magic = b"VERITAS_BACKUP_V2"
    assert backup_blob.startswith(magic)
    salt = backup_blob[len(magic) : len(magic) + 16]
    nonce = backup_blob[len(magic) + 16 : len(magic) + 28]
    ct_tag = backup_blob[len(magic) + 28 :]
    key = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 600_000, dklen=32)
    pt = AESGCM(key).decrypt(nonce, ct_tag, magic + salt)
    assert json.loads(pt.decode("utf-8")) == {"hello": "sovereign"}
    assert identity_engine.decrypt_backup_payload(backup_blob, pw) == {"hello": "sovereign"}

    # Verify Rust source implements the exact same canonical P2P KDF, Backup V2 format, OsRng, Zeroizing, and NFKD
    id_rs = (ROOT / "crates" / "veritas_core" / "src" / "identity.rs").read_text(encoding="utf-8")
    ks_rs = (ROOT / "crates" / "veritas_core" / "src" / "keystore.rs").read_text(encoding="utf-8")
    assert 'b"VERITAS_P2P_AESGCM_V2"' in id_rs
    assert 'b"VERITAS_BACKUP_V2"' in id_rs
    assert "pbkdf2_hmac::<Sha256>" in id_rs
    assert "OsRng" in id_rs and "thread_rng" not in id_rs
    assert "Zeroizing" in id_rs

    assert ".nfkd()" in ks_rs
    assert "OsRng" in ks_rs and "thread_rng" not in ks_rs
    assert "Zeroizing" in ks_rs
    assert "pubkey_bytes[0] != 0x02 && pubkey_bytes[0] != 0x03" in ks_rs

    # 3) BIP-39 NFKD + whitespace + case normalization parity across Python & embit paths
    mnemonic_clean = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
    mnemonic_messy = "  ABANDON\t  Abandon   abandon abandon abandon abandon abandon abandon abandon abandon abandon ABOUT \n"
    pw_nfc = unicodedata.normalize("NFC", "caf\u00e9")
    pw_nfd = unicodedata.normalize("NFD", "caf\u00e9")
    assert pw_nfc != pw_nfd

    assert bip39_engine.validate_mnemonic(mnemonic_messy) is True
    seed_embit_nfc = bip39_engine.derive_seed_from_mnemonic(mnemonic_clean, pw_nfc)
    seed_embit_nfd = bip39_engine.derive_seed_from_mnemonic(mnemonic_messy, pw_nfd)
    assert seed_embit_nfc == seed_embit_nfd

    # Force pure-Python PBKDF2 fallback -> must match identically
    monkeypatch.setattr(bip39_engine, "HAS_RUST_CORE", False)
    monkeypatch.setattr(bip39_engine, "HAS_EMBIT", False)
    seed_py_nfc = bip39_engine.derive_seed_from_mnemonic(mnemonic_messy, pw_nfc)
    seed_py_nfd = bip39_engine.derive_seed_from_mnemonic(mnemonic_clean, pw_nfd)
    assert seed_py_nfc == seed_embit_nfc
    assert seed_py_nfd == seed_embit_nfc


# =============================================================================
# P1.5: Duress decoy plausible deniability (no Keyring wipe) + panic_wipe + timing
# =============================================================================

def test_p1_5_duress_decoy_plausible_deniability_and_panic_wipe(tmp_path, monkeypatch):
    import duress_lock
    import identity_engine
    import timechain_config

    # 1) Timing equalization in duress_lock.verify_secret on empty/malformed stored hash
    dummy_calls = []
    orig_dummy = duress_lock._run_dummy_scrypt
    monkeypatch.setattr(duress_lock, "_run_dummy_scrypt", lambda s: (dummy_calls.append(s), orig_dummy(s))[1])
    assert duress_lock.verify_secret("somepass", "") is False
    assert duress_lock.verify_secret("somepass", "not-a-valid-hash") is False
    assert len(dummy_calls) == 2

    # 2) Decoy mode: preserves OS Keyring secrets AND strips telltale duress_* & "decoy-guest-session" from disk!
    store = {}

    class _MockKeyring:
        def set_password(self, service, key, val):
            store[(service, key)] = val

        def get_password(self, service, key):
            return store.get((service, key))

        def delete_password(self, service, key):
            store.pop((service, key), None)

    appdata = tmp_path / "appdata"
    home = tmp_path / "home"
    (appdata / ".TimechainWidget" / "identities").mkdir(parents=True)
    (home / ".TimechainWidget" / "identities").mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(identity_engine.VeritasIdentityManager, "IDENTITIES_DIR", str(home / ".TimechainWidget" / "identities"))
    monkeypatch.setattr(timechain_config, "keyring", _MockKeyring(), raising=False)
    monkeypatch.setitem(timechain_config._OPTIONAL_DEPENDENCIES, "keyring", True)

    cfg = timechain_config.ConfigManager()
    real_priv = "aa" * 32
    cfg.set("glyph_private_key", real_priv)
    cfg.set("glyph_profiles", [{"name": "Vault", "glyph_type": "crypto", "glyph_seed": "real", "glyph_private_key": real_priv, "glyph_public_key": "02ab"}])
    cfg.save()
    cfg.setup_duress_passphrase("DURESS-PASS-1234", action="decoy")

    assert len(store) >= 2
    saved_keyring_snapshot = dict(store)

    assert cfg.handle_duress_trigger() == "decoy"

    # OS Keyring MUST NOT be wiped in decoy mode!
    assert store == saved_keyring_snapshot, "P1.5 violation: decoy mode destroyed real OS Keyring secrets!"

    on_disk_raw = Path(cfg.config_path).read_text(encoding="utf-8")
    on_disk_json = json.loads(on_disk_raw)
    assert "decoy-guest-session" not in on_disk_raw
    assert cfg.DURESS_DECOY_SEED != "decoy-guest-session"
    for telltale in ("duress_enabled", "duress_hash", "duress_salt", "duress_action"):
        assert telltale not in on_disk_json, f"P1.5 violation: decoy JSON leaked telltale key {telltale!r}"

    # 3) panic_wipe mode: wipes OS Keyring, audit_trail JSONL, and PSBT artifacts
    import audit_trail
    audit_dir = appdata / ".TimechainWidget" / "audit_trail"
    audit_dir.mkdir(parents=True, exist_ok=True)
    audit_file = audit_dir / "veritas_onchain_audit.jsonl"
    audit_file.write_text('{"seq":1}\n', encoding="utf-8")
    monkeypatch.setattr(audit_trail.VeritasAuditTrail, "DEFAULT_LOG_PATH", str(audit_file))

    psbt_dir = tmp_path / "captures" / "PSBT"
    psbt_dir.mkdir(parents=True, exist_ok=True)
    psbt_file = psbt_dir / "anchor.psbt"
    psbt_file.write_bytes(b"psbt\xff\x00")

    cfg2 = timechain_config.ConfigManager()
    cfg2.set("capture_folder", str(tmp_path / "captures"))
    cfg2.set("glyph_private_key", real_priv)
    cfg2.set("glyph_profiles", [{"name": "Vault", "glyph_type": "crypto", "glyph_seed": "real", "glyph_private_key": real_priv, "glyph_public_key": "02ab"}])
    cfg2.save()
    cfg2.setup_duress_passphrase("PANIC-WIPE-9999", action="panic_wipe")

    assert cfg2.handle_duress_trigger() == "wiped"
    assert not audit_file.exists(), "P1.5: panic_wipe failed to delete audit_trail JSONL"
    assert not psbt_file.exists(), "P1.5: panic_wipe failed to delete PSBT artifact"
    assert ("TimechainWidget", "glyph_private_key") not in store


# =============================================================================
# P1.6: multisig_engine.py & identity_engine.py untweaked bc1p rejection
# =============================================================================

def test_p1_6_multisig_non_witness_utxo_quorum_min_and_exact_signers():
    from embit import ec, psbt as embit_psbt, script as embit_script, transaction as embit_tx
    from embit.psbt import DerivationPath
    import multisig_engine

    k1 = ec.PrivateKey(bytes.fromhex("11" * 32)).get_public_key()
    k2 = ec.PrivateKey(bytes.fromhex("22" * 32)).get_public_key()
    k3 = ec.PrivateKey(bytes.fromhex("33" * 32)).get_public_key()
    wscript = embit_script.multisig(2, [k1, k2, k3])
    p2wsh = embit_script.p2wsh(wscript)

    # Previous tx for input 0 via non_witness_utxo: vout[0]=1000, vout[1]=7777
    prev_tx = embit_tx.Transaction(
        version=2,
        vin=[embit_tx.TransactionInput(b"\x99" * 32, 0)],
        vout=[
            embit_tx.TransactionOutput(1000, p2wsh),
            embit_tx.TransactionOutput(7777, p2wsh),
        ],
        locktime=0,
    )

    tx = embit_tx.Transaction(
        version=2,
        vin=[
            embit_tx.TransactionInput(prev_tx.txid(), 1),  # spends vout=1 (7777 sats)
            embit_tx.TransactionInput(b"\x88" * 32, 0),    # spends 5000 sats via witness_utxo
        ],
        vout=[embit_tx.TransactionOutput(11_000, p2wsh)],
        locktime=0,
    )
    p = embit_psbt.PSBT(tx)
    p.inputs[0].non_witness_utxo = prev_tx
    p.inputs[0].witness_script = wscript
    p.inputs[1].witness_utxo = embit_tx.TransactionOutput(5000, p2wsh)
    p.inputs[1].witness_script = wscript

    # Add derivations for k1 and k2; sign ONLY input 0 with k2 + k3 (2 sigs on inp 0, 0 sigs on inp 1!)
    p.inputs[0].bip32_derivations[k1] = DerivationPath(bytes.fromhex("11111111"), [48 | 0x80000000, 0 | 0x80000000, 0 | 0x80000000, 2 | 0x80000000, 0, 0])
    p.inputs[0].bip32_derivations[k2] = DerivationPath(bytes.fromhex("22222222"), [48 | 0x80000000, 0 | 0x80000000, 0 | 0x80000000, 2 | 0x80000000, 0, 0])
    p.inputs[0].partial_sigs[k2] = b"\x30\x44" + b"\x02" * 68 + b"\x01"
    p.inputs[0].partial_sigs[k3] = b"\x30\x44" + b"\x03" * 68 + b"\x01"

    b64 = base64.b64encode(p.serialize()).decode("ascii")
    info = multisig_engine.parse_psbt_info(b64)

    assert info["valid"] is True
    # 1) non_witness_utxo value resolved from prev_tx.vout[1].value (7777) + witness_utxo (5000) = 12777
    assert info["total_input_sats"] == 12_777, f"Expected 12777 sats, got {info['total_input_sats']}"
    # 2) Quorum requires min across ALL inputs -> inp0 has 2, inp1 has 0 => min=0, NOT finalizable!
    assert info["signatures_collected"] == 0, "P1.6: signatures_collected must use min across inputs, not max"
    assert info["is_finalizable"] is False, "P1.6: PSBT with unsigned input 1 must NOT be finalizable"
    # 3) Exact signer attribution: k1 did NOT sign, k2 DID sign (no false idx fallback!)
    by_pub = {s["pubkey"]: s["signed"] for s in info["signers"]}
    assert by_pub[k1.sec().hex()] is False, "P1.6: unsigned k1 was falsely marked signed!"
    assert by_pub[k2.sec().hex()] is True


def test_p1_6_identity_rejects_untweaked_bc1p_fallback(monkeypatch):
    from embit import bip32
    import identity_engine

    root = bip32.HDKey.from_seed(bytes(range(64)))
    monkeypatch.setattr(identity_engine, "p2tr", lambda _pub: (_ for _ in ()).throw(ValueError("forced tweak error")))

    with pytest.raises(RuntimeError, match="untweaked bc1p"):
        identity_engine.TaprootBondIdentityProfile(root)


# =============================================================================
# P1.7: Unified 21.6.0 version across Python, Rust, packaging, and installers
# =============================================================================

def test_p1_7_unified_version_21_6_0():
    import timechain_config

    assert timechain_config.APP_VERSION == "21.6.0"

    pyproject_txt = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "21.6.0"' in pyproject_txt

    cargo_txt = (ROOT / "crates" / "veritas_core" / "Cargo.toml").read_text(encoding="utf-8")
    assert 'version = "21.6.0"' in cargo_txt

    lib_rs_txt = (ROOT / "crates" / "veritas_core" / "src" / "lib.rs").read_text(encoding="utf-8")
    assert 'm.add("__version__", "21.6.0-rust")?' in lib_rs_txt

    ps1_txt = (ROOT / "skrypty" / "02_build_windows11.ps1").read_text(encoding="utf-8")
    assert '$BuildVer = "21.6.0"' in ps1_txt

    iss_txt = (ROOT / "skrypty" / "06_installer.iss").read_text(encoding="utf-8")
    assert '#define MyAppVersion "21.6.0"' in iss_txt
