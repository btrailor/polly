# R4 Final Research Report — Explicit Pattern Extraction in OpenClaw

**Workboard card:** R4: Explicit Pattern Extraction in OpenClaw  
**Card ID:** `41a0d96b-8581-41ad-ada9-d768f46d8b68`  
**Researcher:** main  
**Date:** 2026-07-14  
**Status:** running  
**Prior deliverable:** `~/.openclaw/workspace-the-researcher/research/pattern-extraction-brief.md` (2026-06-30, the-researcher subagent)  
**This report:** supersedes and extends the prior brief with verified literature, concrete data from the existing dreaming pipeline, and implementation proposals ready for R3/R6 integration.

---

## 1. Executive Summary

Pattern extraction in OpenClaw is the process of turning recurring interactions, decisions, failures, and successful completions into *named, tiered, retrievable artifacts* that Polly can later reuse as procedures, templates, or Skill Workshop skills. This report confirms the conceptual model from the 2026-06-30 brief and adds:

1. **Verified research grounding** for procedural memory, programming-by-demonstration, process mining, agent memory hierarchies, and recent LLM procedural-memory frameworks.
2. **Empirical evidence** that OpenClaw already emits a `pattern_candidates` stream via the light-dreaming pipeline (§2.4), giving R4 a concrete data source rather than a speculative one.
3. **A refined pattern taxonomy** tied to Brett's observed workflows.
4. **A five-phase implementation roadmap** that starts with zero new infrastructure and ends with autonomous pattern-to-skill promotion.
5. **Risk controls** to prevent hallucinated or noisy patterns from polluting skills, prompts, or system policy.

The central recommendation: **do not build a new pattern engine from scratch. Extend the existing `memory/dreaming/light` and workboard-event streams into a staged `.patterns/` ledger, then connect the ledger to Skill Workshop.**

---

## 2. What counts as a pattern in Brett's context?

A *pattern* is a detectable regularity in behavior, decision, failure, or project shape that can be abstracted into a reusable, named artifact. From Brett's OpenClaw history, the following categories are already visible:

| Category | Concrete examples from Brett's sessions | Natural artifact tier |
|----------|------------------------------------------|----------------------|
| **Recurring questions** | "What model am I running?", "Summarize my day", "Find X in the vault" | FAQ heuristic / T1 memory note |
| **Repeated workflows** | Source-first research ritual; context flush at ~80 messages; daily memory reads | Procedure (T3) or ritual in `PROCEDURES.md` |
| **Project rituals** | Claim → run → research → deliver → release workboard card | Card template / lifecycle procedure (T4) |
| **Decision patterns** | Prefer `web_fetch` over raw HTML; Knowledge Skill before QMD unless canonical | Heuristic rule (T2) |
| **Successful subagent delegations** | `the-researcher` for deep research, `the-strategist` for decisions, `the-archivist` for filing | Delegation routing table / prompt fragment (T3) |
| **Fallback/recovery events** | Vault mount unavailable → memory fallback; `web_search` API key missing → flag and move on | Recovery playbook (T3) |
| **Style preferences** | Source tiers (T0–T4), epistemic honesty, clipped responses when busy | Voice/constraint rules in SOUL/SENSIBILITY (T2–T3) |
| **Tool-use patterns** | `read` SKILL.md up front; `memory_search` before web; avoid `browser` unless static fetch fails | Tool-selection policy (T3) |
| **Semantic clusters** | Themes recurring in `memory/dreaming/light` (e.g., "reflections", model status reports) | Promotable insight / note link (T1) |

**Key insight:** Patterns are not limited to what Brett *says*. They include how the *system* behaves (fallback events, tool selection, subagent routing) and how *projects* are structured (card lifecycles, templates). Pattern extraction must therefore read from three corpora: **session transcripts, tool/system events, and workboard state transitions.**

---

## 3. Where in the OpenClaw lifecycle can pattern extraction run?

Pattern extraction is a meta-process. The best trigger points, ordered by invasiveness and signal quality:

| # | Trigger | Signal quality | Noise risk | Best first use |
|---|---------|----------------|------------|----------------|
| 1 | **Fallback / low-confidence events** | High | Very low | Capture recovery playbooks |
| 2 | **Manual trigger (Brett says "make this a pattern")** | High | Very low | Safest while maturing |
| 3 | **Workboard card completion** | High | Low | Retrospective extraction of reusable procedure |
| 4 | **Post-session light dreaming sweep** | Medium | Medium | Extend existing dreaming pipeline |
| 5 | **Nightly / continuation aggregation job** | Medium–high | Medium | Cluster and promote staged candidates |
| 6 | **Periodic human review of staged ledger** | High | Low | Quality gate before live promotion |

**Recommended rollout:**
- **Week 1:** implement (1) fallback-event capture and (2) manual trigger.
- **Week 2–3:** add (3) card-completion reflection prompt.
- **Month 1–2:** extend (4) light dreaming to emit `pattern_candidates`, and add (5) nightly aggregation.
- **Month 2+:** institutionalize (6) weekly review subagent that promotes candidates to Skill Workshop.

This staged rollout keeps the noise floor low while building an evidence base.

---

## 4. What representation should patterns take?

Propose a tiered artifact ladder that maps directly to existing OpenClaw tooling:

| Tier | Artifact | When to use | Storage / tooling |
|------|----------|-------------|-------------------|
| **T0** — Ephemeral | Inline memory note | Single occurrence, uncertain | `memory/YYYY-MM-DD.md` |
| **T1** — Candidate | Staged YAML/JSON entry | Repeated but unvalidated | `workspace/.patterns/staged/` or Bloom Pipeline artifact |
| **T2** — Heuristic | Rule snippet in `PROCEDURES.md`, `SOUL.md`, or `SENSIBILITY.md` | Validated preference/constraint | Agent workspace files |
| **T3** — Procedure | Step-by-step ritual | Validated workflow | `PROCEDURES.md`, runbook |
| **T4** — Template | Reusable card/prompt/project skeleton | Repeated project shape | `workspace/templates/` or vault template |
| **T5** — Skill | Full `SKILL.md` proposal via Skill Workshop | Mature, cross-cutting capability | `skill_workshop` → `~/.openclaw/skills/...` |
| **T6** — System policy | Gateway/prompt-level rule enforced automatically | High-confidence, low-exception | `openclaw.json`, system prompts |

### 4.1 Canonical pattern record (YAML)

```yaml
pattern_id: ptrn-2026-07-14-001
name: "Fallback-to-memory on vault mount failure"
category: recovery_playbook
status: staged          # staged | proposed | live | rejected
created: 2026-07-14
updated: 2026-07-14
confidence: 0.91
recurrence_count: 4
temporal_span_days: 12
first_seen: 2026-06-25
last_seen: 2026-06-28
triggers:
  - event: "vault mount unavailable"
    source: tool_output
  - event: "NAS SMB/SSH mount failure"
evidence:
  - type: tool_event
    ref: memory/2026-06-25.md#vault-unavailable
  - type: tool_event
    ref: memory/2026-06-28.md#vault-unavailable
  - type: session_excerpt
    ref: memory/.dreams/session-corpus/2026-06-28.txt:120-135
negative_examples:
  - "User explicitly asked to wait for vault mount and not fall back"
  - "Remote node available but vault path changed"
review_gates:
  staged_at: 2026-07-14
  proposed_at: null
  live_at: null
owner: the-archivist
autonomy_level: suggest   # suggest | apply_with_confirm | apply_auto
artifacts:
  - type: heuristic
    path: workspace/PROCEDURES.md
  - type: skill_proposal
    path: workspace/.patterns/staged/ptrn-2026-06-30-001.md
```

### 4.2 Bloom Pipeline connection

The existing `memory/dreaming/light` sweep already emits candidate memory promotions with `confidence`, `evidence`, and `status: staged`. Extend it to emit a parallel `pattern_candidates` stream carrying the YAML record above. A Bloom artifact can carry the YAML plus extracted session excerpts, making provenance machine-readable and enabling downstream jobs to promote, reject, or revise candidates.

---

## 5. How do we avoid noise and hallucinated patterns?

Confidence must be earned. Propose a multi-gate pipeline:

### 5.1 Detection gates

| Gate | Rule | Purpose |
|------|------|---------|
| Recurrence count | ≥3 occurrences to enter `staged`; ≥5 to enter `proposed` | Avoid one-off coincidences |
| Temporal separation | Occurrences span ≥2 distinct sessions/days | Prevent one long conversation from gaming the count |
| Diff-based validation | Candidate must match across *different* concrete instances | Detect copied/repeated model phrases |
| Human-action signal | Correction/override lowers confidence; praise/reuse raises it | Ground confidence in Brett's feedback |
| Tool-grounded evidence | Prefer patterns triggered by actual tool outputs over purely inferred clusters | Reduce hallucinated semantic clusters |

### 5.2 Review gates

| Transition | Requirement |
|------------|-------------|
| Staged → Proposed | Automated confidence ≥0.8 AND no negative human signal in last 7 days |
| Proposed → Live | (a) Brett approval, OR (b) 30 days as proposed with positive feedback, OR (c) successful A/B comparison |
| Rejection | ≥2 negative signals OR confidence <0.4 after 14 days → `.patterns/rejected/` with reason |

### 5.3 Representation hygiene

Every pattern record must include:
- **Negative examples** / edge cases it does NOT cover.
- **Confidence** and **evidence** separated from the description.
- **Autonomy level** (`suggest`, `apply_with_confirm`, `apply_auto`).
- **Owner** agent responsible for promotion or deprecation.
- **Deprecation trigger** (tool changes, human overrides, vault reorganization).

Patterns that mutate system prompts or gateway config are treated as **T6 high-risk** and require human approval.

---

## 6. Research background (verified)

### 6.1 Procedural memory in cognitive science

The declarative/procedural distinction is foundational. Cohen & Squire (1980) framed it as *knowing that* versus *knowing how*, with amnesic patients preserving skill learning despite impaired declarative memory. Squire (1986) further elaborated the neural substrates and automatization of skills through repetition.

**Implication for OpenClaw:** A skill or procedure should not be minted from a single good session. Reliable procedural memory requires **spaced recurrence and feedback**, matching the ≥3/≥5 recurrence gates proposed above.

Sources:
- Cohen, N. J., & Squire, L. R. (1980). "Preserved learning and retention of pattern-analyzing skill in amnesia." *Behavioral Neuroscience*.
- Squire, L. R. (1986). "Mechanisms of memory." *Science*.
- SimplyPsychology summary: https://www.simplypsychology.org/procedural-memory.html

### 6.2 Programming by demonstration and process mining

Programming by Demonstration (PBD) learns behaviors from observed execution traces rather than explicit code. Process mining (van der Aalst) treats event logs as the raw material for discovering workflow models. Recent systems like Demonstration-Driven Workflow Generation (DDW) and GraphMind convert analyst demonstrations into deterministic, reusable detectors or action-centric workflow graphs.

**Implication for OpenClaw:** Session transcripts and workboard event logs are the "event logs." Pattern extraction is essentially **agent-scale process mining** over those logs. The key is not just clustering text but **generalizing concrete traces into preconditions, steps, and exceptions**.

Sources:
- Wikipedia: Programming by demonstration
- van der Aalst process mining course/resources: https://www.vdaalst.com/courses/courses.html
- arXiv recent workflow-extraction papers (e.g., arxiv.org/pdf/2605.17617)

### 6.3 Agent memory hierarchies: MemGPT

MemGPT (Packer et al., 2023) frames the LLM context window as "physical memory" and external storage as "disk," using OS-inspired virtual context management to move data between fast and slow tiers. It positions agent memory as an operating-system concern, not an application concern.

**Implication for OpenClaw:** The pattern store should be a **shared slow-memory tier** (vault or workspace `.patterns/`) that agents load on demand, rather than something embedded in every prompt. This aligns with the existing vault/memory architecture.

Source:
- Packer, C., et al. (2023). "MemGPT: Towards LLMs as Operating Systems." arXiv:2310.08560. https://arxiv.org/abs/2310.08560

### 6.4 Recent LLM procedural-memory frameworks (2024–2025)

Several concurrent research threads validate the R4 direction:

- **Agent Workflow Memory (AWM):** Extracts abstract, reusable workflows from successful task completions, improving generalization and efficiency.
- **LEGOMem:** Modular procedural memory for multi-agent LLM systems, aimed at workflow automation.
- **Memp:** A task-agnostic framework that distills trajectories into step-by-step instructions and higher-level script-like abstractions, with continuous update, correction, and deprecation.
- **Procedural Memory Distillation (PMD):** Self-distillation framework that converts cross-episode signals into reusable procedural memory, organized at three abstraction levels (raw trajectories → reflected strategies → behavioral patterns).
- **Neural Procedural Memory (NPM):** Represents procedural skills through implicit activation steering rather than explicit text.
- **Anthropic Agent Skills (2025):** Modular, discoverable folders of procedural knowledge loaded on demand, replacing re-derivation with structured reuse.

**Implication for OpenClaw:** The field is converging on **modular, tiered, updatable procedural memory** that is retrieved on demand. OpenClaw's Skill Workshop + `.patterns/` ledger is a lightweight, local-first realization of this trend.

Sources:
- arXiv 2508.06433 (Memp)
- arXiv 2510.04851, 2606.23127 (AWM / NPM)
- Anthropic Agent Skills coverage: https://pub.towardsai.net/tai-175-anthropics-agent-skills-offers-a-new-blueprint-for-building-with-ai-3f07b92c00ce

### 6.5 Hierarchical Task Networks (HTN)

HTN planning decomposes high-level goals into abstract tasks, then methods, then primitive actions. It is widely used for reusable workflows, multi-agent coordination, and game AI. Recent work combines HTN with LLMs to reduce manual domain engineering.

**Implication for OpenClaw:** T3+ patterns can be represented as **HTN-like method libraries**: a high-level goal (e.g., "Research request triage") decomposes into validated subtasks (search memory, load skill, decide routing). This is a natural fit for both procedure templates and Skill Workshop skills.

Sources:
- GeeksforGeeks / Wikipedia HTN overviews
- agentic-design.ai pattern page: https://agentic-design.ai/patterns/planning-execution/hierarchical-task-network-planning
- arXiv 2511.12901 (LLM + HTN)

---

## 7. Empirical evidence: existing dreaming pipeline already emits candidates

The `memory/dreaming/light` files (e.g., `2026-05-28.md`, `2026-06-20.md`) already contain entries like:

```yaml
- Candidate: "Learning Loop: Could create a skill-curator agent that periodically reviews completed tasks"
  - confidence: 0.58
  - evidence: memory/.dreams/session-corpus/2026-05-26.txt:432-432
  - recalls: 0
  - status: staged
```

This is the exact raw material R4 needs. However, these candidates currently:
- Are text blobs, not structured YAML.
- Lack negative examples, autonomy levels, and review gates.
- Are not connected to workboard events or fallback traces.
- Are not promoted to `.patterns/` or Skill Workshop.

**R4's first concrete task is to formalize this existing stream**, not invent a new one.

---

## 8. Connection to R3 progressive autonomy and R6 Skill Workshop

### 8.1 R3 — Progressive Autonomy

Pattern extraction is the *memory substrate* of autonomy:

| Autonomy level | What Polly can do | Requires from R4 |
|----------------|-------------------|------------------|
| Level 1 | Follow existing procedures | Catalog of live T3+ patterns |
| Level 2 | Suggest new procedures from detected patterns | `.patterns/proposed/` with evidence |
| Level 3 | Apply validated patterns automatically, with fallback | Live T4–T5 patterns + low-confidence detection |
| Level 4 | Propose pattern revisions when the world changes | Deprecation + update regimen |

Without explicit, validated patterns, autonomy risks acting on vague intuition rather than evidence.

### 8.2 R6 — Skill Workshop

Pattern extraction is the *front-end* of Skill Workshop:

```
session traces / card completions / fallback events
           ↓
   pattern detection (R4)
           ↓
   staged candidates → confidence/review gates
           ↓
   Skill Workshop proposal (R6)
           ↓
   live SKILL.md
```

R4 must:
- Produce Skill Workshop-ready proposals for mature patterns.
- Respect the Skill Workshop lifecycle (no direct writes to live skills).
- Feed `skill_workshop` with evidence bundles.
- Reuse existing `description`, `goal`, and `evidence` fields.

---

## 9. Implementation proposals (five phases)

### Phase 0 — Foundation (this week; no new infrastructure)

1. **Create `~/.openclaw/workspace/.patterns/` directory** with subdirs:
   - `staged/` — raw candidates from dreaming/events.
   - `proposed/` — passed automated review gates.
   - `live/` — human-approved or 30-day proven.
   - `rejected/` — discarded with reason.
   - `templates/` — reusable card/project skeletons.
2. **Seed the ledger** with patterns already visible in Brett's history:
   - Fallback-to-memory on vault mount failure.
   - Use `web_fetch` over raw HTML.
   - Knowledge Skill before QMD unless canonical note found.
   - Context flush at ~80 messages.
   - Claim → run → research → deliver → release card lifecycle.
3. **Add card-completion reflection prompt** to workboard card template or dispatcher:
   > "What reusable procedure, template, or skill is hiding in this completed work? If none, say 'none'."
4. **Record fallback events consistently** by extending the agent/tool wrapper to emit a structured `fallback_event` line when a fallback path is used.

### Phase 1 — Formalize the dreaming stream (2–4 weeks)

5. **Extend `memory/dreaming/light` sweep** to output `pattern_candidates` alongside memory promotions, using the YAML schema in §4.1.
6. **Build a pattern confidence scorer** that combines recurrence count, temporal separation, human signal, and tool-grounded evidence.
7. **Tag autonomy level** on each candidate: `suggest`, `apply_with_confirm`, `apply_auto`.

### Phase 2 — Workboard and review integration (1–2 months)

8. **Trigger pattern extraction on card completion** via the existing workboard dispatcher. A subagent reads the completed card + session excerpts and writes a T1 candidate.
9. **Create a weekly review subagent** (`the-curator` or `the-archivist`) that reads `.patterns/staged/`, discards rejects, and promotes high-confidence candidates to `.patterns/proposed/` with a Skill Workshop-ready markdown body.
10. **Connect `.patterns/proposed/` to Skill Workshop** so Brett can approve a pattern → skill in one command.

### Phase 3 — Bloom Pipeline native artifact (2–3 months)

11. **Define a Bloom artifact type `pattern_candidate`** with fields matching the YAML schema, so extraction is part of the standardized continuation flow.
12. **Add comparison mode:** When a proposed pattern is applied, record outcome vs. baseline to feed a reinforcement signal back to the confidence scorer.

### Phase 4 — Autonomous refinement (3–6 months)

13. **Pattern deprecation:** Periodically scan live patterns for negative signals (Brett overrides, tool changes, vault reorganization) and propose deprecation or revision.
14. **Auto-suggest pattern revisions** when a live pattern repeatedly fails or is overridden.
15. **Cross-project pattern transfer:** Detect similar patterns across boards/tenants and propose merges.

---

## 10. Open questions for Brett / next owner

1. **Scope:** Should the pattern store be per-agent, per-workspace, or global to OpenClaw?
2. **Cadence:** Preferred review cadence — daily, weekly, or event-driven?
3. **Vault integration:** Should patterns ever be written directly to the vault (`20-Active` / `30-Ideas`), or always go through `.patterns/` → Skill Workshop?
4. **Trust boundary:** What autonomy level, if any, can be auto-promoted to a system prompt or gateway config without human approval?
5. **Storage canonical location:** Is `~/.openclaw/workspace/.patterns/` acceptable, or should it live under `~/.openclaw/patterns/` or in the vault?

**Recommended next owner:** `the-archivist` for storage conventions and vault integration; `the-strategist` for priority/trust-boundary decisions; then `skill-creator` / Skill Workshop for live skill promotion.

---

## 11. What changed vs. the 2026-06-30 brief

| Aspect | 2026-06-30 brief | This report |
|--------|------------------|-------------|
| Literature | Unverified recollection | Verified sources: Cohen & Squire, Squire, MemGPT, AWM, LEGOMem, Memp, PMD, NPM, Anthropic Agent Skills, HTN |
| Empirical grounding | Conceptual only | Confirmed existing `memory/dreaming/light` candidate stream with examples |
| Storage proposal | `workspace-the-researcher/.patterns/` | `~/.openclaw/workspace/.patterns/` (canonical, R3/R6 accessible) |
| Confidence pipeline | Multi-gate concept | Concrete detection/review gates with thresholds |
| Implementation | Immediate/short/medium term | Five named phases with owner handoffs |
| Bloom Pipeline | Mentioned as future | Defined as Phase 3 native artifact |
| Risk controls | General | Explicit representation hygiene + T6 high-risk gate |

---

## 12. Remaining work

1. **Await Brett's answers to §10 open questions** before Phase 0 implementation.
2. **Create Phase 0 implementation card** (or cards) under the Polly board.
3. **Verify child card R4b** can be marked done once this report is accepted (literature verification is now embedded here).
4. **Decide whether to retire** the 2026-06-30 brief or keep it as historical context.
5. **Hand off to `the-archivist`** for `.patterns/` directory conventions and vault integration design.

---

*Confidence tiers:*
- Brett-specific pattern categories and existing OpenClaw tooling: **T0 / high confidence**.
- Cognitive/procedural-memory foundations: **T1 / verified via web search**.
- Recent LLM procedural-memory frameworks: **T1 / verified, rapidly evolving**.
- Specific product details (e.g., exact Anthropic Agent Skills API): **T2 / practitioner coverage, may need direct docs**.
- Implementation cost estimates: **T2 / rough, pending Brett's answers**.
