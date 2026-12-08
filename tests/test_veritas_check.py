# -*- coding: utf-8 -*-
"""CHECK-V1: python -m veritas_check <plik> wypisuje zgodne albo niezgodne."""
import json
import os
import subprocess
import sys
from pathlib import Path

from conftest import _HOST_APPDATA

ROOT = Path(__file__).resolve().parent.parent
VECTORS = ROOT / "test_vectors" / "check_v1"
GOLDEN = VECTORS / "golden.json"


def _run(args):
    env = os.environ.copy()
    # Pytest points APPDATA at an empty home. That hides the Windows user-site
    # where embit is installed, so this subprocess must keep the host APPDATA.
    host_appdata = os.environ.get("VERITAS_HOST_APPDATA") or _HOST_APPDATA
    if host_appdata:
        env["APPDATA"] = host_appdata
    src_dir = str(ROOT / "src")
    env["PYTHONPATH"] = src_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return subprocess.run(
        [sys.executable, "-m", "veritas_desktop.ai.veritas_check", *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        check=False,
    )


def test_golden_is_zgodne():
    proc = _run([str(GOLDEN)])
    assert proc.returncode == 0
    assert proc.stdout == b"zgodne\n"
    assert proc.stderr == b""


def test_flipped_hash_byte_is_niezgodne(tmp_path):
    doc = json.loads(GOLDEN.read_text(encoding="utf-8"))
    raw = bytearray(bytes.fromhex(doc["content_sha256"]))
    raw[3] ^= 0xFF
    doc["content_sha256"] = raw.hex()
    path = tmp_path / "flipped.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = _run([str(path)])
    assert proc.returncode == 1
    assert proc.stdout == b"niezgodne\n"
    assert proc.stderr == b"HASH_MISMATCH\n"


def test_legacy_without_two_component_mass():
    proc = _run([str(VECTORS / "legacy_no_mass.json")])
    assert proc.returncode == 1
    assert proc.stdout == b"niezgodne\n"
    assert proc.stderr == b"LEGACY_NONCANONICAL\n"


def test_scalar_truth_field():
    proc = _run([str(VECTORS / "scalar_truth.json")])
    assert proc.returncode == 1
    assert proc.stdout == b"niezgodne\n"
    assert proc.stderr == b"SCALAR_TRUTH\n"


def test_missing_args():
    proc = _run([])
    assert proc.returncode == 2
    assert proc.stdout == b""
    assert proc.stderr == b"USAGE\n"


def test_unknown_flag_returns_usage():
    proc = _run(["--unknown-flag", str(GOLDEN)])
    assert proc.returncode == 2
    assert proc.stdout == b""
    assert proc.stderr == b"USAGE\n"


def test_require_pqc_rejects_v1_golden_fail_closed():
    proc = _run(["--require-pqc", str(GOLDEN)])
    assert proc.returncode == 1
    assert proc.stdout == b"niezgodne\n"
    assert proc.stderr == b"PQC_REQUIRED_DOWNGRADE_REJECTED\n"


def test_require_pqc_accepts_hybrid_v2_bundle_when_backend_available(tmp_path):
    from veritas_lite.crypto_core import generate_signing_keypair
    from veritas_lite.pqc_core import get_pqc_backend
    from veritas_desktop.ai.veritas_ai_bundle import BUNDLE_SIG_SCHEME_V2, build_ai_bundle, write_ai_bundle
    from veritas_desktop.ai.veritas_ai_verify import verify_bundle_dict

    backend = get_pqc_backend()
    if backend is None:
        import pytest
        pytest.skip("Optional PQC backend not installed")

    kp = generate_signing_keypair()
    _pqc_pk, pqc_sk = backend.keygen()
    content_text = "Veritas Desktop v1.2.2 hybrid PQC bundle\n"
    bundle = build_ai_bundle(
        content_bytes=content_text.encode("utf-8"),
        ai_claim="Desktop hybrid BIP-340 + SLH-DSA-SHA2-128s check",
        sign_privkey=bytes.fromhex(kp["privkey_hex"]),
        sign_pqc_privkey=pqc_sk,
    )
    assert bundle["signatures"]["scheme"] == BUNDLE_SIG_SCHEME_V2

    errs, _notes = verify_bundle_dict(
        bundle,
        require_signature=True,
        require_envelope_signature=True,
        require_canonical_mass=True,
        require_pqc=True,
    )
    assert errs == []

    # CHECK-V1 self-contained profile carries inline content_utf8
    bundle["profile"] = "CHECK-V1"
    bundle["content_utf8"] = content_text
    bundle_path = tmp_path / "hybrid_v2.bundle.json"
    write_ai_bundle(bundle, str(bundle_path))
    proc = _run(["--require-pqc", str(bundle_path)])
    assert proc.returncode == 0
    assert proc.stdout == b"zgodne\n"
    assert proc.stderr == b""
