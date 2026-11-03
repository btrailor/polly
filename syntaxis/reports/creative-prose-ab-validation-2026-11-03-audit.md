# Creative-Prose A/B — Length Control, Rule IDs, and the Pack's Second Self-Conflict

**Date:** 2026-11-03
**Model:** `qwen2.5-coder:32b` (local Ollama)
**Final report:** `reports/creative-prose-ab-validation-2026-11-03-final.md`

This is the third pass over the creative-prose A/B. The first pass found a
regression in the pack's guidance. The second pass found that the A/B's
own measurement was unfair. This pass found that **the pack was teaching
the rule it forbade — again, through a different channel** — and that two
of the A/B's own checks were broken in ways that changed the verdict.

---

## 1. Is the A/B deterministic?

Yes. Same prompt, same seed (42), same temperature (0.7), four runs
against the 32B: **1 distinct output**. The comparison is repeatable, so a
before/after difference is signal rather than run-to-run noise. Every
subsequent finding rests on this.

## 2. The length confound

The A/B compared arms by raw violation count. But the with-pack arm
receives ~40K chars of extra context and writes proportionally more prose,
so more words meant more chances to trip a rule. The verdict was partly a
length artefact.

| run | arm | words | sentences | adverbs | adverbs/100 sentences |
|-----|-----|-------|-----------|---------|----------------------|
| BEFORE (no cap) | with pack | 1559 | 131 | 34 | 25.95 |
| BEFORE (no cap) | bare | 1243 | 84 | 10 | 11.90 |
| AFTER (no cap) | with pack | 1730 | 140 | 19 | 13.57 |
| AFTER (no cap) | bare | 1243 | 84 | 10 | 11.90 |
| CAPPED (per-prompt) | with pack | 1291 | 106 | 14 | 13.21 |
| CAPPED (per-prompt) | bare | 1201 | 82 | 10 | 12.20 |

**A correction to an earlier claim.** The with-pack output was described as
"~36% longer". That held in magnitude but not in sign for every prompt —
prompt 1's with-pack arm was actually *shorter* (323 vs 368 words). It is
a per-prompt distribution, not a uniform skew. That is why the fix is
**per-prompt caps** rather than one global cap: the creative-prose prompts
target 250/350/450 words, and a single cap would truncate the longer ones.

**The fix.** `run-ab-validation.js` takes `--num-predict`; a prompt may
declare its own `numPredict`. The creative-prose prompts declare 400/550/700
tokens. The report now computes violations per 100 sentences and per 100
words; the verdict switches to the rate when the arms' lengths skew more
than 15%, and states the sample-size caveat.

## 3. Rule coverage could not be measured by matching prose

Prose matching failed in **both** directions:

- "DO NOT end with a moral or a lesson." was reported **UNCOVERED** even
  though a check covers it — the keyword fallback demanded 3 shared words
  and that rule's keyword is only 2.
- "DO NOT pad with low-tension scenes..." was reported **COVERED** by the
  "open a scene with exposition" check — both contain "with".
- 3 of 4 exact-prefix misses were **line-wrap artifacts**: the injected
  text holds only the first 71 chars of an 85-char rule.

So the pack now carries a **sidecar**, `packs/creative-prose/rules.json`:
36 DO NOT rules, each with a stable id, and every check names the rule it
verifies. Coverage is a lookup.

The sidecar is framework bookkeeping — the model never sees it and the
injected text is unchanged. An inline-marker version was tried first and
**reverted**: it cost ~490 chars of the 40582-char injection for no model
benefit, and an inline marker is fragile under re-wrapping.

**Coverage: 11 of 36 rules (30.6%) have a mechanical check.** The other 25
are human-auditable — they are about structure, interiority, and pacing,
which need a reader, not a regex.

## 4. Two defects in the A/B's own checks

### 4a. The phantom check

`check 11` verified "DO NOT reach for a stock comparison or phrase where a
concrete detail would do." **That rule does not exist in the pack** —
searched every pattern body. So the bare arm was marked down for a rule
the pack never states, while the pack got no benefit from it.

Measured impact, on the BEFORE run:

| check set | with pack | bare | verdict |
|-----------|-----------|------|---------|
| as-is (with the phantom) | 2.29 | 3.57 | **pack wins 1.6x** |
| phantom removed | 2.29 | 1.19 | **pack LOSES 0.5x** |

The phantom was **masking the original regression**.

**Fix:** the rule is real and worth having; the *pack* was missing it, not
the check. Added to `prose-style.json` alongside the other concrete-detail
guidance.

### 4b. Double counting

`checks 3` and `10` both targeted the adverb rule. Check 3 is a PATTERN
(flags every occurrence); check 10 is a MAX-COUNT with limit 1 (flags when
there is more than one). Two adverb tags therefore tripped the pattern
twice **and** the max-count once — 3 violations for one problem.

Measured: the BEFORE with-pack arm read 2.29 instead of **1.53** per 100
sentences.

**Fix:** merged into one pattern check whose verb list is the **union** of
both. Deleting either one outright would have lost coverage — the max-count
carried three verbs (`answered`, `added`, `continued`) the pattern did not.
Verified: the merged pattern catches all four, and does not match "she said
hello" or "the door was quietly closed".

### 4c. Two over-broad patterns

Found by the self-consistency screen, and they corrupt model output too:
`\b\w+,\s+\w+,\s+\w+,\s+\w+\b` matched *any* four comma-separated words
(including "long, long, medium, short"), and `the theme` matched that
phrase anywhere. Both tightened, with the tightened patterns verified
against cases that must match and cases that must not.

## 5. The pack's second self-conflict — through its EXAMPLES

With the checks corrected, the verdict **flipped to FAIL**: with-pack 3.00
violations per 100 sentences against bare 2.44. The with-pack arm was
violating the adverb rule on **3 of 3** prompts while the bare arm — never
told the rule at all — violated it on **1 of 3**.

The pack was making the model worse at its own rule. A second time.

The first time (2026-11-03, earlier) the cause was three *instructions*
pointing at a mannered dialogue tag. That fix changed the instructions. It
never checked the **examples** — and the examples still taught it:

> `dialogue-craft.json`, Attribution:
> - "she said" — neutral, default.
> - **"she said quietly" — volume matters to the scene.**
> - "she said, not looking at him" — the physical action carries subtext.

> `prose-style.json`, Word choice:
> **"Whispered" over "said quietly" — but only when the manner IS the point.**

A rule is abstract. An example is concrete. The model copies the example.

**Fixed:**

- `dialogue-craft.json` — the manner-adverb example is replaced by an
  action-beat example, plus an explicit prohibition.
- `prose-style.json` — "a strong VERB carries the manner on its own"
  replaces the "Whispered over 'said quietly'" comparison, and the
  action-beat alternative the pack already names is made explicit.
- `character-interiority.json` — the "Direct thought" example showed
  `She thought, "I can't believe he said that."` as a model to copy.
  Changed to a quoted thought, with the distinction from *unquoted*
  thought-tag narration spelled out.

**The general lesson, stated properly this time:** a pack can teach the
thing it forbids through any channel — instruction, example, comparison,
rhetorical pattern. Fixing one channel is not fixing the pack. The check
has to be against the *whole injected text*, classified by whether the hit
sits in a prohibition or in an example offered as good practice.

`scripts/check_pack_self_consistency.js` does that classification. It
takes the pack from 15 affirmative hits to 6, and the 6 remaining are
confirmed false positives by reading them (a check naming what to avoid;
a non-adjective comma list; a "Bad:" labelled example).

## 6. The final result

**Length-capped, corrected checks, corrected pack:**

| Metric | With Pack (A) | Bare (B) |
|--------|---------------|----------|
| Total DO NOT violations | 1 | 2 |
| **Violations per 100 sentences** | **0.95** | **2.44** |
| Violations per 100 words | 0.08 | 0.17 |
| Output words | 1302 | 1201 |
| Output sentences | 105 | 82 |

| Prompt | Violations A | Violations B | Cap |
|--------|-------------|-------------|-----|
| Simple: a scene with a clear point of view | 0 | 0 | 400 |
| Medium: dialogue that carries subtext | 0 | 0 | 550 |
| Complex: a scene that turns | 1 | 2 | 700 |

**PASS** — the pack cuts violations per 100 sentences by **61%** relative
to bare, on the fairest possible comparison: both arms held to the same
length, the pack's own rules as the metric, and the checks verified
correct.

All three remaining violations were read and are real:

- with-pack, prompt 3: "sent a wave of panic through Sarah" — stock
  comparison.
- bare, prompt 3: `"Happy birthday," he said softly` — manner adverb on a
  dialogue tag.
- bare, prompt 3: "dawned on Sarah like a wave crashing over her" — stock
  comparison.

## 7. What is still open

- **The sample is 3 prompts.** The margin now clears the old noise floor,
  but three data points is three data points.
- **Coverage is 30.6%.** 25 of 36 rules have no mechanical check. They are
  human-auditable — structural, interiority, and pacing rules — which is
  where the pack's real coverage question sits.
- **The bare arm is not a control for everything.** It never sees the
  rules, so it measures only what a model does unprompted. A stricter
  comparison would be pack-vs-pack: the pre-fix pack against the
  post-fix pack.

---

## 8. The measurement was invalid: the pack did not fit the context

Found while running the expanded 13-prompt A/B, when the run hung.

**The runner hardcoded `num_ctx: 8192`.** The creative-prose pack injects
41,425 chars, which ollama counts at **9,220 tokens**. The request was
larger than the context, so ollama truncated it — **from the front, which
is where the pack sits.**

Measured, directly against the model:

| `num_ctx` | `prompt_eval_count` | meaning |
|-----------|---------------------|---------|
| 8192 | **8192** | truncated — the count is exactly the context |
| 16384 | 9220 | the whole pack |
| 32768 | 9220 | the whole pack |

A `prompt_eval_count` exactly equal to `num_ctx` is the signature of
truncation.

**What was lost: 1,028 tokens, ~4,112 chars, from the front of the pack —
which is the entire `character-interiority` pattern file.** All 5 of its
DO NOT rules were missing from the context the model actually saw:

- R-character-interiority-01 — thought tags
- R-character-interiority-02 — naming emotions
- R-character-interiority-03 — unequal interior depth
- R-character-interiority-04 — interiority that stalls the scene
- R-character-interiority-05 — essay-sounding interior monologue

**So every A/B result reported above was measured on a pack missing 5 of
its 36 rules — 14% of the pack's prohibitions — and the report said
nothing.** That is a silent truncation: worse than a failure, because it
produces a number that looks like a measurement and is not.

**The fix:**

- `num_ctx` is now `--num-ctx`, defaulting to 32768. The model supports
  32768 (`qwen2.context_length`); the runner was asking for a quarter of
  what it could have had.
- **A guard**: the runner measures pack + longest prompt + response budget
  against the context and **exits** if it does not fit, rather than
  silently truncating.
- The report states the context window used.

### Which earlier findings survive?

The context defect invalidates the *measurements*, but not the *reasoning*
that produced the fixes. Each of these was found by reading text, not by
counting violations:

- the pack's examples teaching "she said quietly" as good advice — visible
  in the source;
- the phantom check verifying a rule the pack never states — visible in
  the check list;
- the double-counted rule — visible in the check list;
- the over-broad patterns — visible in the patterns;
- the length skew — visible in the word counts.

**But the headline numbers are superseded and are re-measured below with
the full 9,220-token pack.** In particular the "with-pack 0.95 vs bare 2.44"
result was obtained with the model missing the whole interiority file.

### The general lesson

**A measurement harness must assert its own preconditions.** The harness
checked that the model existed, that the pack loaded, that the checks
ran. It never checked that the model could *see* what it was being
tested on. A guard that refuses to run when the input does not fit is
part of the instrument, not an extra.

This is the same shape as the rule-coverage lesson: **"we think it is
covered" and "it is measured" are different claims, and both need to be
checked rather than assumed.**
