#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==============================================================="
echo "  Veritas Timechain Suite (v21.1.0-rust) — Instalator          "
echo "==============================================================="

# 1. Sprawdzenie Pythona
if ! command -v python3 &> /dev/null; then
    echo "[❌] Błąd: python3 nie został znaleziony. Zainstaluj Pythona 3.8+."
    exit 1
fi
echo "[+] Wykryto Python: $(python3 --version)"

# 2. Instalacja zależności Pythona
echo "[+] Instalacja / weryfikacja zależności z requirements.txt..."
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
    python3 -m pip install -q --upgrade pip
    python3 -m pip install -q -r "$SCRIPT_DIR/requirements.txt"
    echo "[✓] Zależności Python pomyślnie zaktualizowane."
fi

# 3. Kompilacja Rust Native Core
echo "[+] Konfiguracja i kompilacja natywnego rdzenia Rust..."
bash "$SCRIPT_DIR/setup_rust.sh"

# 4. Uprawnienia do wykonywania skryptów startowych
chmod +x "$SCRIPT_DIR/run.sh" "$SCRIPT_DIR/run.py" "$SCRIPT_DIR/setup_rust.sh" "$SCRIPT_DIR/build_all.sh" 2>/dev/null || true

echo "==============================================================="
echo "  [✓] Instalacja zakończona sukcesem!                         "
echo "  Aplikację możesz uruchomić poleceniem:                      "
echo "      cd $SCRIPT_DIR && ./run.sh                               "
echo "==============================================================="
