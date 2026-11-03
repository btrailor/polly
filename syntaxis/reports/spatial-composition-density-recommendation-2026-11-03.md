# Recommendation — the spatial-composition density problem

**Prepared:** 2026-11-03 · for Brett Gershon (steward)

## The question

Two decisions were flagged after the 2026-11-02 review: deprecate `C-007-003`,
and add a legibility term to `defaultScore`. Which should be done, and what else?

## What the evidence says

I ran four experiments before forming a view. Two of them changed my mind.

### 1. The mechanism is compounding, not accumulation

The blend operator is **additive** — a child's zone count is the sum of its
parents'. So density compounds across generations:

```
gen 0  C-007-003   13 zones
gen 1  blend       21 zones
gen 2  blend       25 zones
gen 3  blend       32 zones
```

Every promotion adds a denser entry to the mutation pool, and every future
blend inherits it. `C-007-003` is used as a direct parent by **17 of the 72**
pending candidates; `C-007-002` by 13 more. That is 42% of the backlog
descending from the two derived entries.

The live pack average is now **7.8 zones** against a 5.5-zone module-entry
baseline, and the densest available pair today is `C-007-003` (17) +
`modular-grid` (16) = 33 zones.

### 2. The scorer fix does NOT work — this changed my recommendation

I implemented the three obvious scorer changes and measured each against the
20 human judgments:

| scorer variant | AUC (separating approves from rejects) | precision@10 |
|---|---|---|
| current | 0.53 | 5/10 |
| A: overlap over all zones | 0.51 | 5/10 |
| B: A + tighter complexity headroom | 0.58 | 5/10 |
| C: B + reduced coverage weight | 0.68 | 7/10 |

The best variant moves AUC from 0.53 to 0.68 and precision@10 from 5/10 to
7/10 — while random is 5/10. **That is not enough to justify changing the
scorer**, which is a published, spec-relevant artifact (§ "runtime.scorer").

Why it fails: `defaultScore`'s `overlapPenalty` counts only *figure*-vs-*figure*
overlap. The blend inherits **guide** and **ground** zones wholesale, and those
are exactly the zones that stack into mush. Extending the penalty to all zones
(A) does not help, because `coverage` rewards *more* figure area at the same
time — the two terms cancel.

I also tried a contrast-based legibility metric (compositing the actual
role palette and measuring how many adjacent cells become indistinguishable).
**It scored AUC 0.31 — worse than a coin flip.** Two of my own approvals
(`C-202644-028`, `C-202644-011`) are among the *least* legible by that measure
yet I approved them by eye. The measure is wrong, not the pack.

**Conclusion: legibility is not cheaply computable from geometry.** Any metric
I can derive has to be validated against human judgments, and I do not have
enough labeled judgments (20) to fit one that generalizes.

### 3. The pool filter works better than the scorer

Filtering dense entries out of the mutation pool, generating 150 candidates
from each pool with the same seed:

| pool policy | pool size | median crowding | mean zones | candidates > 0.55 crowding |
|---|---|---|---|---|
| current (everything) | 25 | 0.744 | 14.2 | 116/150 |
| deprecate `C-007-003` only | 24 | 0.744 | 13.1 | 113/150 |
| deprecate both derived | 23 | 0.744 | 13.2 | 109/150 |
| **density filter ≤ 0.55** | **17** | **0.573** | **11.5** | **73/150** |

Deprecating `C-007-003` alone barely moves anything — because `C-007-002` and
the newly-promoted dense entries are still in the pool. The density filter cuts
the crowded-candidate rate nearly in half (77% → 49%).

### 4. Capping the blend operator is the strongest lever, but it is not a drop-in

Implementing a capped blend (keep at most N zones):

| cap | mean zones | median stacking | candidates > 0.55 |
|---|---|---|---|
| none | 14.2 | 0.744 | 116/150 |
| 10 | 9.6 | 0.744 | 88/150 |
| 8 | 7.9 | 0.574 | 79/150 |
| 6 | 6.0 | 0.509 | 65/150 |

All 10 approved candidates survive every cap (they still render, still have
≥2 zones). But there is a **critical catch**: the runtime **re-blends derived
entries on every load** — `runtime.get('C-007-003')` returns a fresh blend of
`layered-overlay + modular-grid`, not a stored result. So capping the operator
would **silently change 7 of the 12 derived live entries**, including the ones
I just promoted. That is not a drop-in change; it is a re-render of the live
pack.

## My recommendation

**Do the cheap, safe, high-value thing now. Defer the scorer. Do not touch the
blend operator without a migration plan.**

### Now (this week) — no code changes to published artifacts

1. **Do NOT deprecate `C-007-003` yet.** Deprecating it alone does not fix the
   mechanism (measured above: median crowding unchanged at 0.744). It also
   removes a legitimately useful technique — `C-007-002` renders fine at 7
   zones, and `C-007-003` at 17 zones is dense but *readable* (the overlap is
   layered translucency, not collision). Deprecating it would be a cosmetic
   gesture that buys nothing.

2. **Add a density filter to the mutation pool** — `mutate()` already accepts
   an `includeDeprecated` flag and filters on `typeof e.apply === 'function'`.
   Add a crowding ceiling. This is the single highest-value change and it
   touches only the candidate *generation* path, not the live pack, not the
   scorer, not the SPEC.

3. **Wire the growth cron to regenerate `QUEUE.md` and the gallery.** Both
   drifted for 3 days and the queue had silently omitted an entire batch. That
   is a correctness bug in the pipeline, independent of density.

### Defer (needs more labeled judgments)

4. **The scorer.** My best variant reaches AUC 0.68 on 20 judgments. That is
   suggestive, not sufficient. The right approach is to accumulate ~100
   human-labeled candidates (the pipeline produces ~26/batch, so ~4 more
   batches), then fit and validate a legibility term against them. Until then,
   the human eye review stays the gate — which is what the SPEC already
   requires, and which worked.

### Only with a migration plan

5. **Capping the blend operator.** It is the strongest lever available
   (median crowding 0.744 → 0.574 at cap 8) and it compounds upward forever
   without it. But it re-renders 7 of 12 derived live entries on load, which
   means re-reviewing them. Do it as a **versioned migration**: bump the pack
   to 1.1.0, re-render, re-review the affected entries, promote the new
   versions, and keep the old ones readable under the deprecation policy.

## The uncomfortable summary

The 2026-11-02 review promoted 10 entries correctly — every judgment held up
under re-examination, and the rejections held too. But **the review was
necessary, not sufficient**: the pool keeps feeding density back in, so the
pack will drift denser every Monday whether or not a human reviews it. The
human gate is doing its job; the generator is still pointed the wrong way.

If you want one change: **the pool filter.** It is one function, it is
measurable, and it does not touch anything published.
