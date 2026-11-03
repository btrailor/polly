# 2026-11-03 — The Lexicographer's actual intention (Brett's correction)

Brett, correcting my framing:

> "Remember we were thinking about script chains (now flows) and utilizing
> inference only in parts of processes where it is absolutely necessary. These
> are additions we recently made to Syntaxis (formerly codemaps, preflight hooks,
> etc). Lexicographer is the agent that builds capabilities through the Syntaxis
> network if you will. So if I have a building a design engine, Lexicographer's
> job is to build out that engine in an integrated fashion that uses our Syntaxis
> network so that my hardware is utilized and so that cloud/frontier models are
> not needed. The intention was to optimize the work that the Lexicographer does
> on any given integration such that it itself is Syntaxis integrated."

## What I got wrong

I had been measuring "did the Lexicographer finish a second validated domain?"
That's a good question but not this one. The intent is about the
**Lexicographer's own method of work**, not its output count.

## The measurement — its own Syntaxis integration is ~zero

**PROCEDURES.md** — Syntaxis tools referenced per section:
```
1. Spin up a new pack          -- NONE --
2. Validate a pack entry       -- NONE --
3. Run deterministic mutation  -- NONE --
4. Promote after human review  -- NONE --
5. Fold back corrections       confidence
6. Pre-Validation Hooks        hooks, budgets
7. Auto-extraction pass        confidence
```
None of the four core procedures references any Syntaxis tool.

**Pipeline steps that are flow steps:**
```
stage / render / build-queue / promote / A/B / scan  →  none
```
All 4 live flows (`scene-dispatch-model-control`, `story-idea-capture`,
`story-idea-world-domain`, `syntaxis-self-audit`) serve other consumers or
audit the framework. **None runs the Lexicographer's own work.**

**Tier/epitome bypassed:** the growth cron is one shell script, not a flow
with per-step tiers. The cron sets `OPENCLAW_MODE=syntaxis` — crude local-first
for one path — but per-step model choice, epitome state passing, and reuse are
all unused.

**No `the-lexicographer` codemap** (only `syntaxis`, the project).

## The irony worth naming

The Lexicographer built the tier contract, the flow runner, the epitome, and the
gates — **and then runs its own work outside all of them.** Every other consumer
in the system does.

## Why it's fixable

The pipeline is already almost entirely deterministic. **6 script steps + 1
infer step** — and the infer is exactly the one place a model is genuinely
needed (judging candidates by eye, writing review notes), at `tier: light`.
Same shape as `syntaxis-self-audit` (5 script, 1 infer, all local).

Verified the mechanism is real and complete: flow specs carry
`{flowId, description, domain, workspace, defaultTier, budgetHint, epitome,
steps}`; the epitome carries `state_delta, gate_results, artifact_paths,
failure_class` and excludes `raw_stdout, file_bodies, full_state, full_logs,
prose`; `flow_runner.py` builds it.

## The build list

1. **`lexicographer-growth` flow** — highest value. Makes the agent's own work
   local-first AND proves the flow mechanism on the framework's own author.
2. **`lexicographer-review` flow** for the A/B step (84% of the runner is
   already pack-agnostic).
3. **`the-lexicographer` codemap.**
4. **Rewrite PROCEDURES.md to reference flows** — makes a new domain copyable.
5. Then the domain-onboarding flow.

## The answer

We have been building the framework *beside* the Lexicographer rather than
*through* it. The mark is being missed not because the framework is wrong, but
because the framework's own author is the one working outside it.

Report: `projects/syntaxis/reports/lexicographer-integration-gap-2026-11-03.md`

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
