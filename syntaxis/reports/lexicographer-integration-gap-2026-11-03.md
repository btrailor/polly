# The Lexicographer's Syntaxis integration — the actual gap

**Written:** 2026-11-03 · in response to Brett's correction of the intent.

> "Lexicographer is the agent that builds capabilities through the Syntaxis
> network if you will. So if I have a building a design engine, Lexicographer's
> job is to build out that engine in an integrated fashion that uses our Syntaxis
> network so that my hardware is utilized and so that cloud/frontier models are
> not needed. The intention was to optimize the work that the Lexicographer does
> on any given integration such that it itself is Syntaxis integrated."

## What I got wrong

I had been measuring "did the Lexicographer produce a second validated domain?"
That is a **good** question but it is not **this** question.

The stated intention is about the Lexicographer's **own method of work**, not
about how many domains it has finished. The Lexicographer is supposed to be the
first consumer of the Syntaxis network it helps build: every integration it
performs should itself run as a **flow** — deterministic steps as `script`,
inference only where genuinely necessary as `infer`, with per-step tiers
resolved to local models by Polly Router, and an **epitome** carrying state
forward so nothing has to be re-read.

**Measured against that intent, the answer is: barely at all.**

## The measurement

### 1. The Lexicographer's own procedure references no Syntaxis tools

`PROCEDURES.md` sections and which Syntaxis tools they mention:

```
section                            tools referenced
1. Spin up a new pack              -- NONE --
2. Validate a pack entry           -- NONE --
3. Run deterministic mutation      -- NONE --
4. Promote after human review      -- NONE --
5. Fold back corrections           confidence
6. Pre-Validation Hooks (JS/TS)    hooks, budgets
7. Auto-extraction pass            confidence
Update Rituals                     -- NONE --
```

21 Syntaxis-tool mentions in the whole file, and **none of the four core
procedures** — spin up, validate, mutate, promote — references any Syntaxis
tool. The procedure is written as prose instructions, which is the opposite of
what a flow is.

### 2. None of the Lexicographer's own pipeline steps is a flow step

```
step                        script                        in a flow?
stage candidates            stage-and-review.js           no
render gallery              render-staged-svgs.js         no
build review queue          build-review-queue.py         no
promote approved            promote-reviewed.js           no
A/B validate                run-ab-validation.js          no
scan DO NOT violations      scan-do-not-violations.js     no
```

Four live flows exist — `scene-dispatch-model-control`, `story-idea-capture`,
`story-idea-world-domain`, `syntaxis-self-audit`. All four are **for other
consumers** (the Loom, the story pipeline) or are a self-audit of the framework.
**Not one flow runs the Lexicographer's own work.**

### 3. The cost-control mechanism is bypassed

The growth cron sets `OPENCLAW_MODE=syntaxis` (routing.target=local, flags
absolute) — so that one path is local-first. But that is a **crudely** applied
local-first, not the tiered mechanism:

| | intended mechanism | what actually happens |
|---|---|---|
| Inference placement | per-step `kind: infer` inside a flow | the whole cron is one shell script |
| Model choice | per-step `tier` → Polly Router → local model | the agent turn picks its own model |
| Cost floor | a flow with 1 infer step out of 6 | the agent turn is a general model turn |
| State passing | epitome (deltas, symbols, paths) | the agent re-reads files |
| Reuse | one flow spec, many integrations | every integration is bespoke prose |

**The irony worth naming: the Lexicographer built the tier contract, the flow
runner, the epitome, and the gates — and then runs its own work outside all of
them.**

### 4. The Lexicographer has no codemap

Registered codemaps: `aleph`, `norns-lua`, `norns-matron`, `norns-scripts`,
`syntaxis`. **There is no `the-lexicographer` codemap.** So the agent that
maintains the framework has no map of its own workspace — and the `syntaxis`
codemap covers the *project*, not the *agent*.

## What is already true that makes this fixable

Good news, measured:

1. **The mechanism exists and works.** 4 live flows, each correctly using
   script-vs-infer with `tier: light` and the human approval gate. The
   `syntaxis-self-audit` flow is the pattern to copy: 5 script steps, 1 infer
   step, all local.
2. **The Lexicographer's pipeline is already mostly deterministic.** Stage,
   render, build-queue, promote, scan — all scripts, no inference needed. That
   is exactly the `script` step kind.
3. **The one place inference IS needed** — judging a candidate by eye, writing
   the review note, the A/B verdict — is precisely an `infer` step with
   `tier: light`.
4. **The integration skill already prescribes it.** `the-lexicographer-syntaxis-integration`
   SKILL.md is 13,361 bytes and describes the flow/epitome/tier mental model in
   full. The Lexicographer knows how to do this. It just isn't doing it to
   itself.

## What to build

### 1. A `lexicographer-growth` flow — the flagship demonstration

Take the growth pipeline and express it as a flow:

| step | kind | notes |
|---|---|---|
| inventory packs + staging | script | deterministic |
| stage candidates | script | `stage-and-review.js` |
| render gallery | script | `render-staged-svgs.js` |
| build review queue | script | `build-review-queue.py` |
| scan DO NOT violations | script | `scan-do-not-violations.js` |
| **judge candidates + write review notes** | **infer** | `tier: light` — the one place a model is needed |
| **epitome** | — | deltas, new candidate ids, scores, paths — never raw bodies |

That is **6 script steps, 1 infer step**, running entirely on local hardware
via Polly Router. It is precisely the shape of `syntaxis-self-audit`, and it is
the same discipline the Loom flows already use.

**This is the single highest-value build in the whole project**, because it does
three things at once: it makes the Lexicographer's own work local-first and
cheap; it proves the flow mechanism on the framework's own creator; and it
gives every future domain a template to copy.

### 2. An `lexicographer-review` flow for the A/B step

`run-ab-validation.js` is 84% pack-agnostic. Once its prompts and report
template live in the pack, the A/B becomes a flow: script steps to build both
arms, one `infer` per prompt with `tier: light`, script steps to score and
write the verdict. The verdict is deterministic once the runs exist.

### 3. A `the-lexicographer` codemap

The agent that maintains the framework should have a map of its own workspace —
its procedures, its inboxes, its validation logs, the specialists it feeds. It
is registered for `syntaxis` (the project) but not for itself.

### 4. Rewrite PROCEDURES.md as flow references

Each procedure section should name the flow that implements it, so "spin up a
pack" points at a spec rather than at prose. This is what makes the method
transferable to a new domain *and* keeps the agent honest about what is
scripted.

### 5. The domain-onboarding flow (from the previous audit)

The second-domain question still stands, and it now has a natural home: a
`lexicographer-onboard-domain` flow whose steps are the 7-step procedure, with
the bespoke parts (delivery decision, ground truth) as `gate` steps that a
human or a script can satisfy.

## The answer to Brett's question

**Are we building the capability or the framework? We have been building the
framework — and building it *beside* the Lexicographer rather than *through* it.**

The Syntaxis network is real and good: flows, tiers, gates, epitome, the human
approval binding, local-first routing. The Lexicographer — the agent that
*builds capabilities* — is the one consumer that does not use it. Every other
consumer in the system does.

**So yes: the mark is being missed, and the fix is the Lexicographer's own
pipeline becoming a flow.** Not because the framework is wrong, but because the
framework's own author is the one working outside it. The `syntaxis-self-audit`
flow already proves the shape; the growth pipeline is the same job with more
steps.
