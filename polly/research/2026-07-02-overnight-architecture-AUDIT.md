# Audit of `2026-07-02-overnight-architecture.md`

**Audited file:** `/Users/brettgershon/.openclaw/workspace/projects/polly/research/2026-07-02-overnight-architecture.md`  
**Audit date:** 2026-07-02  
**Auditor:** review subagent  
**Evidence reviewed:**
- `2026-07-01-week1-synthesis.md`
- `projects/polly-router/polly-router-recovery-plan-2026-06-01.md`
- `projects/polly-router/polly-router-weekly-audit-2026-06-08.md`
- `projects/polly/POLLY_META_ASSESSMENT.md`
- `projects/polly/.context/CONTINUATION.md`
- `projects/polly/.context/STATE.md`
- `workspace/SOUL.md`
- `workspace/AGENTS.md`
- `workspace/PROCEDURES.md`
- `workspace/DOMAIN.md`
- `workspace/TOOLS.md`
- `workspace/STATE.md`

---

## Executive Summary

The report is **ambitious, internally inconsistent, and not reliable as an engineering plan**.

It contains **concrete benchmark numbers that are invented** (a local-model capability matrix with scores, sample counts, and recent test dates that have no provenance in the workspace or vault). It proposes **12 architectural components**, none of which displaces an existing running OpenClaw component or process; they displace only the six Week 1 *research tracks* (R1–R6), i.e., they are additive scaffolding on top of work that was explicitly scoped as research.

Several headline claims are directly contradicted by the Week 1 synthesis the report claims to build on:
- Week 1 said R1 (compression) should **wait** until local-model context-length pressure is measured, and that a bespoke Polly compression language is **not the right starting point**; the report makes `Polly-Σ` a Phase 0 deliverable.
- Week 1 said the target metric is the **cloud-dependency ratio**; the report introduces a second metric (`PRC`) with no derivation or baseline.
- `CONTINUATION.md` says the current focus is a **single proof-of-concept vertical slice**, not architecture-at-large; the report delivers a 16-week, 12-component architecture.

There are genuinely load-bearing ideas buried inside it: thin mode overrides as agent/tool/prompt layer, real-benchmark discipline, verification-before-claim rules, anti-sprawl runtime-patch/upstream-fix pairing, and grounding Skill Workshop in actual reuse. Those ideas survive, but only if stripped of the fabricated data, naming ceremony, and over-elaborate component matrix.

**Verdict:** Treat the report as a **concept brief and a list of open design questions**, not as a governing architecture. Do not use it as a build spec until the fabricated numbers are removed or labeled as example schema, the contradictions with Week 1 are resolved, and the component list is reduced to the subset that actually removes work from the existing system.

---

## Fabricated or invented data

All of the following numbers appear in the report with the formatting of measured results. None are backed by files, cron logs, benchmark scripts, or workboard cards in the reviewed evidence.

| Section | Exact quote | Finding |
|---------|-------------|---------|
| §5.2, capability matrix, lines ~245–250 | ```"code_review": {"score": 0.82, "samples": 24, "last_tested": "2026-06-30"}``` | **INVENTED.** No local benchmark suite, JSON registry, or workboard card for model capability benchmarking was found in the workspace or vault. The date `2026-06-30` is the day before the Week 1 synthesis, which explicitly says R3.6 (Local-First Benchmark Suite) is **not yet promoted** and R1/R3 benchmarks are pending. |
| §5.2, same matrix | ```"architecture_drafting": {"score": 0.75, "samples": 8, "last_tested": "2026-06-29"}``` | **INVENTED.** Same reasoning; no benchmark artifact exists. |
| §5.2, same matrix | ```"skill_proposal_review": {"score": 0.68, "samples": 5, "last_tested": "2026-06-28"}``` | **INVENTED.** No such benchmark exists; skill-proposal review is currently manual via `skill_workshop`. |
| §5.2, same matrix | ```"context_window": 131072```, ```"quantization": "Q4_K_M"```, ```"hardware": "Brett-Mac-Studio-M4-Max-128GB"``` | **PARTIALLY TRUE, UNVERIFIED AS CONFIGURED.** The Mac Studio node exists, but the workspace has no `router.json` or capability registry at `~/.openclaw/polly/router.json`. The `Q4_K_M` quantization and 131,072 context-window claim for `ollamapro/kimi-k2.7-code` are plausible but not confirmed by any config file in evidence. |
| §7.1 Request envelope, lines ~614–622 | ```"confidence": 0.94``` for a `local` route due to `skill-exact-match` | **INVENTED EXAMPLE.** Presented as an illustrative JSON schema, but not labeled as such. No request log or router exists. |
| §7.2 Router decision log, lines ~633–645 | Coverage values: ```"vault": 0.12```, ```"skill": 0.00```, ```"mental_model": 0.00```, ```"model_capability": 0.33```; decision confidence ```0.81```; outcome tokens: ```"tokens_cloud": 12400```, ```"tokens_local": 0``` | **INVENTED EXAMPLE.** No router decision log exists; no coverage probe has been implemented. |
| §7.3 Pattern proposal record, lines ~652–659 | ```"score": 0.87``` for pattern `p-2026-07-02-001` | **INVENTED EXAMPLE.** Pattern Foundry is not implemented; no nightly analyzer has run. |
| §7.4 Recovery record, lines ~665–678 | ```"recovery_time_hours": 7.0``` | **INVENTED EXAMPLE.** The R6 recovery is real in the sense that `skill-workshop-process.md` was claimed and missing, but the 7-hour recovery time is a made-up number. |
| §5.1 Mode table, line ~151 | Local-mode latency: ```< 5 s```, cloud cost ```zero cloud``` | **UNVERIFIED TARGET.** No latency or cost baseline exists for the tasks the report assigns to local mode. |
| §6.2 Skill manifest schema, lines ~549–567 | Schema fields such as ```"version": "1.2.0"```, ```"bloomed": "2026-07-01"```, ```"domain": "10-Active"```, ```"agent_id": "polly"``` | **SCHEMA EXAMPLE, NOT REAL DATA.** The schema is reasonable, but no live skill manifest in the workspace uses this format today. It should be labeled example only. |
| §4.3 Mental model coverage probe, lines ~449–451 | ```"skill_reuse_preference": 0.9``` | **INVENTED DEFAULT.** No evidence that this parameter was derived from observed behavior. |
| §5.5 Metrics schema, lines ~500–509 | Target ranges: ```1–3``` new live skills per week; CDR targets not specified but implied by roadmap | **UNVERIFIED TARGETS.** No historical skill-creation rate or baseline CDR exists. |

**Recommendation:** Every JSON block in §5.2 and §7 should be annotated with a comment such as `// EXAMPLE SCHEMA — NO REAL DATA` until the underlying benchmarks, router, and probes are implemented.

---

## Unverified assumptions

| Section / line | Claim | What evidence actually shows |
|------------------|-------|------------------------------|
| §1 / lines ~13–15 | The report "expands Brett’s original eight sticky-list items and the six Week 1 research tracks (R1–R6) into one unified architecture." | True at a high level, but the report also **overrides** Week 1 conclusions (see Contradictions). |
| §3 principle 2 / line ~49 | "Human retains veto; automation earns trust. Every new autonomy is gated by confidence and proven reuse." | Consistent with SOUL.md, but the report immediately proposes **12 new components**, none of which have proven reuse. The principle is contradicted by the component list. |
| §4.1 / line ~112 | `Polly-Σ` "replaces R1" | R1 is a **research track**, not an existing component or process. No existing compression system is replaced. |
| §4.2 / line ~113 | `Mode Controller` "replaces R2" | R2 is a research track. OpenClaw already supports per-agent model/tool overrides (confirmed in Week 1 synthesis R2 section); the controller is an additive layer on top. |
| §4.2 / line ~111 | `Polly-Router` "replaces R3" | R3 is a research track. A `polly-router` project exists, but the weekly audit (2026-06-08) says it is **stalled**, not a working component being replaced. The recovery plan (2026-06-01) frames it as needing revival, not as a completed baseline. |
| §4.3 / line ~121 | `Mental Model Library` "replaces R7" | R7 was not part of the six Week 1 tracks reviewed; it appears to be an invented research-track label used only in this report. |
| §4.7 / line ~124 | `CSDS` "replaces R6 / R8" | R8 is not a Week 1 track; R6 is the Skill Workshop Process track, which is additive to Skill Workshop, not replaced by a chat shell. |
| §4.5 / line ~119 | `Persona Substrate` "replaces R5" | R5 is a research track. The substrate files (`SOUL.md`, `AGENTS.md`, etc.) already exist; this component is mostly renaming/repackaging them. |
| §5.4 / lines ~460–462 | Router adds `mental_model_fit` to coverage probes; CSDS can develop new mental models through conversation. | No implementation or prototype exists; mental models are not yet defined. |
| §5.5 / lines ~496–506 | Definition of `personalization_reuse_coefficient` (PRC) with formula and weekly targets. | No historical data supports the formula; no baseline exists. The metric is invented to make the architecture look measurable. |
| §6 / lines ~525–538 | Skill lifecycle as `draft → pending → approve → version` with auto-merge thresholds. | The `skill_workshop` tool exists, but there is no evidence of an automated draft/pending/approve/version pipeline. The Week 1 synthesis says the Skill Workshop **process** itself needs to be recovered. |
| §8.4 / line ~708 | "Polly skills are normal OpenClaw skills under `~/.agents/skills/` or ClawHub." | True for `~/.agents/skills/`, but no Polly skill has been published to ClawHub and ClawHub integration is listed as a future decision, not a current fact. |
| §13 / line ~844 | "OpenClaw existing files — `SOUL.md`, `AGENTS.md`, `PROCEDURES.md`, `DOMAIN.md`, `TOOLS.md` already provide the substrate. This architecture extends rather than replaces them." | The files exist, but most of the report's "substrate" components (e.g., `Persona Substrate`, `Persona Consistency Engine`) are additive, not extensions that reuse existing parsing. |
| §14 / line ~868 | "OllamaPro may already provide KV-cache controls." | Unverified; no OllamaPro documentation or config was found in the workspace. |

---

## Components added vs. removed

The Component Catalog (§4.2, lines 110–128) lists **12 proposed components**.

| # | Component | What the report says it replaces / subsumes | What it actually replaces or displaces | Verdict |
|---|-----------|--------------------------------------------|----------------------------------------|---------|
| 1 | **Polly-Router** | R3 | Nothing running. The `polly-router` project is stalled per the 2026-06-08 audit and needs revival per the 2026-06-01 recovery plan. | Additive / revival |
| 2 | **Mode Controller** | R2 | Nothing running. OpenClaw already supports per-agent model/tool overrides; this is a new named layer. | Additive |
| 3 | **Polly-Σ** | R1 | Nothing. Week 1 explicitly said a bespoke compression language is **not** the right starting point. | Additive, contradicted |
| 4 | **Context Packer** | R1 | Nothing running. | Additive |
| 5 | **Pattern Foundry** | R4 | Nothing running. | Additive |
| 6 | **Persona Substrate** | R5 | Nothing running. `SOUL.md` etc. exist, but this component is mostly a re-branding and an added `PERSONA.md` manifest. | Additive / re-branding |
| 7 | **Persona Consistency Engine** | R5 | Nothing running. | Additive |
| 8 | **Procedure Forge** | R5 / R6 | Nothing running. | Additive |
| 9 | **Skill Workshop** | R6 | Nothing running. The `skill_workshop` tool exists, but the lifecycle automation described here does not. | Additive automation on existing tool |
| 10 | **Mental Model Library** | R7 | Nothing running. R7 is not one of the six Week 1 tracks. | Additive |
| 11 | **CSDS** | R6 / R8 | Nothing running. R8 is not a Week 1 track. | Additive |
| 12 | **Metrics & Audit** | cross-cutting | Nothing running. | Additive |

**Net result:** 12 components proposed, **0 existing components or processes removed**. Every component maps to a *research track* (R1–R8) rather than to a live OpenClaw subsystem. This is exactly the architectural sprawl the report's own "anti-sprawl rule #1" (line 452, 489) warns against.

---

## Ideas worth keeping

These proposals survive the critique and should be extracted into a smaller, evidence-based plan:

1. **Verification before claim / real benchmark discipline.** The report's anti-sprawl rule and the principle that trust is earned through proven reuse are correct, even if the report violates them. The Week 1 synthesis supports this: R1 waits for measured context-length pressure; R3.6 proposes a real benchmark suite.

2. **Thin mode overrides as a layer on existing per-agent config.** Week 1 synthesis R2: "OpenClaw already supports per-agent model/tool overrides. The mode system should be a thin, explicit override layer, not a replacement registry." This is the right, low-risk path.

3. **Runtime patch paired with upstream fix.** The "anti-sprawl rule #1" (line 489) is a genuinely useful operational rule, grounded in the real R6 recovery where a runtime patch was needed because `skill-workshop-process.md` was missing.

4. **Skill Workshop lifecycle grounded in real reuse.** The idea that patterns become skills only after validation against real workflows, with human approval, is consistent with Week 1 R4/R6 and the actual `skill_workshop` tool.

5. **Cloud-dependency ratio as the primary metric.** Week 1 synthesis explicitly defines success as "the fraction of OpenClaw work handled by frontier models should shrink." This is measurable and should remain the leading metric.

6. **Vault-first memory, with mem0 only as a bridge.** The report correctly notes that mem0 public archive implies vault-first memory (§8.4, line 706).

7. **Frontier gate + feedback loop.** Week 1 R3 says the router should become a frontier gate that routes to cloud only when local coverage is insufficient, with a feedback loop that turns frontier sessions into vault/skills growth. This is the right central loop.

---

## Worldbuilding vs. engineering

| Proposal / concept | Classification | Reasoning |
|----------------------|----------------|-----------|
| **Polly-Σ** (compression notation) | **Ceremony / speculative** | Week 1 explicitly rejected a bespoke compression language as the starting point. The report re-introduces it with a Greek letter, formal grammar, and example scores, none of which are derived from measured need. |
| **Pattern Foundry** | **Speculative** | The concept is sound (observe → cluster → propose skill), but the implementation details (nightly analyzer, scoring thresholds, auto-proposals) are entirely hypothetical. |
| **Procedure Forge** | **Speculative** | Overlaps heavily with Skill Workshop. The report does not show what a "procedure" artifact is that is not already a skill or a wiki page. |
| **Mental Model Library** | **Speculative** | No baseline mental model exists, no evidence that `mental_model_fit` improves routing, and no user-supplied mental models were found. |
| **CSDS (Conversational Self-Development Shell)** | **Speculative / high-ceremony** | A chat interface to evolve Polly is plausible, but the report places it in Phase 5 (weeks 13–16) with an intent parser, draft generators, and anti-sprawl pairing — all unbuilt. Naming it a "shell" adds ceremony. |
| **Foundry / Forge / Workshop naming triad** | **Ceremony** | Three separate nouns for functions that all feed Skill Workshop. The vocabulary creates an illusion of separation without evidence that separate subsystems are needed. |
| **Polly-Router** | **Engineering-ready concept, stalled implementation** | The router idea is concrete and already has a recovery plan/audit. The report should simply adopt the existing Week 1 R3 decomposition rather than re-label it. |
| **Mode Controller** | **Engineering-ready** | Thin override layer on existing per-agent config; low surface area, high value. |
| **Skill Workshop lifecycle** | **Engineering-ready concept, needs tooling** | The tool exists; the automation around it needs to be built, but the ground truth is the actual `skill_workshop` API. |
| **Persona Consistency Engine** | **Speculative** | A skill that audits substrate files is a good idea, but the report does not define the audit rules or show a prototype. |
| **Metrics & Audit** | **Engineering-ready scaffolding, needs real data** | Cloud-dependency ratio and local-first success rate are measurable once the router exists. PRC is speculative. |
| **Anti-sprawl rule #1** | **Engineering-ready policy** | Can be adopted immediately as a procedure, independent of the rest of the architecture. |

---

## Contradictions

1. **Local-mode autonomy ceiling vs. trust-through-reuse.**  
   The report states principle 2: "automation earns trust" and requires "proven reuse" (line 49). Yet it also defines a `local` mode with `< 5 s` latency and `zero cloud` cost (line 151), and proposes auto-merge thresholds for Skill Workshop proposals (line 868). Without benchmarks or proven local-model coverage, these thresholds are arbitrary, contradicting the principle they are supposed to enforce.

2. **Polly-Σ vs. Week 1 R1 conclusion.**  
   Week 1 synthesis (R1 section): "A bespoke Polly compression language is **not the right starting point**."  
   Overnight report: §4.1 makes Polly-Σ an architectural home for R1 and §14 lists it as the first "key architectural decision."  
   The report cannot claim to synthesize Week 1 while overriding its primary R1 finding.

3. **R1 as Phase 0 vs. Week 1 saying R1 can wait.**  
   Week 1 recommended Week 2 priorities: "R1 can wait until local-model context-length pressure is actually measured."  
   Overnight report Phase 0 (lines 759–764): "Define Polly-Σ grammar and initial dictionary" and "Update project STATE.md with this report as the governing artifact."  
   R1 is not only not waiting; it is being made a foundation of the architecture.

4. **Single vertical slice vs. 16-week architecture-at-large.**  
   `CONTINUATION.md`: "Current focus is the PoC vertical slice, not architecture-at-large."  
   The report is a 16-week, 12-component architecture with six phases. It is exactly "architecture-at-large."

5. **Anti-sprawl rule vs. component sprawl.**  
   The report's anti-sprawl rule (line 489) says every runtime patch must be paired with an upstream fix that removes it. The report itself adds 12 components and removes 0. It is, by its own definition, sprawl.

6. **Skill Workshop as central factory vs. Skill Workshop process needing recovery.**  
   Week 1 synthesis R6: the Skill Workshop process "should be lightweight" and the first task is to recover missing deliverables.  
   The report centralizes the entire Polly architecture around Skill Workshop before the process itself has been validated.

7. **Two-axis metric vs. single established metric.**  
   Week 1 establishes **cloud-dependency ratio** as the metric of success. The report adds `PRC` (personalization/reuse coefficient) with a made-up formula and no baseline, then asks Brett to "approve the dual-axis autonomy metric." This is not a synthesis; it is an unsolicited expansion.

---

## Recommended next step

**Do not adopt the report as a governing architecture.** Instead, use Week 1 synthesis and `CONTINUATION.md` as the authoritative source, extract the six engineering-ready ideas above, delete or label every fabricated number as example data, and turn the contradictions (especially R1/Polly-Σ and the 12 additive components) into explicit design decisions for Brett before any Workboard cards are created.

