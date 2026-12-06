# -*- coding: utf-8 -*-
"""B0: fałszywy werdykt Electrum, UTXO, audytu, ramki i strumienia."""
import json
import os
import socket
import threading

import pytest


class _Lines:
    def __init__(self, lines):
        self.buf = ("\n".join(lines) + "\n").encode()

    def sendall(self, data):
        self.sent = data

    def recv(self, n):
        if not self.buf:
            return b""
        chunk, self.buf = self.buf[:n], self.buf[n:]
        return chunk

    def settimeout(self, t):
        self.timeout = t

    def close(self):
        pass


def test_electrum_skips_notification_and_foreign_id():
    from electrum_client import ElectrumStratumClient

    note = json.dumps({"jsonrpc": "2.0", "method": "blockchain.headers.subscribe", "params": [{"height": 1}]})
    foreign = json.dumps({"id": 99, "result": "cudze"})
    mine = json.dumps({"id": 1, "result": 0.00021})
    c = ElectrumStratumClient(timeout=2)
    c.sock = _Lines([note, foreign, mine])
    assert c.request("blockchain.estimatefee", [6]) == 0.00021


def test_electrum_line_limit_is_an_error():
    from electrum_client import ELECTRUM_MAX_LINES, ElectrumStratumClient

    notes = [
        json.dumps({"method": "blockchain.headers.subscribe", "params": [i]})
        for i in range(ELECTRUM_MAX_LINES + 3)
    ]
    c = ElectrumStratumClient(timeout=2)
    c.sock = _Lines(notes)
    with pytest.raises(ConnectionError, match="limit linii"):
        c.request("blockchain.estimatefee", [6])


def test_electrum_deadline_does_not_return_a_late_notification():
    from electrum_client import ElectrumStratumClient

    class Slow:
        def sendall(self, data):
            pass

        def recv(self, n):
            raise socket.timeout("brak linii")

        def settimeout(self, t):
            pass

        def close(self):
            pass

    c = ElectrumStratumClient(timeout=0.05)
    c.sock = Slow()
    with pytest.raises(ConnectionError):
        c.request("server.ping")


def test_electrum_confirmations_use_tip_not_height():
    from wallet_utxo import electrum_confirmations, format_confirmations, normalize_electrum_utxos

    raw = [{"tx_hash": "ab" * 32, "tx_pos": 0, "value": 1000, "height": 100}]
    coins = normalize_electrum_utxos(raw, tip_height=110)
    assert coins[0].confirmations == 11
    unknown = normalize_electrum_utxos(raw, tip_height=None)
    assert unknown[0].confirmations is None
    assert format_confirmations(None) == "nieznane"
    assert electrum_confirmations(0, 110) == 0
    assert electrum_confirmations(100, 50) is None


def test_audit_two_threads_keep_one_chain(tmp_path):
    from audit_trail import VeritasAuditTrail

    path = str(tmp_path / "audit.jsonl")
    errors = []

    def worker(i):
        try:
            VeritasAuditTrail.append_onchain_record(
                "aa" * 32, f"seal-{i}", log_path=path, identity_signer=None,
            )
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    result = VeritasAuditTrail.verify_audit_trail_integrity(path)
    assert result.is_valid, result.message
    assert result.verified_count == 6
    seqs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            seqs.append(json.loads(line)["sequence"])
    assert seqs == list(range(1, 7))


def test_bad_wire_checksum_returns_no_dict():
    from wire_format import MSG_PING, decode_message, encode_message

    raw = bytearray(encode_message(MSG_PING, {"ts": 1.0}))
    raw[-1] ^= 0xFF
    assert decode_message(bytes(raw)) is None


def test_stream_new_header_is_json_and_legacy_still_parses():
    import struct
    from veritas_stream_engine import (
        KDF_CONCAT,
        KDF_HKDF,
        VSAF_MAGIC,
        VeritasStreamDecryptor,
        VeritasStreamEncryptor,
        derive_stream_session_key,
    )

    key = b"k" * 32
    enc = VeritasStreamEncryptor(key, "Ctx")
    header = enc.write_header({"source": "pytest", "n": 2})
    start = header.rfind(b"{")
    assert json.loads(header[start:])["kdf"] == KDF_HKDF
    dec = VeritasStreamDecryptor(key, "Ctx")
    _off, manifest = dec.parse_header(header)
    assert manifest["source"] == "pytest"
    assert manifest["kdf"] == KDF_HKDF
    frame = enc.process_chunk(b"abc", is_final=True, live_blockheight=1)
    plain, _meta = dec.process_frame(frame)
    assert plain == b"abc"

    legacy_body = str({"context": "LegacyCtx", "n": 1}).encode()
    blob = VSAF_MAGIC + os.urandom(16) + os.urandom(8) + struct.pack(">H", len(legacy_body)) + legacy_body
    legacy = VeritasStreamDecryptor(key, "other")
    _off, old = legacy.parse_header(blob)
    assert old["context"] == "LegacyCtx"
    assert old["n"] == 1
    legacy_sid = blob[len(VSAF_MAGIC):len(VSAF_MAGIC) + 16]
    assert legacy.session_key == derive_stream_session_key(key, legacy_sid, "LegacyCtx", KDF_CONCAT)
    assert legacy.session_key != derive_stream_session_key(key, legacy_sid, "LegacyCtx", KDF_HKDF)

    sid = b"\x01" * 16
    assert derive_stream_session_key(key, sid, "Ctx", KDF_CONCAT) != derive_stream_session_key(
        key, sid, "Ctx", KDF_HKDF
    )


def test_resolve_paynym_defaults_to_payment_not_shared_scalar():
    from bip47_taproot_payment import (
        derive_paynym_taproot_address,
        legacy_shared_address,
        resolve_destination_to_bc1p,
    )
    from identity_engine import VeritasSovereignIdentity

    mnemonic = (
        "abandon abandon abandon abandon abandon abandon "
        "abandon abandon abandon abandon abandon about"
    )
    alice = VeritasSovereignIdentity("Alice", mnemonic, "alice-b0")
    bob = VeritasSovereignIdentity("Bob", mnemonic, "bob-b0")
    res = resolve_destination_to_bc1p(
        bob.bip47.payment_code,
        our_bip47_priv_secret=alice.bip47.privkey.secret,
    )
    assert res["ok"] is True
    assert res["scheme"] == "payment"
    assert "legacy-shared" not in (res.get("note") or "")
    shared = legacy_shared_address(alice.bip47.privkey.secret, bob.bip47.payment_code)
    assert res["address"] != shared
    assert derive_paynym_taproot_address(
        alice.bip47.privkey.secret, bob.bip47.payment_code
    ) == shared


def test_cold_path_bundle_verify_manifest_gate(tmp_path):
    import subprocess
    import sys
    from veritas_ai_bundle import build_ai_bundle, write_ai_bundle
    from veritas_manifest import build_manifest

    content = tmp_path / "note.txt"
    content.write_text("veritas cold path\n", encoding="utf-8")
    bundle = build_ai_bundle(
        content_path=str(content),
        seal={"seal_id": "local-smoke", "height_a": 0, "height_b": 0, "hash_a": "", "hash_b": ""},
        ai_claim="integrity only",
    )
    bundle_path = tmp_path / "bundle.json"
    write_ai_bundle(bundle, str(bundle_path))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    verify_py = os.path.join(root, "src", "veritas_desktop", "ai", "veritas_ai_verify.py")
    verify = subprocess.run(
        [sys.executable, verify_py, str(bundle_path), "--content", str(content)],
        cwd=root, env=env, capture_output=True, text=True,
    )
    assert verify.returncode == 0, verify.stdout + verify.stderr
    assert "OK" in verify.stdout
    gate = subprocess.run(
        [sys.executable, os.path.join(root, "scripts", "veritas_integrity_gate.py"),
         "--bundle", str(bundle_path), "--content", str(content)],
        cwd=root, env=env, capture_output=True, text=True,
    )
    assert gate.returncode == 0, gate.stdout + gate.stderr
    bad = subprocess.run(
        [sys.executable, verify_py, str(bundle_path),
         "--content", os.path.join(root, "README.md")],
        cwd=root, env=env, capture_output=True, text=True,
    )
    assert bad.returncode != 0

    folder = tmp_path / "tree"
    folder.mkdir()
    (folder / "a.txt").write_text("a", encoding="utf-8")
    m1 = build_manifest(str(folder))
    m2 = build_manifest(str(folder))
    assert m1 == m2
