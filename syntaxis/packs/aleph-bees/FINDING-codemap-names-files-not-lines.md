# Finding: the codemap names FILES but never LINES — the model invents its own anchors

**Found:** 2026-11-08, while verifying the operator-entry correction
(`676d9e0`) against the S5 end-to-end demonstration.

## The symptom

With the operator entry fixed, the failure moved from an *omission* to a
*hallucination*. The model now created the files, but it invented the
codebase around them. Six anchors it chose, checked against the real
tree:

| What the model anchored on | Exists in the tree? |
|---|---|
| `static const op_desc_t userOpTypes[] = {` | **no** — the real one is `const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {` |
| `#include "ops/op_osc.c"` | **no** — there is no `op_osc.c` |
| `CSRCS += $(SRC_PATH)/src/ops/op_math.c \` | **no** — the real one is `CSRCS += \` |
| `eOpNumOps` | **no** — the real sentinel is `numOpClasses` |
| `{ "OSC", sizeof(op_osc_t), &op_osc_init, NULL },` | **no** — there is no OSC operator |
| `op_registry[eOpNumOps] = { 0 };` | **no** — the registry is in `op.c`, not `net.c` |

Six anchors, **zero of them real**. The model produced a plausible
firmware, not *this* firmware.

## The cause

**The codemap entry names the FILES but never the LINES.**

The codemap's file map gives a path, a line count, and a role:

```
| `apps/bees/src/op.c` | 529 | Base operator lifecycle and positional `op_registry[]`. |
```

That tells the model *where* `op_registry[]` lives. It does not tell the
model what the declaration is called, what type it has, or what its
bound is. A model that must position an edit needs to know what the
target line looks like. With nothing to anchor on, it invents an
anchor — and an invented anchor is a wrong edit that still *looks*
right.

Checked directly: before this correction the codemap body contained
**none** of the four real declaration lines.

## The correction

A new "Anchor lines" section in the codemap, plus a "Where each edit
goes" section, plus three DO NOTs. The anchors are quoted verbatim from
the tree — including the trailing space on `numOpClasses // dummy/count `
and the TAB inside the `handler.c` line.

### What the correction had to get right, and what it took to get there

The first version of this correction was not enough, and the reason is
worth recording: **an anchor says where to aim, not where the new line
goes, and not what the new line looks like.** Six successive runs, each
fixing exactly one thing the previous run got wrong:

| Run | What the model still got wrong | What the correction added |
|---|---|---|
| 1 | used the template `#include "ops/op_<name>.h"` **verbatim** as the anchor — a line that does not exist | concrete anchors only, never a `<name>` template |
| 2 | created the files at `ops/op_max.h` (repo root) — read the *include* path as the *file* path | the include path and the file path are different paths |
| 3 | wrote the `CSRCS` entry without the tab | the tab is part of the line, shown in the example |
| 4 | wrote `$(APP_DIR)/ops/op_max.c` — dropped `src/` | `APP_DIR` is `apps/bees`, so the path is `$(APP_DIR)/src/ops/…` |
| 5 | appended the include to the end of the block instead of between its neighbours | the include list is alphabetical, add between neighbours |
| 6 | put the new include between `op_mul` and `op_param` — wrong, because `op_max` sorts *before* `op_mul` | the worked example, with the true neighbours `op_maginc` / `op_mem0d` |

Run 6 also produced a registry entry written positionally
(`{ "MAX", sizeof(op_max_t), &op_max_init, NULL },`) instead of with
designated initializers (`.name = "MAX",` / `.size = …` / `.init = …` /
`.deinit = NULL`), and tried to edit `NUM_USER_OP_TYPES` in `op.c` when
the `#define` lives in `op.h`. Both were added to the pack.

**The lesson, stated plainly:** a 32B model does not infer placement.
It needs the concrete neighbour, the concrete shape, and the concrete
file the thing lives in. "Add it between its neighbours" is a rule the
model will apply by guessing a neighbour; "it goes between
`op_maginc.h` and `op_mem0d.h`" is not a guess.

## The verification

Arm C (pack alone), `qwen2.5-coder:32b`, seeds 42, 7, 101, the S5 task
(add the `MAX` operator to the BEES firmware):

| Seed | Structural checks | Edits applied | Failed |
|---|---|---|---|
| 42 | **21 / 21** | 7 / 7 | — |
| 7 | **21 / 21** | 7 / 7 | — |
| 101 | 19 / 21 | 6 / 7 | the `config.mk` edit |

**Total: 61 / 63** (mean 20.33 of 21), against 17 / 21 before the
correction on the same task and the same seed.

Every anchor the model chose in the seed-42 run is a **real** line in
the tree. Zero invented anchors, down from six of six.

The one remaining failure (seed 101) is the model inventing an
adjacency: it anchored on a two-line block,
`$(APP_DIR)/src/ops/op_linlin.c \` + `$(APP_DIR)/src/ops/op_list4.c \`,
but `op_list2.c` sits between those two lines in the tree. It skipped
an entry that is there.

## What this does NOT claim

- **n=3 on one task.** This shows the correction removes *these*
  failures. It does not prove the model stops inventing in general.
- **It is not a superiority claim.** The S5 measurement showed no
  significant difference between the pack arms and the bare model, and
  this correction does not change that. What it shows is that a
  *specific, named* omission in the pack — the absent anchor lines —
  produced a *specific, named* failure, and closing the omission
  closed most of the failure. That is a pack-quality result, not a
  pack-versus-no-pack result.
- **The applier was also fixed.** Three bugs in the harness were
  found and fixed along the way (a makefile continuation inserted at
  the wrong place, a trailing blank line silently ending a
  continuation, and the `op_derived.h` placement check flagging a
  correctly-placed include). Those were harness bugs that were
  masquerading as model failures. The model output was never repaired;
  the harness was.

## Provenance

| | |
|---|---|
| Trigger | the S5 demo re-run after `676d9e0` |
| Model | `qwen2.5-coder:32b`, pack injected (arm C), seeds 42 / 7 / 101 |
| Invented anchors before | 6 of 6 |
| Invented anchors after (seed 42) | 0 of 5 |
| Structural score before | 17 / 21 |
| Structural score after | 61 / 63 across three seeds |
| Correction | `packs/aleph-bees/staging/CORRECTION-codemap-anchor-lines.md` |
