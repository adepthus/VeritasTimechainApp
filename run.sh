#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==============================================================="
echo "  Veritas Timechain Suite — Hybrid Desktop (PyQt + Rust Core)  "
echo "==============================================================="

# Sprawdź czy veritas_core.so istnieje, jeśli nie — skompiluj
if [ ! -f "$SCRIPT_DIR/veritas_core.so" ] && [ ! -f "$SCRIPT_DIR/crates/veritas_core/target/release/veritas_core.so" ]; then
    echo "[!] Nie znaleziono modułu veritas_core.so — uruchamiam setup..."
    bash "$SCRIPT_DIR/setup_rust.sh"
fi

# Uruchomienie aplikacji
export PYTHONPATH="$SCRIPT_DIR/src:$SCRIPT_DIR:$SCRIPT_DIR/crates/veritas_core/target/release:$PYTHONPATH"
python3 "$SCRIPT_DIR/run.py" "$@"
