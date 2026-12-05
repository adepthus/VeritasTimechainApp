# Manifest Pack

Zamrożenie katalogu do jednego pliku `veritas_manifest_v1`: ścieżki względne, SHA-256 każdego pliku, `root_sha256` listy.

To jest **integralność drzewa** (co leżało na dysku i jaki miało hash). Nie mówi, czy treść jest prawdziwa, legalna ani „zgodna z AI Act”.

## CLI

Z katalogu projektu (venv):

```bat
python veritas_manifest.py C:\dane\korpus -o C:\dane\manifest.json --print-root
```

Oczekiwane:

```text
OK veritas_manifest_v1 C:\dane\manifest.json
 file_count: N
 root_sha256: <64 hex>
```

Drugi przebieg na **niezmienionym** drzewie nadpisuje plik identycznymi bajtami. W manifeście nie ma znacznika czasu — inaczej dwa przebiegi by się różniły.

Sprawdzenie drzewa względem zapisanego manifestu (bez zapisu):

```bat
python veritas_manifest.py C:\dane\korpus --check C:\dane\manifest.json
```

`OK` = ta sama lista i ten sam `root_sha256`. `FAIL` = plik doszedł, zniknął albo zmienił hash.

## Co wchodzi do listy

- Ścieżki względne wobec katalogu, separatorem `/`, sortowanie leksykograficzne.
- Zwykłe pliki. Symlinki są pomijane (nie wychodzimy poza drzewo).

Pomijane domyślnie:

| Węzeł | Powód |
|-------|--------|
| katalogi `.git`, `.venv`, `__pycache__`, `node_modules`, `dist` | narzędzia, nie ładunek |
| pliki `*.pyc` | artefakt kompilacji |
| plik podany w `-o`, jeśli leży wewnątrz skanowanego katalogu | inaczej drugi przebieg haszowałby sam manifest |

## Stempel w Notary (bez zmian w UI)

1. Zbuduj `manifest.json` (najlepiej **obok** katalogu, nie w środku — i tak jest wykluczany, ale łatwiej pokazać plik w biurku).
2. **Biurko Notariusza** → **Dodaj pliki do ostemplowania…** → wskaż `manifest.json`.
3. **ROZPOCZNIJ PROCESING I ZNAKUJ PLIKI**.
4. **Eksportuj paczkę AI…** → `veritas_ai_bundle_v1`.
5. Sprawdź paczkę względem bajtów manifestu:

```bat
python veritas_ai_verify.py sciezka\do\bundle.json --content C:\dane\manifest.json
```

`OK` znaczy: hash w paczce = bajty tego `manifest.json` (plus pola struktury). Nie znaczy, że agent przeczytał korpus. Żeby sprawdzić, czy drzewo nadal pasuje do manifestu, użyj `--check` powyżej.

`root_sha256` to SHA-256 linii `ścieżka<TAB>sha256` (UTF-8, kolejność z pliku). Nie jest hashem całego JSON-a; JSON jest tylko nośnikiem. Kotwica Notary / OTS / OP_RETURN idzie na plik manifestu, tak jak na każdy inny plik.
