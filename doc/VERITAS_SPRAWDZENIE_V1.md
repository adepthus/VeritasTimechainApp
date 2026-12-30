# Sprawdzenie Veritas — CHECK-V1

**Status: STABLE v1.** Profil jest zawieszony. Lista kontroli, długości i algorytmy skrótu poniżej się nie ruszają. Zmiana któregokolwiek punktu wymaga profilu CHECK-V2. CHECK-V1 zostaje.

Polecenie jest wolnym audytem offline. Pieniądz nie jest tym narzędziem — rozdział jest w „Inny produkt”.

## Plik

```
python -m veritas_check <plik>
```

Jedyny argument to ścieżka do jednego pliku JSON, UTF-8, bez BOM. To profil CHECK-V1: wąski wycinek paczki `veritas_ai_bundle_v1`, który drugi klient odtwarza bez tego repozytorium. Plik niesie tekst zobowiązania, oba skróty, pełny Seal ID i dwuskładnikową masę epistemiczną. Podpis BIP-340 jest opcjonalny. Sieć, drugi plik i tip nie są argumentami.

Wektor w tym repozytorium: `test_vectors/check_v1/golden.json`.

## Stdout

Dozwolone są tylko dwa słowa. Każde kończy się LF (bajt `0x0A`), bez CR i bez niczego więcej:

- `zgodne`
- `niezgodne`

Przy błędzie wywołania stdout jest pusty.

## Kody wyjścia

| Kod | Wynik |
|-----|--------|
| 0 | zgodne |
| 1 | niezgodne |
| 2 | błąd wywołania |

Kontrakt między klientami to słowo na stdout. Stderr może nieść dokładnie jeden token i LF: `HASH_MISMATCH`, `SCHEMA`, `SEAL`, `SIGNATURE`, `SCORE_MISMATCH`, `LEGACY_NONCANONICAL`, `SCALAR_TRUTH`, `SELF_CERTIFIED`, `UNPINNED_VERIFIER`, `PQC_REQUIRED_DOWNGRADE_REJECTED`, `PQC_BACKEND_UNAVAILABLE`, `USAGE`. Przy zgodności stderr jest pusty. Pierwszy błąd wygrywa.

### Opcjonalne flagi CLI (parytet `veritas-lite v1.2.2` / `v1.3.0`)

Rdzeń profilu CHECK-V1 i format wyjścia (`zgodne`/`niezgodne`, kod `2` przy `USAGE`) pozostają niezmienione. Polecenie przyjmuje dodatkowo flagi twardego pinowania i trybu hybrydowego PQC:

- `--require-pqc` — wymaga podpisu hybrydowego `veritas/bundle-sig/v2` (BIP-340 + `SLH-DSA-SHA2-128s` lub `ML-DSA-87` na `veritas-lite >= 1.3.0`) oraz atestacji `v2`; odrzuca downgrade do `v1` tokenem `PQC_REQUIRED_DOWNGRADE_REJECTED`.
- `--expected-pubkey <64-lower-hex>` — pinuje klucz autora BIP-340.
- `--expected-pqc-pubkey <pin>` — pinuje klucz PQC autora (64-hex `SLH-DSA`, 3456-znakowy Base64 `ML-DSA-87` lub kompaktowy odcisk `sha256:<64-hex>`); implikuje `--require-pqc`.
- `--expected-verifier-pubkey <64-lower-hex>` i `--expected-verifier-pqc-pubkey <pin>` (powtarzalne / rozdzielane przecinkiem) — allowlista zewnętrznych weryfikatorów dla `CHALLENGED` / `SETTLED_*`. Bez nich CLI odrzuca stany zewnętrzne tokenem `UNPINNED_VERIFIER` (w trybie hybrydowym PQC wymagane są symetrycznie **obie** allowlisty).
- `--allow-unpinned-verifiers` — jawny opt-out z blokady `UNPINNED_VERIFIER` (ostrzeżenie: brak ochrony przed kluczami Sybil jednego aktora).

Parser JSON działa w trybie ścisłym (`veritas_lite._json_strict`), odrzucając duplikaty kluczy, `NaN`, `Infinity`, `-0.0`, nadmierną głębokość i BOM jako `SCHEMA`.

## Kontrole

1. **USAGE**, kod 2. Argumentów nie jest dokładnie jeden, ścieżka zaczyna się od `-`, plik nie istnieje albo nie jest zwykłym plikiem. Stderr: `USAGE`.
2. **SCHEMA.** Odczyt UTF-8 (BOM na początku odpada), jeden obiekt JSON. Pole `profile`, jeśli jest, to dokładnie `CHECK-V1`. Pole `schema`, jeśli jest, to dokładnie `veritas_ai_bundle_v1`. Wymagane jest co najmniej jedno z nich. Inne pola są ignorowane, chyba że punkt 3 je zakazuje.
3. **SCALAR_TRUTH.** `epistemic_mass` jest liczbą, napisem, boolem albo listą, albo na poziomie głównym jest klucz `mass`, `truth`, `truth_score`, `truth_value`, `truth_mass`, `epistemic_score`, `epistemic_truth`, `m_e` (wielkość liter bez znaczenia). Brak cichego mapowania na dwuskładnikową masę.
4. **LEGACY_NONCANONICAL.** Brak `epistemic_mass` albo wartość `null`, albo `m_irreversibility.params_version` nie jest dokładnie `irreversibility_params_v1`. Obiekt bez pary obiektów `m_irreversibility` i `m_verifiability` to **SCHEMA**, nie dziedzictwo.
5. **Masa.** Liczniki `confirmations_btc`, `confirmations_xbt` (legacy alias `confirmations_xtb`), `fee_sats`, `fidelity_bond_sats` są liczbami całkowitymi JSON ≥ 0 (nie bool). `dual_rail_final` jest boolem. `score` jest liczbą ≥ 0 (nie bool) i nie jest przeliczany z tipu ani z formuły. `m_verifiability.state` należy do `UNVERIFIED`, `CHALLENGED`, `SETTLED_BY_ORACLE`, `SETTLED_BY_CONSENSUS`. Dla `UNVERIFIED` pole `notice` zawiera zdanie `UNVERIFIED CONTENT: PoW anchor proves commitment irreversibility only, not semantic truth.` Inny stan przechodzi schemat dowodu niżej. Gdy przy `SETTLED_BY_ORACLE` albo `SETTLED_BY_CONSENSUS` każdy klucz w `verifier_pubkeys` albo `quorum_pubkeys` równa się `identity.taproot_xonly`, powód to **SELF_CERTIFIED** (wygrywa z pozostałymi błędami sekcji). Inaczej błąd sekcji to **SCHEMA**.
6. **SCHEMA pól profilu.** `content_utf8` napis. `content_sha256` i `content_blake2b` oraz `seal.hash_a`: dokładnie 64 znaki hex, bez spacji. `seal.height_a`: całkowite JSON ≥ 0. `seal.glyph` i `seal.epistemic_tag`: napisy (puste dozwolone). `seal.seal_id`: napis. `seal` jest obiektem.
7. **HASH_MISMATCH.** Bajty treści to UTF-8 wartości `content_utf8`. SHA-256 tych bajtów równa się `content_sha256` i `seal.hash_a`. BLAKE2b-256 tych bajtów równa się `content_blake2b`. Porównanie hex jest małymi literami. W tym profilu `seal.hash_a` jest skrótem treści, nie hashem bloku. `height_a` wchodzi tylko do preimage pieczęci.
8. **SEAL.** `seal_id` po małych literach to `blake2b_` i 64 hex. Wartość równa się BLAKE2b-256 z UTF-8 napisu `height:skrót:glyph:tag`, gdzie `height` jest dziesiętnym zapisem `height_a` bez zer wiodących, a `skrót` to `content_sha256` małymi literami. Pusty glyph daje dwa dwukropki pod rząd. Gramatyka `0x` + 16 hex albo `VERITAS-` + 8 hex jest **SEAL**, bez cichego przyjęcia.
9. **SIGNATURE**, tylko gdy `signatures.schnorr_hex` jest niepusty. `signatures` jest wtedy obiektem. Klucz x-only, 64 hex, bierze się z `signatures.pubkey`, a gdy go nie ma — z `identity.taproot_xonly`. Podpis ma 128 hex. Wiadomość to UTF-8 tych 64 znaków hex małymi literami. Weryfikacja to BIP-340 nad SHA-256 tej wiadomości (64 B podpisu, 32 B klucza). Błąd formatu albo weryfikacji: **SIGNATURE**. Brak pola, `null`, `{}` albo pusty `schnorr_hex` znaczy paczkę niepodpisaną i jest dozwolone. Lista podpisów to **SCHEMA**.
10. **FINAL, tylko gdy `l1` jest obiektem i `l1.intent` równa się `final_version_dual_rail`.** Inny intent jest pomijany. Brak `l1` jest dozwolony. Polecenie nie wymaga intencji FINAL ani żywego tipu. Sprawdzenie jest wewnętrzne, bez sieci i bez pytania, czy transakcja leży w najlepszym łańcuchu. `l1.rail` = `both_independent_utxo`. Dwa txid po 64 hex i różne od siebie: wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale — tu tylko składnia dwóch wyjść. BTC: `sighash` = `0x00` (małe litery po normalizacji), `fee_sats` całkowite > 0, `op_return_hex` parzysty hex od `6a`, skrypt ≤ 83 B (≤ 166 znaków hex), dane 1..80 B; bajt długości 1..75 oznacza push bezpośredni i długość skryptu `2 + n`; bajt `4c` to `OP_PUSHDATA1`, następny bajt `n` z zakresu 76..80 i długość skryptu `3 + n`. XBT (`xbt_protect`, legacy alias `xtb_protect`): `sighash` = `0x21`, `datacarrier` dokładnie liczba 0 (nie bool), brak `op_return_hex` i `op_return`, `fee_sats` całkowite > 0, opcjonalne `p2c` (`veritas_xbt_p2c_v1`, `0 B` danych on-chain). Błąd tej gałęzi: **SCHEMA**. `l1` obecne i niebędące obiektem: **SCHEMA**.

Gdy żaden punkt nie zadziała: stdout `zgodne`, kod 0.

Schemat dowodu dla stanu innego niż `UNVERIFIED` (punkt 5). Autor to `identity.taproot_xonly` (64 hex, małe litery przy porównaniu). Mechanizm i `evidence_ref` po obcięciu spacji, zamianie na małe litery i zamianie `-` oraz spacji na `_` nie mogą być żadnym z: `pow`, `proof_of_work`, `block_height`, `confirmations`, `dual_rail_final`, `final_version_dual_rail`, `fidelity_bond`, `op_return`, `ots`, `opentimestamps`. `evidence_ref` nie może zaczynać się od `height:`, `block:`, `confirmations:` ani `dual_rail`. Flagi `derived_from_dual_rail` i `derived_from_block_height` są zakazane. **CHALLENGED:** `challenge_txid` 64 hex albo niepuste `counter_seal_id` (gdy obu brak, 64-hex `evidence_ref` staje się txid, inny niepusty `evidence_ref` staje się `counter_seal_id`); `challenger_pubkey` 64 hex; `challenger_sig` 128 hex albo `challenge_bond_sats` > 0. **SETTLED_BY_ORACLE:** `mechanism` dokładnie `bitvm_fraud_proof`, `multiparty_witness_quorum` albo `level0_bonded_oracle`; `evidence_ref` i `resolution_hash` po 64 hex (`evidence_ref` może mieć jeden prefiks `txid:`, `sha256:` albo `0x`); `verifier_pubkeys` to lista 64-hex; co najmniej jeden klucz różny od autora, a przy `multiparty_witness_quorum` co najmniej dwa. **SETTLED_BY_CONSENSUS:** `mechanism` dokładnie `voice_power_kuhnian_window`; `evidence_ref` 64 hex z tym samym prefiksem; `window_blocks` całkowite ≥ 144 (nie bool); `quorum_pubkeys` co najmniej dwa klucze 64 hex różne od autora.

## Długości

- SHA-256 treści: 32 B, 64 hex.
- BLAKE2b-256 treści: 32 B, 64 hex.
- Seal ID: `blake2b_` (8 znaków) + 64 hex = 72 znaki. To pełny identyfikator L3, nie 16-hex odcisk z `OP_RETURN`.
- Klucz x-only: 32 B, 64 hex. Podpis Schnorra: 64 B, 128 hex.
- Gałąź FINAL: dane `OP_RETURN` 1..80 B, cały skrypt ≤ 83 B.

## Algorytm skrótu

Treść: SHA-256 (FIPS 180-4) oraz BLAKE2b-256 (RFC 7693, skrót 32 B, bez klucza, bez soli, bez personalizacji). Pieczęć: ten sam BLAKE2b-256 na preimage z punktu 8. Podpis: BIP-340 nad SHA-256 wiadomości z punktu 9. Trzeciego schematu nie ma.

Wektor złoty, 17 B UTF-8, znaki `Veritas CHECK-V1` i bajt LF: SHA-256 `2c4e10785a2f1adef98fe03f1aaabf922a2554b686a37ac5624276ef1401d2d6`; BLAKE2b-256 `0e97e3712ab350f3baa734014e2d026c987f132a2a9e22a4719652736ea73cc6`; preimage `0:2c4e10785a2f1adef98fe03f1aaabf922a2554b686a37ac5624276ef1401d2d6::CHECK-V1`; Seal ID `blake2b_2c9046d0737b03b4b1b073b7738043c9c7d00d9add97f9678523893d12c442e3`.

## Co znaczy „zgodne”

Strona trzecia z samego pliku przelicza ten sam bit: artefakt spełnia profil CHECK-V1.

## Czego „zgodne” nie gwarantuje

Prawdy treści, notariatu prawnego (w tym eIDAS), wypłacalności, bezpieczeństwa ani wyrównania AI, ani tego, że transakcja nadal leży w najlepszym łańcuchu. Proof-of-Work jest nieodwracalnym publicznym zobowiązaniem, nie prawdą. Bit nie mówi, że `score` zgadza się z żywym tipem.

## Inny produkt

Wolne, zawieszone polecenie zostaje audytorem, którego każdy może puścić ponownie. Płatnym produktem jest **Procedura kuratora Notary Desk**: usługa organizacyjna wokół zobowiązań — kto pieczętuje, retencja paczek, biurko sporów, ceremonia klucza oraz biurko dual-rail dla podmiotów, które już trzymają obie szyny (wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale). Sprzedaż obejmuje procedurę, wsparcie i SLA. Produkt używa gwarancji tego bitu i paczka, którą wydaje, musi przejść to samo polecenie. Nie wprowadza innego werdyktu, prawdy treści, kwalifikacji eIDAS ani wyrównania AI.

Przychód siedzi na procedurze i pieczy nad procesem; bit zostaje darmowy.
