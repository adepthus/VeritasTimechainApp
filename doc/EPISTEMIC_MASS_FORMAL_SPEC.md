# Specyfikacja Formalna Dwuskładnikowej Masy Epistemicznej $\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})$

**Status:** Kanoniczny Standard Architektury Veritas (v21.6.0, 2026-11-04)  
**Źródła kodu:** `veritas_engine.py`, `veritas_ai_bundle.py`, `veritas_ai_verify.py`, `dual_chain_wallet.py`  
**Testy referencyjne:** `test_epistemic_mass_decomposition.py`, `test_dual_rail_final_version.py`

---

## 0. Aksjomaty Nadrzędne (Niepodważalne Reguły Konstytucyjne)

1. **Aksjomat I (Zakres Proof-of-Work):**  
   **Proof-of-Work daje wyłącznie nieodwracalną sekwencję publicznych zobowiązań.** Nie rozstrzyga prawdziwości treści.
2. **Aksjomat II (Monotoniczność Kosztu Rewizji, Nie Prawdy):**  
   **Wcześniejszy blok zwiększa koszt rewizji zobowiązania.** Nie zwiększa automatycznie „prawdy” tego zobowiązania.
3. **Aksjomat III (Jawna Zależność od Mechanizmu Zewnętrznego):**  
   **Każde twierdzenie o „prawdzie” musi być jawnie oznaczone jako zależne od zewnętrznego mechanizmu weryfikacji.**

---

## 1. Formalna Dekompozycja $\mathcal{M}_E$

W architekturze Veritas pojęcie „masy epistemicznej” jest rygorystycznie zdefiniowane jako **uporządkowana para ortogonalnych składowych** (nigdy jako pojedynczy skalar utożsamiany z „prawdą”):

$$\mathcal{M}_E = \bigl(M_{\text{irreversibility}},\; M_{\text{verifiability}}\bigr) \in [0, \infty) \times \mathcal{V}$$

gdzie przestrzeń stanów weryfikowalności $\mathcal{V}$ jest zbiorem dyskretnym czterech stanów:

$$\mathcal{V} = \bigl\{\texttt{UNVERIFIED},\; \texttt{CHALLENGED},\; \texttt{SETTLED\_BY\_ORACLE},\; \texttt{SETTLED\_BY\_CONSENSUS}\bigr\}$$

Brak rzutowania do pojedynczego skalara oznacza, że **żadna skończona ani nieskończona wartość $M_{\text{irreversibility}}$ nie implikuje zmiany stanu $M_{\text{verifiability}}$**:

$$\forall\, M_{\text{irreversibility}} \in [0, \infty):\quad \frac{\partial M_{\text{verifiability}}}{\partial M_{\text{irreversibility}}} = 0$$

---

### 1.1. Składnik Pierwszy: $M_{\text{irreversibility}} \in [0, \infty)$ (Masa Nieodwracalności)

**Definicja semantyczna:**  
$M_{\text{irreversibility}}$ mierzy wyłącznie **termodynamiczny i kryptoeconomiczny koszt przepisania (rewizji) publicznego zobowiązania** zakotwiczonego w łańcuchu Proof-of-Work. Nie zawiera żadnej informacji o prawdziwości, rzetelności ani zgodności treści z rzeczywistością pozakryptograficzną.

**Zmienne wejściowe:**
- $h_{\text{anchor}, B}, h_{\text{tip}, B} \in \mathbb{N}_0$ — wysokość bloku kotwicy i bieżący tip na szynie danych **BTC (L1-B, SHA-256d)**,
- $h_{\text{anchor}, A}, h_{\text{tip}, A} \in \mathbb{N}_0$ — wysokość bloku kotwicy i bieżący tip na czystej szynie pieniądza **XBT (L1-A, BLAKE2b, `datacarrier=0`)**,
- $\Delta h_B = \max(0, h_{\text{tip}, B} - h_{\text{anchor}, B})$ — głębokość potwierdzeń na szynie BTC (`confirmations_btc`),
- $\Delta h_A = \max(0, h_{\text{tip}, A} - h_{\text{anchor}, A})$ — głębokość potwierdzeń na szynie XBT (`confirmations_xbt`, legacy alias odczytu `confirmations_xtb`),
  *(jedyna kanoniczna konwencja: pola `confirmations_btc` / `confirmations_xbt` w paczce i w kodzie niosą $\Delta h$; kotwica w bloku tipu ma $\Delta h = 0$, a tip poniżej kotwicy daje $\Delta h = 0$ bez wyjątku. Pole `confirmations` z Bitcoin Core RPC, równe $\Delta h + 1$, jest przeliczane na $\Delta h$; `depth_convention = "delta_h = max(0, h_tip - h_anchor)"`)*,
- $\mathbb{I}_{\text{dual}} \in \{0, 1\}$ — indykator trybu **Dual-Rail Finality („Ostatnia Wersja”)**: równy $1$ wtedy i tylko wtedy, gdy zobowiązanie opłacono równolegle z dwóch niezależnych, po-podziałowych (post-split) wyjść UTXO na L1-B (`NOTARY`, sighash `0x00`, `OP_RETURN` $\le 83\text{ B}$) i L1-A (`PROTECT`, sighash `0x21`, `datacarrier=0`, opcjonalnie BIP-341 Taproot Silent Commitment `XBT-P2C-v1` o `0 B` danych on-chain) pod tym samym kluczem BIP-86 (`m/86'/0'/0'`),
- $F_{\text{sats}} = F_{\text{BTC}} + F_{\text{XBT}} \ge 0$ — łączna uiszczona opłata górnicza w satoshi (`fee_sats`),
- $B_{\text{sats}} \ge 0$ — wielkość kaucji wierności (*Fidelity Bond* Taproot) w satoshi (`fidelity_bond_sats`).

**Jawny wzór obliczeniowy (warstwa L3 w `veritas_engine.compute_irreversibility_mass`):**

$$M_{\text{irreversibility}}\bigl(\Delta h_B, \Delta h_A, \mathbb{I}_{\text{dual}}, F_{\text{sats}}, B_{\text{sats}}\bigr) = \gamma_{\text{rail}}\bigl(\mathbb{I}_{\text{dual}}\bigr) \cdot \Bigl( W_{\text{depth}}\bigl(\Delta h_B, \Delta h_A, \mathbb{I}_{\text{dual}}\bigr) + W_{\text{fee}}\bigl(F_{\text{sats}}\bigr) + W_{\text{bond}}\bigl(B_{\text{sats}}\bigr) \Bigr)$$

gdzie poszczególne wyrazy mają postać:
1. **Składowa głębokości PoW ($W_{\text{depth}}$):**
   $$W_{\text{depth}} = \ln\bigl(1 + \Delta h_B\bigr) + \mathbb{I}_{\text{dual}} \cdot \ln\bigl(1 + \Delta h_A\bigr)$$
   *(dla pojedynczej kotwicy na XBT bez BTC dopuszcza się symetrycznie $\ln(1 + \Delta h_A)$)*,
2. **Składowa opłaty transakcyjnej ($W_{\text{fee}}$):**
   $$W_{\text{fee}} = 0.25 \cdot \ln\left(1 + \frac{F_{\text{sats}}}{1000}\right)$$
3. **Składowa kaucji wierności ($W_{\text{bond}}$):**
   $$W_{\text{bond}} = 1.50 \cdot \ln\left(1 + \frac{B_{\text{sats}}}{100\,000}\right)$$
4. **Mnożnik sprzężenia dwunarządowego ($\gamma_{\text{rail}}$):**
    $$\gamma_{\text{rail}}(\mathbb{I}_{\text{dual}}) = \begin{cases} 1.50 & \text{gdy } \mathbb{I}_{\text{dual}} = 1 \text{ (Dual-Rail Finality / Ostatnia Wersja)}, \\ 1.00 & \text{gdy } \mathbb{I}_{\text{dual}} = 0 \text{ (Single-Rail)}. \end{cases}$$

**Parametry projektowe (`IRREVERSIBILITY_PARAMS_V1`, `params_version = "irreversibility_params_v1"`):**  
Stałe $\gamma(1) = 1.50$, $\gamma(0) = 1.00$, $0.25$, $1.50$, $1000$ i $100\,000$ są parametrami projektowymi warstwy L3 (UI / scoring), wybranymi arbitralnie — nie wynikają z konsensusu ani z modelu ataku. Są zebrane w jednym zestawie `veritas_engine.IRREVERSIBILITY_PARAMS_V1`, a paczka zapisuje `epistemic_mass.m_irreversibility.params_version`. **Wynik jest indeksem porządkującym, a nie jednostką fizyczną**; wyniki wolno porównywać wyłącznie w obrębie tej samej `params_version`.

> **Uwaga architektoniczna (`v1` zamrożone vs. cel `irreversibility_params_v2`):** Sumowanie niewspółmiernych osi ($\Delta h_B$, $\Delta h_A$, $F_{\text{sats}}$, $B_{\text{sats}}$) arbitralnymi wagami narusza zasadę nieskalaryzacji Korzybskiego; dlatego `irreversibility_params_v1` jest zamrożone wyłącznie dla kompatybilności wstecznej profilu `CHECK-V1`. Docelowa specyfikacja **`irreversibility_params_v2`** (cel migracyjny opisany w specyfikacji `veritas-lite v1.3`, jeszcze nieaktywowany domyślnie w stabilnych paczkach `v1`) zastępuje ważony skalar nieskalaryzowanym wektorem składowych z częściowym porządkiem Pareto.

**Własności matematyczne, uzasadnienie skali $\ln(1+x)$ i ograniczenia:**
- **Uzasadnienie skali logarytmicznej $\ln(1 + x)$:**
  1. *Odzwierciedlenie wykładniczego spadku prawdopodobieństwa głębokiej reorganizacji PoW:* W modelu bezpieczeństwa łańcucha Proof-of-Work prawdopodobieństwo nadpisania historii maleje wykładniczo z głębokością potwierdzeń ($P_{\text{reorg}} \propto e^{-\lambda \Delta h}$), co w skali informacyjnej (natach nieodwracalności) przekłada się na wzrost $\ln(1 + \Delta h)$.
  2. *Ochrona przed dominacją pojedynczego wieloryba kapitałowego nad czasem:* Zastosowanie $\ln(1 + x)$ do członów $F_{\text{sats}}$ i $B_{\text{sats}}$ wymusza malejącą użyteczność krańcową kapitału, zapobiegając sytuacji, w której pojedynczy podmiot dysponujący ogromnym kapitałem mógłby w bloku $\Delta h = 0$ zdominować skumulowany czas i pracę haszującą globalnej sieci.
- **Monotoniczność względem potwierdzeń:**
  $$\frac{\partial M_{\text{irreversibility}}}{\partial \Delta h_B} = \frac{\gamma_{\text{rail}}}{1 + \Delta h_B} > 0, \qquad \frac{\partial M_{\text{irreversibility}}}{\partial \Delta h_A} = \frac{\gamma_{\text{rail}} \cdot \mathbb{I}_{\text{dual}}}{1 + \Delta h_A} \ge 0$$
- **Reorganizacja łańcucha:** $M_{\text{irreversibility}}$ jest liczona z aktualnie obserwowanych tipów, więc po reorgu (cofnięcie tipu lub usunięcie bloku kotwicy) spada przy najbliższym przeliczeniu. Monotoniczność obowiązuje tylko wzdłuż kanonicznego łańcucha bez reorganizacji. Jawne śledzenie osieroconych kotwic i dowodów jest poza zakresem v1.
- **Monotoniczność względem kosztu ekonomicznego:**
  $$\frac{\partial M_{\text{irreversibility}}}{\partial F_{\text{sats}}} > 0, \qquad \frac{\partial M_{\text{irreversibility}}}{\partial B_{\text{sats}}} > 0$$
- **Zerowy wpływ na weryfikowalność (Izolacja Ortogonalna):**  
  Zarówno użycie **Dual-Rail Finality ($\mathbb{I}_{\text{dual}} = 1$)**, jak i zablokowanie dowolnie dużego **Fidelity Bond ($B_{\text{sats}} \gg 0$)** zwiększają wyłącznie $M_{\text{irreversibility}}$ (oraz ekonomiczny koszt wystawienia pieczęci). W kodzie kaucja jest polem `fidelity_bond_sats`, nie skryptem slashingu. Oba mają **ściśle zerowy wpływ ($\Delta M_{\text{verifiability}} = 0$) na $M_{\text{verifiability}}$**.

---

### 1.2. Składnik Drugi: $M_{\text{verifiability}} \in \mathcal{V}$ (Stan / Masa Weryfikowalności i Schemat `verifiability_evidence` v1)

**Definicja semantyczna:**  
$M_{\text{verifiability}}$ reprezentuje status rozstrzygnięcia treści względem jawnego, publicznego i niezależnego od samego PoW mechanizmu weryfikacji.

**Kluczowa zasada anty-subiektywności (*Anti-Self-Certification Rule*):**  
Autor zobowiązania (`claimant_pubkey == identity.taproot_xonly`) **NIGDY nie może sam jednostronnie przenieść własnego twierdzenia** do stanu `SETTLED_BY_ORACLE` ani `SETTLED_BY_CONSENSUS`. Każda próba samocertyfikacji (w której `verifier_pubkeys == [claimant_pubkey]` lub brak wymaganej liczby niezależnych weryfikatorów/kuratorów różnych od `claimant_pubkey`) jest odrzucana w trybie *fail-closed*.

**Definicja stanów w $\mathcal{V}$ i minimalny schemat autoryzacji dowodu (`verifiability_evidence` v1):**

| Stan (`VerifiabilityState`) | Definicja formalna | Minimalny schemat autoryzacji dowodu (`verifiability_evidence` v1) |
|---|---|---|
| `UNVERIFIED` | Brak zewnętrznego mechanizmu weryfikacji treści lub brak rozstrzygnięcia. **Domyślny stan każdej nowej kotwicy `OP_RETURN`, OTS, Exlibris oraz każdej „Ostatniej Wersji” (*Dual-Rail Finality*).** | Brak (`mechanism = None`, `evidence_ref = None`) |
| `CHALLENGED` | Istnieje aktywne wyzwanie (*challenge*), dowód sprzeczności lub konkurencyjna kotwica kwestionująca twierdzenie przed rozstrzygnięciem. | Uprawniony dowolny podmiot przedstawiający: (1) `challenge_txid` (64-hex na L1) lub niepusty `counter_seal_id`, (2) `challenger_pubkey` (64-hex x-only) oraz (3) podpis Schnorra `challenger_sig` (128-hex) lub kaucję wyzwania `challenge_bond_sats > 0`. |
| `SETTLED_BY_ORACLE` | Twierdzenie rozstrzygnięte przez deterministyczny lub kaucyjny mechanizm zewnętrzny. | (1) `mechanism` należący do dozwolonych klas deterministycznych: `{"bitvm_fraud_proof", "multiparty_witness_quorum", "level0_bonded_oracle"}`, (2) `evidence_ref`: 64-hex `txid` lub `sha256` artefaktu rozstrzygającego, (3) `verifier_pubkeys`: lista 64-hex kluczy x-only zawierająca co najmniej jeden klucz niezależny od autora (`verifier_pubkey != claimant_pubkey`; dla `multiparty_witness_quorum` minimum $M \ge 2$ niezależnych kluczy), (4) `resolution_hash`: 64-hex skrót werdyktu. |
| `SETTLED_BY_CONSENSUS` | Twierdzenie rozstrzygnięte przez jawny, publiczny proces arbitrażu kuratorskiego (*VoicePower + Kuhnian Window*). | (1) `mechanism == "voice_power_kuhnian_window"`, (2) `evidence_ref`: 64-hex skrót zamkniętego okna arbitrażowego, (3) `window_blocks >= 144` (minimum 1 doba na L1-B), (4) `quorum_pubkeys`: lista 64-hex kluczy x-only obejmująca $\ge 2$ niezależnych kuratorów różnych od `claimant_pubkey`. |

**Nieprzekraczalna reguła derywacji (Non-Derivability Rule):**  
Stan $M_{\text{verifiability}}$ **nigdy nie może być wywnioskowany ani podniesiony** z:
- samej wysokości bloku ($h_{\text{anchor}}$) lub wieku kotwicy (*Temporal Mass* / efekt Lindy'ego),
- liczby potwierdzeń PoW ($\Delta h_B, \Delta h_A$),
- wielkości opłaty górniczej ($F_{\text{sats}}$) lub wielkości kaucji wierności ($B_{\text{sats}}$),
- użycia trybu **Dual-Rail Finality (`final_version_dual_rail`)**,
- jednostronnego oświadczenia autora roszczenia (`claimant_pubkey`).

### 1.3. Granica zaufania schematu `verifiability_evidence` v1

Schemat v1 jest **wyłącznie filtrem formalnym**: sprawdza składnię (klasy mechanizmów, 64-hex referencje, liczności kluczy, `window_blocks`) oraz zakaz samocertyfikacji autora (`claimant_pubkey`). Schemat v1:
- **nie definiuje**, kto jest uprawnionym weryfikatorem w `bitvm_fraud_proof`, `multiparty_witness_quorum` ani `level0_bonded_oracle` (dowolny klucz różny od autora przechodzi filtr składniowy),
- **nie zapobiega zmowie** dwóch lub więcej podmiotów, z których żaden nie jest autorem roszczenia.

Autoryzacja weryfikatorów i odporność na zmowę należą do **zewnętrznego protokołu** (weryfikacja programu BitVM, rejestr kaucji, reguły kworum). Veritas jedynie przechowuje i pokazuje referencję (`evidence_ref`, `resolution_hash`, klucze). Dlatego każdy raport i linia HUD dla `SETTLED_*` zawiera jawną klauzulę `EXTERNAL_TRUST_NOTICE` (pole `m_verifiability.trust_boundary`): rozstrzygnięcie zależy od zewnętrznego mechanizmu `<mechanism>`. Veritas **nie utrzymuje** listy „zaufanych kluczy”.

**Domknięcie granicy Sybil jednego aktora w CLI (`UNPINNED_VERIFIER`, parytet `veritas-lite v1.3.0`):** Sam warunek `verifier_pubkey != claimant_pubkey` blokuje wyłącznie samocertyfikację tym samym kluczem, ale nie odróżnia niezależnego weryfikatora od pary kluczy Sybil wygenerowanej przez autora. Dlatego weryfikatory CLI (`veritas_ai_verify`, `veritas_check`) domyślnie działają w trybie **fail-closed** (`UNPINNED_VERIFIER`) dla stanów `CHALLENGED` / `SETTLED_*`, wymagając jawnej allowlisty `--expected-verifier-pubkey` (a w trybie hybrydowym PQC `--require-pqc` symetrycznie **obu** allowlist: `--expected-verifier-pubkey` oraz `--expected-verifier-pqc-pubkey`, również w postaci skrótu `sha256:`), chyba że audytor świadomie przekaże `--allow-unpinned-verifiers`.

---

## 2. Reguły Aktualizacji i Automat Stanów

### 2.1. Automat przejść stanowych dla $M_{\text{verifiability}}$

```text
                       ┌──────────────────────┐
   Nowa kotwica PoW    │                      │
  (Single lub Dual) ──►│      UNVERIFIED      │◄──(Brak ważnego dowodu: fail-closed)
                       │                      │
                       └──┬────────┬────────┬─┘
                          │        │        │
        [challenge_proof] │        │        │ [consensus_proof: mechanism + evidence_ref]
                          ▼        │        ▼
               ┌──────────────┐    │   ┌──────────────────────┐
               │  CHALLENGED  │    │   │ SETTLED_BY_CONSENSUS │
               └──────┬───┬───┘    │   └──────────────────────┘
                      │   │        │               ▲
                      │   └────────┼───────────────┘
                      │            │ [consensus_resolution]
                      │            ▼
                      │   ┌──────────────────────┐
                      └──►│  SETTLED_BY_ORACLE   │
      [oracle_resolution] └──────────────────────┘
```

### 2.2. Formalne reguły aktualizacji w czasie dyskretnym (blok po bloku)

1. **Przy dołączeniu nowego bloku ($\Delta h \leftarrow \Delta h + 1$):**
   $$M_{\text{irreversibility}}^{(t+1)} > M_{\text{irreversibility}}^{(t)}, \qquad M_{\text{verifiability}}^{(t+1)} = M_{\text{verifiability}}^{(t)}$$
   Kolejne bloki zwiększają wyłącznie koszt rewizji historii ($M_{\text{irreversibility}}$), pozostawiając stan weryfikowalności bez zmian. Reguła dotyczy kanonicznego łańcucha bez reorganizacji; po reorgu wartość liczona z nowego tipu spada przy najbliższym przeliczeniu (§1.1).
2. **Przy dołączeniu transakcji Dual-Rail Finality ($\mathbb{I}_{\text{dual}}: 0 \to 1$) lub zwiększeniu Fidelity Bond ($B_{\text{sats}} \uparrow$):**
   $$M_{\text{irreversibility}} \uparrow, \qquad M_{\text{verifiability}} \text{ pozostaje } \texttt{UNVERIFIED} \text{ (o ile brak zewnętrznego dowodu).}$$
3. **Warunek konieczny przejścia do `CHALLENGED`, `SETTLED_BY_ORACLE` lub `SETTLED_BY_CONSENSUS` (Schemat `verifiability_evidence` v1):**
   Funkcja przejścia $\delta(s, e, \text{pk}_{\text{claimant}})$ akceptuje przejście ze stanu $s$ do stanu $s' \neq \texttt{UNVERIFIED}$ **wtedy i tylko wtedy**, gdy dostarczony obiekt dowodowy $e = \texttt{verifiability\_evidence}$ spełnia regułę anty-subiektywności (*Anti-Self-Certification Rule*) oraz minimalny schemat autoryzacji (`validate_verifiability_evidence`):
   - **Dla `CHALLENGED`:** $(\text{is\_hex64}(e.\texttt{challenge\_txid}) \lor e.\texttt{counter\_seal\_id} \neq \varnothing) \land \text{is\_hex64}(e.\texttt{challenger\_pubkey}) \land (\text{is\_hex128}(e.\texttt{challenger\_sig}) \lor e.\texttt{challenge\_bond\_sats} > 0)$.
   - **Dla `SETTLED_BY_ORACLE`:** $e.\texttt{mechanism} \in \{\texttt{bitvm\_fraud\_proof}, \texttt{multiparty\_witness\_quorum}, \texttt{level0\_bonded\_oracle}\} \land \text{is\_hex64}(e.\texttt{evidence\_ref}) \land \text{is\_hex64}(e.\texttt{resolution\_hash}) \land \bigl|\{k \in e.\texttt{verifier\_pubkeys} : k \neq \text{pk}_{\text{claimant}}\}\bigr| \ge M_{\min}$ (gdzie $M_{\min} = 2$ dla `multiparty_witness_quorum` oraz $M_{\min} = 1$ dla pozostałych klas).
   - **Dla `SETTLED_BY_CONSENSUS`:** $e.\texttt{mechanism} = \texttt{voice\_power\_kuhnian\_window} \land \text{is\_hex64}(e.\texttt{evidence\_ref}) \land e.\texttt{window\_blocks} \ge 144 \land \bigl|\{k \in e.\texttt{quorum\_pubkeys} : k \neq \text{pk}_{\text{claimant}}\}\bigr| \ge 2$.
   W przypadku niespełnienia warunku weryfikator (`veritas_ai_verify.py`) działa w trybie **fail-closed**: odrzuca pakiet z błędem walidacji, a silnik (`veritas_engine.py`) wymusza stan `UNVERIFIED`.

---

## 3. Format Prezentacji w Raporcie Weryfikacji, Paczce JSON, HUD i Notary Desk

### 3.1. Kanoniczny schemat JSON w `veritas_ai_bundle_v1`

Każda paczka `veritas_ai_bundle_v1` zawiera słownik `"epistemic_mass"` jawnie rozdzielający oba składniki:

```json
"epistemic_mass": {
  "m_irreversibility": {
    "score": 12.8451,
    "unit": "veritas_pow_commitment_index_l3",
    "params_version": "irreversibility_params_v1",
    "depth_convention": "delta_h = max(0, h_tip - h_anchor)",
    "confirmations_btc": 144,
    "confirmations_xbt": 144,
    "dual_rail_final": true,
    "fee_sats": 4242,
    "fidelity_bond_sats": 1000000,
    "semantics": "Ordering index (not a physical unit) of the cost of revising the public commitment, computed from the currently observed tips. Does NOT measure truth of content."
  },
  "m_verifiability": {
    "state": "UNVERIFIED",
    "mechanism": null,
    "evidence_ref": null,
    "notice": "UNVERIFIED CONTENT: PoW anchor proves commitment irreversibility only, not semantic truth."
  }
}
```

Dla `SETTLED_*` obiekt `m_verifiability` zawiera dodatkowo `"trust_boundary"` z treścią `EXTERNAL_TRUST_NOTICE` (np. `"EXTERNAL TRUST: settlement depends on external mechanism bitvm_fraud_proof. ..."`).

### 3.2. Kanoniczny format tekstowy w raporcie weryfikacji (`veritas_ai_verify` / Notary Desk)

Dla stanu `UNVERIFIED` (niezależnie od tego, jak wysoka jest wartość $M_{\text{irreversibility}}$):

```text
EPISTEMIC MASS M_E = (M_irreversibility, M_verifiability):
  [1] M_irreversibility : 12.8451 (dh_btc=144, dh_xbt=144, dual_rail_final=True, fee=4242 sats, bond=1000000 sats, params=irreversibility_params_v1)
      -> Mierzy wyłącznie koszt rewizji publicznego zobowiązania (PoW + koszt ekonomiczny); indeks porządkujący, nie jednostka fizyczna.
  [2] M_verifiability   : UNVERIFIED (mechanism=none, evidence_ref=none)
      -> UWAGA / OSTRZEŻENIE: UNVERIFIED CONTENT: PoW anchor proves commitment irreversibility only, not semantic truth.
```

Dla stanu `SETTLED_BY_ORACLE` lub `SETTLED_BY_CONSENSUS`:

```text
EPISTEMIC MASS M_E = (M_irreversibility, M_verifiability):
  [1] M_irreversibility : 12.8451 (dh_btc=144, dh_xbt=144, dual_rail_final=True, fee=4242 sats, bond=1000000 sats, params=irreversibility_params_v1)
      -> Mierzy wyłącznie koszt rewizji publicznego zobowiązania (PoW + koszt ekonomiczny); indeks porządkujący, nie jednostka fizyczna.
  [2] M_verifiability   : SETTLED_BY_ORACLE (mechanism=bitvm_fraud_proof, evidence_ref=9f8e...1a2b)
      -> Status zewnętrznego mechanizmu: DEPENDENT ON EXTERNAL MECHANISM (SETTLED_BY_ORACLE): ... EXTERNAL TRUST: settlement depends on external mechanism bitvm_fraud_proof. verifiability_evidence v1 checks syntax and claimant self-certification only; it does not authorize verifiers or prevent collusion between non-claimant parties.
```

### 3.3. Kompaktowy format HUD oraz Cyfrowe Biurko Notariusza (`VeritasNotaryDeskDialog`)

- **HUD:**
  - Gdy $M_{\text{verifiability}} = \texttt{UNVERIFIED}$:  
    `M_E: IRREV=12.85 | VERIF=UNVERIFIED [PoW ≠ Truth]`
  - Gdy $M_{\text{verifiability}} = \texttt{SETTLED\_BY\_ORACLE}$:  
    `M_E: IRREV=12.85 | VERIF=SETTLED_BY_ORACLE (bitvm_fraud_proof) [depends on external mechanism: bitvm_fraud_proof]`
- **Okno Notary Desk (`qt_dialogs.VeritasNotaryDeskDialog`) i raport pieczęci:**
  Wyświetlane są dwa osobne wiersze:
  - `Masa nieodwracalności (M_irreversibility)`
  - `Stan weryfikowalności (M_verifiability: UNVERIFIED — PoW ≠ Prawda)`; dla `SETTLED_*` pod wierszem stanu pojawia się `EXTERNAL_TRUST_NOTICE` z nazwą mechanizmu.

### 3.4. Kompatybilność wsteczna (paczki bez dwuskładnikowej sekcji)

- Paczka bez sekcji `epistemic_mass` **nie jest** po cichu mapowana do modelu $\mathcal{M}_E$ (weryfikator niczego nie syntetyzuje). `veritas_ai_verify` raportuje `epistemic_mass_status = "LEGACY_NONCANONICAL"`; kontrole kryptograficzne (skróty, `seal_id`, podpis Schnorra) nadal działają i mogą przejść, ale raport mówi, że masa nie jest kanoniczna.
- Ten sam status dostaje sekcja dwuskładnikowa bez znanej `m_irreversibility.params_version` (wynik nieporównywalny z kanonicznym).
- Flaga CLI `--require-canonical-mass` (`verify_bundle_dict(..., require_canonical_mass=True)`) zamienia `LEGACY_NONCANONICAL` w błąd.
- Pojedynczy skalar (`epistemic_mass` jako liczba / tekst / bool / lista albo pole najwyższego poziomu typu `mass`, `truth`, `truth_score`) jest **odrzucany** — to błąd, nie status legacy.
- `veritas_engine.compute_legacy_epistemic_mass_decay` pozostaje wyłącznie jako funkcja *legacy, non-canonical*; kanoniczne ścieżki (`compute_epistemic_mass`, `build_epistemic_mass_section`, `veritas_ai_verify`) jej nie wywołują.

---

## 4. Lista Zakazanych Uproszczeń Językowych (Czerwone Linie Semantyczne)

W kodzie, interfejsie użytkownika, dokumentacji technicznej i materiałach publicznych **bezwzględnie zakazuje się** następujących sformułowań:

| Zakazane uproszczenie (BŁĄD KATEGORIALNY) | Wymagana forma kanoniczna (POPRAWNIE) |
|---|---|
| „Więcej bloków = większa prawda twierdzenia” | „Więcej bloków = wyższy koszt rewizji zobowiązania ($M_{\text{irreversibility}}$); prawdziwość treści zależy od zewnętrznego mechanizmu ($M_{\text{verifiability}}$).” |
| „Proof-of-Work dowodzi prawdziwości dokumentu” | „Proof-of-Work dowodzi wcześniejszości, integralności skrótu i nieodwracalności publicznego zobowiązania.” |
| „Ostatnia Wersja (Dual-Rail Finality) gwarantuje, że treść jest prawdziwa” | „Ostatnia Wersja (Dual-Rail Finality) dowodzi równoległego kosztu na obu narządach (BTC + XBT) pod jednym kluczem BIP-86, maksymalizując $M_{\text{irreversibility}}$, przy stanie treści `UNVERIFIED` do czasu zewnętrznej weryfikacji.” |
| „Fidelity Bond czyni informację prawdziwą” | „Fidelity Bond podnosi koszt ekonomiczny fałszywego zobowiązania ($M_{\text{irreversibility}}$). W kodzie jest to pole `fidelity_bond_sats`, nie skrypt slashingu.” |
| Prezentowanie pojedynczej liczby `M_E = 0.95` jako „wskaźnika prawdy” | Prezentowanie pary $\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})$ z jawnym statusem weryfikowalności (`UNVERIFIED` / `CHALLENGED` / `SETTLED_*`). |

---

## 5. Podsumowanie Wdrożenia w Kodzie i Testach

1. **`veritas_engine.py`:**
   - Zdefiniowano `VerifiabilityState` (`UNVERIFIED`, `CHALLENGED`, `SETTLED_BY_ORACLE`, `SETTLED_BY_CONSENSUS`), stałą ostrzegawczą `UNVERIFIED_CONTENT_NOTICE` oraz niemutowalną strukturę `EpistemicMass`.
   - Dodano funkcję `compute_irreversibility_mass(...)` (z $\Delta h = \max(0, h_{\text{tip}} - h_{\text{anchor}})$ i parametrami `IRREVERSIBILITY_PARAMS_V1`) oraz dwuskładnikową funkcję `compute_epistemic_mass(...)`, która nie korzysta z `compute_legacy_epistemic_mass_decay`.
   - Dodano formatery `format_epistemic_mass_report(...)` oraz `format_epistemic_mass_hud(...)` (z `EXTERNAL_TRUST_NOTICE` dla `SETTLED_*`).
2. **`veritas_ai_bundle.py`:**
   - Dodano funkcję `build_epistemic_mass_section(...)` oraz zintegrowano ją z `build_ai_bundle(...)`, dzięki czemu każda generowana paczka `veritas_ai_bundle_v1` zawiera jawnie rozdzielone pola `"m_irreversibility"` i `"m_verifiability"` wraz z ostrzeżeniem `UNVERIFIED_CONTENT_NOTICE` dla stanu `UNVERIFIED`.
3. **`veritas_ai_verify.py`:**
   - Dodano funkcję `validate_epistemic_mass_section(...)` oraz włączono ją do `verify_bundle_dict(...)` i wyjścia CLI `main()`.
   - Weryfikator odrzuca pakiety ze skalarnym `epistemic_mass`, pakiety deklarujące `SETTLED_*` bez `mechanism` i `evidence_ref`, oraz próby wyprowadzenia stanu `SETTLED_*` z samego `dual_rail_final` lub wysokości bloku.
   - Paczki bez kanonicznej sekcji oznacza `epistemic_mass_status = "LEGACY_NONCANONICAL"` (§3.4); `--require-canonical-mass` je odrzuca.
4. **`test_epistemic_mass_decomposition.py`:**
   - Zestaw testów jednostkowych weryfikujących wszystkie 5 aksjomatów i wymagań formalnych.
