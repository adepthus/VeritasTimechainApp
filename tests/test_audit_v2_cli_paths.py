#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sign_and_broadcast / shader_cache / wire_format — kropki z derivation_paths."""
import os
import sys
import hmac

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_sign_and_broadcast_uses_derivation_paths():
    from sign_and_broadcast import DERIVATION_PATH, BIP86_ACCOUNT
    from derivation_paths import BIP86_RECEIVE_STR, BIP86_ACCOUNT as CANON, to_embit
    assert DERIVATION_PATH == to_embit(BIP86_RECEIVE_STR)
    assert BIP86_ACCOUNT == CANON


def test_shader_cache_respects_isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    from shader_cache import ShaderCompilationCache
    ShaderCompilationCache._instance = None
    path = ShaderCompilationCache.default_cache_file()
    assert str(tmp_path) in path
    assert path.endswith("shader_cache_v1.json")
    c = ShaderCompilationCache()
    assert c.cache_file == path


def test_wire_checksum_compare_digest():
    import inspect
    import wire_format as wf
    src = inspect.getsource(wf.decode_message)
    assert "compare_digest" in src
    if not wf.HAS_MSGPACK:
        return
    raw = wf.encode_message(wf.MSG_PING, {"n": 1})
    decoded = wf.decode_message(raw)
    assert decoded is not None
    ver, typ, payload, ok = decoded
    assert ok is True
    assert typ == wf.MSG_PING
    # tamper last checksum byte
    tampered = raw[:-1] + bytes([raw[-1] ^ 0xFF])
    d2 = wf.decode_message(tampered)
    assert d2 is None
