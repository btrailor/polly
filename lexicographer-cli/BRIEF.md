# BRIEF — The Lexicographer CLI

**Status:** design phase. Nothing here is built yet.
**Owner:** Brett (concept) · main (coordination) · delegated design work (see §6)
**Date:** 2026-11-03

---

## 1. The concept, in Brett's words

> A CLI application that essentially turns my Lexicographer agent concept into a
> custom **local-model-first agent harness** which utilizes the principles of the
> Lexicographer to build workflows for the user's particular kinds of work over
> time, and iterative refinement. It onboards the user through **hardware
> specific agent templates** that use **Polly-Router's light, medium, heavy,
> system** and assign models that correspond to these consistent with what the
> user's hardware allows. It generates **custom CLI terminal graphics** that
> captures things useful for the user's monitoring of their whole custom system.
> It is **explicit in its learn over time orientation**. It utilizes a
> **rigorously enforced directory structure** with a **workspace type hierarchy**.
> Whenever the CLI is invoked it **prompts the user conversationally**. It runs
> **Syntaxis under the hood**. This will improve as I continue to build and
> improve Syntaxis. Users can **wire cloud model APIs** through an internally
> consistent and user configurable set of rules or guidelines that **protect the
> local 1st philosophy**.

Captured 2026-11-03 21:37 EST. Source: `main/memory/2026-11-03-lexicographer-cli-concept.md`.

---

## 2. The eight requirements, decomposed

| # | Requirement | Restated as a testable claim |
|---|---|---|
| R1 | Local-model-first harness | Steady-state operation spends **zero** cloud tokens unless the user explicitly wires it and the policy permits it |
| R2 | Workflows for the user's work, refined over time | The system builds and improves *flows* for the user's specific work, from observed failures, not from a fixed template |
| R3 | Hardware-specific agent templates | Templates are **generated from a hardware probe**, and the tier→model mapping is derived from measured RAM ceilings, not a static table |
| R4 | Polly-Router tiers light/medium/heavy/**system** | Four tiers, each resolving to a concrete model the hardware can actually hold |
| R5 | Custom CLI terminal graphics | A renderer that draws the user's live system state in the terminal, generated per-user (not a fixed template) |
| R6 | Explicit learn-over-time orientation | The growth loop is a *visible, named* part of the product, not an implicit background process |
| R7 | Rigorously enforced directory structure + workspace type hierarchy | Enforcement is **blocking**, and the hierarchy is typed (each workspace declares its type, and type determines permitted files) |
| R8 | Conversational on every invocation | Every CLI invocation opens a conversational exchange with the user |
| R9 | Syntaxis under the hood, improving as Syntaxis improves | The CLI consumes Syntaxis as a dependency with a clean boundary — Syntaxis improves and the CLI improves with it, without CLI edits |
| R10 | User-configurable cloud wiring that protects local-first | One user-editable policy file; cloud is *opt-in*, *constrained*, and *auditable* — the rules cannot be edited into a violation of local-first without that being visible |

---

## 3. What already exists (verified 2026-11-03 — read before designing anything twice)

| Need | Existing substrate | Path | Verification |
|---|---|---|---|
| Flow execution (script vs infer steps) | `flow_runner.py` — 42 KB, tested | `projects/syntaxis/conductor/flow_runner.py` | exists; `--flow`, `--dry-run`, `--tier`, `--param`, `--allow-cloud` flags |
| Tier contract | `ModelTier = 'light' \| 'medium' \| 'heavy' \| 'none' \| 'cloud'` | `polly-router/src/types.ts:57` | verified by read |
| Tier → model resolution + local budgets | tier contract §2d, resolution order §3 | `projects/syntaxis/specs/router-tier-contract.md` | verified by read |
| Per-step local-first enforcement | `metadata.localOnly` — strips cloud chain per-request | router tier contract §4 | verified by read |
| Absolute local mode | `modes.json` → `syntaxis` mode, `flags.absolute: true` | `polly-router/modes.json` | verified by read |
| Learn-over-time loop | extraction → validation → correction → fold-back; `fold_back.py` with 4 modes | `projects/syntaxis/scripts/fold_back.py` | exists |
| Confidence + recurrence tracking | lexicon inbox format | `workspace-the-lexicographer/PROCEDURES.md` | verified by read |
| Directory enforcement | policy + **report-only** linter | `workspace/WORKSPACE_POLICY.md`, `scripts/workspace-linter.sh` | verified by read |
| Agent workspace type standard | 7 required files (SOUL/IDENTITY/DOMAIN/TOOLS/PROCEDURES/STATE/AGENTS), registry with hardening score | `workspace/REGISTRY.md` | verified by read |
| Hardware probe precedent | RAM/OS probe, JSONL trend log | `scripts/ram-baseline.sh` | verified by read |
| Installed local models + RAM costs | 7B=4.7 GB, coder-32b=19.9 GB, 72b=47.4 GB, muse-glimmer-30b=19.0 GB | router tier contract §"Installed local models" | verified by read |

**The router currently registers only 3 entries covering 2 distinct models.**
`qwen2.5:72b` is deliberately unregistered (47.4 GB + 19.9 GB > 64 GB RAM).

---

## 4. The gaps this design must close

**G1 — `system` is not a tier.**
The router has `light|medium|heavy|none|cloud`. A fourth *capability* tier named
`system` — the harness's own judgment calls, bound to the most capable model the
hardware can hold — does not exist. Options: (a) add `system` to `ModelTier`
and map it to a weight class; (b) define `system` as a CLI-side *role* that
resolves to `heavy` on capable hardware and `medium` on constrained hardware;
(c) define it as a distinct router weight. This is a **router-side decision**,
not a CLI-side one. Design must pick and justify, and note the blast radius.

**G2 — there is no hardware-aware tier→model table.**
`specs/local-model-workflows.md` R6 already calls for shipping one with the flow
runtime, independent of Polly-Router, and validating tier targets at flow-load
time and failing loudly. **The CLI depends on exactly this piece.** It should
either produce it or consume it — not duplicate it.

**G3 — local-first policy lives in two places with no single compiler.**
Today: `metadata.localOnly` (per-request) and `modes.json` (per-session). The
CLI needs ONE user-editable policy file that compiles into both, so the CLI
cannot drift from the router, and so the user can add cloud providers without
being able to silently defeat local-first.

**G4 — terminal renderer is new.**
No terminal-graphics precedent exists in this workspace. Polly-Router's only
dashboard is `dashboard.html` (web). Terminal graphics need a decision on
library (no dependency precedent on disk), colour handling, and what "custom"
means — generated per-user layout vs. a fixed renderer with per-user content.

**G5 — "conversational on every invocation" vs. local-first economics.**
Every invocation becoming a model call is a per-turn tax and breaks R1 in
spirit. The Lexicographer's own governing rule is: *if a step can be decided by
a script, it is a script step.* The consistent reading: steady-state invocation
is a **deterministic render with zero model calls**, with conversation reserved
for first-run onboarding and genuine decision points. The design must address
this tension explicitly rather than assume it away.

**G6 — the enforced directory structure is report-only today.**
`scripts/workspace-linter.sh` explicitly does not move or delete anything. R7
says *rigorously enforced*. The design must decide whether the CLI's linter
enforces (blocks) or reports, and what the escape hatch is.

**G7 — "workspace type hierarchy" is undefined.**
The registry has a *hardening checklist* but no *type taxonomy* that determines
what a workspace of type X may contain. The CLI's R7 needs a typed hierarchy.

---

## 5. Constraints the design MUST respect

1. **Local-first is a standing policy, not a preference.** See
   `main/memory/local-first-policy.md` — never route pipeline work to a cloud
   model; cloud is a fallback of last resort, never a default.
2. **Do not duplicate Syntaxis.** If a capability exists in
   `projects/syntaxis/`, the CLI consumes it. The CLI's job is the *product
   layer*: onboarding, templates, policy, directory enforcement, rendering,
   and the conversation surface.
3. **Do not fork the tier contract.** `router-tier-contract.md` is the shared
   source of truth for the flow↔router integration; both lanes code against it.
4. **Every claim in a design document must be marked verified / assumed /
   unverified.** The Lexicographer's house rule: "You distinguish verified
   (ran in the real environment), tested (loaded clean), and assumed (looks
   right) — and say which is which in every delivery." A design doc that
   asserts unverified capability is worse than no design doc.
5. **Human gates stay human gates.** The Lexicographer does not promote without
   explicit human approval, and an agent signing its own flow defeats the trust
   boundary. The CLI must not automate the approval boundary.
6. **Cite real paths.** Every referenced file, flag, and function must be
   verifiable at the stated path. No invented APIs.

---

## 6. Work plan

| # | Work | Owner | Output | Write scope |
|---|---|---|---|---|
| W1 | CLI architecture: entrypoint, command surface, module layout, workspace type hierarchy, enforcement model, terminal renderer design | `code-architect` | `ARCHITECTURE.md` | `projects/lexicographer-cli/ARCHITECTURE.md` only |
| W2 | Syntaxis integration contract: how the CLI runs Syntaxis under the hood, the hardware→tier→model table, the learn-over-time loop as a product surface, the local-first policy compiler | `the-lexicographer` | `SYNTAXIS-INTEGRATION.md` | `projects/lexicographer-cli/SYNTAXIS-INTEGRATION.md` only |
| W3 | Independent adversarial audit of W1+W2 against the constraints in §5 | delegated after W1+W2 land | `reports/architecture-gap-audit.md` | `projects/lexicographer-cli/reports/` only |
| W4 | Synthesis: a single build plan with a first slice that is honest about what it depends on | `main` | `DESIGN.md` | `projects/lexicographer-cli/DESIGN.md` only |

**W3 does not start until W1 and W2 have landed.** W3 audits the artifacts on
disk, not the plans in the air.

---

## 7. Open questions for Brett

These are **not** blocking W1/W2 — they are recorded so the design states a
position rather than silently assuming one. Resolve before any build starts.

1. **Is `system` a tier, a role, or a weight class?** (G1 — affects the router.)
2. **Is the CLI a single binary, a Python entrypoint, or a Node CLI?** The
   Syntaxis substrate is split: flow runner is Python, packs/runtime are Node.
   The CLI will inherit that split.
3. **Where does the CLI live** — `projects/lexicographer-cli/` in the main
   workspace, or its own agent workspace (`workspace-<name>/`) with a
   specialist that owns it?
4. **Does the CLI run Syntaxis in-process, or shell out to `flow_runner.py`?**
   In-process buys a clean API; shelling out buys isolation and the existing
   human-gate semantics.
5. **Is the "system" tier allowed to be a cloud model at all?** Local-first
   says no by default; the cloud-wiring requirement says the user can opt in.
   Which wins, and under what explicit condition?
6. **What is the minimum useful first slice?** A plausible answer is: hardware
   probe → tier template generation → enforced directory skeleton → a
   deterministic status render. Zero model calls, and it exercises R3, R7, and
   R5. Alternative answer: onboard-one-domain end to end, which exercises R2,
   R6, R8, R9 but needs G2 and G3 first.
