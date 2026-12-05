# Veritas × AI Act — ścieżka audit trail (nie „compliance”)

**Wersja:** `v21.6.0`  
**Status:** dokument operacyjno-architektoniczny (nie porada prawna)

Powiązane: [AI_VERIFIABLE_DATA_PIPELINE.md](AI_VERIFIABLE_DATA_PIPELINE.md) · [QUICKSTART.md](QUICKSTART.md) · [DATA_INTEGRITY_PACK.md](DATA_INTEGRITY_PACK.md)

---

## 1. Rozróżnienie (kanoniczne)

| Veritas **dowodzi** | Veritas **nie dowodzi** |
|---------------------|-------------------------|
| Integralność bajtów (SHA-256) | Jakości etykiet / „prawdy” treści |
| Provenance: kto / jaki klucz / jaki claim w paczce | Legalności licencji (trzeba ją *zadeklarować* i mieć dowody poza hashem) |
| Istnienie w czasie względem kotwicy (OTS / L1 / RFC3161, gdy użyte) | Braku biasu, reprezentatywności, safety datasetu |
| Niezmienność snapshotu po pieczęci | Kompletności QMS / RMF / DPIA / human oversight |
| Weryfikowalność O(1) przez trzecią stronę / agenta | Że system jest „AI Act compliant” |

**Formuła sprzedażowa / docs (dozwolona):**  
*cryptographic audit trail for training, eval, and RAG source data under AI Act documentation and transparency duties.*

**Formuła zabroniona:**  
*„AI Act compliant thanks to Veritas”* / *„spełniamy AI Act pieczęcią”*.

AI Act (GPAI, high-risk, transparency) wymaga **governance + dokumentacji + zarządzania ryzykiem**. Pieczęć Veritas to **warstwa dowodu nienaruszalności i czasu** w tej dokumentacji — nie zastępstwo programu zgodności.

---

## 2. Po co to w treningu / eval / RAG

W epoce syntetycznych korpusów i cichego prze-labelowania, auditor pyta m.in.:

1. Jaki był **konkretny snapshot** danych użyty do trenowania / ewaluacji / indeksu RAG?  
2. Czy artefakt **nie został zmieniony** po dacie deklaracji?  
3. Kto **podpisał claim** („to jest release `train-v0.3` z dnia D”)?  
4. Czy datasheet / licencje / wykluczenia PII istniały **przed** (lub równolegle z) użyciem?

Markdown (lub JSON sidecar) + manifest SHA-256 + `veritas_ai_bundle_v1` odpowiadają na 1–3 kryptograficznie; punkt 4 wymaga treści datasheetu i procesów organizacyjnych — Veritas tylko **zamyka** tę treść w czasie.

---

## 3. Minimalny zestaw artefaktów (rekomendowany)

Dla jednego release’u datasetu / korpusu eval / indeksu wiedzy:

| # | Artefakt | Rola |
|---|----------|------|
| 1 | `DATASET.md` (lub `datasheet.md`) | Ludzki opis: cel, źródła, licencje, PII, wykluczenia, ograniczenia |
| 2 | `manifest.json` (lub `manifest.sha256`) | Lista ścieżek względnych + SHA-256 każdego pliku + hash samego manifestu |
| 3 | Snapshot danych (tar/zip/parquet tree) | Bajty treningowe / eval — **nie** muszą być publiczne |
| 4 | `veritas_ai_bundle_v1` na **manifest** (preferowane) lub na `DATASET.md` | Paczka AI: content hash + identity + seal + claim |
| 5 | (opcjonalnie) kotwica OTS / L1 / RFC3161 | Publiczny stempel czasu, gdy sieć / węzeł dostępne |

**Preferencja:** pieczętuj **manifest**, nie każdy plik osobno. Audyt skali = jeden root hash; weryfikacja pliku = wpis w manifeście + opcjonalny re-hash.

Cold path UI: [QUICKSTART.md](QUICKSTART.md) (Notary Desk → eksport paczki AI → `veritas_ai_verify.py`).

---

## 4. Szablon `DATASET.md` (kopiuj)

```markdown
# Dataset: <nazwa> · release <semver lub data>

## Identity
- Owner / publisher:
- Contact (PayNym / npub / email org — bez KYC, jeśli sovereign):
- Release id:
- Created (UTC):
- Intended use: training | eval | RAG | other

## Scope
- Modalities (text/image/audio/code/…):
- Language(s):
- Approx. size (docs / tokens / hours):
- Geographic / domain notes:

## Provenance of sources
- Upstream sources (URL, crawl date, license URL):
- Synthetic share (% / method), if any:
- Human annotation: yes/no · guideline version:

## Licenses & rights
- Dataset license:
- Upstream license conflicts: none | listed:
- Commercial use: allowed | restricted | unknown
- Opt-out / removal process:

## Personal data & risk
- PII expected: no | yes (categories):
- Filtering / redaction applied:
- Special categories (if any):
- Residual risk note:

## Quality & limitations (non-crypto)
- Known biases / gaps:
- Label error estimate (if any):
- Do **not** treat as semantic ground truth for X:

## Veritas seal
- Manifest path: `manifest.json`
- Bundle path: `…veritas_ai_bundle….json`
- content_sha256 (manifest):
- seal_id:
- Anchor: local-only | OTS | L1 | RFC3161
- Verify: `python veritas_ai_verify.py <bundle> --content manifest.json`

## Changelog
- <date> <release>: …
```

Ten plik **sam w sobie** nie jest zgodnością z AI Act; po pieczęci staje się **niezmiennym załącznikiem** do dokumentacji modelu / GPAI.

---

## 5. Szablon claim w paczce AI (intent)

Przykładowe pola claim (dostosuj do `veritas_ai_bundle_v1`):

```text
intent: notary | protect
claim: "Release <id> training/eval snapshot; integrity over manifest only.
        Not a statement of semantic truth, bias-freeness, or AI Act conformity."
```

Agent weryfikujący / auditor powinien czytać claim dosłownie: **integralność snapshotu**, nie certyfikat regulacyjny.

---

## 6. Mapowanie na obowiązki dokumentacyjne (orientacyjne)

| Potrzeba dokumentacyjna (typowa pod AI Act / GPAI docs) | Rola Veritas |
|--------------------------------------------------------|--------------|
| Opis danych treningowych / eval | Treść `DATASET.md` |
| Wersjonowanie i niezmienność deklarowanego korpusu | Manifest + seal + opcjonalna kotwica |
| Transparentność wobec klienta / auditora | Bundle + `veritas_ai_verify` |
| Łańcuch dostaw danych (data lineage) | Datasheet + kolejne seale na release’ach |
| Ocena ryzyka, bias, copyright strategy | **Poza** Veritas (proces + prawnicy + QMS) |
| Oznakowanie AI / instrukcje użycia modelu | **Poza** Veritas (product/compliance) |

Nie rozciągaj mapowania: im mniej „magicznego compliance”, tym wiarygodniejszy produkt.

---

## 7. Workflow operacyjny (zespoły / design partners)

1. Zamroź drzewo danych → wygeneruj `manifest.json`.  
2. Wypełnij `DATASET.md` (licencje i PII **przed** publicznym claimem).  
3. Notary Desk: ostempluj manifest (i/lub datasheet) → **Eksportuj paczkę AI…**.  
4. `python veritas_ai_verify.py bundle.json --content manifest.json` → `OK`.  
5. Załącz bundle + datasheet do model card / technical documentation / due diligence pack.  
6. Nowy release = nowy manifest + nowy seal (nie „dopisz w miejscu”).

Offline: ścieżka bez OTS nadal ważna jako lokalny audit trail ([QUICKSTART.md](QUICKSTART.md) §4).

---

## 8. Monetizacja (Tier 1, zgodna z oceną whitepapera)

**Tak (SKU):**

- Notary Pro / pilot: sealing release’ów datasetów  
- AI bundle + verify CLI/API: pakiet „audit trail for training data”  
- Consulting: HWI/node + onboarding datasheet+manifest dla design partnera  

**Nie:**

- „AI Act insurance”, certyfikat zgodności, token, BCI/ASI jako compliance theater  

Granica oferty: twarda kryptografia (hash, podpis, manifest) zostaje oddzielona od metafory i od obietnicy zgodności regulacyjnej.

---

## 9. Honest limitations (powtórzenie pod audyt)

- Pieczęć nie legalizuje danych bez licencji.  
- Pieczęć nie czyści PII.  
- Pieczęć nie zastępuje DPIA / risk management.  
- Publiczny mempool / telemetria ≠ dowód; dowód = Twój seal + weryfikowalny hash.  
- Soft-sign lab pozostaje OFF poza świadomym eksperymentem.

---

## 10. Definition of done (docs + produkt)

- [x] To rozróżnienie zapisane w docs (ten plik)  
- [ ] Przykładowy `DATASET.md` + manifest w `doc/examples/` (opcjonalny follow-up)  
- [ ] Export z Notary Desk z gotowym claimem „training snapshot / not conformity”  
- [ ] Jedno zdanie w ofercie pilot: audit trail ≠ conformity  

Gate produktowy: design partner i pierwsza faktura na Notary/AI pack, bez obiecywania regulacyjnego stempla.

---

*Ten dokument uzupełnia pipeline AI-verifiable o kontekst AI Act. W razie sporu interpretacyjnego wygrywa §1 (rozróżnienie).*
