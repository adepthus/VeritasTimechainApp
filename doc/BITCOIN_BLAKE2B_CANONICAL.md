# Bitcoin Blake2b (XBT) — specyfikacja kanoniczna w Veritas Timechain Suite

**Status:** opis stanu kodu (`v21.7.0`). Zasada nadrzędna: *opis ≠ norma* — źródłem prawdy jest kod; ten dokument tylko go streszcza i wskazuje, gdzie czego szukać.

**Oznaczenia:**
- **[KOD]** — twierdzenie sprawdzone w źródle (podany plik / symbol).
- **[DOC]** — twierdzenie przejęte z istniejącej dokumentacji repo, niesprawdzalne w kodzie tej aplikacji (np. parametry węzła Knots).
- **[NIEZWERYFIKOWANE]** — brak potwierdzenia w kodzie i w dokumentach; traktuj jako hipotezę.

---

## 1. Model: dwa narządy jednego organizmu, nie dwa coiny

| | L1-A | L1-B |
|---|---|---|
| Ticker / nazwa w UI | **XBT** — „XBT (Blake2b)” | **BTC** — „BTC (SHA-256d)” |
| Rola w Veritas | szyna pieniądza (UTXO, `0 B` danych on-chain; opcjonalny cichy commitment Taproot `XBT-P2C-v1`) | szyna danych i kotwic (`OP_RETURN`, OTS) |
| Polityka danych | `datacarrier=0` — tx z `OP_RETURN` odrzucana | `OP_RETURN` dozwolony (≤ 80 B danych) |
| Węzeł referencyjny | Bitcoin Knots `v29.4.1.knots20260508` **[DOC]** | Bitcoin Core **[DOC]** |
| Domyślny eksplorator | `https://mempool.guide` **[KOD]** `timechain_config.py` (`chain_a_mempool_url`) | `https://mempool.space` **[KOD]** (`chain_b_mempool_url`) |

- **To nie jest swap ani bridge FX.** Suite nie ma i nie może mieć funkcji wymiany XBT↔BTC, wrapped XBT ani „tokena Veritas” **[DOC]** `doc/AGENT_MEMORY_VERITAS.md` (sekcja FORBIDDEN), `.cursor/skills/veritas-handbook/SKILL.md` §2, §7. UI pyta o **intencję**, nie o wybór forka **[KOD]** `dual_chain_wallet.py` (`DualChainIntent`).
- **Kanoniczna zasada UTXO: „wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale”.** Oba tory używają tej samej ścieżki BIP-86 `m/86'/0'/0'` **[DOC]** `SECURITY.md` (skrypt podpisu: `m/86'/0'/0'/0/0` **[KOD]** `sign_and_broadcast.py` `DERIVATION_PATH`). UTXO powstałe przed rozdziałem łańcuchów (wysokość 961640) istnieją na obu torach, natomiast po rozdziale nowe wyjścia (coinbase, przelane lub odseparowane UTXO) tworzą niezależne salda na L1-A i L1-B — „wyciek klucza jest wspólny, salda nie” **[DOC]** `SECURITY.md`. Sformułowanie „organy nad wspólnym UTXO” dotyczy wyłącznie historii sprzed podziału; dla nowych wyjść po rozdziale obowiązuje ścisła rozdzielność sald pod wspólnym kluczem.
- **Brak obowiązkowej ochrony przed replay.** Zwykła transakcja BIP-341 (sighash `0x00`) jest ważna na obu torach, jeśli wydawane monety istnieją na obu — to cecha modelu, którą preflight każe świadomie potwierdzić (`replay_ack`) w intencji MONEY **[KOD]** `dual_chain_wallet.run_preflight`.
- **Wysokość aktywacji BLAKE2b:** nagłówek v2 (164 B) z BLAKE2b od wysokości **961640** **[DOC]** `README_PL.md`, `SECURITY.md`, komentarz w `timechain_config.py`. Kod Suite nie zawiera tej stałej ani logiki zależnej od wysokości.

---

## 2. Intencje Intent Desk (`dual_chain_wallet.py`) **[KOD]**

| Intencja | Tor (`RailTarget`) | Sighash (`SighashMode`) | Bramki preflight |
|---|---|---|---|
| `RECEIVE` | `NONE` | — | adres `bc1p…` (bech32m) |
| `MONEY` | `BOTH` (Blake2b + Core) | `DEFAULT` (`0x00`) | `replay_ack`; **zakaz** `OP_RETURN` |
| `NOTARY` | `CORE_ONLY` | `DEFAULT` (`0x00`) | payload 1..80 B UTF-8; przycisk broadcastu na Blake2b zablokowany |
| `PROTECT` | `BLAKE2B_ONLY` | `UNIFIED` (`0x21`) | słowo potwierdzenia (domyślnie `CHRONIE`); send-to-self; brak `OP_RETURN` |
| `FINAL` (`WalletIntent.FINAL`) | `DUAL_INDEPENDENT` | `DUAL_FINAL` (`0x00` + `0x21`) | wspólny klucz BIP-86 (`m/86'/0'/0'`); dwa osobne po-podziałowe UTXO/salda (BTC `NOTARY` + XBT `PROTECT`); słowo `OSTATNIA`/`FINAL`; payload 1..80 B |

Eksport PSBT/metadanych (`build_psbt_export_meta`) zawiera `sighash_type`, `sighash_unified_bit`, wybrane wejścia (`pick_coins_for_amount` z `wallet_utxo.py`), resztę, opcjonalną sekcję `xbt_p2c` (`XBT-P2C-v1`, BIP-341 Taproot Silent Commitment: `Q = P + H_TapTweak(x(P) || c)·G`, `5120<Q>`, `PSBT_IN_TAP_MERKLE_ROOT = 0x18`, `0 B` danych on-chain) i listę torów broadcastu. Suite **nie podpisuje** PROTECT samodzielnie — wymaga signera świadomego UNIFIED (Shrike / HWI z firmware Knots) **[KOD]** `build_unified_sighash_note`.

### 2a. „Ostatnia Wersja” (Dual-Rail Finality — podwójny wymóg salda i opłaty na obu szynach) **[KOD]** (`dual_chain_wallet.preflight_final_version`, `veritas_ai_bundle.build_dual_rail_final_l1`, `veritas_ai_verify.validate_dual_rail_final_l1`)

Z faktu, że obowiązuje **wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale**, wynika nadrzędny rytuał dla najwyższej rangi poświadczeń — **„Ostatniej Wersji” (*Final Canonical Version* / *Pieczęć Ostatniej Wersji* / *Dual-Rail Finality*)**:

1. **Tryby pojedynczej szyny (szkice, bieżące notariaty, izolacja monet):**
   - Zwykły zapis dowodowy (`NOTARY`) operuje wyłącznie na szynie **BTC (L1-B)** z `OP_RETURN` (≤ 80 B danych / ≤ 83 B skryptu) i `SIGHASH_DEFAULT (0x00)`.
   - Izolacja czystego pieniądza (`PROTECT`) operuje wyłącznie na szynie **XBT (L1-A)** z `SIGHASH_UNIFIED_ALL (0x21)` i regułą `datacarrier=0` (brak `OP_RETURN`).
2. **Wymóg „Ostatniej Wersji” (zamknięcie kanoniczne / nadpisanie szkicu wersją ostateczną — *Final Seal*):**
   Aby zapieczętować artefakt, wydanie `Veritas Map` lub publikację Exlibris jako **Ostatnią Wersję**, kurator musi **posiadać aktywne, niezależne saldo na obu szynach po rozdziale oraz opłacić obie szyny równolegle tym samym kluczem BIP-86 (`m/86'/0'/0'`, ten sam `bc1p…` / `taproot_xonly`)**:
   - **Na szynie BTC (L1-B, SHA-256d):** transakcja `NOTARY` z wyjściem `OP_RETURN` (do 83 B skryptu, zawierająca skrót/fingerprint pieczęci) opłacona z salda BTC.
   - **Na szynie XBT (L1-A, BLAKE2b, `datacarrier=0`):** równoległa transakcja `PROTECT` (send-to-self z `SIGHASH_UNIFIED_ALL 0x21`, **bez** `OP_RETURN`, opcjonalnie ze zobowiązaniem BIP-341 Taproot Silent Commitment `XBT-P2C-v1` o `0 B` danych on-chain) opłacona z osobnego salda XBT tego samego klucza — stanowiąca czysty dowód kosztu i ciągłości na szynie pieniężnej.
3. **Reprezentacja w pakiecie dowodowym (`veritas_ai_bundle_v1`):**
   Paczka korzysta z istniejących prymitywów podwójnego zakotwiczenia (`veritas_engine.generate_dual_seal_id`, `generate_dual_blake2b_seal_id`, `veritas_ai_bundle.seal_from_proof_dict` **[KOD]**) oraz rozszerza metadane `l1` / `extra.finality`:
   ```json
   {
     "identity": {
       "taproot_xonly": "<64-hex x-only pubkey m/86'/0'/0'>"
     },
     "seal": {
       "seal_id": "0x...",
       "canonical_seal_id": "blake2b_...",
       "height_a": 962100,
       "hash_a": "<64-hex tip XBT BLAKE2b>",
       "height_b": 952038,
       "hash_b": "<64-hex tip BTC SHA-256d>"
     },
     "l1": {
       "intent": "final_version_dual_rail",
       "rail": "both_independent_utxo",
       "btc_notary": {
         "txid": "<txid_l1_b>",
         "sighash": "0x00",
         "op_return_hex": "6a...",
         "fee_sats": 2121
       },
       "xbt_protect": {
         "txid": "<txid_l1_a>",
         "sighash": "0x21",
         "datacarrier": 0,
         "fee_sats": 2121
       }
     }
   }
   ```
4. **Dynamika ekonomiczna bez mostu FX:**
   Mechanizm ten tworzy naturalny popyt użytkowo-notarialny na aktywne utrzymywanie obu narządów przez kuratorów i instytucje B2B — **bez jakiegokolwiek swapu, mostu FX czy drugiego tokena**. Kto posiada tylko jedną szynę, może wystawiać zwykłe notariaty robocze (`NOTARY` na BTC); kto wystawia kanoniczną **Ostatnią Wersję**, dowodzi dysponowania oboma narządami pod jednym kluczem kryptograficznym.

### 2b. Dwuskładnikowa Masa Epistemiczna $\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})$ **[KOD]** (`veritas_engine.compute_epistemic_mass`, `veritas_ai_bundle.build_epistemic_mass_section`, `veritas_ai_verify.validate_epistemic_mass_section`)

Pełna specyfikacja formalna: [`doc/EPISTEMIC_MASS_FORMAL_SPEC.md`](EPISTEMIC_MASS_FORMAL_SPEC.md).

1. **Aksjomaty nadrzędne:**
   - Proof-of-Work daje wyłącznie nieodwracalną sekwencję publicznych zobowiązań; nie rozstrzyga prawdziwości treści.
   - Wcześniejszy blok zwiększa koszt rewizji zobowiązania ($M_{\text{irreversibility}}$), nie zwiększa automatycznie „prawdy” tego zobowiązania.
   - Każde twierdzenie o „prawdzie” musi być jawnie oznaczone jako zależne od zewnętrznego mechanizmu weryfikacji ($M_{\text{verifiability}}$).
2. **Dekompozycja $\mathcal{M}_E \in [0, \infty) \times \{\texttt{UNVERIFIED}, \texttt{CHALLENGED}, \texttt{SETTLED\_BY\_ORACLE}, \texttt{SETTLED\_BY\_CONSENSUS}\}$:**
   - **`m_irreversibility`:** funkcja potwierdzeń (`confirmations_btc`, `confirmations_xbt`, legacy alias `confirmations_xtb`), flagi `dual_rail_final`, opłaty `fee_sats` i kaucji `fidelity_bond_sats`. Rośnie monotonicznie z głębokością PoW, ale nie zawiera żadnej informacji o prawdziwości treści.
   - **`m_verifiability`:** stan zewnętrznej weryfikacji treści. Domyślnie `UNVERIFIED` (z obowiązkowym ostrzeżeniem `UNVERIFIED CONTENT: PoW anchor proves commitment irreversibility only, not semantic truth.`). **Dual-Rail Finality i Fidelity Bond zwiększają wyłącznie `m_irreversibility` i mają zerowy wpływ ($\Delta M_{\text{verifiability}} = 0$) na `m_verifiability`.** Przejście do `SETTLED_BY_ORACLE` lub `SETTLED_BY_CONSENSUS` wymaga niepustych pól `mechanism` i `evidence_ref`.

---

## 3. SIGHASH_UNIFIED: flaga `0x20` a typ `0x21` **[KOD]**

Jedno źródło prawdy — `dual_chain_wallet.py`:

```text
SIGHASH_DEFAULT     = 0x00   # BIP-341, dual-rail
SIGHASH_ALL         = 0x01
SIGHASH_UNIFIED_BIT = 0x20   # flaga UNIFIED (Knots PR #357, doc/unified-sighash.md)
SIGHASH_UNIFIED_ALL = 0x21   # = SIGHASH_ALL | UNIFIED — typ, którym podpisuje portfel Knots
```

- `0x20` to **bit/flaga**, nie samodzielny typ sighash. Dokumenty mówiące „UNIFIED (0x20)” i „portfel podpisuje `0x21`” opisują to samo z dwóch stron.
- Skutek: podpis z UNIFIED nie przechodzi na gałąź bez wsparcia UNIFIED (SHA-256d), więc PROTECT „odcina” monety od replay na Core **[DOC]** `build_unified_sighash_note`, `SECURITY.md`. Sam algorytm skrótu UNIFIED (tagged `UnifiedSighash`) jest zaimplementowany w Knots/Shrike, **nie** w tym repo.
- `sign_and_broadcast.py` podpisuje wyłącznie `SIGHASH_DEFAULT` (`0x00`) i buduje tylko wariant notarialny (`OP_RETURN` + reszta) **[KOD]** (`taproot_sighash`).

---

## 4. OP_RETURN: standard 83 bajtów **[KOD]**

Implementacja w trzech miejscach, identyczna logika: `veritas_engine.build_op_return_script` (kanoniczna), `crates/veritas_core/src/consensus.rs::build_op_return_script` (Rust), fallback w `sign_and_broadcast.py`.

| Długość danych | scriptPubKey | Długość skryptu |
|---|---|---|
| 0 | `6a 00` | 2 B |
| 1..75 | `6a <len> <dane>` | len + 2 |
| 76..80 | `6a 4c <len> <dane>` (`OP_PUSHDATA1`) | len + 3 |
| 80 | `6a 4c 50 <80 B>` | **83 B** (maksimum) |
| > 80 | `ValueError` — bez obcinania | — |

- Limit to **standardowość** (polityka przekazywania Bitcoin Core: `scriptPubKey` OP_RETURN ≤ 83 B), nie reguła konsensusu.
- Stałe: `OPRETURN_HARD_LIMIT = 80`, `OPRETURN_MAX_SCRIPT_BYTES = 83` (`veritas_engine.py`); `OP_RETURN_MAX_DATA_BYTES`, `OP_RETURN_MAX_SCRIPT_BYTES` (`consensus.rs`); `MAX_OP_RETURN_BYTES = 80` (`dual_chain_wallet.py`).
- `OP_RETURN` trafia **tylko** na tor Core (L1-B). Na XBT węzły z `datacarrier=0` odrzucają taką transakcję; zobowiązanie on-chain bez danych arbitralnych realizuje `XBT-P2C-v1` (BIP-341 Taproot key tweak `5120<Q>`).
- Testy: `test_opreturn_83b_and_rust_parity.py` (0/75/76/80/81 B, wszystkie buildery), `#[test]` w `consensus.rs`.

---

## 5. Gdzie BLAKE2b, a gdzie SHA-256 **[KOD]**

| Zastosowanie | Funkcja skrótu | Miejsce |
|---|---|---|
| Kanoniczny identyfikator pieczęci L3 | **BLAKE2b-256** (64 hex, prefiks `blake2b_`) | `veritas_engine.generate_blake2b_seal_id`, `generate_dual_blake2b_seal_id` |
| Fingerprint na `OP_RETURN` | SHA-256, 16 hex, prefiks `0x` | `veritas_engine.generate_deterministic_seal_id`, `generate_dual_seal_id` |
| Porównawczy pełny ID | SHA-256 (64 hex, prefiks `sha256_`) | `generate_sha256_seal_id` (tylko porównanie) |
| Skrót pliku w Notary Desk / paczce AI | SHA-256 **i** BLAKE2b-256 | `qt_dialogs.VeritasNotaryDeskDialog`, `veritas_ai_bundle.py` (`content_sha256`, `content_blake2b`) |
| Suma kontrolna ramki wire P2P | BLAKE2b-256, `person=WIRE_MAGIC` | `wire_format.py` |
| Ogólna suma P2P | BLAKE2b-256, `person="veritas-p2p"` | `veritas_engine.blake2b_p2p_checksum` |
| MAC ramek handshake mesh / transkrypt Noise | BLAKE2b (MAC 16 B) | `mesh_transport.py` (`_blake2b_mac`, `_mix_hash`) |
| Szyfrowanie ramek mesh po handshake | ChaCha20-Poly1305 (AEAD) | `mesh_transport.seal_transport_frame` |
| Strumieniowa pieczęć (tip XBT) | SHA-256, 16 hex **WIELKIMI**, bez `0x` | `streaming_seal_engine.compute_streaming_seal_id` |
| Podpis wiadomości | BIP-340 Schnorr nad SHA-256(wiadomość) | `signature_utils.sign_schnorr` / `verify_schnorr` |
| Łańcuch audytowy | SHA-256 (hash wpisu) | `audit_trail.py` |
| Hash bloku z Electrum | 80 B → SHA-256d; 164 B header v2 → BLAKE2b (§5a) | `electrum_client.block_header_hash_hex`, `get_tip_header` |

**Ważne:** Suite liczy **hash** bloku z surowego nagłówka (Electrum), ale **nie sprawdza** proof-of-work (porównania z celem `nBits`) ani ciągłości łańcucha nagłówków. Przez RPC hash tipu XBT przychodzi gotowy z własnego węzła Knots (`getbestblockhash`).

### 5a. Hash nagłówka v2 (XBT) **[KOD]**

Implementacja: `electrum_client.blake2b_v2_header_hash`, przepisana z `CBlockHeader::GetHash()` w `bitcoinknots/bitcoin` (gałąź `29.x-knots`, `src/primitives/block.cpp`; PR #359). Zgodność potwierdzają **oficjalne wektory Knots** `src/test/data/block_header_v2.json` (kopia: `test_vectors/knots_block_header_v2.json`; 5 wektorów, wszystkie profile ASIC 0–3 i niezerowy klucz XOR) — test `test_electrum_header_hash.py`.

- **Rozpoznanie formatu:** 80 B bez bitu 31 w `nVersion` → klasyczny nagłówek, `SHA-256d`, hex odwrócony. 164 B z bitem 31 (`0x80000000`) → header v2. Inna długość albo niespójna flaga → `ValueError` (bez zgadywania).
- **Układ 164 B (LE):** `version(4) prev(32) merkle(32) time_on_wire(4) bits(4) nonce(4)` + `nonce2(4) nonce3(4) extranonce(16) time_offset(4) txcount(2) flags(1) xor_key_mask_clear_bits(1) xor_key(16) height(4) mm_rhs(32)`.
- **Etap 0 (SHA-256 tagowany, BIP-340-style):** `xor_key_hash = TH("Bitcoin block hash PoW XOR key", xor_key)`; `h1 = TH("Bitcoin block header 1", version‖prev_odwrócony‖height‖merkle‖time‖0x00‖bits‖txcount(u32)‖flags‖clear_bits‖xor_key_hash)`; `h2 = TH("Merge-mining hook", h1‖0³²‖mm_rhs)`.
- **Etap 1:** `b1 = BLAKE2b-256(0u32 ‖ h2 ‖ extranonce)` (52 B wejścia).
- **Etap 2 (zależny od `flags & 3`, profil ASIC):** profil 0 (format Sia, 80 B): `TH("Bitcoin prevblock header, hashed", prev_odwrócony)` z wyzerowanymi 6 pierwszymi bajtami ‖ `nonce‖nonce2‖time_offset‖nonce3‖b1`; profile 1–3 — inne ułożenie tych samych pól (patrz kod). `b2 = BLAKE2b-256(…)`.
- **Wynik:** hex hasha bloku = `b2 XOR maska` w **naturalnej** kolejności bajtów (maska = `TH("Bitcoin block hash PoW XOR mask", xor_key)` z wyczyszczonymi `clear_bits` bitami, albo zera gdy `xor_key = 0`).

---

## 6. Formaty `seal_id` **[KOD]**

| Format | Przykład | Wzór | Gdzie powstaje |
|---|---|---|---|
| Fingerprint OP_RETURN | `0x2e06272db84b1234` | `"0x" + SHA256("h:hash:glyph:tag")[:16]` | `generate_deterministic_seal_id` (Python) = `consensus.rs` (Rust) |
| Dual-anchor | `0x4a9f81bc20d7e311` | `"0x" + SHA256("h_a:hash_a:h_b:hash_b:glyph:tag")[:16]` | `generate_dual_seal_id` |
| Kanoniczny L3 | `blake2b_<64 hex>` | BLAKE2b-256 tego samego preimage | `generate_blake2b_seal_id` |
| Notary Desk | `VERITAS-1A2B3C4D-1760000000` | `"VERITAS-" + SHA256(plik)[:8].upper() + "-" + unix_ts` | `VeritasNotaryDeskDialog` |
| Strumień | `1A2B3C4D5E6F7081` | `SHA256("h:hash:SHA256(payload):tag")[:16].upper()` | `compute_streaming_seal_id` |

- 16-hexowy fingerprint (`0x…`) **nie jest pieczęcią** — to znacznik do odnalezienia na łańcuchu; pieczęcią jest pełny BLAKE2b-256 **[KOD]** komentarz w `veritas_engine.py`.
- Od 2026-10-14 Rust i Python zwracają identyczny `0x…` (wcześniej Rust pomijał prefiks) — test `test_rust_seal_id_matches_python`.

---

## 7. Co jest weryfikowane i gdzie **[KOD]**

| Co | Kto weryfikuje | Jak |
|---|---|---|
| Struktura `OP_RETURN` | `build_op_return_script` (Py/Rust) | długość ≤ 80 B danych, skrypt ≤ 83 B |
| Intencja vs tor | `dual_chain_wallet.run_preflight` | MONEY bez `OP_RETURN`, NOTARY tylko Core, PROTECT z UNIFIED |
| Podpisy BIP-340 | `signature_utils`, `keystore.rs` | dokładnie 64 B; Rust i embit liczą nad tym samym 32-bajtowym skrótem (wektory BIP-340 w testach) |
| Paczka AI | `veritas_ai_verify.py` | `content_sha256`, `content_blake2b`, `seal_id` (gdy odtwarzalny), podpis Schnorr, `l1` (`final_version_dual_rail`), dekompozycja `epistemic_mass` (`m_irreversibility` + `m_verifiability`) |
| Dowód OTS | `timestamp_engine.verify_ots_file` | skrót pliku; z `node_url` — merkle root względem nagłówka z własnego węzła Core |
| Token RFC 3161 | `timestamp_engine.verify_rfc3161_file` | MessageImprint; podpis TSA tylko przez OpenSSL |
| Tip XBT dla strumienia | `streaming_seal_engine` | fail-closed: brak/zerowy tip = brak pieczęci; dryf ≤ 144 bloki (`SovereignStreamVerifier`) |
| Transport RPC | `timestamp_engine.validate_rpc_transport_security` | tylko localhost, `.onion` albo HTTPS |
| Ruch sieciowy przy Torze | `timestamp_engine.get_http_session` | SOCKS5h dla wszystkiego poza localhost |

---

## 8. Znane ograniczenia

1. Electrum: hash nagłówka v2 jest liczony poprawnie (§5a), ale protokół Electrum dla nagłówków 164 B nie jest ustandaryzowany (dyskusja w Knots PR #359) — serwer może zwrócić ucięty 80-bajtowy nagłówek z flagą v2; Suite go odrzuca (`ValueError`), nie zgaduje. PoW i ciągłość nagłówków nie są weryfikowane lokalnie.
2. Parametry węzła Knots, wysokość aktywacji, podział coinbase (96/3/1, „Carousel”) — **[DOC]**, nie weryfikowane przez kod Suite.
3. Algorytm skrótu `UnifiedSighash` — implementacja wyłącznie po stronie Knots/Shrike **[DOC]**; Suite tylko oznacza intencję i typ `0x21` w eksporcie.
4. Domyślny eksplorator `mempool.guide` dla XBT — **[NIEZWERYFIKOWANE]** czy zwraca hashe BLAKE2b dla bloków v2; Suite przyjmuje je bez lokalnej weryfikacji.

---

## 9. Źródła w repo

- Kod: `dual_chain_wallet.py`, `dual_chain_wallet_dialog.py`, `wallet_utxo.py`, `veritas_engine.py`, `crates/veritas_core/src/consensus.rs`, `crates/veritas_core/src/keystore.rs`, `sign_and_broadcast.py`, `timestamp_engine.py`, `streaming_seal_engine.py`, `wire_format.py`, `mesh_transport.py`, `veritas_ai_verify.py`, `electrum_client.py`, `test_vectors/knots_block_header_v2.json`.
- Dokumenty: [`README_PL.md`](../README_PL.md), [`SECURITY.md`](../SECURITY.md), [`ARCHITECTURE.md`](../ARCHITECTURE.md), [`PHILOSOPHY.md`](../PHILOSOPHY.md), [`doc/EPISTEMIC_MASS_FORMAL_SPEC.md`](EPISTEMIC_MASS_FORMAL_SPEC.md), [`doc/PODRECZNIK_INTENT_DESK_STREAM.md`](PODRECZNIK_INTENT_DESK_STREAM.md), [`doc/AGENT_MEMORY_VERITAS.md`](AGENT_MEMORY_VERITAS.md).
- Zewnętrzne: `bitcoinknots/bitcoin` (`src/primitives/block.{h,cpp}`, PR #357 UNIFIED, PR #359 BLAKE2b), https://btc-blake2b.org/developers.
- Testy: `test_epistemic_mass_decomposition.py`, `test_dual_rail_final_version.py`, `test_electrum_header_hash.py`, `test_opreturn_83b_and_rust_parity.py`, `test_dual_wallet_psbt_selection.py`, `test_veritas_ai_verify_crypto.py`, `test_mesh_aead_allowlist.py`.
