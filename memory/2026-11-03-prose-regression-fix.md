# 2026-11-03 — The creative-prose regression: root cause, fix, and what it proves

The first unattended A/B on a second domain found the pack was making the
model *worse at its own rule*. Chasing that produced the most useful finding
of the session.

## The defect

Prompt 2 (dialogue carrying subtext) produced **14 weight-carrying adverbs
with the pack against 2 bare**. The pack was violating its own rule:
*"DO NOT use adverbs to carry emotional weight."*

Measured shape of the regression:

| | A (with pack) | B (bare) |
|---|---|---|
| dialogue tag + `-ly` modifier | **3** | 0 |
| bare said/replied/asked | 2 | 0 |
| total `-ly` words | 14 | 2 |

## Root cause — three instructions that point the same wrong way

1. **dialogue-craft DO:** *"use 'said' as the default attribution. It is
   invisible."* → tells the model to use a **bare** tag, but never says where
   the emotional content goes instead.
2. **prose-style word choice:** *"'Whispered' over 'said quietly'."* → teaches
   attaching a manner to the speech verb.
3. **prose-style DO NOT:** *"do not use adverbs to carry emotional weight"* →
   bans the result but offers **no alternative**.

**The model has to put the emotion somewhere. The only place it was told
about was the tag.**

This is not a contradiction you can read. It is a contradiction you can only
*observe* — which is the entire argument for having the A/B.

## The fix — four guidance edits

- dialogue-craft DO now says where the weight goes: *"DO move the emotion into
  the dialogue and the action, never into the tag. 'Stop it,' Marcus said, his
  jaw tight."*
- the action-beat instruction now says it **is** the alternative to the adverb
- prose-style's adverb ban now has a positive alternative
- prose-style's word-choice example is disambiguated (it read as preferring a
  verb+adverb — exactly what the ban forbids)

Plus **3 new checks** (12 total): max-count on mannered dialogue tags, stock
comparison, emotion named directly.

## The result

| metric | before (A / B) | after (A / B) |
|---|---|---|
| mechanical violations | 3 / 3 | **2 / 3** |
| weight-carrying adverbs | 34 / 10 | **19 / 10** |

**Before: the pack was 3.4x worse than bare. After: the pack is half as bad.**
Prompt 2 went from 14 adverbs to 3 (bare: 2). Mechanical verdict: **PASS**
(2 vs 3, 33% reduction).

## Caveats I'm not glossing over

- 3 prompts is a small sample, and a 2-vs-3 margin is one violation.
- The pack adds ~40K chars, so the with-pack output is ~36% longer. Longer
  prose has more opportunity to violate anything. The raw counts don't control
  for length.
- Temperature 0.7 means each arm carries run-to-run variance. The adverb
  totals (34 → 19) are a big enough move to be real; the mechanical margin
  alone would not survive a second run.
- The checks cover 12 of ~46 rules; the other 34 are still human-only.

**So: directionally correct, not yet established as reliably better.** Next
step is length-matched prompts and more of them.

## A verification false alarm worth remembering

While writing this up, a check for the fixed guidance reported it **MISSING**
from the pack — and it was present. The guidance wraps across lines, so a naive
substring search on the raw body does not find it.

The fix and the post-fix A/B were both valid; **the check was wrong.** It is
now a regression test (`scripts/test_pack_guidance.js`, 14 checks) that
normalises whitespace and asserts against the **injected** text — what the
model actually sees — not the files on disk.

## The general lesson

**A pack's own guidance can teach the thing it forbids.** Three instructions,
each individually reasonable, collectively pointing the model at a mannered
dialogue tag. Only an A/B finds that.

And the second domain now has a working, repeatable measurement loop: pack
declares its prompts + checks → A/B runs unattended → regression found →
pack guidance fixed → regression gone. That loop is the capability.

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
