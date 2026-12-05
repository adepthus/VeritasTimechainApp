# Rejestr korespondencji i proweniencji

Wydanie pakietu: `v21.6.0`.

Ten plik jest rejestrem autora. Kod liczy te bajty, ten klucz i to miejsce na strzale czasu. List, nazwa i wspomnienie nie stają się przez zapis w tej tabeli równoważnością zdania i świata.

W drzewie nie ma seedów ani kluczy prywatnych. Wpis bez skrótu pliku, który leży w tym drzewie, ma status `UNVERIFIED`. Druga maszyna nie ma wtedy czego przeliczyć.

Reguły, które kod już egzekwuje, są osobno od listów. Ich miejsce jest w `veritas_engine.py`, `veritas_iteration_loop.py` i `veritas_check.py`.

## Wpisy autora

| Data UTC | Korespondent / źródło | Zakres | SHA-256 artefaktu w tym drzewie | Kotwica |
|---|---|---|---|---|
| 2016–2026, deklaracja | Przegląd dokumentacji i konfrontacja architektury z granicami formalnymi | Kontekst rozwojowy projektu; reguły egzekwowane przez kod są opisane w tabeli poniżej | — | `UNVERIFIED` jako korespondencja |
| 2026-03-14 09:26, deklaracja | Blok `940591`, Swatch `.beat` `@393`, znak wodny `Timechain-Watermark-Widget`, portal `veritas-protocol.network` | Kotwica deklarowana przez autora. Nagłówka tego bloku ten plik nie przelicza | — | `UNVERIFIED` |
| 2026-03-31 20:07:11 | Nagłówek bloku `943130` | Horyzont czasu nagłówka, nie transakcja `OP_RETURN` z `seal_id` | `00000000000000000001696e6a88738ef7a1a32d2afeba11d54d2b2e3f683028` jest hashem nagłówka cytowanym w `README_PL.md`, nie skrótem pliku z tego katalogu | Nagłówek cytowany. To drzewo nie wiąże seal `0x768dbecebe5c` z transakcją w tym bloku |

## Granice, które liczy kod

Te zdania opisują funkcje. Nie są stenogramem listu.

| Granica | Zdanie | Gdzie kod odmawia |
|---|---|---|
| Alfred Korzybski | Mapa nie jest terytorium | Para \(\mathcal{M}_E = (M_{\text{irreversibility}}, M_{\text{verifiability}})\). Wagi modelu nie są bajtami pliku |
| George Box | Model jest użyteczny w znanej domenie | `FAIL` albo `niezgodne`, gdy pole, podpis albo ścieżka nie schodzi się z zapisem |
| Karl Popper | Twierdzenie zostaje, dopóki wytrzymuje próbę obalenia | `veritas_iteration_loop.advance` wymaga `hypothesis` i `falsifier`. Stan `CHALLENGED` jest adnotacją, nie nową pieczęcią rodzica |
| Kurt Gödel | System nie dowodzi własnej niesprzeczności od wewnątrz | Autor nie przenosi własnego kroku do `SETTLED_BY_ORACLE` ani `SETTLED_BY_CONSENSUS` |
| Rolf Landauer, Karl Friston | Zapis ma koszt. Granica oddziela stan wewnętrzny od szyny publicznej | Lewa składowa masy rośnie z głębokością, opłatą i kaucją. Powierzchnia granicy Markowa kwitu: `hash \| provenance \| seal \| verify OK/FAIL` |

## Szablon dopisku

Dopisuj wiersz. Nie przepisuj starszych.

```text
Data UTC | Korespondent / źródło | Zakres | SHA-256 artefaktu | Kotwica L1/L2 albo UNVERIFIED
```

Skrót jest skrótem pliku, który leży obok albo który druga maszyna dostała. Brak pliku zostawia `UNVERIFIED`.
