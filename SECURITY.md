# Security Policy & Cryptographic Architecture
## Veritas Timechain Suite (v21.7.0 Sovereign Edition)

## 1. Overview & Threat Model

The **Veritas Timechain Suite** is engineered from first principles according to a **Zero-Trust, Sovereign Cryptographic Model**. Mnemonics and private keys are not written to the audit log and are not sent on the wire. The identity wizard holds the seed in process memory until `drop_seed_material()`.

---

## 2. Cryptographic Primitives & Specifications

| Domain | Standard / Primitive | Implementation Details |
| :--- | :--- | :--- |
| **L1 Taproot Anchoring** | BIP-340, BIP-341, BIP-86 | Key-path spending with BIP-86 derivation (`m/86'/0'/0'/0/0`). 64-byte Schnorr signatures. |
| **L2 OpenTimestamps** | OTS Merkle Proofs + RFC 3161 | Multi-calendar timestamping with native ASN.1 DER `TimeStampReq` generation and `MessageImprint` validation. |
| **L3 Protocol Anchoring** | ASMP (Anti-Sybil Proof) | Deterministic Seal IDs (`0x...`), entropy gating via Kolmogorov-Smirnov test and Shannon bound. |
| **P2P Identity & Channel** | BIP-47 PayNym + ECDH | Reusable payment codes. Mesh session keys use HKDF-SHA512 (`mesh_transport.py`). VSAF stream keys default to `SHA-512(master ‖ stream_id ‖ context)` (`kdf=sha512-concat`). `hkdf-sha512-v1` is an explicit opt-in and is RFC 5869 HKDF. |
| **P2P Nostr Gossip** | NIP-01, NIP-05, Custom AEAD | Schnorr signature validation, custom AES-256-GCM authenticated payload encryption (not NIP-04/NIP-44 compliant), DNS domain verification (`nip05_engine.py`). |
| **Symmetric Encryption** | AES-256-GCM (AEAD) | Standard `cryptography.hazmat.primitives.ciphers.aead.AESGCM` with 96-bit unique nonces and 128-bit auth tags. |
| **At-Rest Storage** | PBKDF2 + AES-256-GCM | Rust `identity.rs` (`v2:` format: 600,000 iterations PBKDF2-HMAC-SHA512; read-only legacy `v1` 100k fallback) and `keystore.rs` (`pbkdf2_hmac_sha256`, 600,000 iterations), with POSIX `0600` / NTFS ACL. |
| **Entropy Harvesting** | Continuous Shannon Min-Entropy | Hardware timing, mouse jitter, CPU jitter, bounded by $H_{\infty} \le |zlib(D)| \times 8$ to prevent overestimation. |
| **Node Transport** | TLS/SSL Enforcement & Tor | Remote RPC connections strictly blocked over unencrypted HTTP. Allowed: `localhost`, `127.0.0.1`, `::1`, Tor `.onion`, `https://` (supports self-signed certs for local Electrs/Fulcrum nodes). |
| **Multisig Identity** | 2-of-3 Threshold Quorum | Hardware & software key quorum coordination with PSBT sign/merge workflows (`multisig_engine.py`). |
| **Air-Gap Quarantine** | Sequential Chunked QR (`p{i}of{N}`) + Camera/Image Scanner | Multi-frame sequential base64 PSBT QR encoding/decoding, fail-closed `AirGapQRFrameCollector`, payload classifier (PSBT / Veritas receipts / `sha256:` pins), and optional OpenCV camera/image scanner (`airgap_qr.py`); full BC-UR (CBOR + Luby Transform fountain codes) remains on the roadmap. |
| **Live Camera & Sensor Capture** | `VERITAS-STREAM-V1` + CMOS Auxiliary Entropy | Optional webcam/sensor capture (`live_capture.py`) seals camera frames or external Serial/JSONL sensor telemetry into EOS-closed `VERITAS-STREAM-V1` streams with optional 0-disk RAM ring-buffer, Time-Sandwich (`anchor_after_block_hash`), and explicit Analog Hole notice; camera CMOS differential noise is strictly auxiliary (mixed with 64 B OS CSPRNG via HKDF-SHA512, zeroed in RAM, never stored). |
| **BCI / EEG & Mind Machine AVS** | BrainFlow (`SYNTHETIC_BOARD` / Muse / OpenBCI) + AudioStrobe Safety Gate | Optional BCI adapter (`bci_adapter.py`) commits privacy-first spectral summaries + `raw_eeg_sha256` (never raw biometric waveforms by default) into `VERITAS-STREAM-V1` with `UNVERIFIED` epistemic framing; AVS synthesizer (`avs_mind_machine.py`) keeps 19.2 kHz AudioStrobe photic carrier OFF by default and fails closed with `PhotosensitiveSafetyError` without explicit photosensitive-epilepsy acknowledgment. |
| **Executable Signatures** | `veritas_capability_v1` + BIP-340 Adaptor + BIP-341 Taproot MAST | Combines semantic intent + bounded non-Turing predicate AST (zero `eval`, max depth 16, max 128 nodes) + BIP-340 / hybrid PQC signature (`executable_capability.py`), native `libsecp256k1` BIP-340 Schnorr Adaptor Signatures (`adaptor_schnorr.py`) for atomic witness-locked execution/extraction, and BIP-341 Taproot MAST commitments (`taproot_mast.py`, `0 B` on-chain key-path footprint). |
| **Domain Model Pack & Gate** | `veritas_domain_model_pack_v1` | Packages local GGUF/safetensors/LoRA/prompt model directories into frozen manifests + signed bundles + `veritas_capability_v1` launch mandates + optional Taproot MAST (`domain_model_pack.py`); `DomainModelGate.verify_and_arm()` re-hashes weights fail-closed and logs to `FlightRecorder` before arming (conferring publisher accountability, never infallibility or post-load RAM/GPU TOCTOU immunity). |
| **Notary-First Default** | Hardware Wallet / Air-Gap Default | `notary_first_mode=True`, `hot_wallet_opt_in=False`, `dual_wallet_allow_soft_sign=False` by default so hot BIP-39 software signing requires explicit user opt-in. |
| **Layer 1 Provenance Core (`veritas-lite`)** | BIP-340 + FIPS 205 / FIPS 204 + RFC 8785 JCS | Delegates bundle signing (`veritas/bundle-sig/v1` and hybrid `v2`), strict JSON parsing (rejecting duplicate keys, `NaN`, `-0.0`), and `CHECK-V1` auditing to `veritas-lite>=1.2.2,<2.0.0`. Supports `SLH-DSA-SHA2-128s` (FIPS 205) and, on `veritas-lite>=1.3.0`, `ML-DSA-87` (FIPS 204 CNSA 2.0) with Base64 case preservation and compact `sha256:` key pinning. |

---

## 3. Core Security Invariants

### 1. Invariant: Zero Plaintext Storage
Under no circumstances are BIP-39 mnemonic phrases, extended private keys (`xprv`), Nostr private keys (`nsec`), or wallet credentials stored in plaintext. Unattended installations leverage host-bound OS keys in `~/.TimechainWidget/.keyfile` protected by POSIX `0600` or Windows NTFS ACL permissions.

### 2. Invariant: Deterministic OP_RETURN Canon
All on-chain commitments follow strict consensus rules:
- Length $\le 75$ bytes: `OP_RETURN` ($0x6a$) $\parallel$ `LEN` $\parallel$ `PAYLOAD`
- Length $76 \dots 80$ bytes: `OP_RETURN` ($0x6a$) $\parallel$ `OP_PUSHDATA1` ($0x4c$) $\parallel$ `LEN` $\parallel$ `PAYLOAD`
- Length $> 80$ bytes: Rejected with `ValueError` to prevent consensus node invalidation.

### 3. Invariant: RPC Transport Isolation & Onion Routing
Basic Auth credentials sent to Bitcoin Core nodes over unencrypted remote HTTP are intercepted and aborted before packet transmission. Remote connections are routed via the Tor SOCKS5 proxy (`127.0.0.1:9050`) to `.onion` endpoints.

### 4. Invariant: Mandatory Pre-Flight Fee & Change Inspection
Before any PSBT packet is dispatched to a hardware wallet via USB (HWI) or displayed as an Air-Gap QR code, the user is presented with a non-bypassable pre-flight dialog explicitly displaying:
- Exact mining fee (in satoshis and sat/vB rate),
- Verified internal change address derived from device account xpub at `m/86'/0'/0'/1/0`.

### 5. Invariant: Duress / Panic Zeroization
Entering a configured Duress PIN/passphrase instantly wipes all active cryptographic keys from RAM, clears cache files, and presents a decoy empty profile.

### 6. Invariant: Append-Only Signed Audit Trail
Every on-chain broadcast and timestamp seal is committed to an immutable append-only audit trail (`audit_trail.py`), cryptographically hashed and linked to prevent historical log tampering.

### 7. Invariant: Dual-Chain Key Path
L1-A ticker is XBT (BLAKE2b, Bitcoin Knots, header v2 from height 961640, explorer mempool.guide, `datacarrier=0`, optional `XBT-P2C-v1` BIP-341 Taproot Silent Commitment with `0 B` on-chain data). L1-B ticker is BTC (SHA-256d, Bitcoin Core, mempool.space). They can share a BIP-86 key path `m/86'/0'/0'`. They do not share a UTXO set. A spend that does not set `SIGHASH_UNIFIED` (`0x21`) can be replayed onto the other chain when the coins exist on both. Knots and Shrike (`github.com/privkeyio/shrike`) opt into that sighash. A leaked key is shared; the balances are not. `generate_dual_seal_id()` binds the two reported tips into one seal id. A node compromise on one URL does not create coins on the other.

Full rationale: [`doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md`](doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md)

### 8. Invariant: Symmetric Hybrid Verifier Pinning & Epistemic Boundary (`veritas-lite` Parity)
- **Key-domain isolation:** Notary signing keys use untweaked `m/8374'` (`bip340-untweaked-xonly`); Taproot wallet keys (`m/86'`) are rejected fail-closed by `NotaryController.load_key_file()`.
- **Symmetric `UNPINNED_VERIFIER` fail-closed CLI:** `veritas_ai_verify` and `veritas_check` CLIs reject `CHALLENGED` / `SETTLED_*` bundles by default unless caller-supplied `--expected-verifier-pubkey` allowlists are pinned (or `--allow-unpinned-verifiers` is passed). Under `--require-pqc` / PQC pinning, BOTH classical (`--expected-verifier-pubkey`) AND post-quantum (`--expected-verifier-pqc-pubkey`) verifier allowlists are required symmetrically so a compromised lattice or classical primitive alone cannot forge a hybrid settlement.
- **Formal verification scope boundary:** The companion `veritas-lite` Lean 4 model verifies core state-machine and protocol invariants (`45` constructive theorems in `v1.2.2`; `78` constructive theorems in `v1.3.0`, `0 sorry`, `0 Classical.choice`, zero Mathlib), while runtime JSON/FFI/OS `fsync`/CPython memory zeroization remain outside the Lean 4 model and are covered by runtime tests and OS controls. Proof-of-Work anchors prove commitment irreversibility (`M_irreversibility`) only — never semantic truth (`dM_verifiability / dM_irreversibility = 0`).

---

## 4. Responsible Vulnerability Disclosure

If you discover a potential cryptographic or implementation vulnerability in the Veritas Timechain Suite, please submit a responsible disclosure report to:

* **Security Team:** `security@veritas-protocol.org`
* **Web:** https://veritas-protocol.network

Please allow up to 48 hours for acknowledgment and an initial risk assessment before any public disclosure.

Public mempool endpoints (L1-A: mempool.guide / L1-B: mempool.space) are a convenience telemetry path. Full sovereignty requires your own Bitcoin node. The market-price HUD is off by default.
