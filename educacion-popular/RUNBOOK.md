# RUNBOOK — translating one technique

Every technique is six commands. The only thing that changes between
techniques is the `--page-id` and the input file.

## 0. Intake — three ways in

**A. The book PDF (current path).** The complete book is already downloaded
and sliced into per-technique files under `books/tomo1-text/`, listed in
`notes/TOMO1-INDEX.json`. To get technique *n*:

```bash
python3 -c "import json;print(json.load(open('notes/TOMO1-INDEX.json'))['techniques'][N-1]['file'])"
```

Copy that file to `inbox/<page-id>.raw.txt`, then run the pipeline.

**B. iPhone scan → paste.** Save the paste to `inbox/<page-id>.raw.txt`
(create `inbox/` if needed) — never translate straight from the chat buffer,
so a failed run can be replayed.

**C. A scanned PDF.** Use the `ocr` stage first:

```bash
python3 scripts/pipeline.py --book <slug> ocr --input books/scan.pdf
```

## 1. Run the pipeline

All commands run from the project root. `--book` is a **global** flag: it goes
before the subcommand.

```bash
cd ~/.openclaw/workspace/projects/educacion-popular

python3 scripts/pipeline.py --book tecnicas-participativas \
  repair  --input inbox/01-dinamica-de-grupos.raw.txt --page-id 01-dinamica-de-grupos

python3 scripts/pipeline.py --book tecnicas-participativas \
  segment --input pages/tecnicas-participativas/01-dinamica-de-grupos.es.txt \
          --page-id 01-dinamica-de-grupos

python3 scripts/pipeline.py --book tecnicas-participativas \
  translate --input pages/tecnicas-participativas/01-dinamica-de-grupos.segments.json \
            --page-id 01-dinamica-de-grupos

python3 scripts/pipeline.py --book tecnicas-participativas \
  qa --input output/tecnicas-participativas/01-dinamica-de-grupos.en.json

python3 scripts/pipeline.py --book tecnicas-participativas \
  emit --input output/tecnicas-participativas/01-dinamica-de-grupos.en.json \
       --page-id 01-dinamica-de-grupos

python3 scripts/pipeline.py --book tecnicas-participativas \
  glossary-diff --input output/tecnicas-participativas/01-dinamica-de-grupos.en.json
```

Or the one-shot wrapper, which runs repair → segment → translate → qa → emit
and stops at the first failing stage:

```bash
python3 scripts/pipeline.py --book tecnicas-participativas \
  render --input inbox/01-dinamica-de-grupos.raw.txt --page-id 01-dinamica-de-grupos
```

### exec preflight gotcha

The OpenClaw exec tool refuses chained interpreter calls (`cd X && python3 y.py`
and `python3 -c "..."`). Use the `workdir` parameter for the directory and a
bare `python3 scripts/pipeline.py ...` command.

### Batch: translating every technique

For a whole-book run, loop over `notes/TOMO1-INDEX.json` — each entry gives
the source file and the section. Keep `--resume` on translate so a re-run
after a crash only redoes what is missing. Stop and report any technique
whose QA does not reach PASS rather than pushing it through.

## 2. Check the result

| File | What it holds |
|---|---|
| `pages/<slug>/<id>.es.txt` | repaired Spanish (accents restored) |
| `pages/<slug>/<id>.segments.json` | translation units |
| `output/<slug>/<id>.en.json` | translations + glossary hits |
| `output/<slug>/<id>.en.md` | **the deliverable** |
| `notes/<slug>/<id>.qa.md` | QA report (must say PASS) |
| `notes/<slug>/<id>.glossary-diff.md` | terms worth adding to the lock |

**QA must say `Overall: PASS`.** A FAIL means one of:
- glossary violation → the model drifted from the locked rendering. Fix the
  glossary, or re-run `translate --resume` after correcting it.
- untranslated residue → the model answered in Spanish. Re-run.
- empty translation → a segment failed. Re-run `translate --resume`.
- length sanity → truncation or runaway. Re-run.
- structure mismatch → a segment was dropped. Re-run `translate` without
  `--resume`.

## 3. Grow the glossary

Read `notes/<slug>/<id>.glossary-diff.md`. It proposes Spanish → English pairs
that are not yet locked. Approve the good ones by adding them to
`glossary/glossary.json` under `core_terms` (Spanish key, unaccented; English
value). **The pipeline never writes the glossary itself** — that is deliberate,
because silent term drift is the exact failure this mechanism prevents.

After editing the glossary, re-run `translate --resume` so locked terms take
effect on already-translated segments.

## 4. Known limits

- The segmenter joins soft-wrapped lines into whole paragraphs. A paragraph
  that a scan split across a page boundary will not be rejoined — paste the
  two halves as one block.
- `repair` is a repair, not a rewrite. If it changes wording rather than
  accents, discard the `.es.txt` and fix the raw paste.
- Headings are detected by shape (ALL CAPS, `1. TITLE`, `TECNICA N`). A
  heading in an unusual shape may be classified as body; check the
  `.segments.json` when a technique comes out wrong.
- The source slices come from a scanned 1989 edition, so the Spanish carries
  OCR artifacts beyond diacritics (dropped letters, broken words). The repair
  pass handles the common ones; a technique with heavy damage may need its
  raw file checked by hand.

## Model configuration

| Stage | Model | Why |
|---|---|---|
| repair | `gemma4:31b` | only model that reliably finished a full page (3/3 vs 0-1/3) |
| translate | `glm-5.2` | best naturalness and terminology |
| glossary-diff | `minimax-m3.1-flash` | one term at a time |

`--fast` on `translate` switches to the speed tier.

Do **not** use `minimax-m3.1-flash` or `kimi-k2.7-code` for repair: on a full
technique page they burn the whole token budget on reasoning and return an
empty string.

Known-dead endpoints: `openrouter/deepseek-chat-v3` (HTTP 402, no credit),
`google/*` (no API key in env). Do not use them.
