# -*- coding: utf-8 -*-
"""CLI entry point for running the standalone Veritas Notary Widget (`python -m notary_widget`).

License: Apache-2.0 (see LICENSE and NOTICE).
"""
from __future__ import annotations

import argparse
import sys

from .widget import run_notary_widget


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="veritas-notary",
        description="Veritas Notary Widget — cienkie, fail-closed GUI nad veritas-lite>=1.1.3",
    )
    parser.add_argument("path", nargs="?", default=None, help="Opcjonalna ścieżka pliku/katalogu do wczytania")
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Uruchom w trybie kompaktowym (Notary Dropzone)",
    )
    args = parser.parse_args(argv)
    return run_notary_widget(initial_path=args.path, compact=bool(args.compact))


if __name__ == "__main__":
    sys.exit(main())
