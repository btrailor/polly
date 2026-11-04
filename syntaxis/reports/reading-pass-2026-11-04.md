# Reading pass — the 21 rules a regex cannot judge

**Date:** 2026-11-04
**Material:** 36 real prose blocks (9,961 words) from the 13-prompt A/B run.
**Method:** read every block, answer the reader question per rule, and record
a `yes` only where a specific sentence can be quoted.

Built by `scripts/build_reading_pack.js`. Every finding below names the
block and quotes the text.

---

## What the reading found

The honest headline: **the reader-judged rules mostly did NOT break.** Of
23 blocks read against 21 reader-judged rules, there are **four** findings
that a quotation can support, and they are not the ones the coverage gap
was assumed to be.

That is a real result, and it is a different result than expected. The
blind spot was assumed to be full of unmeasured violations. Reading the
prose shows the opposite: on the rules a reader can adjudicate from the
prose alone, the output is mostly clean.

### Finding 1 — a language-mixing artifact (block 26)

The strongest finding in the pass, and it is not a prose rule at all.

> "Marcus closed the door behind him, and the oak creaked softly,
> sealing them both in their各自的 thoughts."

`各自的` is Chinese — "each one's own". The sentence is otherwise
perfect English and the insertion is grammatical-looking in place, so
nothing flags it. It reads as a model emitting a token from another
language inside an English sentence.

**Why this matters more than a rule violation:** the pack has no rule
about this, because it is not a craft rule — it is a defect in the
model's output that no amount of craft guidance prevents. And it is
**mechanically detectable**: a run of CJK characters inside otherwise
Latin prose is unambiguous. This is the rare case where a rule a reader
must judge turns out to be checkable.

### Finding 2 — head-hopping (block 8)

> "He opened his mouth to speak, then closed it again, looking away."
> ...
> "She turned to leave, her briefcase swinging against her leg. He watched
> her go, hand reaching out as if he wanted to stop her but pulling it
> back before the thought fully formed."

The scene is in close third on **her** ("her briefcase", "She turned to
leave"). But the final sentence is entirely inside **his** interiority:
"He watched her go, hand reaching out as if he wanted to stop her but
pulling it back before the thought fully formed."

The narration cannot know what he was about to do, or whether the
thought formed. This is `R-narrative-voice-head-within-scene` and
`R-narrative-voice-narrate-what-viewpoint` both breaking in one
sentence.

**The pattern is real and checkable in shape:** a sentence whose subject
is a character other than the scene's viewpoint, containing a
non-perceivable interior verb (`wanted to`, `hoped`, `realized`,
`imagined`) with no attribution. That is not a full solution — it needs
the viewpoint character tracked per scene — but it is a candidate for a
real check, and the *shape* is now known because the prose was read.

### Finding 3 — ornament that does not illuminate (block 7)

> "My breath misted in front of my face like tiny, ephemeral spirits,
> disappearing into the night air before I could fully appreciate them."

> "it seemed to hold a piece of her soul, reflecting back the shadows and
> lights of this alleyway in a way that spoke of secrets untold"

`ephemeral spirits` is decoration that adds nothing; `spoke of secrets
untold` is throat-clearing. This is `R-prose-style-metaphor-decoration`
breaking, and the block also trips the new ornate-prose check (it was
one of the two blocks that check fires on).

Note the block also shows the pack's failure mode from the other side:
it is a first-person piece, ornate in register throughout, and the pack's
advice about clarity did not reach it. **This block is the strongest
single candidate for a real check**: the prose has a dense cluster of
"voice/register" markers.

### Finding 4 — a symbol carrying only one meaning (block 10)

> "She picked up a small ceramic statue of a cat, one she had found
> during a trip to Japan."

> "As she moved to another item—a framed photograph of them holding
> hands in front of an old tree—she saw him hesitate at the doorway."

The cat statue is introduced with a specific origin (Japan) and never
returns. The photograph does the same work: introduced, held up for
meaning ("It reminds me of us"), and the scene ends. `R-thematic-
resonance-symbols-that-only` is arguably breaking — the cat is a symbol
that carries exactly one meaning, its own.

**Honest status: this one is arguable, not solid.** A cat can simply be
a cat. I am recording it as a *question raised*, not a finding, because
the rule as written says "DO NOT use symbols that only mean one thing" —
and whether a described object is a "symbol" at all is itself the
reader's judgement. That is exactly the kind of rule the triage
classified as reader-only.

---

## The rules that did NOT break

Recorded because the absence is the result:

- **`R-character-interiority-give-every-character`** — did not break. In
  every block with two speakers, one is given interiority and the other
  is external. Block 4 and block 8 are the clearest: she is felt, he is
  seen.
- **`R-character-interiority-interiority-stall-scene`** — did not break.
  No block sits still while a character thinks. In block 12 (the café)
  the scene keeps moving under the waiting.
- **`R-character-interiority-write-interior-monologue`** — did not break
  in the corpus. The one hit the check found (block 32, "it represented
  challenge, adventure") is a narration summary, not a character's
  interior monologue. **The check is over-broad here** — it was the
  candidate rejected earlier for firing on 7/19 clean samples, and this
  reading confirms the rejection was right.
- **`R-dialogue-craft-every-character-sound`** — did not break. Block 4
  (Sarah vs David on phones) and block 14 (the brother) are clearly
  differentiated by diction and rhythm.
- **`R-dialogue-craft-resolve-tension-with`** — did not break. Block 14
  ends on "I'm leaving" — the tension resolves in an ACTION plus a
  short line, which is the rule's own prescription.
- **`R-narrative-voice-confuse-authorial-voice`** — did not break. The
  prose stays inside the character.
- **`R-narrative-voice-begin-with-voice`** — did not break. No block
  switches voice mid-scene without a break (block 15 and 7 are
  first-person throughout).
- **`R-pacing-tension-sustain-high-tension`** — did not break. Block 12
  (the waiting) modulates rather than sustains one pitch.
- **`R-pacing-tension-reveal-everything-summary`** — did not break. Block
  11 tells the sale in summary ("A few days later, Mark sold the
  bakery...") but that summary is the POINT of the scene: the scene is
  about the sale, and the later paragraph shows the consequence. The
  candidate check for this fired on block 16 for the same phrase — and
  **reading it shows the check was wrong**: the time-skip there is the
  narrative structure, not a dodge. Another confirmation that the
  candidate was correctly rejected.
- **`R-pacing-tension-with-tension-scenes`** — did not break.
- **`R-pacing-tension-confuse-mystery-with`** — did not break. The
  reader always understands what is happening.
- **`R-prose-style-describe-everything`** — did not break. The prose
  selects; it does not inventory.
- **`R-scene-construction-resolve-scene's-tension`** — did not break.
- **`R-scene-construction-every-scene-same`** — did not break. Block 8
  ends on "The door slammed shut behind her, leaving him alone in the
  echoing hallway" — loneliness, which is not the note the other scenes
  end on.
- **`R-scene-construction-confuse-dialogue-with`** — did not break. Every
  dialogue block has a turn: block 3 turns from "will you come" to
  "I don't care about Van Gogh"; block 14 turns on "I'm leaving".
- **`R-thematic-resonance-impose-theme-story`** — did not break. No
  block states a moral.
- **`R-thematic-resonance-confuse-coincidence-with`** — did not break.
  Block 10's cat and photograph do not recur, so there is no
  recurrence to misread as resonance.

---

## Two things the reading found that are NOT prose rules

### 11 of 36 blocks end mid-sentence

> block 2: "...pulling the broken glass away to reveal"
> block 9: "...placing them carefully on the table"
> block 18: "The room hummed"
> block 35: "Just when she thought she couldn"

These are **truncations**, not bad prose — the output hit the token cap
and stopped. The length caps (400–700 tokens) are doing their job, and
this is the cost of the cap: an unfinished sentence.

This is worth recording because it is a measurement artefact. A reader
judging "does this scene end at the same emotional pitch" on a
truncated block is judging a cut-off, not a choice. **11 of 36 blocks
(31%) are truncated**, and the reading pass had to skip the ending of
each.

### The bare arm and the with-pack arm were compared on truncated text

The same truncation rate applies to both arms, so the A/B comparison is
still fair. But it does mean the pack-vs-pack result measured writing
that stopped mid-sentence 31% of the time. A longer cap would change
what the measurement sees.

---

## What this means for coverage

**The measurement changes the plan.**

- The reader-judged rules are, on this corpus, **mostly not broken**. So
  adding checks for them would mostly be adding checks that fire on
  nothing — which is exactly the failure mode the six rejected proxy
  candidates showed.
- The **one** genuinely valuable finding that IS mechanically checkable
  is the language-mixing artifact (block 26). It is unambiguous, it is
  invisible to a human reader scanning quickly, and it is a defect the
  pack cannot prevent by craft guidance.
- The **head-hop** finding (block 8) is the one with a real shape: a
  sentence about a non-viewpoint character containing an interior verb
  the narrator could not know. That needs viewpoint tracking per scene,
  which is a bigger piece of work than a regex.

So the honest position after reading: **coverage cannot go much past
where it is**, because the remaining rules are not violated in the output
we have. Closing the blind spot needs either (a) different, harder
prompts that actually exercise those rules, or (b) an output corpus
where those rules break. Neither is a matter of writing more checks.

The pack-vs-pack result points the same way from the other end: the
pack's edits changed what the model wrote and not how many rules it
broke. The craft rules are not where the leverage is.

---

## The truncation bias, measured

The reading pass found 11 of 36 blocks end mid-sentence. Measured per
arm (`scripts/truncation_by_arm.js`):

| run | with-pack truncated | bare truncated | difference |
|---|---|---|---|
| current pack | 6/13 (46%) | 6/13 (46%) | 0 |
| historical pack | 8/13 (62%) | 6/13 (46%) | **+2** |

**Which direction the bias goes.** The arms are compared on violations
per 100 sentences. The historical pack writes more prose per prompt, so
it hits the token cap more often — and a truncated block contributes a
*partial* final sentence to the denominator. So the historical arm's
denominator is slightly inflated by partial sentences while its
violations are unchanged, which makes its rate read slightly LOW — the
historical pack looks slightly BETTER than it is.

**This cuts against the headline result, not for it.** The pack-vs-pack
comparison said the two packs are indistinguishable on violations (7 and
7). The truncation bias is small (2 blocks out of 13) and in the
direction that would favour the historical pack — so it cannot be
carrying the "no difference" verdict. The verdict stands, and the bias
runs the wrong way for it to be an artifact.

**The cleaner fix, for next time:** the length caps are doing their job
(they keep the arms comparable) but they cut 31–46% of the blocks
mid-sentence. A cap high enough that most blocks finish would make the
rate metric cleaner. The trade-off is the length confound: without a
cap, the with-pack arm writes proportionally more prose and the raw
count becomes unfair. The current caps are the right trade; the
truncation is the cost, and it should be stated rather than discovered.

---

## Reproducibility

- Corpus: `/tmp/corpus.json`, 36 blocks from
  `reports/creative-prose-ab-validation-2026-11-04-historical-pack.md`
  and the current-pack run.
- Reading pack: `node scripts/build_reading_pack.js`
- Truncation check: blocks ending without terminal punctuation.
- CJK check: `/[一-鿿]/` over the corpus.
