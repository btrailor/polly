# Finding: the seed-101 defect was a HARNESS defect, not a pack defect

**Found:** 2026-11-08, while chasing the one remaining failure in the
codemap correction's three-seed verification (seed 101, 19/21).

## The symptom

With the codemap grounding correction applied, seed 101 still failed two
checks:

```
the new source is in the config.mk CSRCS list
the compiled source set grew by exactly one
```

The answer's `config.mk` edit was:

```
--- FILE: apps/bees/config.mk
--- OP: append_to_block
--- ANCHOR: $(APP_DIR)/src/ops/op_linlin.c \
	$(APP_DIR)/src/ops/op_list4.c \
--- CODE:
	$(APP_DIR)/src/ops/op_max.c \
```

The new entry is **correct** — right path, right tab, right backslash.
The **anchor** is wrong: `op_linlin.c` and `op_list4.c` are not adjacent
in the tree. `op_list2.c` sits between them, so the edit never lands.

## The cause: the anchor was not in the model's context

Two facts, both verified against the tree:

**1. The `config.mk` excerpt showed NONE of the 66 `ops/` entries.**

The demo builds the excerpt from the head (6 lines) and tail (4 lines)
of the `CSRCS` block, with `... (more entries) ...` between:

```
// the CSRCS list (makefile continuation: every line ends with a backslash)
CSRCS += \
	$(APP_DIR)/src/app_bees.c \
	$(APP_DIR)/src/app_timers.c \
	$(APP_DIR)/src/dynamic_network.c \
	$(APP_DIR)/src/dynamic_flash_buffer.c \
	$(APP_DIR)/src/files.c \
  ... (more entries) ...
	$(APP_DIR)/src/scalers/scaler_integrator_short.c \
	$(APP_DIR)/src/scalers/scaler_note.c \
	$(APP_DIR)/src/scalers/scaler_label.c \
	$(APP_DIR)/src/scalers/scaler_short.c \
```

The `ops/` group — 66 entries, the whole neighbourhood the new source
has to be placed in — is entirely inside the elided region. The model
was asked to position an edit among 66 lines it had never seen.

**2. The `op.c` excerpt's tail ends at `LINLIN` and `LIST4`.**

```
    .size = sizeof(op_linlin_t),
    .init = &op_linlin_init,
    .deinit = NULL
  }, {
    .name = "LIST4",
    .size = sizeof(op_list4_t),
    .init = &op_list4_init,
    .deinit = NULL
  }
};
```

Those are the last two registry entries the excerpt showed.

**So the model anchored on `op_linlin.c` and `op_list4.c` — the only
`op_*` names it had actually been shown.** It transplanted the
neighbours of one file's tail into another file's list.

## What this means

**The task was not satisfiable from the given context.** No pack text
can fix that. The model was given a file to edit and told to place an
entry among neighbours it was never shown.

**This also explains why the PACK's worked example did not help.** The
correction says the neighbours are `op_maginc.c` and `op_mem0d.c`, and
shows the exact three lines. Seed 101 did not use it — because using it
would mean quoting a line the model had no evidence was in the file at
all, and the model has no way to know that the pack's example is
grounded in the tree it is editing.

That is the real constraint on a pack's authority: **a pack can state a
fact, but a model can only use a fact it believes is true of the tree in
front of it.** The anchor lines the pack supplies are only trustworthy
to the model where the excerpt corroborates them.

## The corroboration that works

`apps/bees/src/op_derived.h` — the excerpt shows the **whole** list:

```
// the operator header include list (keep it alphabetical)
#include "ops/op_add.h"
#include "ops/op_accum.h"
...
#include "ops/op_maginc.h"
#include "ops/op_mem0d.h"
...
#include "ops/op_ww.h"
```

Here the model's chosen anchor (`ops/op_mem0d.h`, in seed 42) IS in the
excerpt. The include edit succeeded. **The include file's excerpt shows
the whole list; the makefile's excerpt shows none of the ops group.**
That is the whole difference between the edit that worked and the edit
that did not.

## The fix (harness, not pack)

The excerpt for `apps/bees/config.mk` must show the `ops/` group. The
group is 66 lines; the whole `CSRCS` block is 115. Showing the whole
block is within the excerpt's budget, and it is what makes the
placement decidable.

The excerpt becomes: the `CSRCS` header, the whole `ops/` group
verbatim, and the lines around it — enough to show the group's
boundaries and the entry shape, without eliding the part the edit has
to land in.

## What this finding does NOT claim

- **It is not a pack defect, and no pack change is proposed.** The pack
  already states the correct neighbours and shows the exact three
  lines. The model could not use that fact because the context
  contradicted it.
- **It does not weaken the codemap correction.** That correction fixed
  six invented anchors into zero invented anchors across the corpus, and
  the seed-42 run's anchors are corroborated by the excerpt. This
  finding is about the ONE case that survives, and it explains it.
- **It is a finding about excerpt design, and it generalises:** an
  excerpt that elides the region an edit must land in makes the task
  unsatisfiable, and the model will resolve the impossibility by
  inventing — or, here, by transplanting a neighbour from a different
  file's excerpt.

## Provenance

| | |
|---|---|
| Trigger | the three-seed verification of the codemap correction |
| Model | `qwen2.5-coder:32b`, arm C (pack alone), seed 101 |
| Symptom | `the new source is in the config.mk CSRCS list` — 19/21 |
| Cause | the `config.mk` excerpt showed 0 of the 66 `ops/` entries |
| Fix | `scripts/aleph-s5-demo.js` — the excerpt shows the `ops/` group |

**Verification:** `validation-results/aleph-s5-excerpt-and-tab/` — arm C,
seeds 42 / 7 / 101, **63 / 63** (21/21 on every seed), 23/23 edits
applied, 17 anchors with zero invented. The arc across the three
corrections: 17/21 → 61/63 → 62/63 (after this fix) → 63/63 (after the
TAB correction).

**Companion correction:** the one remaining failure after this fix was a
TAB, not an anchor — see
`packs/aleph-bees/staging/CORRECTION-codemap-tab-character.md`.
