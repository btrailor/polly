# Measurement: the codemap anchor-lines correction

**Date:** 2026-11-08
**Commit:** `0a282ec`
**Model:** `qwen2.5-coder:32b` at `http://localhost:11434/api/chat`
**Task:** the S5 task — add the `MAX` operator to the BEES firmware
**Corrected pack:** `packs/aleph-bees` with the anchor-lines section
(see `packs/aleph-bees/staging/CORRECTION-codemap-anchor-lines.md`)

This directory is the verification record for the codemap correction.
It does NOT replace `validation-results/aleph-s5-demo/`, which holds
the earlier measurement — including the result that showed **no**
significant difference between the pack arms and the bare model.

---

## The three-arm run (seed 42)

| Arm | What it got | Structural checks | Edits applied |
|-----|-------------|-------------------|---------------|
| A | pack + conductor recipe | **21 / 21** | 7 / 7 |
| C | pack alone | **21 / 21** | 7 / 7 |
| B | bare model | **10 / 21** | 4 / 4 |

The bare model's 11 failures:

```
the new enum id eOpMax has a registry entry
every registry entry still resolves its enum id from source
no registry entry disagrees with its position
userOpTypes gained exactly one initializer
the new operator is in userOpTypes
the new source file exists
the new include is in the right position in op_derived.h
the compiled source set grew by exactly one
the makefile continuation is intact (no source dropped)
the new source defines op_max_init
the new header defines op_max_t
```

That is the original omission failure, unchanged: the bare model
registers the operator and never creates it.

## The three-seed run (arm C, pack alone)

| Seed | Structural checks | Edits applied | Failed |
|------|-------------------|---------------|--------|
| 42 | **21 / 21** | 7 / 7 | — |
| 7 | **21 / 21** | 7 / 7 | — |
| 101 | 19 / 21 | 6 / 7 | the `config.mk` edit |

**Total 61 / 63** (mean 20.33 of 21), against **17 / 21** before the
correction on the same task and the same seed.

The one failure (seed 101) is the model inventing an adjacency: it
anchored on the two-line block

```
	$(APP_DIR)/src/ops/op_linlin.c \
	$(APP_DIR)/src/ops/op_list4.c \
```

but `op_list2.c` sits between those two lines in the tree. It skipped an
entry that is there.

## Anchor reality check (seed 42, arm C)

Every anchor the model chose is a real line in the tree. Zero invented,
down from six of six before the correction.

| The model anchored on | Real? |
|-----------------------|-------|
| `numOpClasses // dummy/count` | yes — `apps/bees/src/op.h` |
| `const op_desc_t op_registry[numOpClasses] = {` | yes — `apps/bees/src/op.c` |
| `const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {` | yes — `apps/bees/src/op.c` |
| `CSRCS += \` | yes — `apps/bees/config.mk` |
| `#include "ops/op_mem0d.h"` | yes — `apps/bees/src/op_derived.h` |

Hallucinated symbols, all absent from the answer: `op_osc`,
`eOpNumOps`, `$(SRC_PATH)`, `op_pool.h`, `.opId`, `net.c`.

---

## What this measurement does and does not show

**It shows** that a specific, named omission in the pack — the codemap
named files but never lines, so the model had to invent its anchors —
produced a specific, named failure (six invented anchors out of six),
and that closing the omission closed the failure (zero invented
anchors, 61/63 structural checks).

**It does not show** that the pack beats the bare model. That was the
question the earlier `aleph-s5-demo` measurement asked, and the answer
there was **no significant difference** against a noise floor of 6. This
run does not overturn that; it changes what the pack arms do (they now
score 21/21 where they previously did not) and the bare arm is
unchanged at 10/21 on this seed.

**It is n=1 task.** One task, one model, three seeds for arm C and one
seed for the three-arm comparison. The failure taxonomy in
`aleph-s5-demo/failure-taxonomy.json` exists precisely because a
single task does not generalise.

**The harness was fixed alongside the pack.** Three bugs in
`scripts/aleph-s5-demo.js` were found during this work and each had been
masquerading as a model failure: a makefile continuation inserted at
the wrong place, a trailing blank line silently ending a continuation,
and the `op_derived.h` placement check flagging a correctly-placed
include. The model output was never repaired — the harness was. The
scores above are measured against the fixed harness, and the earlier
17/21 baseline was measured against the broken one, so the two numbers
are not strictly comparable.

## Files

| File | What |
|------|------|
| `arm-{A,B,C}-s42-result.json` | the three-arm run, seed 42 |
| `arm-{A,B,C}-s42-answer.md` | the raw model answers for those runs |
| `arm-C-s{7,101}-result.json` | the two extra arm C seeds |
| `arm-C-s{7,101}-answer.md` | the raw model answers for those seeds |
| `summary.json` | the three-arm summary (seed 42) |
| `summary-3seed-armC.json` | the arm C summary (three seeds) |
