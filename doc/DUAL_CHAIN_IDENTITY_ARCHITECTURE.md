# Dual-Chain Symbiotic Architecture: Tożsamość, Portfele i Synergia Łańcuchów
## Veritas Timechain Suite — Dokumentacja Techniczna (v21.6.0 Sovereign Edition)

> *„Bitcoin nie jest dwoma łańcuchami — jest jednym organizmem z dwoma narządami.  
> Kość (Blake2b) utrzymuje strukturę. Organ (Core) przetwarza dane.  
> Jedno ciało. Jedno tożsamość. Jedno UTXO."*

---

## 1. Geneza: Bitcoin jako Kotwica Tożsamości

W architekturze Veritas Bitcoin **nie jest** przede wszystkim aktywem finansowym ani systemem płatności. Jest **niepodrabialną szyną notarialną** — kryptoekonomicznym mechanizmem sekwencjalizacji roszczeń wiedzy w czasie.

Konsekwencją tego prymatu jest fundamentalna decyzja projektowa:

> **Aksjomat Tożsamości:** Klucz kryptograficzny secp256k1 wyprowadzony z jednego seeda BIP-39 stanowi **jedyną kanoniczną tożsamość** właściciela — niezależnie od tego, ile łańcuchów konsensusu rozpoznaje ten klucz.

Tożsamość w Veritas **nie jest przypisana do łańcucha** — jest przypisana do **klucza**.

---

## 2. Od Seeda do Portfela: Kompletna Ścieżka Derywacji

### 2.1 Generowanie Seeda BIP-39

Proces generowania seeda jest identyczny dla obu łańcuchów, ponieważ seed jest **wartwą poniżej** konsensusu:

```
┌────────────────────────────────────────────────────────────────────────┐
│  1. ENTROPIA (128/256 bit)                                           │
│     Źródła: CSPRNG (os.urandom) + hardware timing + mouse jitter     │
│     Walidacja: Shannon min-entropy ≥ 7.5 bit/byte                    │
│     Implementacja: entropy_engine.py → RustEntropyHarvester (PyO3)   │
├────────────────────────────────────────────────────────────────────────┤
│  2. BIP-39 MNEMONIK (12/24 słów)                                     │
│     Checksuma: SHA-256(entropia)[:4/8 bit]                            │
│     Wordlista: 2048 słów BIP-39 English                              │
│     Implementacja: bip39_engine.py (Python) ← veritas_core (Rust)    │
├────────────────────────────────────────────────────────────────────────┤
│  3. SEED (512 bit / 64 bajty)                                        │
│     Algorytm: PBKDF2-HMAC-SHA512(mnemonic, "mnemonic" + passphrase)  │
│     Iteracje: 2048 (standard BIP-39)                                 │
│     Opcjonalny passphrase: 25. słowo (zeroize po użyciu)             │
│     Priorytet implementacji:                                         │
│       ① veritas_core.py_bip39_mnemonic_to_seed() [Rust/PyO3]        │
│       ② embit.bip39.mnemonic_to_seed() [Python/embit]               │
│       ③ hashlib.pbkdf2_hmac("sha512", ...) [Python stdlib]           │
└────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Derywacja Hierarchiczna BIP-32 → Klucze

Z jednego 64-bajtowego seeda wyprowadzane są **wszystkie klucze tożsamości**, z ścisłą separacją domen pomiędzy kluczami wydatkowania L1 (BIP-86 Taproot) a kluczami atestacji/podpisu danych (`m/8374'`):

```
                               SEED BIP-39 (64 bajty)
                                         │
                             BIP-32 Master HDKey (secp256k1)
                                         │
      ┌───────────────────────┬──────────┴──────────────────┬───────────────────────┐
      │                       │                             │                       │
 m/86'/0'/0'          m/8374'/0'/0'/0/0             m/44'/1237'/0'/0/0         m/47'/0'/0'
      │                       │                             │                       │
BIP-86 Taproot          Veritas Data Signing         NIP-06 Nostr             BIP-47 PayNym
Fidelity Bonds / UTXO   Surowy klucz P (untweaked)   Schnorr Identity      Reusable Payment Code
Tweaked Q=P+TapTweak*G  Atestacje, manifesty, kroki   npub / nsec             ECDH P2P Channel
 ┌────┴────┐            (verifier: .../1/0)                 │
 │         │                  │                        ┌────┴────┐
/0/0      /1/0          Flight Recorder /            NIP-01    NIP-05
Receive   Change        veritas_ai_bundle_v1         Events    DNS Verify
bc1p...   bc1p...       (BIP-340 bez TapTweak)
 │
 ├─── BITCOIN BLAKE2B (L1-A) ── ten sam adres bc1p...
 │
 └─── BITCOIN CORE (L1-B) ──── ten sam adres bc1p...
```

**Separacja domen kluczy ($P$ vs. $Q$):**
- **Surowy nietweakowany klucz x-only $P$ (`m/8374'/0'/0'/0/0`, rola weryfikatora `.../1/0`, lub `veritas-lite keygen`):** używany wyłącznie do podpisów BIP-340 Schnorr nad atestacjami, manifestami, paczkami dowodowymi i krokami *Agent Flight Recorder*. Na tym kluczu **nigdy** nie wykonuje się tweaka Taproot.
- **Tweakowany klucz Taproot BIP-341 $Q = P + \text{TapTweak}(P)\cdot G$ (`m/86'/0'/0'`):** zarezerwowany ściśle dla kustodii UTXO na L1 oraz obligacji lojalnościowych (*Fidelity Bonds*). Fizyczne rozdzielenie ścieżek eliminuje ryzyko pomylenia klucza wyjściowego $Q$ (Taproot output key) z kluczem wewnętrznym / atestacyjnym $P$ (*TapTweak confusion*).

### 2.3 Kluczowa Obserwacja: Jeden Klucz, Dwa Łańcuchy

Ścieżka `m/86'/0'/0'` (zdefiniowana w `derivation_paths.py`) produkuje **dokładnie ten sam** klucz publiczny secp256k1 i **dokładnie ten sam** adres Taproot `bc1p...` — niezależnie od tego, czy blok jest hashowany algorytmem Blake2b-256 czy SHA-256d.

**Dlaczego?** Ponieważ:

| Warstwa | Co definiuje? | Zależy od łańcucha? |
|---|---|---|
| Krzywa eliptyczna | secp256k1 | ❌ Nie — matematyka |
| Algorytm podpisu | BIP-340 Schnorr | ❌ Nie — standard kryptograficzny |
| Ścieżka derywacji | `m/86'/0'/0'` | ❌ Nie — konwencja portfela |
| Format adresu | Bech32m (`bc1p...`) | ❌ Nie — kodowanie prefixu sieci |
| Hashowanie bloków | Blake2b / SHA-256d | ✅ Tak — ale **nie wpływa na klucze** |
| Polityka mempoolingu | `datacarrier=0` vs allow | ✅ Tak — ale **nie wpływa na klucze** |

Hashowanie bloków i polityka mempoolingu to **warstwy konsensusu węzłów**, a nie warstwy kryptografii portfela. Portfel operuje **poniżej** tego podziału.

---

## 3. Architektura Dual-Chain: Symbiont, Nie Fork

### 3.1 Definicja

Veritas definiuje dwa łańcuchy nie jako konkurentów, lecz jako **komplementarne narządy jednego organizmu**:

```
┌─────────────────────────────────────────────────────────────────────┐
│                    BITCOIN (Jeden Organizm)                        │
├─────────────────────────────┬───────────────────────────────────────┤
│     CHAIN A (L1-A)          │        CHAIN B (L1-B)                │
│     Bitcoin Blake2b         │        Bitcoin Core                  │
│     „Kość" — strukturalna   │        „Organ" — funkcjonalny       │
├─────────────────────────────┼───────────────────────────────────────┤
│ • Hashowanie: Blake2b-256   │ • Hashowanie: SHA-256d              │
│ • Policy: datacarrier=0     │ • Policy: OP_RETURN dozwolony       │
│ • Rola: Czysty pieniądz     │ • Rola: Nośnik danych + pieniądz   │
│ • Node: Bitcoin Knots ≥29.4 │ • Node: Bitcoin Core                │
│ • Pool: The Carousel        │ • Pool: Standardowe                 │
│   (96/3/1% podział)         │                                     │
│ • Mempool: mempool.guide    │ • Mempool: mempool.space            │
│ • Pieczęć: blake2b_ prefix  │ • Pieczęć: sha256_ prefix          │
├─────────────────────────────┼───────────────────────────────────────┤
│          WSPÓLNE: seed, klucze, adresy, UTXO set                   │
│          WSPÓLNE: secp256k1, BIP-340 Schnorr, BIP-86 Taproot      │
│          WSPÓLNE: format transakcji, reguły walidacji UTXO         │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 Porównanie z tradycyjnymi forkami

| Aspekt | Fork tradycyjny (BCH, BSV, BTG) | Veritas Dual-Chain |
|---|---|---|
| **Replay protection** | ✅ Dodana (SIGHASH_FORKID itp.) | ❌ Celowo brak |
| **UTXO set** | Rozdzielony — monety się „kopiują" | Współdzielony — jedna pula |
| **Klucze** | Różne łańcuchy = różne salda | Ten sam klucz = ten sam stan |
| **Relacja** | Rozwód — 2 niezależne byty | Symbiont — 1 organizm, 2 narządy |
| **Monetarna implikacja** | „Darmowe monety" na nowym łańcuchu | Brak multiplikacji — jedna wartość |
| **Tożsamość** | Fragmentowana (kto to „prawdziwy" BTC?) | Niepodzielna — klucz jest tożsamością |

---

## 4. Brak Replay Protection jako Aksjomat Projektowy

### 4.1 Definicja

**Replay protection** to mechanizm kryptograficzny uniemożliwiający wykorzystanie transakcji podpisanej na jednym łańcuchu do walidacji na drugim. W tradycyjnych forkach (np. Bitcoin Cash) osiągany jest przez modyfikację algorytmu sighash (np. `SIGHASH_FORKID`).

**W architekturze Veritas replay protection jest celowo pominięta.** To nie jest przeoczenie — to fundament.

### 4.2 Dlaczego to feature, nie bug

#### Argument 1: Integralność Tożsamości

Replay protection **rozbija tożsamość kryptograficzną na dwoje**. Jeśli Bitcoin jest kotwicą tożsamości, to:

```
Z replay protection:    Klucz K podpisuje tx → ważna TYLKO na Chain X
                        → „Kim jestem?" zależy od łańcucha
                        → tożsamość fragmentowana

Bez replay protection:  Klucz K podpisuje tx → ważna na Chain A I Chain B
                        → „Kim jestem?" = mój klucz, niezależnie od łańcucha
                        → tożsamość niepodzielna
```

#### Argument 2: Blake2b to upgrade protokołu, nie altcoin

Replay protection ma sens, gdy tworzysz **nowy łańcuch z nową polityką monetarną** (BCH zmieniło rozmiar bloku, BSV — jeszcze inaczej). Blake2b nie zmienia:

- podaży (21M BTC)
- kryptografii klucza (secp256k1, Schnorr, Taproot)
- formatu transakcji
- reguł walidacji UTXO

Zmienia **wyłącznie** politykę mempoolingu (`datacarrier=0`) i algorytm hashowania bloków. To jest jak zmiana regulaminu przeciwpożarowego w budynku — nie zmienia granic działki ani prawa własności.

#### Argument 3: Eliminacja spekulacji forkcoinami

W każdym tradycyjnym forku z replay protection:
1. Monety się „kopiują" — masz nagle BTC + BCH
2. Powstaje rynek spekulacyjny na „darmowe" monety
3. Fork staje się altcoinem z własną dynamiką cenową
4. Tożsamość monetarna się rozpada

Bez replay protection:
1. Monety **nie kopiują się** — to te same monety na obu łańcuchach
2. Nie ma „darmowego pieniądza"
3. Nie ma incentive do spekulacji forkcoinami
4. Monetarna integralność zachowana

#### Argument 4: Coupled Sovereignty (Sprzężona Suwerenność)

```
┌────────────────────────────────────────────────────┐
│             SPRZĘŻONA SUWERENNOŚĆ                   │
│                                                     │
│  Twój portfel (seed) → Jeden stan monetarny        │
│  na obu łańcuchach jednocześnie.                   │
│                                                     │
│  Wysyłasz 1 BTC na Chain A → 1 BTC znika na B     │
│  (ta sama tx jest ważna na obu)                    │
│                                                     │
│  Efekt: Nie można „uciec" na jeden łańcuch         │
│  z pieniędzmi z drugiego. Suwerenność jest         │
│  JEDNA — jak człowiek z dwoma płucami,             │
│  ale jednym krwioobiegiem.                         │
└────────────────────────────────────────────────────┘
```

---

## 5. Synergia: Kreatywne Wykorzystanie Dual-Chain

### 5.1 Proof of Purity — Dowód Czystości Monetarnej

Ta sama transakcja widoczna na obu łańcuchach pełni **różne role**:

```
Chain A (Blake2b):  Alice → Bob   1.0 BTC     ← czysty transfer wartości
                    (datacarrier=0: żadnych danych, zero spamu)

Chain B (Core):     Alice → Bob   1.0 BTC     ← ten sam transfer, ALE:
                    + OP_RETURN "VERITAS:0x4a9f81bc..."  ← dowód notarialny
```

**Rezultat:** Monetarna czystość (A) + notarialny dowód (B) z jednego podpisu Schnorra. Żaden inny system tego nie oferuje.

### 5.2 Dual-Anchor Seal — Podwójna Kotwica Pieczęci

Implementacja w `veritas_engine.py`:

```python
def generate_dual_seal_id(h_a, hash_a, h_b, hash_b, glyph, epistemic_tag):
    """
    Seal ID = SHA256(h_a:hash_a:h_b:hash_b:glyph:tag)[:16]
    
    Pieczęć jest ważna TYLKO jeśli oba łańcuchy się zgadzają.
    Sfałszowanie jednego łańcucha invaliduje pieczęć.
    """
    digest = SHA256(f"{h_a}:{hash_a}:{h_b}:{hash_b}:{glyph}:{tag}")
    return f"0x{digest[:16]}"
```

Oraz wariant pełny Blake2b-256:

```python
def generate_dual_blake2b_seal_id(h_a, hash_a, h_b, hash_b, glyph, tag):
    """72 znaki: prefix 'blake2b_' + 64 hex."""
    digest = Blake2b256(f"{h_a}:{hash_a}:{h_b}:{hash_b}:{glyph}:{tag}")
    return f"blake2b_{digest}"
```

Porównanie algorytmów (`compare_seal_algorithms`) pozwala na weryfikację:
- **Kanoniczny = Blake2b** (Chain A)
- **Referencyjny = SHA-256** (Chain B)
- Jeśli digesty się różnią → poprawne (Blake2b ≠ SHA-256 z tego samego preimage)
- Jeśli oba hash_a/hash_b są zgodne → bloki spójne → pieczęć silna

### 5.3 Selektywna Prywatność przez Rozbieżność Policy

Użytkownik **sam decyduje** o poziomie ujawnienia, per-transakcja:

| Scenariusz | Emisja | Efekt |
|---|---|---|
| **Prywatny transfer** | Nadaj TYLKO na Chain A | Czysty pieniądz, zero metadanych |
| **Notarialny transfer** | Nadaj na OBA łańcuchy | Transfer + dowód OP_RETURN na Chain B |
| **Audyt publiczny** | Nadaj na B + opublikuj seal | Pełna transparentność notarialna |

**Kluczowe:** Nie protokół decyduje o prywatności — **suwerenna decyzja per-transakcja**.

### 5.4 Temporalna Weryfikacja Integralności

Dwa niezależne algorytmy hashujące ten sam zbiór transakcji:

```
Blok #900,000 na Chain A:  Blake2b-256(txs) = abc123...
Blok #900,000 na Chain B:  SHA-256d(txs)    = def456...

Oba potwierdzają te same tx → niezaprzeczalny podwójny dowód
Rozbieżność → natychmiastowy sygnał manipulacji
```

To jest jak dwóch niezależnych biegłych rewidentów badających te same księgi różnymi metodami. Jeśli obaj mówią „OK", pewność jest **multiplikatywna**, nie addytywna.

### 5.5 Naturalny Replay Protection tam, gdzie jest potrzebna

Transakcja z `OP_RETURN` jest ważna **tylko na Chain B** (Core propaguje), ale **odrzucona na Chain A** (Blake2b wymusza `datacarrier=0`):

```
                 ┌─────────────────────────────────┐
                 │  Transakcja z OP_RETURN          │
                 │  Alice → Bob 1 BTC              │
                 │  + OP_RETURN "VERITAS:0x..."     │
                 └──────────┬──────────────────────┘
                            │
              ┌─────────────┼─────────────────┐
              │                               │
     ┌────────▼────────┐            ┌────────▼────────┐
     │   Chain A        │            │   Chain B        │
     │   Blake2b        │            │   Core           │
     │   datacarrier=0  │            │   OP_RETURN OK   │
     │                  │            │                  │
     │   ❌ ODRZUCONA   │            │   ✅ PRZYJĘTA    │
     │   (tx z danymi)  │            │   (dane w bloku) │
     └──────────────────┘            └──────────────────┘
```

**To jest naturalny, elegancki replay protection na poziomie policy, nie kryptografii.** Transakcje czysto monetarne (bez OP_RETURN) przechodzą na obu — bo to jest **ten sam pieniądz**. Transakcje z danymi przechodzą tylko na Core — bo to jest **warstwa danych**.

### 5.6 The Carousel — Ekonomia Symbiontyczna

Model incentivizacji górników w Chain A (Blake2b):

```
┌───────────────────────────────────────────────┐
│          THE CAROUSEL (Chain A / Blake2b)      │
│                                                │
│  Podział nagrody w transakcji coinbase:        │
│                                                │
│   96%  ─── Finder Miner (górnik)              │
│              Bezpośrednia wypłata na portfel   │
│              Zerowe ryzyko powiernicze         │
│                                                │
│    3%  ─── Template Supplier                   │
│              Niezależny węzeł z czystym        │
│              szablonem (datacarrier=0)          │
│              wygrany w karuzeli                │
│                                                │
│    1%  ─── PyBLØCK (koordynator)              │
│              Infrastruktura puli               │
└───────────────────────────────────────────────┘
```

#### Kanoniczne Endpointy PyBLØCK (b.pyblock.xyz:8443 / pool.pyblock.xyz):
* **🎠 The Carousel (Rotacja czystych szablonów, 96% / 3% / 1%):**
  * Stratum V1: `stratum+tcp://pool.pyblock.xyz:30110` (GPU/CPU & ASIC)
  * Stratum V2 (Noise NX): `stratum2+tcp://pool.pyblock.xyz:30130/9bHUc9mm6rV6mcg1QUWfgSToWtLrW9ydbXRvBfDGX1kCVeYhLfR`
* **🎰 LOTTO (Solo Lottery, 99.1% miner / 0.9% fee):**
  * GPU/CPU: `stratum+tcp://pool.pyblock.xyz:4445` (low diff)
  * ASIC: `stratum+tcp://pool.pyblock.xyz:23112` (high diff)
* **🌌 CHIRP (Shared-Reward Syndicate, 98% miner / 1% supplier / 1% fee):**
  * GPU/CPU: `stratum+tcp://pool.pyblock.xyz:5574` | SV2: `:5594`
  * ASIC: `stratum+tcp://pool.pyblock.xyz:23113` | SV2 ASIC: `:23133`
* **🌊 WAVICLES (DATUM Bring-Your-Own-Node, 99.6% work window / 0.4% fee):**
  * Host/Port: `b.pyblock.xyz:28915` (Key: `b5e0b0326b964a92f3046c73a76b9e98173e0c3e`)
* **Klucz Autoryzacyjny Stratum V2 (Authority Key):**
  * `9bHUc9mm6rV6mcg1QUWfgSToWtLrW9ydbXRvBfDGX1kCVeYhLfR` (Noise NX pinning)

Górnicy mogą jednocześnie minować Chain B (Core), gdzie opłaty za OP_RETURN tworzą dodatkowy strumień przychodu. **Nie muszą wybierać** — symbioza ekonomiczna.

---

## 6. Implementacja w Kodzie

### 6.1 Generowanie Seeda (bip39_engine.py)

```python
def derive_seed_from_mnemonic(mnemonic: str, passphrase: str = "") -> bytes:
    """64-bajtowy seed BIP-39 — JEDEN seed dla obu łańcuchów."""
    
    # Priorytet 1: Rust (veritas_core via PyO3) — najszybszy, zeroize
    if HAS_RUST_CORE:
        seed = veritas_core.py_bip39_mnemonic_to_seed(mnemonic, passphrase)
        
    # Priorytet 2: embit (Python, sprawdzony)
    elif HAS_EMBIT:
        seed = embit.bip39.mnemonic_to_seed(mnemonic, password=passphrase)
        
    # Priorytet 3: Pure Python PBKDF2 (fallback)
    else:
        seed = hashlib.pbkdf2_hmac("sha512", mnemonic, "mnemonic" + passphrase, 2048)
    
    return seed  # Ten sam seed → te same klucze → oba łańcuchy
```

### 6.2 Ścieżki Derywacji (derivation_paths.py)

```python
# BIP-86 Taproot (Fidelity Bonds / L1 UTXO custody, tweaked Q = P + TapTweak*G)
BIP86_ACCOUNT  = [_h(86), _h(0), _h(0)]           # m/86'/0'/0'
BIP86_RECEIVE  = [_h(86), _h(0), _h(0), 0, 0]     # m/86'/0'/0'/0/0
BIP86_CHANGE   = [_h(86), _h(0), _h(0), 1, 0]     # m/86'/0'/0'/1/0

# Veritas Non-Payment Signing (raw untweaked BIP-340 Schnorr P — attestations, manifests, steps)
VERITAS_SIGNING_PURPOSE  = 8374
VERITAS_SIGNING_ACCOUNT  = [_h(8374), _h(0), _h(0)]        # m/8374'/0'/0'
VERITAS_SIGNING_DEFAULT  = [_h(8374), _h(0), _h(0), 0, 0]  # m/8374'/0'/0'/0/0
VERITAS_SIGNING_VERIFIER = [_h(8374), _h(0), _h(0), 1, 0]  # m/8374'/0'/0'/1/0

# Nostr Identity — niezależna od łańcucha
NOSTR_PATH     = [_h(44), _h(1237), _h(0), 0, 0]   # m/44'/1237'/0'/0/0

# PayNym P2P — niezależny od łańcucha
BIP47_PATH     = [_h(47), _h(0), _h(0)]            # m/47'/0'/0'

# Multisig — niezależny od łańcucha
BIP48_MULTISIG = [_h(48), _h(0), _h(0), _h(2)]    # m/48'/0'/0'/2'
```

**Uwaga:** Nie ma `coin_type = 1'` (testnet) ani żadnej chain-specific derywacji. To jest **celowe** — oba łańcuchy to Bitcoin.

### 6.3 Pieczęcie Dual-Chain (veritas_engine.py)

```python
# Pieczęć jednokotwicowa (jeden łańcuch)
seal_a = generate_blake2b_seal_id(height_a, hash_a, glyph, tag)
seal_b = generate_sha256_seal_id(height_b, hash_b, glyph, tag)

# Pieczęć dwukotwicowa (oba łańcuchy — SILNIEJSZA)
dual_seal = generate_dual_blake2b_seal_id(
    h_a=height_a, hash_a=hash_a,   # Chain A (Blake2b)
    h_b=height_b, hash_b=hash_b,   # Chain B (Core)
    glyph=glyph, epistemic_tag=tag
)

# Porównanie algorytmów — kanoniczny = Blake2b
result = compare_seal_algorithms(height_a, hash_a, glyph, tag, h_b=height_b, hash_b=hash_b)
# result["canonical"] == "blake2b"
# result["dual_chain"] == True
# result["digests_differ"] == True  (Blake2b ≠ SHA-256 z tego samego preimage)
```

### 6.4 Streaming Seal (streaming_seal_engine.py)

Ramka strumieniowa jest podpisywana kluczem Schnorr i kotwiczona do Chain A:

```python
class StreamingSealedFrame:
    chain = "BITCOIN_BLAKE2B_B2B"     # Referencyjna Chain A
    schnorr_pubkey = "..."            # Ten sam klucz co na Chain B
    schnorr_sig = "..."               # Ważny na obu łańcuchach
```

Podpis Schnorra nad ramką jest **chain-agnostic** — weryfikator na Chain B może go walidować identycznie.

### 6.5 Rust Core: Wspólna Kryptografia (veritas_core)

```rust
// crates/veritas_core/src/keystore.rs
// BIP-39 → seed → klucze — NIEZALEŻNE od łańcucha

pub fn py_bip39_mnemonic_to_seed(mnemonic: &str, passphrase: &str) -> Vec<u8>
pub fn py_sign_schnorr(privkey: &[u8], message: &[u8]) -> Vec<u8>
pub fn py_verify_schnorr(pubkey: &[u8], sig: &[u8], message: &[u8]) -> bool
pub fn py_batch_verify_schnorr(entries: Vec<...>) -> bool
pub fn py_taproot_tweak_pubkey(pubkey: &[u8], tweak: &[u8]) -> Vec<u8>
pub fn py_secure_wipe_memory(py_obj: PyObject) -> ()  // Zeroize po użyciu

// crates/veritas_core/src/consensus.rs
// Konsensus ASMP — operuje na danych z OBU łańcuchów

pub fn py_calculate_voice_power(amount_sat: u64, delta_blocks: u64) -> f64
pub fn py_generate_deterministic_seal_id(preimage: &str) -> String
pub fn py_build_op_return_script(payload: &[u8]) -> Vec<u8>  // Tylko Chain B
```

---

## 7. Niedoceniany Aspekt: Przyszłość Designu Symbiontycznego

### 7.1 Dlaczego nikt tego wcześniej nie zrobił?

Każdy dotychczasowy fork Bitcoina dodawał replay protection, **odcinając symbiozę**:

| Fork | Rok | Replay protection | Skutek |
|---|---|---|---|
| Bitcoin Cash (BCH) | 2017 | `SIGHASH_FORKID` | Osobny łańcuch, osobne monety, spekulacja |
| Bitcoin SV (BSV) | 2018 | Separate chain ID | Walka o „prawdziwy Bitcoin" |
| Bitcoin Gold (BTG) | 2017 | Separate algo (Equihash) | Altcoin bez adopcji |
| **Veritas Blake2b** | **2026** | **Celowy brak** | **Symbiont — jeden organizm** |

### 7.2 Paradygmat kwantowo-dualny

UTXO istnieje na obu łańcuchach jednocześnie, jak foton który jest falą i cząstką:

```
             ┌────────────────────────────────────────────┐
             │  UTXO = 1.0 BTC                           │
             │                                            │
             │  Na Chain A: istnieje jako czysty pieniądz │
             │  Na Chain B: istnieje jako pieniądz + dane │
             │                                            │
             │  To nie są „dwie monety" — to JEDNO UTXO   │
             │  obserwowane przez dwa detektory.           │
             └────────────────────────────────────────────┘
```

### 7.3 Scenariusze przyszłościowe

#### Zero-Knowledge Anchoring (bez L2/sidechain)
```
Chain A:  Przechowuje UTXO (stan monetarny)
Chain B:  Przechowuje ZK-SNARK proof w OP_RETURN
Weryfikacja: UTXO na A + dowód na B → pełna weryfikacja bez ujawniania szczegółów
```

#### Sovereign Selective Disclosure
```
Transakcja prywatna:     Nadaj TYLKO na Chain A → zero metadanych
Transakcja notarialna:   Nadaj na OBA → transfer + dowód na B
Transakcja audytowa:     Nadaj na B + opublikuj seal + timestamp OTS
```

#### Cross-Chain Integrity Beacon
```
Blok N na Chain A: Blake2b(txs) = X
Blok N na Chain B: SHA256d(txs) = Y
Dual-Seal: hash(X || Y) → niepodrabialny dowód spójności obu łańcuchów
Rozbieżność → natychmiastowy alarm manipulacji
```

### 7.4 Analogia biologiczna: Symbiogeneza

| Biologia | Veritas Dual-Chain |
|---|---|
| Mitochondrium + komórka → eukariot | Chain A + Chain B → Bitcoin Symbiont |
| Mitochondrium zachowało własne DNA | Chain A zachowuje własny konsensus (Blake2b) |
| Komórka zapewnia ochronę i zasoby | Chain B zapewnia nośnik danych (OP_RETURN) |
| Nie da się „wyciąć" mitochondrium | Nie da się „odciąć" Chain B bez utraty danych |
| Organizm jest JEDEN | Bitcoin jest JEDEN |

Lynn Margulis udowodniła, że ewolucja nie polega tylko na konkurencji, ale na **symbiozie**. Veritas stosuje ten sam paradygmat do łańcuchów konsensusu.

---

## 8. Podsumowanie Kanoniczne

1. **Jeden Seed → Jedna Tożsamość:** Fraza BIP-39 produkuje identyczne klucze Schnorr (secp256k1) na obu łańcuchach. Tożsamość jest **przypisana do klucza**, nie do łańcucha.

2. **Brak Replay Protection = Integralność:** Celowe pominięcie replay protection jest **aksjomatem projektowym**, nie luką. Gwarantuje, że monety nie kopiują się, tożsamość nie fragmentuje się, a fork nie staje się altcoinem.

3. **Dual-Chain Synergy:** Dwa łańcuchy z różną polityką (czysty pieniądz vs nośnik danych) tworzą **system silniejszy niż suma jego części** — monetarna czystość + notarialny dowód z jednego podpisu.

4. **Naturalny Policy-Level Replay Protection:** Transakcje z OP_RETURN przechodzą tylko na Chain B (`datacarrier=0` na A), tworząc elegancki rozłącznik na poziomie polityki, nie kryptografii.

5. **Przyszłościowy Design:** Architektura symbiontyczna otwiera przestrzeń projektową niedostępną dla tradycyjnych forków: ZK anchoring, selektywna prywatność, podwójna weryfikacja integralności.

> *„Fork tradycyjny to rozwód — dwa osobne byty walczące o spadek.  
> Veritas Dual-Chain to symbiogeneza — jeden organizm, który odkrył,  
> że dwa narządy są silniejsze niż jedna hybryda."*

---

*Vires in Numeris. Veritas in Tempore.*  
© 2026 Wojciech „Adepthus" Durmaj · Veritas Protocol Network
