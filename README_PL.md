# Veritas Timechain Suite

Veritas zapisuje rzeczywistość odniesienia: te bajty, ten klucz, a po świadku miejsce na strzale czasu. Dowód i zapis, który potwierdza wykonaną pracę, są definicją tej pracy. To związanie jednoczesności jest Proof-of-Work i jest termodynamiką. `OK` znaczy, że odcisk jest ten sam. `FAIL` znaczy, że nie.

## Dlaczego to istnieje: koniec z darmową edycją przeszłości

Współczesne systemy AI próbują wymusić uczciwość w wagach modelu — przez trening RLHF i instrukcje systemowe. Problem w tym, że im bardziej autonomiczny staje się agent, tym sprawniej potrafi pozorować zgodność (*alignment faking*), a w pamięci własnego procesu żyje w warunkach **solipsyzmu czasowego**.

Zwykły log systemowy przypisuje zdarzeniu lokalne `ID`, ale proces, który ten log generuje, może w każdej chwili cofnąć stan, rozgałęzić historię albo przepisać uzasadnienie po fakcie. W zamkniętym środowisku programistycznym kłamstwo kosztuje zero dżuli i zero satoshi.

**Veritas zastępuje obietnicę modelu fizyką i kryptografią.**

Zamiast wychowywać agenta, przybija jego krok do zewnętrznej, nieodwracalnej strzały czasu:

1. **Kryptograficzny odcisk (`SHA-256` / `BLAKE2b`)** — każde zdarzenie otrzymuje deterministyczny identyfikator wrażliwy na zmianę pojedynczego bitu w hipotezie, danych wejściowych lub wyniku.
2. **Łańcuch przyczynowy (`rolling_hash`)** — krok $N+1$ nie powstanie bez wcześniejszego zamrożenia kroku $N$. Historia staje się jednokierunkowa.
3. **Kotwica na Timechainie Bitcoina (Proof-of-Work)** — wyznacza twardy, wspólny dla wszystkich obserwatorów horyzont: *przed*, *równocześnie w bloku*, *po*. Przepisanie przeszłości wymaga wydatkowania energii większej niż skumulowana praca sieci od chwili publikacji.
4. **Zakaz samocertyfikacji (*Anti-Self-Certification Rule*)** — autor zobowiązania pieczętuje własny ruch w stanie `UNVERIFIED`. Wyrok o tym, czy zapis odpowiada rzeczywistości, musi przyjść z zewnątrz.

> **Prawda dla AI, nie AI jako prawda.**
> Veritas nie rozstrzyga, czy zdanie zawarte w pliku jest mądre ani prawdziwe. Gwarantuje coś znacznie prostszego i twardszego: **te bajty istniały w tym momencie pod tym kluczem — i nikt nie może po cichu zmienić zdania po fakcie.** `OK` albo `FAIL`.

Poniżej jest opis techniczny programu (`v21.7.0`). Twarz protokołu: [README.md](README.md). Filozofia: [PHILOSOPHY.md](PHILOSOPHY.md).

[![Python](https://img.shields.io/badge/Python-3.10--3.13%20x64-blue.svg?style=flat-square&logo=python)](https://www.python.org/)
[![Rust](https://img.shields.io/badge/Rust-PyO3%20%7C%20Maturin-red.svg?style=flat-square&logo=rust)](crates/veritas_core/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2011%20%7C%20Linux%20%7C%20macOS-blueviolet.svg?style=flat-square)](ARCHITECTURE.md)
[![Bitcoin](https://img.shields.io/badge/Bitcoin-Taproot%20%7C%20BIP--86%20%7C%20BIP--340-orange.svg?style=flat-square&logo=bitcoin)](https://github.com/bitcoin/bips/blob/master/bip-0086.mediawiki)
[![Identity](https://img.shields.io/badge/Identity-BIP--47%20%7C%20Nostr%20NIP--01%2F05-purple.svg?style=flat-square)](https://github.com/adepthus)
[![Network](https://img.shields.io/badge/Network-Tor%20%7C%20Bitcoin%20Core%20RPC%20%7C%20Electrum-darkgreen.svg?style=flat-square)](ARCHITECTURE.md)
[![Hardware](https://img.shields.io/badge/HWI-Coldcard%20%7C%20Trezor%20%7C%20BitBox%20%7C%20Ledger%20%7C%20Jade-gold.svg?style=flat-square)](ARCHITECTURE.md)
[![AirGap](https://img.shields.io/badge/AirGap-QR%20wieloklatkowy-cyan.svg?style=flat-square)](ARCHITECTURE.md)
[![Protocol](https://img.shields.io/badge/Suite-v21.7.0%20%7C%20ASMP%20L3-cyan.svg?style=flat-square)](https://veritas-protocol.network)
[![Security](https://img.shields.io/badge/Security-AES--256--GCM%20%7C%20Windows%20ACL-green.svg?style=flat-square)](SECURITY.md)
[![Renderer](https://img.shields.io/badge/Renderer-70%20Curated%20Shaders%20%7C%20OpenGL%2060%20FPS-brightgreen.svg?style=flat-square)](ARCHITECTURE.md)
[![Tests](https://img.shields.io/badge/Tests-pytest%20offscreen-lightgrey.svg?style=flat-square)](conftest.py)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg?style=flat-square)](LICENSE)

> *"Veritas est Fundamentum. Bitcoin est Tempus. Proof-of-Work nie jest kosmologicznym zegarem, lecz niepodrabialną publiczną szyną cyfrowego notariatu, eliminującą bezkosztowe rozgałęzianie historii i wiążącą roszczenia wiedzy z nieodwracalnym rejestrem faktów."*  
> — Wojciech „Adepthus” Durmaj, *The Veritas Architecture* (Whitepaper v5)

**Strona:** [veritas-protocol.network](https://veritas-protocol.network) · **Kanon (GitLab + podpisane wydania):** [adepthus/veritas-notary-desktop](https://gitlab.com/adepthus/veritas-notary-desktop) · **Mirror GitHub:** [adepthus/VeritasTimechainApp](https://github.com/adepthus/VeritasTimechainApp)

Blok 943130 (`00000000000000000001696e6a88738ef7a1a32d2afeba11d54d2b2e3f683028`) jest nagłówkiem na mempool.space z czasem 2026-03-31 20:07:11 UTC. Wykopała go pula. Nagłówek jest horyzontem czasu: ta wysokość, ten hash, ten czas. Transakcja `OP_RETURN` jest osobnym aktem i wiąże konkretny `seal_id` z wejściem, które weszło do bloku. To drzewo nie wiąże seal `0x768dbecebe5c` z transakcją w tym bloku. Sprawdzanie aktualizacji nie woła GitHuba, dopóki nie ma Release.

Aplikacja desktopowa kontynuuje linię wydań `v21.x`, delegując kryptograficzną weryfikację Warstwy 1 do [`veritas-lite >= 1.2.2`](https://github.com/adepthus/veritas-lite) (w tym opcjonalny hybrydowy tryb post-kwantowy FIPS 205 `veritas/bundle-sig/v2` oraz `VERITAS-STREAM-V1`) przy zachowaniu stałej protokołu `VERITAS_PROTOCOL_VERSION = "v10.3"` (ASMP L3). Opcjonalny warsztat wizualny OpenGL i wygaszacz ekranu pozostają całkowicie oddzielone od fail-closed rdzenia notariusza.

**Twarz protokołu:** [README.md](README.md). Architektura: [ARCHITECTURE.md](ARCHITECTURE.md).

> Rozdziały poniżej opisują drzewo programu. Nie są cennikiem. Nie czytaj ich jako miary prawdy zdania.

---

## Aksjomaty Epistemiczne i Granice Systemów Formalnych

**Veritas Timechain Suite** jest desktopową emanacją architektury *The Veritas Architecture* (Durmaj, 2026). Jest instrumentem rzeczywistości odniesienia oraz narzędziem pary masy epistemicznej.

> **Aksjomat naczelny:** „Wszechświat nie musi być posłuszny naszej matematyce. To nasza matematyka musi przetrwać zderzenie ze wszechświatem.”

| Granica formalna | Twierdzenie | Realizacja w architekturze Veritas |
|---|---|---|
| **Kurt Gödel** (niezupełność) | Żaden wystarczająco bogaty, niesprzeczny system formalny nie dowodzi własnej niesprzeczności z własnych aksjomatów. | Twierdzenie zostaje twierdzeniem o systemach formalnych. Osobną regułą protokołu jest zakaz samocertyfikacji: autor zobowiązania nie przenosi własnego roszczenia do `SETTLED_BY_ORACLE` ani `SETTLED_BY_CONSENSUS`. Podpis Schnorra poświadcza klucz. Nie jest konsensusem łańcucha. |
| **Alfred Korzybski** (mapa i terytorium) | Mapa nie jest terytorium, które reprezentuje. Wagi i przestrzenie semantyczne są modelem. | **Dwuskładnikowa masa epistemiczna ($M_E$).** $M_{\text{verifiability}}$ jest stanem zewnętrznego sprawdzenia. $M_{\text{irreversibility}}$ jest wydatkiem Proof-of-Work na timechainie. |
| **Karl Popper** (falsyfikowalność) | Twierdzenie zostaje, dopóki wytrzymuje konfrontację z obserwacją. | **Sprawdzenie odcisku.** Roszczenie o te bajty i ten podpis podlega przeliczeniu przeciwko zapisowi (`audit_trail.py`). Wynik jest `OK` albo `FAIL`. |
| **George Box** (granice modeli) | Wszystkie modele są błędne, niektóre są użyteczne w znanej domenie. | **Tryb fail-closed.** Zła ścieżka, zły podpis albo złe pole dają `FAIL`. Przyrząd nie dopowiada pewności. |

> Stempel dowodzi wcześniejszości bajtów i integralności podpisu. Jest rzeczywistością odniesienia tego zapisu. Równoważność zdania i świata zostaje osobnym sprawdzeniem. Stempel nie jest certyfikatem ustawy.

---

## Dwie polityki jednego Bitcoina

Obie szyny są Bitcoinem. Jeden klucz. Formuła UTXO: **wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale.** Wymiany między szynami nie ma.

| Parametr | L1-A (XBT, pieniądz) | L1-B (BTC, świadek) |
|---|---|---|
| **Ticker** | **XBT** | **BTC** |
| **Nazwa w HUD / UI** | **XBT (Blake2b)** | **BTC (SHA-256d)** |
| **Status architektoniczny** | Czysta szyna pieniądza, bez ładunku danych (cichy commitment `XBT-P2C-v1`: `0 B` danych on-chain) | Szyna krótkiego świadectwa, nie pliku |
| **Funkcja celu** | **„Tylko Pieniądz” (Pure UTXO / Money-Only)** | Archiwalny nośnik danych & historia transakcji |
| **Polityka danych arbitralnych** | `datacarrier=0` (Zero tolerancji dla spamu/NFT) | Dopuszcza `OP_RETURN`, Inscriptions, Runes |
| **Model zachęt / Wydobycie** | **The Carousel (Non-custodial Solo Pool)** | Tradycyjne scentralizowane pule powiernicze |
| **Podział w Coinbase** | **96% Miner / 3% Template Supplier / 1% Pool** | 100% dla operatora puli (wypłata off-chain) |
| **Węzeł referencyjny** | Bitcoin Knots. Hash nagłówka v2 (164 B) to Knots v2: tagowany SHA-256, dwa przebiegi BLAKE2b-256 i maska XOR. To nie jest zwykły BLAKE2b całego nagłówka. Polityka: `datacarrier=0`, bez `OP_RETURN`. Portfel referencyjny w notatkach drzewa (Shrike) podpisuje `SIGHASH_UNIFIED` (`0x21`). | Bitcoin Core, SHA-256d. Krótki świadek `OP_RETURN`: dane 1..80 B. |
| **Portfel desktop** | [Shrike](https://github.com/privkeyio/shrike) — fork Sparrow. BLAKE2b jest w submodułach `drongo`. Nieaudytowany. Starsze drzewo AcesHigh70 nie jest utrzymywane. | Sparrow / portfel Core |
| **Domyślny mempool / API** | `https://mempool.guide` ([b.pyblock.xyz:8443](https://b.pyblock.xyz:8443/)) | `https://mempool.space` |
| **Rola w notariacie Veritas** | Czysty transfer wartości, stempel czasu, suwerenność | Kotwiczenie payloadów `OP_RETURN` PSBT, OTS |

> 📖 **Kompletna specyfikacja kanoniczna:** Zobacz traktat [`doc/BITCOIN_BLAKE2B_CANONICAL.md`](doc/BITCOIN_BLAKE2B_CANONICAL.md)  
> 🔗 **Oficjalne Whitepapery protokołu Karuzeli i Dostawców:**  
> • [The Carousel Whitepaper (b.pyblock.xyz)](https://b.pyblock.xyz:8443/docs/carousel_whitepaper.html)  
> • [Template Suppliers Whitepaper (b.pyblock.xyz)](https://b.pyblock.xyz:8443/docs/suppliers_whitepaper.html)  
> • [PyBLØCK Mining Pool Hub](https://b.pyblock.xyz:8443/) (Stratum Carousel: `stratum+tcp://pool.pyblock.xyz:30110`)

Publiczne mempoole są telemetrią pomocniczą. Własny węzeł jest pełniejszym źródłem wysokości i hashy. Na HUD źródło danych jest ikoną przy linii wysokości, nie zdaniem o suwerenności. Kurs nie jest przyrządem. Nadrzędna relacja zostaje „Dowód > Kurs”.

---

## Przegląd Pakietu i Rola Narzędzia (Emanacja Masy Epistemicznej)

**Veritas Timechain Suite** jest desktopową emanacją architektury konstytucyjnej opisanej w kanonicznym traktacie *The Veritas Architecture* (Durmaj, 2026). Aplikacja stanowi **suwerenny instrument poznawczy i narzędzie konstruowania masy epistemicznej** (*epistemic mass*).

Aplikacja jest biurkiem przy szynie zobowiązań Bitcoina. Dowód i zapis wykonanej pracy są definicją tej pracy. Związanie tej jednoczesności jest Proof-of-Work i jest termodynamiką. Koszt przepisania jest skutkiem tego faktu.

Pakiet konsoliduje **3 warstwy zakotwiczania kryptograficznego (L1 Taproot, L2 OpenTimestamps / RFC 3161, L3 Veritas ASMP)** oraz **wielomodowy silnik tożsamości suwerennej (BIP-47 PayNym, Nostr NIP-01/05, Taproot Fidelity Bonds, 2-of-3 Multisig)** wyprowadzany deterministycznie z jednego nadrzędnego ziarna BIP-39. Interfejs graficzny wyposażony jest w 70 wyselekcjonowanych presetów shaderów GLSL z płynną regulacją rozdzielczości GFX (100%, 75%, 50%, 35%, Auto) umożliwiającą stabilną pracę na dowolnej klasy sprzęcie.

```
                     ┌─────────────────────────────────────────────────────────┐
                     │            VERITAS TIMECHAIN SUITE (v21.7.0)            │
                     │       Suwerenny Węzeł Desktopowy & Epistemiczny         │
                     └────────────────────────────┬────────────────────────────┘
                                                  │
          ┌───────────────────────────────────────┼───────────────────────────────────────┐
          │                                       │                                       │
┌─────────▼─────────┐                   ┌─────────▼─────────┐                   ┌─────────▼─────────┐
│     WARSTWA 1     │                   │     WARSTWA 2     │                   │     WARSTWA 3     │
│  Bitcoin L1 Node  │                   │  OpenTimestamps   │                   │    Veritas ASMP   │
│  Taproot (BIP-86) │                   │  & RFC 3161 TSA   │                   │  Kotwica Wiedzy   │
│  Podpisy Schnorra │                   │  Drzewa Merkle    │                   │  Generator Pieczęci
└─────────┬─────────┘                   └─────────┬─────────┘                   └─────────┬─────────┘
          │                                       │                                       │
          └───────────────────────────────────────┼───────────────────────────────────────┘
                                                  │
 ┌────────────────────────────────────────────────▼────────────────────────────────────────────────┐
 │                                   GŁÓWNE PODSYSTEMY I RUNTIME                                   │
 ├─────────────────────────┬─────────────────────────┬─────────────────────────┬───────────────────┤
 │     Silnik Tożsamości   │      Silnik Grafiki     │      Suwerenna Sieć     │   Sprzęt & AirGap │
 │ • BIP-47 PayNym ECDH    │ • 256 Shaderów GLSL     │ • Routing Onion Tor     │ • 5 Portfeli HWI  │
 │ • Nostr (NIP-01/05/42)  │ • 2-Poziomowy Cache     │ • Bezpośredni RPC Core  │ • Animowany Kod QR│
 │ • Multisig 2-z-3        │ • 3D Glass Plate HUD    │ • P2P Noise NK Mesh     │ • Duress Panic PIN│
 │ • BIP-340 Schnorr 64B   │ • Auto-Degradacja GPU   │ • Fallback Electrum     │ • Log Audytowy TX │
 ├─────────────────────────┼─────────────────────────┼─────────────────────────┼───────────────────┤
 │    VSAF Stream Engine   │  BCI / AVS & Sensor QR  │  Podpisy Wykonalne & AI │  Ochrona zapisu   │
 │ • Szyfrowanie AES-GCM   │ • BrainFlow + syntetyk  │ • Capability AST + MAST │ • Świadek procesu │
 │ • Rolling Hash Chain    │ • Pasma + raw_eeg_sha   │ • BIP-340 Adaptor Sig   │ • Nie sąd prawdy  │
 │ • Live VERITAS-STREAM   │ • Nie dowód świadomości │ • Domain Model Gate     │ • Odcisk, nie sąd │
 └─────────────────────────┴─────────────────────────┴─────────────────────────┴───────────────────┘
```

> **Granica epistemiczna i prywatności:** opcjonalny adapter BCI (`bci_adapter.py`, BrainFlow + tryb syntetyczny bez sprzętu) zapisuje domyślnie wyłącznie podsumowania pasm widmowych oraz `raw_eeg_sha256` (bez surowych przebiegów biometrycznych) do strumienia `VERITAS-STREAM-V1` i zawsze pozostaje w stanie `UNVERIFIED` — **nie jest** dowodem świadomości, intencji ani prawdy semantycznej. Kamera i sensory podlegają fizycznemu *Analog Hole*, a `veritas_domain_model_pack_v1` / `DomainModelGate` daje rozliczalność wydawcy, nie nieomylność modelu.

---

## Główne Filary Technologiczne i Możliwości Systemu

### 1. Kryptograficzne Stemplowanie Plików i Weryfikowalna Wiarygodność dla AI (Proof-of-Anteriority)

> 📖 **Pipeline + przykłady:** [`doc/QUICKSTART.md`](doc/QUICKSTART.md) · [`doc/AI_ACT_AUDIT_TRAIL.md`](doc/AI_ACT_AUDIT_TRAIL.md) · [`doc/AI_VERIFIABLE_DATA_PIPELINE.md`](doc/AI_VERIFIABLE_DATA_PIPELINE.md)


> **Rzeczywistość odniesienia.** Stempel Veritas jest dowodem wcześniejszości bajtów i zgodności podpisu. Jest gruntem pomiaru tego zapisu. Równoważność zdania i świata zostaje osobnym sprawdzeniem.

#### Co ostemplowany plik daje systemowi, który go wczyta:
Model może sprawdzić, czy plik jest tym plikiem. Nie dostaje od pieczęci oceny, czy treść pokrywa się ze światem.

1. **Termodynamiczny Dowód Istnienia Przed Blokiem ($t \le t_{\text{block}}$):** Powiązanie kanonicznego hasha SHA-256 pliku z wysokością bloku Bitcoina $H$ (poprzez OpenTimestamps oraz sygnatury Schnorra Taproot BIP-340) stanowi fizyczny, nieodwracalny dowód, że dokument istniał w identycznej postaci przed wydobyciem danego bloku. Żaden model AI ani fałszerz nie jest w stanie sfałszować wstecznej daty powstania ostemplowanego pliku.
2. **Para masy, nie jedna liczba prawdy.** Sprawdzenie koperty jest lokalne. Lewa składowa to koszt przepisania zobowiązania. Prawa zostaje niesprawdzona, dopóki ktoś inny nie przyniesie osobnego dowodu. Pieczęć nie nadaje statusu „źródła pierwotnego prawdy”.
3. **Powiązanie z Suwerenną Tożsamością bez KYC:** Każdy stempel jest podpisany kluczem Taproot (BIP-86) wyprowadzonym deterministycznie z ziarna BIP-39. Systemy AI mogą budować długoterminowe grafy reputacji i spójności twórcy (PayNym / Nostr npub / Taproot bc1p...) bez konieczności ujawniania danych osobowych.
4. **Ostrość próbki, nie lekarstwo na halucynację.** Oznaczony plik zostaje tym plikiem. Model może go później podmienić tylko jako inny plik. Pieczęć nie wykrywa fałszu, który wszedł do bajtów przed skrótem, i nie leczy kolapsu modelu.

```
                  ┌────────────────────────────────────────────────────────┐
                  │    DOWOLNY PLIK (PNG / PDF / TXT / KOD / DOKUMENT)     │
                  └───────────────────────────┬────────────────────────────┘
                                              │
                              ┌───────────────▼───────────────┐
                              │    Kanoniczny Hash SHA-256    │
                              └───────────────┬───────────────┘
                                              │
          ┌───────────────────────────────────┼───────────────────────────────────┐
          │                                   │                                   │
┌─────────▼─────────┐               ┌─────────▼─────────┐               ┌─────────▼─────────┐
│ 1. L1 BITCOIN     │               │ 2. PODWÓJNY       │               │ 3. VERITAS ASMP   │
│    TAPROOT BIP-86 │               │    TIMESTAMP L2   │               │    PIECZĘĆ L3     │
│ • Podpis Schnorra │               │ • OpenTimestamps  │               │ • Deterministyczny│
│ • Kotwica OP_RET  │               │ • RFC 3161 TSA    │               │   64-bitowy Hash  │
│ • Adres bc1p...   │               │ • Drzewa Merkle   │               │ • Znacznik Wiedzy │
└─────────┬─────────┘               └─────────┬─────────┘               └─────────┬─────────┘
          │                                   │                                   │
          └───────────────────────────────────┼───────────────────────────────────┘
                                              │
                         ┌────────────────────▼────────────────────┐
                         │ WEWNĘTRZNA KOPERTA METADANYCH W PLIKU   │
                         ├─────────────────────────────────────────┤
                         │ • PNG: Bloki kryptograficzne tEXt/zTXt  │
                         │ • PDF: Strumień metadanych Adobe XMP    │
                         │ • Dynamiczny Znak Wodny i Węzeł Celtycki│
                         └────────────────────┬────────────────────┘
                                              │
                         ┌────────────────────▼────────────────────┐
                         │ RZECZYWISTOŚĆ ODNIESIENIA: TEN ODCISK   │
                         │   OK: ten sam odcisk. FAIL: inny.       │
                         └─────────────────────────────────────────┘
```

#### Obsługiwane Formaty i Funkcje Stemplowania:
* **Stemplowanie Obrazów PNG i Zrzutów Ekranu:** Wstrzykiwanie metadanych bezpośrednio do bloków PNG (`Veritas-Seal`, `Veritas-Block`, `Veritas-Timestamp`, `Veritas-Signature`, `Veritas-Taproot`, `Veritas-OTS-Proof`) z opcjonalnym znakiem wodnym 3D Glassmorphism i Węzłem Celtyckim (`celtic_knot.png`).
* **Stemplowanie Dokumentów PDF:** Trwałe osadzanie strumieni metadanych Adobe XMP i certyfikatów dowodowych bezpośrednio w strukturze pliku PDF.
* **Narzędzie Natychmiastowej Weryfikacji:** Każdy ostemplowany plik można sprawdzić przeciągając go do aplikacji lub wybierając opcję z menu kontekstowego (*„Weryfikuj sygnaturę Veritas...”*), weryfikując nienaruszalność pikseli, ważność podpisu Schnorra i zakotwiczenie w łańcuchu Bitcoina.

---

### 2. Wielopoziomowe Zakotwiczanie w Timechainie
- **Warstwa 1 (Bitcoin Taproot BIP-86 / BIP-340 / BIP-341):**
  - Wyprowadzanie ścieżki klucza deterministycznie na poziomie `m/86'/0'/0'/0/0`.
  - Kanoniczny skrypt `OP_RETURN` (`veritas_engine.build_op_return_script`) ze ścisłym limitem konsensusu $\le 80$ bajtów.
  - Samodzielny moduł podpisujący Schnorr ([sign_and_broadcast.py](sign_and_broadcast.py)) oraz interfejs portfeli sprzętowych (HWI).
- **Warstwa 2 (Podwójny Silnik Znaczników Czasu):**
  - **OpenTimestamps (OTS):** Agregacja w drzewach Merkle zakotwiczona bezpośrednio w blokach Bitcoina. Szybka weryfikacja ścieżek binarnych akcelerowana w Rust (`crates/veritas_core/src/ots.rs`).
  - **Kwalifikowane Znaczniki Czasu (RFC 3161):** Natywny builder i parser ASN.1 DER `TimeStampReq` oraz `MessageImprint` w czystym Pythonie bez zależności od zewnętrznego OpenSSL CLI.
- **Warstwa 3 (identyfikator pieczęci, nie obrona przed Sybilem):**
  - `veritas_engine.generate_deterministic_seal_id` zwraca `0x` i 16 znaków hex SHA-256 z preimage `blockheight:hash:glyph:tag`. Obcięcie do 64 bitów jest identyfikatorem. Nie jest odpornością na Sybila.
  - Porównanie skrótu z nagłówkiem, któremu już się ufa, ma stały koszt. Zaufanie do nagłówka bierze się z łańcucha albo z SPV.
  - Kanoniczny identyfikator L3 to pełny BLAKE2b-256 (`generate_blake2b_seal_id`, prefiks `blake2b_`).
  - Cyfrowe Biurko Notariusza (`VeritasNotaryDeskDialog`) stempluje i sprawdza pliki lokalnie. Na łańcuch idzie świadek, nie plik.

### Data Integrity Pack (docs)

Ścieżka audit trail dla datasetów / eval / RAG: **Manifest → seal → Integrity Gate → Human Receipt**  
(integralność + provenance — **nie** conformity / nie „AI Act compliant”).  
Zob. [doc/DATA_INTEGRITY_PACK.md](doc/DATA_INTEGRITY_PACK.md), przykład [doc/examples/DATASET.md](doc/examples/DATASET.md) oraz rejestr korespondencji [doc/CORRESPONDENCE_AND_PROVENANCE.md](doc/CORRESPONDENCE_AND_PROVENANCE.md). Wpis bez skrótu w drzewie ma status `UNVERIFIED`.

#### Redesign Karcie Ustawień „Veritas” (v21.5):
W najnowszym wydaniu karta konfiguracji **Veritas** w oknie dialogowym `PyQtSettingsDialog`:
1. **Całkowicie usunęła** przestarzałe, statyczne paski postępu („Droga do Sovereign Mainnet”).
2. **Wprowadziła czytelną architekturę dwukolumnową**:
   - **Lewa Kolumna (Epistemologia & Narzędzia):**
     - Baner z mottem konstytucyjnym: *„Veritas est Fundamentum. Bitcoin est Tempus.”* oraz definicją Dowodu Wcześniejszości (*Proof-of-Anteriority*) i Masy Epistemicznej ($M_E$).
     - Warstwa L3: Sterowanie Pieczęcią Epistemiczną (Veritas v10.3), przełączniki dołączania do watermarku, pole edycji `Epistemic Tag` oraz karta formuły matematycznej SealID.
     - Centrum Notariatu i Narzędzia Dowodowe: szybkie przyciski otwarcia Cyfrowego Biurka Notariusza oraz natychmiastowej weryfikacji dowolnego pliku/pieczęci.
   - **Prawa Kolumna (Szyny Dowodowe):**
     - Warstwa L2-A: OpenTimestamps (agregacja Merkle, URL kalendarza, akcje ręcznej weryfikacji i wysyłki).
     - Warstwa L2-B: Kwalifikowany Znacznik Czasu RFC 3161 (TSA, certyfikat CA X.509, weryfikacja tokenów TSR).
     - Warstwa L1: Kotwiczenie OP_RETURN (PSBT) z jasnym wskazaniem egzekucji na łańcuchu pomocniczym **Bitcoin Core (SHA-256d)** z uwagi na konstytucyjną zasadę `datacarrier=0` w kanonicznym łańcuchu **Bitcoin Blake2b**.


---

### 3. Wielomodowy Silnik Suwerennej Tożsamości
Pojedyncze nadrzędne ziarno BIP-39 (12/24 słowa) deterministycznie generuje kompletny wektor tożsamości:

```
                           Ziarno BIP-39 (12/24 Słowa)
                                       │
             ┌─────────────────────────┼─────────────────────────┐
             │                         │                         │
       m/47'/0'/0'              m/44'/1237'/0'/0/0          m/86'/0'/0'/0/0
             │                         │                         │
       BIP-47 PayNym             Tożsamość Nostr        Fidelity Bonds Taproot
    Wielorazowy Kod Płatności     npub / nsec              Adres bc1p... P2TR
     (Kanał P2P ECDH)           Zdarzenia Schnorr          Podpisy BIP-340
```

- **Szyfrowany magazyn:** Kopia zapasowa tożsamości w `identity_engine.encrypt_backup_payload` używa PBKDF2-HMAC-SHA256 (600000 iteracji) i AES-256-GCM. Hasło skarbca w tym drzewie jest haszem scrypt (`duress_lock.py`). Sekrety konfiguracji idą przez Fernet, nie przez tę funkcję PBKDF2.
- **Multisig 2-z-3 (`multisig_engine.py`):** Suwerenny menadżer wielopodpisowy łączący klucze sprzętowe i programowe w bezpieczny kworum.
- **Tryb Watch-Only:** Bezpieczny podgląd stanu kont i pieczęci bez obecności kluczy prywatnych w pamięci RAM.
- **Hasło pod Przymusem (Duress PIN):** Atrapowy profil oraz natychmiastowe czyszczenie pamięci operacyjnej w sytuacji zagrożenia fizycznego.
- **Weryfikacja NIP-05 (`nip05_engine.py`):** Kryptograficzne wiązanie tożsamości Nostr z domenami internetowymi DNS.

---

### 4. 256 Presetów Shaderów GLSL & Dwupoziomowy Cache
Wizualizator GPU w `shader_visualizer.py` i `shader_presets.py` zawiera **256 predefiniowanych shaderów raymarchingowych** w 16 kategoriach:

| Kategoria (16 × 16 = 256) | Przykładowe Presety |
|---|---|
| **Sacred Geometry** | Metatron, Merkabah, Flower of Life, Celtic Knot, Sri Yantra, Torus Knot |
| **Cyberpunk & Matrix** | Digital Rain, Neon Cyberpunk Grid, Hexagon Shield, Cyber Bloom |
| **Cosmic & Astronomy** | Event Horizon, Supernova, Pulsar Beam, Nebula Dust, Dyson Sphere |
| **Quantum & Physics** | Schrodinger Field, Quantum Foam, Higgs Boson Wave, Magnetic Dipole |
| **Timechain & Genesis**| Halving Clock, Genesis Block, Mempool Tesseract, Difficulty Retarget |
| **Abstract & Math** | Mandelbulb 3D, Quaternion Julia, Calabi-Yau Manifold, Klein Bottle |
| **Bioluminescence** | Deep Sea Jellyfish, Aurora Borealis, Bioluminescent Forest, Neural Synapse |
| **Audio Reactive** | FFT Waterfall, Resonant Ring, Harmonic Tube, Oscilloscope Spiral |
| **Monolithic** | Brutalist Cube, Obelisk of Satoshi, Monolith Void, Concrete Bastion |
| **Fluid & Smoke** | Navier-Stokes Curl, Plasma Vortex, Volumetric Smoke, Ink Dispersion |
| **Retrowave** | Outrun 80s Sun, Wireframe Neon Grid, Synthwave Horizon, VHS Scanlines |
| **Cryptographic** | SHA-256 Bit Mixer, Merkle Tree Forest, Schnorr Curve, Taproot Script |
| **Temporal Waves** | Relativistic Dilation, Chronos Spiral, Temporal Echo, Epoch Horizon |
| **Sacred Alchemy** | Philosopher's Stone, Ouroboros Flame, Quintessence, Emerald Tablet |
| **Holographic HUD** | Tactical Orbit, Orbital Scanner, Telemetry Grid, Targeting Reticle |
| **Minimalist Zen** | Enso Circle, Monochromatic Void, Sine Wave Horizon, Yin Yang Flow |

* **Leniwe Ładowanie (Lazy Loading):** Shadery kompilują się w ułamku sekundy wyłącznie w momencie ich aktywacji.
* **Dwupoziomowy Cache (`shader_cache.py`):** Pamięć RAM + trwały cache dyskowy skompilowanych programów GLSL.
* **Automatyczna Degradacja GPU (`gpu_engine.py`):** Wykrywanie słabszego sprzętu i adaptacyjne ograniczanie liczby kroków raymarchingu (128 $\to$ 64 $\to$ 32) zapobiegające zawieszeniu interfejsu.

---

### 5. Suwerenna Sieć & Routing Tor
* **Silnik Tor (`tor_engine.py`):** Transparentny routing SOCKS5 (127.0.0.1:9050 / 9150) maskujący adres IP użytkownika przy zapytaniach RPC, Nostr i OpenTimestamps.
* **Bezpośredni Węzeł Bitcoin Core (`node_engine.py`):** Komunikacja JSON-RPC z lokalnym/zdalnym węzłem `bitcoind` z wymuszeniem szyfrowania TLS na połączeniach zdalnych.
* **Klient Serwerów Electrum (`electrum_client.py`):** Szybki, bezstanowy fallback weryfikujący dowody Merkle bez konieczności utrzymywania 600 GB pełnego węzła.
* **Monitor Relayów Nostr (`nostr_gossip.py`):** Panel zdrowia przekaźników, pomiary opóźnień ping, wyszukiwarka pieczęci Veritas po `seal_id` i `txid`.

---

### 6. Bezpieczeństwo Sprzętowe & Air-Gap QR
* **Matryca HWI 5 Urządzeń (`hwi_engine.py`):** Bezpośrednia integracja z Coldcard, Trezor One/T/Safe, BitBox02, Ledger Nano S/X oraz Blockstream Jade.
* **Podgląd Pre-Flight Transakcji:** Wymuszone okno inspekcji kwoty prowizji (mining fee) i adresu reszty przed wysłaniem pakietu do portfela sprzętowego.
* **Sekwencyjny Kod QR Air-Gap & Skaner Kamery/Obrazu (`airgap_qr.py`):** Wieloramkowy sekwencyjny koder/dekoder base64 PSBT (`p{i}of{N}`), fail-closed `AirGapQRFrameCollector`, klasyfikator payloadów (PSBT / kwity Veritas / piny `sha256:`) oraz opcjonalny skaner kamery/plików OpenCV (`CameraQRScanner`, `decode_qr_from_image_file`) do pracy bez sieci. *(Pełne BC-UR CBOR + kody fontannowe Luby'ego pozostają na roadmapie.)*
* **Nienaruszalny Dziennik Audytowy (`audit_trail.py`):** Podpisany kryptograficznie, dołączalny (append-only) rejestr wszystkich wyemitowanych transakcji on-chain.

---

### 7. Podpisy Wykonalne, Kamera / Sensory / BCI & Accountable Domain Model Packs
* **Live Capture & CMOS Auxiliary Entropy (`live_capture.py`, `entropy_engine.py`):** Opcjonalna sesja `LiveSealedCaptureSession` pieczętuje klatki kamery lub telemetrię Serial/JSONL w strumieniu `VERITAS-STREAM-V1` (z opcjonalnym buforem 0-disk RAM, Time-Sandwich `anchor_after_block_hash` i jawną klauzulą `ANALOG_HOLE_NOTICE`). Szum różnicowy matrycy CMOS (`harvest_camera_entropy_seed`) jest wyłącznie entropią pomocniczą mieszaną przez HKDF-SHA512 z 64 B OS CSPRNG, zerowaną w RAM i nigdy niezapisywaną na dysku.
* **Opcjonalny Adapter BCI/EEG & Mind Machine AVS (`bci_adapter.py`, `avs_mind_machine.py` — pełny opis: [`doc/MIND_MACHINE_AND_BCI.md`](doc/MIND_MACHINE_AND_BCI.md)):**
  - **Syntezator Mind Machine AVS:** fazowo ciągłe sesje stereo `binaural`, `isochronic` (obwiednia raised-cosine bez trzasków) oraz `hybrid`, 6 gotowych presetów (`Delta 2,5 Hz`, `Theta 6 Hz`, `Alpha 10 Hz`, `SMR 14 Hz`, `Beta 18 Hz`, rampa `Alpha→Theta`), eksport do `16-bit WAV`, adaptacja closed-loop do pasma docelowego oraz opcjonalna nośna ultradźwiękowa `19,2 kHz AudioStrobe` dla okularów LED — domyślnie **WYŁĄCZONA** i blokowana fail-closed (`PhotosensitiveSafetyError`) bez świadomego potwierdzenia ostrzeżenia o epilepsji fotogennej (natychmiastowy `STOP / Esc`).
  - **Adapter BCI/EEG:** obsługa zestawów BrainFlow (`Muse 2`, `Muse S`, `OpenBCI Cyton / Daisy / Ganglion`) oraz działającego od ręki bez sprzętu symulatora `synthetic` (pure-NumPy). Do strumienia `VERITAS-STREAM-V1` trafiają domyślnie wyłącznie energie pasm widmowych (`Delta–Gamma`) oraz skrót `raw_eeg_sha256` (surowe fale biometryczne zostają wyłącznie w RAM; stan zawsze `UNVERIFIED`, nigdy dowód świadomości ani prawdy).
  - **Szybkie uruchomienie w UI:** menu PPM na HUD-zie → `🧠 Mind Machine, BCI & Moduły v1.3` albo `Ustawienia → Veritas → 🎧 Mind Machine & BCI/EEG`.
* **Podpisy Wykonalne (`adaptor_schnorr.py`, `taproot_mast.py`, `executable_capability.py`):** Natywne BIP-340 Schnorr Adaptor Signatures (`libsecp256k1`), zobowiązania BIP-341 Taproot MAST (`0 B` śladu on-chain przy key-path) oraz polityki `veritas_capability_v1` z ograniczonym drzewem predykatów AST (zero `eval`, maks. głębokość 16, maks. 128 węzłów, egzekutor fail-closed `CapabilityEnforcer`).
* **Accountable Domain Model Packs & Pre-Launch Gate (`domain_model_pack.py`):** Pakowanie lokalnych katalogów modeli (GGUF / safetensors / LoRA / prompty) w zamrożony manifest, podpisany bundle `veritas_ai_bundle_v1`, mandat uruchomieniowy `veritas_capability_v1` i opcjonalny klucz Taproot MAST. Bramka `DomainModelGate.verify_and_arm()` fail-closed przelicza skróty wag i dopisuje podpisany krok `FlightRecorder` przed uzbrojeniem (rozliczalność wydawcy — nie nieomylność modelu ani odporność na modyfikację RAM/GPU po załadowaniu).

---

## Struktura Plików Repozytorium

```
VeritasTimechainApp/
├── run.py                    # Punkt wejściowy Windows 11 (AppUserModelID & High-DPI PassThrough)
├── timechain_app_qt.py       # Główny interfejs desktopowy PyQt5/OpenGL w stylu Glassmorphism
├── qt_compat.py              # Fabryka czcionek i wieloplatformowy mostek Qt (PyQt5/PyQt6/PySide6)
├── qt_customizer.py          # Interaktywny konfigurator stylów wizualnych w czasie rzeczywistym
├── qt_dialogs.py             # Dialogi tożsamości, konfiguracji, relayów Nostr i kreatora startowego
├── shader_visualizer.py      # Silnik GPU OpenGL, tło Węzła Celtyckiego i matryca modulacji
├── shader_presets.py         # Biblioteka 256 matematycznych presetów GLSL
├── shader_cache.py           # Dwupoziomowy menadżer pamięci podręcznej shaderów GLSL
├── gpu_engine.py             # Diagnostyka wydajności GPU i automatyczna ścieżka degradacji
├── audio_reactive.py         # Spektrometr FFT w czasie rzeczywistym (WASAPI Loopback / PulseAudio)
├── sound_engine.py           # Rezonator dźwięku proceduralnego i streaming do potoków stdin
├── identity_engine.py        # Silnik tożsamości BIP-47 / Nostr / Taproot oraz szyfrowanie AES-GCM
├── multisig_engine.py        # Suwerenny silnik wielopodpisowy 2-z-3 dla tożsamości i PSBT
├── airgap_qr.py              # Sekwencyjny wieloramkowy QR Air-Gap (p{i}of{N}) + skaner kamery/obrazu
├── src/veritas_desktop/      # Rdzeń pakietowy (notary/, signing/, ai/, network/, ui/, workbench/)
│   ├── notary/{live_capture,bci_adapter}.py            # Live VERITAS-STREAM-V1 & opcjonalny BrainFlow/syntetyk BCI
│   ├── signing/{adaptor_schnorr,taproot_mast,executable_capability}.py # Adaptor BIP-340, MAST BIP-341, Capability AST
│   ├── ai/domain_model_pack.py                         # Pakowanie modeli domenowych + fail-closed DomainModelGate
│   ├── workbench/avs_mind_machine.py                   # Syntezator AVS (binaural/isochronic + bezpieczna bramka AudioStrobe)
│   └── ui/notary_widget/                               # 5-zakładkowy Notary Widget + dialogi QR/Live/BCI/Capability/Domain Pack
├── audit_trail.py            # Podpisany kryptograficznie, nienaruszalny rejestr audytowy emisji
├── tor_engine.py             # Routing SOCKS5 przez sieć Tor dla zapytań RPC i relayów Nostr
├── node_engine.py            # Bezpośredni klient JSON-RPC dla węzła Bitcoin Core
├── electrum_client.py        # Klient protokołu Electrum SPV z weryfikacją dowodów Merkle
├── nip05_engine.py           # Weryfikator tożsamości Nostr NIP-05 przez rekordy DNS
├── nostr_gossip.py           # Pula przekaźników gossip Nostr P2P i panel zdrowia relayów
├── veritas_engine.py         # Kanoniczny OP_RETURN, protokół ASMP L3 i równania epistemiczne
├── veritas_iteration_loop.py # Pętla lokalna: advance, transition_verifiability, verify_chain
├── veritas_ai_bundle.py      # Paczka veritas_ai_bundle_v1
├── veritas_ai_verify.py      # OK albo FAIL; flagi --content, --require-signature, --require-dual-rail-final, --require-canonical-mass
├── veritas_check.py          # CHECK-V1: stdout zgodne albo niezgodne, jeden token na stderr
├── veritas_ai_receipt.py     # Jednostronicowy kwit Markdown
├── timestamp_engine.py       # Silnik OpenTimestamps oraz natywny RFC 3161 ASN.1 w czystym Pythonie
├── entropy_engine.py         # Harvester jittera fizycznego CPU i granica min-entropii Shannona
├── bip39_engine.py           # Deterministyczny generator mnemoników BIP-39 i sumy kontrolne
├── capture_engine.py         # Dowody suwerenne, stemplowanie znaków wodnych i steganografia
├── hwi_engine.py             # Interfejs portfeli sprzętowych HWI (Coldcard, Trezor, BitBox, Ledger, Jade)
├── timechain_config.py       # Menadżer zaszyfrowanej konfiguracji Zero-Trust i resolver zasobów
├── celtic_knot.png           # Święta geometria i znak wodny tożsamości Veritas
├── celtic_knot.ico           # Wielorozdzielcza ikona Windows 11 (16x16 do 256x256)
├── build_windows_exe.bat     # Skrypt kompilacji .EXE dla Windows 11 (Wiersz Poleceń CMD)
├── build_windows_exe.ps1     # Skrypt kompilacji .EXE dla Windows 11 (PowerShell 7)
├── run_windows.bat           # Szybki launcher deweloperski dla Windows 11
├── timechain.spec            # Specyfikacja dystrybucyjna PyInstaller dla Windows 11 x64
├── requirements.txt          # Manifest zależności produkcyjnych
├── pyproject.toml            # Specyfikacja pakietu PEP 517/518 i mostka Maturin Rust
├── crates/veritas_core/      # Wysokowydajny moduł natywny Rust PyO3 (CSPRNG, DSP, Merkle)
├── scripts/veritas_integrity_gate.py  # Bramka CI: ślad integralności, nie certyfikat ustawy
└── test_*.py                 # Testy jednostkowe uruchamiane przez pytest
```
> **Uwaga architektoniczna:** Lekkie, bezgłowe jądro `veritas-lite` (Warstwa 1) zostało wydzielone do niezależnego pakietu `veritas-lite` (`Apache-2.0`) i nie jest duplikowane wewnątrz repozytorium desktopowego.

---

## Kompilacja do Samodzielnego Pliku .EXE (Windows 11 x64)

### 1-Klikowa Kompilacja Automatyczna

Uruchom jeden z dołączonych skryptów budowania:

* **Wiersz Poleceń (CMD):**
  ```cmd
  build_windows_exe.bat
  ```

* **PowerShell 7 / Windows PowerShell:**
  ```powershell
  .\build_windows_exe.ps1
  ```

Skrypt automatycznie:
1. Wykryje środowisko Python 3.12 / 3.11 / 3.10 x64,
2. Utworzy wirtualne środowisko `.venv`,
3. Wygeneruje wielorozdzielczy plik ikony `celtic_knot.ico`,
4. Zainstaluje zależności z `requirements.txt` oraz `maturin` i `pyinstaller`,
5. Skompiluje natywny rdzeń Rust (`crates/veritas_core`) w trybie release,
6. Zbuduje zoptymalizowany pakiet binarny za pomocą PyInstaller (`timechain.spec`).

Gotowy plik wykonywalny znajduje się w:
```
dist\VeritasTimechain\VeritasTimechain.exe
```

---

## Testy i Weryfikacja Jakości

Pakiet testów weryfikuje niezmienniki kryptograficzne, stałoczasowość, poprawność 256 presetów oraz integrację z urządzeniami HWI:

```bash
# Uruchomienie pakietu testów
pytest

# Kompilacja składniowa wszystkich plików Pythona
python3 -m py_compile *.py

# Testy jednostkowe rdzenia Rust (wymaga cargo)
cargo test --manifest-path crates/veritas_core/Cargo.toml
```

---

## Licencja

Projekt objęty licencją **Apache-2.0** (kod źródłowy i rdzeń Rust — szczegóły w plikach [LICENSE](LICENSE) oraz [NOTICE](NOTICE)) oraz **CC-BY-4.0** (dokumentacja i specyfikacje w `doc/`).  
Copyright (c) 2026 Wojciech Durmaj (adepthus).

## Integrity Gate (audit trail, not compliance)

Lokalna / CI bramka: `python scripts/veritas_integrity_gate.py --bundle … --content …` — exit 0 tylko przy zgodności paczki AI z treścią. To **audit trail integralności**, nie certyfikat zgodności regulacyjnej i nie werdykt semantyczny. Szablon: `.github/workflows/veritas-integrity.yml` (template; push GitHub nadal deferred). Szczegóły: `doc/QUICKSTART.md`.
