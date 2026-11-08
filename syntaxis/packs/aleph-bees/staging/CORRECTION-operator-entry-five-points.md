# Staged correction: `aleph-bees-operator` — the missing edit points

**Status:** APPLIED — applied to the live pack on 2026-11-08 (commit `676d9e0`) and verified.
**Raised by:** the S5 end-to-end demonstration (`validation-results/aleph-s5-demo/`).
**Date:** 2026-11-08.

---

## Why this correction exists

The S5 corpus (3 arms × 3 seeds = 9 real model answers) produced one
failure shape more often than any other — **6 of 9 answers**, including
**3/3 in the bare arm**:

> The answer wrote a registry entry naming `op_max_init` and
> `sizeof(op_max_t)`, but never created the file that defines them.

The code does not compile. The S6 check `undefined-symbol` catches exactly
those 4 dangling answers and none of the 5 clean ones, so it is precisely
targeted at this shape — it just had no rule to point at.

**The cause is in the pack's own text.** The operator entry's "Where things
go" table is the list a model reads to decide which files to touch. It
names four files **to edit** and never mentions the two files **to
create**, or the one file **to compile**. A model that follows the table
precisely produces exactly this failure.

---

## Edit 1 of 2 — `packs/aleph-bees/patterns/aleph-bees-operator.json`

The "Where things go" table gains the three steps it was missing. They
are placed in the order the work happens: the implementation is written
before it is exposed, registered, made user-creatable, and compiled.

```replace
FIND:
| Add enum entry | `apps/bees/src/op.h` |
| Add registry entry | `apps/bees/src/op.c` |
| Expose struct/init | `apps/bees/src/op_derived.h` |
| Make user-creatable | `apps/bees/src/op.c::userOpTypes[]` |
| Pick pool size | `apps/bees/src/op_pool.h` |

REPLACE:
| Add enum entry | `apps/bees/src/op.h` |
| Write the implementation | `apps/bees/src/ops/op_foo.c` |
| Declare the struct | `apps/bees/src/ops/op_foo.h` |
| Add registry entry | `apps/bees/src/op.c` |
| Expose struct/init | `apps/bees/src/op_derived.h` |
| Make user-creatable | `apps/bees/src/op.c::userOpTypes[]` |
| Compile the new source | `apps/bees/config.mk` (the `CSRCS` list) |
| Pick pool size | `apps/bees/src/op_pool.h` |
```

---

## Edit 2 of 2 — `packs/aleph-bees/patterns/aleph-bees-operator.json`

One DO NOT, in the shape the rest of the pack's rules use: name the wrong
concept and the right one in the same line.

```replace
FIND:
## Rules

- DO NOT use standard `+`/`-`/`*` on `io_t` when saturation matters

REPLACE:
## Rules

- DO NOT register an operator without creating its implementation — the registry entry names `op_foo_init` and `sizeof(op_foo_t)`, and neither exists until `apps/bees/src/ops/op_foo.c` and `apps/bees/src/ops/op_foo.h` are written. The source compiles without them and fails at link time.
- DO NOT use standard `+`/`-`/`*` on `io_t` when saturation matters
```

---

## Why these exact words

**The table rows are ordered the way the work happens** — write the
implementation, declare the struct, expose it, register it, make it
user-creatable, compile it. The enum row stays first because the enum
value has to exist before anything can reference it.

**The DO NOT names the wrong concept and the right one in the same line**,
which is the shape the rest of the pack's rules use: *the registry entry
names X and Y, and neither exists until you write A and B.* That is
precisely the reasoning the model failed to apply — the failure was not
ignorance of the step but not connecting the registration to the
implementation.

**"Fails at link time"** is deliberate. The failure is silent at compile
time, which is why it survived 3/3 seeds in the bare arm and why the
`undefined-symbol` check exists.

**"The `CSRCS` list"** is named explicitly rather than just `config.mk`,
because that file holds several lists and the model has to pick the
compiled-source one. `BUILD.md`'s own example and the pack's build entry
both use `CSRCS`.

---

## What this correction does NOT claim

- It does not claim the pack now beats the bare model. That is measured by
  the re-run below, not assumed.
- It does not change the S6 confidence checks. `undefined-symbol` already
  targets this shape at precision 1.0 / recall 1.0.
- It does not touch the other six entries. `aleph-bfin-module`'s table
  does name the files to create (`params.c`, `module_custom.h`); the
  operator entry is the one that does not.

---

## How to approve it

```bash
cd ~/.openclaw/workspace/projects/syntaxis

# see what would change
node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-operator-entry-five-points.md \
  --dry-run

# apply it, regenerate the sidecar, reinstall the skills, verify
node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-operator-entry-five-points.md
```

The tool backs the pack up first, refuses a correction whose search text
no longer matches exactly once, regenerates `rules.json`, reinstalls the
skills, and verifies the canonical and installed copies are byte-identical.
On any failure it restores the backup.

---

## The verification that comes after

The corpus already contains the answers that break this shape, so the
measurement is immediate and needs no new model calls:

```bash
cd ~/.openclaw/workspace/projects/syntaxis
node scripts/aleph-s5-demo.js --reapply --seeds 42,7,101 --out /tmp/aleph-s5-verify
node scripts/aleph-check-evaluation.js
```

**The prediction to test:** with the corrected pack, the
`undefined-symbol` rate falls below its current **4/9**.

**And the honest caveat:** a corpus of 9 answers cannot resolve a small
effect — the noise floor is 6 points. So this re-run can show the fix
*removes a specific failure mode* (which it will, because the corpus
contains those failures), but it cannot prove the pack now beats the bare
model. That needs the larger corpus.

---

## Provenance

| | |
|---|---|
| Corpus | `validation-results/aleph-s5-demo/` — 9 answers, 3 arms × 3 seeds |
| Model | `qwen2.5-coder:32b` (local Ollama) |
| Failure shape | 6/9 answers; 3/3 in the bare arm |
| Check that targets it | `undefined-symbol` (S6), precision 1.0 / recall 1.0 |
| Full diagnosis | `packs/aleph-bees/FINDING-operator-entry-omits-the-files-you-create.md` |
