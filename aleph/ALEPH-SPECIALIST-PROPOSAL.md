# Proposal: an Aleph specialist agent

**Date:** 2026-11-08
**Status:** PROPOSAL — for Brett's decision. Nothing is implemented.
**Author:** the-lexicographer (per `LEXICOGRAPHER-PROMPT.md`: "Do not create or
modify an Aleph specialist agent without instruction... Flag it as a decision
for Brett.")

---

## 1. The shape

A specialist agent mirroring `norns-specialist`, with one difference that
matters: **the aleph-bees skills are installed and loadable today, but no
agent's allowlist names them.** So the first thing this agent does is make
the pack reachable.

```
~/.openclaw/workspace-aleph-specialist/
  IDENTITY.md      The specialist's name, role, category, domain
  SOUL.md          Persona and tone
  AGENTS.md        Operating procedure: how to use the pack, what to check
  DOMAIN.md        Aleph/BEES territory and boundaries
  TOOLS.md         The INJECT ARTIFACT (see §3)
  STATE.md         Work state
  USER.md          Brett's preferences (starts empty)
  DREAMS.md        Aspiration notes
  lexicon-inbox.md Corrections from this specialist -> the Lexicographer
```

**`openclaw.json` entry:**

```json
{
  "id": "aleph-specialist",
  "name": "Aleph Specialist",
  "workspace": "~/.openclaw/workspace-aleph-specialist",
  "skills": [
    "aleph-bees-codemap",
    "aleph-bees-operator",
    "aleph-bees-event-system",
    "aleph-bees-monome-focus",
    "aleph-avr32-build",
    "aleph-bfin-module",
    "aleph-scene-format"
  ],
  "model": "ollamapro/qwen2.5-coder:32b",
  "tools": { "profile": "coding" }
}
```

The seven skills are already installed at `~/.openclaw/workspace/skills/`
and verified byte-identical to the canonical pack (`fold_back.py --mode
check` reports `[same]` for all seven).

## 2. Why a specialist and not just an allowlist addition

The norns pattern is a specialist because the domain needs **a single owner**
for its corrections. The norns inbox has 12 open entries, all corrections
from one specialist's deliveries. That loop works because there is exactly
one place corrections come from and one place they land.

An Aleph specialist gives the same property: the operator/Blackfin/scene
work has a single throat, and `lexicon-inbox.md` becomes the correction
channel — which is also the input the S6 confidence checks need.

**Without a specialist, the Aleph pack has no correction channel at all.**
The S6 checks were calibrated against nine answers from a *direct API call*,
not from an agent's working life. An agent would produce different failure
shapes — the ones that only appear when a model can *act* rather than
merely answer.

## 3. The delivery architecture: inject, not tool-loading

**Inject mode.** The seven skills total **28,682 chars**, against a
`bootstrapMaxChars` budget of 60,000 total and 20,000 per file (largest
file 4,766). Inject mode sidesteps the tool-protocol problem entirely.

**Why not tool-loading:** the S5 demonstration used a direct API call with
the pack as a system message, because `qwen2.5-coder:32b` has never emitted
OpenClaw tool calls — it narrates them as plain text. A tool-loading
specialist would fail at the protocol, not at the reasoning. Inject mode
is the *proven* path for this model.

**The measure of whether inject is right:** the bare arm scored 14.00/21
with 1,651 prompt tokens. The full-context arm scored 15.67/21 with 9,609.
**5.8x the context for a difference inside the noise floor.** That is
measured on this model and this pack, and it is the strongest argument
against loading all seven skills by default.

**The proposal that follows from it:** make the pack's use *selective*.
`aleph-bees-codemap` is the navigation layer and is `requires`-linked by
the others, so it loads first; the operator/event/focus entries load when
the task is in that territory. A per-task subset cuts the context cost
without changing the content.

## 4. What the specialist is FOR

Not for answering questions about Aleph. **For writing Aleph code.**

The canonical task — the one S5 used, and the one the pack's highest-value
entry is about — is adding a BEES operator. That task is mechanical, highly
templated, and mechanically verifiable, which is exactly the profile where
a local model succeeds given a codemap, a pack, and a compile gate.

The specialist's loop:

1. Read the task. Load the pack entries the task touches.
2. Use the **aleph conductor domain** to check the work — the gates read
   the tree, not the agent's description of it:
   - `symbol-registered` — the operator registration contract
   - `event-contract` — the handler table contract
   - `c-compile` / `c-link` — the build, in the container
   - `obj-diff` — did the change touch only what it meant to?
3. Report what the gates said, not what the agent believes.

**The `add_operator` action exists for exactly this.** S5 built it and
wired it into the domain; this agent is its first user.

## 5. The known cost, stated plainly

**The compile gate is slow (minutes) and stateful.** A containerised BEES
build takes minutes, and the gates have a hard **15-second** timeout while
the actions allow **1800** seconds. The split is:

```
capture_build.sh   (the ACTION)  ->  build_dir/meta.json, build.log,
                                          artifacts/, tree/
c-compile.py       (the GATE)    ->  reads the report, decides
c-link.py          (the GATE)    ->  reads the map, decides
```

The cost is real: **the gate is only as fresh as the last build.**
`c-compile` therefore verifies the report still describes the tree as it is
*now* — same git HEAD, same dirty state — and fails loudly when it does
not. A stale report is a failure, not a pass.

**Practical consequence for a specialist:** a compile-gated loop is a
different shape from a lint-gated one. The parse-only actions
(`list_operators`, `describe_focus_model`) finish in under a second and
should carry the inner loop; the container build is the outer loop.

## 6. The known gap: the pack has never beaten the bare model

**State it before anyone builds the agent, because it bears on whether the
agent helps.**

The S5 demonstration found **no significant difference** between the arms:

| Arm | Prompt tok | Score |
|---|---|---|
| pack + recipe | 10,205 | 12.33/21 |
| pack only | 9,609 | 15.67/21 |
| bare | 1,651 | 14.00/21 |

Noise floor: **6**. Largest arm difference: **2.67**. All inside the noise.

**5.8x the tokens for no measurable gain.** That is a claim about this
model, on one task, in nine answers — and it is the claim the evidence
supports. Two explanations remain and the run cannot separate them:

1. The pack's content does not help *this* task. Which is odd: adding a
   BEES operator is `aleph-bees-operator`'s own subject, so it should show
   up here first.
2. The measurement is not sensitive enough to resolve a small real effect.

**The specialist is the instrument that distinguishes them.** An agent
does more than answer — it acts, iterates, and fails in ways a single
generation does not. A specialist produces the failure corpus the pack's
own checks need, which is the same loop the norns specialist has run since
July.

**So the recommendation is: build the specialist, and treat the first
months of its inbox as the real measurement of the pack.** Not because the
pack is proven, but because a specialist is what turns "structurally
sound" into "measured."

## 7. What I need from Brett

1. **The agent itself** — create it, or approve it for creation. It needs a
   name, a persona, and a model. The norns specialist's shape is the
   precedent.
2. **The model.** `qwen2.5-coder:32b` is what the pack was calibrated
   against, and it is what the local tier serves.
3. **The hardware.** Ground truth needs the physical Aleph — loading a
   scene, exercising the interactive surface. **"Loading clean is not
   passing."** That is Brett's hardware and Brett's time; the domain can
   stage the request but not perform it.
4. **The corpus.** If the specialist runs, its inbox becomes the failure
   corpus, and the four opt-in S6 checks can be measured rather than
   argued about.

## 8. What I have NOT done, and will not without instruction

- Created the agent or touched `openclaw.json`.
- Modified `~/aleph` — it is read-only for this work, and the tree is
  clean at baseline HEAD `3c1601ef`.
- Promoted anything into the pack. The pack's `staging/` and `review/`
  directories now exist, so candidates have somewhere to wait, but
  promotion still requires explicit approval.
- Touched the norns or creative-prose inboxes. Their 12 and 1 open entries
  belong to those domains.
