# Veritas Notary Desktop (`veritas-notary-desktop` v21.7.0)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Core: veritas-lite 1.2.2](https://img.shields.io/badge/veritas--lite-1.2.2-brightgreen.svg)](https://github.com/adepthus/veritas-lite)
[![Release: v21.6.0](https://img.shields.io/badge/Release-v21.6.0-informational.svg)](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0)
[![Python: 3.10–3.13](https://img.shields.io/badge/Python-3.10--3.13-yellow.svg)](pyproject.toml)

**Fail-closed desktop notary and offline proof verifier for files, AI artifacts, and causal audit logs.**  
Seals bytes locally with `SHA-256` + `BLAKE2b-256`, signs with `BIP-340` Schnorr (hardware wallet / air-gap PSBT by default), and anchors asynchronously via OpenTimestamps / Bitcoin Proof-of-Work into deterministic `.veritas.json` bundles — mitigating silent tampering, post-hoc backdating, and trusted-third-party TSA/cloud lock-in with **zero cloud telemetry**.

![Veritas Notary Desktop v21.7.0 — Layer 3 Sovereign Notary & Optional OpenGL Visual Workbench](doc/media/hero_showcase.png)

> **Layer 3 Desktop Application** (`python run.py` / portable Windows x64 binary) — optional human-operated companion to the lightweight headless core **[`veritas-lite >= 1.2.2`](https://github.com/adepthus/veritas-lite)** (`embit` only, Apache-2.0).  
> **Where to contribute:** Code mirrors between [GitLab (`veritas-notary-desktop`)](https://gitlab.com/adepthus/veritas-notary-desktop) (signed binary releases) and [GitHub (`VeritasTimechainApp`)](https://github.com/adepthus/VeritasTimechainApp).  
> License: **Apache-2.0** (code + Rust core; [LICENSE](LICENSE), [NOTICE](NOTICE)) · **CC-BY-4.0** (documentation under `doc/`).

### Version & Compatibility Matrix

| Component | Current Version | Role |
|---|---|---|
| **Desktop source (`main`)** | `v21.7.0` (pre-release) | Layer 3 GUI + HWI/Air-Gap PSBT + optional OpenGL workbench |
| **Latest published Windows portable `.zip`** | `v21.6.0` (GitLab Release) | Bundles `veritas-lite 1.1.3` (12/12 self-test OK) |
| **Headless Core (`veritas-lite`)** | `>= 1.2.2` | Layer 1 verification, `VeritasToolGate`, `VERITAS-STREAM-V1`, optional `[pqc]` FIPS 205 |
| **Legacy Seal Constant (`VERITAS_PROTOCOL_VERSION`)** | `"v10.3"` | Internal wire/watermark seal identifier (distinct from package version; zero Qualia/THI in `veritas-lite`) |

---

## 30-Second Quickstart & Offline Verification

### Option A: Latest Published Windows x64 Portable Release (`v21.6.0`, No Python Required)
*(Pre-release `v21.7.0` source builds locally via `scripts\02_build_windows11.ps1`; the latest published GitLab portable package is `v21.6.0`.)*
1. Download the `v21.6.0` artifacts from the [GitLab `v21.6.0` Release](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0) (checksums & notes in [`doc/RELEASE_v21.6.0.md`](doc/RELEASE_v21.6.0.md)):
   - [`VeritasNotaryDesktop-v21.6.0-win64-portable.zip`](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0/downloads/VeritasNotaryDesktop-v21.6.0-win64-portable.zip) (132.6 MB)
   - [`SHA256SUMS.txt`](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0/downloads/SHA256SUMS.txt)
   - [`VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json`](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0/downloads/VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json) (`veritas-lite 1.1.3` proof bundle)
2. Verify archive integrity offline before extracting:
   ```powershell
   Get-FileHash .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip -Algorithm SHA256
   # Optional fail-closed bundle check via veritas-lite 1.1.3 (exit 0 = OK, non-zero = FAIL):
   python -m veritas_lite.cli verify .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json --content .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip
   ```
3. Extract and run the built-in self-test (**12/12 core modules OK**, including bundled `veritas_lite 1.1.3`) or launch the desktop app:
   ```powershell
   .\VeritasTimechain\VeritasTimechain.exe --selftest
   .\VeritasTimechain\VeritasTimechain.exe
   ```

### Option B: Run from Source (Python 3.10–3.13)
```bash
pip install -r requirements-core.txt
python run.py --selftest   # Verifies 12/12 core modules offline
pytest                     # Runs full test suite under tests/
python run.py              # Launches Notary Desktop
```

### Option C: CLI Seal & Fail-Closed Verify (Offline, Zero Broadcast)
Requires `veritas-lite` installed (included via `pip install -r requirements-core.txt`):
```bash
# 1. Create a sample artifact and seal it into a canonical veritas_ai_bundle_v1 JSON
python -c "import os; os.makedirs('demo_agent', exist_ok=True); open('demo_agent/note.txt','wb').write(b'sealed bytes\n')"
veritas-lite bundle --content demo_agent/note.txt --out demo_agent/bundle.json

# 2. Fail-closed verification (exit 0 + OK iff bytes & canonical epistemic mass match; flip 1 byte -> non-zero FAIL)
veritas-lite verify demo_agent/bundle.json --content demo_agent/note.txt --require-canonical-mass
```

<details>
<summary>Additional CLI checks: causal agent step &amp; narrow <code>CHECK-V1</code> verifier</summary>

```bash
# Append a local causal step (genesis parent = 64 zero hex digits; starts strictly at UNVERIFIED)
veritas-lite step \
  --hypothesis "These bytes are the step." \
  --falsifier "A second hash differs." \
  --input-text "in" --procedure-text "proc" --output-text "out"

# Narrow second-machine CHECK-V1 profile (refuses any scalar presented as truth)
python - <<'PY'
import hashlib, json
from veritas_lite.veritas_engine import generate_blake2b_seal_id
with open("demo_agent/note.txt", "rb") as f:
    raw = f.read()
sha = hashlib.sha256(raw).hexdigest()
with open("demo_agent/bundle.json", encoding="utf-8") as f:
    doc = json.load(f)
doc["profile"] = "CHECK-V1"
doc["content_utf8"] = raw.decode("utf-8")
doc["seal"] = {
    "seal_id": generate_blake2b_seal_id(0, sha, "", "step"),
    "height_a": 0,
    "hash_a": sha,
    "glyph": "",
    "epistemic_tag": "step",
}
with open("demo_agent/check.json", "w", encoding="utf-8") as f:
    json.dump(doc, f)
    f.write("\n")
PY
python src/veritas_desktop/ai/veritas_check.py demo_agent/check.json
```

</details>

---

## Architecture: Core Notary vs. Optional Visual Workbench

The application strictly separates its **fail-closed cryptographic core** from its **optional desktop visual layer**.

### 1. Fail-Closed Sovereign Notary (Core Layer 3 — Default)
All cryptographic sealing, canonical bundle verification (`veritas_ai_bundle_v1`, `veritas/bundle-sig/v1`, and optional hybrid `veritas/bundle-sig/v2` with FIPS 205 `SLH-DSA-SHA2-128s` or FIPS 204 `ML-DSA-87` on `veritas-lite >= 1.3.0`), RFC 6962 Merkle batching, and epistemic mass recomputation delegate directly to **`veritas-lite >= 1.2.2`** — zero GPU or visual dependencies required:

- **Notary Widget (`notary_widget/`)** — 5-tab fail-closed GUI (*Seal*, *Verify*, *Batch & Anchor*, *Chains*, *Keys*) executing hashing, signing, and verification off the UI thread, with optional local dialogs for Air-Gap QR camera/image scanning, Live `VERITAS-STREAM-V1` camera/sensor/BCI capture, AVS Mind Machine synthesis, Executable Capability / Adaptor / Taproot MAST signing, and Accountable Domain Model Packs & pre-launch Gates.
- **Orthogonal Epistemic Mass** — strictly separates $\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})$; any scalar presented as a "truth score" is rejected fail-closed (`SCALAR_TRUTH`).
- **Hardware Wallet & Air-Gap PSBT Default** — `notary_first_mode=True`, `hot_wallet_opt_in=False`, `dual_wallet_allow_soft_sign=False`. Software hot-key signing requires explicit user opt-in.
- **Key Domain Separation (`m/8374'` vs. `m/86'`)** — off-chain data, manifest, and step attestations use raw untweaked BIP-340 Schnorr keys $P$ (`m/8374'/0'/0'/0/0` in `derivation_paths.py`), isolated from BIP-86 `m/86'` Taproot tweaked keys $Q = P + \text{TapTweak}(P)\cdot G$ reserved for on-chain UTXO custody.

![Veritas Notary Widget — Fail-Closed Verification & Epistemic Mass](doc/media/notary_workbench.png)

### 2. Optional Desktop Visual Workbench (70 Curated OpenGL Shaders & 60 FPS HUD)
> *Strictly optional desktop UX layer for real-time Bitcoin / BLAKE2b block monitoring — never required, imported, or loaded by `veritas-lite`, CLI verification, or CI gates.*

- **3D Glass Plate HUD (`3d_glass_plate`)** — layered atmospheric mist & optical overlays, L-reticle corner optics, rotating horological astrolabe, microcircuit data pulses, and proportional lower-chamber resizing (`40%–300%` via bottom-bezel drag, `Shift + Mouse Wheel`, right-click menu, or Customizer slider).
- **70 Curated OpenGL Shaders (incl. 6 Cinema GGX PBR / ACES Filmic / Multi-Bounce RT Flagships)** — `u_raytrace_mode` (`Standard` / `High` / `Ultra RT`), Studio HDRI IBL, soft shadows, ambient occlusion, and multi-bounce reflection/refraction across *Golden Satoshi Monolith*, *Sovereign Coin PBR 3D*, *Liquid Gold Mercury Ocean*, *Raytraced Crystal Prism Chamber*, *BTC / XBT Dual-Chain Helix 3D*, and *Zero-Knowledge Cryptographic Dome*.

![3D Glass Plate HUD — Atmospheric Optics & Proportional Chamber](doc/media/hud_3d_glass_showcase.png)

![Flagship 3D Shaders — Cinema GGX PBR, ACES Filmic & Multi-Bounce OpenGL Ultra Ray Tracing](doc/media/shaders_ultra_rt_gallery.png)

---

## Threat Model & Cryptographic Primitives

A local process or autonomous agent can edit logs, fork execution history, or backdate rationales at zero cost. Centralized timestamping authorities (X.509/PKI TSAs) and cloud audit services shift trust to an external operator that can expire, revoke, or silently alter records.

Veritas mitigates these threats by pinning commitments to deterministic hashes, isolated signing keys, and permissionless Proof-of-Work ordering:

1. **Dual-Hash Digest (`SHA-256` + `BLAKE2b-256`)** — every artifact and step receives a deterministic fingerprint sensitive to a single bit flip, with stdlib `BLAKE2b-256` folded via the 32-byte combiner `SHA256("veritas/dual-hash/v1\0" || sha256 || blake2b)`.
2. **Append-Only Causal Chain & 3-Tier Asynchronous Anchoring** — local `rolling_hash` steps commit via `fsync` (`<1–15 ms` hot path, never blocking on network I/O). External anchoring runs asynchronously across three tiers:
   - **Tier 1 (Default):** zero-spam RFC 6962 Merkle-batched OpenTimestamps (`ots`) anchored to Bitcoin block headers.
   - **Tier 2 (Optional Sovereign Epoch):** single periodic `37 B` `VRT1` Merkle root via prunable `OP_RETURN` (`<= 80 B` payload / `<= 83 B` script).
   - **Tier 3 (Optional Compliance Bridge):** RFC 3161 TSA (external X.509/PKI bridge for enterprise/eIDAS, strictly outside the zero-CA core TCB).
3. **Anti-Self-Certification** — every new commitment starts strictly at `UNVERIFIED`. A claimant key cannot self-promote its own record to `SETTLED_BY_ORACLE` or `SETTLED_BY_CONSENSUS`; verdicts require independent BIP-340 Schnorr signatures bound to `bundle_digest`.
4. **Zero Cloud Telemetry & Clean Tree** — no analytics, no remote phone-home, and no wallet seeds, private keys, or operational files exist in this repository.

> **Explicit Scope ("Truth for AI, not AI as truth"):** Veritas does not evaluate whether a document or claim is semantically true. It proves offline and fail-closed (`OK` / `FAIL`) that **specific bytes existed at or before a given Bitcoin Proof-of-Work horizon under a specific key**, and cannot be silently rewritten afterward.

---

## Repository Layout & Core Components

| Component | Path |
|---|---|
| Desktop application entrypoint & `--selftest` | `run.py` |
| Trust-bounded desktop package root | `src/veritas_desktop/` |
| Seal identifier, epistemic mass, OTS, live capture & BCI adapters | `src/veritas_desktop/notary/` (`veritas_engine.py`, `timestamp_engine.py`, `audit_trail.py`, `live_capture.py`, `bci_adapter.py`) |
| High-trust key, HWI, Air-Gap QR, Taproot MAST & executable signing zone | `src/veritas_desktop/signing/` (`hwi_engine.py`, `sign_and_broadcast.py`, `dual_chain_wallet.py`, `airgap_qr.py`, `adaptor_schnorr.py`, `taproot_mast.py`, `executable_capability.py`) |
| AI bundle, receipt, causal loop, `CHECK-V1` & accountable domain model packs | `src/veritas_desktop/ai/` (`veritas_ai_bundle.py`, `veritas_ai_verify.py`, `veritas_check.py`, `domain_model_pack.py`) |
| Electrum, Tor, Bitcoin RPC, Nostr & Mesh network zone | `src/veritas_desktop/network/` (`node_engine.py`, `electrum_client.py`, `tor_engine.py`) |
| Qt desktop UI, Notary Desk widget & local tool dialogs | `src/veritas_desktop/ui/` (`timechain_app_qt.py`, `qt_dialogs.py`, `notary_widget/` incl. `camera_dialogs.py`, `bci_avs_dialog.py`, `capability_dialog.py`, `domain_pack_dialog.py`) |
| Optional OpenGL shader workbench, screensaver & AVS Mind Machine | `src/veritas_desktop/workbench/` (`shader_presets.py`, `shader_visualizer.py`, `screensaver.py`, `avs_mind_machine.py`) |
| Native Rust OpenTimestamps & crypto core | `crates/veritas_core` |
| Test suite (`pytest`, auto-discovered via `pyproject.toml`) | [`tests/`](tests/) |
| Canonical Windows build & packaging scripts (incl. `install_screensaver_win11.cmd`; root keeps `run.py`, `timechain.spec`, `celtic_knot.*`, and shim launchers required by PyInstaller/Inno Setup) | [`scripts/`](scripts/README.md) |

---

## Documentation

| Topic | Path |
|---|---|
| Security model, transport & keys | [SECURITY.md](SECURITY.md) |
| Architecture, modules & tip order | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Formal epistemic mass pair & log formula | [doc/EPISTEMIC_MASS_FORMAL_SPEC.md](doc/EPISTEMIC_MASS_FORMAL_SPEC.md) |
| Dual-chain key domain separation (`m/8374'` vs `m/86'`) | [doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md](doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md) |
| Rails & Knots v2 header hash | [doc/BITCOIN_BLAKE2B_CANONICAL.md](doc/BITCOIN_BLAKE2B_CANONICAL.md) |
| Philosophy: truth for AI in simultaneity | [PHILOSOPHY.md](PHILOSOPHY.md) |
| Whitepaper v5: thermodynamic grounding | [doc/Thermodynamic_Grounding_of_Epistemic_Integrity_v5.md](doc/Thermodynamic_Grounding_of_Epistemic_Integrity_v5.md) |
| Correspondence & provenance register | [doc/CORRESPONDENCE_AND_PROVENANCE.md](doc/CORRESPONDENCE_AND_PROVENANCE.md) |
| Exlibris | [doc/EXLIBRIS_BITCOIN.md](doc/EXLIBRIS_BITCOIN.md) |
| Mind Machine AVS synthesizer & BCI/EEG adapter guide | [doc/MIND_MACHINE_AND_BCI.md](doc/MIND_MACHINE_AND_BCI.md) |
| Release notes & verification (`v21.7.0`) | [doc/RELEASE_v21.7.0.md](doc/RELEASE_v21.7.0.md) |
| Release notes & verification (`v21.6.0`) | [doc/RELEASE_v21.6.0.md](doc/RELEASE_v21.6.0.md) |
| Build scripts & ABI checks | [scripts/README.md](scripts/README.md) |
| Polish documentation | [README_PL.md](README_PL.md) |
| License (Apache-2.0 + NOTICE) | [LICENSE](LICENSE), [NOTICE](NOTICE) |
