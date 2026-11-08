# RESULTS — Aleph/BEES S5 end-to-end demonstration

**Date:** 2026-11-08
**Model:** `qwen2.5-coder:32b` (local Ollama, `localhost:11434`)
**Seeds:** 42, 7, 101
**Arms:** A = pack + recipe · C = pack only · B = bare
**Harness:** `syntaxis/scripts/aleph-s5-demo.js`, `syntaxis/scripts/aleph-s5-measure.py`
**Report:** `syntaxis/reports/aleph-s5-end-to-end-demo-2026-11-08.md`
**Canonical Aleph tree:** UNTOUCHED — every run used a `git archive` copy under `/tmp`.

---

## The task

Add a `MAX` operator to the BEES firmware: two inputs, the larger out.
Enum id `eOpMax`, sources `op_max.{h,c}`. The model must produce the exact
edits for all five edit points.

## The measurement

**21 structural checks computed from the PATCHED TREE**, not from the
model's prose. Each asks whether the operator is actually reachable.

The checks are **differential**: the pristine tree already has real quirks
(`userOpTypes[]` has 65 initializers for 62 slots; `op_derived.h`'s include
list has 6 disorder points), so a check that asserted absolute correctness
would score the model for the tree's pre-existing state. Every check
compares patched against pristine and fails only on a **new** deviation.

**The measurement was validated before it was used:** 20/20 on a known-good
tree, 11/20 on a broken one.

## Result

| Arm | Knowledge | Mean | Range | Edits applied | Prompt tok | Gen tok |
|---|---|---|---|---|---|---|
| **A** | pack + recipe | 12.33 | 12–13 | 15/15 | 10,205 | 232–237 |
| **C** | pack only | **15.67** | 14–18 | 18/18 | 9,609 | 961–970 |
| **B** | bare | 14.00 | 10–16 | 16/16 | 1,651 | 188–691 |

### VERDICT: NO SIGNIFICANT DIFFERENCE

The **noise floor** — the widest seed-to-seed range, arm B's 10–16 — is **6**.
The largest arm difference is **2.67**. Every arm difference is inside the
noise. With n=3 per arm, these arms are indistinguishable.

**The honest verdict is "no difference", not "the pack loses".** A pack
that cannot be shown to beat the bare model is worse than none, and
reporting that honestly is worth more than a confident-looking number.

### The cost of the knowledge

Restoring the token counts made the sharpest number in the run visible:

| Arm | Prompt tok | Gen tok | Total | Score |
|---|---|---|---|---|
| A (pack + recipe) | 10,205 | 706 | 10,911 | 12.33/21 |
| C (pack only) | 9,609 | 2,895 | 12,504 | 15.67/21 |
| **B (bare)** | **1,651** | 1,366 | **3,017** | **14.00/21** |

**The bare arm spent 5.8x less context and scored 1.67 points HIGHER than
the pack+recipe arm** — and that 1.67 is inside the noise floor of 6. On
this task, with this model, the pack bought nothing measurable and cost
five times the context.

The full-context arm (C) spent 9,609 prompt tokens for +1.67 over bare,
which is also inside the noise. **So the honest cost statement is: 5.8x the
tokens for no measurable gain.**

Two things could explain that, and this run cannot separate them:

1. **The pack's content does not help this task.** The task is the one the
   pack was written FOR — adding a BEES operator is the `aleph-bees-operator`
   entry's subject. If the knowledge were effective here, it should show up
   here first.
2. **The measurement is not sensitive enough to see a small real effect.**
   Nine answers, 21 checks, one model, one task. A 10-20% improvement in a
   specific check could be swamped by the noise in the other 20.

Either way, **the pack cannot be said to earn its context cost yet.** That
is a different claim from "the pack does not help", and it is the claim the
evidence actually supports.

### The one striking asymmetry

**Arm A's answers are ~4× shorter than arm C's** and never create the
source files:

| Arm | Creates `op_max.h` / `op_max.c` |
|---|---|
| A (pack + recipe) | **0/3** |
| C (pack only) | 3/3 |
| B (bare) | 2/3 |

Arm A wrote the *five edits* and stopped. It referenced `op_max_init` and
`sizeof(op_max_t)` but never created the file that defines them. That is
the `undefined-symbol` shape — the most common defect in the corpus.

**Why this matters, and why it is not simply "the pack hurt":** arm A was
given the pack (27,474 chars) **plus** the recipe (the five edit points
spelled out) — about 9,600 tokens of context describing how to add an
operator. The model produced a short, confident, structurally-shaped answer
that covered the edits the recipe named and silently omitted the two files
the recipe **also** named. It read as if the recipe told it everything it
needed to say.

**More context produced terseness and omission.** That is a finding about
**prompt composition**, not about the pack — and it is a hypothesis, not a
measurement.

## The failure taxonomy

`failure-taxonomy.json` — the shapes the model actually produced.
`taxonomy-validation.json` — each shape's **text** detector cross-checked
against the **patched tree**, because a confidence scorer sees the answer
text and never sees the repository.

| Shape | Freq | Text-detectable | Shipped |
|---|---|---|---|
| `undefined-symbol` | **4/9** | yes (precision 1.0, recall 1.0) | **on** |
| `enum-member-not-counted` | 0/9 | yes | opt-in |
| `include-missing` | 0/9 | yes | opt-in |
| `source-not-compiled` | 0/9 | yes | opt-in |
| `makefile-path-not-app-dir` | 0/9 | yes | opt-in |
| `enum-registry-not-grown-together` | 0/3 | **no** | **excluded** |

**The exclusion is the interesting one.** The model can write an answer that
looks entirely correct — "add `eOpMax` to op.h" — and still anchor the
edit on a line *after* the enum's closing brace, so the member lands
outside the enum and is not counted (`enum=66` against `registry=67`).
**Nothing in the text shows this.** It is a GATE-shaped defect: the aleph
conductor domain's `symbol-registered` gate already catches it, and a
regex here would only add noise.

## Files

| File | What |
|---|---|
| `summary.json` | the run summary: per-arm scores, token counts, check-failure frequencies |
| `arm-<X>-s<seed>-answer.md` | the model's raw answer, verbatim |
| `arm-<X>-s<seed>-result.json` | the per-run measurement: baseline, patched tree, all 21 checks |
| `failure-taxonomy.json` | the failure shapes, their frequencies, and the calibration split |
| `taxonomy-validation.json` | each shape's text detector vs the patched tree |

## Reproduction

```bash
# the demo (3 arms x 3 seeds; ~25 minutes)
node syntaxis/scripts/aleph-s5-demo.js --arm both --seeds 42,7,101 --out /tmp/aleph-s5-demo

# re-score the SAVED answers with a fixed applier (no model calls)
node syntaxis/scripts/aleph-s5-demo.js --reapply --seeds 42,7,101 --out /tmp/aleph-s5-demo

# the taxonomy and its validation
node syntaxis/scripts/aleph-s5-taxonomy.js
node syntaxis/scripts/aleph-s5-taxonomy-validate.js
```

`--reapply` exists because of a rule this work established: **the model's
answer is the artifact under test; the applier is the harness.** When the
applier is fixed, the answers do not change, so the measurement must be
recomputed from the saved answers — never regenerated.

## Open inbox entries

The stage brief asks for the open entries in `lexicon-inbox.md`. There are
three inboxes, and the Aleph work touched none of them:

| Inbox | Open | Belongs to |
|---|---|---|
| `~/.openclaw/workspace-the-lexicographer/lexicon-inbox.md` | 0 | this agent — the Aleph work produced no corrections to the Lexicographer's own methods |
| `~/.openclaw/workspace-norns-specialist/lexicon-inbox.md` | 11 (+1 format line) | the norns domain — untouched by this work |
| `~/.openclaw/workspace-creative-prose/lexicon-inbox.md` | 1 | the prose domain — untouched by this work |

**There is no Aleph inbox, because there is no Aleph specialist.** That is
the missing piece the proposal addresses: without a specialist, the Aleph
pack has no correction channel, and the S6 checks were calibrated against
nine direct-API answers rather than against an agent's working life.

## The known cost of the compile gate, stated plainly

**The compile gate is slow (minutes) and stateful**, and that breaks the
"fast, cheap, deterministic" property the other gates have. The split:

```
capture_build.sh   (the ACTION)  ->  build_dir/meta.json, build.log,
                                          artifacts/, tree/
c-compile.py       (the GATE)    ->  reads the report, decides
c-link.py          (the GATE)    ->  reads the map, decides
```

A gate gets a hard **15-second** timeout; an action gets **1800** for a
container build. The cost is that **the gate is only as fresh as the last
build** — so `c-compile` verifies the report still describes the tree as it
is *now* (same git HEAD, same dirty state) and fails loudly when it does
not. A stale report is a failure, not a pass.

For a specialist this means the loop has two speeds: the parse-only
actions (`list_operators`, `describe_focus_model`) finish in under a
second and carry the inner loop; the container build is the outer loop.

## Honest limits

- **n=3 per arm, one model, one task.** The arm differences are inside the
  noise floor, so the verdict is "no difference", not "the pack loses".
- The measurement is differential against ONE pristine tree. It does not
  compile the result — a compile gate would be the ground truth, and the
  container build takes minutes.
- The applier is a harness component that could still be wrong in ways the
  validation did not expose. It was validated against a known-good tree,
  but that is one point.
- Arm A's short answers are a striking result, and the explanation offered
  (stacked instructions → omission) is a **hypothesis, not a measurement**.
- No **ground truth** on hardware was performed: the tree was measured
  structurally, and the interactive surface was never exercised. That
  requires Brett and the physical Aleph.
