# Veritas Timechain Suite — Skrypty Budowania (Windows 11 x64)

## Spis skryptów

| # | Skrypt | Opis |
|---|--------|------|
| 01 | `01_build_windows11.bat` | **Master build** — pełna kompilacja (Python deps → Rust → EXE → Installer) |
| 02 | `02_build_windows11.ps1` | Master build w PowerShell (bogate kolorowanie, lepsza diagnostyka) |
| 03 | `03_install_rust_toolchain.bat` | Instalacja Rust toolchain (rustup + cargo + maturin) |
| 04 | `04_install_python_deps.bat` | Instalacja WSZYSTKICH bibliotek Python (requirements.txt + extras) |
| 05 | `05_compile_rust_core.bat` | Kompilacja samego rdzenia Rust `veritas_core.pyd` |
| 06 | `06_installer.iss` | Skrypt Inno Setup — konfiguracja instalatora `.exe` |
| 07 | `07_verify_build.bat` | Weryfikacja gotowości do kompilacji (check plików, narzędzi) |
| 08 | `08_build_screensaver.bat` | Budowanie wygaszacza ekranu `.SCR` |
| 09 | `09_clean_build.bat` | Czyszczenie artefaktów buildu (dist/, build/, __pycache__/) |

---

## Szybki start (od zera do .EXE)

### Opcja A: Pełna automatyczna kompilacja
```cmd
skrypty\01_build_windows11.bat
```
Skrypt automatycznie: wykryje Python, utworzy `.venv`, zainstaluje zależności, skompiluje Rust (jeśli dostępny), zbuduje `.EXE` i instalator.

### Opcja B: Krok po kroku
```cmd
REM 1. Zainstaluj Python 3.12 x64 z https://www.python.org/
REM 2. (Opcjonalnie) Zainstaluj Rust:
skrypty\03_install_rust_toolchain.bat

REM 3. Zainstaluj biblioteki Python:
skrypty\04_install_python_deps.bat

REM 4. (Opcjonalnie) Skompiluj rdzeń Rust:
skrypty\05_compile_rust_core.bat

REM 5. Zbuduj .EXE + Instalator:
skrypty\01_build_windows11.bat

REM 6. Zweryfikuj build:
skrypty\07_verify_build.bat
```

---

## Wymagania systemowe

| Komponent | Wymagany? | Wersja | Link |
|-----------|-----------|--------|------|
| **Windows** | Tak | 10/11 x64 | — |
| **Python** | Tak | 3.10-3.12 x64 | [python.org](https://www.python.org/downloads/) |
| **Visual C++ Build Tools** | Zalecane | 2019/2022 | [Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/) |
| **Visual C++ Redistributable** | Runtime | 2015-2022 | [vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe) |
| **Rust** | Opcjonalne | stable x86_64 | [rustup.rs](https://rustup.rs) |
| **Inno Setup** | Opcjonalne | 6.3+ / 7 | [jrsoftware.org](https://jrsoftware.org/isdl.php) |

> **Uwaga:** Bez Rust aplikacja działa w trybie 100% Python fallback. Rust przyspiesza kryptografię (Schnorr, PBKDF2), DSP audio i przetwarzanie obrazu.

---

## Architektura buildu

```
212121/
├── run.py                      ← Entry point (.py + zamrożony .EXE)
├── timechain_app_qt.py         ← Główna aplikacja Qt5
├── timechain.spec              ← PyInstaller spec (konfiguracja budowania)
├── installer.iss               ← Inno Setup (konfiguracja instalatora)
├── requirements.txt            ← Pełne zależności Python (24 pakiety)
├── requirements-core.txt       ← Minimum do uruchomienia (10 pakietów)
├── veritas_core.pyd            ← Natywna biblioteka Rust (Windows)
├── veritas_core.so             ← Natywna biblioteka Rust (Linux)
├── crates/veritas_core/        ← Kod źródłowy Rust (10 modułów)
│   ├── Cargo.toml
│   └── src/
│       ├── lib.rs              ← Root modułu PyO3
│       ├── consensus.rs        ← Konsensus ASMP
│       ├── dsp.rs              ← Synteza subtraktywna, FFT
│       ├── entropy.rs          ← Zbieranie entropii
│       ├── identity.rs         ← Szyfrowanie P2P (AES-GCM)
│       ├── imaging.rs          ← Alpha-blending SIMD
│       ├── keystore.rs         ← BIP-39, Schnorr, PBKDF2
│       ├── ots.rs              ← SHA-256, RFC 3161
│       ├── sound.rs            ← Synteza PCM, kompresja
│       └── wire.rs             ← Protokół P2P (framing + Blake2b)
├── packaging/
│   └── pyi_rth_veritas.py      ← Runtime hook PyInstaller
├── locales/                    ← 7 języków (pl, en, de, es, fr, nl, sv)
└── skrypty/                    ← Ten katalog
    ├── README.md
    ├── 01_build_windows11.bat
    ├── 02_build_windows11.ps1
    ├── 03_install_rust_toolchain.bat
    ├── 04_install_python_deps.bat
    ├── 05_compile_rust_core.bat
    ├── 06_installer.iss
    ├── 07_verify_build.bat
    ├── 08_build_screensaver.bat
    └── 09_clean_build.bat
```

---

## Wynik kompilacji

```
dist/
└── VeritasTimechain/
    ├── VeritasTimechain.exe     ← Główna aplikacja
    ├── Qt5Core.dll              ← Qt5 runtime
    ├── Qt5Gui.dll
    ├── Qt5Widgets.dll
    ├── Qt5OpenGL.dll
    ├── veritas_core.pyd         ← Rust native core
    ├── platforms/qwindows.dll   ← Qt platform plugin
    ├── locales/                 ← Tłumaczenia
    └── ...                      ← Pozostałe DLL i zasoby

dist_installer/
└── VeritasTimechain_Setup_v21.5.0-rust.exe  ← Instalator Windows
```
