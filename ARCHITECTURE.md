# System Architecture & Cryptographic Engineering Blueprint
## Veritas Timechain Suite (v21.7.0 Sovereign Edition)

```
                     ┌─────────────────────────────────────────────────────────┐
                     │            VERITAS TIMECHAIN SUITE (v21.7.0)            │
                     │       Sovereign Cryptographic Desktop & Epistemic Node  │
                     └────────────────────────────┬────────────────────────────┘
                                                  │
          ┌───────────────────────────────────────┼───────────────────────────────────────┐
          │                                       │                                       │
┌─────────▼─────────┐                   ┌─────────▼─────────┐                   ┌─────────▼─────────┐
│     LAYER 1       │                   │      LAYER 2      │                   │      LAYER 3      │
│  Bitcoin L1 Node  │                   │  OpenTimestamps   │                   │    Veritas ASMP   │
│  Taproot (BIP-86) │                   │  & RFC 3161 TSA   │                   │  Epistemic Anchor │
│  Schnorr Signer   │                   │  Merkle Proofs    │                   │  Seal Generator   │
└─────────┬─────────┘                   └─────────┬─────────┘                   └─────────┬─────────┘
          │                                       │                                       │
          └───────────────────────────────────────┼───────────────────────────────────────┘
                                                  │
 ┌────────────────────────────────────────────────▼────────────────────────────────────────────────┐
 │                                   CORE SUBSYSTEMS RUNTIME                                       │
 ├─────────────────────────┬─────────────────────────┬─────────────────────────┬───────────────────┤
 │     Identity Engine     │   Rendering & GPU Lab   │   Sovereign Network     │   Hardware & AirGap│
 │ • BIP-47 PayNym ECDH    │ • 256 GLSL Shaders      │ • Onion Tor Routing     │ • 5-Device HWI USB│
 │ • Nostr (NIP-01/05/42)  │ • 2-Tier Shader Cache   │ • Direct Bitcoin RPC    │ • Multipart AirGap│
 │ • 2-of-3 Taproot Multi  │ • GFX Resolution Scale  │ • Electrum Fallback     │ • Duress Panic    │
 │ • AES-256-GCM Keyring   │ • 100%/75%/50%/35%/Auto │ • Nostr Gossip Health   │ • Append Audit Log│
 └─────────────────────────┴─────────────────────────┴─────────────────────────┴───────────────────┘
```

---

## 1. Multi-Layer Anchoring Architecture & Epistemic Mass Construction

> AI-oriented verifiable data pipeline (PL): [`doc/AI_VERIFIABLE_DATA_PIPELINE.md`](doc/AI_VERIFIABLE_DATA_PIPELINE.md)


The desk records a commitment across three layers that the code actually implements. Proof-of-Work gives an irreversible sequence of public commitments. It does not decide whether the committed sentence is true. Any truth claim stays marked as depending on an external mechanism, the second component of \(\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})\). Constitution: [`PHILOSOPHY.md`](PHILOSOPHY.md). Coefficients and the evidence schema: [`doc/EPISTEMIC_MASS_FORMAL_SPEC.md`](doc/EPISTEMIC_MASS_FORMAL_SPEC.md).

```
+-----------------------------------------------------------------------------------+
| LAYER 3: SEAL IDENTIFIER + EPISTEMIC-MASS PAIR (not a truth oracle)            |
| 64-bit truncation is an identifier. Canonical L3 id is the full digest.          |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| LAYER 2: MULTI-CALENDAR OPENTIMESTAMPS & RFC 3161 (Merkle Trees)                 |
| - Distributed OTS Bitcoin calendar aggregation                                    |
| - ASN.1 DER MessageImprint qualified RFC 3161 timestamp tokens                    |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| LAYER 1: BITCOIN ON-CHAIN CONSENSUS (BIP-340 / BIP-341 / BIP-86)                  |
| - Untweaked key-path spend: m/86'/0'/0'/0/0                                       |
| - Canonical OP_RETURN script commitment (<= 80 bytes)                             |
| - Mass field fidelity_bond_sats (an ordering-index input, not a slashing script) |
+-----------------------------------------------------------------------------------+
```

### Dual Bitcoin Layers — Symbiotic Chain Architecture (both are Bitcoin)

Veritas treats **two layers of Bitcoin** as one timechain — a symbiotic organism, not a fork:

| Layer | Name in HUD | Consensus / payload | Default mempool |
|---|---|---|---|
| **L1-A** | XBT | Money policy. `datacarrier=0`, no `OP_RETURN` (optional BIP-341 Taproot Silent Commitment `XBT-P2C-v1`: `0 B` on-chain data, `Q = P + H_TapTweak(x(P) \|\| c)·G`). Header hash, when this tree hashes a 164-byte header, is Knots v2: tagged SHA-256, two BLAKE2b-256 passes, and an XOR mask (`electrum_client.blake2b_v2_header_hash`). It is not a plain BLAKE2b of the 164-byte header. Reference notes name Bitcoin Knots and the Shrike wallet for `SIGHASH_UNIFIED` (`0x21`). | `https://mempool.guide` |
| **L1-B** | BTC (SHA-256d) | Data policy. Short `OP_RETURN` witness, 1..80 bytes of data, script at most 83 bytes. The chain does not carry the file. | `https://mempool.space` |

**Key architectural axioms:**

1. **Shared Identity — One Seed, Both Chains:** A single BIP-39 mnemonic seed generates identical BIP-86 Taproot keys (`m/86'/0'/0'`) and identical `bc1p...` addresses on both chains. The key derivation layer operates *below* the consensus divergence. See `derivation_paths.py` for canonical paths.

2. **One key, separate post-split balances.** The UTXO rule is: wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale. History before the split is shared. Outputs created after the split are separate balances on XBT and on BTC under the same key. A spend on one rail does not move the other rail's post-split coins. There is no exchange between the rails. Mandatory replay protection is omitted because it would divorce that one key into two assets. A pure value transaction can be valid on both rails when the coins exist there. A transaction with arbitrary data is rejected by the money policy and can be accepted as a short witness on the data rail.

3. **Natural policy split & zero-data Taproot Silent Commitment (`XBT-P2C-v1`).** XBT mempool policy is `datacarrier=0` (no `OP_RETURN`). Arbitrary data stays off L1-A; when a commitment is bound on XBT, `XBT-P2C-v1` commits via a standard BIP-341 Taproot key tweak (`Q = P + H_TapTweak(x(P) || c)·G`, `scriptPubKey = OP_1 <32B x(Q)>`, `0 B` on-chain data, `PSBT_IN_TAP_MERKLE_ROOT = 0x18`), indistinguishable from a normal Taproot payment. BTC carries the short hash witness. Separation is the mempool policy, not a second coin and not a bridge.

4. **Dual-tip identifier.** `veritas_engine.generate_dual_seal_id()` and `generate_dual_blake2b_seal_id()` fold the two reported tips into one identifier. The 64-bit form (`0x` plus 16 hex) is a truncated digest used to find a commitment. It is not Sybil resistance, and it does not prove that the two chains agree. Comparing that digest with an already trusted header is a constant-time comparison. Trusting the header takes the chain or SPV.

5. **Symbiotic Roles:** Chain A ("Kość" / Bone) provides pure monetary structure. Chain B ("Organ") provides data-bearing functionality (OP_RETURN, OTS, PSBT). Neither is complete without the other — like mitochondria within a eukaryotic cell.

> 📖 **Full technical documentation:** [`doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md`](doc/DUAL_CHAIN_IDENTITY_ARCHITECTURE.md) — covers seed-to-wallet derivation, replay protection philosophy, symbiotic design patterns, and future ZK anchoring scenarios.

Public mempools stay available as telemetry. **Full sovereignty is only with your own nodes.** The HUD shows an educational line when telemetry comes from a public explorer. Market price/fees are hidden unless the operator enables the market layer (proof > price).

### Layer 1: Bitcoin On-Chain Consensus
* **BIP-86 Key Derivation:** Derives internal keys deterministically at derivation path `m/86'/0'/0'/0/0` with empty tweak tree for pure key-path spending.
* **BIP-340 / BIP-341 Taproot Signatures:** Produces 64-byte Schnorr signatures over sighash computed according to the BIP-341 standard.
* **Canonical `OP_RETURN` Payload:** Standardized in `veritas_engine.build_op_return_script` with strict payload length checking:
  $$\text{Payload} \le 75\text{ B} \implies 0x6a \parallel \text{LEN} \parallel \text{DATA}$$
  $$76 \le \text{Payload} \le 80\text{ B} \implies 0x6a \parallel 0x4c \parallel \text{LEN} \parallel \text{DATA}$$
  $$\text{Payload} > 80\text{ B} \implies \text{Strict Exception (\texttt{ValueError})}$$

### Layer 2: OpenTimestamps & RFC 3161 Qualified Timestamps
* **OTS Multi-Calendar Submissions:** Generates timestamp proofs anchored across distributed Bitcoin calendar servers (`alice.btc.calendar.opentimestamps.org`, `bob.btc.calendar.opentimestamps.org`, etc.).
* **Native RFC 3161 Implementation:** Constructs ASN.1 DER `TimeStampReq` structures directly in Python without dependency on external OpenSSL CLI binaries.
* **Verification Engine:** Cryptographically validates block attestations and Merkle tree branches against Bitcoin block headers.

### Layer 3: Seal identifier and the epistemic-mass pair
* **Identifier, not a Sybil defense.** `veritas_engine.generate_deterministic_seal_id` returns `0x` plus the first 16 hex characters of SHA-256 over `blockheight:hash:glyph:tag` (64 bits). `generate_blake2b_seal_id` is the full BLAKE2b-256 identifier (`blake2b_` plus 64 hex) over the same kind of preimage. Truncation names the commitment. It does not resist Sybil creation of keys. \(O(1)\) here means comparing a digest with a header that is already trusted. Trusting the header takes the chain or SPV.
* **Schnorr attests a key.** BIP-340 on a bundle signs the content hash. It is not chain consensus. Chain consensus is the Proof-of-Work history the witness points at.
* **Fidelity bond is a field.** In the mass calculation the bond is `fidelity_bond_sats` passed into `veritas_engine.compute_irreversibility_mass`. It raises \(M_{\text{irreversibility}}\) only. It is not a slashing script. `compute_voicepower` is a separate governance score and does not set \(M_{\text{verifiability}}\).

**Epistemic Exlibris (modus operandi):** The seal path is a Bitcoin *exlibris* — these bytes, this hash, this key, this anchor — without DRM and without a custodial Veritas server. Philosophy: [`PHILOSOPHY.md`](PHILOSOPHY.md) §6. Spec: [`doc/EXLIBRIS_BITCOIN.md`](doc/EXLIBRIS_BITCOIN.md).

### Operational irreversibility (`IRREVERSIBILITY_PARAMS_V1`)

`veritas_engine.compute_irreversibility_mass` implements the ordering index. Arguments `confirmations_btc` and `confirmations_xbt` (legacy read alias `confirmations_xtb`) are already \(\Delta h = \max(0, h_{\text{tip}} - h_{\text{anchor}})\). When both an anchor height and a tip height are passed, the function uses that difference and floors it at zero. `veritas_ai_bundle.build_epistemic_mass_section` is what converts a Bitcoin Core RPC `l1.confirmations` count, which includes the anchor block, down to \(\Delta h\) before the call. The design constants live in `veritas_engine.IRREVERSIBILITY_PARAMS_V1` (`params_version = "irreversibility_params_v1"`): \(\gamma(1) = 1.50\), \(\gamma(0) = 1.00\), fee weight \(0.25\) over \(1000\) sats, bond weight \(1.50\) over \(100\,000\) sats. They are not derived from consensus or from an attack model. **Wynik jest indeksem porządkującym, a nie jednostką fizyczną.**

$$M_{\text{irreversibility}}\bigl(\Delta h_B, \Delta h_A, \mathbb{I}_{\text{dual}}, F_{\text{sats}}, B_{\text{sats}}\bigr) = \gamma_{\text{rail}}\bigl(\mathbb{I}_{\text{dual}}\bigr) \cdot \Bigl( W_{\text{depth}}\bigl(\Delta h_B, \Delta h_A, \mathbb{I}_{\text{dual}}\bigr) + W_{\text{fee}}\bigl(F_{\text{sats}}\bigr) + W_{\text{bond}}\bigl(B_{\text{sats}}\bigr) \Bigr)$$

$$W_{\text{depth}} = \ln\bigl(1 + \Delta h_B\bigr) + \mathbb{I}_{\text{dual}} \cdot \ln\bigl(1 + \Delta h_A\bigr)$$

$$W_{\text{fee}} = 0.25 \cdot \ln\left(1 + \frac{F_{\text{sats}}}{1000}\right)$$

$$W_{\text{bond}} = 1.50 \cdot \ln\left(1 + \frac{B_{\text{sats}}}{100\,000}\right)$$

\(\gamma_{\text{rail}}(1) = 1.50\) when `dual_rail_final` is set (both rails paid from separate post-split balances). \(\gamma_{\text{rail}}(0) = 1.00\) otherwise. A single XBT anchor with \(\Delta h_B = 0\) still contributes \(\ln(1 + \Delta h_A)\). The logarithmic scale tracks the exponential drop in deep-reorg probability and keeps one capital outlay from replacing accumulated work. Canonical write-up, including the partial derivatives: [`doc/EPISTEMIC_MASS_FORMAL_SPEC.md`](doc/EPISTEMIC_MASS_FORMAL_SPEC.md).

### `verifiability_evidence` v1 and `veritas_ai_bundle_v1`

`veritas_ai_bundle.build_ai_bundle` writes schema `veritas_ai_bundle_v1`. `content_sha256` is the file. `content_blake2b` sits beside it. The schema has no fields for weights, a prompt, or a benchmark. `build_epistemic_mass_section` calls `veritas_engine.compute_epistemic_mass` and stores the pair under `epistemic_mass`. Default state is `UNVERIFIED`, with the notice that a PoW anchor proves commitment irreversibility only.

`veritas_engine.validate_verifiability_evidence` is the fail-closed filter:

* `CHALLENGED` needs a 64-hex `challenge_txid` or a `counter_seal_id`, a 64-hex `challenger_pubkey`, and a 128-hex `challenger_sig` or `challenge_bond_sats > 0`.
* `SETTLED_BY_ORACLE` needs `mechanism` in `{bitvm_fraud_proof, multiparty_witness_quorum, level0_bonded_oracle}`, a 64-hex `evidence_ref`, a 64-hex `resolution_hash`, and at least one `verifier_pubkeys` entry different from the claimant (`M ≥ 2` independent keys for the quorum class).
* `SETTLED_BY_CONSENSUS` needs `mechanism = voice_power_kuhnian_window`, a 64-hex `evidence_ref`, `window_blocks ≥ 144`, and at least two `quorum_pubkeys` different from the claimant.

**Anti-Self-Certification** rejects the transition when the author is the only verifier. The schema does not authorize verifiers and does not prevent collusion among other parties. Settled reports carry `trust_boundary` from `EXTERNAL_TRUST_NOTICE`: the state depends on the named external mechanism.

`veritas_ai_verify.py` recomputes hashes from `--content`, checks the bundle shape, and can require a Schnorr signature (`--require-signature`), a dual-rail final section (`--require-dual-rail-final`), or a canonical mass section (`--require-canonical-mass`). A bundle without that section is `LEGACY_NONCANONICAL`. The flag turns that status into `FAIL`. The verifier does not download headers and does not prove that a txid sits in a block. `veritas_ai_receipt.py` writes the same structure as Markdown. `veritas_check.py` accepts one JSON path (profile `CHECK-V1`) and prints `zgodne` or `niezgodne`. A scalar presented as truth is `SCALAR_TRUTH`.

`validate_dual_rail_final_l1` accepts this shape. The two txids are examples of width, not mined transactions. `vout` and `confirmations` travel with the record. That function does not gate them. It does gate distinct 64-hex txids, `sighash`, `fee_sats > 0`, a canonical `OP_RETURN` script on BTC, and `datacarrier: 0` with no `op_return` field on XBT (plus offline verification of optional `p2c` BIP-341 Taproot Silent Commitment). Legacy `xtb_protect` remains readable as an alias when `xbt_protect` is absent.

```json
{
  "intent": "final_version_dual_rail",
  "rail": "both_independent_utxo",
  "btc_notary": {
    "txid": "1111111111111111111111111111111111111111111111111111111111111111",
    "vout": 0,
    "confirmations": 1,
    "fee_sats": 2121,
    "sighash": "0x00",
    "op_return_hex": "6a0456545301"
  },
  "xbt_protect": {
    "txid": "2222222222222222222222222222222222222222222222222222222222222222",
    "vout": 0,
    "confirmations": 1,
    "fee_sats": 2121,
    "sighash": "0x21",
    "datacarrier": 0
  }
}
```

`6a0456545301` is `OP_RETURN`, a direct push of 4 bytes, and the payload `VTS` plus the byte `0x01`. Data stays at most 80 bytes. The script stays at most 83 bytes.

`crypto_core.sign_schnorr(privkey, message)` signs `SHA-256(message)`. `crypto_core.sign_schnorr_digest(privkey, digest32)` signs the raw 32 bytes and does not hash them again. `VeritasAuditTrail` uses the digest function for scheme `veritas/audit-trail/v1`. The same split lives in `signature_utils.py` on the desktop tree.

`veritas_engine.format_epistemic_mass_hud` prints the pair on one line, for example `M_E: IRREV=<score> | VERIF=UNVERIFIED [PoW ≠ Truth]`, and for a settled state appends `[depends on external mechanism: <mechanism>]`.

### Iteration loop and the notary desk

`veritas_iteration_loop.py` has no argument parser. `advance` seals the next local step against the parent `rolling_hash` (64 zero hex on an empty sequence). The step carries a non-empty `hypothesis` and `falsifier` and three SHA-256 hex fields. `rolling_hash` is SHA-256 of the canonical seal bytes. Verifiability inside the seal stays `UNVERIFIED`. `transition_verifiability` refuses the author the settled states. `kdf_note` is the constant `not-a-stream-key`. The loop does not derive keys and does not broadcast a transaction. An L1 anchor remains a separate notary or bundle act.

`qt_dialogs.VeritasNotaryDeskDialog` hashes each file (SHA-256 and BLAKE2b-256), builds a local identifier, and can write an OpenTimestamps file when the operator asks and a calendar answers. The batch does not broadcast. The seal clock in that batch is the machine clock until an anchor exists.

### Tip source order

`APIFetchThread` in `timechain_app_qt.py` asks, in order:

1. The operator's own node, when `use_custom_node` is set (`node_engine`).
2. The operator's Electrum server, when `use_electrum_fallback` is set (`electrum_client`, default host localhost). Chain B uses `use_custom_node_b`, then `use_electrum_b_fallback`.
3. A public explorer, only when `timestamp_engine.public_chain_apis_allowed` returns true. `allow_public_mempool_telemetry` set to true allows it. With the flag false, public explorers are refused after sovereignty cutover and still allowed before that cutover. Default config URLs are `chain_a_mempool_url` = `https://mempool.guide` and `chain_b_mempool_url` = `https://mempool.space`. The HUD icon at the height line is `node`, `electrum`, or `public-api`.

`ConfigManager._migrate_public_mempool_telemetry_default` (comment `MIGRATE_PUBLIC_MEMPOOL_TELEMETRY_2026_09_20`) runs on load. If `allow_public_mempool_telemetry` is false and `use_custom_node` is false, it sets the flag true and writes `_migrated_allow_public_mempool_telemetry`. The constructor then saves when the marker is set and the flag is true. A later false without an own node is flipped again on the next load. External pool notes that name `b.pyblock.xyz:8443`, Bitcoin Knots, the Shrike wallet, or PyBLØCK describe other software. They are not modules of this tree.

---

## 2. Multimodal Identity & Zero-Trust Keyring

```
                           BIP-39 12/24 Word Seed
                           (PBKDF2-HMAC-SHA512 → 64 bytes)
                                     │
                          BIP-32 Master HDKey (secp256k1)
                                     │
           ┌─────────────────────────┼─────────────────────────┐
           │                         │                         │
     m/47'/0'/0'              m/44'/1237'/0'/0/0          m/86'/0'/0'/0/0
           │                         │                         │
     BIP-47 PayNym             Nostr Identity          Taproot Fidelity
   Reusable Payment Code        npub / nsec            bc1p... P2TR Key
   (P2P ECDH Channel)         Schnorr Events           BIP-340 Signatures
           │                         │                         │
           │                         │                    ┌────┴────┐
           │                         │                    │         │
           │                         │              Chain A    Chain B
           │                         │              Blake2b    Core
           │                         │              (L1-A)     (L1-B)
           │                         │                    │         │
           └─── CHAIN-AGNOSTIC ──────┴── SAME KEY ────────┴─────────┘
                All derived keys operate identically on both chains.
                No chain-specific derivation. One seed = one identity.
                Post-split balances stay separate. There is no exchange.
```
The diagram is BIP-39 seed derivation: PBKDF2-HMAC-SHA512 to 64 bytes, then BIP-32. It is not the vault. The vault passphrase in this tree is a scrypt hash (`duress_lock.py`). Identity-backup encryption in `identity_engine.encrypt_backup_payload` uses PBKDF2-HMAC-SHA256 at 600000 iterations and AES-256-GCM. Config secrets use a Fernet key file.

### Identity Subsystems:
1. **BIP-47 PayNym Engine:** Establishes sovereign, reusable payment channels without address reuse using Diffie-Hellman Key Exchange over secp256k1.
2. **Nostr P2P Gossip & NIP-05:** Operates native NIP-01 Schnorr event signing, custom AES-256-GCM authenticated payload encryption (kinds 30079–30081), NIP-05 DNS domain identity verification (`nip05_engine.py`), and decentralized seal gossip.
3. **2-of-3 Multisig Engine (`multisig_engine.py`):** Enables quorum-based threshold identity and multisig transaction orchestration across hardware and software keys.
4. **Watch-Only Mode:** Complete cryptographic isolation allowing viewing of balances, incoming events, and seals without private keys in memory.
5. **Duress / Panic PIN:** Secondary decoy profile support with instant zeroization of active memory upon duress passphrase entry.

---

## 3. Sovereign Networking & Transport Topology

Veritas implements a strict **Fail-Closed Sovereign Network Hierarchy**:

```
[ Application Request (RPC / Relay / Timestamp) ]
                       │
                       ▼
          [ Tor Engine (tor_engine.py) ]
          • SOCKS5 Proxy (127.0.0.1:9050 / 9150)
          • Automatic Onion Routing for .onion and Remote APIs
                       │
       ┌───────────────┼───────────────┐
       ▼               ▼               ▼
[ Bitcoin Core RPC ] [ Electrum Client ] [ Nostr Relay Pool ]
• Direct Local/Tor   • TLS / SOCKS5      • Latency Ping Panel
• Zero-Third-Party   • Merkle Verifier   • Health Status Matrix
• mempool / mining   • Fallback Node     • Seal Search Engine
```

* **Tor Engine (`tor_engine.py`):** Provides transparent SOCKS5 socket monkey-patching and connection pooling, ensuring IP address anonymity across all network requests.
* **Bitcoin Core Node RPC (`node_engine.py`):** Communicates directly with local or remote `bitcoind` instances via JSON-RPC, enforcing TLS on remote endpoints.
* **Electrum Protocol Fallback (`electrum_client.py`):** High-speed secondary verification engine providing SPV proof verification without running a 600 GB full node.
* **Nostr Health Matrix (`nostr_gossip.py`):** Continuous background latency measurements, connection health scoring, and automatic dead-relay pruning.

---

## 4. 256 GLSL Shader Engine & GPU Pipeline

The GPU visualization engine in `shader_visualizer.py`, `shader_presets.py`, and `gpu_engine.py` delivers 256 raymarching presets across 16 thematic categories:

```
[ Preset Registry (256 Presets across 16 Categories) ]
                       │
                       ▼
          [ Lazy Shader Loader ]
          • Compiles GLSL on-demand when preset is activated
          • Zero startup delay (< 50 ms initial app launch)
                       │
                       ▼
       [ 2-Tier Shader Cache (shader_cache.py) ]
       • Level 1: In-Memory QOpenGLShaderProgram Dictionary
       • Level 2: SHA256-Keyed Disk Binary Cache
                       │
                       ▼
    [ GPU Tier Degradation Guard (gpu_engine.py) ]
    • Tier 1 (High-End): Full Raymarching 128 Steps, Volumetric Fog
    • Tier 2 (Mid-Range): 64 Steps, Adaptive Dithering
    • Tier 3 (Integrated/Legacy): 32 Steps, 2D Glass Fallback
```

### 16 Preset Categories (256 Total):
1. **Sacred Geometry** (Metatron, Merkabah, Flower of Life, Celtic Knot...)
2. **Cyberpunk & Matrix** (Digital Rain, Neon Grid, Cyberspace Highway...)
3. **Cosmic & Astronomy** (Event Horizon, Supernova, Pulsar Beam...)
4. **Quantum & Physics** (Schrodinger Field, Quantum Foam, Higgs Wave...)
5. **Timechain & Genesis** (Halving Clock, Genesis Block, Mempool Tesseract...)
6. **Abstract & Mathematics** (Mandelbulb 3D, Julia Quaternion, Calabi-Yau...)
7. **Bioluminescence & Nature** (Deep Sea Jellyfish, Aurora Borealis...)
8. **Audio Reactive Spectrograms** (FFT Waterfall, Resonant Ring, Harmonic Tube...)
9. **Monolithic & Architecture** (Brutalist Cube, Obelisk of Satoshi...)
10. **Fluid Dynamics & Smoke** (Navier-Stokes Curl, Plasma Vortex...)
11. **Retrowave & Synthwave** (Outrun Sun, Neon Sunset, Wireframe Grid...)
12. **Cryptographic Primitives** (SHA-256 Bit Mixer, Merkle Forest, Schnorr Curve...)
13. **Temporal Waves & Clocks** (Relativistic Time Dilation, Chronos Spiral...)
14. **Sacred Alchemy** (Philosopher's Stone, Ouroboros Flame...)
15. **Holographic HUD** (Tactical Orbit, Orbital Scanner, Telemetry Grid...)
16. **Minimalist Zen** (Enso Circle, Monochromatic Void, Sine Horizon...)

---

## 5. Hardware Security & Air-Gap QR Subsystem

```
                    ┌────────────────────────────┐
                    │    PSBT Generator Engine   │
                    └─────────────┬──────────────┘
                                  │
                  ┌───────────────┴───────────────┐
                  ▼                               ▼
       ┌─────────────────────┐         ┌─────────────────────┐
       │   HWI USB Engine    │         │  Air-Gap QR Engine  │
       │   (hwi_engine.py)   │         │   (airgap_qr.py)    │
       ├─────────────────────┤         ├─────────────────────┤
       │ • Coldcard          │         │ • Chunked QR p{i}/N │
       │ • Trezor One/T/Safe │         │ • Base64 PSBT Split │
       │ • BitBox02          │         │ • Multi-Frame QR    │
       │ • Ledger Nano S/X   │         │ • Zero Radio RF     │
       │ • Blockstream Jade  │         │ • Camera Scanner    │
       └─────────────────────┘         └─────────────────────┘
```

* **HWI Engine (`hwi_engine.py`):** Unified hardware abstraction supporting 5 major hardware wallet families. Enforces pre-flight inspection of mining fees and change addresses before USB dispatch.
* **Air-Gap Sequential Chunked QR & Camera/Image Scanner (`airgap_qr.py`):** Multi-frame sequential base64 PSBT QR encoder/decoder (`p{i}of{N}` format) with PIL/QPixmap rendering, fail-closed `AirGapQRFrameCollector`, payload classifier (PSBT / Veritas receipts / `sha256:` pins), and optional OpenCV live camera or image QR scanning (`CameraQRScanner`, `decode_qr_from_image_file`) for offline workflows. *(Note: full BC-UR CBOR + Luby Transform fountain codes remain a planned roadmap item.)*
* **Immutable Audit Trail (`audit_trail.py`):** Append-only, cryptographically hashed and signed transaction journal recording all on-chain broadcasts.
* **Live Camera, Sensor & BCI Stream Capture (`live_capture.py`, `bci_adapter.py`, `entropy_engine.py`):** Optional `LiveSealedCaptureSession` seals webcam frames, external Serial/JSONL telemetry, or BrainFlow EEG/BCI spectral summaries (with a pure-NumPy synthetic fallback and privacy-first `raw_eeg_sha256` instead of raw biometric waveforms) into EOS-closed `VERITAS-STREAM-V1` streams with optional 0-disk RAM ring-buffer, Time-Sandwich (`anchor_after_block_hash`), and explicit `ANALOG_HOLE_NOTICE` / `BCI_EPISTEMIC_NOTICE` (`UNVERIFIED` by default). Camera CMOS differential noise (`harvest_camera_entropy_seed`) is strictly auxiliary entropy mixed with 64 B OS CSPRNG via HKDF-SHA512, wiped from RAM immediately, and never saved to disk.
* **Mind Machine AVS Synthesizer (`avs_mind_machine.py`):** Optional binaural, isochronic, and hybrid audio entrainment engine (with closed-loop BCI target calculation and WAV export). The 19.2 kHz AudioStrobe photic LED carrier is OFF by default and fails closed (`PhotosensitiveSafetyError`) without explicit photosensitive-epilepsy acknowledgment.
* **Executable Signatures & Accountable Domain Model Packs (`adaptor_schnorr.py`, `taproot_mast.py`, `executable_capability.py`, `domain_model_pack.py`):** Combines native `libsecp256k1` BIP-340 Schnorr Adaptor Signatures (atomic witness-locked execution and extraction), BIP-341 Taproot MAST commitments (`0 B` on-chain key-path footprint), bounded non-Turing `veritas_capability_v1` predicate AST policies (zero `eval`, max depth 16, max 128 nodes, fail-closed `CapabilityEnforcer`), and `veritas_domain_model_pack_v1` model packaging with `DomainModelGate.verify_and_arm()` pre-launch verification and signed `FlightRecorder` logging (conferring publisher accountability, never model infallibility or post-load RAM/GPU TOCTOU immunity).

---

## 6. Windows 11 Desktop Architecture & Build Pipeline

```
[ run.py / timechain_app_qt.py ]
  ├── Windows 11 AppUserModelID ("veritas.timechain.widget.21.5")
  ├── High-DPI PassThrough Scaling (QApplication.setHighDpiScaleFactorRoundingPolicy)
  ├── Desktop OpenGL 60 FPS Compositor with 8-bit Alpha Buffer
  └── Multi-Monitor Coordinate Translation Engine
```

### Packaging & Executable Compilation:
* **`timechain.spec`**: Single-command PyInstaller specification bundling all 68 native modules, hidden imports, dynamic DLLs, and multi-size Windows icon resources (`celtic_knot.ico`).
* **`build_windows_exe.bat`**: Automated 6-stage Windows batch compiler featuring multi-version Python detection (3.12, 3.11, 3.10), venv creation, Cargo/Maturin compilation for Rust PyO3, and final binary validation.
* **`build_windows_exe.ps1`**: Modern PowerShell 7 automation script with colorized telemetry.

---

## 7. Continuous Integration & Quality Assurance Matrix

```
[ GitHub Actions CI Pipeline (.github/workflows/ci.yml) ]
  ├── Static Syntax & Bytecode Compilation: `python -m py_compile *.py`
  ├── Preset Registry Invariants: Assert 256 Presets, 16 Categories, Strict Numbering
  ├── Constant-Time Crypto Tests: `test_constant_time.py` (Mempool & Key Comparison)
  ├── Cryptographic Test Vectors: BIP-340 Schnorr, BIP-86 Taproot, BIP-47 PayNym
  ├── Hardware Wallet Regression: `test_hwi_regression.py` (5-Device Mock Matrix)
  ├── Multi-Binding Qt Matrix: PyQt5 / PyQt6 / PySide6 Compatibility Verification
  └── Unit and integration tests: pytest in this tree, plus `cargo test` for `crates/veritas_core`
```
