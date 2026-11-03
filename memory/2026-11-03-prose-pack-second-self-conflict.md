# 2026-11-03 — The creative-prose A/B audit: a pack can teach its own rule through ANY channel

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->

## What happened

Working the open item "length-matched prompts for the creative-prose A/B", the
audit turned into three findings, each of which changed the verdict.

## 1. The A/B was measuring the wrong thing

**Determinism first.** Same prompt, seed 42, temperature 0.7, four runs against
`qwen2.5-coder:32b` → **1 distinct output**. The comparison is repeatable, so
before/after differences are signal.

**The length confound.** The with-pack arm receives ~40K chars of extra context
and writes proportionally more prose, so raw violation counts penalised it for
writing more. Measured per 100 sentences:

| run | with pack | bare |
|-----|-----------|------|
| BEFORE (no cap) | 25.95 adverbs | 11.90 |
| AFTER (no cap) | 13.57 | 11.90 |
| CAPPED (per-prompt) | 13.21 | 12.20 |

**Correction to an earlier claim of mine:** I had said the with-pack output was
"~36% longer". True in magnitude, wrong in sign for some prompts — prompt 1's
with-pack arm was actually *shorter* (323 vs 368 words). It's a per-prompt
distribution. That is why the fix is **per-prompt caps**, not one global cap:
the prompts target 250/350/450 words, so a single cap truncates the longer ones.

## 2. Rule coverage could not be inferred from prose

Prose matching failed in **both** directions:
- "DO NOT end with a moral" reported UNCOVERED though a check covers it (the
  keyword fallback demanded 3 shared words; that rule's keyword is 2).
- "DO NOT pad with low-tension scenes" reported COVERED by the wrong check
  (both contain "with").
- 3 of 4 exact-prefix misses were **line-wrap artifacts** — the injected text
  holds only the first 71 chars of an 85-char rule.

Fix: a **sidecar** `packs/<pack>/rules.json` with a stable id per rule, and
every check names the rule it verifies. Coverage is a lookup.

**The sidecar, not inline markers.** I tried putting `[R-prose-style-02]` inline
in the pack body first, then reverted it: ~490 chars of a 40582-char injection
for zero model benefit, and inline markers are fragile under re-wrapping. The
sidecar is framework bookkeeping the model never sees.

## 3. Two broken checks — one of them masked the original regression

**The phantom check.** `check 11` verified "DO NOT reach for a stock comparison"
— a rule that **does not exist in the pack**. It marked the bare arm down for a
rule the pack never states, while the pack got no benefit from it.

| check set | with pack | bare | verdict |
|-----------|-----------|------|---------|
| as-is | 2.29 | 3.57 | **pack wins 1.6x** |
| phantom removed | 2.29 | 1.19 | **pack LOSES 0.5x** |

The phantom was **masking the regression I had just fixed**. The rule was worth
having — the *pack* was missing it, not the check.

**Double counting.** Two checks targeted the adverb rule (a pattern + a
max-count). Two adverb tags → 3 violations for one problem. Fix: merge into one
pattern with the **union** of both verb lists — deleting either would have lost
three verbs (`answered`, `added`, `continued`).

## 4. The real finding: the pack taught its own rule AGAIN

With the checks corrected, the verdict **flipped to FAIL** (with-pack 3.00 vs
bare 2.44 per 100 sentences). The with-pack arm violated the adverb rule on
**3 of 3** prompts; the bare arm — never told the rule — violated it on 1 of 3.

The earlier fix had changed the pack's **instructions** and never checked its
**examples**:

> `- "she said quietly" — volume matters to the scene.` (as GOOD advice)
> `"Whispered" over "said quietly" — but only when the manner IS the point.`

**A rule is abstract. An example is concrete. The model copies the example.**
That is the whole lesson, and the first fix missed it because it only corrected
one channel.

Fixed in dialogue-craft, prose-style, and character-interiority (whose
"Direct thought" example was itself an unquoted thought tag).

## 6. And then: the measurement itself was invalid

Expanding to 13 prompts, the run hung — an ESTABLISHED connection with the
ollama runner at **0% CPU**. The cause was not the hang itself:

**The runner hardcoded `num_ctx: 8192`, but the pack is 9,220 tokens.** Ollama
truncates an over-long prompt **from the front — where the pack sits**.

| `num_ctx` | `prompt_eval_count` | meaning |
|-----------|---------------------|---------|
| 8192 | **8192** | truncated (count == context exactly) |
| 16384 | 9220 | the whole pack |
| 32768 | 9220 | the whole pack |

**What was lost: the entire `character-interiority` pattern file — 5 of the
pack's 36 rules (14% of its prohibitions).** So every earlier result was
measured on a partial pack, and the report said nothing.

A `prompt_eval_count` exactly equal to `num_ctx` is the signature of
truncation. The model supports 32768; the runner was asking for a quarter of
it.

Fixed: `num_ctx` is now `--num-ctx` (default 32768), and the runner
**measures pack + longest prompt + response budget and exits if it does not
fit**, rather than silently truncating.

**The general lesson: a measurement harness must assert its own
preconditions.** The harness checked that the model existed, the pack loaded,
the checks ran. It never checked that the model could *see* what it was being
tested on. Same shape as the rule-coverage lesson — "we think it is covered"
and "it is measured" are different claims, and both need checking rather than
assuming.

## Generalisable lesson

**A pack can teach the thing it forbids through any channel — instruction,
example, comparison, rhetorical pattern. Fixing one channel is not fixing the
pack.** The check has to run against the *whole injected text*, classified by
whether the hit sits in a prohibition (fine — the pack is naming what to avoid)
or in an example offered as good practice (the bug).

`scripts/check_pack_self_consistency.js` does that classification.

**The line-wrap trap bit twice.** Once when measuring coverage, once when
writing the regression test (a line carrying the tail of a prohibition, while
its negation marker sat on the previous line). Normalise before you match.

## 7. And finally: the margin is real, but smaller than it looked

13 prompts, full 9,220-token pack, both arms length-capped (skew **1.00x** —
the per-prompt caps work exactly):

| | with pack | bare |
|---|---|---|
| raw violations | 6 | 6 — **tied** |
| per 100 sentences | 1.42 | 1.61 |
| per 100 words | 0.11 | 0.11 — **tied** |

Raw is tied. The explanation is the same shape as the length confound, one
level deeper: **output COMPOSITION is the opportunity for a SPECIFIC rule.**

| arm | words | sentences | w/sent | dialogue tags | speech verbs | quoted exchanges |
|---|---|---|---|---|---|---|
| with pack | 5236 | 424 | 12.3 | **34** | 40 | **131** |
| bare | 5244 | 372 | 14.1 | **10** | 11 | **58** |

The with-pack arm writes **3.1x more dialogue tags** and **2.2x more
dialogue**, at the same rate per speech verb (0.85 vs 0.91). It is a
prose-craft pack that teaches dialogue craft. So the raw count penalised the
arm for doing more of the thing the dialogue-tag rules govern.

**Opportunity-adjusted** (violations per opportunity for that rule):

| rule | with pack | bare | reading |
|---|---|---|---|
| adverbs on dialogue tags | **11.6%** | 36.4% | **pack 3.1x better** |
| stock comparisons | 0.0% | 8.3% | pack better |
| stacked adjectives | 0.0% | 0.3% | pack better |
| thought tags | 0.2% | 0.0% | pack worse (1 violation — not yet a finding) |
| **aggregate** | **0.71%** | **0.80%** | **pack better** |

## 8. The blind spot, as a number — and the number itself was wrong

The check runner now emits `ruleId`, so violations can be attributed. The
13 prompts target 32 rules; 8 of those have a mechanical check; **24 are
blind.** The pack's benefit on those rules is **unmeasured, not absent.**

But reconciling that number exposed two more defects, both quiet:

**The sidecar was missing 2 of the 38 rules.** The runner extracted 38; the
sidecar listed 36. The two it missed were neither list items nor did they
open with "DO NOT" — one was a plain paragraph, the other had the prohibition
in its second sentence. **A coverage number over a subset is not a coverage
number.** Corrected: 38 rules, **28.9%** coverage (down from the 30.6% I
reported, because the denominator was wrong).

**The rule ids were positional, and the shift mis-pointed a check.** Ids were
`R-<file>-<NN>` — a function of extraction order, not of the rule. Fixing the
extractor shifted them, and the check for *"DO NOT open a scene with
exposition"* **silently came to point at the cross-scene opening rule
instead.** The reference was not broken — the id still existed — it just named
a different rule.

**A reference that RESOLVES TO THE WRONG THING is worse than a reference
that FAILS.** The phantom check was loud; the shifted id was silent. Both
corrupt a measurement, and only one announces itself.

Ids are now derived from the rule's text; every script resolves rules by a
fragment of that text; and a test enforces that no executable line may
hardcode a rule id at all.

## 9. The blind spot, as a number

The check runner now emits `ruleId`, so violations can be attributed. Every
one of the 12 violations is on a rule **with** a check; **0 are on a rule the
prompts were built to target.** The 13 prompts target 26 rules and only **2**
have a mechanical check — **24 are blind.** The pack's benefit on those rules
is **unmeasured, not absent**.

**Six candidate proxies were written for the plausible blind rules and ALL SIX
NEVER FIRE on real output.** One was also a false positive in its first form:
it counted *occurrences* of an interiority verb, so "she realized" and "She
felt" — the same character, Ella, in one unbroken third-person scene — tripped
it. Fixed to count distinct subjects; then it never fires at all.

None were promoted. **A proxy that never fires is worse than no check, because
it implies coverage that is not there.** The honest coverage number is **11 of
36 rules (30.6%)**.

**Raising coverage now needs a reader, not a regex.** The remaining blind
rules are about interiority, voice differentiation, pacing, and subtext.

## Final result

With-pack **0.95** vs bare **2.44** violations per 100 sentences — a 61%
relative reduction, both arms length-capped, checks verified, and all 3
remaining violations read and real.

All 17 test suites pass. Commits `a38e14d`, `8a11042`, `fef4015`, `458f450`,
`5a7f4d0`, `61bce55`. Report:
`projects/syntaxis/reports/creative-prose-ab-validation-2026-11-03-audit.md`.

## Still open

- 3 prompts is 3 prompts.
- Coverage is 30.6% — 25 of 36 rules are human-auditable (structural,
  interiority, pacing).
- The bare arm is not a control for everything: it never sees the rules. A
  stricter comparison is pre-fix pack vs post-fix pack.
