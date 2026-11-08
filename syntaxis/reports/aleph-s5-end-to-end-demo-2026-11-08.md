# S5 end-to-end demonstration: a local model adds a BEES operator

**Date:** 2026-11-08
**Model:** `qwen2.5-coder:32b` (local Ollama), 3 seeds (42, 7, 101)
**Harness:** `scripts/aleph-s5-demo.js`, `scripts/aleph-s5-measure.py`
**Artifacts:** `validation-results/aleph-s5-demo/`
**Canonical Aleph tree: UNTOUCHED** — every run used a copy under `/tmp`.

---

## What S5 asked for

From `projects/aleph/LEXICOGRAPHER-PROMPT.md:196`:

> **S5 — The `add_operator` action, end to end**
> Wire S1–S4 and demonstrate a local model adding a BEES operator correctly.

The implementation shipped 2026-11-08 (commit `e7d16db`): the `add_operator`
action, the `module-compile` gate, template resolution, the manifest rewiring.
**The demonstration did not.** This is that demonstration.

The task given to the model: add a `MAX` operator (two inputs, larger out) to
the BEES tree — enum id `eOpMax`, sources `op_max.{h,c}` — and produce the
exact edits for all five edit points.

---

## The measurement, and how it was made honest

The score is **21 structural checks** computed from the **patched tree**, not
from the model's prose. Each check asks whether the operator is actually
reachable.

### The checks are DIFFERENTIAL

The pristine Aleph tree already contains real quirks: `userOpTypes[]` has 65
initializers for 62 slots, and the `op_derived.h` include list has 6
disorder points (`op_add` before `op_accum`, …). A check that asserted
absolute correctness would score the model for the tree's pre-existing state.
Every check therefore compares the patched tree against the pristine tree and
fails only on a **new** deviation — the same discipline the aleph conductor
domain's baseline already uses.

### The measurement was VALIDATED before it was used

A measurement that has never been checked against a known-good tree cannot be
trusted. Two controls:

| Tree | Score | Meaning |
|---|---|---|
| `add_operator` output (known-good) | **20/20** | the checks do not manufacture failures |
| The earlier broken arm-A tree | **11/20** | the checks detect real defects |

### Five harness bugs were found by running it, and all five penalised the MODEL for the HARNESS's errors

This is the most important part of the report. Each of these produced false
failures, and each would have made the knowledge look worse than it is:

1. **The diff-conversion call was a second model call.** The first version
   asked the model for prose, then asked it again for a unified diff. The
   diff call returned `NO-CHANGES` on a substantively correct answer, so the
   model was scored for a harness failure. **Fixed:** a deterministic applier
   that applies the model's edits verbatim.

2. **The model was asked for EXACT ANCHOR STRINGS from files it could not
   read.** A model that cannot see `op_derived.h` cannot know its
   `#include "ops/op_math.h"` anchor does not exist. **Fixed:** both arms are
   given the file excerpts.

3. **The excerpts showed the WRONG REGION.** The `op.h` excerpt showed
   `NUM_USER_OP_TYPES` and `EXTERN_C_BEGIN` — never the enum, never the
   `numOpClasses` sentinel. So arm B wrote `#define eOpMax`, because it had
   never seen the enum. The `op.c` excerpt's "tail" was the end of the FILE,
   not the end of the registry array. **Fixed:** the excerpts are built from
   the regions the edits actually target.

4. **The applier doubled a brace.** The model supplied complete `{ … }`
   registry entries; the applier assumed bare field lines and added its own
   braces. The result was invalid C and the parser reported **zero** registry
   entries — arm A was scored 3/3 for a defect the applier introduced.
   **Fixed:** the shape is detected, not assumed.

5. **The parser silently dropped multi-line anchors.** One regex read the
   ANCHOR as a single line, so an answer that quoted the last registry entry
   as a five-line block had its edit DROPPED. **Fixed:** the parser reads
   each field separately.

Two more were found by the taxonomy validation:

6. **The measurement's regexes were double-escaped** through a JS template
   literal, so `\b` arrived in Python as a BACKSPACE. The patterns compiled,
   matched nothing, and every measurement read `undefined`. **Fixed:** the
   measurement now lives in its own Python file (`scripts/aleph-s5-measure.py`),
   where there is exactly one level of escaping.

7. **The taxonomy's tree-level proxies measured the wrong thing.**
   `registry_enum_id_unresolved` is about the `.type = eOp…` assignment — a
   different question from "is the symbol defined" — so it reported a false
   negative on an answer that *did* define the typedef.

**The lesson worth keeping: a measurement can be wrong in the direction that
makes the subject look bad, and no amount of reading finds it. Only running
it against a known-good tree does.** Every one of these seven was found by
running, and every one penalised the model for a harness error.

---

## The result

| Arm | Knowledge | Mean | Range | Edits applied | Prompt tokens | Gen tokens |
|---|---|---|---|---|---|---|
| **A** | pack + recipe | 12.33/21 | 12–13 | 15/15 | 10,205 | ~235 |
| **C** | pack only | **15.00/21** | 14–17 | 18/18 | 9,609 | ~965 |
| **B** | bare | 13.67/21 | 10–16 | 16/16 | 1,651 | ~455 |

### **THE VERDICT: NO SIGNIFICANT DIFFERENCE.**

`noise_floor = 6` (the widest seed-to-seed range, arm B: 10–16). The
largest arm difference is 2.67. **Every arm difference is smaller than the
seed-to-seed spread.** With n=3 per arm, these arms are indistinguishable.

**The pack does not measurably improve this task for a 32B model.** That is
the honest result, and it is the same shape as the creative-prose result from
2026-11-03: on the rules that can be measured, the benefit comes from the
pack's EXISTENCE more than its wording — and here even that does not clear
the noise.

### The one striking asymmetry

**Arm A's answers are ~4× shorter than arm C's** (720 bytes vs 2,790) and
never create the source files:

| Arm | Creates `op_max.h` / `op_max.c` |
|---|---|
| A (pack + recipe) | **0/3** |
| C (pack only) | 3/3 |
| B (bare) | 2/3 |

Arm A wrote the *five edits* and stopped. It referenced `op_max_init` and
`sizeof(op_max_t)` but never created the file that defines them. **That is
the `undefined-symbol` shape, and it is the most common defect in the whole
corpus: 5 of 9 answers.**

**Why this matters, and why it is not simply "the pack hurt":** arm A was
given the pack (27,474 chars) PLUS the recipe (the five edit points spelled
out). That is ~9,600 tokens of context describing how to add an operator.
The model produced a *short, confident, structurally-shaped* answer that
covered the edits the recipe named and silently omitted the two files the
recipe also named. It read as if the recipe told it everything it needed to
say. **More context made the model terser and less complete.**

That is a finding about **prompt composition**, not about the pack: the
recipe and the pack are both instructions, and stacking them produced
omission rather than compliance. It is worth a dedicated test.

---

## The calibration data S6 needs

`scripts/aleph-s5-taxonomy.js` extracts the failure shapes from the answers.
`scripts/aleph-s5-taxonomy-validate.js` cross-checks each shape's TEXT
detector against the PATCHED TREE, because **a confidence scorer sees the
answer text only — it never sees the repository.**

### Reliable — usable as confidence checks

| Shape | Freq | Notes |
|---|---|---|
| `undefined-symbol` | **5/9** | the answer references an init function or struct type it never defines. Precision 1.0, recall 1.0 against the tree. |
| `enum-member-not-counted` | 0/9 | a member placed after the `numOpClasses` sentinel |
| `include-missing` | 0/9 | the header is never included in `op_derived.h` |
| `source-not-compiled` | 0/9 | the source is never added to the `CSRCS` list |
| `makefile-path-not-app-dir` | 0/9 | the path is not `$(APP_DIR)`-relative, so it does not resolve |

**Only `undefined-symbol` has a non-zero frequency in this corpus.** The
other four are structurally sound but did not occur in 9 answers. They are
candidates, not calibrations — a check for a shape that occurred once in
nine answers adds noise for almost no signal.

### Unreliable — must NOT ship as confidence checks

| Shape | Why |
|---|---|
| `enum-registry-not-grown-together` | **the cause is invisible in the text.** Arm C-s42 wrote a correct-looking enum edit, anchored on `//--- function types` — a line *after* the enum's closing brace. The member landed outside the enum, was not counted, and left `enum=66, registry=67`. The answer text says "add `eOpMax` to op.h", which it did. Nothing in the text shows the member is in the wrong place. |

**This is a GATE, not a confidence check** — and the aleph conductor domain
already has the gates that catch it. The taxonomy records it so S6 does not
try to solve it with a regex.

### The calibration curve

```
COMMON (>= 40%)  ->  undefined-symbol   (5/9)          <- a check here pays for itself
RARE   (< 40%)   ->  the other four     (0/9 each)     <- candidates, not calibrations
TREE-ONLY        ->  enum-registry-not-grown-together   <- a gate, not a check
```

---

## What this says about S6

The stage definition (`LEXICOGRAPHER-PROMPT.md:200`) asks S6 to extend
`confidenceScorer.ts` with C/embedded structural checks, and says it "needs S5
first — you need real failure data to calibrate against."

**The failure data now exists, and it is thin.** One reliably detectable
shape at 5/9. S6 should:

1. Implement `undefined-symbol` — it is the one shape with both a real
   frequency and a verified text detector (precision 1.0, recall 1.0 on 9
   answers). It is decidable from the answer alone: collect the symbols the
   answer USES (`&op_x_init`, `sizeof(op_x_t)`) and check each is DEFINED
   somewhere in the answer.
2. **Not** implement `enum-registry-not-grown-together` as a confidence check.
   The cause is only visible in the tree. The conductor's gates already
   cover it.
3. Treat the other three as candidates to be validated against a LARGER
   corpus, not shipped on this evidence.

**And the corpus needs to be bigger before S6's thresholds mean anything.**
9 answers, 3 per arm, one model, one task. The pack-vs-pack comparison on
creative-prose established that a difference of 7 violations did not survive
a re-run with a different prompt distribution. A 1–3 point difference on 9
answers will not survive either.

---

## Reproduction

```bash
# the demo (3 arms x 3 seeds; ~25 minutes)
node scripts/aleph-s5-demo.js --arm both --seeds 42,7,101 --out /tmp/aleph-s5-demo

# re-score the SAVED answers with a fixed applier (no model calls)
node scripts/aleph-s5-demo.js --reapply --seeds 42,7,101 --out /tmp/aleph-s5-demo

# the failure taxonomy and its validation
node scripts/aleph-s5-taxonomy.js
node scripts/aleph-s5-taxonomy-validate.js
```

The `--reapply` mode exists because of a rule the S5 work established: **the
model's answer is the artifact under test; the applier is the harness.** When
the applier is fixed, the answers do not change, so the measurement must be
recomputed from the saved answers — never regenerated. Regenerating would
measure a different sample and hide the fix.

---

## Safety

`~/aleph` was **never modified**: clean tree, HEAD `3c1601ef`, matching the
recorded baseline `git_head`. Every run used `git archive` into a sandbox
under `/tmp`. The `add_operator` helper was exercised only against copies.

## Honest limits

- **n=3 per arm, one model, one task.** The arm differences are inside the
  noise floor, so the honest verdict is "no difference", not "the pack loses".
- The measurement is differential against ONE pristine tree. It does not
  compile the result — a compile gate would be the ground truth, and the
  container build takes minutes.
- The applier is a harness component that could still be wrong in ways the
  validation did not expose. It was validated against a known-good tree, but
  that is one point.
- Arm A's short answers are a striking result, and the explanation offered
  (stacked instructions → omission) is a HYPOTHESIS, not a measurement.
