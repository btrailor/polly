# The Lexicographer: capability vs. framework

**Audit:** 2026-11-03 · in response to Brett's question — *"it feels like we are
building design engine… if we are just building the design engine without
increasing capacity of lexicographer, that is missing the mark."*

## The verdict

**Brett is right to ask, and the answer is: the capability is real but has been
demonstrated exactly once.**

The method itself is sound — 91% domain-general by marker analysis. But it has
been run end-to-end on **one domain** (norns), and the framework grew around
that one instance. The second domain (`creative-prose`) has never been completed.
So the honest statement is:

> We have built a framework with one proven use, and a proven method that has
> been used once.

That is different from "the capability is built." The distinction matters, and it
is exactly the one Brett named.

## The measurement

### Reusable capability vs. project-specific work

| | Lines |
|---|---|
| `lexicon-development` SKILL.md (the method) | 9,184 bytes, **91% domain-general** |
| Lexicographer DOMAIN.md + PROCEDURES.md | 134 lines |
| Syntaxis runtime | 1,317 lines |
| Conductor | 1,995 lines |
| SPEC.md | 1,357 lines |
| **Whole syntaxis repo** | **11,779 lines** |

The reusable surface is ~9 KB of method against ~11.8K lines of framework. That
ratio is the concern, stated numerically.

### The 7-step onboarding procedure — what is actually reusable

| Step | Tool | Verdict |
|---|---|---|
| 1. Extraction | `scan-do-not-violations.js` | **REUSABLE** (script) |
| 2. Delivery architecture | — | bespoke — a design decision per agent |
| 3. Validation (A/B) | `run-ab-validation.js --pack` | **MOSTLY REUSABLE** — 84% of the runner is pack-agnostic (measured: 68 of 428 lines are norns-shaped). The norns-specific parts are the 3 hardcoded PROMPTS, the system message, and the report template. |
| 4. Correction loop | `scan-do-not-violations.js` | **REUSABLE** (script) |
| 5. Fold-back | — | **bespoke** — hand-edit, rebuild, reinstall |
| 6. Codemap skills | `codemap-inject.sh` | **REUSABLE** (script) |
| 7. Ground truth | — | **bespoke** — needs the consumer environment |

**4 of 7 steps are automated. The 3 that are not (2, 5, 7) are exactly the ones
that repeat on every new domain.**

Step 3 is the encouraging one: pointing the A/B runner at a second pack is a
**small, well-defined generalization** — move the PROMPTS, the system message and
the report template into the pack (or a sibling file) and have the runner read
them. That is not a rewrite. The pack format already carries `governance`,
`distribution`, `license` and friends; there is simply no slot yet for the
validation prompts.

### Per-pack lifecycle status

```
pack                   entries pattern  A/B valid log specialist  consumer
creative-prose               7       7   no        no         no        no
norns-lua                    5       5  YES        no norns-specialist       yes
spatial-composition         25       0   no        no         no        no
```

**One pack has an A/B validation. One has a specialist. One has an installed
consumer.** Every other pack has entries and nothing else.

## The crucial finding: the fold-back transform is *almost* scriptable

I reverse-engineered how the 5 norns pack patterns became 5 installed
`SKILL.md` files. The relationship is precise:

**The pack body is a contiguous PREFIX of the installed skill** — 100% prefix
match on all 5 entries. The pack is the *curated injection form*; the installed
skill is the *full standalone form* (723–1,594 chars longer, with extra
explanation).

| entry | installed | pack | difference |
|---|---|---|---|
| norns-script-lifecycle | 3,014 | 2,291 | −723 (curated) |
| norns-params | 2,289 | 2,289 | identical |
| norns-engine-interface | 3,180 | 2,634 | −546 (curated) |
| norns-screen | 2,195 | 2,195 | identical |
| norns-clock | 4,040 | 2,446 | −1,594 (curated) |

Two legitimate forms, with **nothing syncing them**. The frontmatter also
diverges in a rule-able way: the skill description is the pack description plus
a `Load when…` clause.

**This means fold-back is scriptable if the pack is declared the source of
truth** — one script, `pack pattern JSON → installed SKILL.md`, with the
curation delta explicit. Today that delta lives only in hand edits.

## What "creative-prose" proves about the gap

`creative-prose` is the closest thing to a second domain, and it shows exactly
what is missing:

- 7 pattern entries, **all with real bodies** (the right shape)
- **0 installed skills** — fold-back never run
- **no A/B report**
- **no specialist agent**
- **no validation log** (PROCEDURES.md §2 step 5 requires one)
- **no ground-truth consumer**

It is seeded, not onboarded. Everything it needs is either already built
(the A/B runner takes `--pack`; the fold-back transform is mechanical) or
genuinely manual (the delivery decision, the consumer).

## What the framework work actually bought

Worth stating, because it is not nothing:

1. **The promotion gate, the density work, the queue rebuilds** — these are
   *pack maintenance* at scale, reusable across every pack. Real.
2. **The A/B runner, the correction scanner, the codemap tools** — reusable
   scripts, already written.
3. **The method itself** — `lexicon-development` is a genuinely general
   procedure with a proven reference implementation.

What they did *not* buy: a second completed domain.

## The recommendation

**One concrete, bounded task completes the proof: onboard `creative-prose` end to
end.** It is the cheapest possible demonstration that the Lexicographer is a
capability and not a norns-shaped framework, because:

- The pack already exists with 7 valid pattern entries — extraction is done.
- The fold-back transform is mechanical — write one script, and that script is
  itself the reusable capability.
- `run-ab-validation.js` is 84% pack-agnostic already; the norns-specific 16%
  is prompts and a report template that belong in the pack.
- The specialist is the only genuinely bespoke piece, and it can be minimal
  (a workspace + a validation log) for the first pass.

That produces, in one pass: the **second A/B-validated lexicon**, the
**fold-back script** (reusable forever), and the **evidence** that the method
transfers.

### Then, in order

2. **Write the fold-back script** (`pack pattern → installed SKILL.md`), with the
   curated-vs-standalone distinction explicit in the pack format. This is the
   single highest-leverage piece of *capability* code in the whole system —
   it turns step 5 from bespoke to reusable, and it makes the norns drift
   impossible.
2. **Generalize `run-ab-validation.js`** so its pack-agnostic parts are
   obviously reusable (it already takes `--pack`; the report template and the
   prompt set need to come from the pack, not be norns-shaped).
3. **Ground-truth harness** — a script that exercises a consumer. This is what
   makes step 7 repeatable rather than bespoke.
4. **Delivery architecture as a decision record** — step 2 is a human choice,
   but it can be a *recorded* one (inject vs tool-loading, budget check), so it
   stops being re-derived each time.
5. **Then** build the `syntaxis-pack` conductor domain — which is framework
   work, and should come *after* the capability is proven twice.

## The one-line version

**The method is real and 91% domain-general, but it has been completed once.
`creative-prose` is seeded and not onboarded. Onboarding it — fold-back script
plus A/B on a second pack — converts "we built a framework with one proven use"
into "we built a capability." Do that before any more framework work.**

## A note on the design-engine framing

Brett's instinct deserves a direct answer: the spatial-composition pack *is*
effectively the design engine's knowledge, and building it did build the design
engine. That is a legitimate instance of the method. The problem is not that we
built it — it is that **nothing in the pipeline was reusable *because of* it.**
The fold-back script, the A/B harness, the ground-truth harness, and the
delivery decision record are all things a second domain would have forced into
existence. They were hand-skipped for norns and hand-skipped again for
creative-prose.

That is the actual mark being missed: not that the framework is wrong, but that
the *second* instance — which is what proves the method — was never paid for.
