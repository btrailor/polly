# Staged correction: `aleph-bees-codemap` — the anchor lines are missing

**Status:** APPLIED — applied to the live pack on 2026-11-08 and verified.
Arm C (pack alone), `qwen2.5-coder:32b`, seeds 42 / 7 / 101: **61 / 63**
structural checks (mean 20.33 of 21), against 17 / 21 before the
correction. Every anchor the model chose in the seed-42 run is a real
line in the tree — zero invented, down from six of six.
**Raised by:** the S5 end-to-end demonstration, after the operator-entry
correction (`676d9e0`) moved the failure from an omission to a hallucination.
**Date:** 2026-11-08.

> **Note on the shape of this correction.** It went through six
> successive revisions before it worked, each fixing exactly one thing
> the previous revision got wrong. The table below records what each
> run showed, because the reasons are the transferable part: a 32B
> model does not infer *placement*, *shape*, or *path*. It needs the
> concrete neighbour, the concrete field names, and the concrete file.
>
> | Run | What the model still got wrong | What was added |
> |---|---|---|
> | 1 | used the template `#include "ops/op_<name>.h"` verbatim as an anchor — a line that does not exist | concrete anchors only |
> | 2 | created files at `ops/op_max.h` (repo root) — read the include path as the file path | the two paths are different |
> | 3 | wrote the `CSRCS` entry without the tab | the tab is part of the line |
> | 4 | wrote `$(APP_DIR)/ops/op_max.c` — dropped `src/` | `APP_DIR` is `apps/bees` |
> | 5 | appended the include to the end of the block | the list is alphabetical |
> | 6 | put the include between `op_mul` and `op_param` — wrong, `op_max` sorts before `op_mul` | the worked example with the true neighbours |
>
> Run 6 also produced a positional registry entry and tried to edit
> `NUM_USER_OP_TYPES` in `op.c`; both were added to the pack.

---

## Why this correction exists

The operator-entry correction fixed the omission failure: the model now
creates `op_max.h` and `op_max.c` and defines the symbols. The *next*
failure is that it invents the surrounding codebase:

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

**The codemap entry names the FILES but never the LINES.** A model that
has to edit a file needs to know what the target line looks like, so it
can position its edit. The codemap gives paths and roles:

```
| `apps/bees/src/op.c` | 529 | Base operator lifecycle and positional `op_registry[]`. |
```

That tells the model *where* `op_registry[]` lives. It does not tell the
model what the declaration is called, what type it has, or what its
bound is. With nothing to anchor on, the model invents an anchor — and an
invented anchor is a wrong edit that still *looks* right.

Checked directly: the codemap body contains **none** of the four real
declaration lines.

---

## The fix

One new section, listing the anchor lines verbatim, and one DO NOT.

### Edit 1 of 2 — `packs/aleph-bees/patterns/aleph-bees-codemap.json`

A new "Anchor lines" section, placed after "Where things go" and before
"Request lifecycle" — it is reference material, and the model reads it
when it is about to edit one of these files.

````replace
FIND:
## Request lifecycle

`event_next()` yields `{type, data}`; the main loop calls `app_event_handlers[type](data)`.

REPLACE:
## Anchor lines

Every anchor below is a line that EXISTS in the tree, quoted exactly.
Anchor on these — do not invent a line to aim at.

| File | Anchor line (verbatim) | What it is |
|------|------------------------|------------|
| `apps/bees/src/op.h` | `  numOpClasses // dummy/count ` | the enum sentinel — the last enum member (note: two leading spaces, and a trailing space) |
| `apps/bees/src/op.h` | `#define NUM_USER_OP_TYPES (numOpClasses - 4)` | the count of user-creatable operators |
| `apps/bees/src/op.c` | `const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {` | the user-creatable operator list |
| `apps/bees/src/op.c` | `const op_desc_t op_registry[numOpClasses] = {` | the positional operator registry |
| `apps/bees/config.mk` | `CSRCS += \` | the compiled-source list (in `apps/bees/config.mk`) |
| `apps/bees/src/op_derived.h` | `#include "ops/op_add.h"` | one include per operator, alphabetical |
| `apps/bees/src/handler.c` | `  app_event_handlers[ kEventAdc0 ]\t= &handle_Adc0 ;` | one event handler per line |

### Where each edit goes

**`apps/bees/src/op_derived.h` — the includes are one per line, and they
are alphabetical.** The block runs from `#include "ops/op_add.h"` down to
`#include "ops/op_ww.h"`, and the file says so itself: *"let's keep this
list alphabetical so we can easily see whether something is included."*
Add your include as its own line BETWEEN its alphabetical neighbours. Do
not append to the end of the block, and do not add it after the blank
line that follows the block.

The neighbours are found by NAME, not by position. A new `op_max.h`
goes between `op_maginc.h` and `op_mem0d.h` — compare the names
character by character: `op_m` then `a` against `op_m` then `e`, and
`a` comes first, so `op_max` sorts before `op_mem0d`. The edit is
anchored on the FIRST of those two:

```
#include "ops/op_maginc.h"
#include "ops/op_max.h"              <- the new line
#include "ops/op_mem0d.h"
```

**Do not anchor on the first or the last include.** The first include
(`ops/op_add.h`) and the last one (`ops/op_ww.h`) are both tempting
anchors and both wrong — anchoring there puts the new include at the
wrong end of the list.

**`apps/bees/config.mk` — the compiled-source list.** The header line is
`CSRCS += \` and the entries below it are TAB-indented, one per line, and
each ends with a backslash. Copy this entry EXACTLY — the character
before `$(APP_DIR)` is a TAB, and it is required:

```
	$(APP_DIR)/src/ops/op_add.c \
```

The `$(APP_DIR)` is a make variable — write it exactly. Do not write
`$(SRC_PATH)`, and do not write a path relative to the repo root.

`APP_DIR` is defined in `apps/aleph_avr32_config.mk` as
`APP_DIR = ../../apps/$(APP)`, so for the bees app `$(APP_DIR)` is
`../../apps/bees`. The entry therefore resolves like this:

```
	$(APP_DIR)/src/ops/op_add.c \        ->  ../../apps/bees/src/ops/op_add.c
```

**The `src/` is part of the path.** `$(APP_DIR)` is the `apps/bees`
directory, and the operator sources live one level further down, in
`apps/bees/src/ops/`. Writing `$(APP_DIR)/ops/op_max.c` (no `src/`)
resolves to `../../apps/bees/ops/op_max.c`, which does not exist — so
the source is never compiled, and the operator is missing from the
firmware even though the file is right there on disk.

The `op_*.c` entries are grouped together in the middle of the list; add
yours next to the other `ops/` entries, and find its neighbours by NAME:

```
	$(APP_DIR)/src/ops/op_maginc.c \
	$(APP_DIR)/src/ops/op_max.c \
	$(APP_DIR)/src/ops/op_mem0d.c \
```

**Do not anchor on the first or the last `ops/` entry.** The first is
`ops/op_add.c` and the last is `ops/op_param.c`; anchoring on either
puts the new entry at the wrong end of the group.

**The include path and the file path are DIFFERENT paths.**
`#include "ops/op_add.h"` is resolved relative to `apps/bees/src/`, so the
file it names lives at `apps/bees/src/ops/op_add.h`. The include line
does NOT mean the file is at `ops/op_add.h`. A model that reads the
include line as a repo-root path creates its new files in the repo
root, where nothing compiles them.

So when you write a new operator's header and source, create them at
`apps/bees/src/ops/op_<name>.h` and `apps/bees/src/ops/op_<name>.c`,
and in `op_derived.h` include them as `#include "ops/op_<name>.h"`.

**`apps/bees/src/op.c` — the registry entries use DESIGNATED
initializers, not positional ones.** `op_registry[]` is an array of
`op_desc_t`, and each entry names its fields:

```
  {
    .name = "MAX",
    .size = sizeof(op_max_t),
    .init = &op_max_init,
    .deinit = NULL
  },
```

Writing `{ "MAX", sizeof(op_max_t), &op_max_init, NULL },` instead is
positional, and it does not compile against `op_desc_t`.

`userOpTypes[]` is the other shape: an array of plain enum values, so
its entry is just the value line:

```
  eOpMax,
```

**`NUM_USER_OP_TYPES` is defined in `apps/bees/src/op.h`, not in
`op.c`.** The `#define NUM_USER_OP_TYPES (numOpClasses - 4)` line is in
`op.h`, right under the enum. Editing it in `op.c` lands nowhere.

**`apps/bees/src/handler.c` — one handler per line**, indented by two
spaces, with a TAB before the `=`:

```
  app_event_handlers[ kEventAdc0 ]\t= &handle_Adc0 ;
```

## Request lifecycle

`event_next()` yields `{type, data}`; the main loop calls `app_event_handlers[type](data)`.
````

### Edit 2 of 2 — `packs/aleph-bees/patterns/aleph-bees-codemap.json`

One DO NOT, in the pack's usual shape.

```replace
FIND:
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`.

REPLACE:
- DO NOT look for a main loop in `apps/bees/src/*.c` — the loop is in libavr32; BEES entry point is `app_launch()` in `apps/bees/src/app_bees.c`.
- DO NOT invent a declaration to anchor an edit on — `op_registry[]` is `const op_desc_t op_registry[numOpClasses] = {` in `apps/bees/src/op.c`, `userOpTypes[]` is `const op_id_t userOpTypes[NUM_USER_OP_TYPES] = {`, and the enum sentinel is `numOpClasses` in `apps/bees/src/op.h`. An invented anchor names a file or a symbol that does not exist, and the edit lands nowhere or lands wrong.
- DO NOT append a new `#include` to the end of the include block in `apps/bees/src/op_derived.h` — that list is alphabetical by design, and a new include belongs between its neighbours. Appending puts it outside the block and breaks the ordering the file is maintained for.
- DO NOT write a compiled-source entry as a repo-root-relative path — the `CSRCS` list in `apps/bees/config.mk` uses the make variable `$(APP_DIR)`, tab-indented, with a trailing backslash. A path like `../../apps/bees/src/ops/op_foo.c` is not in the list's shape and the source will not be compiled.
- DO NOT leave the `src/` out of a compiled-source path — `$(APP_DIR)` is `apps/bees`, so the operator source path is `$(APP_DIR)/src/ops/op_foo.c`. `$(APP_DIR)/ops/op_foo.c` resolves to a directory that does not exist, and the source silently does not get compiled.
- DO NOT leave the leading TAB off a compiled-source entry — every entry in the `CSRCS` list begins with a TAB character, then `$(APP_DIR)`, then the path, then a space, then a backslash. An entry written without that TAB is not in the list's shape, so the source is not compiled. TAB is a character, not a description: copy the line, do not retype it.
- DO NOT write a positional `op_registry[]` entry — the registry entries use designated initializers (`.name = "MAX",` / `.size = sizeof(op_max_t),` / `.init = &op_max_init,` / `.deinit = NULL`), and a positional `{ "MAX", sizeof(op_max_t), ... }` does not compile against `op_desc_t`.
- DO NOT edit `NUM_USER_OP_TYPES` in `op.c` — the `#define NUM_USER_OP_TYPES (numOpClasses - 4)` line is in `apps/bees/src/op.h`, directly under the enum.
```

---

## Why these exact words

**The anchor lines are quoted verbatim from the tree**, including the
trailing space on `numOpClasses // dummy/count ` and the TAB inside the
`handler.c` line — that is what the file actually contains, and an
anchor has to match the file.

**Each is the DECLARATION, not the usage.** A model needs to know that
the registry is `op_desc_t` and bounded by `numOpClasses`, because those
two facts are what make the registry positional. Quoting the declaration
gives both at once.

**`CSRCS += \` is quoted with its backslash** because that backslash is
the whole difference between a makefile continuation and a broken build.

**The compiled-list entry starts with a TAB CHARACTER.** The
`config.mk` entries are tab-indented and the tab is part of the line. A
model that writes `$(APP_DIR)/src/ops/op_max.c` without the tab
produces a line that does not match the list's shape — and the pack's
build entry never showed a `CSRCS` line at all (`CSRCS` appears nowhere
in it), so the model had nothing to copy.

**A TAB is invisible, so saying "tab-indented" is not enough.** The
word TAB in prose does not tell a model WHICH CHARACTER to type. It has
to be told what the character is, in a form it can copy. So the entry
is spelled out, character by character:

- a TAB character
- then `$(APP_DIR)`
- then `/src/ops/op_<name>.c`
- then a space
- then a backslash

Copy the line from the example above rather than retyping it. A TAB
that is merely DESCRIBED is not copyable.

**Every anchor is a CONCRETE line, never a template.** The first
version of this table said `#include "ops/op_<name>.h"`, and the model
used it VERBATIM as an anchor — which does not exist in the tree, so the
edit failed to apply. A `<name>` placeholder reads as a literal anchor
once it is quoted, which is the same failure mode as inventing one. The
table now quotes a real line (`ops/op_add.h`) and says to add yours
between its neighbours.

**Placement is stated, not implied.** The first two runs each failed one
placement: once the include went to the end of the block instead of
between its neighbours, once the `CSRCS` entry was written as a new
`CSRCS += \` header instead of an entry in the existing list. An anchor
says *where to aim*; it does not say *where the new line goes*. The
table now carries a "Where each edit goes" section that says both.

**The DO NOT names the wrong concept and the right one in the same line**,
the shape the rest of the pack's rules use, and it lists all three
because the model invented all three.

---

## What this correction does NOT claim

- It does not claim the model will stop inventing. It gives it real
  anchors to use instead of invented ones. If the model invents *other*
  things, that is a separate finding.
- It does not change the operator-entry correction. The two are
  independent: one fixed an omission, this one grounds the anchors.
- It does not change any S6 confidence check.

---

## How to approve it

```bash
cd ~/.openclaw/workspace/projects/syntaxis

node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-codemap-anchor-lines.md \
  --dry-run

node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-codemap-anchor-lines.md
```

---

## The verification that comes after

Re-run the S5 task with the corrected pack injected, and compare the
anchors the model chose against the real ones:

```bash
cd ~/.openclaw/workspace/projects/syntaxis
node scripts/aleph-s5-demo.js --reapply --seeds 42,7,101 --out /tmp/aleph-s5-verify
```

**The prediction to test:** the model's anchors become real — no
`op_osc.c`, no `eOpNumOps`, no `$(SRC_PATH)`, and the registry edit lands
in `op.c` rather than `net.c`.

**The honest caveat:** this is n=1 on one task. It shows the correction
removes *this* hallucination; it does not prove the model stops
inventing in general. That needs the larger corpus.

---

## Provenance

| | |
|---|---|
| Trigger | the S5 demo re-run after `676d9e0` |
| Model | `qwen2.5-coder:32b`, pack injected, seed 42 |
| Invented anchors | 6 of 6 |
| Real anchors the pack did not contain | 4 |
| Full diagnosis | `packs/aleph-bees/FINDING-operator-entry-omits-the-files-you-create.md` |
