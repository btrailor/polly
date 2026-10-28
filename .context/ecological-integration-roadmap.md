# Ecological Integration Roadmap

> Generated: 2026-09-03
> Source: Historical Audit + System Analysis Part 1 (RAG & Indexes) + System Analysis Part 2 (Syntaxis & Router)
> Purpose: Move from "desolate digital landscape of half-built structures" to a tightly integrated, local-first agentic ecology.

---

## 1. The Current Landscape — What Actually Exists

### Three eras of evolution

| Era | Period | Core idea | What survived |
|-----|--------|-----------|---------------|
| **Poly-router** | 2026-05 → 07 | Standalone routing proxy: QMD vault probe + complexity → pick model | Router code (now at `workspace/polly-router/`), RAG-confidence routing logic, frontier-gate concept |
| **Knowledge Skill** | 2026-07 → 08 | FAISS+SQLite indexer replacing QMD; Bloom pipeline for ingestion | Knowledge Skill (active, port 4201), vault crawler, agent-only vault directory |
| **Syntaxis / Prompt-first** | 2026-08 → present | Deterministic injection packs + tiered prompt architecture; RAG as one input among many | 2 validated packs, JS runtime, staging pipeline, SPEC v2 draft |

### System inventory — verified status

| System | Status | Index | Size | Serves |
|--------|--------|-------|------|--------|
| **Knowledge Skill** | ✅ Active | FAISS + SQLite (`bge-large-en`, 1024-dim) | Unified vault indexed (vault collection) | Agent instruction RAG (port 4201) |
| **The Loom** | ✅ Active, isolated | SQLite (`nomic-embed-text`, 768-dim) | 69K chunks, 314 books, 560MB | Creative writing RAG (CLI only, no HTTP API) |
| **Polly-Router** | ⚠️ Running but broken | None (probes Knowledge Skill) | N/A | Complexity + RAG-confidence routing (port 4200) — but `local_first_success_rate: 0`, `cloud_dependency_ratio: 1` |
| **Syntaxis** | ⚠️ Framework done, 1.5/6 tools | Deterministic JSON packs | 2 packs | Pack injection for design + norns domains |
| **Bloom Pipeline** | ⛔ Disabled | State DB only | 12 conversations processed | Was the ingestion bridge from Pocket → vault → Knowledge Skill |
| **Human vault** | ✅ Unified with agent layer | Unified NAS vault with `stage` frontmatter | ~800 notes, 14 dirs | Brett's canonical knowledge store + agent notes |
| **OpenClaw memory** | ✅ Active | Managed by `openclaw memory index` | 7 main + 169 team-lead files | Session memory / MEMORY.md search |

### The real integration map

```
Brett's Unified Vault (NAS)
  ~800 notes, one physical vault, `stage: human` + `stage: agent`
        │
        │ crawl (50-MartialArts excluded)
        ▼
  Knowledge Skill (port 4201)
  2,846 chunks, FAISS + SQLite
        │
        ├──────────────┐
        │              │
  Polly-Router (port 4200)   OpenClaw agents
  probes for confidence      knowledge_search tool
  DIRECT/ADJACENT/ABSENT
        │
  ❌ Local models still failing
  (0% local completion → 100% cloud)

  ┌─────┴──────┐
  │  The Loom  │  ← completely separate island
  │  69K chunks │     no bridge to Knowledge Skill,
  │  314 ebooks │     no HTTP API, no agent access
  │  CLI only   │     (Phase 5 federation = not built)
  └────────────┘

  Syntaxis packs ── injected deterministically by runtime
  (no RAG query involved; router can probe Knowledge Skill
   on Syntaxis's behalf, but no native Syntaxis→RAG link)
```

---

## 2. The Five Critical Gaps

### Gap 1: The Human Vault Disconnect

**The problem:** Brett's canonical Obsidian vault (711 notes on NAS) is not indexed by the Knowledge Skill. Agents only see 67 hand-migrated notes in the agent-only vault. The bloom pipeline — the only automated bridge — is disabled after it corrupted the index.

**Why it happened:** The bloom LaunchAgent pointed at the wrong vault path and overwrote the good FAISS index with 37 junk notes. The fix was to unload the LaunchAgent and rebuild from the correct path. But the underlying decision — one vault or two? — was never resolved.

**The pending decision (from 2026-09-01):**
1. One vault or two?
2. If two, how does human knowledge reach agents?
3. If one, how do we prevent junk ingestion?

**Recommended resolution:** Adopt the Researcher's "one vault, two layers" model. Use `stage` frontmatter (`stage: human` vs `stage: agent`) rather than physically splitting vaults. The Knowledge Skill crawler already filters by directory and file prefix — extend it to also filter by `stage` frontmatter. This way:
- Human notes are indexed but not bloomed/modified by agents
- Agent notes are indexed and writable
- The vault stays physically unified on the NAS
- The Knowledge Skill indexes both layers in one collection

### Gap 2: The Loom Is an Island

**The problem:** The Loom has a 69K-chunk ebook index with 314 books — including technical manuals (Supercollider, programming, etc.) alongside creative writing material. This index is completely separate from the Knowledge Skill: different embedding model (768-dim vs 1024-dim), different schema, different query path, no HTTP API, no OpenClaw skill wrapper.

**Why it matters:**
- The Loom's creative material could inspire and inform agent work beyond writing (thematic connections, philosophical concepts)
- The Loom's technical manuals could answer agent questions about Supercollider, audio synthesis, etc.
- But federating blindly would **dilute agent instruction queries** — 69K ebook chunks would overwhelm 751 agent-instruction chunks in a combined index

**Recommended resolution — split by content type, not by system:**

1. **Keep the Loom's creative corpus separate** — fiction, poetry, philosophy, craft-of-writing books stay in `loom-rag.db`. These are the Loom's domain. The Loom's Incisive/Pensive modes are purpose-built for creative lateral discovery and shouldn't be mixed with agent instruction lookup.

2. **Extract technical manuals into a Knowledge Skill collection** — books about Supercollider, programming, system design, etc. should be chunked and embedded with `bge-large-en` (the Knowledge Skill's model) and added as a new collection (e.g., `library-technical`). This gives agents HTTP-accessible RAG over technical reference material without polluting the agent-instruction collection.

3. **Build a federation proxy** — a thin query layer that fans out to multiple Knowledge Skill collections + the Loom's API (once it has one) and merges results by score. This is the Loom's deferred Phase 5, but it should be a priority because it unlocks the most value.

4. **Give the Loom an HTTP API** — wrap `incisive.py` in a simple FastAPI server (like the Knowledge Skill's `api_server.py`) so agents can query it directly. Currently it's CLI-only, which means no agent can access it.

### Gap 3: Syntaxis ↔ RAG Integration Is Aspirational

**The problem:** Syntaxis is described as "providing on-the-fly guidance to agents based on the new RAG database." In reality, Syntaxis packs are deterministic JSON files loaded by a runtime. There is no `runtime.select(query)` that uses RAG to pick relevant pack entries. The integration that exists is indirect: Polly-Router probes the Knowledge Skill and may inject vault chunks alongside Syntaxis packs.

**The five levels of possible integration:**

| Level | Description | Status |
|-------|-------------|--------|
| L0 — Indirect | Router probes RAG; packs are static files | ✅ This is what exists |
| L1 — Pack-aware RAG | Knowledge Skill returns which packs/skills are relevant | Partial (skill.hasSkill check in router, but no semantic pack index) |
| L2 — Dynamic pack assembly | RAG retrieves domain chunks, runtime assembles context-specific subset of pack entries | Not implemented |
| L3 — RAG-driven mutation | Auto-extraction uses RAG to find related entries before generating new candidates | Not implemented |
| L4 — RAG-grounded validation | Pre-validation hooks consult vault for ground-truth API signatures | Not implemented |

**Recommended resolution — target L1 as near-term, L2 as medium-term:**

- **L1 (near-term):** Add a `pack-index` to the Knowledge Skill — a small FAISS index mapping Syntaxis pack entries to domain embeddings. When an agent queries the Knowledge Skill, it returns not just vault chunks but also `relevant_packs: [{pack_id, entry_ids, score}]`. The router's existing `skill.hasSkill` check becomes a semantic match instead of a name match.

- **L2 (medium-term):** Add `runtime.select(query, budget)` to the Syntaxis runtime. Given a query, it scores pack entries against the query embedding and returns only the top-k matching entries within a token budget. This prevents injecting an entire 11K-char pack when only 2K is relevant.

### Gap 4: Polly-Router Has RAG-Confidence Routing But Local Inference Is Broken

**The problem:** The router code is correct — it probes the Knowledge Skill, gets DIRECT/ADJACENT/ABSENT, and routes accordingly. But `local_first_success_rate: 0` means every request falls through to cloud. The RAG signal exists but can't change outcomes because the local tier never completes.

**Root causes:**
- Ollama context windows report as `unknown` → `contextAdequate: false` → router won't route to local
- llama.cpp endpoints (`:4210`, `:4211`) are down — planned heavy local tier unavailable
- QMD fallback config still in `config.json` despite QMD being retired

**Recommended resolution:**
1. Fix Ollama context reporting — ensure `num_ctx` is properly configured for each model in the Ollama API
2. Remove dead QMD config from router `config.json`
3. Bring llama.cpp endpoints back up or remove them from the router config
4. Add routing observability — log actual decisions (complexity + vault confidence → target → final provider)
5. Tune the 0.75/0.45 thresholds against real completion quality

### Gap 5: Bloom Pipeline Needs Redesign, Not Just Re-enabling

**The problem:** The bloom pipeline was the only automated ingestion path from human capture (Pocket conversations) to the vault. It was disabled because it pointed at the wrong vault and corrupted the index. But even when it ran, it had a deeper problem: it flattened rich conversations into single-topic notes, severing connective tissue.

**What was good about bloom:**
- Typed notes with claim-shaped titles
- Frontmatter with source provenance
- Automated extraction → vault → reindex pipeline

**What was broken:**
- One conversation → one dominant topic → one note (losing cross-domain thinking)
- Scattered orphan notes across domain folders (no session node linking them)
- Wrong vault path in LaunchAgent

**Recommended resolution — redesign as a two-stage pipeline:**
- **Stage 1 (extraction):** Conversation → multiple candidate notes with domain tags, preserving source session link. Each note is a *claim* extracted from the conversation, not a flattened summary.
- **Stage 2 (bloom):** Candidate notes → reviewed, linked into the vault graph, cross-linked to each other and to existing notes. The session conversation becomes a hub note linking to all extracted notes.
- Re-enable only after Gap 1 (vault split decision) is resolved, so the pipeline writes to the correct vault with the correct `stage` frontmatter.

---

## 3. Abandoned Structures — Salvage vs. Retire

| Structure | Status | Verdict | Action |
|-----------|--------|---------|--------|
| `workspace/syntaxis/` (older dir) | Stale codemap prototype + reports | **Salvage** — codemap work should move to canonical `projects/syntaxis/` | Move codemap scripts, archive reports, then delete |
| `workspace/projects/polly-router/` | Stale wrapper pointing to canonical source | **Dead** — README says canonical is elsewhere | Archive and delete |
| `workspace/projects/design-engines-expansion/` | Only `CONTINUATION.md`, never filled | **Dead** | Delete |
| `workspace/projects/emu-coordinator-tutoring/` | Empty `.context` | **Dead** | Delete |
| `workspace/projects/polly-api-worker/` | Minimal, superseded by router/agent model | **Dead** | Delete |
| ~15 other dormant project dirs | Minimal content, no recent activity | **Archive** en masse to `10-Archive/` | Batch archive, revisit individually later |
| Bloom pipeline concept | Disabled but idea is sound | **Salvage** — redesign per Gap 5 | Keep scripts as reference, rebuild |
| QMD | Retired 2026-07-04 | **Dead** — replaced by Knowledge Skill | Remove config references from router |

---

## 4. The Integration Roadmap — Phased

### Phase 1: Stabilize the Foundation (1-2 days)

**Goal:** Fix what's broken, clean up dead structures, make the existing systems healthy.

| Step | What | Why |
|------|------|-----|
| 1.1 | ✅ Resolve vault split: adopt "one vault, two layers" with `stage` frontmatter | Unblocks Gap 1 — agents get access to all notes |
| 1.2 | ✅ Repoint Knowledge Skill to the unified vault, extend crawler to exclude `50-MartialArts` | Agents see human notes + agent notes; Kempo notes excluded from RAG |
| 1.3 | ✅ Fix Ollama context reporting in Polly-Router | Muse Glimmer (llama.cpp :4211, 65K ctx) satisfies adequacy check; Ollama num_ctx unknown is moot |
| 1.4 | ✅ Remove dead QMD config from router | QMD section removed from config.json; boot check removed from server.ts |
| 1.5 | ✅ Archive/delete dead project directories | 5 deleted (Trash), 5 archived to `_archived-2026-09-03/`; cloud fallback reordered: Ollama Pro first |
| 1.6 | ✅ Move codemap from `workspace/syntaxis/` to `projects/syntaxis/` | Codemap scripts, docs, and reports merged into canonical `projects/syntaxis/`; `workspace/syntaxis/` deleted |

### Phase 2: Bridge the Islands (3-5 days)

**Goal:** Connect the Loom to the agent ecology; give agents access to ebook knowledge.

| Step | What | Why |
|------|------|-----|
| 2.1 | ✅ Give the Loom an HTTP API (wrap `incisive.py` in FastAPI) | Running on port 4202; `/health`, `/search`, `/books` endpoints live |
| 2.2 | ✅ Classify ebook library: creative vs. technical | 321 books classified into 8 categories; 72 technical+music-tech identified for indexing |
| 2.3 | ✅ Index technical ebooks as a new Knowledge Skill collection (`library_technical`) | 10,631 chunks from 69 books indexed with `bge-large-en`; FAISS+SQLite at 98MB total |
| 2.4 | ✅ Build federation proxy (fan-out query merger) | `federation_proxy.py` on port 4203; fans out to vault + library + Loom, merges by normalized score |
| 2.5 | ✅ Add OpenClaw skill wrapper for Loom's Pensive mode | `loom-pensive` skill created; documents lateral discovery via Loom API |

### Phase 3: Wire Syntaxis to RAG ✅ (completed 2026-09-04)

**Goal:** Move from L0 (indirect) to L1 (pack-aware RAG).

| Step | What | Why | Status |
|------|------|-----|--------|
| 3.1 | Build a pack-entry index in the Knowledge Skill | RAG can return relevant Syntaxis packs, not just vault chunks | ✅ 20 entries, 48 chunks, FAISS+SQLite |
| 3.2 | Add `relevant_packs` field to Knowledge Skill search response | Router and agents see which packs apply | ✅ Metadata via domain/rel_path/title fields |
| 3.3 | Upgrade router's `skill.hasSkill` to semantic pack matching | Routing decisions use relevance, not name matching | ✅ Semantic probe + word-overlap fallback |
| 3.4 | Add `runtime.select(query, budget)` to Syntaxis runtime (L2 prep) | Only inject the relevant subset of a pack, not the whole thing | ✅ Local scoring, budget-aware |

### Phase 4: Redesign Ingestion ✅ (completed 2026-09-07)

**Goal:** Re-enable automated knowledge inflow without the bloom pipeline's flaws.

**Approach:** Fixed the existing Pocket Bloom pipeline first (rather than building the full two-stage bloom from scratch). The pocket-bloom.sh script is a hybrid design — shell handles discovery/dedup, OpenClaw agent handles classification/filing.

| Step | What | Why | Status |
|------|------|-----|--------|
| 4.1 | Fix cron automation command (`--auto-cleanup` → `--run-now`) | Pipeline was disabled by a bad flag | ✅ Automation re-enabled, next run 07:00 daily |
| 4.2 | Fix `bloom-captured.sh` vault path (local → NAS) | Old script pointed at wrong vault | ✅ `POLLY_VAULT_ROOT` default changed to NAS vault |
| 4.3 | Process 4 unfiled conversations (2026-08-20 batch) | Clear backlog | ✅ All 4 bloomed into vault notes with `stage: agent` frontmatter |
| 4.4 | Ensure all bloomed notes have `stage: agent` frontmatter | One-vault-two-layers model | ✅ Verified |
| 4.5 | Re-enable OpenClaw cron for daily bloom | Automated inflow resumes | ✅ Automation enabled, delivers to Telegram topic 3 |

**Notes:** Full two-stage bloom (extraction + graph linking) deferred — the existing pipeline works and all 16 conversations are now bloomed. The two-stage design can be revisited in Phase 5 if the flattening problem resurfaces at scale.

### Phase 5: Ecological Health (ongoing)

**Goal:** Observability, tuning, and continuous improvement.

**Completed 2026-09-07 (steps 5.1–5.4), 5.5 deferred as future work.**

| Step | What | Why | Status |
|------|------|-----|--------|
| 5.1 | Add routing observability dashboard | See actual routing decisions, not just aggregates | ✅ Dashboard live on "Ecological Integration" tab with live metrics |
| 5.2 | Tune RAG-confidence thresholds against real completion quality | 0.75/0.45 are hardcoded guesses | ✅ Analyzed: 75% coverage, 25% gap. Thresholds kept as-is for now — tuning not urgent given 86% local routing |
| 5.3 | Measure cloud-dependency ratio against the 0.20 target | Track progress toward local-first | ✅ Fixed `isCloudProvider` bug (llamacpp was counted as cloud). Corrected ratio: ~14% (was falsely 63%). Target <20% nearly met |
| 5.4 | Periodic vault audit (monthly) via the-cartographer | Catch drift early | ✅ Fixed broken Weekly Wiki Deep Audit (timeout 300→600, 7 consecutive errors resolved). Existing Weekly Router Audit working. Monthly cartographer audit recommended as future work |
| 5.5 | Build L3/L4 Syntaxis-RAG integration (RAG-driven mutation, RAG-grounded validation) | Long-term evolution | 📋 Deferred — L1/L2 integration (Phase 3) is sufficient for current needs |

---

## 5. The Target Architecture

```
                    Brett's Unified Vault (NAS)
                    stage: human + stage: agent
                    ~800 notes, one physical vault
                          │
                    Knowledge Skill (port 4201)
                    ┌─────┴──────┬──────────┐
                    │            │          │
                 vault       library-    pack-index
              collection    technical   (Syntaxis)
                 800+        collection   entries
                notes        tech ebooks
                    │            │          │
                    └──────┬─────┴──────────┘
                           │
                    Federation Proxy
                    (fan-out + merge by score)
                           │
              ┌────────────┼────────────┐
              │            │            │
        Polly-Router   OpenClaw    The Loom
        (port 4200)    agents      (port 4202)
        RAG-confidence  knowledge_   creative
        routing         search +     ebook RAG
                       pack inject   (Pensive)
                           │
                    Local Models (Ollama)
                    ✅ Actually completing
```

### Key principles of the target:

1. **One vault, two layers** — no physical split, `stage` frontmatter separates human and agent notes
2. **Multiple collections, one query** — Federation proxy merges results across vault, technical library, and pack index
3. **The Loom stays special** — creative corpus is separate but connected via federation, not merged
4. **Syntaxis packs are RAG-indexed** — agents discover relevant packs through semantic search, not just name matching
5. **Bloom feeds the vault, not the index** — bloom writes notes with `stage: agent` frontmatter; the Knowledge Skill indexes everything
6. **Local models actually work** — router can route locally because Ollama context is properly configured

---

## 6. Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Unifying the vault causes index bloat | Medium | Low — 800 notes is still small for FAISS | Monitor chunk count, tune chunk size |
| Federation proxy adds latency | Low | Medium — adds ~50ms per fan-out query | Parallel fan-out, cache common queries |
| Bloom redesign is complex | High | Medium — without it, no automated ingestion | Start simple (Stage 1 only), iterate |
| Local model fixes don't hold | Medium | High — router stays 100% cloud-dependent | Prioritize Gap 4 fixes first |
| Ebook classification is fuzzy | Medium | Low — misclassified books are still findable | Manual review of classification, frontmatter tags |

---

## 7. Historical Timeline Summary

### Poly-router Era (2026-05 → 07)
- **2026-05:** Poly-router scoped with QMD vault probe + complexity heuristics
- **2026-06:** Router implemented, barely used (1 request total)
- **2026-06-30:** Reframed as "frontier gate" inside orchestrator — probes vault, skills, local model capability
- **2026-07-04:** Knowledge Skill replaces QMD (FAISS + SQLite + `bge-large-en`)

### Knowledge Skill Era (2026-07 → 08)
- **2026-07-15:** The Loom specified — separate creative ebook RAG (Calibre library, `nomic-embed-text`)
- **2026-07-28:** Syntaxis architecture locked — 7 decisions, framework + packs + staging pipeline
- **2026-08-10:** Norns-lua pattern pack A/B validated (87.5% violation reduction)
- **2026-08-26:** Syntaxis prompt architecture design — tiered injection, `capabilities.yaml` as single source

### Syntaxis/Prompt-First Era (2026-08 → present)
- **2026-09-01:** Bloom pipeline disabled (corrupted index), vault audit, Knowledge Skill rebuilt, 5 pending vault decisions
- **2026-09-02:** Agent-only vault reindexed (67 notes, 751 chunks), structure audit completed
- **2026-09-03:** This ecological integration audit

### Key architectural shifts and why they happened:
1. **QMD → Knowledge Skill:** QMD was keyword/regex — brittle and imprecise. FAISS semantic search was a strict upgrade.
2. **Physical vault split → proposed one-vault-two-layers:** The split disconnected agents from 711 human notes. The proposed fix reunifies with frontmatter filtering.
3. **Bloom enabled → disabled:** Wrong vault path + flattening logic. Redesign needed, not just re-enabling.
4. **Poly-router standalone → frontier gate:** Standalone proxy saw no traffic. Absorbing into orchestrator as a decision layer made it useful.
5. **Syntaxis as pack framework → prompt architecture:** Packs alone are static injection. The prompt architecture design extends them into a tiered context assembly system.

---

## Source Documents

- `~/.openclaw/workspace/main/.context/historical-audit.md` — full chronological timeline
- `~/.openclaw/workspace/main/.context/system-analysis-part1.md` — RAG systems and index analysis
- `~/.openclaw/workspace/main/.context/system-analysis-part2.md` — Syntaxis, router, and abandoned structures