# -*- coding: utf-8 -*-
"""Utwardzenia: Z3 nie blokuje Notary Desk, domyślny HKDF strumienia, rejestr SQLite."""
import hashlib
import json
import os
import sqlite3

import pytest


def _z3_invoking_case():
    from veritas_engine import AdaptiveSymbolicMassController, Path

    # U_path ≈ 0.53 ∈ [0.15, 0.55], średnia masa bazowa > 0.65 → woła Z3.
    paths = [
        Path("p1", 0.95, ["AxiomA", "AxiomB"]),
        Path("p2", 0.20, ["AxiomA", "AxiomC"]),
    ]
    base = {"AxiomA": 1.0, "AxiomB": 1.0, "AxiomC": 1.0}
    return AdaptiveSymbolicMassController(), paths, base


def _block_z3(monkeypatch, exc):
    import builtins
    import sys

    real_import = builtins.__import__

    def _blocked(name, globals=None, locals=None, fromlist=(), level=0):
        root = name.split(".", 1)[0]
        if root == "z3":
            raise exc
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _blocked)
    for key in list(sys.modules):
        if key == "z3" or key.startswith("z3."):
            monkeypatch.delitem(sys.modules, key, raising=False)
    monkeypatch.delitem(sys.modules, "veritas_engine", raising=False)


def test_z3_import_failure_is_simulation_and_engine_imports(monkeypatch):
    _block_z3(monkeypatch, ImportError("No module named 'z3'"))
    import veritas_engine
    from veritas_engine import shadow_mode_comparison_runner

    assert veritas_engine.shadow_mode_comparison_runner is shadow_mode_comparison_runner
    controller, paths, base = _z3_invoking_case()
    res = shadow_mode_comparison_runner("notary-claim", paths, base, controller)
    assert res["z3_details"] == "Z3 Solver not installed (simulation)"
    assert res["z3_calls_used"] == 1
    assert "u_final" in res


def test_z3_dll_oserror_is_simulation(monkeypatch):
    _block_z3(
        monkeypatch,
        OSError("DLL load failed while importing z3: The specified module could not be found."),
    )
    import veritas_engine  # noqa: F401
    from veritas_engine import shadow_mode_comparison_runner

    controller, paths, base = _z3_invoking_case()
    res = shadow_mode_comparison_runner("notary-claim", paths, base, controller)
    assert res["z3_details"].startswith("Z3 unavailable:")
    assert res["z3_details"].endswith("(simulation)")
    assert "DLL load failed" in res["z3_details"]
    assert res["z3_calls_used"] == 1


def test_hkdf_default_differs_from_concat_and_matches_existing_hkdf():
    from entropy_engine import hkdf_sha512
    from veritas_stream_engine import KDF_CONCAT, KDF_CONCAT_V1, KDF_HKDF, derive_stream_session_key

    key = bytes(range(32))
    sid = bytes(range(16))
    ctx = "vector-ctx"
    hk = derive_stream_session_key(key, sid, ctx)
    explicit = derive_stream_session_key(key, sid, ctx, KDF_HKDF)
    concat = derive_stream_session_key(key, sid, ctx, KDF_CONCAT)
    concat_v1 = derive_stream_session_key(key, sid, ctx, KDF_CONCAT_V1)
    assert hk == explicit
    assert len(hk) == 32
    assert hk != concat
    assert concat == concat_v1
    assert concat == hashlib.sha512(key + sid + ctx.encode("utf-8")).digest()[:32]
    assert hk == hkdf_sha512(
        key + sid,
        32,
        salt=b"veritas-stream-v1",
        info=b"veritas/stream/" + ctx.encode("utf-8"),
    )


def test_new_stream_roundtrip_uses_hkdf_scheme():
    from veritas_stream_engine import KDF_HKDF, VeritasStreamDecryptor, VeritasStreamEncryptor

    key = b"k" * 32
    enc = VeritasStreamEncryptor(key, "NewCtx")
    header = enc.write_header({"source": "pytest"})
    manifest = json.loads(header[header.rfind(b"{"):])
    assert manifest["kdf"] == KDF_HKDF == "hkdf-sha512-v1"
    dec = VeritasStreamDecryptor(key, "NewCtx")
    dec.parse_header(header)
    plain, _meta = dec.process_frame(enc.process_chunk(b"new-stream", is_final=True, live_blockheight=3))
    assert plain == b"new-stream"
    assert dec.session_key == enc.session_key
    legacy = hashlib.sha512(key + enc.stream_id + b"NewCtx").digest()[:32]
    assert enc.session_key != legacy


def test_sha512_concat_fixture_still_derives_the_old_way():
    from veritas_stream_engine import KDF_CONCAT, KDF_CONCAT_V1, VeritasStreamDecryptor, VeritasStreamEncryptor

    key = b"m" * 32
    ctx = "OldCtx"
    for scheme in (KDF_CONCAT, KDF_CONCAT_V1, "sha512-concat"):
        enc = VeritasStreamEncryptor(key, ctx)
        header = enc.write_header({"context": ctx, "kdf": scheme, "mark": "legacy"})
        manifest = json.loads(header[header.rfind(b"{"):])
        assert manifest["kdf"] == scheme
        expected = hashlib.sha512(key + enc.stream_id + ctx.encode("utf-8")).digest()[:32]
        assert enc.session_key == expected
        dec = VeritasStreamDecryptor(key, "other-context")
        dec.parse_header(header)
        assert dec.session_key == expected
        plain, _meta = dec.process_frame(enc.process_chunk(b"old-stream", is_final=True))
        assert plain == b"old-stream"


def test_commitment_registry_persists_without_os_replace(tmp_path, monkeypatch):
    from veritas_engine import CommitmentRegistry

    calls = {"n": 0}
    real_replace = os.replace

    def _counting_replace(src, dst, *args, **kwargs):
        calls["n"] += 1
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "replace", _counting_replace)

    reg = CommitmentRegistry(config_dir=str(tmp_path))
    sql_log = []
    reg._conn.set_trace_callback(sql_log.append)
    try:
        for i in range(200):
            res = reg.check_and_register(f"c{i:04d}", f"s{i:04d}", "plik.pdf")
            assert res["collision"] is False
    finally:
        reg.close()

    assert calls["n"] == 0
    begins = [s for s in sql_log if s.upper().startswith("BEGIN")]
    commits = [s for s in sql_log if s.upper().startswith("COMMIT")]
    assert len(begins) == 200
    assert len(commits) == 200
    assert not (tmp_path / ".commitment_history.json").exists()
    db_path = tmp_path / ".commitment_history.sqlite"
    assert db_path.is_file()

    check = sqlite3.connect(str(db_path))
    try:
        count = check.execute("SELECT COUNT(*) FROM commitments").fetchone()[0]
        mode = check.execute("PRAGMA journal_mode").fetchone()[0]
        assert count == 200
        assert str(mode).lower() == "wal"
    finally:
        check.close()

    reg2 = CommitmentRegistry(config_dir=str(tmp_path))
    try:
        first = reg2.check_and_register("c0000", "inne", "x.pdf")
        last = reg2.check_and_register("c0199", "inne", "x.pdf")
        fresh = reg2.check_and_register("c0200", "s0200", "x.pdf")
    finally:
        reg2.close()
    assert first["collision"] is True
    assert first["previous_entry"]["seal_id"] == "s0000"
    assert last["collision"] is True
    assert last["previous_entry"]["seal_id"] == "s0199"
    assert fresh["collision"] is False


def test_commitment_json_migrates_once_and_is_not_rewritten(tmp_path, monkeypatch):
    from veritas_engine import CommitmentRegistry

    calls = {"n": 0}
    real_replace = os.replace

    def _counting_replace(src, dst, *args, **kwargs):
        calls["n"] += 1
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "replace", _counting_replace)

    payload = [
        {"commitment": "legacy-hex", "seal_id": "old-seal", "file": "a.pdf", "timestamp": 1.5},
        {"commitment": "second", "seal_id": "old-2", "file": "b.pdf", "timestamp": 2.0},
    ]
    json_path = tmp_path / ".commitment_history.json"
    json_path.write_text(json.dumps(payload), encoding="utf-8")
    before = json_path.read_bytes()

    reg = CommitmentRegistry(config_dir=str(tmp_path))
    try:
        hit = reg.check_and_register("legacy-hex", "new-seal", "c.pdf")
        added = reg.check_and_register("brand-new", "n1", "d.pdf")
    finally:
        reg.close()

    assert hit["collision"] is True
    assert hit["previous_entry"]["seal_id"] == "old-seal"
    assert hit["previous_entry"]["file"] == "a.pdf"
    assert added["collision"] is False
    assert json_path.read_bytes() == before
    assert calls["n"] == 0
    assert (tmp_path / ".commitment_history.sqlite").is_file()

    # sqlite już jest: późniejszy JSON nie jest czytany ponownie.
    json_path.write_text(
        json.dumps([{"commitment": "only-in-later-json", "seal_id": "nope", "file": "", "timestamp": 3}]),
        encoding="utf-8",
    )
    reg2 = CommitmentRegistry(config_dir=str(tmp_path))
    try:
        ignored = reg2.check_and_register("only-in-later-json", "x", "z")
        still = reg2.check_and_register("second", "x", "z")
    finally:
        reg2.close()
    assert ignored["collision"] is False
    assert still["collision"] is True
    assert still["previous_entry"]["seal_id"] == "old-2"
