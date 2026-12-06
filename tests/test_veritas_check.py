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
