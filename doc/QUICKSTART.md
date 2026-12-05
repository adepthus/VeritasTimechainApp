# QUICKSTART — Veritas Timechain Suite

**Cel:** od zera do pierwszego dowodu w ~15 minut (cold path).  
**Wersja:** `v21.6.0`  

Powiązane: [AI_ACT_AUDIT_TRAIL.md](AI_ACT_AUDIT_TRAIL.md) · [AI_VERIFIABLE_DATA_PIPELINE.md](AI_VERIFIABLE_DATA_PIPELINE.md) · [ARCHITECTURE.md](../ARCHITECTURE.md)

> Veritas zapisuje **rzeczywistość odniesienia**: hash, tożsamość, stempel. `OK` znaczy, że odcisk jest ten sam. `FAIL` znaczy, że nie. Równoważność zdania i świata zostaje osobnym sprawdzeniem.

---

## 0. Wymagania (Windows — ścieżka domyślna)

| Co | Minimum |
|----|---------|
| OS | Windows 10/11 x64 (testowane pod Win11) |
| Python | **3.10–3.12** x64 (`py -3.12` albo `python`) |
| Dysku | ~1–2 GB na `.venv` + deps |
| Sieć | opcjonalna (OTS kalendarz, publiczny mempool); pełna suwerenność = własny węzeł RPC |

Opcjonalnie później: Bitcoin node (Core/Knots) RPC, Electrum, HWI, Tor.

**Linux / macOS:** ten sam entrypoint `python run.py` po venv + `requirements-core.txt`; skrypty `*.bat` są pod Windows.

---

## 1. Instalacja (raz)

W katalogu projektu:

```bat
cd veritas-notary-desktop
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -U pip
python -m pip install -r requirements-core.txt
```

Albo zbiorczo (więcej pakietów, dłużej):

```bat
04_install_python_deps.bat
```

Szybki check:

```bat
python check_deps.py
```

Rust / maturin **nie** są potrzebne do Notary + AI bundle. Potrzebne dopiero przy budowie natywnego `veritas_core`.

---

## 2. Uruchomienie

```bat
run_windows.bat
```

albo:

```bat
.venv\Scripts\activate.bat
python run.py
```

Oczekiwane: okno główne Timechain (HUD / zakładki).  
Jeśli start pada: przeczytaj MessageBox / log i wróć do `check_deps.py` lub `04_install_python_deps.bat`.

**Shell do codziennej pracy z procesami:** Glass Terminal (QProcess) — nie mylić z zewnętrznym oknem PyBlockLauncher (tylko fallback).

---

## 3. Cold path: plik → stempel → paczka AI (3 kliknięcia + CLI)

### Krok A — Biurko Notariusza

1. W ustawieniach / hubie narzędzi znajdź **Biurko Notariusza Veritas**.  
2. Kliknij **Otwórz Biurko Notariusza (Sovereign Desk)**.  
3. Okno: **Veritas Sovereign Notary Desk**.

(Alternatywa: niektóre miejsca w UI otwierają biurko od razu z wybranym plikiem.)

### Krok B — Stemplowanie

Zakładka **Stemplowanie i Generowanie Dowodu**:

1. **Dodaj pliki do ostemplowania…** — wybierz np. `umowa.pdf` / `.txt` / `.png`.  
2. Zostaw włączone **Bitcoin OpenTimestamps (Kalendarz OTS)** (domyślnie ON), jeśli masz sieć.  
3. **ROZPOCZNIJ PROCESING I ZNAKUJ PLIKI**.  
4. Poczekaj na log w konsoli biurka; opcjonalnie **Otwórz Folder Wynikowy**.

Bez węzła RPC / bez sieci OTS i tak dostaniesz lokalny ślad hasha / procesu — kotwica L1/OTS będzie niepełna lub odroczona. To jest OK na pierwszy przebieg; nie udawaj pełnej kotwicy w pitchu.

### Krok C — Eksport paczki AI

> Eksport = **integralność / provenance** ostemplowanych bajtów — **nie** conformity regulacyjna i **nie** „AI Act compliant”.

1. Po udanym processingu: **Eksportuj paczkę AI…**  
2. Zapiszesz JSON schematu `veritas_ai_bundle_v1` (hash + identity + seal + claim).

### Krok D — Weryfikacja CLI (poza UI)

Z katalogu projektu (venv aktywne):

```bat
python veritas_ai_verify.py sciezka\do\bundle.json
python veritas_ai_verify.py sciezka\do\bundle.json --content sciezka\do\oryginalnego_pliku.pdf
```

albo:

```bat
python -m veritas_ai_verify sciezka\do\bundle.json
```

Oczekiwane:

```text
OK veritas_ai_bundle_v1 ...
 content_sha256: ...
 seal_id: ...
```

`FAIL` + lista błędów = uszkodzona / niekompletna paczka albo mismatch SHA-256 pliku.

### Manifest drzewa (przed stemplem wielu plików)

Zamiast stemplować każdy plik z osobna, zamroź katalog do jednego `manifest.json` (ścieżki względne + SHA-256 + `root_sha256`). To jest integralność drzewa, nie ocena treści.

```bat
python veritas_manifest.py C:\dane\korpus -o C:\dane\manifest.json --print-root
```

Dwa przebiegi na niezmienionym drzewie dają ten sam plik. Potem Notary Desk: dodaj `manifest.json` → processing → **Eksportuj paczkę AI…** → `python veritas_ai_verify.py bundle.json --content manifest.json`.

Opis: [examples/MANIFEST_PACK.md](examples/MANIFEST_PACK.md).


### Integrity Gate (CI / lokalny audit trail)

Bramka procesowa wokół `veritas_ai_verify`: exit `0` tylko gdy paczka AI zgadza się z podanym plikiem treści (hash + struktura). To jest **audit trail / integralność**, **nie** conformity (AI Act ani inna) i **nie** ocena semantycznej prawdy treści.

```bat
python skrypty\veritas_integrity_gate.py --bundle bundle.json --content manifest.json
```

Szablon workflow (nie włącza sam z siebie publicznego CI): [`.github/workflows/veritas-integrity.yml`](../.github/workflows/veritas-integrity.yml).


### Human Receipt (1-page auditor markdown)

Z paczki AI możesz wygenerować czytelny dla człowieka dowód integralności (hash, seal_id, pola tożsamości/release, komendy re-verify). To **audit trail**, nie conformity i nie werdykt semantyczny: `python veritas_ai_receipt.py bundle.json --content plik -o receipt.md`. Przykład: [`examples/SAMPLE_HUMAN_RECEIPT.md`](examples/SAMPLE_HUMAN_RECEIPT.md).

### Krok E — Weryfikator w UI (opcjonalnie)

W Notary Desk zakładka **Weryfikator Integralności i Dowodów** → wybierz plik / dowód do sprawdzenia lokalnie.

---

## 4. Minimalna ścieżka „tylko hash + bundle” (bez OTS)

Gdy jesteś offline albo uczysz kogoś lokalnie:

1. Odpal appkę.  
2. Notary Desk → dodaj plik → processing (OTS możesz odznaczyć).  
3. Eksport AI → `veritas_ai_verify.py --content …`.

To wystarczy, żeby pokazać **kontrakt danych dla AI** (schema + hash). Kotwicę Bitcoin dokładacie, gdy jest węzeł / sieć.

---

## 5. Co działa / czego nie obiecuj (honest limitations)

| Działa (cold path) | Jeszcze nie / deferred |
|--------------------|-------------------------|
| Uruchomienie z źródła (`run.py`) | Publiczny GitHub push (świadoma decyzja) |
| Notary Desk: stempel plików | Windows EXE dystrybucyjny (build skrypty są; release odłożony) |
| Eksport `veritas_ai_bundle_v1` | Pełna BIP-47 **notification tx** |
| CLI `veritas_ai_verify` | Selected UTXO → PSBT/HWI end-to-end jako domyślny happy path |
| UTXO list (node/Electrum) + most PayNym→bc1p (Veritas) | Soft-sign lab — **domyślnie OFF**; nie używaj bez świadomego ack |
| Telemetria publiczna mempool/cena — przełączniki w ustawieniach | „Semantyczna prawda” treści — **poza scope** |
| Potwierdzenia UTXO z Electrum: `tip − height + 1`, bez tipu napis „nieznane” | Kanał wydań GitHub — wyłączony, dopóki nie ma Release |
| Kotwica bloku 943130: hash nagłówka jest publiczny; czas na mempool.space to 2026-03-31 20:07:11 UTC | Seal `0x768dbecebe5c` bez wskazanej transakcji — nie cytować jako dowodu treści |

Szczegóły pipeline: [AI_VERIFIABLE_DATA_PIPELINE.md](AI_VERIFIABLE_DATA_PIPELINE.md).  
Gate A→B = ten cold path + ten plik (QUICKSTART).

---

## 6. Smoke checklist (odznacz przy rewizji)

Na **świeżym** profilu / po czystym starcie:

- [x] `python check_deps.py` przechodzi core (2026-10-01: krytyczne OK; `hwi` opcjonalne brak; brak TTY nie kończy się tracebackiem)
- [ ] `python run.py` otwiera UI — nieodpalane; `python run.py --selftest` wróciło 0
- [x] Notary Desk offscreen: `test_notary_desk_dialog_workflow` (nie jest to okno na pulpicie)
- [x] 1 plik → processing w tym teście (OTS zmockowany) → dowód JSON
- [x] Paczka AI w `test_cold_path_bundle_verify_manifest_gate`
- [x] `veritas_ai_verify.py --content` → `OK`; zły plik → nonzero
- [x] `build_manifest` dwa razy → ten sam słownik
- [x] `skrypty/veritas_integrity_gate.py` → exit 0
- [ ] (opcjonalnie) OTS / własny RPC — kotwica widoczna w dowodzie  

Gate **A→B**: ta lista na zielono + ten QUICKSTART istnieje.

---

## 7. Typowe problemy

| Objaw | Co sprawdzić |
|-------|----------------|
| Brak Pythona | `py -3.12 --version` / instalator python.org (x64, PATH) |
| Import PyQt5 / embit | venv + `requirements-core.txt` |
| Start z MessageBox | komunikat → `check_deps.py` |
| OTS „wisi” | sieć / firewall; odznacz OTS na test lokalny |
| Soft-sign / lab | zostaw **OFF**, dopóki nie czytasz preflightu |
| Stary proces nadpisuje config | zamknij **wszystkie** okna Veritas przed restartem po zmianie ustawień |
| Publiczny mempool vs suwerenność | Ustawienia → telemetria publiczna ON/OFF; własny węzeł = właściwy cel |

---

## 7b. Data Integrity Pack (dataset / RAG / eval)

Manifest → seal → Integrity Gate → Human Receipt (audit trail, **nie** conformity):  
[DATA_INTEGRITY_PACK.md](DATA_INTEGRITY_PACK.md) · przykład datasheetu [examples/DATASET.md](examples/DATASET.md).

## 8. Następny krok po QUICKSTART

1. Wypełnij smoke §6.  
2. Zapisz jedną paczkę AI jako przykład design-partnera.  
3. Kolejny krok operacyjny: portable/EXE ze skryptów w `skrypty/`, albo rozmowa z design partnerem. Nie obiecuj certyfikatu zgodności.

---

*Dokument operacyjny — krótki i prawdziwy. Rozbudowane README / whitepaper nie zastępują tej ścieżki.*
