# Data Integrity Pack — mini playbook

**Cel:** jeden Cold path dla pilota: **Manifest → seal → Integrity Gate → Human Receipt**.  
**Wersja:** `v21.6.0`  
**Zakres:** dokumentacja i skrypty w repozytorium.

> **Audit trail ≠ compliance.**  
> Pack dowodzi **integralności i provenance** zadeklarowanego snapshotu (bajty + tożsamość + seal/kotwica).  
> **Nie** dowodzi conformity regulacyjnej, „AI Act compliant”, ani semantycznej prawdy treści.

Powiązane: [examples/DATASET.md](examples/DATASET.md) · [QUICKSTART.md](QUICKSTART.md) · [AI_ACT_AUDIT_TRAIL.md](AI_ACT_AUDIT_TRAIL.md)

---

## Kiedy używać

- Release korpusu trening / eval / RAG — potrzebujesz **niezmiennego** załącznika do dokumentacji  
- Design-partner / auditor pyta: „jak sprawdzić, że to *te same* bajty co przy pieczęci?”  
- CI / bramka: FAIL ma być **techniczny** (hash/seal), nie polityczny  

**Nie używaj**, gdy ktoś chce pieczęć jako „certyfikat zgodności” albo wyrok o jakości merytorycznej danych.

---

## Ścieżka w 4 krokach

```text
DATASET.md  ──►  manifest.json  ──►  seal + AI bundle  ──►  gate + receipt
 (opis)           (hash drzewa)      (Notary / export)      (verify / 1-pager)
```

### 1) Manifest

```bat
python veritas_manifest.py <katalog_danych> -o manifest.json
```

- Posortowane ścieżki względne + SHA-256; pomija typowe śmieci (`.git`, `.venv`, `__pycache__`, …)  
- Pieczętuj **manifest** (root), nie każdy plik osobno — audyt skali  

Doc: `doc/examples/MANIFEST_PACK.md` (jeśli obecny) · przykład datasheetu: `doc/examples/DATASET.md`

### 2) Seal (Notary Desk)

Cold path UI: [QUICKSTART.md](QUICKSTART.md) §3 (Notary → processing → **Eksportuj paczkę AI…**).

- Preferuj content = `manifest.json`  
- Claim: *integrity over manifest only* — bez sformułowań conformity  

### 3) Integrity Gate

```bat
python skrypty\veritas_integrity_gate.py --bundle <bundle.json> --content <manifest.json>
```

- Exit `0` iff verify przechodzi; inaczej nonzero (pod CI)  
- To jest **bramka audit trail**, nie checklista AI Act  

### 4) Human Receipt

```bat
python veritas_ai_receipt.py <bundle.json> -o HUMAN_RECEIPT.md
```

- Jedna strona: co sprawdzono, jak powtórzyć verify  
- Przykład tonu: `doc/examples/SAMPLE_HUMAN_RECEIPT.md` (gdy jest na dysku)  

Ręcznie / CLI:

```bat
python veritas_ai_verify.py <bundle.json> --content <manifest.json>
```

---

## Skrypty i przykłady (na drzewie)

| Artefakt | Ścieżka (względem root projektu) |
|----------|----------------------------------|
| Manifest CLI | `veritas_manifest.py` |
| Integrity Gate | `skrypty\veritas_integrity_gate.py` (lub `scripts\` — jak na dysku) |
| Human Receipt | `veritas_ai_receipt.py` |
| Verify | `veritas_ai_verify.py` |
| Przykłady | `doc\examples\` (`DATASET.md`, opcjonalnie `SAMPLE_HUMAN_RECEIPT.md`, `MANIFEST_PACK.md`) |

---

## Wording — kopiuj do pitchu / maila

**OK:**  
*„Veritas daje weryfikowalny audit trail integralności i provenance snapshotu danych (hash + seal).”*

**Unikaj:**  
*„Jesteśmy AI Act compliant dzięki Veritas”* · *„pieczęć = conformity”* · *„dowód prawdy treści / braku biasu”*.

Rozróżnienie produktowe: [AI_ACT_AUDIT_TRAIL.md](AI_ACT_AUDIT_TRAIL.md) §1 · szyna: RDZEN §1.13.

---

## Smoke (pilot, ~5 min)

1. Przeczytaj `doc/examples/DATASET.md` (ten flow).  
2. Na małym folderze: `veritas_manifest.py` → identyczny `manifest.json` przy drugim uruchomieniu.  
3. Notary: seal manifestu → eksport bundle.  
4. `veritas_integrity_gate.py` → exit 0; zmień 1 bajt w pliku z manifestu → FAIL.  
5. `veritas_ai_receipt.py` → receipt czytelny dla człowieka spoza zespołu.

---

*Dokument operacyjny Gate 4 (docs only). Nie zmienia invariantów produktu ani UI.*
