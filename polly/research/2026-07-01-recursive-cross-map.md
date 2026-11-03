# Recursive Cross-Map: Polly Architecture & Progressive Autonomy

**Parent card:** `89690c71-743e-4400-95e2-7f955b4d76b6`  
**Date:** 2026-07-01  
**Purpose:** Second-pass synthesis of the six Week 1 research tracks. Read the full briefs, cross-map dependencies, surface contradictions, and produce a cohesive implementation sequence.

---

## 1. The actual Polly vision

Polly is not a router, a mode system, a skill workshop, or a compression layer. It is a **progressive-autonomy feedback loop**:

> Frontier models explore the unknown. What they learn is captured in the vault and as skills. Local models then handle an increasing fraction of the work because the vault and skills make the task known. The router decides whether a task is already "known" enough for local execution.

The output of Polly is a **declining cloud-dependency ratio**: over time, fewer requests should need to leave Brett's machines.

This loop has four states:

1. **Unknown / complex task** → route to frontier model.
2. **Frontier execution produces a new artifact** (note, skill, procedure, bug fix).
3. **Pattern extraction notices the new artifact is recurring** and proposes a skill or procedure.
4. **Skill/workshop approves it** → local models can now handle similar tasks.

Compression, personas, and modes are **enablers** of this loop, not ends in themselves:
- Compression lets local models hold more context, expanding what counts as "known."
- Personas make local execution reliable and auditable.
- Modes let Brett intentionally override the loop for cost, speed, privacy, or orchestration.

---

## 2. Cross-map of the six tracks

### 2.1 How the tracks interact

| Track | Core output | Depends on | Enables | Risks if done in isolation |
|-------|-------------|------------|---------|----------------------------|
| **R1 Compression** | Longer/effective local context | Local model setup, vault size | R3 router (more tasks fit locally), R4 (more context to mine) | Becomes premature optimization without measuring actual context pressure |
| **R2 Mode System** | User override layer for model/tool selection | Agent registry, per-agent model config | R3 (mode can force/off-ramp router), R5 (modes express persona constraints) | Adds complexity; mode conflicts with router if precedence is unclear |
| **R3 Router** | Decides local vs. frontier per request | R5 substrate for intent, R2 for override, R4/R6 for skill coverage | Whole Polly loop | Without R4/R6, it is just a static router, not progressive |
| **R4 Pattern Extraction** | Notices recurring structures and proposes skills | Memory, vault, session transcripts | R6 (candidates) | High noise; needs confidence gating and human review |
| **R5 Personas** | Auditable substrate for every agent | Workspace files, skill compatibility | R2 (mode constraints), R3 (router inputs), R6 (skill validation) | Static files rot if not continuously audited |
| **R6 Skill Workshop** | Turns patterns into approved, versioned skills | R4 candidates, R5 compatibility checks | R3 (router uses skills to route locally) | Sprawl; skills become stale or contradictory |

### 2.2 Synergies

- **R3 + R4 + R6** form the central loop. Without all three, Polly does not get more autonomous over time.
- **R5 + R2** give Brett control over the loop. Personas define "who" and "how"; modes define "when" and "how much."
- **R1 + R3** expand the local-task envelope. A task that barely exceeds local context may become local after compression.
- **R4 + R5** make pattern extraction safe. Patterns must be checked against the persona substrate before becoming skills.
- **R6 + R5** prevent skill sprawl. New skills must pass compatibility checks against `SOUL.md`, `IDENTITY.md`, `DOMAIN.md`, `TOOLS.md`, and `PROCEDURES.md`.

### 2.3 Tensions and contradictions

1. **Mode vs. router precedence.**
   - R2 says modes override model selection. R3 says the router decides based on capability.
   - If Brett says `/mode frugal`, does the router still escalate to frontier for a task it thinks is too hard? Probably yes, but with a clear warning and a single confirmation step.
   - Resolution: mode sets a *preference* and a *cost ceiling*. Router can override only when local execution would clearly fail, and it must explain why.

2. **Auto-promotion vs. human review.**
   - R4 proposes confidence thresholds and eventual auto-promotion. R6 expects Skill Workshop approval.
   - Resolution: auto-promote only within narrow, low-risk categories (e.g., tool-order heuristics). Everything else requires human or mature-system approval.

3. **Compression vs. capability matrix.**
   - R1 says compression helps. R3 needs a capability matrix.
   - If the matrix does not account for compression, the router cannot use it to expand the local envelope.
   - Resolution: the capability matrix should include an "effective context length" column with and without compression.

4. **Persona substrate vs. evolving skills.**
   - R5 wants static substrate files. R6 produces new skills that may not match existing substrate.
   - Resolution: every skill proposal triggers a substrate compatibility check. Conflicts surface for human resolution, not silent drift.

5. **Pattern noise vs. coverage.**
   - R4's light-dreaming sweep may generate many low-signal patterns.
   - Resolution: start with high-signal triggers only — fallback events and manual requests. Add nightly aggregation only after the signal is proven.

---

## 3. Hard questions the research leaves unanswered

These are the questions that must be answered before implementation is safe:

1. **What is the metric of "known enough"?**
   - Is it vault coverage? Skill coverage? Local model confidence score? All three?
   - Without a crisp metric, the router cannot decide.

2. **How does a skill change the router's decision?**
   - If a skill exists for "UM job application," does every such request go local? What if the resume is very different this time?
   - Need a capability/scope field on each skill that the router can match against the request.

3. **What happens when a local execution fails?**
   - Does it automatically escalate to frontier? Does it ask Brett? Does it record a failure pattern for R4?
   - Need a clear fallback policy and logging.

4. **How does compression affect quality?**
   - R1 assumes compression is beneficial. We have no local measurement of quality loss.
   - Need a benchmark before enabling compression by default.

5. **What is the trust boundary for proactive agents?**
   - R5 proposes proactive playbooks for Level ≥ 3 personas. What can they touch? What requires explicit approval?
   - Need a claim-token and approval policy.

6. **How do we prevent the vault from becoming noise?**
   - As R4 and R6 add more, the vault grows. R3's coverage probe may start returning too many false positives.
   - Need a deprecation/review cycle for skills and vault notes.

7. **What is the human-in-the-loop policy at each autonomy level?**
   - Suggest → confirm → apply_auto. Where are the lines?
   - Need a single policy document, not per-tool defaults.

---

## 4. Revised implementation sequence

The current six implementation cards are good starts, but the sequence matters. The wrong order produces disconnected tools. The right order builds the loop incrementally.

### Phase 0 — Foundation (do first)

1. **Persona substrate standardization (R5)**
   - Make sure every active agent has the five files (`SOUL.md`, `IDENTITY.md`, `DOMAIN.md`, `TOOLS.md`, `PROCEDURES.md`).
   - Implement the consistency-audit skill.
   - This is foundational because R2, R3, and R6 all read the substrate.

2. **Mode system (R2)**
   - Small, safe, high-value. Gives Brett an intentional control surface.
   - Must be implemented after the substrate is clear, because modes express persona constraints.

### Phase 1 — The central loop (do next)

3. **Router frontier gate (R3.1)**
   - The core of Polly. Implement vault coverage probe, skill coverage probe, model capability matrix, and escalation rules.
   - Must use the persona substrate from Phase 0 and respect modes from Phase 1.

4. **Self-learning knowledge gap skill (R3.3)**
   - Pre-flight gap detection and post-frontier session mining.
   - This is the first "progressive" feature: it turns frontier sessions into vault growth.

### Phase 2 — Capture and refine (do after loop works)

5. **Explicit pattern extraction (R4)**
   - Start with high-signal triggers only: fallback events, manual requests, and card-completion reflection.
   - Connect output to R6.

6. **Skill Workshop process (R6)**
   - Define the pipeline and anti-sprawl rules.
   - Generate one concrete skill proposal from a recurring Brett workflow.
   - Validate that new skills pass the substrate compatibility check from Phase 0.

### Phase 3 — Scale and audit (do last)

7. **Compression (R1)**
   - Only after we measure actual context pressure and local-model quality.
   - Expand the capability matrix with "effective context length."

8. **Metrics dashboard (R3.5)**
   - Surface cloud-dependency ratio, local-first success rate, and knowledge coverage.
   - Without this, we cannot tell if Polly is working.

---

## 5. Required changes to the implementation cards

The existing implementation cards should be updated to reflect the cross-map:

| Existing card | Change |
|---------------|--------|
| R1: Deploy Prompt and KV-Cache Compression | Move to **Phase 3**. Add acceptance criterion: must show measured context-pressure and quality benchmark before enabling. |
| R2: Implement Dual Persona / Mode System | Keep in **Phase 0**. Add dependency on R5 substrate standardization. |
| R3: Revive Polly-Router | Reframe as **Phase 1: Router Frontier Gate**. Add acceptance criteria for coverage probes, capability matrix, escalation rules. |
| R4: Design Explicit Pattern Extraction | Move to **Phase 2**. Start with fallback-event + manual triggers only. Add dependency on R6 pipeline. |
| R5: Implement Persona Substrate Health-Check Skill | Keep as **Phase 0**. Also include standardizing the five files across agents. |
| R6: Design and Validate Skill Workshop Process | Move to **Phase 2**. Add dependency on R5 compatibility checks and R4 candidate feed. |

Additionally, the R3 architecture proposed six children (R3.1–R3.6) in `workspace-the-researcher/research/r3-promoted-child-cards.md`. These should be promoted as Workboard cards with the above sequence:
- Phase 1: R3.1 Frontier Gate, R3.3 Self-Learning Knowledge Gap Skill, R3.2 Model Capability Matrix.
- Phase 2: R3.4 Vault Natural-Growth Pipeline.
- Phase 3: R3.5 Metrics Dashboard, R3.6 Local-First Benchmark Suite.

---

## 6. Cohesive acceptance criteria for the whole Polly system

A minimal viable Polly is not six cards completed. It is the loop working once end-to-end:

> A request that would have gone to frontier on Day 1 is handled locally on Day N because:
> 1. The router classified it as known.
> 2. A skill or procedure captured from an earlier frontier session handled it.
> 3. The persona substrate made the local execution reliable.
> 4. Brett could audit why it ran locally and what skill was used.

Until this loop works once, we should treat implementation as building the loop, not building isolated features.

---

## 7. Brett's decisions and recommendation for #4

| Question | Answer |
|----------|--------|
| 1. Phase order, especially R1 compression? | Agreed: defer compression until there is a measurable context-pressure metric. Keep R1 as an interesting research item, not Phase 0/1 work. |
| 2. Single most important use case for shifting frontier → local? | **Regular SKILL calls on local models.** The long-term goal is a large skills library plus a strictly enforced filesystem/territory map so local models can navigate and execute reliably. No concrete first skill yet because skill use is still early. |
| 3. Auto-promotion comfort level? | Start conservative; dial in as the system proves itself. |
| 4. Mode vs. router precedence? | **Recommendation: mode as preference-with-warning, not absolute override.** `lockdown` is the only absolute mode. Other modes (`frugal`, `deep`, `turbo`, etc.) set a strong preference and cost/quality target; the router can override with a brief explanation when local execution would clearly fail or produce poor output. This preserves the router's role as a guardrail while keeping Brett in control. It also lets Polly learn which tasks are truly local over time, instead of pretending they are local and failing. |
| 5. Metrics dashboard surface? | Start as a simple cron-delivered report (Telegram), web dashboard later. |

These answers change the implementation sequence slightly:

- **R1 is now explicitly Phase 3/deferred.**
- **The first end-to-end loop should be built around a concrete SKILL execution use case as soon as one emerges.** Until then, Phase 1 should build the router's capability to classify tasks by skill coverage, even if the skill library is small.
- **Auto-promotion starts at zero.** R4 should only stage candidates; R6 should require human approval until the success rate is proven.
- **Mode system remains Phase 0**, but its interaction with the router is now defined: preference-with-warning, except `lockdown`.
- **Metrics start as a Telegram cron job** (Phase 1 or 2), not a web dashboard.
