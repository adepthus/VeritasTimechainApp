# Veritas Notary Desktop (`veritas-notary-desktop` v21.6.0)

![Veritas Notary Desktop v21.6.0 — Layer 3 Sovereign Notary & 60 FPS OpenGL Workbench](doc/media/hero_showcase.png)

> **Layer 3 — Sovereign Desktop Notary & Optional Visual Workbench.**  
> License: **Apache-2.0** (code + Rust core; see [LICENSE](LICENSE) and [NOTICE](NOTICE)) · **CC-BY-4.0** (documentation under `doc/`).

**Looking for headless AI verification, Agent Flight Recorder, or CI gates?**  
Use the standalone, zero-GUI **Layer 1** package **`veritas-lite >= 1.1.3`** (Apache-2.0 — [GitHub](https://github.com/adepthus/veritas-lite) · [GitLab](https://gitlab.com/adepthus/veritas-lite)). This repository is the **Layer 3 Desktop Application** (`python run.py`) for human-operated document/media notarization, Hardware Wallet / Air-Gap PSBT signing, local Bitcoin RPC / OpenTimestamps anchoring, and optional desktop visual/audio presets.

### Security Posture (Notary-First Default)
- **Notary-First & Hardware/Air-Gap Default:** `notary_first_mode=True`, `hot_wallet_opt_in=False`, `dual_wallet_allow_soft_sign=False` by default. Software hot-key signing requires explicit user opt-in.
- **Optional Visual UX:** GPU shaders, audio-reactive presets, and screensaver modules are strictly optional desktop UX layers—never required for cryptographic verification or notarization.
- **No Chronicle or Seeds:** No wallet seeds, private keys, or internal operational files exist in this tree.
- **Canonical Build Scripts:** Windows build/packaging scripts live under [`skrypty/`](skrypty/README.md). Root-level `build_windows_exe.bat`, `build_windows_exe.ps1`, and `setup_rust.bat` are thin delegating wrappers into `skrypty/`, while `build_all.sh` / `setup_rust.sh` provide Linux/macOS entrypoints.
- **Clean Test Layout:** All `test_*.py` suites live under [`tests/`](tests/) (`pytest` discovers them automatically via `pyproject.toml`).

## v21.6.0 Highlights

### 1. Fail-Closed Sovereign Notary (Core Layer 3 — Default)
All cryptographic sealing, canonical bundle verification (`veritas_ai_bundle_v1`), Merkle batching, and epistemic mass computation delegate directly to **`veritas-lite 1.1.3`** — zero GPU or visual dependencies required:

- **Notary Widget (`veritas-notary` / `notary_widget/`)** — 5-tab fail-closed GUI (*Seal*, *Verify*, *Batch & Anchor*, *Chains*, *Keys*) running all hashing, signing, and verification off the UI thread.
- **Orthogonal Epistemic Mass Card** — strictly separates $\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})$; never renders a scalar "truth score".
- **Hardware Wallet & Air-Gap PSBT Default** — BIP-340 Schnorr off-chain signing (`m/8374'`) separated from BIP-86 Taproot on-chain custody (`m/86'`).

![Veritas Notary Widget — Fail-Closed Verification & Epistemic Mass](doc/media/notary_workbench.png)

### 2. Optional Desktop Visual Workbench (60 FPS OpenGL HUD & Multi-Bounce RT)
> *Strictly optional desktop UX layer for real-time Bitcoin / BLAKE2b block monitoring — never required or loaded by headless verification, `veritas-lite`, or CLI gates.*

- **3D Glass Plate HUD (`3d_glass_plate`)** — layered cryogenic mist & vapor tendrils, L-reticle corner optics, rotating horological astrolabe, animated microcircuit data pulses, cursor AR-sapphire sheen, and proportional lower-chamber resizing (`40%–300%` via bottom-bezel drag, `Shift + Mouse Wheel`, right-click menu, or Customizer slider).
- **Multi-Bounce Ray Tracing in 6 Flagship 3D Shaders** — physically grounded reflections, soft shadows, ambient occlusion, and refraction/dispersion driven by `u_raytrace_mode` (`Standard` / `High` / `Ultra RT`) across *Golden Satoshi Monolith*, *Sovereign Coin PBR 3D*, *Liquid Gold Mercury Ocean*, *Crystal Prism Chamber*, *BTC / XTB Dual-Chain Helix 3D*, and *Zero-Knowledge Cryptographic Dome*.

![3D Glass Plate HUD — Atmospheric Optics & Proportional Chamber](doc/media/hud_3d_glass_showcase.png)

![Flagship 3D Shaders — Multi-Bounce OpenGL Ultra Ray Tracing](doc/media/shaders_ultra_rt_gallery.png)

## Download & Run

### Option A: Windows x64 Portable Release (No Python Required)
1. Download the `v21.6.0` artifacts from the [GitLab `v21.6.0` Release page](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0) (release notes & checksums also in [`doc/RELEASE_v21.6.0.md`](doc/RELEASE_v21.6.0.md)):
   - [`VeritasNotaryDesktop-v21.6.0-win64-portable.zip`](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0/downloads/VeritasNotaryDesktop-v21.6.0-win64-portable.zip) (132.6 MB)
   - [`SHA256SUMS.txt`](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0/downloads/SHA256SUMS.txt)
   - [`VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json`](https://gitlab.com/adepthus/veritas-notary-desktop/-/releases/v21.6.0/downloads/VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json) (`veritas-lite 1.1.3` proof bundle)
2. Verify integrity offline before launching:
   ```powershell
   Get-FileHash .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip -Algorithm SHA256
   # Optional: fail-closed verification via veritas-lite v1.1.3
   python -m veritas_lite.cli verify .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip.veritas.json --content .\VeritasNotaryDesktop-v21.6.0-win64-portable.zip
   ```
3. Extract the archive and run `VeritasTimechain\VeritasTimechain.exe` (or run `VeritasTimechain\VeritasTimechain.exe --selftest` to verify all 12 bundled modules including `veritas_lite 1.1.3`).

### Option B: Run from Source (Python 3.10–3.13)
```bash
pip install -r requirements-core.txt
python run.py --selftest
python run.py
```

## Why This Exists: Ending Zero-Cost History Rewrites

Modern AI alignment tries to enforce honesty inside model weights through RLHF and constitutional prompts. Yet the more capable an autonomous agent becomes, the better it gets at alignment faking—and inside its own RAM, it operates in **temporal solipsism**.

A conventional log assigns an event a local `ID`, but the process writing that log can roll back state, fork its own history, or rewrite its rationale post-factum. Inside a closed runtime, revising the past costs zero joules and zero satoshis.

**Veritas replaces model promises with physics and cryptography.**

Instead of training an actor to be polite, it pins every commitment to an external, irreversible arrow of time:

1. **Cryptographic Fingerprint (`SHA-256` + stdlib `BLAKE2b-256`)** — every event receives a deterministic seal sensitive to a single bit flip in hypothesis, input, or output, with Python stdlib `BLAKE2b-256` available as local defense-in-depth and folded via the 32-byte dual-hash combiner `SHA256("veritas/dual-hash/v1\0" || sha256 || blake2b)`.
2. **Causal Chain (`rolling_hash`) & Hot-Path / Anchor Separation** — step $N+1$ cannot be sealed until step $N$ is frozen via local `fsync` (`<1–15 ms` hot path, never blocking on network I/O). External anchoring runs asynchronously across 3 tiers: **Tier 1 (Default)** zero-spam Merkle-batched OpenTimestamps; **Tier 2 (Optional Sovereign Epoch)** single periodic `37 B` `VRT1` Merkle root via prunable `OP_RETURN` (`<=80B/83B`); **Tier 3 (Optional Compliance Bridge)** RFC 3161 TSA (external X.509/PKI bridge for enterprise/eIDAS, strictly outside the zero-CA core TCB).
3. **Key Domain Separation (`m/8374'` vs. `m/86'`)** — off-chain data, manifest, and step attestations use raw untweaked BIP-340 Schnorr keys $P$ (`VERITAS_SIGNING_STR = "m/8374'/0'/0'/0/0"` in `derivation_paths.py` / `veritas-lite keygen`), strictly separated from BIP-86 `m/86'` Taproot tweaked keys $Q = P + \text{TapTweak}(P)\cdot G$ reserved exclusively for on-chain Fidelity Bonds and UTXO custody.
4. **Bitcoin Proof-of-Work Horizon** — establishes a shared causal order across independent observers: *before*, *in the same block*, *after*. Rewriting history requires expending more energy than the cumulative work of the network since publication.
5. **Anti-Self-Certification Rule** — an agent seals its own step as `UNVERIFIED`. Whether the claim matches external reality can only be settled by an independent verifier.

> **Truth for AI, not AI as truth.**
> Veritas does not judge whether a file is wise or semantically true. It enforces something simpler and harder: **these bytes existed at this point in time under this key—and the author cannot silently rewrite the record later.** `OK` or `FAIL`. By keeping *non-rewritable provenance*, *formal provability*, *semantic truth*, and *human understanding* strictly separate, it anchors epistemic accountability where human oversight can verify it offline.

## Executive summary

An agent closed inside its own process can roll the state back, branch the history, and satisfy a score while the goal drifts. That is temporal solipsism, and it is the setting in which Goodhart decoupling shows up: the visible reward sits near one while the behavior has left the intended aim.

Veritas puts the commitment on a Proof-of-Work timechain. Several agents and people then share one causal horizon: before, in the same block, after. The recorded object is the pair $\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})$. The first component is an ordering index of the cost of rewriting the public commitment. The second is an external verification state. A new commitment starts at `UNVERIFIED`. The chain does not read the file, and the model beside the desk is not the verdict. The sentence for this is: truth for AI, not AI as truth.

The constitution is [PHILOSOPHY.md](PHILOSOPHY.md). The modules and the numeric parameters are [ARCHITECTURE.md](ARCHITECTURE.md) and [doc/EPISTEMIC_MASS_FORMAL_SPEC.md](doc/EPISTEMIC_MASS_FORMAL_SPEC.md).

## Core components

| Concept | Code in this tree |
|---|---|
| Desktop desk | `run.py` |
| Seal identifier and the mass pair | `veritas_engine.py` |
| Local causal step of an agent loop | `veritas_iteration_loop.py` |
| Canonical evidence bundle `veritas_ai_bundle_v1` | `veritas_ai_bundle.py` |
| Fail-closed check, `OK` or `FAIL` | `veritas_ai_verify.py` |
| Narrow second-machine profile, `zgodne` or `niezgodne` | `veritas_check.py` |
| Native OpenTimestamps branch and other Rust pieces | `crates/veritas_core` |

`veritas_iteration_loop.py` and `veritas_ai_bundle.py` are libraries. They do not parse command-line flags. `veritas_ai_verify.py` takes a positional bundle path and the flags `--content`, `--require-signature`, `--require-dual-rail-final`, and `--require-canonical-mass`. `veritas_check.py` takes exactly one JSON path and no flags.

## Quickstart

Run these from the repository root, with this tree's Python environment. They write a scratch directory `demo_agent/` and do not broadcast a transaction.

Seal one reasoning step. The parent of the first step is 64 zero hex digits. The sealed state is `UNVERIFIED`. A matching chain prints `True`.

```bash
python -c "from veritas_iteration_loop import advance, verify_chain, sha256_hex; s=advance([], hypothesis='These bytes are the step.', falsifier='A second hash differs.', input_sha256=sha256_hex('in'), procedure_sha256=sha256_hex('proc'), output_sha256=sha256_hex('out')); print(s.verifiability, verify_chain([s]))"
```

Write a canonical bundle for a file. The mass section is the pair. There is no single number labeled as truth.

```bash
python -c "import os; from veritas_ai_bundle import build_ai_bundle, write_ai_bundle; os.makedirs('demo_agent', exist_ok=True); open('demo_agent/note.txt','wb').write(b'sealed bytes\n'); print(write_ai_bundle(build_ai_bundle(content_path='demo_agent/note.txt', ai_claim=''), 'demo_agent/bundle.json'))"
```

Fail closed on that bundle. Exit 0 and a line starting with `OK` means these bytes match the bundle and the mass section is canonical.

```bash
python veritas_ai_verify.py demo_agent/bundle.json --content demo_agent/note.txt --require-canonical-mass
```

Build the narrow CHECK-V1 profile and ask the second checker. Stdout is `zgodne` when the hashes, the seal identifier, and the mass pair agree. A scalar presented as truth is refused.

```bash
python -c "import hashlib, json; from veritas_engine import generate_blake2b_seal_id; raw=open('demo_agent/note.txt','rb').read(); text=raw.decode('utf-8'); sha=hashlib.sha256(raw).hexdigest(); doc=json.load(open('demo_agent/bundle.json', encoding='utf-8')); doc['profile']='CHECK-V1'; doc['content_utf8']=text; doc['seal']={'seal_id': generate_blake2b_seal_id(0, sha, '', 'step'), 'height_a': 0, 'hash_a': sha, 'glyph': '', 'epistemic_tag': 'step'}; json.dump(doc, open('demo_agent/check.json','w', encoding='utf-8')); open('demo_agent/check.json','a', encoding='utf-8').write('\n')"
python veritas_check.py demo_agent/check.json
```

## Documentation

| Topic | Path |
|---|---|
| Constitution: truth for AI in simultaneity | [PHILOSOPHY.md](PHILOSOPHY.md) |
| Modules, parameters, tip order | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Formal pair and the log formula | [doc/EPISTEMIC_MASS_FORMAL_SPEC.md](doc/EPISTEMIC_MASS_FORMAL_SPEC.md) |
| Exlibris | [doc/EXLIBRIS_BITCOIN.md](doc/EXLIBRIS_BITCOIN.md) |
| Rails and the Knots v2 header hash | [doc/BITCOIN_BLAKE2B_CANONICAL.md](doc/BITCOIN_BLAKE2B_CANONICAL.md) |
| One key, two policies | [doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md](doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md) |
| Whitepaper v5, thermodynamic grounding | [doc/Thermodynamic_Grounding_of_Epistemic_Integrity_v5.md](doc/Thermodynamic_Grounding_of_Epistemic_Integrity_v5.md) |
| Transport and keys | [SECURITY.md](SECURITY.md) |
| Polish desk notes | [README_PL.md](README_PL.md) |
| Correspondence register, claims without a file hash stay UNVERIFIED | [doc/CORRESPONDENCE_AND_PROVENANCE.md](doc/CORRESPONDENCE_AND_PROVENANCE.md) |
| Build scripts (Windows / ABI checks) | [skrypty/README.md](skrypty/README.md) |
| Release notes & verification (`v21.6.0`) | [doc/RELEASE_v21.6.0.md](doc/RELEASE_v21.6.0.md) |
| License (Apache-2.0 + NOTICE) | [LICENSE](LICENSE), [NOTICE](NOTICE) |
