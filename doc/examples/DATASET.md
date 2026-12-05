# Dataset: pilot-corpus-demo · release 0.1.0-fictional

> **Przykład skrócony dla pilota** — treść fikcyjna.  
> Pokazuje, jak wygląda opis korpusu w ścieżce **hash → manifest → seal → verify**.  
> Szablon pełny: [AI_ACT_AUDIT_TRAIL.md](../AI_ACT_AUDIT_TRAIL.md) §4.

## Co to jest / czego to NIE jest

| Jest | Nie jest |
|------|----------|
| Opis provenance + deklaracje (licencje, PII, zakres) | Dowód „semantycznej prawdy” treści |
| Załącznik do **audit trail** integralności | Certyfikat conformity / „AI Act compliant” |
| Wejście do Manifest Pack + Notary / seal | Gwarancja bias-free, safety datasetu, reprezentatywności |

Veritas zamyka **bajty** (manifest / datasheet) w czasie. Treść merytoryczna datasetu pozostaje odpowiedzialnością wydawcy.

---

## Identity (fikcja)

- Owner / publisher: `Acme Pilot Labs` (przykład)
- Contact: PayNym / npub — *(uzupełnij w prawdziwym release)*
- Release id: `pilot-corpus-demo@0.1.0-fictional`
- Created (UTC): `2026-09-22T12:00:00Z`
- Intended use: **eval** (nie produkcyjny training)

## Scope

- Modalities: text (Markdown + CSV)
- Language(s): pl, en
- Approx. size: 3 pliki · ~12 KB (demo)
- Domain: FAQ wewnętrzny + 1 tabela etykiet eval

## Provenance of sources

- Upstream: wewnętrzne notatki zespołu (2026-09) — *brak crawl'u publicznego*
- Synthetic share: 0%
- Human annotation: tak · guideline `eval-labels-v0` (fikcja)

## Licenses & rights

- Dataset license: CC-BY-4.0 *(deklaracja — nie „udowodniona” pieczęcią)*
- Upstream conflicts: none (demo)
- Commercial use: allowed (demo)
- Opt-out / removal: e-mail wydawcy · nowy release = nowy manifest

## Personal data & risk

- PII expected: **no** (demo oczyszczone)
- Filtering: ręczny przegląd
- Residual risk: nazwy produktów mogą przypominać marki — to nie jest ground truth prawny

## Quality & limitations (non-crypto)

- Known gaps: bardzo mały korpus; nie używać do benchmarków publicznych
- Do **not** treat as semantic ground truth for: compliance, medycyna, finanse

---

## Przepływ Veritas (konkretny skrót)

Drzewo przykładowe (fikcja):

```text
pilot-corpus-demo/
  DATASET.md          ← ten plik (lub kopia obok danych)
  faq/intro.md
  eval/labels.csv
  manifest.json       ← wynik veritas_manifest.py
  bundle_ai.json      ← eksport Notary / veritas_ai_bundle
```

### 1) Manifest (hash drzewa)

```bat
cd C:\__VeritasTimechainApp\212121fixed
python veritas_manifest.py path\to\pilot-corpus-demo -o path\to\pilot-corpus-demo\manifest.json
```

Deterministyczna lista ścieżek względnych + SHA-256; root hash = integralność **całego** snapshotu.

### 2) Seal (Notary Desk)

1. `python run.py` → **Veritas Sovereign Notary Desk**  
2. Dodaj **`manifest.json`** (preferowane) albo ten `DATASET.md`  
3. Processing → **Eksportuj paczkę AI…** → `bundle_ai.json`  

Claim (przykład):

```text
intent: notary
claim: "Release pilot-corpus-demo@0.1.0-fictional; integrity over manifest only.
        Not a statement of semantic truth, bias-freeness, or AI Act conformity."
```

### 3) Integrity Gate + verify

```bat
python skrypty\veritas_integrity_gate.py --bundle path\to\bundle_ai.json --content path\to\manifest.json
python veritas_ai_verify.py path\to\bundle_ai.json --content path\to\manifest.json
```

Oczekiwane: exit `0` / `OK …` — **mismatch bajtów = FAIL**, nie „dataset jest zły merytorycznie”.

### 4) Human Receipt (1 strona dla auditora)

```bat
python veritas_ai_receipt.py path\to\bundle_ai.json -o path\to\HUMAN_RECEIPT.md
```

Porównaj ton z `doc/examples/SAMPLE_HUMAN_RECEIPT.md` (jeśli obecny). Receipt = jak **ponownie** sprawdzić integralność; nie jest certyfikatem zgodności.

## Veritas seal (wypełnij po prawdziwym przebiegu)

- Manifest path: `manifest.json`
- Bundle path: `bundle_ai.json`
- content_sha256 (manifest): *(po generacji)*
- seal_id: *(z bundle / UI)*
- Anchor: local-only | OTS | L1 | RFC3161
- Verify: `python veritas_ai_verify.py bundle_ai.json --content manifest.json`

## Changelog

- 2026-09-22 `0.1.0-fictional`: przykładowy opis pod Gate 4 / Data Integrity Pack (docs only).

---

*Playbook: [DATA_INTEGRITY_PACK.md](../DATA_INTEGRITY_PACK.md) · cold path UI: [QUICKSTART.md](../QUICKSTART.md)*
