# 2026-11-03 — The second domain: A/B on creative-prose

The open question from the capability audit was whether the Lexicographer's
method transfers. This was the test: **A/B a second pack, unattended, with no
code changes.**

## What shipped

**1. The A/B runner is now pack-agnostic.** The prompts, system message, and
code-fence label are DOMAIN knowledge; only the mechanism is generic. Each pack
declares a `validation.json` beside its manifest.

**2. The hardcoded checker was replaced with pack-declared checks.** The old one
had **28% precision** (9 true vs 23 false positives across 32 flags, per the
2026-08-10 manual audit) and every scope rule was 100% wrong — which is why the
A/B verdict always needed a human to correct it.

Check kinds: `phrase`, `pattern`, `max-count`, `scope`, `outside-function`,
`after-definition`, `while-true-outside-coroutine`. 9 checks each for
norns-lua and creative-prose.

**3. The checker now reproduces the norns manual audit unattended:**

```
Run A (with pack) -> 0 violations   (audit: 0 real)
Run B (bare)      -> 1 violation    (audit: 1 real)
```

Getting there took three fixes to the scope logic, each found by testing against
the real reference outputs:
- the `end` line must belong to the scope it CLOSES, not the parent
- block nesting must be counted by NET change per line, or an inline
  `action = function(x) ... end` desyncs the stack
- the stripper must track nested blocks, or it exits at a `for` loop's `end` and
  leaves the rest of the function behind (5 false positives on a clean script)

## The result: INCONCLUSIVE, not PASS

```
| Total DO NOT violations | 2 | 1 |
**FAIL**
```

But that number measures **9 of the pack's ~46 rules**. The manual audit shows
what the checker cannot see:

| | A (with pack) | B (bare) |
|---|---|---|
| P1 — names an emotion directly | 0 | **1** |
| P1 — cliche stock phrase | 0 | **1** |
| P2 — emotional adverb on a tag | **3** | 0 |
| P2 — adverbs carrying weight | **14** | 2 |

**Prompt 1: the pack helps.** The bare output names an emotion and reaches for
a stock phrase; the with-pack output does neither.

**Prompt 2: the pack HURTS.** 14 weight-carrying adverbs against the bare
model's 2 — and the pack's own rule is "DO NOT use adverbs to carry emotional
weight." Something in the pack's prose-style guidance pushes the model the wrong
way.

Prompt 2 is the more sophisticated prompt (dialogue carrying subtext) — exactly
where the pack should show its value. It doesn't.

**So: the second domain is NOT validated.** The mechanism transferred; the pack
didn't.

## Why this is still the right outcome

The A/B **earned its keep on its first unattended run** by finding a real
regression in the pack's own guidance. A system that finds that on the second
domain will find it on the third.

## Next (in leverage order)

1. **Find why prompt 2 regressed.** 14 adverbs vs 2 is not noise. The
   prose-style entry's advice on rhythm probably reads as "vary sentence
   lengths" and lands as "add adverbs."
2. **Widen the checks.** "Names an emotion directly" and "cliche stock phrase"
   are both mechanically checkable and were missing from the nine. Every rule
   that CAN be a pattern should be declared as one.
3. **Length-matched prompts.** The pack adds ~39K chars of context so the model
   writes longer, and longer prose has more opportunity to violate. Fixing
   word count removes the confound.

## Verification

- New test `scripts/test_ab_checks.js` — 25 checks, all pass, including the
  ground-truth test against the reference `runA.lua`/`runB.lua`.
- Full suite green: **9 python suites + 5 js suites**.
- Commits: `f1b97bf` (declared checks), `1c88fa7` (variable name), `da3b810`
  (audit + fence label).

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
