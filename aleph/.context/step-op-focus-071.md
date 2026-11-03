# STEP op focus behavior on bees-0.7.1

Findings from source tag `bees-0.7.1` and `stepwaves.scn` release file.

## 1. `op_step.c` focus at init

`op_step_init()` in `apps/bees/src/ops/op_step.c` (tag `bees-0.7.1`):

```c
  op->focus = 0; //OP_ONE;
  //net_monome_set_focus(&(op->monome), 1);
```

**Fact:** the init focus call is commented out; `focus` starts at `0`, not `OP_ONE`.

Also at this point the op draws into `monomeLedBuffer` directly (lines 109-116) but does not call `monome_set_quadrant_flag` for the whole buffer.

## 2. `op_step.c` other focus calls

- **Line 123** (`op_step_deinit`): releases focus on deinit, `net_monome_set_focus(..., 0)`.
- **Line 137** (`op_step_in_focus`): the `focus` input handler. It sets `op->focus = OP_ONE` if `v > 0`, else `0`, then calls `net_monome_set_focus(&(op->monome), op->focus > 0)`. This is the only runtime way for STEP to gain focus besides unpickle.
- **Line 345** (`op_step_unpickle`): after restoring `focus` and `size` from the scene pickle, it calls `net_monome_set_focus(&(mgrid->monome), mgrid->focus > 0)`. The comment above it (lines 337-344) says this was considered risky but kept because the monome device focus pointer should be null during unpickling.

**Fact:** the only way STEP grabs focus on 0.7.1 is via scene unpickle restoring a nonzero `focus` field.

## 3. `net.c` / `net_unpickle`

`net_unpickle()` in `apps/bees/src/net.c` (tag `bees-0.7.1`, lines 1157-1259):

- Calls `net_deinit()` first, then reads operator count, loops adding ops via `net_add_op(id)`.
- For each op, if `op->unpickle != NULL`, calls `op->unpickle(op, src)`.
- Then reads all input/output nodes, reconnects outputs.
- Reads params.

**Fact:** `net_unpickle` does **not** perform any explicit focus management after loading ops. Focus is determined entirely by each op's `_unpickle` (e.g., STEP's) and the resulting `monomeOpFocus` pointer.

## 4. `handler.c` grid key dispatch

`handle_MonomeGridKey()` in `apps/bees/src/handler.c` (tag `bees-0.7.1`, lines 120-132):

```c
static void handle_MonomeGridKey(s32 data) {
  // ... prints monomeOpFocus, monomeOpFocus->op, monome_grid_key_handler ...
  (*monome_grid_key_handler)(monomeOpFocus, data);
}
```

**Fact:** dispatch goes only through `monomeOpFocus`. If `monomeOpFocus` is NULL and/or `monome_grid_key_handler` is `dummyHandler`, the grid key is ignored. There is no fallback.

## 5. `net_monome.c` `net_monome_set_focus`

`net_monome_set_focus()` in `apps/bees/src/net_monome.c` (tag `bees-0.7.1`):

- If `focus > 0`:
  - If `monomeOpFocus != NULL && monomeOpFocus != op_monome`, clears `monomeOpFocus->focus = 0` (steal focus).
  - Sets `monome_grid_key_handler = op_monome->handler` (grid) or `monome_ring_enc_handler = op_monome->handler` (arc), else falls back to setting both.
  - Sets `monomeOpFocus = op_monome` and `op_monome->focus = 1`.
- If `focus == 0`:
  - Resets handler to `dummyHandler` for the matching device type.
  - Sets `monomeOpFocus = NULL` and `op_monome->focus = 0`.

**Fact:** `net_monome_set_focus(..., 1)` always grabs focus (and steals from previous holder). Conditional logic only protects the previous holder from being cleared when it is the *same* op.

## 6. Does `stepwaves.scn` contain a GRID op?

0.7.1 `op_id_t` enum (`apps/bees/src/op.h`, tag `bees-0.7.1`):

```c
  eOpMonomeGridRaw = 47
  ...
  eOpStep = 76
```

Scan of `utils/release/scenes-0.7.1/stepwaves.scn` 4-byte little-endian words found:
- `eOpAdd = 44` at offset `0x118`.
- `eOpSwitch = 42`, `eOpGate = 45`, `eOpMidiNote = 48`, `eOpEnc = 43` at offsets around `0x5b0-0x5d4`.
- Multiple `eOpMidiNote = 48` occurrences in the later pickle region.
- **No value `47` (`eOpMonomeGridRaw`) appears in the file.**

**Fact:** `stepwaves.scn` (release 0.7.1) does **not** contain a GRID op (`eOpMonomeGridRaw`).

## 7. Scene dump files in workspace

Search of `~/.openclaw/workspace/projects/aleph/` for `*dump*` or `*scene*` (case-insensitive) found only investigation notes, not an actual binary or hex scene dump. Files found:

- `.context/CDC_TEST_SCENE_GUIDE.md`
- `.context/SCENE_CONVERT_IMPLEMENTATION_LOG.md`
- `.context/SCENE_CONVERT_INVESTIGATION_2026-07-29.md`
- `.context/reference-docs/04-grid-scene-bug-analysis.md`
- `.context/SCENE_CONVERSION_ANALYSIS.md`
- `.context/scene_dump_analysis.md`
- `.context/SCENE_CONVERT_ROLLBACK_NOTES.md`
- `.context/scene-load-debug.md`

**Fact:** no raw scene dump file is present in the workspace project directory.

## Conclusion

On bees-0.7.1, STEP does **not** auto-focus at `op_step_init`. It only gains monome focus through `op_step_unpickle` if the pickled scene stored a nonzero `focus` field. `stepwaves.scn` (0.7.1 release) does not contain a GRID op; any immediate grid control/lights from loading that scene must be from the STEP op's stored `focus=1` in its pickled state, not from a separate GRID op or an init-time focus call.
