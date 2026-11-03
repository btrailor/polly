# Frontier Gate: Progressive Autonomy Architecture

> **Status:** R3 deliverable — architecture document + sprint plan
> **Date:** 2026-07-12
> **Supersedes:** `2026-07-02-overnight-architecture.md` (reframed, not replaced)
> **Parent card:** `89690c71-743e-4400-95e2-7f955b4d76b6`
> **This card:** `d3f469c2-dedf-4d7c-b870-619a4ef10e51`

---

## 1. Core Thesis

**The frontier gate is the routing decision.** Every incoming request passes through a gate that decides: *can local knowledge and local models handle this, or must we escalate to the frontier (cloud)?*

The goal is not to avoid cloud — it's to **make cloud escalation a signal, not a habit**. Each time the gate opens (cloud handles something local couldn't), the system learns: it captures the answer, the reasoning, and the context gap that forced the escalation. Over time, the gate opens less and less for the same type of request, because the vault has grown to cover it.

This is **progressive autonomy**: the system starts dependent on cloud for most things, and progressively becomes locally autonomous as knowledge accumulates through use.

## 2. What Already Exists

Polly-router (`polly-router/src/`, 1,733 lines, running on `127.0.0.1:4200`) already implements the mechanical substrate:

| Component | File | What it does |
|-----------|------|-------------|
| Vault probe | `vault.ts` (211 lines) | Queries Knowledge Skill → QMD fallback, returns `DIRECT`/`ADJACENT`/`ABSENT` with score and chunks |
| Complexity classifier | `classifier.ts` (37 lines) | Regex-based LIGHT/MEDIUM/HEAVY classification of last user message |
| Provider chain | `router.ts` (168 lines) | Builds ordered fallback chain based on complexity, vault confidence, and budget |
| Contract translation | `contractTranslation.ts` (301 lines) | Pure-function tool-surface reduction and system-prompt rewrite for local models (7 invariants) |
| Budget tracker | `budget.ts` (79 lines) | Rolling 24h per-provider request counts, skips exhausted free tiers |
| Cost estimator | `cost.ts` (21 lines) | Per-provider input/output cost rates |
| Injector | `injector.ts` (40 lines) | Appends vault chunks as a system message before first user turn |
| Server | `server.ts` (437 lines) | HTTP server, SSE streaming, request logging, /status endpoint |
| Config | `config.ts` (129 lines) | Provider definitions, Ollama models, Knowledge Skill + QMD endpoints |

**Runtime status:** `{"status":"ok","uptime":80902,"totalRequests":0}` — alive but untested in production. Zero requests processed.

**Launch agent:** `com.brett.polly-router.plist` → `node dist/server.js`, KeepAlive on crash, logs to `~/.openclaw/logs/polly-router.{log,err.log}`.

## 3. The Gap: Policy, Not Plumbing

The router can already:
- Probe the vault for relevant knowledge
- Classify request complexity
- Build a provider chain (local → free cloud → paid cloud)
- Translate tool contracts for local models
- Track budget and costs

**What it cannot do yet:**

1. **Frontier-gate policy** — The current routing logic in `router.ts` uses complexity + vault confidence to pick a chain, but doesn't distinguish "local knowledge covers this" from "local model can handle this." The decision is capability-based, not knowledge-based.
2. **Knowledge capture** — When cloud answers something the vault couldn't, nothing happens. The answer streams to the client and is lost. No feedback loop.
3. **Skill coverage assessment** — The vault probe checks *content* coverage (does the vault have relevant text?), not *skill* coverage (does the vault have a procedure for this type of task?).
4. **Metrics** — No dashboard, no tracking of cloud-dependency ratio, local-first success rate, or knowledge coverage growth over time.
5. **Persona reliability mapping** — No data connecting routing decisions to agent persona outcomes (did the local model actually complete the task, or did it fail and need cloud retry?).

## 4. Frontier Gate Specification

### 4.1 Decision Flow

```
Incoming Request
      │
      ▼
┌─────────────────┐
│  Extract Query  │  ← getLastUserText() (exists)
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  Probe Vault    │  ← probeVault() (exists)
│  (Knowledge     │
│   Skill + QMD)  │
└──────┬──────────┘
       │
       ▼
┌─────────────────────────────┐
│  CLASSIFY COVERAGE          │  ← NEW: coverageClassifier
│                             │
│  DIRECT + LIGHT   → LOCAL   │
│  DIRECT + MEDIUM  → LOCAL   │
│  DIRECT + HEAVY   → LOCAL*  │  (* if local model fits context window)
│  ADJACENT + LIGHT  → LOCAL  │
│  ADJACENT + MEDIUM  → LOCAL* │  (* with vault context injected)
│  ADJACENT + HEAVY   → CLOUD │
│  ABSENT + LIGHT  → LOCAL    │  (simple enough to handle without vault)
│  ABSENT + MEDIUM → CLOUD    │  (knowledge gap + moderate complexity)
│  ABSENT + HEAVY  → CLOUD    │  (knowledge gap + high complexity)
└──────┬──────────────────────┘
       │
       ▼
┌─────────────────┐
│  DISPATCH       │  ← buildChain() (exists, needs policy update)
│  (local chain   │
│   or cloud)     │
└──────┬──────────┘
       │
       ▼
┌─────────────────────────────┐
│  IF CLOUD: CAPTURE          │  ← NEW: knowledgeCapture
│                             │
│  After cloud response:     │
│  1. Extract Q&A pair        │
│  2. Classify as knowledge   │
│     or procedure            │
│  3. Write to vault (raw)    │
│  4. Queue for blooming      │
│  5. Log coverage gap        │
└─────────────────────────────┘
```

### 4.2 Coverage vs. Complexity Matrix

The current `classifyComplexity()` and `probeVault()` produce two independent signals. The frontier gate combines them:

| Vault \ Complexity | LIGHT | MEDIUM | HEAVY |
|---|---|---|---|
| **DIRECT** | LOCAL | LOCAL | LOCAL (if context fits) |
| **ADJACENT** | LOCAL | LOCAL+CTX | CLOUD |
| **ABSENT** | LOCAL | CLOUD | CLOUD |

Where:
- **LOCAL** = Ollama free-tier local models
- **LOCAL+CTX** = Ollama with vault context injected via `injectVaultContext()`
- **CLOUD** = Free cloud first (Groq/Cerebras/Google/Mistral/OpenRouter), paid cloud last (Copilot)

### 4.3 Knowledge Capture Pipeline

When the gate routes to cloud (vault = ABSENT or ADJACENT+HEAVY), the response triggers a capture:

```
Cloud Response
      │
      ▼
┌──────────────────────┐
│  Response Interceptor │  ← NEW: middleware in server.ts
│  (buffers cloud      │
│   streaming response) │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│  Q&A Extractor        │  ← NEW: capture.ts
│                      │
│  Input:  query +     │
│          cloud answer │
│  Output: {           │
│    query,            │
│    answer_summary,   │
│    full_response,    │
│    timestamp,        │
│    provider,         │
│    vault_gap: "ABSENT"|"ADJACENT", │
│    complexity: "MEDIUM"|"HEAVY"     │
│  }                  │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│  Vault Writer         │  ← NEW: vaultWriter.ts
│                      │
│  Writes to:           │
│  vault/20-Active/    │
│    captured/          │
│    YYYY-MM-DD-        │
│    {slug}.md          │
│                      │
│  Frontmatter:         │
│    bloom: raw-ingest  │
│    source: polly-router│
│    captured_at: ISO   │
│    provider: groq     │
│    vault_gap: ABSENT  │
│    complexity: MEDIUM │
└──────────────────────┘
```

Captured notes enter the standard Bloom Pipeline (`raw-ingest` → `archived` with `bloomed: YYYY-MM-DD`). They are indexed by Knowledge Skill on the next index rebuild, closing the loop: the next time a similar query arrives, the vault probe returns DIRECT, and the gate stays local.

### 4.4 Skill Coverage Assessment

Beyond content coverage (does the vault have text about this?), we need **skill coverage** (does the vault have a procedure for this?).

This maps to the existing Skill Workshop infrastructure. A skill is a durable, repeatable procedure. The vault probe should be extended to also query the skill index:

```typescript
// NEW: skillCoverage.ts
interface SkillSignal {
  hasSkill: boolean;
  skillName?: string;
  skillPath?: string;
  confidence: number;
}

async function probeSkillCoverage(
  query: string,
  skillIndexUrl: string
): Promise<SkillSignal>;
```

When `vault.confidence = ABSENT` but `skillCoverage.hasSkill = true`, the gate can route to LOCAL with the skill's procedure injected as context — the local model doesn't need domain knowledge, it needs the procedure, and the skill provides it.

## 5. Self-Learning Knowledge Gap Skill

### 5.1 What It Is

The Self-Learning Knowledge Gap Skill is the meta-procedure that orchestrates the capture pipeline. It's not a single function — it's a **skill** in the OpenClaw sense: a durable, repeatable procedure that runs after every cloud-routed request.

### 5.2 Specification

**Trigger:** Post-cloud-response (asynchronous, non-blocking — the client already has their answer).

**Steps:**
1. **Extract** the query and cloud answer from the request log.
2. **Classify** the gap: was it a *knowledge* gap (vault had no relevant content) or a *capability* gap (vault had content but local model couldn't handle the complexity)?
3. **If knowledge gap:** Write a captured note to `vault/20-Active/captured/` with frontmatter tagging it as `raw-ingest`.
4. **If capability gap:** Log to `system/capability-gaps.jsonl` for later model evaluation (this informs which local models need upgrading, not vault growth).
5. **Queue for blooming:** The captured note enters the Bloom Pipeline. A weekly (or nightly) job reviews `raw-ingest` notes, blooms them into proper domain notes, and triggers a Knowledge Skill reindex.

### 5.3 Implementation Sketch

```
polly-router/src/
  capture.ts          ← NEW: Q&A extraction + classification
  vaultWriter.ts      ← NEW: writes captured notes to vault
  skillCoverage.ts    ← NEW: skill index probe
  metrics.ts          ← NEW: metrics recording + /metrics endpoint
  router.ts           ← UPDATE: frontier-gate policy (coverage matrix)
  server.ts           ← UPDATE: post-response capture hook
  types.ts            ← UPDATE: SkillSignal, CaptureRecord, Metrics types
```

## 6. Metrics

### 6.1 Definitions

| Metric | Definition | Target |
|--------|------------|--------|
| **Cloud-dependency ratio** | `cloud_requests / total_requests` (rolling 7d) | ↓ over time |
| **Local-first success rate** | `local_completed / local_dispatched` (no cloud retry needed) | ↑ over time |
| **Knowledge coverage score** | `vault_direct + vault_adjacent / total_requests` | ↑ over time |
| **Coverage gap rate** | `vault_absent / total_requests` | ↓ over time |
| **Capture rate** | `captured_notes / cloud_requests` | ≥ 80% |
| **Bloom lag** | `raw_ingest_count` (pending bloom) | < 20 |

### 6.2 Implementation

Metrics are recorded in `metrics.ts` as a rolling JSONL log at `system/polly-metrics.jsonl`. The `/status` endpoint is extended to include current metric snapshots.

```typescript
// metrics.ts
interface MetricEvent {
  ts: string;
  type: 'routing_decision' | 'capture' | 'bloom';
  // routing_decision: { provider, vault_confidence, complexity, local_or_cloud }
  // capture: { query_hash, gap_type, vault_path }
  // bloom: { raw_count, bloomed_count }
}
```

## 7. Knowledge Graph Natural Growth

### 7.1 The Problem

The vault currently grows through manual writes and scheduled blooming. It doesn't grow through *use*. Every cloud-routed request is a learning opportunity that's currently wasted.

### 7.2 The Mechanism

1. **Capture** (§4.3): Cloud answers are written to `vault/20-Active/captured/`.
2. **Nightly bloom**: A cron job (or overnight agent) reviews `raw-ingest` notes, extracts key knowledge, and creates proper domain notes in the appropriate `01-Sigils` through `05-Grids` folders.
3. **Reindex**: After blooming, Knowledge Skill reindexes. The next similar query hits `DIRECT` instead of `ABSENT`.
4. **Linking**: Bloomed notes are linked to related existing notes using the vault's standard `[[wikilink]]` convention, growing the graph organically.

### 7.3 Growth Constraints

- **Quality gate**: Captured notes are raw; only bloomed notes enter the indexed corpus. This prevents garbage-in from degrading retrieval quality.
- **Deduplication**: The bloom step checks for existing notes on the same topic and merges rather than creating duplicates.
- **Human review**: Brett can review captured notes before blooming (optional — the system can also operate fully autonomously).

## 8. Persona Reliability Connection

### 8.1 The Loop

Routing decisions affect agent persona reliability. If the gate routes to a local model that lacks the capability to complete a task, the agent fails, and the user loses trust in that persona.

The feedback loop:

1. **Route decision** → local or cloud
2. **Agent execution** → success or failure
3. **Reliability record** → per-persona, per-task-type success rate
4. **Policy adjustment** → if a persona fails repeatedly on a task type, the gate biases toward cloud for that combination

### 8.2 Implementation

This requires:
- A **persona reliability store** (`system/persona-reliability.jsonl`) that logs `{persona, task_type, provider, success}`.
- A **policy adjuster** in `router.ts` that reads recent reliability data and adjusts the chain when a persona has a poor track record on a task type.

This is a **Phase 2** deliverable — it depends on the base metrics (Phase 1) being in place first.

## 9. Sprint Plan

### Phase 1: Frontier Gate (2 weeks)

| Card | Title | Scope | Files |
|------|-------|-------|-------|
| **R3-A** | Frontier-gate routing policy | Replace current complexity-only chain selection with coverage matrix (§4.2) | `router.ts`, `types.ts` |
| **R3-B** | Knowledge capture pipeline | Post-response interceptor + Q&A extractor + vault writer (§4.3) | `capture.ts`, `vaultWriter.ts`, `server.ts` |
| **R3-C** | Metrics recording + /metrics endpoint | Rolling JSONL log + metric snapshots on /status (§6) | `metrics.ts`, `server.ts` |

### Phase 2: Self-Learning (2 weeks)

| Card | Title | Scope | Files |
|------|-------|-------|-------|
| **R3-D** | Skill coverage probe | Query skill index, integrate into gate decision (§4.4) | `skillCoverage.ts`, `router.ts` |
| **R3-E** | Nightly bloom job for captured notes | Cron job that blooms `raw-ingest` → domain notes, triggers reindex | `scripts/crons/bloom-captured.sh` |
| **R3-F** | Persona reliability feedback loop | Per-persona success tracking + policy adjustment (§8) | `reliability.ts`, `router.ts` |

### Phase 3: Dashboard & Polish (1 week)

| Card | Title | Scope |
|------|-------|-------|
| **R3-G** | Metrics dashboard | `/metrics` endpoint with time-series JSON for cloud-dependency ratio, local-first success rate, knowledge coverage score |
| **R3-H** | Integration tests | End-to-end: send request → gate decision → local or cloud → capture → vault → reindex → next request hits local |

### Sequencing

```
R3-A ──→ R3-B ──→ R3-C
              │
              ▼
         R3-E (nightly bloom)
              │
         R3-D ──→ R3-F ──→ R3-G ──→ R3-H
```

R3-A is the critical path — it's the actual frontier gate. Everything else builds on it.

## 10. What Changed From the Previous Architecture

The `2026-07-02-overnight-architecture.md` framed progressive autonomy as an overnight concern — agents running while Brett sleeps, building knowledge for the next day.

**This document reframes it as a per-request concern.** The frontier gate runs on every request, not just overnight. Knowledge capture happens in real-time, not in a batch job. The vault grows through use, not just through scheduled agent runs.

The overnight architecture isn't wrong — it's one execution context. The frontier gate is the policy; overnight agents are one way to exercise it. The nightly bloom job (R3-E) is the bridge: it processes what the gate captured during the day.

## 11. What Remains

- **Implementation:** All 8 cards (R3-A through R3-H) need to be created as workboard cards and linked to this one.
- **Testing:** The router has processed zero requests. Before implementing the gate, we need a basic integration test that sends a real request through the router and verifies the response.
- **Config:** The router's `config.json` needs to be updated with the current Knowledge Skill endpoint (it may still point at the old QMD-only config).
- **Wire-up:** Nothing currently sends traffic to `127.0.0.1:4200`. The router needs to be wired into OpenClaw's provider chain, or used as a proxy by agents.

## 12. References

- **Existing codebase:** `polly-router/src/` (1,733 lines, 15 files)
- **Previous architecture:** `projects/polly/research/2026-07-02-overnight-architecture.md`
- **Router spec:** `projects/polly/POLLY_ROUTER_SPEC.md`
- **Implementation cards (prior):** `projects/polly/research/2026-07-01-implementation-cards.md`
- **Week 1 synthesis:** `projects/polly/research/2026-07-01-week1-synthesis.md`
- **Subagent reliability report:** `polly-router/SUBAGENT_RELIABILITY_REPORT.md`
- **Contract translation invariants:** `polly-router/src/contractTranslation.ts` (I1–I7)
- **Vault probe thresholds:** `polly-router/src/vault.ts` (`KS_DIRECT_THRESHOLD = 0.75`, `KS_ADJACENT_THRESHOLD = 0.45`)
- **Complexity patterns:** `polly-router/src/classifier.ts` (HEAVY_PATTERNS, LIGHT_PATTERNS)
- **Launch agent:** `polly-router/com.brett.polly-router.plist`
- **Knowledge Skill (live):** Phase 0 complete — vault + wiki indexed, FAISS rebuilt, API serving
- **Bloom Pipeline:** `VAULT_CONVENTIONS.md` at vault root (`raw-ingest` → `archived` with `bloomed: YYYY-MM-DD`)