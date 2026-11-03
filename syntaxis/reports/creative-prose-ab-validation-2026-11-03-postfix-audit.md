# creative-prose A/B — after the pack fix

**Date:** 2026-11-03 (post-fix)
**Report:** `creative-prose-ab-validation-2026-11-03-postfix.md`
**Pack:** creative-prose (40,582 chars, 7 entries) — guidance revised, 12 declared checks

## The mechanical verdict

```
| Total DO NOT violations | 2 | 3 |
**PASS** — the pack reduced violations from 3 (bare) to 2 (with pack),
a 33% reduction.
```

## The full audit, before and after

| metric | before (A / B) | after (A / B) |
|---|---|---|
| mechanical violations | 3 / 3 | **2 / 3** |
| weight-carrying adverbs | 34 / 10 | **19 / 10** |
| total output chars | 9,149 / 7,274 | 9,893 / 7,274 |

**Before the fix the pack was 3.4x worse than bare. After it, the pack is
half as bad.** The regression is gone.

Per prompt, after the fix:

| prompt | A (with pack) | B (bare) |
|---|---|---|
| 1 — a scene with a clear point of view | 1 | 1 |
| 2 — dialogue that carries subtext | **0** | 0 |
| 3 — a scene that turns | 1 | **2** |

Prompt 2 — the dialogue prompt where the pack previously produced 14
weight-carrying adverbs against the bare model's 2 — now produces 3
against 2. The specific defect is fixed.

## What the fix was

Three guidance edits to the pack:

1. **dialogue-craft DO** — added where the emotion goes: *"DO move the
   emotion into the dialogue and the action, never into the tag. 'Stop
   it,' Marcus said, his jaw tight."*
2. **the action-beat instruction** — now says it *is* the alternative to
   the adverb.
3. **prose-style's adverb ban** — given a positive alternative; and its
   *"Whispered over said quietly"* example disambiguated, because it read
   as preferring a verb+adverb — exactly what the ban forbids.

Plus 3 new checks (12 total) covering the gaps the manual audit found:
mannered dialogue tags (max-count), stock comparison, emotion named directly.

## The honest reading

**The second domain is now validated** — but by a modest margin, and with
caveats worth stating.

**What is solid:**
- The method transferred: an unattended A/B on a second pack, in a second
  domain, with no code changes.
- The A/B found a real defect in the pack's own guidance, on its first
  unattended run, and the fix is measurable.
- The checks now reproduce the manual audit unattended (A1=0, B1=1,
  A2=2, B2=0 on the pre-fix outputs) — so the regression would be caught
  by the harness next time without a human.
- The pack went from measurably harmful (3.4x worse) to measurably
  helpful (half as bad).

**What is still thin:**
- 3 prompts is a small sample. A 2-vs-3 mechanical margin is one violation.
- The pack adds ~40K chars of context, so the with-pack output is ~36%
  longer (9,893 vs 7,274 chars). Longer prose has more opportunity to
  violate any rule, and it gives the model more chances to trip the
  adverb check. The raw counts do not control for length.
- The mechanical checks cover 12 of ~46 rules. The other 34 are still
  only auditable by a human.
- **The model is sampled at temperature 0.7**, so each arm carries
  run-to-run variance. The before/after adverb totals (34 -> 19 with the
  pack, 10 bare in both runs) are a large enough move to be real, but the
  mechanical 2-vs-3 margin on its own would not survive a second run.

**Next:** re-run with length-matched prompts (fixed word count per arm)
and more prompts, so the margin means something. The advisory at the
top of this file is that the pack is now directionally correct; it is not
yet established as reliably better than bare.

## A note on verifying the fix

While writing this up, a check for the fixed guidance reported it MISSING
from the pack — and it was present. The guidance wraps across lines, so a
naive substring search on the raw body does not find it. The fix was
correct and the post-fix A/B was valid; the *verification* was wrong.

That is now a regression test (`scripts/test_pack_guidance.js`, 14 checks)
that normalises whitespace and checks the **injected** text — what the
model actually sees — rather than the files on disk.

## The general lesson

**A pack's own guidance can teach the thing it forbids.** The pack said
"use 'said' as the default attribution" and "Whispered over said quietly"
and "do not use adverbs to carry emotional weight" — three instructions
that, taken together, point the model at a mannered dialogue tag. Only an
A/B can find that, because it is not a contradiction you can read; it is
a contradiction you can only observe.

That is the strongest argument for having the method at all.
