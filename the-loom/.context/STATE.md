# Project State: The Loom

> Last updated: 2026-10-29 EDT

## Current Phase: Worldbuilding integration built — worldbuild.py + story-tracker world bible loading + scene-dispatcher world bible context injection. Story-tracker + scene-dispatcher system built. Tarot Daily Draw mechanism built and cron-registered. **Syntaxis Conductor integration live-tested — local model can now orchestrate the full scene generation pipeline.**

## D16 Model Control — all four generative scripts (2026-10-29)

`scene-dispatcher.py` and `revision-pipeline.py` now accept model overrides, completing the set:
- `scene-dispatcher.py --model <name>` — threaded through `generate_scene()` and `revise_scene()`.
- `revision-pipeline.py --analysis-model <name>` and `--revision-model <name>` — threaded through `generate_general_notes()`, `revise_scene_pass1()`, `revise_scene_pass2()`.

With these, **all four** generative scripts (`idea-init.py`, `worldbuild.py`, `scene-dispatcher.py`, `revision-pipeline.py`) accept a model override, so a Syntaxis chain step's declared model is CONTROLLING rather than advisory.

`revision-pipeline.py` also now **logs the model it used** (`Model: <name>` and `via Ollama (Model: <name>)`), and `chain_runner.py`'s `extract_actual_model()` learned that pattern — so the chain can report the model a step really used instead of guessing.

Regression test `scripts/test_model_override.py` now runs **21 checks** (was 10) across all four scripts: the override reaches the request payload, and the no-flag path is unchanged.

### Bug found and fixed: generated world-bible content was silently discarded
`worldbuild.py`'s `discover_world_bible_dir()` checked only the **parent** directory for the `world-bible.md` index. A project whose index lives at its own root (`Stories/Underlight/world-bible.md`) resolved to `None`, so the domain was **printed to stdout instead of written** — 10,312 characters of real generated content (livestock, wild species, fantastical creatures) thrown away, while the chain step still exited 0 and passed its gate. The project directory itself is now checked first.

## Conductor Integration (2026-09-14)

### What was built
- **Syntaxis Conductor** at `~/.openclaw/workspace/projects/syntaxis/conductor/` — domain-agnostic orchestration wrapper for small local models.
- **Loom domain pack** at `conductor/domains/loom/` — 6 actions (review_state, generate_scene, validate_arc, search_corpus, list_projects, revise_scene), state-map generator, 3 decision gates (scene_file_exists, frontmatter_valid, word_count_gt_500).
- The conductor core (`conductor.py`, ~700 lines Python) is domain-agnostic. Adding new domains requires zero changes to the conductor.

### Live test results (qwen2.5-coder:32b via Ollama)
- Step 1: Model selected `generate_scene` → scene-dispatcher ran 94.5s → all 3 gates passed → scene written to vault (`01-scene-1.md`, 741 words)
- Step 2: Model chose `validate_arc` → arc-validator passed (0 issues, 2 warnings)
- Step 3: Model emitted `done` → conductor exited cleanly
- Result: 3 steps, completed

### Config fix
- `loom-config.json` repointed `generation_url` from Polly-Router (`localhost:4200`, which was routing to Gemini Flash and truncating) to Ollama direct (`localhost:11434/v1/chat/completions`) with model `qwen2.5-coder:32b`.

### Documentation
- Syntaxis SPEC bumped to 3.0.0-draft with full §9 (Conductor) section.
- Syntaxis STATE.md updated with conductor work and roadmap status.
- Conductor README.md at `conductor/README.md`.

## Dogfooding Session Review & Refinements (2026-09-14 17:00)

### What the dogfooding session revealed
The dogfooding session ("Loom Dogfooding — The Underlight") generated Scenes 1-4 via Polly-Router → Muse Glimmer 30B. Reviewing its history surfaced 5 issues:

1. **No model logging** — scene-dispatcher didn't record which model generated each scene. Identified in the dogfooding session but never fixed.
2. **Conductor project path resolution** — conductor test passed `--project Underlight` which resolved to `Stories/Underlight/` (world bible dir) instead of `Stories/Underlight/Quarry/` (actual story project). Scene landed in wrong directory with empty frontmatter.
3. **State-gen only found top-level dirs** — state-gen.sh scanned `Stories/*/` but missed nested projects like `Stories/Underlight/Quarry/`.
4. **frontmatter_valid gate too lenient** — gate passed scenes with empty POV/setting/arc_beat values because it only checked field existence, not content.
5. **Setting reference warnings** — arc-validator flagged settings in scene frontmatter that didn't match files in `settings/` directory.

### Fixes applied
1. **Scene-dispatcher model logging**: `generate_scene()` now returns `(text, gen_meta)` tuple with model name, token counts, and timing. `write_scene_file()` writes `generated_by`, `generation_tokens`, `generation_time_seconds` into frontmatter. Handles Polly-Router, Ollama OpenAI-compat, and raw Ollama response formats.
2. **Conductor manifest**: `list_projects` action now calls `loom_config.list_projects()` (returns `['quarry']` instead of `['Underlight']`). Added `revise_scene` action with `--revise`/`--feedback` flags in scene-dispatcher. All project param descriptions updated.
3. **State-gen nested discovery**: Two-level scan now finds projects with `outline/arc.md` or `project.json` markers at `Stories/*/*/`.
4. **frontmatter_valid gate**: Rewritten with `frontmatter_valid.py` helper. Now parses frontmatter into a dict and fails if `pov`, `setting`, or `arc_beat` are empty strings.
5. **Setting files**: `the-quarry-data-center.md` and `the-settlement.md` already existed in `settings/`. Setting reference warnings were from frontmatter values not matching file names — the setting files are present.

### Next steps for conductor
- Build Norns domain pack to prove extensibility with a second domain.
- Test multi-step goals (generate → validate → revise → re-validate) with the new `revise_scene` action.
- Run a full conductor test with the fixed manifest to verify scenes land in the correct `Quarry/` directory with complete frontmatter.

## Scoping Decisions Log

### 1. Library Access & Metadata
- **Decision**: Query Calibre's `metadata.db` (SQLite) directly for RAG reads — no Calibre app install needed on Mac Studio
- **Prior decision**: Calibre was previously ruled out because it doesn't work well with libraries on external/NAS devices
- **Metadata editing solution**: Run Calibre or Calibre-Web in Docker **on the UGREEN NAS itself** — `metadata.db` stays on NAS local filesystem (no network locking issue), book files stay on NAS share. Mac-side access via Calibre-Web UI in browser or `calibredb --with-library http://nas:8080/...` for CLI.
- **NAS Docker**: Confirmed available by Brett
- **Remaining choice**: Full Calibre container vs. Calibre-Web container (lighter). Pending Brett's preference.

### 2. Embedding Model
- **Decision**: Use existing local Ollama embeddings (`nomic-embed-text`) for the RAG index
- **Note**: Brett wants a separate, broader conversation about per-function model specialization. Workboard card created: `a13862d4-9153-4f95-8d84-d12f4a3c501b` (Local Model Specialization Audit)
- **Principle**: Local-first per Cloud Dependency Trap. No cloud embeddings for the ebook corpus.

### 3. Retrieval Modes
- **Decision**: Two modes, named **Incisive** and **Pensive**
  - **Incisive** (formerly "targeted"): Semantic search for specific themes, craft techniques, philosophical concepts, author styles. Directed, purposeful, returns relevant passages.
  - **Pensive** (formerly "serendipitous"): Continuous loop that makes interesting adjacent or lateral jumps across domains, surfacing connections between disparate areas of the corpus.
- **Phase 2 status**: `scripts/incisive.py` is complete and verified. It supports natural-language queries, semantic + hybrid (FTS5) search, top-K control, excerpt length tuning, JSON output, book restriction, and pure semantic mode.
- **Phase 4 status**: `scripts/pensive.py` is complete and verified. It supports seed strategies (`random`, `previous`, `recent`, `<chunk_id>`), thematic signature extraction via local LLM, lateral jumps with diversity constraints (different book, different author/title nudges, penalizes same work via title+author), LLM-generated bridge notes with template fallback, incremental report writing, word-cap early stopping, and a cron wrapper `scripts/pensive-cron.sh`.

### 4. Integration
- **Decision**: Unified retrieval layer — search both vault (notes/knowledge) and ebook corpus through one interface
- **Caveat**: Must avoid bottlenecks that create problems for the RAG. Need to architect so ebook RAG doesn't degrade vault search performance or vice versa.
- **Open question**: Architecture — separate indexes with a federation layer? Or one combined index? Federation is safer for avoiding bottlenecks.
- **Phase 2 status**: Incisive queries `loom-rag.db` only. Federation with the knowledge skill vault index is deferred to a later phase (Phase 5).

### 5. Production Cadence
- **Decision**: Daily, weekly, and monthly cadence (all three)
  - **Daily**: ~500 words. Short-form — poem, microfiction, collage of concepts woven together.
  - **Weekly**: ~3,000–5,000 words.
  - **Monthly**: ~15,000–30,000 words.
- **Phase 2 status**: `scripts/loom-cron.sh` created for the daily index update at 04:00 EDT (before Pensive mode at 05:00). It runs `extract.py → chunk.py → embed.py` idempotently and logs to `index/cron-log.md`.
- **Phase 4 status**: `scripts/pensive-cron.sh` created for daily Pensive session at 03:00 EDT per SPEC. It runs `pensive.py --jumps 20 --seed previous --log` and logs to `index/cron-log.md`.

### 6. Output Location
- **Decision**: Dual-homed — workspace for drafts, vault for published
  - **Drafts**: `projects/the-loom/drafts/` (or subdirectory structure by form)
  - **Published**: Vault domain `03-Scrolls/` with a `Loom/` subdomain → `03-Scrolls/Loom/`

## What Exists
- Story-tracker + scene-dispatcher system: COMPLETE (2026-09-07)
  - `scripts/story-init.py` — scaffolds a new story project directory (characters/, settings/, outline/, scenes/, research/, craft/) with template files
  - `scripts/story-tracker.py` — reads project files and assembles current story state as context for a writing session
  - `scripts/scene-dispatcher.py` — assembles context from story-tracker + Loom Incisive search + creative-prose pack patterns → generates scenes via Muse Glimmer → writes structured scene files
  - `scripts/arc-validator.py` — checks scene continuity (numbering, POV, settings, arc coverage, word counts, status progression, outline sync)
  - Stories live in the Obsidian vault at `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/<Name>/` — editable by both human (Obsidian/LiveSync) and agent
  - Scripts live in the OpenClaw workspace at `~/.openclaw/workspace/projects/the-loom/scripts/` — tooling, not data
  - `loom-config.json` centralizes all path configuration; `loom_config.py` is a shared module imported by all story scripts
  - Vault mount handled gracefully — clear error messages if SMB share is disconnected
- First story project: `Quarry` in vault at `Projects/The Loom/Stories/Quarry/` — The Quarry at the End of Memory (Book 1 of The Underlight)
  - 17 content files, 75 KB total
  - 5 characters (Sestet, Cael, Vera, Marcus Venn, The Tribe)
  - 3 settings (data center quarry, post-collapse world, settlement)
  - 12-scene outline skeleton (3-act structure)
  - 15 tracked open questions in research/
  - 7-book series structure documented
  - Verified with story-tracker.py and arc-validator.py
- Craft-lesson gleaner expansion loop: COMPLETE (2026-09-08, dedup fixed 2026-09-09)
  - `glean.py` repointed from dead Muse Glimmer endpoint (4211) to Polly-Router (4200)
  - `craft-lessons-vault-sync.py` syncs pending candidates + active lessons to vault as Obsidian-editable files
  - `craft-lessons-promote.py` reads vault review file, promotes approved lessons to active `craft-lessons.md`
  - `gleaner-cron.sh` runs: glean.py → vault-sync → promote → re-sync
  - Cron updated: `df1ed93c` at 05:00 EDT, 900s timeout, running gleaner-cron.sh
  - Vault files: `Craft Lessons - Pending Review.md` (22 unique candidates), `Craft Lessons - Active.md` (2 active)
  - Brett approves by editing `Status: pending` → `Status: approved` in Obsidian
  - Approved lessons flow into scene-dispatcher generation context via `load_craft_lessons()`
  - **Dedup fix (2026-09-09)**: Chunk-level dedup via `pending/mined-history.json` tracks (query, chunk_id) pairs across runs. Expanded query roster from 20 → 57 techniques. Incisive offset rotation explores deeper results each run. Cleaned 52 → 22 unique pending entries (removed 30 duplicates).
- Endpoint fixes (2026-09-07): pensive.py, glean.py, daily.py repointed to working endpoints (Ollama 11434 + Muse Glimmer 4211)
- Project directory: `projects/the-loom/`
- Principle files: `principles/cloud-dependency-trap.md`, `principles/creative-mission.md`
- Ebook library scan: COMPLETE
- Embedding index: COMPLETE — `index/loom-rag.db` with 69,343 chunks across 314 books, 560 MB
- Incisive retrieval CLI: COMPLETE — `scripts/incisive.py`
- Pensive lateral discovery CLI: COMPLETE — `scripts/pensive.py`
- Daily index update cron wrapper: COMPLETE — `scripts/loom-cron.sh`
- Daily Pensive cron wrapper: COMPLETE — `scripts/pensive-cron.sh`
- Verification log: `index/incisive-verification_2026-07-16.md`
- Pensive sample report: `pensive/2026-07-16.md` (5-jump test run)

## What Does Not Exist Yet
- `riff.py` story generation pipeline (next)
- Daily riff cron automation
- Scene drafts for the Quarry project (12 scenes outlined, 0 written)
- Federation layer with the knowledge skill vault index
- Vault subdirectory structure under `03-Scrolls/Loom/`
- Worldbuilding integration: COMPLETE (2026-09-11)
  - `scripts/worldbuild.py` — generates world bible content through polly-router (localhost:4200) using worldbuilding-framework.md + Knowledge Skill worldbuilding RAG collection + Loom Incisive corpus search
  - `templates/worldbuilding-framework.md` — framework skeleton copied to templates directory (canonical location for worldbuild.py)
  - `story-tracker.py` patched — `scan_project()` now discovers and loads world bible via `discover_world_bible_dir()` (checks project subdir, symlink, or sibling directory with `world-bible.md` index); `build_context()` includes "## World Bible" summary section with domain-grouped entries
  - `scene-dispatcher.py` patched — `load_world_bible_context()` matches scene POV/setting/arc_beat to world bible domains, selects top 5 entries, caps at ~3000 words; injected as "## WORLD BIBLE — story-specific context" section in generation prompt between story context and corpus passages
  - Backward-compatible: if no world bible exists, both scripts work exactly as before
  - Verified: worldbuild.py --dry-run assembles correct prompt with RAG + framework; story-tracker finds 49 world bible entries across 10 domains from Underlight; scene-dispatcher loads 3036 words of world bible context and generates scene referencing Underlight lore
  - Underlight World Bible: `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/` — 49 content files across 10 domains (characters, collapse, culture, geography, history, magic, myth, religion, societies, technology)
  - Cron registered: `f8b3058f-43f7-4a29-a8de-6e8dcc653c70` — "Loom Tarot Daily Draw", cron 0 7 * * * @ America/Indianapolis, session:cron-loom-tarot, agent main, delivery: not requested, timeout 600s
  - Open question: which local model is best for synthesis? (currently qwen2.5-coder:32b via Ollama direct; Polly-Router auto routing had issues with reasoning models consuming tokens without producing output; Brett can override via TAROT_GEN_MODEL env var)

### 7. Tarot Daily Draw — Creative Prompt Device
- **Decision**: Build a daily tarot draw mechanism that presents Brett with an LLM-synthesized reading as a creative prompt for his writing day.
- **Date decided**: 2026-09-11
- **Status**: BUILD COMPLETE. Cron registered. First test reading produced and archived.

#### What It Is
A daily cron-driven mechanism that:
1. Draws cards from a fully encoded tarot deck (78 cards: 22 major arcana + 56 minor arcana across 4 suits with court cards)
2. Assigns drawn cards to spread positions (spread type TBD — fixed daily spread to start, rotatable later)
3. Determines orientation (upright/inverted) for each card
4. LLM synthesizes a reading from the structured draw + spread position meaning + current story state
5. Delivers the reading to Brett as a daily creative prompt

The LLM is the reader. Brett receives the reading. He does not perform the interpretation himself.

#### Core Design Principles
- **Tarot is explicitly encoded** — not hidden or abstracted away. The system holds the full tarot structure: card meanings, suit elemental associations, numerological correspondences between minor and major arcana, court card personalities, inversion semantics, and spread positional meaning.
- **LLM synthesis via Polly-Router** — the interpretive reading is generated by a local model, not a cloud API. Honors the Cloud Dependency Trap principle.
- **The system reads the spread relationally** — not 78 independent one-liners. The synthesis layer understands that Tower + 4 of Wands + inverted Fool means something *specific* because of how those cards interact. Numerological resonance (4 ↔ Emperor), elemental domain (Wands = fire/creative), and inversion semantics all feed the reading.
- **Human is the recipient, not the reader** — Brett receives a formatted reading. He sits with it or doesn't. It's a prompt for his creative day, not a task.
- **Story-state informed** — the reading is synthesized against the current story project state (via story-tracker), so it's relevant to where the writing actually is. But the draw itself is not weighted by story state — the tarot draw is pure, and the synthesis bridges it to the story.
- **Corpus resonance** — the reading includes Incisive links to relevant corpus passages, connecting the tarot's thematic pressure to the ebook library.
- **No injection into generation pipeline** — the draw does NOT feed into scene-dispatcher or any generative script as a hidden directive. It is presented to Brett only. This prevents the authority conflict, drift, contamination, and pattern-lock problems identified during design discussion.

#### Tarot Encoding Structure (Per Card)
- Name, arcana (major/minor), number, suit
- Core meaning (upright) — richer than a keyword; the texture of the card
- Core meaning (inverted) — not opposite, but blocked/internalized/shadow
- Elemental association (Wands=fire, Cups=water, Swords=air, Pentacles=earth)
- Numerological correspondence to major arcana (for minor arcana cards)
- Court card personality mode (for court cards)
- Keywords and thematic domains
- Prose description capturing the card's quality, not just its label

#### Spread Structure (Per Spread Type)
- Position definitions (what each position represents)
- How position modulates card meaning
- Relational structure between positions (how cards influence each other)
- Initial spread: fixed daily (likely 3-card). Rotating spreads as future enhancement.

#### Synthesis Layer
- Input: structured draw (cards + positions + orientations) + tarot knowledge base + current story state (from story-tracker) + Incisive corpus query for thematic resonance
- Output: formatted reading with draw line, LLM-synthesized interpretation, story connection, corpus links, and a generative question
- Model: local LLM via Polly-Router (specific model TBD — needs a model capable of nuanced synthesis)

#### Delivery
- Daily cron, timing TBD (morning, before writing session)
- Format: markdown delivered to Brett's preferred surface (likely Telegram or webchat)
- Draw line shows actual cards (e.g., "XVI · 4 of Wands (upright) · 0 (inverted)") so Brett can track patterns over time
- Readings archived in `projects/the-loom/draws/YYYY-MM-DD.md` for pattern review

#### Failure Modes Acknowledged During Design
- **Authority problem**: mitigated by presenting to Brett, not injecting into generation
- **Drift problem**: mitigated by rich per-card encoding rather than compressed one-liners
- **Pattern-lock problem**: mitigated by full 78-card deck + inversion + spread variety (future)
- **Confirmation problem**: mitigated by archiving draws for pattern review over time
- **Contamination problem**: mitigated by keeping the mechanism outside the generation pipeline
- **Scale problem**: acknowledged — 78 cards is a compression of semantic space, but the relational structure (suits × numbers × positions × orientations) creates a much larger interpretive space than 78 independent meanings

#### Relationship to Sefirot Encoding Project
- The Sefirot Encoding project (`projects/sefirot-encoding/`, workboard card `f65c`) is superseded by this decision. The card-scanning approach was cumbersome and abandoned. The Sefirot Fabula deck (hero's journey mapped to cards) is less expressive than full tarot. That project's work — the structured YAML approach and the skill draft — is a useful pattern reference but will not be directly incorporated.

## Worldbuilding Suite — Phase 1 (COMPLETE 2026-09-11)
- **Epub extraction:** 8 A. Trevena worldbuilding books extracted (182,676 words, 295 chapters) to `index/extracted/worldbuilding/`
- **RAG collection:** `worldbuilding` collection live in Knowledge Skill — 304 chunks, 304 vectors, 1024-dim (bge-large-en), queryable via `http://127.0.0.1:4201/search` with `"collection": "worldbuilding"`
- **Scripts:** `scripts/extract_worldbuilding.py` (extraction), `scripts/build_worldbuilding_collection.py` (bridge to Knowledge Skill)
- **Framework skeleton:** `worldbuilding-framework.md` — 11 domains with prompts, domain coverage cross-reference
- **Underlight World Bible:** `/Volumes/polly-workspace/vault/Projects/The Loom/Stories/Underlight/` — 12 files, 10 domain templates with Underlight-specific prompts
- **Full report:** `.context/worldbuilding-suite-phase1.md`
- **No issues:** All extractions succeeded, collection verified queryable, no existing collections modified
- **Phase 2 status:** Worldbuilding integration built (worldbuild.py + story-tracker + scene-dispatcher patches). Full framework synthesis and world bible population via generation pipeline ready. Wonderbook integration pending availability.

## Next Actions
1. Area 6: Build `riff.py` — daily story generation pipeline
2. Area 7: Set up daily riff cron automation
3. Generate Scene 1 of the Quarry project to test the full pipeline
4. **Tarot Daily Draw: First cron run** — scheduled for tomorrow 07:00 EDT via automation `f8b3058f`
5. Continue tracking model selection dependency on workboard card `a13862d4`
6. Calibre-Web Docker setup on NAS (Brett's preference)
7. **Worldbuilding Suite Phase 2** — wonderbook integration when available; generated world bible content review and refinement

## Open Questions Remaining
- Full Calibre container vs. Calibre-Web container on NAS (Brett's preference)
- Vault subdirectory structure under `03-Scrolls/Loom/`
- Daily→weekly and weekly→monthly promotion/review process
- Craft lesson tracking system (how lessons are recorded and progressively applied)
- Pensive tuning: author diversity can be strengthened if Brett wants fewer consecutive jumps within a single author's corpus.
- Tarot Daily Draw: spreads RESOLVED — three nested spreads defined in `tarot/spreads.md`: The Daily Loom (3-card daily: Thread/Friction/Loom), The Crossing (5-card weekly: adds What Is Beneath + What Is Above), The Story Mirror (7-card monthly: Protagonist/Antagonist/Ground/Wound/Turn/Price/Echo). Spreads zoom out from scene-level to week-level to story-architecture-level.
- Tarot Daily Draw: model for synthesis — currently qwen2.5-coder:32b via Ollama direct (works reliably); Polly-Router `auto` had issues with reasoning models consuming tokens without output; Brett can override via TAROT_GEN_MODEL env var or config
- Tarot Daily Draw: delivery surface RESOLVED — OpenClaw app session (not Telegram); cron `f8b3058f` uses session:cron-loom-tarot with `not requested` delivery
- Tarot Daily Draw: cron timing RESOLVED — 07:00 EDT daily (cron 0 7 * * * @ America/Indianapolis); auto-selects daily/weekly/monthly spread by date
