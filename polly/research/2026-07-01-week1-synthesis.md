# Recursive Research Portfolio — Week 1 Synthesis

**Parent card:** `89690c71-743e-4400-95e2-7f955b4d76b6`  
**Date:** 2026-07-01  
**Status:** Week 1 closed; parent card complete; implementation cards promoted

---

## What happened this week

### Blocker resolved: web search / Gemini API key
- Root cause: OpenClaw's Gemini web-search provider passed the API key via the `x-goog-api-key` header, which Gemini rejects for the search/grounding endpoint. It must be passed as query param `?key=***
- Also fixed: the managed gateway env file did not have `GEMINI_API_KEY` / `GOOGLE_API_KEY`, and the config-based secret ref needed `id: "value"` for a single-value file provider.
- Files changed:
  - `~/.openclaw/service-env/ai.openclaw.gateway.env`
  - `~/.openclaw/openclaw.json`
  - `/opt/homebrew/lib/node_modules/openclaw/dist/gemini-web-search-provider.runtime-DkXJvYLT.js`
- **web_search now operational.** This unblocks R4b verification and all future research.

### Subagent brief status — corrected

All six tracks produced research briefs.

| Track | Card | Brief location | Notes |
|-------|------|----------------|-------|
| R1 Compression Language | `11ce24da...` | `workspace-the-researcher/research/compression-language-brief.md` | Brief exists; no implementation card promoted until now |
| R2 Dual Persona / Mode Design | `8b23f93b...` | `research/dual-persona-mode-design.md` | Concrete proposal |
| R3 Progressive Autonomy / Polly-Router | `d3f469c2...` | `workspace-the-researcher/research/progressive-autonomy-architecture.md` | Architecture + promoted R3.1–R3.6 in research file |
| R4 Explicit Pattern Extraction | `41a0d96b...` | `workspace-the-researcher/research/pattern-extraction-brief.md` | R4b verification unblocked |
| R5 Agentic Personas / Reliability | `8d49be2a...` | `workspace-the-researcher/research/agentic-personas-maturity-model.md` | Maturity model + substrate files |
| R6 Skill Workshop Process | `92f3d7d6...` | Card notes + claimed `skill-workshop-process.md` | Claimed deliverables missing on disk; needs recovery |

---

## Cohesive Polly vision in OpenClaw

Polly is the progressive-autonomy layer for OpenClaw: a system that lets frontier/cloud models explore the unknown, then **captures, compresses, and migrates what was learned** so that local/edge models + the vault can handle an increasing fraction of the work autonomously.

The six research tracks are not independent features. They are components of one architecture:

```
┌─────────────────────────────────────────────────────────────┐
│                    Polly progressive autonomy                │
├─────────────────────────────────────────────────────────────┤
│  Dual Persona / Mode System (R2)                            │
│  → Gives Brett an intentional control surface: a fast/cheap │
│    "known-work" mode and a deep "frontier" mode.            │
├─────────────────────────────────────────────────────────────┤
│  Progressive Autonomy / Polly-Router (R3)                    │
│  → Decides local vs. cloud per request.                     │
│  → Inputs: vault coverage, skill coverage, local model fit. │
├─────────────────────────────────────────────────────────────┤
│  Explicit Pattern Extraction (R4)                           │
│  → Notices recurring structures and proposes skills/procedures.│
├─────────────────────────────────────────────────────────────┤
│  Skill Workshop Process (R6)                                │
│  → Turns proposed patterns into approved, versioned skills.   │
├─────────────────────────────────────────────────────────────┤
│  Agentic Personas / Reliability (R5)                        │
│  → Defines the substrate (SOUL, IDENTITY, DOMAIN, TOOLS,     │
│    PROCEDURES) that makes every agent's behavior auditable. │
├─────────────────────────────────────────────────────────────┤
│  Compression Language (R1)                                  │
│  → Keeps local-context windows cheap and long: prompt/KV     │
│    compression, structured summaries, and retrieval shorthand.│
└─────────────────────────────────────────────────────────────┘
```

The loop is:

1. **Route** (R3): A request arrives. Polly-Router checks vault coverage, skill coverage, and local model capability. If local is sufficient, run local. If not, escalate to frontier.
2. **Execute** (R2): The chosen mode/persona shapes the model selection, tool set, and prompt emphasis.
3. **Observe** (R4, R6): After frontier execution, extract the new knowledge, procedure, or pattern and propose it as a skill.
4. **Capture** (R6, R3 vault-growth pipeline): Human approves (or auto-merges high-confidence) skill and vault edits.
5. **Compress** (R1): As the vault grows, keep the context sent to local models dense and relevant.
6. **Audit** (R5): Persona substrate files and metrics dashboard verify the system stays consistent, bounded, and improving.

The metric of success is the **cloud-dependency ratio**: over time, the fraction of OpenClaw work handled by frontier models should shrink because local models + the vault + skills handle more.

---

## Track-by-track implementation path

### R1 — Compression Language
**Research finding:** A bespoke Polly compression language is not the right starting point. Proven techniques — prompt compression (LLMLingua-2), KV-cache quantization, structured summaries, and GGUF quantization — give most of the benefit without training a new model.

**Implementation path:**
1. Benchmark current local models (gemma4:31b, qwen3:30b-a3b) across prompt lengths.
2. Add LLMLingua-2 or equivalent to the local inference pipeline for long contexts.
3. Enable KV-cache quantization/reuse where Ollama/ollamapro supports it.
4. Define the agent-side "context packing" shorthand: a deterministic way to compress vault notes into dense bullet lists for the local model.

**Promoted card:** `d6a81717-39bf-4ffd-9b2f-239bd6d002ed` — Deploy Prompt and KV-Cache Compression for Local Models

---

### R2 — Dual Persona / Mode System
**Research finding:** OpenClaw already supports per-agent model/tool overrides. The mode system should be a thin, explicit override layer, not a replacement registry.

**Implementation path:**
1. Add `~/.openclaw/modes.json` with a small set of named modes (e.g., `local`, `frontier`, `review`, `draft`).
2. Each mode overrides: default model/router, allowed tools, cost/latency target, and prompt emphasis.
3. Add session-level `mode` field in inbound metadata or per-agent default.
4. Ensure mode selection is logged and reversible.

**Promoted card:** `424d08cb-31a5-4a14-8ee3-811eaa4bb57b` — Implement Dual Persona / Mode System

---

### R3 — Progressive Autonomy / Polly-Router
**Research finding:** The router should become a **frontier gate**. It routes to frontier models only when local coverage is insufficient. The architecture also needs a feedback loop that turns frontier sessions into vault/skills growth.

**Implementation path:**
1. **R3.1 Frontier Gate Refactor** — Implement vault coverage probe, skill coverage probe, model capability matrix, and escalation rules inside the OpenClaw gateway.
2. **R3.2 Model Capability Matrix** — Maintain a JSON/vault registry of what each local model can handle.
3. **R3.3 Self-Learning Knowledge Gap Skill** — Pre-flight gap detection + post-frontier session mining.
4. **R3.4 Vault Natural-Growth Pipeline** — Daily continuation cron that proposes vault edits from frontier sessions.
5. **R3.5 Metrics Dashboard** — Surface cloud-dependency ratio, local-first success rate, knowledge coverage score.
6. **R3.6 Local-First Benchmark Suite** — Weekly regression tests feeding the capability matrix.

**Promoted cards:**
- `2965fa4f-7ec5-40d4-b33d-5577a3065fe5` — Revive Polly-Router (covers R3.1 core)
- R3.2–R3.6 are documented in `workspace-the-researcher/research/r3-promoted-child-cards.md` and should be promoted as Workboard cards next.

---

### R4 — Explicit Pattern Extraction
**Research finding:** Pattern extraction is the bridge between raw session memory and reusable skills. It should be implemented as an agentic loop: observe → cluster → validate → propose skill → human approve.

**Implementation path:**
1. Define pattern signals: recurring file edits, recurring subagent briefs, recurring tool sequences, recurring routing decisions.
2. Build a post-session analyzer that extracts candidate patterns and scores them by frequency and structure.
3. Route high-confidence patterns to the Skill Workshop for skill proposal generation.
4. Route low-confidence or novel patterns to a human review queue.

**Promoted card:** `f12b9a94-f7ba-4f6a-afad-1d8a4f3a7ba5` — Design Explicit Pattern Extraction in OpenClaw

---

### R5 — Agentic Personas / Reliability
**Research finding:** Persona reliability comes from a concrete substrate contract (SOUL, IDENTITY, DOMAIN, TOOLS, PROCEDURES) and the ability to audit it.

**Implementation path:**
1. Create a Skill Workshop proposal for a **persona substrate consistency audit** skill.
2. Build a **persona health-check** skill that runs boundary scenarios and reports pass/fail.
3. Run it against the main workspace agents and produce a gap report.
4. Feed findings back into R2 (modes) and R3 (router persona-driven intent classification).

**Promoted card:** `88267f1a-8583-4f90-abd4-7cf371150c78` — Implement Persona Substrate Health-Check Skill

---

### R6 — Skill Workshop Process
**Research finding:** The process should be lightweight and triggered by frequency, structure, reuse value, and failure modes. It should integrate with R4 pattern extraction and R3 vault growth.

**Implementation path:**
1. Recover the missing deliverables: write `projects/polly/research/skill-workshop-process.md`.
2. Define the pipeline: signal detection → draft skill → validate against real workflow → propose in Skill Workshop → approve/version.
3. Generate one concrete skill proposal from Brett's recurring workflows (e.g., University of Michigan job-application assistant).
4. Add anti-sprawl rules: mandatory review, deprecation criteria, and catalog health metrics.

**Promoted card:** `3586c349-4350-4801-b49f-b677649bce8f` — Design and Validate Skill Workshop Process

---

## Promoted implementation cards (all children of parent portfolio)

| Track | Card ID | Title |
|-------|---------|-------|
| R1 | `d6a81717-39bf-4ffd-9b2f-239bd6d002ed` | Deploy Prompt and KV-Cache Compression for Local Models |
| R2 | `424d08cb-31a5-4a14-8ee3-811eaa4bb57b` | Implement Dual Persona / Mode System |
| R3 | `2965fa4f-7ec5-40d4-b33d-5577a3065fe5` | Revive Polly-Router |
| R4 | `f12b9a94-f7ba-4f6a-afad-1d8a4f3a7ba5` | Design Explicit Pattern Extraction in OpenClaw |
| R5 | `88267f1a-8583-4f90-abd4-7cf371150c78` | Implement Persona Substrate Health-Check Skill |
| R6 | `3586c349-4350-4801-b49f-b677649bce8f` | Design and Validate Skill Workshop Process |

Additionally, R3 has six proposed children in `workspace-the-researcher/research/r3-promoted-child-cards.md` that should be promoted as Workboard cards: Frontier Gate Refactor, Model Capability Matrix, Self-Learning Knowledge Gap Skill, Vault Natural-Growth Pipeline, Metrics Dashboard, and Local-First Benchmark Suite.

---

## Recommended Week 2 priorities

1. **Start R3.1 and R3.3 in parallel** — they unblock the central loop.
2. **Implement R2** — small, safe, high-value.
3. **Recover R6 missing deliverables** and validate the Skill Workshop pipeline.
4. **Promote the remaining R3.2–R3.6 cards**.
5. **Run R5 persona health check** against existing agents.
6. **R1** can wait until local-model context-length pressure is actually measured.

---

## Risks / blockers remaining

- The local patch to `gemini-web-search-provider.runtime-DkXJvYLT.js` will be overwritten on OpenClaw upgrade. A durable upstream fix is still needed.
- R6 claimed deliverables from 2026-06-30 are missing on disk and must be recovered.
- R3 has a strong design but a large surface area; it needs to be decomposed and assigned carefully.
