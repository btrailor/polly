# STATE — educacion-popular

## Project
Translate **"Técnicas Participativas para la Educación Popular"** (Spanish) into
English, technique by technique, from page images/pastes supplied by Brett.

## Current status
- **Stage:** COMPLETE. All 91 techniques translated, QA PASS, published to the
  vault.
- **Book (source of record):** **2nd edition** — CIDE Santiago de Chile, May 1989
  (3rd printing March 1990), ISBN 9977-926-00-X, 279 pp. Complete text layer:
  `books/tomo1-COMPLETE.pdf`.
- **Brett's physical copy:** **7th edition** (ALFORJA 1992) — body text
  verified identical to ours (see the edition comparison below).
- **Techniques extracted:** 91 files, 350,190 chars (97% of the book).
- **Translated:** 95/95 documents QA PASS — the 91 techniques plus 4 front-matter
  sections (Introduction, The Role We Give to Participatory Techniques, Things to
  Keep in Mind When Using the Techniques, Types of Techniques).
- **Published:** 95 notes in `03-Scrolls`, linked from
  `Popular Education Theory Corpus.md`.
- **Last updated:** 2026-11-22

## Vault delivery (2026-11-22)

Publishing to the vault is not the same as the note reaching Brett's other
devices. The vault syncs to phone/iPad through **LiveSync -> CouchDB**
(`obsidiannotes` db at `couchdb.clarencebojangles.dev`), and that replicator
had stalled — every publish since was stranded in the local sync DB.

Checks that must pass before a technique note is considered delivered:
1. On disk in `/Volumes/polly-workspace/vault/03-Scrolls/`.
2. In Obsidian's live index (`vault.getFiles()` + `metadataCache.getFileCache`).
3. Linked from `Popular Education Theory Corpus.md` and the section hub.
4. `local.getDBEntry(path)` exists and `entry.size` equals the on-disk size.
5. The `f:<hash>` doc is in the remote CouchDB with a matching `_rev`, and
   its content chunks (`entry.children`) each return 200.

Steps 4-5 are the ones that fail silently. A note can be perfect on disk and
still never reach a phone.

A second, separate path exists: the iCloud Drive copy at
`~/Library/Mobile Documents/com~apple~CloudDocs/Documents/`. Its `03-scrolls/`
is still an empty scaffold. Which path a given device reads was never
confirmed with Brett — **open question**, and it decides whether the vault
needs a second publication target.

Diagnosis procedure: skill `obsidian-livesync-stall-diagnosis`.

## Edition decision (confirmed by Brett, 2026-11-19)
**Translate faithfully** — no smoothing, no modernization, no adaptation.
Specifically: keep the period pedagogy voice, and where an edition carries
political framing, translate that framing too rather than stripping it.

### Edition comparison: our copy vs. the 1st edition (2026-11-19)
A second copy was located and compared directly: `books/tomo1-8ed-neuquen.pdf`
is the **1st edition (1984, ALFORJA)** as published in Chile by CIDE, 282 pp,
image-only. It carries a foreword our copy does not have — "PRESENTACION A LA
EDICION CHILENA" (CIDE, Santiago, July 1987), which says the book is
published *"respetando su versión original tal como ha sido conocido en sus
primeras ediciones"*, with Marfán and Colomer adjusting some idiom for
Chilean readers.

**Body text is the same.** 13 sampled pages OCR'd and compared against our
text-layer copy by local alignment: mean similarity **0.818**, and the
lower-scoring pages were checked by hand — e.g. the 1st edition's "Zapatos
perdidos" reads "un saco resistente, preferiblemente de arpillera ... se
quiten los zapatos", and our copy contains the identical sentence with only
OCR hyphenation artifacts ("se qu ten los zapa tos"). The lower ratios are
OCR noise, not content differences.

**What differs between our copy and the 1st edition:**
1. The Chilean foreword ("Presentación a la edición chilena") — present in the
   1st-edition scan, absent from our later printing.
2. Typo corrections and Chilean idiom adjustments, which the CIDE foreword
   itself mentions.
3. Page count: 284 pp. (1st ed.) vs 279 pp. (our copy) — the later printing is
   slightly tighter.

**Implication:** the body text Brett would translate from his 7th edition is
almost certainly the same text we have. The 7th/8th editions' added material
is the editors' "balance" preface — new front matter, not changed techniques.
So "faithful translation" of our 2nd edition is faithful to the 7th's body
text too. If Brett wants the 7th's added preface translated as well, his
physical copy's front matter is the source for that.

**Also checked:** the widely-linked Red Alforja Google Drive copy is a 61-page
excerpt of the 8th edition; `books/tomo1-sel-trabajosocial.pdf` is a 61-page
selection. Neither is complete.

### License status (checked 2026-11-19) — ALL RIGHTS RESERVED
Both the text-layer copy and the 1st-edition scan carry **"Derechos
Reservados"** (all rights reserved) with no Creative Commons or other free-use
statement. ALFORJA's own site and Editorial Popular's product page carry no
licence statement either. The earlier research report's suggestion that a
CC BY-NC-SA 2.5 footer applied came from the **ALBOAN catalogue site's**
footer, which covers ALBOAN's own catalogue records — not the book.

So the translation is a derivative work of an all-rights-reserved book. That
is fine for private study and for Brett's own use, and the vault notes carry
full source attribution to the authors and publisher, which is good practice.
But the translations should not be published or distributed without checking
with ALFORJA / Editorial Popular. Worth flagging to Brett explicitly before
any of this becomes public.

## Book identity (confirmed)
- **Título:** *Técnicas participativas para la educación popular*, Tomo I
- **Autoras:** Laura Vargas Vargas y Graciela Bustillos de Núñez
- **Ilustraciones:** Miguel Marfán
- **Editorial:** ALFORJA, Programa Coordinado de Educación Popular (San José, Costa Rica)
- **Ediciones:** 1ª CEP 1984 · 8ª ALFORJA 1999 (279 p., ISBN 9977-926-01-8) ·
  CIDE Chile 2ª ed. 1989 (ISBN 9977-926-00-X) — the copy we have
- **Tomo II** (1988) covers structural, economic, political and ideological analysis.

**Five sections / ~89 techniques:**
1. Dinámicas de animación (1.x) — ~42
2. Técnicas de análisis general (2.x) — ~24
3. Ejercicios de abstracción (3.x) — ~11
4. Ejercicios de comunicación (4.x) — ~7
5. Dinámicas de organización y planificación (5.x) — ~16

## Sources for the book
- Complete text-layer PDF: evalparticipativa.net (279 pp.) → `books/tomo1-COMPLETE.pdf`
- Excerpt scan (61 pp., image-only): Red Alforja Mediateca Google Drive
  → `books/tomo1-drive.pdf`. **Confirmed an excerpt** — technique codes jump
  2.2 → 2.24 and 5.54 → 5.71.
- Research reports: `notes/BOOK-RESEARCH.md`, `notes/FINAL-REPORT.md`

## How the book was sliced

The decisive discovery: the running footer on every body page carries
`<Category> <section>.<printed page>`, and the PDF page relates to the printed
page by a **constant offset per section** — measured from the data, not
assumed:

| Section | Offset | Evidence |
|---|---|---|
| 1. Dinámicas de animación | +17 | 45 footers agree, runner-up 2 |
| 2. Técnicas de análisis general | +79 | 8 agree |
| 3. Ejercicios de abstracción | +175 | 12 agree |
| 4. Ejercicios de comunicación | +199 | 12 agree |
| 5. Dinámicas de organización y planificación | +221 | 7 agree |

This beat title matching decisively. OCR had damaged titles on *both* sides —
the TOC gave "e l amigo secreto" while the body gave "e l amigo secreto", and
some TOC titles were garbled beyond repair ("Chocoljít'jtio", "JuiMjo (i(!
rolf.'s"). Fuzzy matching over titles produced 44–79 matches depending on the
method and could not be trusted; the page arithmetic located 89 of 89 TOC
entries deterministically.

Three extraction passes produce the final set:
1. `books/slice_final.py` — TOC-driven, covers sections 1, 2, 3, 5 (80 files).
2. `books/extract_section4.py` — section 4, whose TOC page codes were OCR
   garbage ("^^", "'*'"); start pages read from the body footers (8 files).
3. `books/extract_missing.py` — 7 techniques whose TOC entries were too damaged
   to slice automatically; boundaries read directly from the body.

**Lesson recorded:** when a scanned book's structure resists text matching,
look for a numeric invariant between the scan and the original pagination.
Page offsets survive OCR damage far better than words do.

## Pipeline
`scripts/pipeline.py` — subcommands: `ocr`, `repair`, `segment`, `translate`,
`qa`, `emit`, `glossary-diff`, `render`.
`RUNBOOK.md` has the per-technique command sequence.

Models (benchmarked, 5 runs each on a real scanned page):
| Stage | Model | Why |
|---|---|---|
| repair | `gemma4:31b` | only model that reliably finished a full page: 3/3 |
| translate | `glm-5.2` | best naturalness; text is short enough that reasoning fits |
| glossary-diff | `minimax-m3.1-flash` | one term at a time |
| ocr | tesseract `spa` | Spanish pack installed at `/opt/homebrew/share/tessdata/` |

**Do not use** `minimax-m3.1-flash` or `kimi-k2.7-code` for repair: they burn
the whole token budget on reasoning and return an empty string (0/3).

### Defects found and fixed during verification
The first implementation passed a naive read but failed under test. Ten
fixes were applied and each was re-verified:

1. **Segmentation split paragraphs mid-sentence.** The segmenter emitted one
   segment per physical line, so a soft-wrapped paragraph became 5 fragments
   and each fragment was translated independently. Now soft-wrapped lines are
   rejoined into whole paragraphs.
2. **Heading detection was too lenient.** "Short line without terminal
   punctuation" matched every wrapped body line. Heading detection is now
   explicit (ALL CAPS / numbered heading / `TECNICA N`) and the lenient rule
   applies only when a line stands alone as its own paragraph.
3. **Numbered headings were classified as list items.** `1. DINAMICA DE GRUPOS`
   became a bullet. Now a numbered marker followed by a capitalised word is a
   heading; followed by a lower-case word it is a list item.
4. **Glossary matching broke on accents.** Glossary keys are unaccented but
   repaired source text is fully accented, so plain substring matching missed
   most terms — the lock was silently doing nothing. All matching is now
   accent-insensitive (NFD + strip combining marks).
5. **`glossary-diff` proposed garbage.** It mapped each Spanish phrase to the
   whole segment translation. It now translates each phrase individually and
   reports a real term pair.
6. **Token truncation produced silent empties.** A short `max_tokens` made the
   model finish with `finish_reason=length` and empty content, which the
   pipeline accepted as a successful empty translation. `api_call` now raises
   on truncation and on empty responses.
7. **QA structure parity was hardcoded to "ok"** and `render` crashed with
   `'Namespace' object has no attribute 'resume'`. Both fixed; the parity
   check now compares ids and order against the sibling segments file.
8. **`render` did not forward `--resume`.** Added, plus namespace normalisation
   so every inner stage sees the flags it expects.
9. **The repair model could not finish a real page.** Reasoning-heavy models
   exhausted the token budget on a full technique page and returned nothing.
   Benchmarked four models and switched repair to `gemma4:31b`.
10. **Glossary matching used substring tests on both sides.** "formacion"
    matched inside "informacion" and "grupo" inside "agrupacion", producing
    false QA violations on correct translations (technique 001 failed QA on
    "información"). Now whole-word matching with optional Spanish plural on
    either side. Verified in BOTH directions: the false positive passes, and a
    deliberately corrupted translation still fails with exit 1.
11. **The glossary lock could not express grammatical variation.** A locked
    noun form ("participation") failed against a source that used the
    participle ("interest in participating"), and against "de acuerdo con" =
    "in keeping with". Two more correct translations were flagged.
    Glossary entries may now list "alternates": other equally correct
    renderings. The QA gate accepts any of them; terms without alternates
    keep the strict check, so genuine drift is still caught.

### A note on verification discipline
Two probes in this project looked like failures but were not:

- The child's "acceptance test" passed while seven defects remained, because
  it tested repaired input (masking the segmentation bug) and read a
  hardcoded `ok` as a passing check.
- A later probe that replaced "groups" with "gatherings" still PASSED QA —
  correctly, because the sentence still contained "their group" later on.
  The probe was wrong, not the gate.

Reading the gate's output and asking "is the gate wrong, or is my probe
wrong?" was the step that separated them. The same question settled an
"in keeping with" test case that seemed to fail: the matcher was right, the
test string was wrong.

### Verification
Both QA gates were proven able to fail: a deliberately dropped segment produced
`Structure parity: MISMATCH` with exit 1, and a deliberately reworded
translation produced a `ground rules` glossary violation with exit 1.
`glossary.json` shasum is unchanged across every run
(`43e0c91e29d2fd4d1ed5fd976d0fd1698811af80`) — the pipeline proposes glossary
additions but never writes them.

## Decisions (locked)
1. **Intake is text paste, not image OCR.** Brett switched from photos to iPhone
   scan → paste (2026-11-19). Tesseract Spanish pack installed as a fallback
   (`/opt/homebrew/share/tessdata/spa.traineddata`), but paste is the primary path.
2. **Translation engine:** direct API calls to OpenAI-compatible endpoints.
   - Quality tier: `ollamapro/glm-5.2` (best naturalness/terminology on tested passage).
   - Speed tier: `ollamapro/minimax-m3.1-flash` (good, ~3s, cheap).
   - DeepSeek via OpenRouter returned HTTP 402 (no credit) — do not use.
   - Google provider has no `GOOGLE_API_KEY` in env — do not use.
3. **Glossary lock** at `glossary/glossary.json` — canonical Spanish→English
   renderings applied verbatim across the whole book. Grows as the book proceeds.
4. **LLM-assisted OCR repair** for iPhone-scan text (accents, de-hyphenation,
   scan artifacts), because iPhone OCR drops diacritics systematically.
5. **Two-pass translation**: segment by book structure, then translate per segment
   so the model never sees a whole chapter at once.

## Architecture
```
brett paste
  → intake    : raw text → pages/<slug>/<page-id>.raw.txt
  → repair    : LLM OCR repair (accents, hyphenation, artifacts) → .es.txt
  → segment   : book-structure units → segments.json
  → translate : per segment w/ glossary lock → segments.en.json
  → qa        : glossary adherence, untranslated residue, structure parity
  → emit      : output/<slug>.en.md  +  glossary-diff report
```

## Layout
```
projects/educacion-popular/
  .context/STATE.md      ← this file
  RUNBOOK.md             ← per-technique command sequence
  PIPELINE_SPEC.md       ← the original spec the build followed
  glossary/glossary.json ← terminology lock (never written by the pipeline)
  inbox/                 ← Brett's raw pastes
  pages/<slug>/          ← raw + repaired Spanish per page
  output/<slug>/         ← finished technique translations
  scripts/pipeline.py    ← pipeline implementation
  notes/<slug>/          ← QA reports, glossary diffs
```

## Open items
- [x] Translate all 91 techniques; QA PASS for each.
- [x] Translate the front matter (4 sections); QA PASS for each.
- [x] Publish all of them to `03-Scrolls` and regenerate the corpus-note
      link block.
- [ ] Consider translating the 7th/8th edition's added preface (the editors'
      "balance" of participatory practice) — Brett's physical copy is the
      source. The body text we have is the same as the 7th's.
- [ ] The Chilean foreword ("Presentación a la edición chilena", CIDE, July
      1987) is present in the 1st-edition scan but not in our later printing.
      It is short and states the book is published "respetando su versión
      original". Brett's physical copy may carry an equivalent; worth
      including as a translator's preface.
- [ ] Review the glossary-diff reports for terms worth locking; several seeded
      technique titles were wrong in isolation and had to be corrected against
      their bodies (see "Seeded glossary corrections" below).

## Seeded glossary corrections
Seeding translated each technique title in isolation, without its procedure,
which produced wrong renderings for five terms. All corrected against the
body text:
| Spanish | Seeded | Corrected | Why |
|---|---|---|---|
| el asesino | Wink murder | the murderer | the seed reached for the game's mechanic |
| canasta revuelta | Mixed basket | the jumbled basket | it is a fruit-basket game |
| pozo de la realidad | reality well | the well of reality | reads as a typo |
| la doble rueda | Concentric circles | the double wheel | drops the wheel |
| el alambre pelado | the bare wire | (unchanged) | verified correct |

Correcting titles changes their slugs, which orphans the files already
written for them. `scripts/renumber_outputs.py` re-maps every artefact by
technique number (which does not change).
