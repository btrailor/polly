# Loom Survey Report

> Surveyed 2026-08-12 by subagent
> Scope: workspace, vault, iCloud Drive, memory, agent registry

---

## 1. What Loom IS

**The Loom** is a long-term, local-first creative writing engine that digests Brett's personal ebook library (~314 books) into a RAG corpus, then uses that corpus to continuously generate creative fiction — daily microfiction (~500 words), weekly pieces (3–5K), and monthly works (15–30K). The output is rooted in Spiritual practices/Orthodox Christianity, DIY Punk Ethics, and Autonomist thinking.

### Architecture in brief

```
NAS (Calibre Library, ~314 books)
  ↓ SSH/SMB
Mac Studio (compute layer)
  ↓ extract.py → chunk.py → embed.py
loom-rag.db (566 MB SQLite + FTS5 + vector embeddings, 69,343 chunks)
  ↓
Two retrieval modes:
  1. Incisive — targeted semantic/hybrid search
  2. Pensive  — daily lateral-discovery loop (20 jumps, ~3.5K words/report)
  ↓
Generation pipeline (daily.py → weekly → monthly)
  ↓
Output: drafts/daily/ → (planned: vault 03-Scrolls/Loom/)
```

### Key design principles
- **Local-first** — all extraction, embedding, retrieval, and generation runs on Mac Studio via Ollama/llama-server. No cloud APIs.
- **Self-honing** — a craft-lesson gleaner extracts storytelling principles from the corpus; Brett approves them; approved lessons are applied to future drafts.
- **Dual-homed output** — drafts in workspace, approved works in vault `03-Scrolls/Loom/` (not yet implemented).

---

## 2. Every Loom-Related File Found

### Project root: `~/.openclaw/workspace/projects/the-loom/`

| Path | Description |
|------|-------------|
| `README.md` | Mission statement, architecture overview, deliverables, definition of done |
| `SPEC.md` (39 KB, 716 lines) | Full technical specification — 12 sections covering corpus, extraction, embedding, retrieval modes, generation, output workflow, phases, risks |
| `craft-lessons.md` | Active craft lessons (1 approved: "Opening Hook with Narrative Promise") |
| `.context/STATE.md` | Project state — last updated 2026-07-16, says "Phase 4 COMPLETE" (stale) |
| `.context/AGENTS.md` | Agent rules for working on this project |
| `daily-test-output.md` (×4) | Early test output from daily generation (2026-07-16) |
| `daily-test-stderr.log` (×2) | Test error logs |

### Scripts: `projects/the-loom/scripts/`

| File | Lines | Description |
|------|-------|-------------|
| `extract.py` | 397 | NAS → local text extraction (epub/pdf via SSH from Calibre library) |
| `chunk.py` | 161 | Paragraph-aware chunking of extracted text |
| `embed.py` | 247 | nomic-embed-text → loom-rag.db embedding pipeline |
| `incisive.py` | 314 | Targeted semantic + FTS5 hybrid search CLI |
| `pensive.py` | 552 | Lateral-discovery loop with LLM bridge generation |
| `daily.py` | 545 | Daily ~500-word draft generator (uses Incisive + Pensive + craft lessons + vault memory) |
| `glean.py` | 427 | Craft-lesson candidate extractor from Pensive reports |
| `approve-craft-lessons.py` | 228 | Human-in-loop approval gate for craft lessons |
| `query.py` | 79 | Diagnostic query tool for loom-rag.db |
| `build.sh` | — | Manual orchestrator for Phase 1 build |
| `loom-cron.sh` | — | Daily index update wrapper (runs extract→chunk→embed) |
| `pensive-cron.sh` | — | Daily Pensive wrapper (runs pensive.py --jumps 20) |
| `daily-cron.sh` | — | Daily production wrapper (runs daily.py, sends to Telegram) |
| `glean-cron.sh` | — | Daily craft-lesson glean wrapper |

### Index: `projects/the-loom/index/`

| Path | Description |
|------|-------------|
| `loom-rag.db` (566 MB) | SQLite database with FTS5 + nomic-embed-text embeddings; 69,343 chunks across 314 books |
| `extracted/` (323 subdirs) | One directory per book, each with `meta.json` and extracted text |
| `cron-log.md` (~1.3 MB) | Append-only execution log for all cron jobs |
| `build-log.md` | Phase-completion log |
| `unextractable.md` | Books that could not be extracted (image-only PDFs etc.) |
| `incisive-verification_2026-07-16.md` | Incisive retrieval verification results |

### Output: `projects/the-loom/drafts/daily/`

- **28 daily drafts** from 2026-07-16 through 2026-08-12 (consecutive)
- Total word count: ~16,779 words
- Each draft has frontmatter: date, cadence, source_theme, loom_sources, craft_lessons_applied, vault_sources, pensive_session, word_count, status

### Output: `projects/the-loom/pensive/`

- **27 Pensive reports** from 2026-07-16 through 2026-08-12
- Total word count: ~99,445 words (~3,500 words/report)
- Each report contains 20 lateral jumps across the corpus with bridge notes

### Pending: `projects/the-loom/pending/`

| File | Description |
|------|-------------|
| `craft-lessons-pending.md` (~5,895 words) | ~22 unreviewed craft-lesson candidates awaiting Brett's approval |

### Other workspace references

| Path | Description |
|------|-------------|
| `~/.openclaw/workspace/audits/engine-audit-the-loom.md` | Comprehensive subagent audit from 2026-08-02 (7 sections, maturity score 6/10) |
| `~/.openclaw/workspace/scripts/crons/quarterly-review.js` | References "loom" as a keyword for quarterly review categorization |
| `~/.openclaw/workspace/scripts/crons/bloom-captured.sh` | Unrelated — "bloom" pipeline for vault notes, not Loom |

### Vault

- `03-Scrolls/Loom/` — **does not exist**. The planned vault publish path has not been created.

### iCloud Drive

- No Loom-specific files found. All "loom" hits in iCloud were false positives (bloom filter, Bloomington, fccbloomington, Liza Minno Bloom).

### Agent registry (REGISTRY.md)

- **No entry for "the-loom"** in REGISTRY.md. The project is not registered as an agent.
- `the-writer` agent exists in REGISTRY.md (active, hardened 7/7) and is the closest related agent — its domain includes "long-form writing, voice." Subordinates include `narrative-arch`, `copywriter`, `social-media-manager`, `the-editor`.

### Memory references

- Frequent mentions from 2026-07-25 onward. Key themes:
  - "The Loom is the most mature passive-income pipeline" (2026-07-28)
  - Workboard cards for Phase 1 and Phase 5 were blocked/iceboxed as of 2026-08-11
  - Daily runs tracked in memory logs

---

## 3. Current State

### What's working (as of 2026-08-12)

| Component | Status | Last run |
|-----------|--------|----------|
| Ebook ingestion → RAG index | ✅ Running | Daily ~04:00 EDT |
| Incisive retrieval | ✅ Working | On-demand |
| Pensive lateral-discovery loop | ✅ Running | Daily ~03:00 EDT (2026-08-12 report present) |
| Daily production pipeline | ✅ Running | Daily ~07:00 EDT (2026-08-12 draft present) |
| Craft-lesson gleaner | ✅ Running mechanically | Daily ~05:01 EDT |
| Telegram delivery | ✅ Working | To topic `-1004332373852:topic:822` |
| Local LLM infrastructure | ✅ Healthy | llama-server ports 4210 (qwen2.5-coder:32b) + 4212 (nomic-embed-text) |

### What's broken or stalled

| Component | Status | Notes |
|-----------|--------|-------|
| Model selection | ⚠️ Interim | Using `qwen2.5-coder:32b` (a coder model) for creative prose — quality plateau. Code comments reference Pivot 2/4 evaluating Qwen3.6-35B-A3B as successor. |
| Craft-lesson approval | ⚠️ Backlogged | 22 candidates pending, only 1 approved. Drafts repeat "No formal craft lesson recorded yet." |
| Weekly drafts | ❌ Missing | `drafts/weekly/` is empty. No script exists. |
| Monthly drafts | ❌ Missing | `drafts/monthly/` is empty. No script exists. |
| Vault publish path | ❌ Missing | `03-Scrolls/Loom/` not created. No promotion script. |
| Federation with knowledge skill | ❌ Not started | SPEC Phase 8 unstarted. daily.py reads raw memory files, doesn't query knowledge skill. |
| STATE.md | ⚠️ Stale | Last updated 2026-07-16. Says "Phase 4 COMPLETE" — doesn't reflect that Phase 5 is running. |
| Pensive bridge quality | ⚠️ Boilerplate | Bridge text repeats identical phrases across multiple jumps. |
| Daily draft quality | ⚠️ Formulaic | Recent drafts lean on cathedral/stone/light/rain tropes. |

### Workboard status (from memory 2026-08-11)

- "The Loom Phase 1: Ebook text extraction + embedding index build" — blocked 25.7d → icebox
- "The Loom Phase 5: Daily production cron" — blocked 23.6d → icebox

(Note: these workboard cards appear to be stale tracking artifacts. The actual Phase 1 and Phase 5 pipelines are running; the cards just haven't been completed/closed.)

### Maturity assessment (from audit, 2026-08-02)

**Score: 6/10**

- +2: Working local-first RAG over 314 books
- +2: Reliable daily cron trifecta (index + Pensive + daily draft)
- +1: Craft-lesson extraction pipeline
- +1: Spec, project state, agent context
- −1: Coder model for creative prose
- −1: 22 pending craft lessons, 1 approved
- −1: Missing weekly/monthly cadences
- −1: No federation with knowledge skill
- −1: Empty vault publish path
- −1: Stale STATE.md + boilerplate Pensive bridges

---

## 4. How It Currently Routes/Dispatches Work

The Loom does **not** route or dispatch work through the agent network. It is a **self-contained cron-driven pipeline**:

### Daily cron schedule (all times EDT)

| Time | Script | Action |
|------|--------|--------|
| 03:00 | `pensive-cron.sh` | Pensive lateral-discovery: 20 jumps across corpus → `pensive/YYYY-MM-DD.md` |
| 04:00 | `loom-cron.sh` | Index update: extract new books → chunk → embed → `loom-rag.db` |
| 05:01 | `glean-cron.sh` | Craft-lesson glean from Pensive report → `pending/craft-lessons-pending.md` |
| 07:00 | `daily-cron.sh` | Daily draft generation using Incisive + Pensive + craft lessons + memory → `drafts/daily/YYYY-MM-DD.md` → Telegram |

### Delivery

- All outputs sent to Telegram topic `-1004332373852:topic:822`
- Cron scripts bypass OpenClaw's `delivery.announce` (due to a 2026.7.1 `threadId` regression) and call `openclaw message send` directly with the full draft text.

### No agent dispatch

- No workboard cards are created or consumed by the pipeline.
- No subagents are spawned.
- No interaction with `the-writer` agent (which exists in the registry but has no Loom-specific files).
- The pipeline is entirely script-driven (Python + bash), not agent-driven.

---

## 5. Integration Points with Polly-Router, Syntaxis, and Agent Network

### Polly-Router

**No integration.** The Loom's `daily.py` and `pensive.py` call `llama-server` directly via OpenAI-compatible API at `http://localhost:4210/v1/chat/completions`. They do not route through Polly-Router or any gateway-level model router.

- The `daily.py` source code explicitly references "Pivot 2/4" as a future evaluation of Qwen3.6-35B-A3B as a prose successor model, but this has not been wired through Polly-Router.
- Draft frontmatter sometimes mentions "Workboard dispatch defaulting to Polly-Router" in source_theme text, but this is because `daily.py` reads memory files that mention Polly-Router — it is not an integration.

### Syntaxis

**No integration.** No references to Syntaxis found in any Loom file.

### Agent network

**No integration.** The Loom is not registered in REGISTRY.md. It does not dispatch to or receive from any agent. The `the-writer` agent exists as a sibling but has no Loom-specific files or routing.

### Knowledge skill

**Not integrated (planned).** SPEC Phase 8 calls for a federation layer that would query both `loom-rag.db` and the knowledge skill vault index in parallel, merging results. This is unstarted. Currently, `daily.py` reads raw `memory/YYYY-MM-DD.md` files directly rather than querying the knowledge skill.

---

## 6. Model Assignments and Routing Logic

### Current model assignments

| Function | Model | Endpoint | Notes |
|----------|-------|----------|-------|
| Embedding | `nomic-embed-text` (768 dims) | `localhost:4212` | llama-server dedicated embedding endpoint |
| Creative generation (daily drafts) | `qwen2.5-coder:32b` | `localhost:4210/v1/chat/completions` | Interim substitute; code comments acknowledge this is wrong model for prose |
| Pensive theme extraction / bridge generation | `qwen2.5-coder:32b` | `localhost:4210/v1/chat/completions` | Same interim model |
| Craft-lesson extraction | `qwen2.5-coder:32b` | `localhost:4210/v1/chat/completions` | Same interim model |
| Incisive retrieval | (embedding only) | `localhost:4212` | No LLM needed — pure vector + FTS5 search |

### Planned model changes

- **Pivot 2/4** (referenced in `daily.py` comments): Evaluate `Qwen3.6-35B-A3B` as prose successor. Status: not yet implemented.
- **Workboard card `a13862d4`** (Local Model Specialization Audit): The original dependency for model selection. Status: unresolved.
- The original `qwen2.5:72b` was abandoned due to RAM contention (47 GB requirement exceeded available memory).

### Routing logic

There is **no dynamic routing**. All scripts hardcode the model name and endpoint. There is no Polly-Router integration, no model fallback chain, no per-task model selection beyond the static assignments above.

---

## 7. Summary

The Loom is the most mature creative pipeline in Brett's workspace — a fully local, cron-driven system that has been running daily for ~28 consecutive days, producing ~16.8K words of creative drafts and ~99.4K words of Pensive discovery reports from a 314-book RAG corpus. Its core infrastructure (extraction, embedding, retrieval, generation, delivery) is solid and operational.

However, it is architecturally isolated: no integration with the agent network, no Polly-Router routing, no knowledge skill federation, no vault publication. The creative output is constrained by using a coder model for prose, and the self-honing loop is stalled (22 unapproved craft lessons). The weekly/monthly cadences and vault publish path described in the SPEC are entirely unbuilt. STATE.md is two weeks stale.

The most impactful next steps (per the audit and this survey) would be:
1. Swap the prose model (wire through Polly-Router when available, or swap to a prose-tuned local model)
2. Approve the backlog of craft lessons
3. Implement weekly/monthly cadences
4. Create the vault publish path with a human review gate
5. Update STATE.md to reflect actual project state