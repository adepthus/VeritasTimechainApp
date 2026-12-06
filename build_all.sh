#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==============================================================="
echo "  Veritas Timechain Suite (v21.1.0-rust) — Pełny Build         "
echo "==============================================================="

# 1. Kompilacja Rust Native Core
echo "[1/4] Kompilacja silnika natywnego Rust (PyO3)..."
bash "$SCRIPT_DIR/setup_rust.sh"

# 2. Sprawdzenie poprawności składni Python (Bytecode compilation)
echo "[2/4] Weryfikacja składni modułów Pythona (py_compile)..."
python3 -m compileall -q -l "$SCRIPT_DIR" && python3 -m compileall -q "$SCRIPT_DIR/src"
echo "[✓] Wszystkie moduły Pythona skompilowane bezbłędnie."

# 3. Uruchomienie testów wydajnościowych
echo "[3/4] Uruchomienie benchmarków akceleracji Rust vs Python..."
python3 "$SCRIPT_DIR/tests/test_rust_benchmarks.py"

# 4. Uruchomienie testów jednostkowych
echo "[4/4] Uruchomienie testów jednostkowych (pytest)..."
QT_QPA_PLATFORM=offscreen python3 -m pytest "$SCRIPT_DIR/tests" -q

echo "==============================================================="
echo "  [✓] PROCES BUDOWANIA I WERYFIKACJI ZAKOŃCZONY SUKCESEM!     "
echo "==============================================================="
