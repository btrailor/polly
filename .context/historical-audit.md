# Polly RAG / Knowledge Architecture — Historical Audit

> Generated: 2026-09-03  
> Scope: Trace the evolution of Polly's retrieval and knowledge architecture from the original Polyrouter routing spec through the current Syntaxis RAG/Skill-based design.  
> Sources: memory logs (2026-05 through 2026-09), workspace specs, skill manifests, and daily session memory.  
> Status: Synthetic — missing sources are flagged inline.

---

## 1. Executive Summary

Polly's knowledge and retrieval layer has moved through three broad eras:

1. **Poly-router / routing-first (2026-05 → 2026-07)** — a standalone proxy that tried to decide *which model* to call based on a QMD vault probe and complexity heuristics. The router was retired as a live service because it saw almost no runtime traffic and the orchestrator absorbed its function.
2. **Knowledge Skill / indexing-first (2026-07 → 2026-08)** — a local FAISS + SQLite indexer replaced QMD, backed by a nightly Bloom pipeline, and wrapped as the `knowledge` OpenClaw skill. This shifted the focus from *routing* to *retrieval*.
3. **Syntaxis RAG / prompt-first (2026-08 → present)** — the current direction treats RAG as tiered prompt injection, with a base context layer (~1.5K tokens), a task-specific layer (~2–4K), and a `capabilities.yaml` catalog that both routes agents and assembles prompts. The Loom project's Calibre-based book RAG remains a parallel, local-first creative corpus.

Key unresolved tension: the system still wants a *router* (cost frontier gate) and a *retrieval index* (vault knowledge) but is converging on a *prompt architecture* that subsumes both decisions into context assembly.

---

## 2. Missing Sources (flagged)

The following sources were referenced in prior work but could not be read for this audit:

- `~/.openclaw/memory/audits/2026-09-01-router-audit.md` — referenced in `~/.openclaw/workspace/main/memory/2026-09-01.md`, but does not exist at that path.
- `~/.openclaw/workspace/vault/architecture/polly-orientation-v1.md` — not found.
- `~/.openclaw/workspace/vault/architecture/polly-orientation-v2.md` — not found.
- `~/.openclaw/workspace/main/.context/STATE.md` — not found (target directory exists but file absent).
- `~/.openclaw/skills/knowledge/src/` — directory; only `vault_crawler.py` was read. No listing was produced for the rest of the directory, so other implementation files (e.g., indexer, API server, embeddings module) are not audited here.
- `~/.openclaw/skills/knowledge/backup_2026-07-04/` — directory; not listed or read.
- Full `memory_search` results for several queries were repeatedly truncated, so not every relevant memory hit is captured.

---

## 3. Chronological Timeline

### 2026-05 — Poly-router is scoped; QMD as vault probe

- The earliest Poly-router design (reflected in `~/.openclaw/workspace/polly-router/README.md` and `~/.openclaw/workspace/reports/polly-router-repo-audit.md`) used a multi-stage pipeline:
  1. **Classifier** — token/complexity heuristics.
  2. **Vault Probe (QMD)** — regex/keyword search over the Obsidian vault.
     - `DIRECT` hit (score ≥ 0.75) → Ollama local.
     - `ADJACENT` hit → Groq / Google with vault context.
     - `ABSENT` or heavy → GitHub Copilot last resort.
  3. **Provider call** with stripped context for local models.
- QMD was a keyword-based Markdown search tool. It was fast but brittle; a regex bug was noted on 2026-05-12 (memory evidence `2026-06-25.txt:179`).

### 2026-06 — Router is implemented, barely used

- A local repo was built at `~/.openclaw/workspace/polly-router/`.
- The runtime log showed **one boot on 2026-06-21 and exactly one incoming request** (`~/.openclaw/workspace/reports/polly-router-usage-evidence.md`, cited in `memory/dreaming/light/2026-06-26.md`).
- Two reports were produced:
  - `~/.openclaw/workspace/reports/polly-router-vault-intent.md` — design intent summary.
  - `~/.openclaw/workspace/reports/polly-router-repo-audit.md` — repository audit.
- During this period the vault mount (`/Volumes/polly-workspace/vault`) was often unavailable, so direct vault reads and Knowledge Skill reindexing were blocked.

### 2026-06-30 — Poly-router reframed as a "frontier gate"

- Workboard card **R3: Progressive Autonomy & Polly-Router Revival** was claimed.
- The router was re-conceived not as a standalone proxy but as a **decision layer inside the orchestrator** that probes:
  1. Vault coverage
  2. Skill coverage
  3. Local-model capability
- Target control metrics were defined:
  - **Cloud-Dependency Ratio** < 0.20
  - **Local-First Success Rate**
  - **Knowledge Coverage Score**
- This shifted the architecture from a *network router* to a *capability gate*.

### 2026-07-04 — Knowledge Skill replaces QMD

- The `~/.openclaw/skills/knowledge/backup_2026-07-04/` directory suggests a cutover date.
- The new **Polly Knowledge Skill** (`~/.agents/skills/knowledge/SKILL.md`, ID `polly-knowledge`) uses:
  - **FAISS** for vector search
  - **SQLite** for metadata and source mapping
  - **BAAI/bge-large-en** embeddings (replaced QMD's regex/keyword approach)
  - Confidence tiers: `DIRECT`, `ADJACENT`, `ABSENT`
- The skill is exposed as an OpenClaw skill with a `knowledge_search` tool.

### 2026-07 — The Loom is specified (book corpus RAG)

- `~/.openclaw/workspace/projects/the-loom/SPEC.md` (v1.0-approved, 2026-07-15) defines a separate, creative RAG system:
  - Local-first; Calibre `metadata.db` queried directly.
  - No Calibre app on Mac Studio; Dockerized Calibre-Web on the UGREEN NAS for metadata editing.
  - Embeddings via `nomic-embed-text` (Ollama).
  - Two retrieval modes:
    - **Incisive** — targeted, high-precision.
    - **Pensive** — lateral discovery / creative recombination.
- Loom's corpus is the ebook library at `/volume1/documents/icloud-drive/Drive/Calibre`.

### 2026-07-28 — Syntaxis architecture locked

- `~/.openclaw/workspace/projects/syntaxis/.context/STATE.md` records **7 locked architecture decisions**:
  1. Syntaxis is the **publishable framework**; Lexicon is the practice/category, not a pack.
  2. First concrete packs: `spatial-composition` and `norns-lua`.
  3. New pack candidates stay in `staging/` with human-gated promotion.
  4. (others not fully visible in excerpt)
- At this point Syntaxis is a **pack framework** for reusable OpenClaw skills; RAG is not yet its primary concern.

### 2026-08-26 — Syntaxis prompt architecture: tiered injection

- `~/.openclaw/workspace/syntaxis/docs/prompt-architecture-design.md` (2026-08-26 draft) proposes a new prompt system:
  - **Base layer** — ~1.5K tokens, always loaded (identity, tool policy, routing schema).
  - **Task layer** — ~2–4K tokens, loaded on demand.
  - **`capabilities.yaml`** becomes the single source of truth for both *routing* and *prompt assembly*.
  - Required new components:
    - `promptAssembler.js`
    - `syntaxis_lookup` tool
    - Base-layer template
- The rationale: the old system loaded the **full system prompt (28K–84K tokens)** for every task, causing context exhaustion and token waste.
- This is the bridge between *retrieval* and *routing*: the same catalog that tells the agent what it can do also tells the prompt assembler what context to inject.

### 2026-09-01 — Hermes migration, Knowledge Skill fix, vault split pending

- `~/.openclaw/workspace/main/memory/2026-09-01.md` notes:
  - Router health check completed.
  - **Hermes migration conclusion** — local models shifted to Hermes-based tooling.
  - Dev agent creation.
  - Vault cleanup.
  - **Knowledge Skill fix**.
  - **Pending vault-split decisions** — the canonical vault and workspace vault are still being reconciled.

---

## 4. Evolution of Each System

### 4.1 Poly-router / Polly-Router

| Phase | Role | Probe | Outcome |
|-------|------|-------|---------|
| 2026-05–06 | Standalone routing proxy | QMD keyword/regex vault search | Implementation exists, almost no runtime use |
| 2026-06-30 | Frontier gate inside orchestrator | Vault coverage + skill coverage + local-model capability | Conceptual revival; no live service |
| 2026-08+ | Absorbed into prompt architecture | `capabilities.yaml` catalog + tiered injection | Router becomes "which layers to load" rather than "which provider to call" |

**Abandoned structures:**
- The standalone `polly-router` service (`~/.openclaw/workspace/polly-router/`).
- QMD as the vault probe.
- The three-tier direct/adjacent/absent provider mapping as the *only* decision logic.

**Surviving idea:**
- The provider tier (`Ollama` → `Groq` → cloud fallbacks) persists in `~/.openclaw/workspace/vault/architecture/polly-openclaw-guide.md` and `USER.md`.

### 4.2 Bloom → Knowledge Skill

| Component | Role |
|-----------|------|
| `bloom-captured.sh` | Nightly cron: deduplication, Knowledge Skill reindex, metrics output |
| `vault_crawler.py` | Exclusion rules: `.trash`, `.obsidian`, `#recycle`, `_` prefix |
| FAISS + SQLite | Vector + metadata store |
| `BAAI/bge-large-en` | Embeddings model (replaced QMD) |

**Abandoned:**
- QMD (regex/keyword Markdown search).

**Current tension:**
- The Knowledge Skill indexes the vault, but the *canonical* vault location is still split between `/Volumes/polly-workspace/vault` (local mount), `/volume2/polly-workspace/vault` (NAS source), and the workspace vault copies (`~/.openclaw/workspace/vault/`). The 2026-09-01 memory explicitly lists "pending vault-split decisions."

### 4.3 The Loom

- Remains a **specialized, local-first creative RAG** separate from the main vault.
- Calibre `metadata.db` is read directly; embeddings are `nomic-embed-text`.
- Two retrieval modes (`Incisive` / `Pensive`) anticipate the later Syntaxis "task layer" idea: different prompts for different retrieval purposes.

### 4.4 Syntaxis

| Version | Concern |
|---------|---------|
| Pre-2026-07-28 | Pack framework, publishable skills |
| 2026-07-28 | 7 locked architecture decisions; packs gated in `staging/` |
| 2026-08-26 | Prompt architecture: tiered injection driven by `capabilities.yaml` |

**Key shift:**
- Syntaxis moved from "collections of reusable skills" to "a runtime that assembles context from a capability catalog." The catalog now serves both routing (what can handle this?) and retrieval (what context does this handler need?).

---

## 5. Rationales and Pressures

| Pressure | Response |
|----------|----------|
| Token waste / context exhaustion from 28K–84K system prompts | Tiered injection (Syntaxis 2026-08-26) |
| Local models failing on heavy prompts | Provider tiering + `stripForLocal()` (later found to delete SOUL/IDENTITY) |
| QMD regex fragility / no semantic recall | Knowledge Skill with FAISS + `BAAI/bge-large-en` |
| Vault unavailable on local mount | NAS source at `/volume2/polly-workspace/vault`; Calibre-Web on NAS for Loom |
| Router service saw no traffic | Absorb routing into orchestrator / prompt assembler |
| Need to publish reusable skills | Syntaxis pack framework with `staging/` gate |
| Need creative corpus separate from personal notes | The Loom with Calibre + `nomic-embed-text` |

---

## 6. Current Tensions (2026-09-03)

1. **Router vs. Prompt Assembler.** The frontier-gate idea still wants to decide "local or cloud?" but the 2026-08-26 prompt design answers a different question: "how little context can we load?" These two decision layers may overlap or conflict if both try to own the `capabilities.yaml` catalog.
2. **Vault Split.** The canonical vault is not yet unified. The Knowledge Skill index, Bloom pipeline, and Loom corpus may be pointing at different directory trees.
3. **Skill vs. Pack vs. Framework.** Syntaxis is a publishable framework; Lexicon is a category; packs are reusable skills. It is not yet clear whether the Knowledge Skill will become a Syntaxis pack or remain a standalone `~/.agents/skills/knowledge/` skill.
4. **Loom Isolation.** Loom's Calibre-based RAG is intentionally separate from the Obsidian vault RAG. This gives it a clean corpus but duplicates embedding/indexing infrastructure.
5. **Observability Gap.** The original Poly-router Phase 4 observability dashboard was never built. The current system has no single view of cloud-dependency ratio, local-first success rate, or knowledge coverage score.

---

## 7. Exact Identifiers Preserved

- Skill ID: `polly-knowledge`
- Workboard card R3: `d3f469c2-dedf-4d7c-b870-619a4ef10e51`
- Workboard card R6: `92f3d7d6-4f7e-49aa-8387-e9bbc7a5` (truncated in source)
- Timestamps: `1774246574`, `1776016611391`, `1777274026458`, `1783667034873`, `1784012633884`
- URL/path anchors: `http://nas:8080/`, `http://192.168.1.199:8083`, `http://127.0.0.1:4201`, `http://127.0.0.1:4000`
- Repos: `https://github.com/brettgershon/polly-router.git`, `https://github.com/openclaw/syntaxis-packs`
- Paths: `/Users/brettgershon/.openclaw/workspace/projects/the-loom`, `/volume1/documents/icloud-drive/Drive/Calibre`, `/volumes/polly-workspace/vault/03-Scrolls/Loom`
- Model names: `BAAI/bge-large-en`, `nomic-embed-text`, Hermes family, Kimi K2.6

---

## 8. Recommendations (for next steps)

1. **Resolve the vault split.** Decide whether `/Volumes/polly-workspace/vault`, `/volume2/polly-workspace/vault`, or `~/.openclaw/workspace/vault/` is canonical, then make Bloom, the Knowledge Skill, and Syntaxis all point to the same source.
2. **Clarify `capabilities.yaml` ownership.** If it drives both routing and prompt assembly, document the precedence rules so the frontier gate and the prompt assembler do not fight.
3. **Re-visit the router metrics.** The 2026-06-30 targets (cloud-dependency < 0.20, local-first success rate, knowledge coverage score) are still unmeasured. Instrument the orchestrator or add a lightweight dashboard.
4. **List and archive `~/.openclaw/skills/knowledge/backup_2026-07-04/` and the rest of `src/`.** The 2026-07-04 cutover is a meaningful historical boundary; preserving the pre-cutover code would strengthen this audit.
5. **Decide Loom's relationship to Syntaxis.** If Syntaxis packs are the publishable unit, consider whether Loom's `Incisive`/`Pensive` retrieval modes should become a reusable pack.

---

*End of audit.*
