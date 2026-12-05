#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "==============================================================="
echo "  Veritas Timechain Suite — Rust Core Engine Setup (PyO3)     "
echo "==============================================================="

# 1. Sprawdzenie / instalacja Rust toolchain
if ! command -v cargo &> /dev/null; then
    if [ -f "$HOME/.cargo/env" ]; then
        source "$HOME/.cargo/env"
    fi
fi

if ! command -v cargo &> /dev/null; then
    echo "[+] Brak narzędzia Cargo/Rust. Rozpoczynam automatyczną instalację rustup..."
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain stable
    source "$HOME/.cargo/env"
fi

echo "[+] Rust toolchain: $(rustc --version)"
echo "[+] Cargo: $(cargo --version)"

# 2. Kompilacja veritas_core
echo "[+] Kompilacja modułu natywnego veritas_core w trybie --release..."
cd "$SCRIPT_DIR/crates/veritas_core"
cargo build --release

# 3. Kopiowanie biblioteki .so
TARGET_SO="$SCRIPT_DIR/crates/veritas_core/target/release/libveritas_core.so"
DEST_SO="$SCRIPT_DIR/crates/veritas_core/target/release/veritas_core.so"
ROOT_SO="$SCRIPT_DIR/veritas_core.so"

if [ -f "$TARGET_SO" ]; then
    cp "$TARGET_SO" "$DEST_SO"
    cp "$TARGET_SO" "$ROOT_SO"
    echo "[✓] Pomyślnie zbudowano i zainstalowano veritas_core.so!"
else
    echo "[❌] Błąd: Plik $TARGET_SO nie został wygenerowany."
    exit 1
fi

echo "==============================================================="
echo "  Kompilacja i konfiguracja zakończona sukcesem!               "
echo "==============================================================="
