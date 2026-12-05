# Veritas Timechain Suite (v21.6.0-rust) — Instrukcja Instalacji i Kompilacji RUST

Dokument zawiera kompletne instrukcje przygotowania środowiska, kompilacji modułów natywnych Rust (`veritas_core`), instalacji zależności oraz uruchamiania aplikacji.

---

## 1. Wymagania Systemowe

- **System operacyjny:** Linux (Ubuntu 20.04+, Debian 11+, Fedora 36+, Arch Linux) lub Windows 10/11 (64-bit)
- **Python:** 3.8 lub nowszy (zalecany Python 3.10+)
- **Rust Toolchain:** `rustc` i `cargo` w wersji stabilnej (1.70+)
- **Biblioteki systemowe:**
  - Linux: `libgl1-mesa-glx`, `libpulse0` (lub ALSA/PipeWire dla audio)

---

## 2. Szybka Instalacja Jednym Poleceniem (Linux)

W katalogu `/2121RUST` uruchom skrypt instalacyjny:

```bash
chmod +x install.sh
./install.sh
```

Skrypt automatycznie:
1. Sprawdza wersję interpretera Pythona.
2. Instaluje brakujące pakiety z `requirements.txt`.
3. Wykrywa lub instaluje narzędzie `rustup` / `cargo`.
4. Kompiluje moduł natywny `crates/veritas_core` z pełnymi flagami optymalizacji (`--release`).
5. Kopiuje wygenerowaną bibliotekę `veritas_core.so` do głównego katalogu aplikacji.
6. Nadaje uprawnienia wykonywalności dla skryptów startowych.

---

## 3. Kompilacja Ręczna Rdzenia Rust (`veritas_core`)

Jeśli chcesz samodzielnie zbudować lub modyfikować moduł Rust:

```bash
cd crates/veritas_core
cargo build --release
cp target/release/libveritas_core.so ../../veritas_core.so
```

Lub użyj dedykowanego skryptu pomocniczego:

```bash
./setup_rust.sh
```

---

## 4. Pełna Weryfikacja i Testy

Aby uruchomić pełny build, sprawdzić poprawność kodu Pythona, przeprowadzić benchmarki oraz wykonać pakiet testów jednostkowych:

```bash
chmod +x build_all.sh
./build_all.sh
```

### Uruchomienie samych benchmarków wydajnościowych (Rust vs Python):
```bash
python3 test_rust_benchmarks.py
```
Benchmark porównuje:
- Czas generowania próbek syntezatora subtraktywnego Kurant (filtry SVF 24dB/oct, ADSR, LFO, Tape Delay) — **~7.7x przyspieszenie w Rust**.
- Czas derywacji nasion BIP-39 (PBKDF2-HMAC-SHA512) ze sprzętowym czyszczeniem pamięci (`ZeroizeOnDrop`).
- Czas pakowania ramek binarnych P2P Wire Format wraz z sumą kontrolną Blake2b-256 z personalizacją — **~3.8x przyspieszenie w Rust**.

### Uruchomienie testów jednostkowych (pytest):
```bash
QT_QPA_PLATFORM=offscreen python3 -m pytest test_*.py -q
```

---

## 5. Uruchomienie Aplikacji

Po pomyślnej kompilacji:

```bash
./run.sh
```

Lub bezpośrednio przez interpreter:

```bash
python3 run.py
```

---

## 6. Architektura Natywnych Modułów Rust (`veritas_core`)

| Podmoduł Rust | Odpowiedzialność | Główne funkcje PyO3 |
| :--- | :--- | :--- |
| **`dsp`** | Synteza subtraktywna Kurant, filtry SVF, obwiednie, echo | `py_synthesize_subtractive`, `py_synthesize_subtractive_pcm`, `py_apply_state_variable_filter` |
| **`keystore`** | Bezpieczeństwo pamięci (`ZeroizeOnDrop`), BIP-39, Taproot | `py_bip39_mnemonic_to_seed`, `py_bip39_validate_mnemonic`, `py_taproot_tweak_pubkey`, `py_batch_verify_schnorr` |
| **`wire`** | P2P Wire Framing, sumy kontrolne Blake2b-256 z personalizacją | `py_pack_wire_frame`, `py_unpack_wire_frame`, `py_compute_wire_checksum` |
| **`imaging`** | Wektorowy alpha-blending znaków wodnych i pieczęci | `py_simd_alpha_blend` |
| **`sound`** | Bazowy kompresor audio i synteza dzwonów | `py_apply_chime_compressor`, `py_apply_chime_envelope`, `py_synthesize_tone_pcm` |
| **`consensus`** | Obliczenia masy epistemicznej, temporalnej, OP_RETURN | `py_calculate_voice_power`, `py_calculate_temporal_mass`, `py_build_op_return_script` |
| **`identity`** | Szyfrowanie symetryczne AES-256-GCM / ChaCha20-Poly1305 | `py_encrypt_p2p_payload`, `py_decrypt_p2p_payload`, `py_encrypt_backup_payload` |
| **`ots`** | RFC 3161 i haszowanie SHA-256 dla dowodów istnienia | `py_compute_sha256`, `py_create_rfc3161_request` |
| **`entropy`** | Bezpieczny kolektor entropii fizycznej i systemowej | `RustEntropyHarvester` |

---

## 7. Kompilacja na Systemie Windows

Na systemie Windows:
1. Upewnij się, że masz zainstalowany kompilator Rust (MSVC lub GNU): `rustup-init.exe`.
2. Otwórz terminal PowerShell lub cmd w katalogu `2121RUST`.
3. Uruchom:
   ```cmd
   cd crates\veritas_core
   cargo build --release
   copy target\release\veritas_core.dll ..\..\veritas_core.pyd
   cd ..\..
   ```
4. Uruchom aplikację: `run_windows.bat`.
