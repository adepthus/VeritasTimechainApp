# Exlibris Bitcoina / Epistemic Exlibris
## Veritas Timechain Suite — Specyfikacja pojęciowa (modus operandi)

> *Klasyczny exlibris mówi: „ta książka należy do…”.  
> Epistemic Exlibris mówi: „ten hash, ta tożsamość, ta kotwica PoW — da się sprawdzić bez nas.”*

Kanoniczne ujęcie filozoficzne: [`PHILOSOPHY.md` §5c](../PHILOSOPHY.md).  
Warstwy kotwiczenia: [`ARCHITECTURE.md`](../ARCHITECTURE.md) §1.  
Dual-chain (pieniądz vs szyna danych): [`DUAL_CHAIN_IDENTITY_ARCHITECTURE.md`](DUAL_CHAIN_IDENTITY_ARCHITECTURE.md).

---

## 1. Definicja

**Epistemic Exlibris** (termin Veritas) to kryptograficzny znak własności i proweniencji na artefakcie cyfrowym, związany z nieodwracalnym rejestrem Proof-of-Work. Nie jest metadaną marketingową ani naklejką w UI — jest powtarzalnym dowodem: *hash treści + tożsamość + pieczęć + kotwica czasowa*.

| Nazwa | Rola |
|---|---|
| **Epistemic Exlibris** | Kanoniczny termin filozofii Veritas |
| Exlibris on-chain | Emfaza na publiczną kotwicę Bitcoin |
| Proofplate | Metafora „płytki dowodowej” / proofplate |
| Seal of Custody | Emfaza na custody bez powiernika (nienadzorowane) |

W produkcie: sygnały HUD **EXL / SEAL** oraz ścieżka **Intent Desk → Notary Desk**.

---

## 2. Analogia i skok kategorii

| Klasyczny exlibris | Exlibris Bitcoina |
|---|---|
| Znak w książce | Pieczęć na hashu artefaktu |
| Papier, atrament, egzemplarz | Bajty + klucz + łańcuch |
| Wiarygodność społeczna / katalog | Weryfikacja kryptograficzna $O(1)$ |
| Kradzież egzemplarza | Kopia bajtów tania; *fałszywe* powiązanie z tożsamością i PoW — kosztowne |

Skok kategorii: z „oznaczenia kopii” na **zobowiązanie w czasie** — agent (człowiek lub system) wiąże twierdzenie o artefakcie z rejestrem, którego nie da się bezkosztowo przepisać.

---

## 3. Funkcje (co musi robić)

1. **Własność nienadzorowana** — powiązanie z kluczem (BIP-86 Taproot / profil tożsamości), nie z kontem SaaS.
2. **Proweniencja** — łańcuch: treść → hash → kto pieczętował → kiedy (kotwica).
3. **Nieodwracalność czasowa** — L1 (konsensus / `OP_RETURN` na szynie danych), L2 (OTS / RFC 3161), L3 (ASMP Seal ID); każde kolejne potwierdzenie bloku zwiększa masę epistemiczną $M_E$.
4. **Oryginał vs kopia** — rozróżnienie nie przez zakaz kopiowania, lecz przez **hash + tożsamość + łańcuch**: ta sama treść i ten sam dowód są weryfikowalne; inna treść nie dziedziczy pieczęci.
5. **Opcjonalny fidelity bond** — kaucja wierności Taproot podnosi $V_P$ / koszt kłamstwa; nie jest obowiązkowa dla samego exlibrisu.
6. **Zobowiązanie przenoszalne** — sukcesja podpisu / klucza może przenieść custodię dowodu; to nie jest licencja DRM.
7. **Publiczna weryfikowalność** — trzecia strona sprawdza lokalnie (`OK` / `FAIL`) bez telefonu do Veritas.

---

## 4. Granice (czego świadomie nie robi)

| Zakaz kategorii | Uzasadnienie |
|---|---|
| **DRM / blokada odczytu** | Exlibris dowodzi; nie cenzuruje lokalnego użytku pliku. |
| **Serwer Veritas jako warunek posiadania** | Suwerenność pulpitu; fail-closed; brak telemetrii jako wymogu. |
| **Sąd praw autorskich** | Dowód integralności i wcześniejszości ≠ orzeczenie o copyright, licencji ani fair use. |

Komunikacja partnerska pozostaje zgodna z regułą pakietu: sprzedajemy weryfikowalny stempel i provenance, nie „semanticzną prawdę treści” ani conformity regulacyjną.

---

## 5. Minimalny rytuał

```
Plik / manifest
    → hash kanoniczny (BLAKE2b / SHA-256)
    → tożsamość (BIP-86 / profil Notary)
    → pieczęć ASMP (Seal ID, opcjonalnie dual-seal)
    → kotwica Bitcoin (OTS L2 i/lub L1 na L1-B)
    → publiczny Epistemic Exlibris
```

Dual-chain: **L1-A (XBT / Blake2b)** chroni czysty pieniądz, fidelity bonds i opcjonalny cichy commitment Taproot `XBT-P2C-v1` (`0 B` danych on-chain); **L1-B (BTC / Core)** nosi kotwice danych (`OP_RETURN`, kalendarze OTS). Tożsamość klucza jest wspólna; polityka mempoolu rozdziela ładunek — zgodnie z aksjomatem z `PHILOSOPHY.md` §5b.

Zasada HUD: **Dowód > Cena** — kurs i mempool to telemetria rynkowa; nie wchodzą do pieczęci ani do exlibrisu.

---

## 6. Hak produktowy

| Powierzchnia | Rola exlibrisu |
|---|---|
| HUD **EXL / SEAL** | Widoczny stan pieczęci / tipu, na którym stoi biurko |
| **Intent Desk → Notary** | Kanoniczna ścieżka rytuału (stempel pliku lub `manifest.json`) |
| Eksport `veritas_ai_bundle_v1` | Przenośny nośnik: hash + identity + seal + claim |
| `veritas_ai_verify` | Publiczna weryfikacja bez zaufania do wystawcy UI |

Cold path (Manifest → seal → Integrity Gate → Human Receipt) opisany w [`DATA_INTEGRITY_PACK.md`](DATA_INTEGRITY_PACK.md) jest praktyczną realizacją tego samego modus operandi.

---

## 7. Powiązanie z aksjomatami Veritas

| Aksjomat | Relacja do Exlibrisu |
|---|---|
| Masa epistemiczna $M_E$ | Exlibris jest jednostkowym wkładem $M_E$ dla artefaktu |
| Dual-chain | Pieniądz (L1-A) ≠ szyna danych (L1-B); kotwica nie zanieczyszcza UTXO setu spamem plików |
| ASMP L3 | Deterministyczny Seal ID jako identyfikator pieczęci |
| OTS L2 | Merkle / kalendarz jako most do tipu Bitcoin |
| Taproot / BIP-86 | Tożsamość i opcjonalny fidelity bond |
| Fidelity bonds | Wzmocnienie ekonomiczne, nie substytut hash+kotwicy |
| Proof > Price | Exlibris nie zależy od wyceny rynkowej na HUD |

---

## 8. Jedno zdanie kanoniczne

**Epistemic Exlibris** to nienadzorowany, publicznie weryfikowalny znak custodii i proweniencji na artefakcie — hash związany z tożsamością i nieodwracalną szyną Bitcoina — bez DRM, bez serwera powierniczego i bez udawania sądu praw autorskich.

*Vires in Numeris. Veritas in Tempore.*
