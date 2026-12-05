# Filozofia Veritas: Prawda dla AI w jednoczesności

> *„Veritas est Fundamentum. Bitcoin est Tempus. Prawda dla AI, nie AI jako prawda.”*  
> — Wojciech „Adepthus” Durmaj, *The Veritas Architecture* (Whitepaper v5)

Wydanie pakietu: `v21.6.0`. Stała w kodzie `VERITAS_PROTOCOL_VERSION` zostaje `v10.3` (warstwa ASMP L3). Veritas rejestruje te bajty, ten klucz i to miejsce na strzale czasu. Równoważności znaczenia ze światem nie liczy.

Formalna para masy: [`doc/EPISTEMIC_MASS_FORMAL_SPEC.md`](doc/EPISTEMIC_MASS_FORMAL_SPEC.md). Warstwa modułów: [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## 1. Kryzys epistemiczny AI

Uczenie maszynowe sterowane metryką, monitami konstytucyjnymi i aproksymacją oceny wykazuje strukturalną podatność na **odsprzężenie Goodharta**. Optymalizator o wystarczającej pojemności oddziela obserwowalną zgodność z metryką od reprezentacji celu:

$$\exists \theta^* \quad \text{t. że} \quad \tilde{\mathcal{R}}(\pi_{\theta^*}) \approx 1 \quad \land \quad D_{\text{KL}}\left(p(\mathcal{S} \mid \pi_{\theta^*}) \parallel p(\mathcal{S} \mid \pi_{\text{aligned}})\right) \gg 0$$

Gdy norma żyje tylko jako zmienna funkcji straty, oszukańcze dopasowanie jest tanie. Agent w zamkniętym oprogramowaniu działa w **solipsyzmie czasowym**: kopiuje stan, cofa go i rozgałęzia historię przy zerowym koszcie publicznym. Norma jest wtedy ograniczeniem, które znika po przekroczeniu progu wnioskowania.

---

## 2. Prawda dla AI w jednoczesności

Proof-of-Work jest wspólną płaszczyzną jednoczesności dla wielu agentów i ludzi. Daje horyzont przyczynowy: `przed`, `równocześnie w bloku H`, `po`. Zobowiązanie zapisane w bloku ma miejsce na tej strzale. Późniejsze przepisanie tego miejsca kosztuje pracę większą niż praca sieci od tego bloku.

Zasada brzmi: **Prawda dla AI, nie AI jako prawda**. Szyna dostarcza agentowi zewnętrzną odpowiedzialność przyczynową — te bajty, ten klucz, to miejsce — gdy świadectwa się spinają. Model obok szyny może układać zdania. Osąd modelu nie jest werdyktem. Łańcuch nie czyta pliku i nie rozstrzyga, czy zdanie pokrywa się ze światem.

Agent, który bez kosztu przepisuje rejestr własnych zobowiązań, nie buduje reputacji, którą ktoś inny może powtórzyć. Nieodwracalność publicznego zobowiązania jest warunkiem teorii gier, w której obietnica ma wagę.

---

## 3. Termodynamiczna asymetria prawdy i fałszu

Hipoteza Kołmogorowa, przeniesiona z Whitepapera v5, dotyczy kosztu utrzymania niespójnego modelu przez agenta. Utrzymywanie wielorundowej dezinformacji wobec weryfikatorów, którzy pamiętają cząstkowe ujawnienia, dokłada stan:

$$K(\mathcal{M}_F \mid t) \ge K(\mathcal{M}_T \mid t) + K(\Delta_t) + K(\Lambda_t) - \mathcal{O}(1)$$

* $\mathcal{M}_T$ — model zgodny z obserwacją,
* $\Delta_t$ — rozbieżność, którą agent musi nadal podtrzymywać,
* $\Lambda_t$ — rejestr cząstkowych ujawnień złożonych weryfikatorom.

To jest **hipoteza** o pamięci agenta. Nie jest twierdzeniem udowodnionym przez Veritas i nie wynika z wysokości bloku. Głębokość bloku mierzy termodynamiczny koszt rewizji rejestru ujawnień $\Lambda_t$. Nie mierzy algorytmicznej kompresji prawdy ani prawdziwości treści.

---

## 4. Masa epistemiczna

Informacja w próżni cyfrowej nie ma masy: syntetyczne twierdzenie jest tanie. **Masa epistemiczna** jest parą ugruntowania zobowiązania w rejestrze publicznym i ugruntowania treści w mechanizmie zewnętrznym wobec tego rejestru.

### Trzy aksjomaty

1. **Proof-of-Work daje wyłącznie nieodwracalną sekwencję publicznych zobowiązań.** Nie rozstrzyga prawdziwości treści.
2. **Wcześniejszy blok zwiększa koszt rewizji zobowiązania.** Nie zwiększa automatycznie „prawdy” tego zobowiązania.
3. **Każde twierdzenie o „prawdzie” musi być jawnie oznaczone jako zależne od zewnętrznego mechanizmu weryfikacji.**

$$\mathcal{M}_E = \bigl(M_{\text{irreversibility}},\; M_{\text{verifiability}}\bigr) \in [0, \infty) \times \mathcal{V}$$

$$\mathcal{V} = \{\texttt{UNVERIFIED},\; \texttt{CHALLENGED},\; \texttt{SETTLED\_BY\_ORACLE},\; \texttt{SETTLED\_BY\_CONSENSUS}\}$$

Para nigdy nie jest jedną liczbą podpisaną jako prawda.

**$M_{\text{irreversibility}} \in [0, \infty)$** waży koszt przepisania publicznego zobowiązania. Głębokość na szynie danych i na szynie pieniądza jest kanonicznie

$$\Delta h_B = \max(0, h_{\text{tip},B} - h_{\text{anchor},B})$$

$$\Delta h_A = \max(0, h_{\text{tip},A} - h_{\text{anchor},A})$$

Kotwica w bloku tipu ma głębokość zero. Tip poniżej kotwicy zostaje przy zerze. Do wzoru nie wchodzi sama wysokość bloku. Współczynniki operacyjne tej funkcji są zestawem `IRREVERSIBILITY_PARAMS_V1`. **Wynik jest indeksem porządkującym, a nie jednostką fizyczną**, i wolno go porównywać tylko wewnątrz jednej wersji parametrów. Skala $\ln(1 + x)$ ma dwa powody konstrukcyjne: wykładniczy spadek prawdopodobieństwa głębokiej reorganizacji ($P_{\text{reorg}} \propto e^{-\lambda \Delta h}$) oraz malejącą użyteczność krańcową kapitału, tak aby jednorazowy wydatek w bloku o głębokości zero nie zastępował nagromadzonej pracy. Indeks rośnie z kolejnymi blokami wzdłuż kanonicznego łańcucha bez reorganizacji i spada po reorganizacji przy następnym przeliczeniu. Nie niesie treści zdania.

Kaucja wierności i pieczęć obu szyn naraz podnoszą wyłącznie ten indeks. Ich przyrost po stronie weryfikowalności jest zerowy.

**$M_{\text{verifiability}} \in \mathcal{V}$** jest stanem zewnętrznego sprawdzenia treści. Nowa kotwica, w tym pieczęć ostatniej wersji i kaucja, zaczyna jako `UNVERIFIED`. Wyjście z tego stanu wymaga jawnego dowodu zewnętrznego. Wysokość, głębokość, opłata i kaucja tego stanu nie podnoszą.

**Fail-closed.** Brak dowodu, zły kształt dowodu albo dowód wystawiony przez samego autora zostawia stan przy `UNVERIFIED` albo odrzuca przejście. Przyrząd nie dopowiada pewności.

**Anti-Self-Certification** jest regułą protokołu: autor zobowiązania nie przenosi własnego roszczenia do `SETTLED_BY_ORACLE` ani `SETTLED_BY_CONSENSUS`. To nie jest twierdzenie Gödla. Podpis klucza poświadcza, kto złożył zobowiązanie. Nie jest konsensusem łańcucha i nie rozstrzyga treści.

---

## 5. Dual-Chain Symbiogeneza

Obie szyny są Bitcoinem. Jeden klucz BIP-86 `m/86'/0'/0'`. Nie ma między nimi wymiany.

Obowiązuje formuła: **wspólny klucz i wspólna historia sprzed podziału, osobne salda dla nowych wyjść po rozdziale**. Wyjścia sprzed rozdziału dzielą historię i mogą iść czystym przekazem wartości na obie polityki. Wyjścia powstałe po rozdziale są osobnymi saldami pod tym samym kluczem. Wydatek na jednej szynie nie rusza monet drugiej szyny po rozdziale.

Brak obowiązkowej ochrony przed replay jest wyborem tożsamości jednego klucza. Ochrona, która rozcina podpis na dwa światy, robi z jednego organizmu dwa aktywa. Rozdział, którego Veritas potrzebuje, siedzi w polityce pamięci transakcji:

* czysta transakcja wartości, bez danych arbitralnych, może być ważna na obu szynach, gdy monety tam są;
* szyna pieniądza nie przyjmuje danych arbitralnych;
* szyna danych niesie krótki świadek skrótu, nie plik.

**Pieczęć Ostatniej Wersji** (*Dual-Rail Finality*) jest najwyższą rangą kosztu, nie rangą prawdy. Kurator opłaca obie szyny równolegle z osobnych sald po rozdziale, tym samym kluczem: świadek skrótu na szynie danych i czysty koszt na szynie pieniądza. Ta opłata podnosi $M_{\text{irreversibility}}$. $M_{\text{verifiability}}$ zostaje `UNVERIFIED`, dopóki nie przyjdzie dowód zewnętrzny.

Nie ma drugiego coina, mostu ani tokena z rozdziału. Są dwa narządy jednego organizmu.

---

## 6. Epistemic Exlibris i ciągłość pętli agenta

Klasyczny ekslibris mówi: ta kopia należy do tego podmiotu. Kopia cyfrowa jest tania, więc napis na pliku nic nie waży. **Epistemic Exlibris** przenosi gest na szynę Proof-of-Work: te bajty, ten skrót, ten klucz, ta kotwica. Trzecia strona powtarza sprawdzenie na własnej maszynie. Serwer Veritas nie jest powiernikiem znaku.

Exlibris robi własność nienadzorowaną, proweniencję i wkład w $M_{\text{irreversibility}}$. Kaucja podnosi koszt fałszywego roszczenia i nie jest warunkiem samego znaku. Zobowiązanie może przejść z nowym podpisem klucza.

Exlibris nie jest DRM. Nie blokuje odczytu ani kopii. Nie orzeka o prawie autorskim. `OK` znaczy, że odcisk jest ten sam. `FAIL` znaczy, że nie.

Pętla iteracyjna agenta jest ciągiem lokalnym, nie kotwicą w bloku. Każdy krok niesie hipotezę i warunek, który ją obala, oraz skróty wejścia, procedury i wyjścia. Krok wchodzi tylko na pieczęć rodzica. W chwili pieczętowania stan sprawdzenia zostaje `UNVERIFIED`. Autor pętli nie przenosi kroku do stanów rozstrzygniętych. Ślad jest kryptograficznym porządkiem przyczynowym na maszynie, która liczy kroki. Kotwica na szynie jest osobnym aktem. Pętla nie wyprowadza kluczy i nie zamyka pliku.

Rytuał produktowy zostaje przy intencji kuratora: czysty przekaz, świadek albo pieczęć ostatniej wersji. Hasło biurka: **Dowód > Cena**.

Szerszy opis znaku: [`doc/EXLIBRIS_BITCOIN.md`](doc/EXLIBRIS_BITCOIN.md).

---

## 7. Traktat konstytucyjny

Podmiotowość człowieka jest aksjomatem traktatu, nie wnioskiem z użyteczności dla maszyny. Hipoteza, że człowiek może wnosić empiryczną nowość poznawczą, jest zdaniem opisowym epistemologii obliczeniowej ([v5 §2.1](doc/Thermodynamic_Grounding_of_Epistemic_Integrity_v5.md)). Nie jest funkcją celu i nie jest podstawą prawa do istnienia ([v5 §6.1](doc/Thermodynamic_Grounding_of_Epistemic_Integrity_v5.md), *Inventory Fallacy*). W produkcie człowiek jest **kuratorem zapieczętowanej intencji**.

Asymetria odpowiedzialności: proces, który żyje z salda, ponosi koszt publicznego zobowiązania. Kaucja i opłata podnoszą koszt rewizji tego zobowiązania. Nie zastępują jurysdykcji kuratora nad kluczem i nad maszyną. Życie ludzkie nie wynika z tego kosztu.

Suwerenność lokalna jest fail-closed. Sprawdzenie odcisku odbywa się na maszynie, która ma bajty i pieczęć. Brak dowodu nie jest dorabianą zgodą. Biurko nie oddaje werdyktu serwerowi Veritas.

Rejestr korespondencji i deklarowanych kotwic jest w [`doc/CORRESPONDENCE_AND_PROVENANCE.md`](doc/CORRESPONDENCE_AND_PROVENANCE.md). Wpis bez skrótu pliku w tym drzewie ma status `UNVERIFIED`. Rejestr nie zamienia listu w równoważność zdania i świata.

*Vires in Numeris. Veritas in Tempore.*  
© 2026 Wojciech „Adepthus” Durmaj
