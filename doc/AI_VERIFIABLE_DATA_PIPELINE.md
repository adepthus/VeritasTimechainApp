# Pipeline danych weryfikowalnych dla AI (Veritas × Bitcoin)

**Wersja:** `v21.6.0`  
**Cel:** opisać konkretną ścieżkę od surowego faktu do paczki, którą model AI może *cytować z dowodem* — oraz uczciwie ocenić poziom obsługi portfeli.

Powiązane: [ARCHITECTURE.md](../ARCHITECTURE.md) · [SECURITY.md](../SECURITY.md) · [DUAL_CHAIN_IDENTITY_ARCHITECTURE.md](DUAL_CHAIN_IDENTITY_ARCHITECTURE.md) · [README_PL.md](../README_PL.md).

---

## 0. Aksjomat (co Veritas robi / czego nie)

| Robi | Nie robi |
|------|----------|
| Integralność treści (hash) | Semantycznej „prawdy świata” |
| Pochodzenie (tożsamość / klucz) | KYC ani oceny wiarygodności narracji |
| Czas i kolejność (tip, OTS, seal L3) | Zastępowania full node’a Bitcoina |
| Kotwica L1 (opcjonalnie OP_RETURN / PSBT) | Lightning / kanałów płatności |

**Dla AI:** poprawność = *weryfikowalność + provenance*, nie „ładnie brzmi”.

---

## 1. Pipeline kanoniczny (7 kroków)

```
[1] TREŚĆ          → bajty faktu / dokumentu / zdarzenia
[2] TOŻSAMOŚĆ      → kto twierdzi (BIP-86 / BIP-47 / Nostr)
[3] COMMIT         → H = hash(treść ‖ meta ‖ identity_fp)
[4] SEAL L3        → Seal ID (ASMP / Blake2b dual-chain gdy włączone)
[5] CZAS           → tip L1-A/L1-B + OTS i/lub RFC3161
[6] KOTWICA L1     → opcjonalnie OP_RETURN / notary PSBT (rail Core)
[7] PACZKA AI      → JSON + pliki dowodów (weryfikowalne offline)
```

### Wejście (minimum)

- `content` — plik lub kanoniczny JSON zdarzenia  
- `identity` — profil Veritas (x-only / npub / PayNym)  
- `observed_at` — czas lokalny (pomocniczy; nie zastępuje tipu)

### Wyjście (paczka `veritas_ai_bundle_v1`)

```json
{
  "schema": "veritas_ai_bundle_v1",
  "content_sha256": "…",
  "content_blake2b": "…",
  "identity": {
    "name": "…",
    "taproot_xonly": "…",
    "npub": "…",
    "paynym": "PM8T…"
  },
  "seal": {
    "seal_id": "0x…",
    "height_a": 0,
    "height_b": 0,
    "hash_a": "…",
    "hash_b": "…"
  },
  "l2": {
    "ots_path": "….ots",
    "rfc3161_tsr": "….tsr"
  },
  "l1": {
    "txid": null,
    "rail": "none|core|blake2b|both",
    "intent": "notary|money|protect|receive"
  },
  "signatures": {
    "schnorr_hex": "…"
  },
  "ai_claim": "Twierdzenie w języku naturalnym powiązane z tym committem."
}
```

Weryfikator (człowiek / narzędzie / agent):  
1) przelicza hash treści, 2) sprawdza podpis, 3) sprawdza seal vs tip, 4) (opcjonalnie) OTS/L1.

---

## 2. Cztery przykłady

### Przykład A — Notariusz pliku (PDF umowy)

1. Użytkownik wrzuca `umowa.pdf` (drag & drop / Notary Desk).  
2. Liczony jest `SHA-256` / Blake2b; budowany Seal L3.  
3. OTS + opcjonalnie RFC3161.  
4. Intent **NOTARY** → PSBT z `OP_RETURN` na rail **Core (L1-B)** (preflight, HWI/air-gap).  
5. Paczka AI: „Ten PDF istniał w chwili bloku B=…; podpisany tożsamością X; OTS …”.

**Dla AI:** cytat z dowodem anteriority, nie „model pamięta umowę”.

### Przykład B — Fakt rynkowy / tip (HUD → bundle)

1. Tip z własnego węzła / Electrum / (opt-in) publicznego mempoola.  
2. Commit: `{height_a, hash_a, height_b, hash_b, price_usd?, source}`.  
3. Seal strumieniowy lub jednorazowy (Streaming Seal / Notary).  
4. Opcjonalnie mesh: rozgłos tipu (kind 30079) do peerów Veritas.  
5. Paczka AI: „W chwili T tip A/B wynosił …; źródło RPC|Electrum|public; seal …”.

**Dla AI:** liczba z provenance źródła — nie „cena z treningu”.

### Przykład C — Tożsamość mówi (manifest / claim)

1. Tekst claimu: „Repozytorium R w commit C jest autentyczne”.  
2. Hash claimu + podpis Schnorr z tożsamości Veritas (Nostr path / Taproot).  
3. Seal L3 + OTS.  
4. Opcjonalnie gossip Nostr kind 30078 / 30080.  
5. Paczka AI: claim + `pubkey` + `sig` + seal + (opcjonalnie) tip.

**Dla AI:** kto podpisał i kiedy zakotwiczono — nie anonimowy paragraf.

### Przykład D — Chronię / PROTECT (odcięcie od dual-rail)

1. Intent **PROTECT** + słowo potwierdzenia.  
2. SIGHASH_UNIFIED (opt-in) — preferencja rail Blake2b; preflight czerwony bez ack.  
3. Soft-sign tylko z `soft_sign_ack` (lab); produkcyjnie HWI.  
4. Paczka AI opisuje *politykę wydatku*, nie tylko kwotę: „ten UTXO chroniony przed prostym replayem dual-rail”.

**Dla AI:** reguła kryptograficzna jako fakt protokołu, nie opis słowny.

---

## 3. Poziom zaawansowania obsługi walletów (stan 2026-09-20)

Ocena względem **pełnego portfela użytkownika końcowego** (Electrum/Sparrow-class), nie względem „czy jest kryptografia”.

| Obszar | Poziom | Stan w `v21.6.0` |
|--------|--------|----------------------|
| Tożsamość BIP-47 / Nostr / Taproot | **Wysoki** | `identity_engine.py`, ceremonia seeda, AES-GCM at-rest |
| Intent wallet (RECEIVE/MONEY/NOTARY/PROTECT) | **Wysoki (UX/protokół)** | `dual_chain_wallet*.py`, preflight, dual-rail |
| HWI (Coldcard/Trezor/BitBox/Ledger/Jade) | **Wysoki** | `hwi_engine.py`, change fail-closed, fee/change preflight |
| PSBT / sign & broadcast | **Średni–wysoki** | `sign_and_broadcast.py`; egzekucja zależna od węzła użytkownika |
| Soft-sign (seed w RAM) | **Lab, twardy gate** | OFF + `soft_sign_ack` wymagane |
| Air-gap QR | **Zadeklarowany / częściowy** | ścieżka w architekturze; nie mylić z pełnym BC-UR UX |
| UTXO mgmt / historia / coin control | **Niski–średni** | nie jest to jeszcze pełny daily-driver wallet |
| PayNym jako payment UX (send-to-PayNym) | **Średni (rdzeń jest)** | kody/tożsamość tak; pełny flow płatności — do domknięcia |
| Lightning | **Brak (świadomie)** | poza zakresem |

### Werdykt walletów

- **Do notariatu / kotwiczenia / tożsamości / HWI-PSBT:** poziom zaawansowany, zgodny z misją Veritas.  
- **Do codziennego „portfela Bitcoin jak Electrum”:** jeszcze nie — brakuje dojrzałego UTXO lifecycle i payment UX (w tym PayNym send).  
- **Następny sensowny skok:** (1) receive + lista UTXO z własnego węzła/Electrum, (2) send-to-PayNym / bc1p z preflightem, (3) eksport `veritas_ai_bundle_v1` jednym przyciskiem z Notary Desk.

---

## 4. Mapowanie na kod (orientacyjne)

| Krok | Moduły |
|------|--------|
| Tożsamość | `identity_engine.py`, wizard w `qt_dialogs.py` |
| Seal / ASMP | `veritas_engine.py`, `streaming_seal_engine.py` |
| Tip / telemetria | `timechain_app_qt.APIFetchThread`, `node_engine`, `electrum_client` |
| OTS / RFC3161 | `timestamp_engine.py` |
| Intent / PSBT / HWI | `dual_chain_wallet*.py`, `sign_and_broadcast.py`, `hwi_engine.py` |
| Mesh gossip tip/seal | `mesh_runtime.py`, `gossip_protocol.py` |
| Paczka AI | *docelowo* eksporter z Notary Desk (ten dokument = kontrakt schematu) |

---

## 5. Checklist implementacyjna eksportera AI (TODO produktowe)

- [ ] Przycisk „Eksportuj paczkę AI” w Notary Desk  
- [ ] Walidator CLI: `python -m veritas_ai_verify bundle.json`  
- [ ] Schema JSON (`doc/schemas/veritas_ai_bundle_v1.json`)  
- [ ] Testy: 4 przykłady A–D jako golden fixtures  

---

*Motto: TRUTH as PATTERN → IDENTITY as INTENTION → TIME as EVOLUTION → REINFORCED HONESTY.*

---

## 5. Implementacja skoku portfelowego (2026-09-20)

| Moduł | Rola |
|-------|------|
| `wallet_utxo.py` | `listunspent` (węzeł) + Electrum `scripthash.listunspent` |
| `bip47_taproot_payment.py` | PayNym PM8 → bc1p (most Veritas BIP47→P2TR, nie P2PKH Samourai) |
| `veritas_ai_bundle.py` | Budowa `veritas_ai_bundle_v1` |
| `veritas_ai_verify.py` | CLI: `python veritas_ai_verify.py bundle.json` |
| Dual-chain dialog | Pole PayNym + rozwiązywanie + tabela UTXO |
| Notary Desk | Przycisk „Eksportuj paczkę AI…” |

**Uwagi:** pełny BIP-47 notification tx nadal poza zakresem; spend PayNym→Taproot wymaga tej samej derywacji po stronie odbiorcy (wspólne PM8 w kontaktach).

---

**Quickstart (cold path):** [QUICKSTART.md](QUICKSTART.md)

---

**AI Act (audit trail ≠ conformity):** [AI_ACT_AUDIT_TRAIL.md](AI_ACT_AUDIT_TRAIL.md)
