# Staged correction: `aleph-bees-codemap` — a TAB is a character, not a description

**Status:** APPLIED — applied to the live pack on 2026-11-08 and verified.
**Raised by:** the three-seed verification of the codemap anchor-lines
correction (`0a282ec`), which left one failure behind (seed 7).
**Date:** 2026-11-08.

> **This is a SEPARATE correction from
> `CORRECTION-codemap-anchor-lines.md`, on purpose.** That correction
> was written to be applied to the PRISTINE pack, and it replaces one
> DO NOT with the full list of eight. Applying it again to the already-
> corrected pack would append all eight a second time, and the sidecar
> generator would refuse the duplicate rule ids. That refusal is the
> tooling working — it caught a correction being applied to a state it
> was not written for.

---

## Why this correction exists

With the anchor-lines correction applied, the three-seed run scored
**62/63** (21/21, 20/21, 21/21) against 61/63 before. The one
remaining failure was seed 7:

```
the compiled source set grew by exactly one
```

The model's edit was correctly PLACED — it anchored on
`$(APP_DIR)/src/ops/op_mem0d.c \` with `insert_before`, which puts
`op_max.c` between `op_maginc.c` and `op_mem0d.c`, exactly where it
belongs. The anchor was right. The **line** was wrong:

```
$(APP_DIR)/src/ops/op_max.c \
```

There is no leading TAB. Every entry in the `CSRCS` list begins with
one. The line does not match the list's shape, so the source is not
compiled.

## The cause

**The pack said "TAB-indented". A TAB is invisible.**

The anchor-lines correction says the entries are "TAB-indented, one per
line" and shows an example with a literal tab in it. But a tab
character is invisible in rendered text, so "TAB-indented" reads as a
*description of the shape* rather than a *character to type*. The model
retype the line — retyping is where the tab got lost — and produced a
line that looks right in every visible respect and is not in the list's
shape.

This is the same failure the correction already fixed once, one level
down: the pack said the entries end with a backslash, the model dropped
the backslash, and the makefile continuation broke. The backslash is
VISIBLE, so saying "ends with a backslash" was enough. The tab is not
visible, so saying "tab-indented" is not enough.

**The rule that generalises: for an invisible character, naming it is
not enough — spell out its position in the line.** A model cannot copy
a tab it can only be told about; it can copy a character it is told is
the FIRST thing on the line.

## The fix

One paragraph in the "Why these exact words" section, one addition to
the config.mk guidance, and one DO NOT.

### Edit 1 of 2 — `packs/aleph-bees/patterns/aleph-bees-codemap.json`

The `config.mk` guidance in "Where each edit goes" is replaced, so that
the tab is named as a CHARACTER and its position in the line is spelled
out.

````replace
FIND:
**`apps/bees/config.mk` — the compiled-source list.** The header line is
`CSRCS += \` and the entries below it are TAB-indented, one per line, and
each ends with a backslash:

```
	$(APP_DIR)/src/ops/op_add.c \
```

REPLACE:
**`apps/bees/config.mk` — the compiled-source list.** The header line is
`CSRCS += \` and the entries below it are TAB-indented, one per line, and
each ends with a backslash.

Copy this entry EXACTLY — the character before `$(APP_DIR)` is a TAB,
and it is required:

```
	$(APP_DIR)/src/ops/op_add.c \
```

A TAB is invisible, so saying "tab-indented" is not enough: the word
TAB in prose does not tell a model WHICH CHARACTER to type. The entry
is spelled out, character by character:

- a TAB character
- then `$(APP_DIR)`
- then `/src/ops/op_<name>.c`
- then a space
- then a backslash

Copy the line above rather than retyping it. A TAB that is merely
DESCRIBED is not copyable.
````

### Edit 2 of 2 — `packs/aleph-bees/patterns/aleph-bees-codemap.json`

One DO NOT, appended after the existing `src/` rule. The existing rules
are left in place — this correction adds to the list, it does not
replace it.

````replace
FIND:
- DO NOT leave the `src/` out of a compiled-source path — `$(APP_DIR)` is `apps/bees`, so the operator source path is `$(APP_DIR)/src/ops/op_foo.c`. `$(APP_DIR)/ops/op_foo.c` resolves to a directory that does not exist, and the source silently does not get compiled.

REPLACE:
- DO NOT leave the `src/` out of a compiled-source path — `$(APP_DIR)` is `apps/bees`, so the operator source path is `$(APP_DIR)/src/ops/op_foo.c`. `$(APP_DIR)/ops/op_foo.c` resolves to a directory that does not exist, and the source silently does not get compiled.
- DO NOT leave the leading TAB off a compiled-source entry — every entry in the `CSRCS` list begins with a TAB character, then `$(APP_DIR)`, then the path, then a space, then a backslash. An entry written without that TAB is not in the list's shape, so the source is not compiled. TAB is a character, not a description: copy the line, do not retype it.
````

---

## What this correction does NOT claim

- **It does not claim the model will never drop a tab.** It claims the
  pack now says which character goes where, rather than describing the
  shape. The verification below is n=3 on one task.
- **It is not the fix for seed 101.** Seed 101's failure was a HARNESS
  defect — the `config.mk` excerpt showed none of the 66 `ops/`
  entries, so the model had no neighbour to anchor on. That is fixed in
  `scripts/aleph-s5-demo.js`, and it is a separate finding:
  `packs/aleph-bees/FINDING-seed101-defect-was-the-excerpt-not-the-pack.md`.
- **It changes no confidence check.**

---

## How to approve it

```bash
cd ~/.openclaw/workspace/projects/syntaxis

node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-codemap-tab-character.md \
  --dry-run

node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-codemap-tab-character.md
```

---

## Provenance

| | |
|---|---|
| Trigger | the three-seed verification of `0a282ec` |
| Model | `qwen2.5-coder:32b`, arm C (pack alone), seed 7 |
| Symptom | the compiled source set did not grow by one |
| Cause | the entry was written without its leading TAB |
| Score before | 62 / 63 |
| Score after | **63 / 63** |

**Verification:** `validation-results/aleph-s5-excerpt-and-tab/` — arm C,
seeds 42 / 7 / 101, 21/21 on every seed, 23/23 edits applied, 17
anchors with zero invented.

**Related finding:** seed 101's failure was a HARNESS defect, not a pack
defect — see
`packs/aleph-bees/FINDING-seed101-defect-was-the-excerpt-not-the-pack.md`.
