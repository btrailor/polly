# PIPELINE_SPEC — educacion-popular

Implement `scripts/pipeline.py` in this project. One CLI, subcommand per stage.
No third-party dependencies beyond the Python standard library (3.11 available at
`python3`). HTTP via `urllib.request` only.

## Hard constraints (read carefully — these are execution-environment rules, not style)

1. **Write files via `exec`, not `write`/`apply_patch`.** Your workspace sandbox
   does not include `~/.openclaw/workspace/projects/educacion-popular/`. Use
   `exec` with a heredoc to create the file at its absolute path, e.g.
   `cat > /Users/brettgershon/.openclaw/workspace/projects/educacion-popular/scripts/pipeline.py <<'PYEOF' ... PYEOF`
   That exact form works. `write` and `apply_patch` will fail with a sandbox
   error.
2. **`exec` preflight rejects chained interpreter invocations.** `cd X && python3 y.py`
   is refused. Use the `exec` tool's `workdir` parameter instead of `cd`, and run
   the interpreter as a bare command: `python3 pipeline.py --help`.
   Writing a file via heredoc and running it in the same command chain is fine;
   running `python3 -c "..."` is not.
3. **Never restart, kill, or reload the gateway.** No `openclaw gateway` calls,
   no `launchctl`, no service commands. This pipeline is pure file + HTTP work.
4. Do not modify `openclaw.json`, `~/.openclaw/workspace/REGISTRY.md`, or any
   agent workspace files. This project directory is the only write scope.

## Data sources

- **Endpoints** (OpenAI-compatible `/chat/completions`):
  - Quality tier: base `https://ollama.com/v1`, key `$OLLAMA_PRO_API_KEY`, model `glm-5.2`
  - Speed tier: base `https://ollama.com/v1`, key `$OLLAMA_PRO_API_KEY`, model `minimax-m3.1-flash`
  - Keys come from `os.environ`. Do not hardcode, log, or print key values.
- **Glossary**: `glossary/glossary.json` (see file for shape). It has
  `core_terms` (Spanish -> English), `proper_nouns`, `version`, `notes`.
  The glossary will grow during the project. Never rewrite it from the pipeline;
  only read it. New terms are proposed by the pipeline into a report, never
  auto-committed.

## Subcommands

All subcommands take `--book <slug>` (default `tecnicas-participativas`) and
work under `pages/<slug>/`, `output/<slug>/`, `notes/<slug>/`.

### `repair` — LLM-assisted OCR repair
- Input: `--input <path>` raw iPhone-scan text (may be stdin via `-`).
- Output: writes `pages/<slug>/<page-id>.es.txt` and echoes repaired text to stdout.
- Purpose: iPhone OCR systematically drops Spanish diacritics and mangles
  line-break hyphenation. The repair pass restores accents, rejoins words split
  across lines (`parci-\npalabras` -> `parcialpalabras`), fixes obvious scan
  artifacts, and normalizes spacing. **It must not translate, summarize, or
  paraphrase.** It must not add or remove sentences.
- Prompt the model to output ONLY the repaired Spanish text, nothing else.
- Temperature 0.1. Use the **speed tier** model for this stage.

### `segment` — split a page/technique into translation units
- Input: `--input <path>` (repaired Spanish text, or raw if repair not yet run).
- Output: writes `pages/<slug>/<page-id>.segments.json`, an array of segments:
  ```json
  [{"id": "seg-001", "kind": "heading|body|list|note", "title": "optional",
    "source": "spanish text"}]
  ```
- Segmentation rules:
  - A **heading** is a short line (<= 90 chars) that is not a full sentence
    (no trailing period, or ALL-CAPS, or numbered like `1. DINAMICA DE GRUPOS`).
  - Preserve the book's own structure: numbered techniques become their own
    segment group. If a `TÉCNICA N` / `TECNICA N` heading is found, start a new
    group there.
  - List items are detected by a leading `-`, `*`, `•`, or `1.`/`a)`/`i)` marker
    and keep their marker.
  - Body paragraphs are the default.
  - Never split a paragraph mid-sentence. Never merge two paragraphs.
  - Keep original Spanish exactly; only normalize whitespace.

### `translate` — translate segments with the glossary lock
- Input: `--input <path>` segments JSON (or `--input -` for stdin).
- Output: writes `output/<slug>/<page-id>.en.json`:
  ```json
  {"id": "seg-001", "kind": "heading", "title": "...",
   "source": "spanish", "translation": "english", "glossary_hits": ["term", ...]}
  ```
- Prompting requirements:
  - System prompt: professional translator of Spanish pedagogical literature
    (Latin American popular education / participatory methods) into natural
    English. Do not calque Spanish syntax. Use precise participatory-education
    terminology. Output only the translation.
  - **Inject the glossary lock into the prompt** as an explicit term list and
    instruct: "Use these canonical renderings verbatim; do not re-translate them
    differently." Include only terms whose Spanish form actually appears in the
    segment (case-insensitive substring match), to keep the prompt small.
  - Translate segment-by-segment, never the whole document in one call.
  - Quality tier (`glm-5.2`) by default; `--fast` flag switches to the speed tier.
  - temperature 0.1, max_tokens 4000.
  - Batch segments so that one request covers 3-6 segments, but each segment's
    translation must be independent and returned as a JSON array matching input
    ids. **Ask for JSON output** (`response_format={"type":"json_object"}` where
    the endpoint supports it; otherwise instruct and parse defensively).
  - **Parse defensively**: strip markdown code fences, extract the JSON array via
    a bracket-matching scan (not a naive regex), and if parsing fails, retry that
    batch once with a stricter instruction. If it still fails, fall back to
    translating each segment in that batch individually. Never silently drop a
    segment — if a segment cannot be translated, emit it with
    `"translation": ""` and `"error": "<reason>"` so QA can catch it.
  - Record `glossary_hits`: which glossary Spanish terms appeared in the source
    segment.
  - **Do not** let the model see the glossary's English side for terms that are
    not in the segment.
- `--resume` flag: skip segments that already have a non-empty translation in
  the output file (so a re-run after a crash is cheap and idempotent).

### `qa` — quality gate
- Input: `--input <path>` translated segments JSON.
- Output: writes `notes/<slug>/<page-id>.qa.md` AND prints a summary.
- Checks:
  1. **Glossary adherence**: for every glossary term that appeared in a source
     segment, the expected English rendering must appear in the translation
     (case-insensitive). Report violations with segment id.
  2. **Untranslated residue**: the translation must not contain long runs of
     Spanish function words / accented vocabulary that indicate the model
     returned Spanish or mixed languages. Heuristic: count Spanish-only
     stopwords (` de la el que en y los las un una para con por se su al es
     del son como mas pero`) present in the translation; flag if >= 3 distinct
     hits.
  3. **Empty/missing translations**: any segment with empty translation.
  4. **Structure parity**: the number and order of translated segments must match
     the source segments JSON.
  5. **Length sanity**: flag translations whose length is < 40% or > 200% of
     the source character count (likely truncation or runaway).
- The report states PASS or FAIL overall plus per-check counts.

### `emit` — assemble finished technique markdown
- Input: `--input <path>` translated segments JSON.
- Output: writes `output/<slug>/<page-id>.en.md`.
- Markdown conventions:
  - `#` for the top-level technique heading, `##`/`###` for subheadings,
    preserving the source's heading depth.
  - List items become `-` bullets (keeping the source marker semantics).
  - Body paragraphs as plain paragraphs, blank line between.
  - No translator commentary, no notes, no scaffolding in the output file.
  - A trailing blockquote section titled `> **Translator's note**` is allowed
    only if `--note "..."` is passed.

### `glossary-diff` — propose new glossary terms
- Input: `--input <path>` translated segments JSON.
- Output: writes `notes/<slug>/<page-id>.glossary-diff.md` listing
  Spanish→English pairs seen in the source/translation that are NOT yet in
  `glossary.json`, with a frequency count, so Brett can approve additions.
  **Never modify `glossary/glossary.json` itself.**
- Heuristic: propose a term when a multi-word Spanish noun phrase (2+ words)
  appears in the source and its translation's English phrase is not already
  locked. Keep the list small and deduplicated.

### `render` — whole-book convenience wrapper
- Runs `repair` -> `segment` -> `translate` -> `qa` -> `emit` for one input
  file, stopping at the first failing stage, and prints a one-line summary of
  each stage. Accepts `--fast`, `--page-id`, `--note`.

## Global requirements

- Every API call: 180s timeout, one retry with exponential backoff on
  network/5xx errors, and a clear error message on 401/402/429.
- Every stage prints a one-line `STAGE: ok|fail (detail)` summary.
- The script must run from any working directory. Resolve all paths relative to
  the **project root**, computed as the parent of the script's own directory
  (`Path(__file__).resolve().parent.parent`). Do not rely on `cwd`.
- Add `--dry-run` to `translate` that prints the prompts it would send without
  calling the API. Useful for inspection.
- Logging: print progress to stderr, keep stdout clean for machine-readable
  output where practical.

## Acceptance test (must pass before you report done)

Create a fixture and prove the pipeline end to end:

1. Write `tests/fixture.es.txt` containing realistic iPhone-scan-style Spanish
   text with **dropped diacritics** and **hyphenated line breaks**. Use this
   content (adapt formatting but keep the typos deliberate):

```
1. DINAMICA DE GRUPOS

La dinamica de grupos es una tecnica de participacion que permite
desarrollar procesos de aprendizaje y trabajo cooperativo en grupos
pequeños. Su origen se remonta a los trabajos de Kurt Lewin en la decada
de 1940, y ha sido utilizada posteriormente por el movimiento de la
educacion popular latinoamericana.

A diferencia de la exposicion frontal, esta tecnica privilegia la
participacion activa y la reflexion colectiva sobre la realidad.

- Reglas del juego acordadas por el grupo
- Revision al final de cada sesion
```

2. Run, in order, using the `workdir` parameter (NOT `cd`):
   `python3 pipeline.py repair --input tests/fixture.es.txt --page-id fixture`
   `python3 pipeline.py segment --input tests/fixture.es.txt --page-id fixture`
   `python3 pipeline.py translate --input pages/tecnicas-participativas/fixture.segments.json --page-id fixture`
   `python3 pipeline.py qa --input output/tecnicas-participativas/fixture.en.json`
   `python3 pipeline.py emit --input output/tecnicas-participativas/fixture.en.json --page-id fixture`
   `python3 pipeline.py glossary-diff --input output/tecnicas-participativas/fixture.en.json`
3. Confirm:
   - The repaired `.es.txt` has **accents restored** (`dinámica`, `técnica`,
     `educación popular latinoamericana`, `revisión`, `pequeños`).
   - The emitted `.en.md` contains English (no Spanish residue) and renders the
     heading + the two bullets.
   - `qa` reports PASS on the glossary check for `dinamica de grupos` ->
     `group dynamics`, `educacion popular` -> `popular education`,
     `reglas del juego` -> `ground rules`.
   - `glossary.json` is **byte-identical** before and after (verify with
     `shasum`).
4. Report the actual command output. Do not claim success without pasting
   real output — a silent no-op here means the pipeline does not work.

## Report back

- The absolute path of the implemented script.
- The real stdout/stderr of the acceptance run.
- `shasum` of `glossary.json` before and after.
- Any stage you could not make work and exactly why.
