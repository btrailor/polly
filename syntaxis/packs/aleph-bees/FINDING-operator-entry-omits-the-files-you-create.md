# Finding: the operator entry omits the two files you must CREATE

**Found:** 2026-11-08, while analysing the S5 end-to-end demonstration
(`validation-results/aleph-s5-demo/`).

## The symptom

The single most common failure in the corpus — 3/3 seeds in arm A and 3/3
in arm B, 6 of 9 answers overall — was:

> The answer wrote a registry entry naming `op_max_init` and
> `sizeof(op_max_t)`, but **never created the file that defines them.**

Arms A and B wrote the edit *registering* the operator and omitted the
edit *implementing* it. The result does not compile. Arm C — pack alone —
created both files in 3/3 seeds, and was the only arm whose registry
entries resolved.

## The cause, in the pack's own text

`packs/aleph-bees/patterns/aleph-bees-operator.json` has a "Where things
go" table that a model reads to decide which files to touch:

| Task | File |
|------|------|
| Add enum entry | `apps/bees/src/op.h` |
| Add registry entry | `apps/bees/src/op.c` |
| Expose struct/init | `apps/bees/src/op_derived.h` |
| Make user-creatable | `apps/bees/src/op.c::userOpTypes[]` |
| Pick pool size | `apps/bees/src/op_pool.h` |

**That table lists four files to EDIT and does not mention the two files
to CREATE.** It never names `apps/bees/src/ops/op_foo.{h,c}`, and it
never names `apps/bees/config.mk`.

So the table is not a five-point recipe — it is a four-point recipe that
looks complete. A model that follows it precisely produces exactly the
failure the corpus shows: the operator is registered but does not exist.

**The pack's DO NOT list does not cover this either.** A search of all 43
rules for the implementation file, `ops/op_*`, or "create the source"
returns **zero matches**. The defect the corpus most often produced has
no rule and no table row.

## Why this matters beyond the S5 task

This is the pack's own subject. `aleph-bees-operator` is the entry the
brief calls "the highest-value pattern skill -- adding an operator is the
most templated task in the repo". If the entry that teaches the task
omits two of its five steps, the pack teaches a subtly incomplete version
of the thing it is best at.

The consequence for the confidence checks is direct: `undefined-symbol`
— "the answer references a symbol it never defines" — measured **4/9** in
the corpus, the highest-frequency defect class by a wide margin. That
check's value is entirely in catching this shape, and the pack is not
helping the model avoid it.

## THE FIX — APPLIED 2026-11-08 (commit `676d9e0`)

The correction was staged as a reviewable artifact
(`staging/CORRECTION-operator-entry-five-points.md`), applied through
`scripts/apply-correction.js`, and verified.

**VERIFIED against the same task, same seed, with the corrected pack
injected:**

| | before | after |
|---|---|---|
| creates `op_max.h` | 0/9 | **yes** |
| creates `op_max.c` | 3/9 (arm C only) | **yes** |
| defines `op_max_init` | 3/9 | **yes** |
| defines `op_max_t` | 3/9 | **yes** |
| **dangling symbol (the failure shape)** | **6/9** | **0/1** |

The model now writes a complete, correct operator implementation: the
struct with `op_t super` first, `outs[0] = -1`, `.type = eOpMax`, and the
pickle/unpickle pair.

**IT NOW FAILS DIFFERENTLY, AND BETTER.** The new answer invents a
surrounding codebase — `op_osc.c`, `eOpNumOps`, `$(SRC_PATH)`,
`op_registry[eOpNumOps]` — none of which exist. That is a
**hallucination** failure rather than an **omission** failure: the
operator implementation is right, and the *context* is wrong.

So the next correction is about **grounding the model in the real tree**,
not about the operator recipe. The pack's codemap entry is the place
that knowledge belongs — and note that this run answered with the pack
injected, so the codemap was present and still did not prevent the
invented files.

## The original proposal, for the record

Three changes, in order of leverage:

1. **Add the two missing rows to the table:**

   | Task | File |
   |------|------|
   | Create the implementation | `apps/bees/src/ops/op_foo.c` |
   | Declare the struct | `apps/bees/src/ops/op_foo.h` |
   | Compile the new source | `apps/bees/config.mk` (the `CSRCS` list) |

2. **Add the matching DO NOT**, in the shape the pack already uses:

   > DO NOT register an operator without creating its implementation --
   > the registry entry names `op_foo_init` and `sizeof(op_foo_t)`, and
   > neither exists until `apps/bees/src/ops/op_foo.c` and
   > `apps/bees/src/ops/op_foo.h` are created. The source compiles
   > without them and fails at link time.

3. **Re-run the S5 demo against the fixed pack.** The corpus already
   contains the answers that break this shape, so the measurement is
   immediate: if the fix works, the `undefined-symbol` rate falls.

## Note on the corpus

The bare model (arm B) fails this too, 3/3. So this is not a case of
"the pack failed to help" -- it is a case of **the pack not containing
the knowledge that would have helped**, and the corpus proving it by
producing the failure in the arms with and without the pack alike.

That is the most actionable kind of finding this method can produce: a
specific, reproducible failure mode, traced to a specific omission in the
pack, with the fix stated.
