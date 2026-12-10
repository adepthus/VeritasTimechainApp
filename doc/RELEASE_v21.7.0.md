# Veritas Notary Desktop `v21.7.0` (with `veritas-lite 1.2.2`)

> **Layer 3 — Sovereign Desktop Notary & Optional 60 FPS Visual Workbench**
> **License:** Apache-2.0 (code + Rust core) · CC-BY-4.0 (documentation)

---

## Release Highlights

### Layer 1 Cryptographic Core Upgrade (`veritas-lite >= 1.2.2,<2.0.0`)
- Synchronized Layer 1 dependencies, PyInstaller hidden imports (`veritas_lite.pqc_core`, `veritas_lite.stream`, `veritas_lite._stream_merkle`), and Notary adapters across `veritas_ai_bundle`, `veritas_ai_verify`, `veritas_check`, and `notary_widget` to **`veritas-lite 1.2.2`** (pure `embit` runtime core with optional `[pqc]` `pqcrypto` and `[pqc-pycryptodome]` FIPS 205 backends).
- Added CLI/adapter `--require-pqc` and `require_pqc=True` fail-closed downgrade enforcement (`PQC_REQUIRED_DOWNGRADE_REJECTED` / `PQC_BACKEND_UNAVAILABLE`).

### FIPS 205 Hybrid Post-Quantum (`SLH-DSA-SHA2-128s`) & `VERITAS-STREAM-V1` in `NotaryWidget`
- **Keys Tab:** Added dedicated FIPS 205 `SLH-DSA-SHA2-128s` key management (*Generuj PQC*, *Wczytaj PQC...*, atomic `0o600` *Zapisz PQC...*, masked `pqc_privkey_hex`, active backend detection).
- **Seal & Verify Tabs:** Added opt-in hybrid `v2` (`veritas/bundle-sig/v2` dual `BIP-340 + SLH-DSA-SHA2-128s`) sealing in **Seal**, and fail-closed `Require PQC (v2 SLH-DSA)` verification in **Verify**.
- **Chains Tab & Drag-and-Drop:** Added offline `VERITAS-STREAM-V1` (`veritas_stream_v1`) stream auditing (`Require EOS` / `Require PQC (v2)`) and self-verifying `O(log N)` `EQUIVOCATION_PROOF` (`veritas_equivocation_proof_v1`) inspection with anti-framing protection.

### Desktop Reliability, Testing & Native Packaging
- **Isolated Test Keyring (`conftest.py`):** Per-test in-memory `keyring` backend prevents Windows Credential Manager hangs under headless `QT_QPA_PLATFORM=offscreen` CI runs.
- **Workbench & Runtime Polish:** Re-aligned all 6 `FACTORY_CHAINS` presets in `shader_visualizer.py` with the 70-shader master bank, eliminated Python 3.13 `locale.getdefaultlocale()` deprecation warnings in `i18n_engine.py`, unified version `21.7.0` / `21.7.0-rust` across Python, Rust, Inno Setup, and PyInstaller scripts.
