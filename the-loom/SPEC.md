# The Loom — Technical Specification

> Version: 1.0-approved
> Date: 2026-07-15
> Status: Approved by Brett 2026-07-15 22:44 EDT
> Project: `/Users/brettgershon/.openclaw/workspace/projects/the-loom/`

---

## 1. Overview

**The Loom** is a long-term, local-first creative engine. Its purpose is to digest a targeted corpus of ebooks and daily interactions, then continuously reconfigure that material into new imaginative work — fiction, poetry, fables, songs, mixed-media concepts — that teaches lessons for better ways of living.

This specification implements the mission stated in `projects/the-loom/README.md` and the scoping decisions recorded in `projects/the-loom/.context/STATE.md`. It is bound by two governing principles:

- **Cloud Dependency Trap** (`principles/cloud-dependency-trap.md`): all data, indexing, embedding, retrieval, and generation runs locally. No ebook text, metadata, or draft work is sent to cloud APIs.
- **Creative Mission** (`principles/creative-mission.md`): the system is not a content factory. It is a self-honing creative practice that produces art and teaches Brett to weave stories himself.

### What we are building

1. An ebook RAG system over Brett's Calibre library on the NAS (~348 books, epub + PDF).
2. A unified retrieval layer with two modes:
   - **Incisive** — targeted semantic search for themes, craft techniques, and philosophical concepts.
   - **Pensive** — a controlled, looping, lateral-discovery mode that surfaces unexpected connections across the corpus.
3. A continuous production pipeline that generates daily (~500 words), weekly (~3,000–5,000 words), and monthly (~15,000–30,000 words) creative drafts.
4. A craft-lesson tracking system that progressively improves output quality.
5. A local-first output workflow: drafts live in the workspace; approved works are published to the vault at `03-Scrolls/Loom/`.

### Why this architecture

The ebook corpus is large enough (~2.7 GB) and personal enough that cloud embedding/indexing would expose strategic information about Brett's library, interests, and creative process. Keeping extraction, embedding, and indexing on the Mac Studio honors the Cloud Dependency Trap principle while also giving better I/O performance than the NAS for random vector lookups. The NAS remains the source of truth for book files and Calibre metadata; the Mac Studio becomes the compute and index layer.

---

## 2. Architecture Diagram (Text-Based)

```
┌────────────────────────────────────────────────────────────────────────────────┐
│ NAS / UGREEN (Source of Truth)                                                 │
│  ┌─────────────────────────────────────┐    ┌─────────────────────────────┐  │
│  │ Calibre Library                     │    │ Add to Calibre (inbox)      │  │
│  │ /volume1/documents/icloud-drive/    │    │ 13 books, ~196 MB           │  │
│  │  Drive/Calibre Library/Main Library/│    │ epub + pdf                  │  │
│  │  335 books, ~2.5 GB                 │    │                             │  │
│  │  241 epub + 91 pdf                  │    │                             │  │
│  │  metadata.db                        │    │                             │  │
│  └─────────────────────────────────────┘    └─────────────────────────────┘  │
│           │                                            │                      │
│           │  (1) metadata.db read-only               │  (3) ingestion       │
│           │     SQLite over SSH/SMB                  │     watch / manual     │
│           ▼                                            ▼                      │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │ Calibre-Web Docker (optional metadata editing UI)                      │  │
│  │  linuxserver/calibre-web on NAS                                        │  │
│  │  http://192.168.1.199:8083                                            │  │
│  │  reads/writes metadata.db on NAS local filesystem                      │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ SSH / SMB
                                    │ book files + metadata.db
                                    ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│ Mac Studio (Compute + Index Layer)                                             │
│                                                                                │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ Text Extraction Pipeline                                               │   │
│  │  • epub: unzip → parse XHTML/HTML → chapter-level text                 │   │
│  │  • pdf:  pdftotext (default) or markitdown (complex PDFs)               │   │
│  │  • output: cleaned plain text + metadata per chunk                     │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                          │
│                                    │ chunked text + metadata                  │
│                                    ▼                                          │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ Embedding Index (SQLite)                                               │   │
│  │  model: nomic-embed-text via local Ollama                               │   │
│  │  store: loom-rag.db                                                   │   │
│  │  path: projects/the-loom/index/loom-rag.db                              │   │
│  │  schema: book_id, title, author, chapter, chunk_id, text, embedding    │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                          │
│                                    ▼                                          │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ Unified Retrieval Layer                                                │   │
│  │                                                                        │   │
│  │  ┌───────────────┐         ┌─────────────────┐         ┌────────────┐  │   │
│  │  │ Incisive Mode │         │ Pensive Mode    │         │ Federation │  │   │
│  │  │ one-shot      │◄───────►│ continuous loop │◄───────►│  merger    │  │   │
│  │  │ semantic      │         │ lateral jumps   │         │            │  │   │
│  │  │ search        │         │ daily report    │         │            │  │   │
│  │  └───────────────┘         └─────────────────┘         └─────┬──────┘  │   │
│  │                                                              │         │   │
│  │        ┌───────────────────────────────────────────────────────┘         │   │
│  │        │                                                                 │   │
│  │        ▼                                                                 │   │
│  │  ┌─────────────────────────────────────────────────────────────────┐   │   │
│  │  │ Knowledge Skill Vault Index (existing Polly index)              │   │   │
│  │  │  queried in parallel; results merged by federation layer          │   │   │
│  │  └─────────────────────────────────────────────────────────────────┘   │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                          │
│                                    │ context (passages + notes)               │
│                                    ▼                                          │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ Generation Pipeline (Ollama local models)                              │   │
│  │  daily (~500 words) → weekly (3K–5K) → monthly (15K–30K)               │   │
│  │  applies craft-lessons.md progressively                                │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                          │
│                                    ▼                                          │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ Output Workflow                                                        │   │
│  │  drafts/       →  daily/, weekly/, monthly/                            │   │
│  │  approved      →  vault 03-Scrolls/Loom/                             │   │
│  │  optional      →  Telegram delivery for daily works                  │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────────────┘
```

### Key integration points

- **Calibre-Web** lives on the NAS and is used only for metadata editing. It is not part of the RAG compute path.
- **Knowledge skill** is queried in parallel by the federation layer; its existing index is not modified or merged into the ebook index. This avoids degrading either system's performance or relevance tuning.
- **Ollama** on the Mac Studio serves both embeddings (`nomic-embed-text`) and creative generation (model TBD via workboard card `a13862d4`).
- **OpenClaw cron** orchestrates the production cadence.

---

## 3. Ebook Library RAG

### 3.1 Corpus

The corpus consists of Brett's personal Calibre library on the NAS.

| Location | Count | Formats | Notes |
|----------|-------|---------|-------|
| `/volume1/documents/icloud-drive/Drive/Calibre Library/Main Library/` | 335 books | 241 epub, 91 pdf | `metadata.db` present; ~2.5 GB |
| `/volume1/documents/icloud-drive/Drive/Add to Calibre/` | 13 books | epub + pdf | Inbox for future ingestion; ~196 MB |
| **Total active collection** | **~348 books** | **epub + pdf** | **~2.7 GB** |

The RAG system treats the main library as the primary corpus. The inbox is a staging area: new books are moved into the main library (via Calibre-Web or manual file move + metadata import) before extraction and indexing.

### 3.2 Text Extraction

All extraction runs on the Mac Studio for speed and to avoid loading CPU work onto the NAS.

#### EPUB

1. Unzip the `.epub` file to a temporary directory.
2. Walk the OEBPS/EPUB content, identify XHTML/HTML chapter files via the OPF spine.
3. Parse each file with a tolerant HTML parser (BeautifulSoup or equivalent), stripping scripts, styles, and boilerplate.
4. Extract body text, preserving heading hierarchy for chapter/section detection.
5. Concatenate chapters in reading order.
6. Clean: collapse whitespace, remove page-break markers, normalize unicode, optionally remove recurring publisher/series headers/footers.
7. Output: one plain-text document per book, plus a chapter offset map for metadata attribution.

#### PDF

1. **Default path**: run `pdftotext` on the Mac node (`pdftotext` is installed and available). Use `-layout` or `-nopgbrk` as needed; output plain text.
2. **Fallback path**: if `pdftotext` yields garbled or empty output (common for image-only scans in NAS PDFs), use `markitdown` (`python3 -m markitdown <file>`) to produce Markdown. Many NAS PDFs are scanned/image-only; `markitdown` may or may not help depending on OCR availability. If both fail, flag the book in `projects/the-loom/index/unextractable.md` for manual handling.
3. Heuristic page/chapter detection: if the PDF has a text TOC or numbered headings, parse it. Otherwise store page ranges and approximate chapter boundaries.

#### Storage of extracted text

Extracted text is stored locally on the Mac Studio, not on the NAS:

- Path: `projects/the-loom/index/extracted/`
- Format: one subdirectory per book, containing:
  - `full.txt` — cleaned full text
  - `chunks.jsonl` — chunk records with metadata
  - `meta.json` — book id, title, author, path to source file, extraction timestamp, extraction method, warnings

This keeps the RAG compute layer close to its data, per the Cloud Dependency Trap principle.

### 3.3 Embedding Index

The embedding index is a local SQLite database.

| Attribute | Value |
|-----------|-------|
| Model | `nomic-embed-text` via local Ollama |
| Index file | `projects/the-loom/index/loom-rag.db` |
| Backend | SQLite (no separate server process) |
| Embedding dimensions | 768 (nomic-embed-text default) |
| Vector storage | BLOB of float32 array |

#### Chunk strategy

- Target chunk size: ~500–1,000 tokens.
- Boundary priority: section/chapter boundaries > paragraph boundaries > sentence boundaries > fixed token window.
- Overlap: ~100–200 tokens between chunks to preserve context across boundaries.
- Metadata attached to each chunk:
  - `book_id` — Calibre book id from metadata.db
  - `title` — book title
  - `author` — book author(s)
  - `chapter` — chapter/section label if known
  - `chunk_id` — stable identifier
  - `chunk_index` — position in book
  - `source_path` — path to original ebook
  - `extraction_date`
  - `domain_tags` — optional genre/domain tags from Calibre (if available)

#### SQLite schema (initial)

```sql
CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    title TEXT,
    author TEXT,
    format TEXT,
    source_path TEXT,
    calibre_path TEXT,
    extracted_path TEXT,
    extraction_method TEXT,
    extraction_date TEXT,
    warnings TEXT
);

CREATE TABLE chunks (
    chunk_id TEXT PRIMARY KEY,
    book_id INTEGER REFERENCES books(book_id),
    title TEXT,
    author TEXT,
    chapter TEXT,
    chunk_index INTEGER,
    start_offset INTEGER,
    end_offset INTEGER,
    text TEXT,
    embedding BLOB,
    embedding_model TEXT,
    extraction_date TEXT
);

CREATE VIRTUAL TABLE chunks_fts USING fts5(
    text,
    title,
    author,
    chapter,
    content='chunks',
    content_rowid='rowid'
);
```

Semantic search uses cosine similarity over the embedding BLOBs. Hybrid search (semantic + keyword) can combine embedding similarity with FTS5 match scores.

#### Index build process

1. Enumerate books from `metadata.db` and the inbox directory.
2. For each book, extract text (section 3.2).
3. Chunk text (section 3.3).
4. For each chunk, call Ollama `nomic-embed-text` via the local HTTP API. Batch chunks to reduce round-trips.
5. Insert into `loom-rag.db`.
6. Record warnings and skipped books.

The initial build will take time (348 books × many chunks). It is a one-time cost; incremental updates re-extract only new or changed books.

### 3.4 Metadata Access

Calibre's `metadata.db` on the NAS is the canonical metadata store.

#### Read path

- The RAG scripts query `metadata.db` directly via SQLite read-only connections over the mounted NAS path or SSH.
- SQLite read-only concurrency is safe; no locking conflicts arise because the Mac scripts never write to `metadata.db`.
- Query fields of interest: `title`, `author_sort`, `tags`, `comments`, `rating`, `series`, `series_index`, `pubdate`, `publisher`, `identifiers`, `path`, `cover`.

#### Write path (metadata editing)

- Recommended: run **Calibre-Web** in Docker on the UGREEN NAS.
  - Image: `linuxserver/calibre-web` (lightweight, browser-based).
  - Port: `8083` (suggest `http://192.168.1.199:8083`).
  - Volume map: NAS `metadata.db` and book directory into the container at the same local filesystem path so Calibre-Web sees them as local files.
- Calibre-Web allows editing tags, ratings, comments, covers, and basic metadata via browser. It reads/writes the same `metadata.db` that the RAG queries.
- Mac-side CLI access is possible later via:
  ```bash
  calibredb --with-library "http://192.168.1.199:8083#" list
  ```
  This is optional; leave it for Phase 3+ if scripted metadata operations become necessary.

#### Alternative: full Calibre container

- If Brett needs conversion, bulk edit, plugins, or full Calibre Desktop features, use `linuxserver/calibre` instead of Calibre-Web.
- Trade-off: heavier resource usage on the NAS, more complex setup, but full feature set.
- **Open question for Brett**: Calibre-Web (lighter) or full Calibre (heavier, more features)? Default recommendation is Calibre-Web.

---

## 4. Unified Retrieval Layer

### 4.1 Federation Architecture

There are two independent retrieval backends:

1. **Knowledge skill vault index** — existing Polly index over Brett's notes, journals, wiki, and daily memory.
2. **Loom ebook RAG index** — the new `loom-rag.db` described in section 3.

They remain separate. A thin **federation layer** queries both in parallel, merges results, and returns a single ranked list with source attribution.

#### Why federation instead of one combined index

- The content types differ: personal notes vs. published books. Relevance tuning, chunk size, and metadata needs are different.
- The knowledge skill index already exists and is tuned for vault search. Modifying it risks degrading a working system.
- The ebook index may grow large (~hundreds of thousands of chunks). Keeping it separate prevents vault queries from being slowed by corpus scale.
- Each index can be rebuilt, scaled, or moved independently.

#### Federation query flow

1. User/agent submits natural language query.
2. Federation layer embeds the query once (using `nomic-embed-text`).
3. In parallel:
   - Query `loom-rag.db` for top-K semantic matches.
   - Query knowledge skill vault index for top-K matches.
4. Merge results using a normalized score (e.g., min-max scaling within each result set, then weighted combination).
5. Return a unified list where each result is tagged with source (`loom` or `vault`), relevance score, title/author or note title, and a short excerpt.

Default weights can start at `loom: 0.6, vault: 0.4` and be tuned based on Brett's feedback.

### 4.2 Incisive Mode

**Purpose**: targeted, purposeful retrieval — the answer to "find me passages about X."

#### Input

Natural language query, e.g.:
- "first-person narration techniques in literary fiction"
- "Orthodox Christian approaches to humility in storytelling"
- "how DIY punk zines build community through form"

#### Process

1. Embed the query with `nomic-embed-text`.
2. Run semantic search against `loom-rag.db` (top-K chunks).
3. Run the same query through the knowledge skill vault index.
4. Federate and rank results.
5. For each result, return:
   - excerpt text
   - source book title + author + chapter, or vault note path
   - relevance score
   - optional: adjacent chunks for context

#### Output

A ranked list of attributed passages. The generation pipeline uses these as grounded context.

### 4.3 Pensive Mode

**Purpose**: lateral, serendipitous discovery — the answer to "show me unexpected connections."

Pensive mode runs as a **controlled continuous loop**, not a one-shot query. It surfaces passages and then makes deliberate lateral jumps across domains.

#### Algorithm

1. **Seed**. Start from a seed passage. The seed can be:
   - randomly selected from the corpus,
   - selected from a domain or book Brett has recently engaged with,
   - seeded from the latest daily memory or philosophical snippet,
   - seeded from the previous Pensive session's final passage (creating continuity).
2. **Surface**. Extract the passage text, book/author/chapter context, and thematic signature.
3. **Identify signature**. Extract themes, topics, style markers, emotional tone, and conceptual keywords. This can be done via:
   - keyword/TF-IDF summary,
   - lightweight local LLM call (e.g., "list 3–5 themes in this passage"),
   - embedding-space nearest neighbors to a curated theme vocabulary.
4. **Lateral jump**. Find a passage in a **different book** (ideally a different domain/genre) whose embedding has resonance with the seed but is not in the same domain. Apply a diversity constraint:
   - must come from a different book,
   - prefer a different author,
   - prefer a different genre/tag if tags exist,
   - penalize recently visited books within the same session.
5. **Surface the new passage**.
6. **Note the connection**. Articulate the bridge between seed and new passage: thematic resonance, structural kinship, conceptual link, image echo, etc. This can be a short LLM-generated note or a template-based similarity explanation.
7. **Repeat** from step 2, using the new passage as the seed.

#### Termination and scheduling

- Pensive runs as a **daily cron job** (suggested time: 03:00 EDT).
- Each session runs for a **fixed iteration count** (default: 20 jumps).
- Output: a **Pensive surfacing report** saved to `projects/the-loom/pensive/YYYY-MM-DD.md`.
- Brett reviews the report in the morning and can flag connections for creative use.

#### Guardrails

- Iteration cap per session (default 20, configurable).
- Domain/book diversity tracking — do not revisit the same book within a session.
- Output length cap per report (e.g., 4,000–6,000 words total).
- If a jump cannot find a sufficiently diverse neighbor, fall back to a different diversity strategy (e.g., select from a random book) and log the fallback.

#### Open question for Brett

The cron-driven, fixed-iteration termination model is a default. Brett may prefer manual kickoff, longer sessions, session continuity across days, or a time-budget model. This spec flags the choice; implementation starts with cron + 20 jumps.

---

## 5. Production Pipeline

The production pipeline has three cadences: daily, weekly, monthly. Each step can invoke Incisive and Pensive retrieval, apply craft lessons, and save output to the workspace.

### 5.1 Daily Cadence (~500 words)

**Schedule**: daily cron, time TBD. Suggest early morning (07:00) so Brett can review with coffee, or late evening (22:00) so it synthesizes the day.

#### Process

1. **Collect recent inputs**:
   - Read yesterday's memory entries (`memory/YYYY-MM-DD.md` if the daily-memory ritual exists).
   - Read recent philosophical snippets, interactions, or flagged thoughts.
2. **Incisive query**: identify themes from the day's material and query the ebook RAG for resonant craft/philosophy passages.
3. **Pensive read**: load the latest Pensive surfacing report for lateral inspiration.
4. **Generate**: produce a short work (~500 words). Possible forms:
   - poem
   - microfiction
   - fable fragment
   - concept collage
   - song lyric draft
   - short myth or allegory
5. **Apply craft lessons**: read `projects/the-loom/craft-lessons.md` and apply at least one recorded lesson explicitly.
6. **Save**: write draft to `projects/the-loom/drafts/daily/YYYY-MM-DD.md`.
7. **Auto-post to Telegram**: send full draft text to Telegram (chat ID `1774246574`) via OpenClaw cron delivery.

#### Output file format

Each daily draft includes frontmatter:

```yaml
---
date: 2026-07-15
cadence: daily
source_theme: "first-person narration / humility / DIY punk community"
loom_sources:
  - "Book Title / Author / Chapter"
craft_lessons_applied:
  - "lesson-id-001"
vault_sources:
  - "memory/2026-07-14.md"
pensive_session: "pensive/2026-07-15.md"
word_count: ~512
status: draft
---
```

#### Weekly review

Agent reviews the week's daily drafts and recommends the best 1–2 as seeds for the weekly output. Brett confirms or overrides. Brett can also make his own suggestions at any point.

### 5.2 Weekly Cadence (~3,000–5,000 words)

**Schedule**: weekly cron, suggest Sunday evening (e.g., 20:00 EDT) so the week closes with a substantial piece.

#### Process

1. **Collect**: read the past 7 daily drafts.
2. **Select**: choose the best daily seed(s). Selection can be:
   - manual by Brett,
   - agent-recommended with Brett approval (default: agent proposes, Brett confirms).
3. **Incisive craft queries**: search the corpus for techniques relevant to expanding the selected material (e.g., scene structure, dialogue, poetic devices, narrative distance).
4. **Generate**: produce a longer work (3,000–5,000 words) building on the selected daily work.
5. **Apply craft lessons**.
6. **Save**: write draft to `projects/the-loom/drafts/weekly/YYYY-WXX.md`.
7. **Present**: present to Brett for review.

#### Output file format

Similar frontmatter to daily, plus `seed_drafts` listing the source daily drafts.

#### Monthly review

Brett selects the best weekly draft as seed for the monthly output.

### 5.3 Monthly Cadence (~15,000–30,000 words)

**Schedule**: monthly cron, suggest last day of the month or first day of the next month (e.g., 01:00 on the 1st).

#### Process

1. **Collect**: read the month's weekly drafts.
2. **Select**: choose the best weekly seed(s).
3. **Incisive structural queries**: search the corpus for long-form techniques — chapter arcs, multi-threaded narratives, long poem sequences, serial fable structures.
4. **Generate**: produce a longer work (15,000–30,000 words): full chapter(s), long poem sequence, linked fable cycle, etc.
5. **Apply craft lessons**.
6. **Save**: write draft to `projects/the-loom/drafts/monthly/YYYY-MM.md`.
7. **Present**: present to Brett for review.
8. **Publish**: on Brett's approval, copy to vault `03-Scrolls/Loom/`.

#### Output file format

Frontmatter includes `seed_weeklies`, source themes, and `published: false` until promoted.

### 5.4 Promotion workflow

```
drafts/daily/*.md  ──select──► drafts/weekly/*.md  ──select──► drafts/monthly/*.md
                                                                    │
                                                                    │ approve
                                                                    ▼
                                                          vault/03-Scrolls/Loom/*.md
```

Promotion is manual or agent-assisted with explicit Brett approval. No automated publishing to the vault without confirmation.

---

## 6. Craft Lesson Tracking

As the system reads the ebook corpus — via Incisive queries and Pensive surfacing — it extracts and records craft lessons.

### Storage

- File: `projects/the-loom/craft-lessons.md`
- Grows over time.

### Entry format

```markdown
## 2026-07-15 — Show, don't tell through gesture in first-person narration

- **Source**: *The Remains of the Day* / Kazuo Ishiguro / Part One
- **Passage**: "..."
- **Lesson**: In first-person narration, emotional restraint can be communicated through physical gesture and ritual action rather than direct statement.
- **Application**: Use this when a daily draft involves a narrator hiding their own feelings from themselves.
- **First applied**: 2026-07-16 (daily draft 2026-07-16.md)
- **Status**: active
```

### How lessons are generated

1. During Incisive or Pensive retrieval, identify passages that illustrate a clear technique.
2. Use a local LLM prompt to extract:
   - the craft technique,
   - the source passage,
   - why it works,
   - how to apply it.
3. Append to `craft-lessons.md` if not already present (deduplicate by technique + source).

### How lessons are applied

- Each generation step reads `craft-lessons.md`.
- At least one **active** lesson should be explicitly applied per generation.
- The lesson is cited in the draft frontmatter.
- Over time, lessons accumulate and generation quality should improve.

### Self-honing audit

- The monthly review includes a **craft progress audit**:
  - count active lessons,
  - list lessons applied in the month's outputs,
  - retire lessons that feel stale,
  - propose new lessons based on recent corpus exploration.

### Open question for Brett

Does Brett want to review and edit craft lessons, or let the system manage autonomously? This spec recommends a hybrid: the system drafts lessons, Brett can edit or veto them, and a monthly audit is presented for approval.

**Resolved**: Recommendations on a cron schedule with Brett in the loop for confirmation. System drafts craft lessons as it reads the corpus; a scheduled cron presents new lessons for Brett's review/approval before they enter the active `craft-lessons.md`.

---

## 7. Output Management

### Draft workspace

```
projects/the-loom/
├── drafts/
│   ├── daily/YYYY-MM-DD.md
│   ├── weekly/YYYY-WXX.md
│   └── monthly/YYYY-MM.md
```

### Published vault location

```
/volumes/polly-workspace/vault/03-Scrolls/Loom/
```

Suggested substructure:

```
03-Scrolls/Loom/
├── daily/
├── weekly/
├── monthly/
└── _index.md
```

Alternative: chronological folders with frontmatter tags:

```
03-Scrolls/Loom/
├── 2026/
│   ├── 07/
│   │   ├── 2026-07-15_daily.md
│   │   ├── 2026-07-16_daily.md
│   │   ├── 2026-W28_weekly.md
│   │   └── 2026-07_monthly.md
└── _index.md
```

### Resolved

**Decision**: Chronological with frontmatter tags. Structure: `03-Scrolls/Loom/YYYY/MM/YYYY-MM-DD_<cadence>.md`.

Frontmatter schema:
```yaml
---
cadence: daily | weekly | monthly
date: 2026-07-15
word_count: 487
source_seeds:
  - "memory/2026-07-14.md#L12"
  - "pensive/2026-07-15.md#L8"
craft_lessons_applied:
  - "show-dont-tell via sensory anchoring"
tags:
  - poem
  - orthodox-christianity
  - humility
status: draft | published
---
```

### Versioning

- Recommend initializing a git repository in `projects/the-loom/` for draft history.
- Published vault files can also be tracked if the vault is already git-managed.
- This allows diffing draft evolution and recovering discarded material.

---

## 8. Technical Stack Summary

| Layer | Technology | Location | Notes |
|-------|-----------|----------|-------|
| Ebook files | Calibre Library | NAS (UGREEN) | ~348 books, epub + pdf |
| Metadata store | Calibre `metadata.db` | NAS | Read-only from Mac; edited via Calibre-Web Docker |
| Metadata UI | `linuxserver/calibre-web` | NAS Docker | Port 8083 (default) |
| Text extraction | Python + BeautifulSoup, `pdftotext`, `markitdown` | Mac Studio | Epub unzip/parse; PDF fallback chain |
| Embeddings | `nomic-embed-text` via Ollama HTTP API | Mac Studio | Local, no cloud |
| RAG index | SQLite (`loom-rag.db`) | Mac Studio | Includes FTS5 for hybrid search |
| Retrieval | Custom Python federation script | Mac Studio | Queries `loom-rag.db` + knowledge skill vault index |
| Generation | Local Ollama models | Mac Studio | Specific model TBD by card `a13862d4` |
| Scheduling | OpenClaw cron | Mac Studio / OpenClaw | Daily, weekly, monthly jobs |
| Output delivery | Workspace files + Telegram | Mac Studio / Telegram | Telegram auto-post for daily works |
| Publishing | Vault copy via filesystem/SMB | Mac Studio → NAS vault | Manual or agent-assisted with approval |

### Local-first compliance

- No ebook text, metadata, embeddings, or drafts leave the local network.
- No cloud LLM APIs are used for any part of the pipeline.
- Telegram delivery sends only the final daily draft text, not the underlying corpus or retrieval context.

---

## 9. Implementation Phases

| Phase | Name | Deliverable | Approximate Effort |
|-------|------|-------------|--------------------|
| 1 | Ebook text extraction + embedding index build | Working `loom-rag.db` with all extractable books | High (one-time build cost) |
| 2 | Incisive mode retrieval | Query → ranked, attributed passages | Medium |
| 3 | Calibre-Web Docker setup | Metadata editing UI on NAS | Low–Medium |
| 4 | Pensive mode | Daily surfacing reports with lateral jumps | Medium–High |
| 5 | Daily production cron | First automated daily drafts | Medium |
| 6 | Weekly + monthly production crons | Longer-form automated drafts | Medium |
| 7 | Craft lesson tracking + self-honing loop | `craft-lessons.md` and applied lessons | Medium |
| 8 | Unified retrieval federation with knowledge skill | One query, merged vault + loom results | Medium |
| 9 | Review and iterate | Brett feedback loop, tuning, refinements | Ongoing |

### Recommended phase sequencing

Phases 1 and 2 are prerequisites for everything else. Phase 3 can happen in parallel with Phase 2. Phase 8 (federation) can be introduced after Phase 2 once the knowledge skill query interface is understood.

---

## 10. Open Questions (Resolved 2026-07-15)

All questions resolved by Brett on 2026-07-15. Decisions recorded below.

1. **Calibre-Web vs. full Calibre container on NAS**
   - **Resolved**: Calibre-Web (`linuxserver/calibre-web`). Lighter, easier to set up, browser-based metadata editing is sufficient.

2. **Pensive mode termination**
   - **Resolved**: Default accepted — daily cron at 03:00, 20 jumps, produces a report saved to `projects/the-loom/pensive/YYYY-MM-DD.md`.

3. **Vault subdirectory structure under `03-Scrolls/Loom/`**
   - **Resolved**: Chronological with frontmatter tags. Structure: `03-Scrolls/Loom/YYYY/MM/YYYY-MM-DD_<cadence>.md` where `<cadence>` is `daily`, `weekly`, or `monthly`. Frontmatter includes `cadence`, `date`, `word_count`, `source_seeds`, `craft_lessons_applied`, and `tags`.

4. **Daily output delivery**
   - **Resolved**: Auto-post to Telegram. Full daily draft text sent to Brett's Telegram (chat ID `1774246574`) via OpenClaw cron delivery.

5. **Promotion process (daily→weekly, weekly→monthly seeds)**
   - **Resolved**: Agent recommendation with human-in-loop confirmation. Agent selects best daily works and recommends them as weekly seeds; Brett confirms or overrides. Same for weekly→monthly. Brett can also make his own suggestions at any point.

6. **Craft lesson tracking**
   - **Resolved**: Recommendations on a cron schedule with Brett in the loop for confirmation. System drafts craft lessons as it reads the corpus; a scheduled cron presents new lessons for Brett's review/approval before they enter the active `craft-lessons.md`.

7. **Model selection for creative generation**
   - **Resolved**: Pending completion of workboard card `a13862d4-9153-4f95-8d84-d12f4a3c501b` (Local Model Specialization Audit). Track this as a dependency. Until that card is complete, use the current default model for generation.

---

## 11. Risks and Trade-offs

| Risk | Mitigation |
|------|------------|
| NAS PDFs are image-only scans → poor/no extraction | Use `markitdown` fallback; log unextractable books; flag for manual OCR |
| Initial embedding build is slow and CPU-heavy | Batch chunks; run during off-hours; incremental updates thereafter |
| `nomic-embed-text` may miss subtle literary nuance | Accept as local-first trade-off; later evaluate larger local embedding models |
| Pensive mode may produce shallow or repetitive jumps | Implement diversity constraints, book-visit tracking, and LLM-generated bridge quality check |
| Generation models may hallucinate sources | Always cite source passages in frontmatter; retrieval is grounded; generation prompt requires attribution |
| Craft lessons may accumulate noise | Monthly audit with Brett; deduplication by technique + source |
| Telegram delivery may feel noisy | Default to summary; Brett controls enable/disable |
| Calibre-Web may not support all desired metadata fields | Fallback to `calibredb` CLI or switch to full Calibre container |

---

## 12. Definition of Done for This Spec

This spec is **approved** by Brett as of 2026-07-15 22:44 EDT. All open questions in section 10 are resolved. Implementation may begin with Phase 1.
