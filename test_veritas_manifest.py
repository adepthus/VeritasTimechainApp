# -*- coding: utf-8 -*-
"""Stabilność veritas_manifest_v1: dwa przebiegi, pominięcia, FAIL przy zmianie."""
from __future__ import annotations

import os

from veritas_manifest import (
    SCHEMA,
    build_manifest,
    compare_manifests,
    main,
    manifest_bytes,
    write_manifest,
)


def _touch(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def _tree(tmp: str) -> None:
    _touch(os.path.join(tmp, "b", "a.txt"), b"alpha")
    _touch(os.path.join(tmp, "a.txt"), b"root-file")
    _touch(os.path.join(tmp, ".git", "config"), b"nope")
    _touch(os.path.join(tmp, ".venv", "lib", "x.py"), b"venv")
    _touch(os.path.join(tmp, "__pycache__", "m.pyc"), b"pyc")
    _touch(os.path.join(tmp, "keep.pyc"), b"loose-pyc")
    _touch(os.path.join(tmp, "node_modules", "pkg", "index.js"), b"nm")
    _touch(os.path.join(tmp, "dist", "out.bin"), b"dist")
    _touch(os.path.join(tmp, "notes.md"), b"notatka")


def test_two_runs_identical_and_skips(tmp_path):
    root = str(tmp_path / "korpus")
    os.makedirs(root)
    _tree(root)
    out = str(tmp_path / "manifest.json")

    assert main([root, "-o", out, "--print-root"]) == 0
    first = open(out, "rb").read()
    assert main([root, "-o", out]) == 0
    second = open(out, "rb").read()
    assert first == second

    built = build_manifest(root)
    assert built["schema"] == SCHEMA
    paths = [row["path"] for row in built["files"]]
    assert paths == sorted(paths)
    # Since veritas-lite v1.1.0 (Red-Team Round 2 #9), legitimate `dist/` subdirs are hashed, not skipped.
    assert paths == ["a.txt", "b/a.txt", "dist/out.bin", "notes.md"]
    assert all("/" in p or "\\" not in p for p in paths)
    assert built["root_sha256"]
    assert manifest_bytes(built) == first


def test_output_inside_tree_excluded(tmp_path):
    root = tmp_path / "in"
    root.mkdir()
    _touch(str(root / "a.txt"), b"a")
    out = str(root / "manifest.json")
    assert main([str(root), "-o", out]) == 0
    built = build_manifest(str(root), exclude_abs=out)
    again = open(out, "rb").read()
    assert main([str(root), "-o", out]) == 0
    assert open(out, "rb").read() == again
    assert "manifest.json" not in [r["path"] for r in built["files"]]


def test_check_ok_then_fail(tmp_path):
    root = tmp_path / "korpus"
    root.mkdir()
    _touch(str(root / "a.txt"), b"v1")
    out = str(tmp_path / "manifest.json")
    write_manifest(build_manifest(str(root)), out)
    assert main([str(root), "--check", out]) == 0

    _touch(str(root / "a.txt"), b"v2")
    assert main([str(root), "--check", out]) == 1
    errs = compare_manifests(build_manifest(str(root)), {"schema": SCHEMA, "root_sha256": "0" * 64, "files": []})
    assert errs
