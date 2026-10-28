# System Analysis Part 1 — RAG Systems & Indexes

Generated: 2026-09-03  
Scope: Inventory the **real** RAG/indexing systems in the Polly ecology and distinguish actual integration points from aspirational ones.  
Method: Read skill manifests, source code, project specs, daily memory, and cron scripts; note missing/unreachable sources explicitly.

---

## 1. System inventory table

| System | Status | Index type | Size | API endpoint | Notes |
|--------|--------|------------|------|--------------|-------|
| **Knowledge Skill** (`~/.openclaw/skills/knowledge/`) | Active, rebuilt 2026-09-02 | FAISS HNSWFlat + SQLite per collection (`vault.db` / `vault.faiss`) | 67 notes, 751 chunks, 751 vectors | `http://127.0.0.1:4201` | Built from `~/.openclaw/workspace/vault/`. Model `BAAI/bge-large-en`, 1024-dim, inner-product metric, M=32, efConstruction=200. `collections.json` only defines `vault`; a `wiki` collection is mentioned in code but empty. SKILL.md manifest is stale (claims 436 notes / 2,868 chunks as of 2026-05-21). |
| **The Loom** (`~/.openclaw/workspace/projects/the-loom/`) | Active, Phase 4 complete | SQLite + BLOB embeddings (`index/loom-rag.db`) | 314 books indexed, 69,343 chunks, 560 MB (Calibre scan saw 347 entries on 2026-07-17) | None HTTP; CLI only (`scripts/incisive.py`, `scripts/pensive.py`) | Creative ebook RAG. Model `nomic-embed-text` (768-dim) via `llama-server` at `http://localhost:4212/v1/embeddings`. Generation uses `qwen2.5-coder:32b` at `http://localhost:4210/v1/chat/completions`. No OpenClaw skill wrapper. |
| **OpenClaw memory search** | Active | Unknown backend (managed by `openclaw memory index`) | 7 main + 169 team-lead files (per 2026-09-01 memory restore) | Not user-exposed | Searches session memory / MEMORY.md. Restored 2026-09-01 with `--force`. |
| **Bloom / Pocket capture pipeline** | **Disabled** | None — it writes markdown into vault and triggers Knowledge Skill reindex | 12 bloomed conversations, 4 unprocessed (as of 2026-09-01) | Calls Knowledge Skill `POST /search` internally | LaunchAgent `com.brett.bloom-captured` unloaded 2026-09-01. OpenClaw automation `361581da` also disabled. |
| **Syntaxis / Lexicon** | Active as pack framework; RAG-like tooling is backlog | Deterministic JSON/markdown packs + planned codemaps/scaffolds | 2 concrete packs (`spatial-composition`, `norns-lua`) | None | Not a vector index. Confidence scoring/codemaps are backlog (cards `d24fac78`, `0308a812`). `prompt-architecture-design.md` not found at referenced path. |
| **Polly Router / Poly-router** | Retired as live service; routing intent absorbed into orchestrator | QMD keyword probe (replaced by Knowledge Skill) | N/A | `http://127.0.0.1:4000` historically; no longer referenced as active | Standalone service saw one request. Now conceptual "frontier gate" probing vault/skill/local-model coverage. |
| **QMD** | Retired | Regex/keyword Markdown search | N/A | N/A | Replaced by Knowledge Skill around 2026-07-04. |

---

## 2. Real integration map

### What actually talks to what

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Human layer                                                                 │
│  /Volumes/polly-workspace/vault/  ← Brett’s Obsidian vault (canonical)    │
│       │  (manual migration only — NOT indexed by Knowledge Skill today)      │
│       │                                                                      │
│       ▼                                                                      │
│  ~/.openclaw/workspace/vault/  ← agent workspace vault (indexed)            │
└───────┬─────────────────────────────────────────────────────────────────────┘
        │
        │  crawl (vault_crawler.py)
        │  exclusions: .trash, .obsidian, #recycle, _prefix, 50-MartialArts/
        ▼
┌────────────────────────────────────────────────────────┐
│ Knowledge Skill indexer (knowledge_indexer.py)         │
│  • FAISS HNSWFlat (1024-dim, inner product, M=32, efConstruction=200)  │
│  • SQLite graph store (notes, chunks, wikilinks, hook_fields)            │
│  • model: BAAI/bge-large-en; loaded once and shared across collections   │
│  • collections.json defines "vault" → workspace/vault                    │
│  • rebuild triggered manually or by Bloom cron; full build deletes old   │
│    DB/FAISS artifacts before writing new ones                            │
└───────┬────────────────────────────────────────────────┘
        │  HTTP
        ▼
┌────────────────────────────────────────────────────────┐
│ api_server.py on 127.0.0.1:4201                         │
│  POST /search  (used by Bloom script and OpenClaw skill) │
│  GET  /health                                            │
│  POST /graph  (returns 501 — not implemented)            │
└───────┬────────────────────────────────────────────────┘
        │  OpenClaw skill binding
        ▼
┌────────────────────────────────────────────────────────┐
│ OpenClaw agents (the-researcher, dev, main, etc.)       │
│  tool: knowledge_search                                   │
└─────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────┐
│ Loom (separate island)                                      │
│  NAS /volume1/.../Drive/Calibre → Mac Studio extract/embed    │
│  index/loom-rag.db (69K chunks, nomic-embed-text)           │
│  scripts/incisive.py + pensive.py (CLI only)                │
│  Ollama/llama-server: http://localhost:4212/v1/embeddings   │
└─────────────────────────────────────────────────────────────┘
   │
   └─► No bridge to Knowledge Skill, OpenClaw agents, or Syntaxis yet.
```

### Verified touchpoints

| From | To | How | Verified by |
|------|-----|-----|-------------|
| `bloom-captured.sh` | Knowledge Skill `POST /search` | `urllib.request` call to `http://127.0.0.1:4201/search` | `~/.openclaw/workspace/scripts/crons/bloom-captured.sh` |
| Knowledge Skill indexer | `~/.openclaw/workspace/vault/` | `collections.json` maps `vault` collection to that path | `~/.openclaw/skills/knowledge/collections.json` |
| OpenClaw agents | Knowledge Skill | `knowledge_search` tool exposed via `~/.agents/skills/knowledge/SKILL.md` | `~/.agents/skills/knowledge/SKILL.md` |
| The Loom | llama-server embeddings | `requests.post("http://localhost:4212/v1/embeddings", ...)` | `~/.openclaw/workspace/projects/the-loom/scripts/incisive.py` |

### Aspirational / not wired

| Claimed integration | Status | Evidence |
|-----------------------|--------|----------|
| Loom ↔ Knowledge Skill federation | **Not implemented** | Loom `STATE.md`: "Federation with the knowledge skill vault index is deferred to a later phase (Phase 5)." `SPEC.md` shows federation merger in diagram, but no code. |
| Loom daily/weekly/monthly generation pipeline | **Not implemented** | `STATE.md` lists Phase 6 as not done; no cron scheduled in OpenClaw yet. |
| Syntaxis confidence scoring → Polly Router | **Backlog** | `STATE.md` card `d24fac78` is backlog; no runtime code. |
| Syntaxis codemaps | **Backlog** | Card `0308a812` is backlog. |
| Knowledge Skill `/graph` endpoint | **Stub** | `api_server.py` returns `501` for `POST /graph`. Documented in `SKILL.md` as `knowledge_graph`, but not implemented. |
| Knowledge Skill `wiki` collection | **Defined, empty** | `knowledge_indexer.py` supports per-collection builds; `collections.json` only lists `vault`. `api_server.py` notes `wiki` collection exists for explicit bridge but is not built. |

---

## 3. The ebook library question

### Should Loom’s 69K-chunk ebook index be federated with the Knowledge Skill?

**Current state**

- Loom index: `index/loom-rag.db` — 314 books, 69,343 chunks, `nomic-embed-text` (768-dim), accessed only by `incisive.py` / `pensive.py` CLI.
- Knowledge Skill: `vault.db` / `vault.faiss` — 67 notes, 751 chunks, `BAAI/bge-large-en` (1024-dim), accessed by HTTP API + OpenClaw skill tool.

They are **physically and semantically separate**: different embedding models, different dimensions, different schemas, different query paths.

### Benefits of federation

1. **Unified agent retrieval.** A single `knowledge_search` could return both Brett’s own notes and relevant book passages, so answers draw on personal synthesis *and* source literature.
2. **Creative → research cross-pollination.** The researcher agent could cite ebook excerpts alongside vault notes; the loom could ground lateral jumps in Brett’s own knowledge graph.
3. **Reduced system sprawl.** One query interface and one skill surface instead of two CLIs and one skill.

### Risks

1. **Embedding mismatch.** `nomic-embed-text` (768-dim) and `BAAI/bge-large-en` (1024-dim) cannot share a FAISS index. Any merger needs separate indexes with a rerank/normalization layer, or re-embedding one corpus.
2. **Index size / query cost.** 69K chunks × 1024-dim float32 ≈ 270 MB of vectors. Search is still fast on HNSW, but loading both models increases memory and warm-up time.
3. **Context pollution.** Ebook passages are long and stylistically dense. Blending them with concise vault notes could drown agent context unless filtered by tier/domain.
4. **Data privacy / cloud trap.** Loom is bound by the Cloud Dependency Trap; current pipeline is local. Federation must not introduce cloud embedding paths.
5. **Schema mismatch.** Loom chunks lack the Knowledge Skill frontmatter schema (domain, maturity, wikilinks). A bridge must synthesize those fields or add a separate collection with its own query semantics.
6. **Operational fragility.** The Bloom incident (see §4) showed that automatic reindexing can overwrite a good index with junk. Adding a second large corpus increases blast radius.

### Verdict

Federation is **aspirational and desirable but not trivial**. The Loom `STATE.md` explicitly says it is Phase 5 and deferred. The safer near-term move is:

- Keep Loom as a dedicated creative corpus with its own CLI.
- Add a thin **federation query layer** (e.g., `loom_search` tool or a `knowledge_search` collection parameter) that queries both indexes and returns merged, reranked results.
- Do **not** dump Loom chunks into the `vault` collection until schema/embedding alignment is resolved and Brett approves the privacy/cost trade-off.

---

## 4. Bloom pipeline salvage assessment

### What it was

The Bloom pipeline was two mechanisms designed to turn captured Pocket.ai conversations into structured vault notes:

1. **OpenClaw automation `361581da`** — runs `pocket-bloom.sh` at 07:00 daily. Already disabled 9 days before 2026-09-01.
2. **LaunchAgent `com.brett.bloom-captured`** — runs `~/.openclaw/workspace/scripts/crons/bloom-captured.sh` at 02:00 daily.

The script:

- Scans `vault/20-Active/captured/` for notes with frontmatter `bloom: raw-ingest`.
- Classifies each note into one of `01-Sigils` … `05-Grids` using either an LLM or a heuristic keyword map.
- Deduplicates against existing domain notes via the Knowledge Skill `/search` endpoint (`DEDUP_SCORE_THRESHOLD=0.72`).
- Creates/merges a domain note and marks the original `bloomed: YYYY-MM-DD`.
- Calls `reindex_knowledge_skill()` (full FAISS + SQLite rebuild).

### What failed

- The LaunchAgent plist set `POLLY_VAULT_ROOT=~/.openclaw/workspace/vault` (the agent workspace vault) instead of `/Volumes/polly-workspace/vault` (the canonical human vault).
- At 02:00 daily, the reindex step overwrote the good FAISS index with the contents of the small workspace vault (37 test notes at the time), corrupting agent retrieval.
- On 2026-09-01, the bad index produced junk results; Brett restored a prior good index (Aug 17 snapshot: 714 notes, 3,921 chunks), then rebuilt with new exclusions.
- **Root cause:** environment variable misconfiguration + an overwrite-by-default reindex policy + no backup/rollback guard.
- **Conceptual failure:** even when technically correct, Bloom scattered orphan notes across domain folders, severing the conversational connective tissue that produced them.

### What can be reused

| Component | Reuse value | Notes |
|-----------|-------------|-------|
| `bloom-captured.sh` orchestration | Medium | The zsh wrapper, metric logging, and cron integration are sound. Need to fix vault-root env and guard against overwriting the index with a smaller corpus. |
| Python bloom logic (parse frontmatter, classify, merge) | Medium | Heuristic classifier and LLM fallback work. Should be wrapped so it cannot run against the wrong vault without explicit confirmation. |
| Dedup via Knowledge Skill search | Medium | Score-threshold dedup is a reasonable idea, but should compare against a stable canonical index, not the index being rebuilt. |
| `reindex_knowledge_skill()` call | Low / dangerous | Full rebuild-on-bloom is too heavy and destructive. Replace with incremental update or a two-phase build + swap. |
| Metrics JSONL logging | High | `~/.openclaw/workspace/system/polly-metrics.jsonl` pattern is reusable for any pipeline. |
| Session-node model | High (new direction) | 2026-09-01 vault audit proposed preserving conversations as first-class graph nodes. This fixes the "orphan note" conceptual failure. |

### Salvage recommendation

Bloom is **not dead, but it needs redesign before re-enable**:

1. Fix `POLLY_VAULT_ROOT` to point to the canonical vault or make the script fail if unset.
2. Replace destructive reindex with incremental update (`knowledge_indexer.py` supports per-file mtime but currently deletes collection artifacts on full build).
3. Add pre-reindex snapshot/rollback.
4. Adopt session-node model: keep a `sessions/` node that links to extracted notes, preserving provenance.
5. Human-gate promotion of bloomed notes, not auto-merge into domain folders.

---

## 5. The human vault gap

### Current state

- **Canonical human vault:** `/Volumes/polly-workspace/vault/` — Brett’s Obsidian vault, 711 notes across 14 top-level directories (as of 2026-09-01 audit).
- **Agent workspace vault:** `~/.openclaw/workspace/vault/` — 67 notes, indexed by Knowledge Skill.
- **Connection between them:** **manual migration only**.

### How human knowledge reaches agents now

1. Brett (or an agent acting on his instruction) copies/migrates selected notes from `/Volumes/polly-workspace/vault/` to `~/.openclaw/workspace/vault/`.
2. `_inventory.md` (generated 2026-09-02) catalogs 76 candidate notes from the canonical vault and classifies them as `UNIQUE`, `PARTIAL`, `DUPLICATE`, or `ALREADY_CONVERTED` against workspace docs.
3. The Knowledge Skill indexer crawls `~/.openclaw/workspace/vault/` (excluding `.trash`, `.obsidian`, `#recycle`, `_` prefix, `50-MartialArts/`) and builds the FAISS + SQLite index.
4. OpenClaw agents call `knowledge_search`, which queries the workspace vault index via `http://127.0.0.1:4201`.

### What is missing / broken

| Gap | Impact |
|-----|--------|
| Canonical vault is **not** directly indexed | Agents cannot retrieve the bulk of Brett’s accumulated knowledge without prior manual migration. |
| No automated sync | The workspace vault can drift; the canonical vault can grow without agents seeing it. |
| No provenance bridge | A migrated note loses its original vault path and history unless frontmatter is manually preserved. |
| Bloom was the only auto-ingestion path | It is disabled because it overwrote the index with junk. So there is currently **no automated inflow** from human capture to agent RAG. |
| `wiki` collection unused | `collections.json` could index chat transcripts / memory wiki separately, but it is not populated. |

### Is there a bridge?

**Not a reliable one.** The bridge that existed — Bloom — was a drawbridge that got lowered into the wrong moat and is now raised. The only remaining bridge is manual migration via `_inventory.md` and file copies.

### Documented tensions

- 2026-09-01 vault audit identified **5 pending decisions** including whether to have one vault or two, and how to handle `Work/` / `Projects/` folders.
- The Researcher proposed a **"one vault, two layers"** model using a `stage` frontmatter field to distinguish human-written vs agent-written notes, rather than physically splitting vaults.
- Until that decision is made, the gap persists: human knowledge lives in `/Volumes/polly-workspace/vault/`, agent knowledge lives in `~/.openclaw/workspace/vault/`, and the two are only weakly coupled.

---

## 6. Source files and key configs

### Knowledge Skill

- Skill manifest: `~/.agents/skills/knowledge/SKILL.md`
- Config: `~/.openclaw/skills/knowledge/collections.json`
- Indexer: `~/.openclaw/skills/knowledge/src/knowledge_indexer.py`
- API server: `~/.openclaw/skills/knowledge/src/api_server.py` (serves `/health`, `/search`; `/graph` returns 501)
- Query engine: `~/.openclaw/skills/knowledge/src/query_engine.py` (DIRECT/ADJACENT/ABSENT tiers, post-retrieval domain/maturity filters)
- Embedder: `~/.openclaw/skills/knowledge/src/embedder.py` (model `BAAI/bge-large-en`, dim 1024, HNSW M=32, efConstruction=200)
- Hooks: `~/.openclaw/skills/knowledge/src/hooks.py` (structural pattern tagger, domain label enricher)
- Frontmatter: `~/.openclaw/skills/knowledge/src/frontmatter.py`
- Wikilinks: `~/.openclaw/skills/knowledge/src/wikilinks.py`
- Index artifacts: `~/.openclaw/skills/knowledge/vault.db`, `~/.openclaw/skills/knowledge/vault.faiss`
- Current stats (from `collections.json`): 67 notes, 751 chunks, 751 vectors, built 2026-09-02T15:19:14-0400.
- Missing: `SKILL.md` references `start_knowledge_skill.sh`, but no such file exists in `src/`.

### The Loom

- Project state: `~/.openclaw/workspace/projects/the-loom/.context/STATE.md`
- Spec: `~/.openclaw/workspace/projects/the-loom/SPEC.md`
- Query CLI: `~/.openclaw/workspace/projects/the-loom/scripts/incisive.py`
- Lateral-discovery CLI: `~/.openclaw/workspace/projects/the-loom/scripts/pensive.py`
- Index: `~/.openclaw/workspace/projects/the-loom/index/loom-rag.db` (69,343 chunks, 314 books)
- Embedding endpoint: `http://localhost:4212/v1/embeddings` (`nomic-embed-text`, 768-dim)
- Generation endpoint: `http://localhost:4210/v1/chat/completions` (`qwen2.5-coder:32b`)
- Index update cron: `scripts/loom-cron.sh` at 04:00 (not yet scheduled in OpenClaw)
- Pensive cron: `scripts/pensive-cron.sh` at 03:00 (not yet scheduled in OpenClaw)

### Bloom

- Cron script: `~/.openclaw/workspace/scripts/crons/bloom-captured.sh`
- LaunchAgent: `com.brett.bloom-captured` (unloaded 2026-09-01)
- OpenClaw automation: `361581da` (disabled 2026-08-22-ish)

### Syntaxis

- Spec: `~/.openclaw/workspace/projects/syntaxis/SPEC.md`
- State: `~/.openclaw/workspace/projects/syntaxis/.context/STATE.md`
- Note: `prompt-architecture-design.md` referenced in prior work was not found at `~/.openclaw/workspace/projects/syntaxis/docs/prompt-architecture-design.md` on this read.

### Daily memory

- `~/.openclaw/workspace/main/memory/2026-09-01.md` — Bloom fix, vault audit, Knowledge Skill rebuild, pending vault-split decisions.
- `~/.openclaw/workspace/main/memory/2026-09-02.md` — pending decisions carried forward.

---

## 7. Bottom-line summary

- **One active, well-defined RAG system:** Knowledge Skill over `~/.openclaw/workspace/vault/` (67 notes, 751 chunks, BAAI/bge-large-en, HTTP API on :4201).
- **One active, isolated creative index:** The Loom (69K chunks, nomic-embed-text, CLI only, no OpenClaw integration yet).
- **One disabled ingestion bridge:** Bloom, which corrupted the Knowledge Skill index by reindexing the wrong vault; needs redesign before re-enable.
- **One large unresolved gap:** Brett’s canonical Obsidian vault (`/Volumes/polly-workspace/vault/`, 711 notes) is not indexed; agents only see what has been manually migrated to the workspace vault.
- **Aspirational integrations outnumber working ones:** Loom federation, Syntaxis codemaps/confidence scoring, Knowledge Skill graph endpoint, and wiki collection are all planned but not wired.
- **Manifest/implementation drift:** The Knowledge Skill `SKILL.md` still advertises 436 notes/2,868 chunks and a `knowledge_graph` tool; `collections.json` and `api_server.py` contradict both claims.
- **No directory-listing tool available:** I could not list `~/.openclaw/workspace/vault/` directly; read operations require a specific file path. The `_inventory.md` file at that path is actually a canonical-vault candidate inventory, not a workspace-vault listing.
