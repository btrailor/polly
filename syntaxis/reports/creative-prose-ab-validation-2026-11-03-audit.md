# creative-prose A/B validation — audit note

**Date:** 2026-11-03
**Model:** qwen2.5-coder:32b (local Ollama)
**Pack:** creative-prose v1.0.0 (39,834 chars, 7 entries)
**Report:** `creative-prose-ab-validation-2026-11-03.md`

## The mechanical result

```
| Total DO NOT violations | 2 | 1 |
| Total tokens            | 26578 | 1793 |
**FAIL** — the pack did not reduce violations (A: 2, B: 1).
```

## What that number actually measures

**Nine checks.** The pack has ~46 DO NOT rules; nine of them are
mechanically checkable. The other 37 — "do not name emotions when you can
show them", "do not let interiority stall the scene", "do not confuse
dialogue with scene" — are judgement calls that no pattern can decide.

So the raw verdict is a statement about nine rules, not about the pack.

## The manual audit (the part the checker cannot do)

| | A (with pack) | B (bare) |
|---|---|---|
| Prompt 1 — names an emotion directly | 0 | **1** |
| Prompt 1 — cliche stock phrase | 0 | **1** |
| Prompt 1 — head-hop | 3 | 2 |
| Prompt 1 — adverbs carrying weight | 6 | 5 |
| Prompt 2 — emotional adverb on a tag | **3** | 0 |
| Prompt 2 — adverbs carrying weight | **14** | 2 |

**Prompt 1: the pack helped.** The bare output names an emotion directly
("She felt her breath catch") and reaches for a stock phrase ("the
realization hit her like a wave"). The with-pack output does neither — it
opens in motion and shows rather than tells.

**Prompt 2: the pack hurt.** The with-pack output uses three emotional
adverbs on dialogue tags and **fourteen** adverbs carrying weight against
the bare output's two. Something in the pack's style guidance pushes the
model toward over-adverbied prose.

That is the opposite of the pack's own rule ("DO NOT use adverbs to carry
emotional weight").

## The honest verdict

**INCONCLUSIVE, not FAIL and not PASS.**

- The mechanical checker measures 9 of 46 rules and cannot see the two
  largest differences between the arms.
- On the rules that *are* checked, the arms are nearly tied (2 vs 1) and
  the pack is nominally behind.
- On the rules that matter most for prose — showing rather than telling,
  avoiding cliche — the pack demonstrably helps on one prompt and
  demonstrably hurts on another.
- Prompt 2 is the more sophisticated prompt (dialogue carrying subtext),
  which is exactly where the pack should show its value. It does not.

**The second domain has not been validated.** The mechanism works — it ran
unattended, on a pack it had never seen, with no code changes — but the
result is a tie with one prompt regressing. That is what an unvalidated
pack looks like.

## What to do next (in order of leverage)

1. **Find why Prompt 2 regressed.** Fourteen weight-carrying adverbs
   against the bare model's two is not noise — it is the pack actively
   teaching the wrong thing somewhere. The prose-style entry's advice on
   rhythm probably reads as "vary the sentence lengths" and lands as "add
   adverbs". This is exactly the kind of defect the A/B exists to find, and
   finding it is a success of the method.
2. **Widen the checks.** The two biggest audit signals — "names an emotion
   directly" and "cliche stock phrase" — are both mechanically checkable
   with a list of patterns. They were not in the nine. A second pass over
   the pack's rules should declare every rule that CAN be a pattern.
3. **Add a length-matched prompt.** Prompt 1's with-pack output was 2,055
   chars against the bare model's 2,210; Prompt 2's was 2,945 against
   2,004. The pack adds ~39K chars of context, so the model writes longer
   and longer prose has more opportunity to violate. A/B on a fixed word
   count removes that confound.

## What this did prove

**The method transfers.** The A/B ran unattended on a second pack, in a
second domain, with a different set of rules, with no code changes —
because the prompts and the checks now live with the pack rather than in
the runner. The norns reference implementation's checker — 28% precision,
every scope rule 100% wrong — has been replaced by one that reproduces
its own manual audit unattended (Run A = 0, Run B = 1, exactly as the
2026-08-10 human audit found).

**And the A/B earned its keep immediately:** it found a real regression in
the pack's own guidance on its first unattended run. A system that finds
that on the second domain will find it on the third.
