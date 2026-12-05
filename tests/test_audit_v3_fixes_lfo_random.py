# -*- coding: utf-8 -*-
"""
Audyt V3 — testy napraw R1–R3/V1–V5 oraz nowych funkcji (LFO1/LFO2, 🎲 LOSUJ).
Uruchamiane w ramach pełnego pakietu; izolację środowiska zapewnia conftest.py.
"""
import math
import os

import pytest

from shader_visualizer import compute_lfo, random_knob_real
from signature_utils import (
    SCHNORR_SIGNATURE_LENGTH,
    assert_schnorr_signature,
    sign_schnorr,
    verify_schnorr,
)
import derivation_paths as dp


# ── R1: Panic Wipe usuwa .keyfile (izolacja przez conftest APPDATA/HOME) ─────
def test_v3_r1_panic_wipe_removes_keyfile(tmp_path):
    from identity_engine import VeritasIdentityManager

    app_dir = os.path.join(str(tmp_path), "home", ".TimechainWidget")
    os.makedirs(app_dir, exist_ok=True)
    key_file = os.path.join(app_dir, ".keyfile")
    with open(key_file, "wb") as f:
        f.write(b"X" * 44)

    res = VeritasIdentityManager.execute_panic_wipe(wipe_identities=False, wipe_keyfile=True)
    assert res["keyfile_wiped"] is True
    assert not os.path.exists(key_file)


# ── LFO: czysty oscylator — kształty, częstotliwość, głębokość ───────────────
def test_v3_compute_lfo_sin_period_and_bounds():
    rate = 2.0  # Hz
    # Okres = 1/rate s → ekstrema co 1/(4*rate)
    peak = compute_lfo("sin", 0.25 / rate, rate, 1.0)
    trough = compute_lfo("sin", 0.75 / rate, rate, 1.0)
    zero = compute_lfo("sin", 0.0, rate, 1.0)
    assert peak == pytest.approx(1.0, abs=1e-9)
    assert trough == pytest.approx(-1.0, abs=1e-9)
    assert zero == pytest.approx(0.0, abs=1e-9)


def test_v3_compute_lfo_saw_triangle_square():
    assert compute_lfo("saw", 0.0, 1.0) == pytest.approx(-1.0)
    assert compute_lfo("saw", 0.9999, 1.0) == pytest.approx(1.0, abs=1e-3)
    assert compute_lfo("square", 0.1, 1.0) == 1.0
    assert compute_lfo("square", 0.6, 1.0) == -1.0
    # Trójkąt (impl: +1 @ faza 0, -1 @ faza 0.5): przejście przez 0 @ faza 0.25
    assert compute_lfo("tri", 0.0 / 2.0, 2.0) == pytest.approx(1.0)
    assert compute_lfo("tri", 0.5 / 2.0, 2.0) == pytest.approx(-1.0)
    assert compute_lfo("tri", 0.25 / 1.0, 1.0) == pytest.approx(0.0)


def test_v3_compute_lfo_depth_scales_and_unknown_shape_zero():
    assert compute_lfo("sin", 0.25, 1.0, depth=0.5) == pytest.approx(0.5)
    assert compute_lfo("nieznany", 123.4, 5.0, 1.0) == 0.0
    # Depth clamp do [0, 2]
    v = compute_lfo("saw", 0.75, 1.0, depth=99.0)
    assert v <= 2.0


# ── 🎲 LOSUJ: czyste losowanie knob-a w granicach definicji ──────────────────
class _SeededRng:
    def __init__(self, value):
        self.value = value

    def randint(self, a, b):
        return min(max(self.value, a), b)


def test_v3_random_knob_real_respects_range_scale_decimals():
    kd = {"min": 10, "max": 200, "scale": 10.0, "decimals": 1}
    lo = random_knob_real(kd, _SeededRng(10))
    hi = random_knob_real(kd, _SeededRng(200))
    mid = random_knob_real(kd, _SeededRng(155))
    assert lo == 1.0 and hi == 20.0
    assert mid == pytest.approx(15.5)


def test_v3_rack_config_contains_lfo_rack():
    import shader_visualizer as sv

    racks = {r["id"]: r for r in sv.VeritasShaderLabDialog.RACK_CONFIG}
    assert "lfo" in racks
    keys = [k["key"] for k in racks["lfo"]["knobs"]]
    assert set(keys) == {"lfo1_rate", "lfo1_depth", "lfo2_rate", "lfo2_depth"}


# ── SYNC-1: zegar GL tick — clamp dt i reset po ukryciu ─────────────────────

def test_v3_sync_tick_dt_clamp(monkeypatch):
    import types
    import time as time_mod
    from shader_visualizer import ShaderOpenGLWidget

    # Bind produkcyjnej funkcji tick() do lekkiego stuba (zero Qt/OpenGL).
    w = types.SimpleNamespace(
        time=0.0,
        _last_tick=None,
        isVisible=lambda: True,
        update=lambda: None,
    )
    bound_tick = ShaderOpenGLWidget.tick.__get__(w)

    calls = {"t": 100.0}

    monkeypatch.setattr(time_mod, "perf_counter", lambda: calls["t"])

    bound_tick()
    assert w.time == pytest.approx(0.016)          # pierwszy tick → domyślny dt

    w._last_tick = 100.0
    calls["t"] += 10.0                             # zamrożenie / skok 10 s
    bound_tick()
    assert w.time == pytest.approx(0.016 + 0.05)   # clamp 50 ms (SYNC-1)

    w.isVisible = lambda: False
    bound_tick()                                   # hidden → tylko reset kotwicy
    assert w._last_tick is None


# ── BIP-340 kontrakt (dymek nad nowymi modułami R3) ─────────────────────────
def test_v3_signature_utils_rejects_der_lengths():
    import secrets
    for bad_len in (63, 65, 70, 71, 72, 128):
        with pytest.raises(ValueError):
            assert_schnorr_signature(secrets.token_bytes(bad_len))
    assert assert_schnorr_signature(bytes(64)) == bytes(64)
    assert SCHNORR_SIGNATURE_LENGTH == 64


def test_v3_sign_verify_roundtrip_with_embit():
    embit_ec = pytest.importorskip("embit.ec")
    import secrets as _s
    import hashlib as _h
    priv = embit_ec.PrivateKey(_s.token_bytes(32))
    msg = b"veritas-v3-roundtrip"
    sig = sign_schnorr(priv, msg)
    assert len(sig) == SCHNORR_SIGNATURE_LENGTH
    pub = priv.get_public_key()
    assert verify_schnorr(pub, msg, sig) is True
    assert verify_schnorr(pub, msg + b"x", sig) is False


def test_v3_derivation_paths_canonical():
    assert dp.BIP86_RECEIVE_STR == "m/86'/0'/0'/0/0"
    assert dp.NOSTR_STR == "m/44'/1237'/0'/0/0"
    assert len(dp.BIP86_RECEIVE) == 5 and len(dp.NOSTR_PATH) == 5
    h = dp.HARDENED
    assert dp.BIP86_RECEIVE[0] == (86 | h)
