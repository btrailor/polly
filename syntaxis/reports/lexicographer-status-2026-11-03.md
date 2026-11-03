# The Lexicographer — where it stands against the original intention

**Assessed:** 2026-11-03 · for Brett Gershon

## What the original intention was

From the Lexicographer's DOMAIN.md:

> **Domain**: Agent augmentation through small, validated packs of domain knowledge.

Four core responsibilities: (1) build lexicons and Syntaxis packs, (2) **validate
before declaring** — every entry must beat the bare model in A/B, pass through the
specialist agent path, and survive ground-truth interaction, (3) run the correction
loop, (4) maintain the Syntaxis framework reference implementation.

The measure of success is stated plainly: a pack must **change small-model behavior**.

## The honest scorecard

| Capability | State | Evidence |
|---|---|---|
| Framework: runtime, spec, conductor, hooks, codemaps, scaffolds, budgets | **Built** | 7 tools, SPEC §1–§11, all live-tested |
| Packs exist | **3** | spatial-composition (25 entries), norns-lua (5), creative-prose (7) |
| Mutation engine + human-gated promotion | **Built, now working end to end** | 10 promoted 2026-11-02; density gate + queue rebuild 2026-11-03 |
| Cross-tool integration (§11 matrix) | **Complete** | all 6 gaps closed 2026-09-15/16 |
| **A/B validation of the flagship pack** | **NOT DONE** | `run-ab-validation.js` defaults to `norns-lua`; no spatial-composition report exists |
| **Specialist agent path** | **Only norns-specialist exists** | no specialist for spatial-composition or creative-prose |
| **Ground-truth interaction** | **NOT DONE** | norns: "Remaining (non-blocking): ground-truth testing on norns hardware" |
| **Correction loop at scale** | **Proven on one specialist** | norns only: 17 violations detected, 17 true positives, 0 false positives |
| Open-source publication | **Not started** | SPEC §12 lists what is publishable; no repo, no MIT LICENSE file, no registry |

## The finding that matters most

**`spatial-composition.inject()` returns 0 characters.**

Measured directly across all three packs:

```
spatial-composition    inject() -> 0 chars
norns-lua              inject() -> 11868 chars
creative-prose          inject() -> 39834 chars
```

This is not a bug — it is what the pack *is*. Per SPEC §3.1, `technique` entries are
"deterministic functions/recipes that transform an input plan into output structures.
**No AI inference at consumption time.**" They are a *geometry library*, not
model-facing knowledge. `spatial-composition` has **0** `pattern` entries and **0**
entries with a `body`.

The technique entries do carry a one-line description from their JS module —
`asymmetric-balance`: *"Off-center mass with counterweight; visual weight is
intentionally unequal."* That is a label, not knowledge: it names the move without
telling a model *when to use it, what it costs, or what to avoid*. It is not what
`norns-lua` entries carry, and it is not what `inject()` consumes.

And the 13 technique IDs (`003`, `011`, `035`, …) reference **no registry anywhere in
the codebase** — verified by resolving each one against every pack manifest: none
matches an entry id. They are inherited and copied, and point at nothing.

**So the flagship pack has never been consumed by a model in the way the Lexicographer's
own method requires.** It has been scored, reviewed by eye, and promoted — but
nothing has measured whether it makes a model better at composing space.

That is the gap between "the pipeline works" and "the pack works."

### What the growth engine is actually optimizing

The mutation engine blends technique entries to produce more technique entries. A
blend of two techniques is still a technique. **The engine can grow the pack
indefinitely without ever producing model-facing knowledge.**

Two consequences follow:

1. **The technique IDs are decorative.** They are copied from parent entries and
   inherited; they point at nothing. `C-202644-003` claims techniques 003, 007, 016
   and those IDs resolve to no definition.
2. **Promoting 10 more entries (done yesterday) does not advance the stated goal.**
   It improves a geometry library. The Lexicographer's mission is agent augmentation.

This reframes yesterday's work. It was real and it was correct — the density
problem was genuine, the review was genuine, and the promotion pipeline had a real
bug. But it was *necessary infrastructure work*, not movement on the north star.

## The one pack that proves the method

`norns-lua` is the proof that the Lexicographer's method works:

- 5 pattern entries with real body text
- **A/B validated**: 3 prompts × 2 runs vs `qwen2.5-coder:32b`, 87.5% violation
  reduction (8 bare → 1 with-pack)
- Passes through the specialist agent path
- Fed a correction loop that detected 17 real violations with 0 false positives
- Exported as 5 flat skills: `norns-screen`, `norns-params`, `norns-clock`,
  `norns-engine-interface`, `norns-script-lifecycle`

**Everything that makes the Lexicographer valuable was demonstrated on the pack with
5 entries, and not on the pack with 25.**

## The mirror is stale

`~/.openclaw/skills/knowledge/syntaxis_packs_src/` — the derived per-entry markdown
the knowledge skill indexes — still holds **15** spatial-composition entries. The
10 promoted yesterday are missing. `src/syntaxis_indexer.py` *does* clean and
regenerate correctly (it unlinks all `.md` first), but it is **not invoked by any
cron** and was never run after the promotions. The knowledge skill is serving a
pre-promotion view of the pack.

## What is still open, ranked by leverage

### 1. Give the flagship pack a model-facing surface — highest leverage

The technique library is fine and stays. What is missing is the layer that turns
"there is a `tension-line` technique" into "here is how to use it." Two options:

- **(a) Add `pattern` entries to the spatial-composition pack.** Each pattern entry
  would carry body text: when to use the technique, what it looks like, what it
  costs, what to avoid. This is what `norns-lua` does and it is already
  A/B-validated as a method. Estimated: 5–8 patterns over the 13 techniques.
- **(b) Build the technique registry the IDs imply.** A canonical file mapping
  `003` → name → when-to-use → do-not. Then technique IDs mean something and can be
  cross-referenced from any pack.

Option (a) is the one that changes model behavior. Option (b) is the one that makes
the pack honest.

### 2. A/B validate whatever surface gets built

The method already exists: `scripts/run-ab-validation.js` takes `--pack`. It has
never been pointed at spatial-composition because there was nothing to inject. Once
(a) lands, it can be run. This is the step that converts "a pack" into "a validated
pack," which is the Lexicographer's own definition of done.

### 3. Refresh the knowledge-skill mirror — small, concrete, already-built

`src/syntaxis_indexer.py` works; it just needs to run, and to run on a schedule
after every promotion. Ten promoted entries are currently invisible to the knowledge
skill.

### 4. A specialist for the second domain

`norns-specialist` is the only one. The correction loop and the "pass through the
specialist agent path" requirement are both unexercised for spatial-composition and
creative-prose.

### 5. Fix the technique IDs

Either back them with a registry, or drop them. Right now they imply a shared
vocabulary that does not exist.

### 6. Publish

SPEC §12 names what is publishable: the runtime, `contextBudget.js`, `conductor.py`,
the packs, the scaffolds, the domain packs, `codemap.sh`, `callgraph.py`, the hooks,
`confidenceScorer.ts`. That is a real, coherent open-source toolkit. There is no
LICENSE file, no README, no repo, no registry. The packs are MIT-licensed in intent
only.

## The one-line version

**The framework is done and the pipeline works — yesterday proved the pipeline works.
But the flagship pack still has no model-facing surface, so the Lexicographer has
never demonstrated its stated purpose on the pack it is named for. The highest-leverage
next move is to write `pattern` entries for spatial-composition and A/B them, because
that is precisely what worked for `norns-lua` — and it is the only step that closes the
gap between "the pack exists" and "the pack changes model behavior."**
