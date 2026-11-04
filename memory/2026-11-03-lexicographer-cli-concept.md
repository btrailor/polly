# 2026-11-03 — Brett's concept: the Lexicographer CLI (local-first agent harness)

**Observed:** 2026-11-03 · **Status:** active (concept, not yet approved to build)

Brett's idea, stated after noon on 2026-11-03 (captured 21:37 EST):

> A CLI application that turns the Lexicographer agent concept into a custom
> **local-model-first agent harness**:
>
> 1. Uses the Lexicographer's principles to build workflows for the user's
>    particular kinds of work, refined iteratively over time.
> 2. Onboards the user through **hardware-specific agent templates**, which use
>    Polly-Router's **light / medium / heavy / system** tiers, chosen to be
>    consistent with what the user's hardware allows.
> 3. Generates **custom CLI terminal graphics** that capture what is useful for
>    monitoring the whole custom system.
> 4. Is **explicit in its learn-over-time orientation**.
> 5. Uses a **rigorously enforced directory structure** with a workspace type
>    hierarchy.
> 6. **Whenever the CLI is invoked it prompts the user conversationally.**
> 7. **Runs Syntaxis under the hood** — and will improve as Syntaxis improves.
> 8. Users can **wire cloud model APIs** through an internally consistent,
>    user-configurable set of rules/guidelines that **protect the local-first
>    philosophy**.

## The honest assessment (main's read, 2026-11-03)

Most of the substrate already exists and is *verified*, which changes what this
idea is. It is a **product layer over existing infrastructure**, not a new
engine. The gaps are narrower and more specific than "build a CLI".

**Already built and reusable:**

| CLI need | Existing substrate | Path |
|---|---|---|
| Runs Syntaxis under the hood | flow runner: script steps vs infer steps, epitome, gates, `--tier` override | `projects/syntaxis/conductor/flow_runner.py` |
| Polly-Router tiers | `ModelTier = light\|medium\|heavy\|none\|cloud`, tier→model contract | `polly-router/src/types.ts`, `projects/syntaxis/specs/router-tier-contract.md` |
| Protect local-first | per-request `metadata.localOnly` (stronger than a mode: per-step, not per-session); modes with `flags.absolute` | router tier contract §4; `polly-router/modes.json` |
| Learn over time | extraction → validation → correction → fold-back; lexicon inbox with confidence + recurrence | `workspace-the-lexicographer/PROCEDURES.md`, `fold_back.py` |
| Enforced directory structure | policy + report-only linter; 7-file agent workspace standard | `workspace/WORKSPACE_POLICY.md`, `scripts/workspace-linter.sh`, `REGISTRY.md` |
| Hardware-specific templates | RAM/OS probe precedent; measured RAM ceilings | `scripts/ram-baseline.sh` |

**The real gaps:**

1. **`system` is not a tier.** The router has `light|medium|heavy|none|cloud`.
   A "system" tier (harness-level judgment, the most capable model the
   hardware permits) does not exist and would need a router-side contract
   change, not just a CLI table.
2. **There is no hardware-aware tier→model table.** The router registers only
   3 entries / 2 distinct models; `qwen2.5:72b` (47.4 GB) is deliberately
   unregistered because it cannot coexist with `qwen2.5-coder:32b` (19.9 GB)
   on 64 GB. R6 in `specs/local-model-workflows.md` already calls for shipping
   this table with the flow runtime, independent of Polly-Router. **The CLI
   depends on exactly that piece.**
3. **No policy compiler.** Local-first is currently enforced in two separate
   places (`localOnly` metadata; router modes). "User-configurable rules that
   protect local-first" needs one machine-readable policy file that compiles
   into both — otherwise the CLI can drift from the router.
4. **Terminal renderer is new.** No terminal-graphics precedent exists in the
   workspace; Polly-Router's only dashboard is `dashboard.html`.
5. **Conversational-on-every-invocation conflicts with local-first economics.**
   Every invocation becoming a model call is a per-turn tax. The consistent
   reading of the Lexicographer's own rule — *if a step can be decided by a
   script, it is a script step* — means steady-state invocation should be a
   deterministic render with **zero** model calls, with conversation reserved
   for first-run onboarding and genuine decision points.

**Sequencing consequence:** the CLI's first buildable slice is the part with
the fewest dependencies — the hardware probe + tier template generator + the
enforced directory hierarchy — because it needs the tier table (gap 2) and the
policy compiler (gap 3) to be honest about local-first.

## Where it lives

- Project dir (created 2026-11-03): `projects/lexicographer-cli/`
- Design spec: `projects/lexicographer-cli/DESIGN.md`
- Independent audit: `projects/lexicographer-cli/reports/architecture-gap-audit.md`

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
