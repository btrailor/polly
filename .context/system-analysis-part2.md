# System Analysis Part 2: Syntaxis, Polly-Router & Abandoned Systems

**Date:** 2026-09-03
**Scope:** Separate what is built and running from what is spec'd or abandoned.

---

## 1. Syntaxis Current State

### What is real and built

Syntaxis is an **active, publishable framework** under `~/.openclaw/workspace/projects/syntaxis/`. Two concrete packs are live:

| Pack | Type | Location | Status |
|------|------|----------|--------|
| `spatial-composition` | technique pack | `packs/spatial-composition/` | Live, 13 canonical moves; staging pipeline operational |
| `norns-lua` | pattern pack | `packs/norns-lua/` | Live, 5 pattern entries; A/B validated (87.5% violation reduction) |

The reference runtime exists:

- `runtime/js/syntaxis-runtime.js` — loads manifests, resolves modules, exposes `load/list/inject/apply/batch/mutate/score`
- `runtime/js/contextBudget.js` + tests — context-budget arithmetic prototype
- `runtime/js/scaffolds.test.js` — scaffold test skeleton

The **correction / staging pipeline** is operational:

- `scripts/stage-and-review.js` generates deterministic candidates
- `scripts/promote-reviewed.js` promotes human-approved candidates
- `scripts/scan-do-not-violations.js` auto-extracts failure signals from session transcripts (17 TP / 0 FP verified)
- Weekly cron `Repertoire Growth` runs Mondays 9am ET

### What is in backlog

The STATE.md lists five backlog parent cards that gate **SPEC v2** synthesis:

1. **Codemap prototype** (`0308a812`) — compact injectable codebase summary
2. **Pre-validation hooks** (`0ea0d719`) — deterministic lint/type/import check loop
3. **Confidence scoring** (`d24fac78`) — structural quality signal for model output
4. **Scaffolds** (`d22738d3`) — domain-specific project templates
5. **Context budgets** (`15be744d`) — per-domain token allocation

Only the **codemap** prototype has significant early work, and it lives in a *different* directory (see §4).

### What is aspirational

- **Skill-bundle packs** distributing through the Skill Workshop — listed as `(future)` in SPEC §3.1
- **Composite packs** mixing pattern/technique/skill-bundle types — `(future)`
- **Language-agnostic runtimes beyond JS** — design goal, no second runtime implemented
- **Auto-extracted hypotheses fed through correction/inbox loop before promotion** — partially built, not fully closed

### Verdict

Syntaxis is **real and momentum is high** for the pack/staging/runtime core. The full six-tool suite is **~1.5 tools built** (packs + partial codemap + context-budget prototype) and **4.5 tools spec'd but not operational**.

---

## 2. Syntaxis-RAG Integration Assessment

### The stated claim vs. the implementation

The user asks whether Syntaxis "actually queries the Knowledge Skill RAG" or whether that integration is aspirational. The answer is nuanced:

- **Syntaxis itself does not query the RAG.** The framework is deterministic and token-free at consumption time. Packs are JSON/markdown modules loaded by a local runtime. There is no `fetch` to `localhost:4201` inside `syntaxis-runtime.js`.
- **Polly-Router queries the RAG on Syntaxis's behalf.** When an agent uses a Syntaxis pack, the request is routed through `polly-router/auto`, which calls the Knowledge Skill (`vault.ts`) and may inject vault chunks or skill procedures into the prompt.

So the RAG integration is **indirect and advisory**, not intrinsic to Syntaxis.

### Evidence from the code

`~/.openclaw/workspace/polly-router/src/vault.ts`:

```typescript
const KS_DIRECT_THRESHOLD = 0.75;
const KS_ADJACENT_THRESHOLD = 0.45;
// ...
const res = await fetch(`${baseUrl}/search`, {
  method: 'POST',
  body: JSON.stringify({ query: query.slice(0, 500), top_k: 10, include_adjacent: true }),
});
```

`~/.openclaw/workspace/polly-router/src/router.ts`:

```typescript
export function decideTarget(complexity, vault, contextFits, skill) {
  // Skill coverage can fill a vault gap: ABSENT knowledge → ADJACENT if a skill matches
  const effectiveVault = vault.confidence === 'ABSENT' && skill.hasSkill ? 'ADJACENT' : vault.confidence;
  switch (effectiveVault) {
    case 'DIRECT': return contextFits ? 'LOCAL' : 'CLOUD';
    case 'ADJACENT':
      if (complexity === 'LIGHT') return contextFits ? 'LOCAL' : 'CLOUD';
      if (complexity === 'MEDIUM') return contextFits ? 'LOCAL+CTX' : 'CLOUD';
      return 'CLOUD';
    case 'ABSENT':
    default:
      if (complexity === 'LIGHT') return contextFits ? 'LOCAL' : 'CLOUD';
      return 'CLOUD';
  }
}
```

The router therefore uses vault confidence as a routing signal, and it can fall back to a matching **skill procedure** when the vault is `ABSENT`.

### What true Syntaxis-RAG integration would look like concretely

"True" integration could mean several levels:

| Level | Description | Current status |
|-------|-------------|----------------|
| **L0 — Indirect** | Router probes RAG; packs are static deterministic files | ✅ This is what exists |
| **L1 — Pack-aware RAG** | Knowledge Skill returns not just chunks but *which Syntaxis packs/skills are relevant* | Partial (`skill.hasSkill` check exists, but no semantic pack index) |
| **L2 — Dynamic pack assembly** | RAG retrieves domain chunks, then the runtime assembles a *context-specific subset* of pack entries on the fly (not the whole pack) | Not implemented |
| **L3 — RAG-driven mutation** | Auto-extraction uses RAG to find related existing entries before mutating new candidates | Not implemented |
| **L4 — RAG-grounded validation** | Pre-validation hooks / confidence scorer consult the vault for ground-truth API signatures | Not implemented |

A concrete L2 implementation would require:

1. A `pack-index` in the Knowledge Skill (or a small FAISS index per pack) mapping entries to domain embeddings.
2. A `runtime.select(query)` API that scores entries against the query and returns only the top-k matching ones, with a token budget.
3. Pack manifests exposing `tags`, `domain`, and `embedding` metadata per entry.
4. OpenClaw wiring so the router or agent can call `runtime.select()` before building the dispatch body.

**Verdict:** RAG-integration is **advisory and router-mediated**, not a native Syntaxis capability. The aspirational statement in the project description is better understood as a *Polly ecosystem* feature than a Syntaxis feature.

---

## 3. Polly-Router Assessment

### Current state

Polly-Router is **running and reachable**:

- Process: `/opt/homebrew/opt/node/bin/node /Users/brettgershon/.openclaw/workspace/polly-router/dist/server.js`
- Port: `4200`
- OpenClaw config: `~/.openclaw/openclaw.json` registers `"polly-router/auto"` as a model alias with `baseUrl: http://127.0.0.1:4200/v1`
- Canonical source: `~/.openclaw/workspace/polly-router/` (active git repo, last config update 2026-08-19)
- Legacy wrapper: `~/.openclaw/workspace/projects/polly-router/` is a stale project-context wrapper pointing back to the canonical source

### What the router actually does

The router implements **both** complexity-based and RAG-confidence routing:

1. **`classifier.ts`** scores complexity as LIGHT/MEDIUM/HEAVY using token count + keyword heuristics.
2. **`vault.ts`** probes the Knowledge Skill at `localhost:4201/search` and returns `DIRECT/ADJACENT/ABSENT` with top chunks.
3. **`router.ts`** combines complexity + vault confidence + skill coverage + context-fit to decide `LOCAL / LOCAL+CTX / CLOUD`.
4. Provider chain executes Ollama → cloud fallbacks, with budget checks and reliability guards.

### RAG-confidence routing gap

The architecture is **implemented in code** but has **operational gaps**:

| Gap | Evidence | Impact |
|-----|----------|--------|
| Local models failing | Router health: `local_completed: 0`, `local_first_success_rate: 0`, `cloud_requests: 96` | RAG says "route locally," but local inference isn't completing, so everything falls through to cloud |
| Context-adequacy false | Reliability diagnostics: all configured Ollama models report `effective num_ctx=unknown`, `contextAdequate: false` | `contextFits` decisions may be unreliable |
| llama.cpp endpoints down | `qwen2.5-coder:32b @ :4210 unreachable`, `muse-glimmer-30b @ :4211 unreachable` | Planned local heavy tier is unavailable |
| Skill coverage index unclear | `skill.hasSkill` logic exists, but no clear index of which skills cover which domains | ADJACENT/ABSENT + skill routing is heuristic, not measured |
| QMD fallback still configured | `config.json` still defines `qmd: { baseUrl: "http://localhost:8181" }` despite QMD being retired 2026-07-04 | Dead config path; Knowledge Skill is primary |

### Health metrics from `/health`

```json
{
  "totalRequests": 22,
  "cloud_dependency_ratio": 1,
  "vault_direct": 94,
  "vault_adjacent": 0,
  "vault_absent": 2,
  "knowledge_coverage_score": 0.979,
  "coverage_gap_rate": 0.021,
  "captured_notes": 1,
  "capture_rate": 0.010
}
```

Interpretation: the vault almost always returns `DIRECT` confidence, but the system still depends 100% on cloud providers because local execution is failing. The RAG-confidence routing is **real but not yet operationally dominant**.

### What it would take to wire Knowledge Skill confidence tiers fully

Most of the wiring already exists. Remaining work:

1. **Fix local inference reliability** — ensure Ollama/llama.cpp report adequate context windows and actually complete requests.
2. **Remove QMD fallback config** — clean up `config.json` and `vault.ts` to rely solely on Knowledge Skill.
3. **Validate skill coverage index** — confirm `skill.hasSkill` mapping is accurate; consider indexing skills by domain embedding rather than name matching.
4. **Add observability** — log actual routing decisions (complexity + vault confidence → target → final provider) so the 100% cloud-dependency can be diagnosed.
5. **Tune thresholds** — the 0.75/0.45 thresholds are hardcoded; validate against real completion quality.

**Verdict:** Polly-Router is **built and running**, RAG-confidence routing is **implemented**, but it is currently **subordinate to provider availability bugs** rather than driving the system.

---

## 4. Abandoned Structures Inventory

### Stale / superseded directories

| Path | What it was | Status | Salvageability |
|------|-------------|--------|----------------|
| `~/.openclaw/workspace/syntaxis/` | Early codemap prototype + prompt-architecture reports | **Stale earlier iteration** | **Salvageable** — codemap work was merged into the new canonical project; reports from Aug 2026 may still reference useful smoke-test findings |
| `~/.openclaw/workspace/projects/syntaxis/` | Canonical Syntaxis framework | **Active** | N/A |
| `~/.openclaw/workspace/projects/polly-router/` | Legacy project wrapper for Polly Router | **Stale wrapper** | **Dead** — README explicitly says canonical source is `~/.openclaw/workspace/polly-router/`; this directory has not been touched since July 2026 |
| `~/.openclaw/workspace/projects/polly/.context/loom-survey.md` | Loom creative-writing engine survey | **Active reference** | N/A |

### Other project directories under `~/.openclaw/workspace/projects/`

From directory listing, the following appear **abandoned or semi-built** (no recent STATE updates, tiny contexts, or empty):

| Project | Last meaningful activity | Evidence | Verdict |
|---------|--------------------------|----------|---------|
| `20-Active/` | unknown | No `.context` at all | Empty bucket / possibly deprecated |
| `bloom-pipeline/` | unknown | No `.context` | Likely **dead** or merged elsewhere |
| `btrailor-website/` | 2026-06-25 | Small STATE.md, no recent edits | **Semi-built / dormant** |
| `community-center/` | 2026-06-25 | Small STATE.md | **Semi-built / dormant** |
| `design-engines-expansion/` | 2026-06-28 | Only `CONTINUATION.md` | **Dead** — spun up, never filled |
| `emu-coordinator-tutoring/` | 2026-08-11 | Empty `.context` | **Abandoned** — workspace created, no content |
| `emu-trio-sss/` | 2026-06-25 | Minimal context | **Dormant** |
| `job-applications/` | 2026-06-25 | Minimal context | **Dormant** |
| `journey-of-faith/` | 2026-06-25 | Minimal context | **Dormant** |
| `karate-tournaments/` | 2026-07-26 | Some content but no recent STATE | **Semi-built** |
| `kenpo-practice/` | 2026-06-29 | Minimal context | **Dormant** |
| `mac-ram-optimizer/` | 2026-07-16 | Minimal context | **Dormant** |
| `organize-everything/` | 2026-07-01 | Minimal context | **Dormant** |
| `output-engines/` | 2026-08-02 | Only `.context`, no STATE content visible | **Semi-built** |
| `polly-api-worker/` | 2026-06-25 | Minimal context | **Likely dead** — superseded by router/agent model |
| `riven/` | 2026-06-25 | Minimal context | **Dormant** |
| `sefirot-encoding/` | 2026-06-30 | Minimal context | **Dormant** |
| `social-media/` | 2026-06-27 | Minimal context | **Dormant** |
| `wisey-extraction/` | 2026-06-25 | Minimal context | **Dormant** |

### Active or recently active projects

| Project | Last activity | Notes |
|---------|---------------|-------|
| `aleph/` | 2026-08-04 | Active firmware/audio project with large context |
| `bloom-pipeline/` | unknown | No `.context` — needs verification |
| `design-engine/` | 2026-07-10 | Active design-engine work |
| `edgelldesk/` | 2026-07-13 | Active |
| `hermes/` | 2026-08-29 | Active (STATE updated Aug 29) |
| `mission-control/` | 2026-08-17 | Active |
| `polly/` | 2026-08-12 | Active (loom-survey, syntaxis-router spec) |
| `syntaxis/` | 2026-08-10 | Active |
| `the-loom/` | 2026-08-12 | Active creative-writing engine |
| `the-underlight/` | 2026-08-08 | Active |

### Salvageable ideas vs. dead structures

- **Salvageable:** `~/.openclaw/workspace/syntaxis/` codemap and prompt-architecture design notes; `polly/.context/syntaxis-router-integration-spec.md` and `syntaxis-survey.md` (active design docs).
- **Dead:** `projects/polly-router/` wrapper, `projects/design-engines-expansion/`, `projects/emu-coordinator-tutoring/` (empty), `projects/polly-api-worker/` (likely superseded).
- **Dormant but revivable:** most June/July 2026 mini-projects if Brett decides they matter.

---

## 5. Ecological Health Assessment

### Healthy

| Area | Why |
|------|-----|
| **Syntaxis core** | Two validated packs, operational staging pipeline, weekly cron, publishable spec |
| **Knowledge Skill** | Running on 4201, indexing vault + wiki, 436 notes / 2868 chunks, health ok |
| **Polly-Router code** | RAG-confidence routing implemented, clean TypeScript source, tests exist |
| **Agent hardening** | REGISTRY.md shows most agents at 7/7 hardening |
| **The Loom** | Self-honing creative pipeline with 27 pensive reports and 28 daily drafts |

### Fragmented

| Area | Why |
|------|-----|
| **Syntaxis vs. old `workspace/syntaxis/`** | Same name, two directories; older one is stale but not deleted |
| **Polly-Router dual homes** | Canonical source in `workspace/polly-router/`, stale wrapper in `projects/polly-router/` |
| **QMD vs. Knowledge Skill** | QMD retired but still referenced in router config and docs |
| **Codemap tool** | Built in old dir, integrated, but not yet folded into canonical Syntaxis runtime as a first-class tool |
| **Local model reliability** | Router can't trust local completion; cloud dependency ratio = 1 |

### At risk

| Risk | Evidence |
|------|----------|
| **RAG-confidence routing is code-complete but operationally invisible** | `vault_direct: 94` yet `cloud_dependency_ratio: 1` — the signal isn't changing outcomes |
| **Local inference context adequacy is unknown** | Ollama reports `num_ctx=unknown` for all models |
| **llama.cpp endpoints are down** | `:4210` and `:4211` unreachable, breaking the planned heavy local tier |
| **Abandoned project sprawl** | ~20 dormant directories with minimal content; risk of confusion and stale context |
| **Subagent reliability** | Today's attempted `the-cartographer` dispatch hung silently with no output; manual fallback required |

### Recommended next actions

1. **Delete or archive** `~/.openclaw/workspace/projects/polly-router/` and `projects/design-engines-expansion/`/`emu-coordinator-tutoring/` to reduce confusion.
2. **Diagnose local completion failures** in Polly-Router — check Ollama context settings and why `local_first_success_rate` is zero.
3. **Remove QMD config** from `~/.openclaw/workspace/polly-router/config.json` and update docs.
4. **Move codemap** from `~/.openclaw/workspace/syntaxis/codemap/` into `~/.openclaw/workspace/projects/syntaxis/` and close the `0308a812` backlog card.
5. **Add pack-aware RAG indexing** so the Knowledge Skill can return relevant Syntaxis packs/skills, not just vault chunks.

---

## Summary

- **Syntaxis** is real, active, and publishable; the RAG tie-in is aspirational *for Syntaxis itself* but already happens through Polly-Router.
- **Polly-Router** has RAG-confidence routing implemented and running, yet it is currently overpowered by local-model reliability problems.
- **Abandoned structures** are numerous but mostly harmless dormant projects; the main cleanup targets are the stale `polly-router` wrapper and empty `emu-coordinator-tutoring` / `design-engines-expansion` dirs.
- **Ecological health** is good at the framework level, fragmented at the directory/config level, and at risk wherever local inference and stale wrappers undermine the router's intended behavior.
