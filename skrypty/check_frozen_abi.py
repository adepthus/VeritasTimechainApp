# -*- coding: utf-8 -*-
"""Bramka ABI zamrożonego drzewa.

Czysty build 3.12 i czysty build 3.13 przechodzą, gdy tag cp3xx zgadza się
z interpreterem, który uruchamia ten skrypt (ten sam, którym szedł PyInstaller).
Mieszanka tagów w jednym _internal odpada.
"""
from __future__ import annotations

import os
import re
import sys

_TAG = re.compile(r"cp(3\d+)")


def collect_abi_tags(root: str) -> set:
    tags = set()
    if not root or not os.path.isdir(root):
        return tags
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            tags.update(_TAG.findall(name))
    return tags


def interpreter_tag() -> str:
    return f"{sys.version_info[0]}{sys.version_info[1]}"


def evaluate_abi(tags: set, interpreter: str) -> tuple:
    if len(tags) > 1:
        return False, "mieszanka ABI: " + ", ".join(sorted(tags))
    if len(tags) == 1 and interpreter not in tags:
        only = next(iter(tags))
        return False, f"ABI cp{only} nie pochodzi z interpretera cp{interpreter}"
    return True, "OK"


def main(argv: list) -> int:
    root = argv[1] if len(argv) > 1 else os.path.join("dist", "VeritasTimechain", "_internal")
    if not os.path.isdir(root):
        print(f"[BLAD] Brak drzewa: {root}")
        return 2
    tags = collect_abi_tags(root)
    ok, message = evaluate_abi(tags, interpreter_tag())
    if not ok:
        print(f"[BLAD] {message}")
        return 1
    shown = ", ".join(sorted(tags)) if tags else "brak natywnych tagów cp3xx"
    print(f"[OK] ABI {shown}; interpreter cp{interpreter_tag()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
