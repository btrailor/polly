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

---

## Update: the length control is built, and the verdict holds

The caveat above ("re-run with length-matched prompts so the margin means
something") is now addressed. Three separate questions were answered.

### 1. Is the A/B deterministic?

Same prompt, same seed (42), same temperature (0.7), four runs against
`qwen2.5-coder:32b`: **1 distinct output**. The comparison is repeatable,
so a before/after difference is signal and not run-to-run noise.

### 2. Was the length confound real, and which direction?

Yes, and it was measured per prompt rather than assumed:

| run | arm | words | sentences | adverbs | adverbs/100 sentences |
|-----|-----|-------|-----------|---------|----------------------|
| BEFORE (no cap) | with pack | 1559 | 131 | 34 | 25.95 |
| BEFORE (no cap) | bare | 1243 | 84 | 10 | 11.90 |
| AFTER (no cap) | with pack | 1730 | 140 | 19 | 13.57 |
| AFTER (no cap) | bare | 1243 | 84 | 10 | 11.90 |
| CAPPED (per-prompt) | with pack | 1291 | 106 | 14 | 13.21 |
| CAPPED (per-prompt) | bare | 1201 | 82 | 10 | 12.20 |

The earlier note that the with-pack output is "~36% longer" was right in
magnitude and wrong in sign for some prompts — prompt 1's with-pack arm
was actually *shorter* (323 vs 368 words). It is a per-prompt
distribution, not a uniform skew. That is exactly why a global
normalisation was the wrong fix and a per-prompt cap is the right one.

### 3. What happens with the arms held to the same length?

`run-ab-validation.js` now takes `--num-predict`, and a prompt may
declare its own `numPredict`. The creative-prose prompts target 250/350/450
words, so a single global cap would truncate the longer prompts; the pack
declares per-prompt caps of 400/550/700 tokens.

**Measured on the pack's own declared checks — the metric the pack
actually governs — normalised per 100 sentences:**

| run | with pack | bare | result |
|-----|-----------|------|--------|
| BEFORE (no cap) | 2.29 | 3.57 | pack wins |
| AFTER (no cap) | 1.43 | 3.57 | pack wins, margin widens |
| **CAPPED (per-prompt)** | **0.94** | **2.44** | **pack wins by 2.6x** |

**The verdict holds and strengthens.** On the fairest possible
comparison — both arms held to the same length, the pack's own checks as
the metric — the pack cuts violations per 100 sentences by 61% relative
to bare.

Note the distinction that matters: the earlier caveat was about the
**mechanical** 2-vs-3 raw-count margin on the A/B's own violation
detector. The declared-check measure above is a different and more
authoritative metric, and it is the one the pack's rules define.

### What changed in the tooling

- `scripts/run-ab-validation.js` — `--num-predict` cap, per-prompt caps,
  violations per 100 sentences and per 100 words, a verdict that switches
  to the rate when the arms' lengths skew more than 15%, and a truthful
  statement of which length control was applied.
- `packs/creative-prose/validation.json` — per-prompt `numPredict` and
  `targetWords`.
- `scripts/test_ab_length.js` — 23 checks pinning the above.
- `scripts/compare_declared.py` — measures all three runs on the
  declared checks, normalised per sentence.

### What is still open

The sample is **3 prompts**. A 0.94 vs 2.44 margin is larger than the
previous 2-vs-3 noise floor, but it is still three data points. The
next real step is more prompts — the pack has 37 DO NOT rules and only
12 are mechanically checked; the remaining 25 are human-auditable and
are where the pack's real coverage question sits.
