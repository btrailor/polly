# STATE — educacion-popular

## Project
Translate **"Técnicas Participativas para la Educación Popular"** (Spanish) into
English, technique by technique, from page images/pastes supplied by Brett.

## Current status
- **Stage:** pipeline implemented, verified end-to-end, awaiting first real technique.
- **Book location:** not yet on disk (Brett supplies scans/pastes in chat).
- **Techniques translated:** 0 real ones. The fixture technique (Group Dynamics)
  ran clean through the full chain as the verification case.
- **Last updated:** 2026-11-19

## Pipeline
`scripts/pipeline.py` — six subcommands: `repair`, `segment`, `translate`,
`qa`, `emit`, `glossary-diff`, plus `render` (runs the whole chain).
`RUNBOOK.md` has the per-technique command sequence.

Models: repair + glossary-diff use `minimax-m3.1-flash`; translate uses
`glm-5.2`.

### Defects found and fixed during verification
The first implementation passed a naive read but failed under test. Seven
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
   on truncation and on empty responses, and the term-lookup call has enough
   headroom.
7. **QA structure parity was hardcoded to "ok"** and `render` crashed with
   `'Namespace' object has no attribute 'resume'`. Both fixed; the parity
   check now compares ids and order against the sibling segments file.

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
- [ ] First real technique translated and Brett-reviewed.
- [ ] Capture where Brett wants finished translations filed long-term (vault path).
      Likely `03-Scrolls` — the vault conventions place "pedagogical theory,
      educational design, Freire, popular education" in the Scrolls domain.
- [ ] Book structure research (delegated) — whether a digital copy exists with
      extractable text, and the full technique list.
