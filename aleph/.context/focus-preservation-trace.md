# Focus Preservation Trace — 0.7.1 STEP op on 0.8.x

> Asked: does the 0.8 scene-conversion layer preserve the STEP op's `focus` field when loading 0.7.1 scenes?

**Short answer: no — the focus *value* is preserved in the pickle bytes, but the 0.8 unpickle function for STEP is never called for pre-0.8 scenes, so the value is read by the converter and then discarded. 0.8's `op_step_unpickle` is bypassed entirely because STEP is in the pickle-mismatch list.**

---

## 1. The current state of develop

Repository: `/Users/brettgershon/aleph`  
Branch: `develop`  
Commit: `07d8be55d1b20aa8428837eaba6012fcf369c9d9`

Files used for this trace:
- `apps/bees/src/scene.c`
- `apps/bees/src/net.c`
- `apps/bees/src/scene_convert.c`
- `apps/bees/src/ops/op_step.c`
- `apps/bees/src/ops/op_life_classic.c`
- `apps/bees/src/ops/op_cascades.c`
- `apps/bees/src/ops/op_ww.c`
- `apps/bees/src/ops/op_kria.c`
- `apps/bees/src/ops/op_monome_grid_raw.c`

---

## 2. STEP pickle format changed between 0.7.1 and 0.8.x

From `scene_convert.c:181..192`, STEP is listed as a pickle-mismatch operator:

```c
//   34 (Step):            0.7.1=4,    0.8.x=264   (gained state + 256-byte LED buffer)
```

0.7.1 `op_step.c` (tag `bees-0.7.1`, see `step-op-focus-071.md`) only pickles:
- `focus` (2 bytes via `pickle_io`)
- `size`  (2 bytes via `pickle_io`)

That's **4 bytes** total in 0.7.1.

0.8 `op_step.c:324..352` pickles:
- `focus` (`pickle_io`, 2 bytes)
- `size`  (`pickle_io`, 2 bytes)
- all internal `s_start` … `steps[3][15]` state (a `u32` loop)
- 256 bytes of `opLedBuffer`

That's **264 bytes** total in 0.8.x.

So a 0.7.1 STEP pickle is **not** byte-compatible with 0.8's `op_step_unpickle`.

---

## 3. What `scene_convert_v07_to_v08` does with the operator region

`scene_convert.c:270..330` walks the operator list of a pre-0.8 scene:

```c
for (i = 0; i < count; i++) {
    src = unpickle_32(src, &val);
    op_id_t op_id = (op_id_t)val;
    ...
    src += op_state_size_071[op_id];   // advances past operator state
}
```

For STEP (`op_id == 34`), `op_state_size_071[34] == 4` (`scene_convert.c:85`).

The converter reads the operator ID, then **advances 4 bytes past the STEP state**. It does **not** interpret the state bytes, so the `focus` value inside those 4 bytes is skipped and never written back into the converted pickle.

The converter only rewrites the **output-node array** (`scene_convert.c:345..445`). It leaves the operator-state region untouched except for skipping over it.

---

## 4. What `net_unpickle` does with a pre-0.8 STEP

`net.c:1676` sets `recallingScene = 1` before the operator loop. It stays 1 until `net.c:1734` (`recallingScene = 0`).

Inside the loop (`net.c:1706..1722`):

```c
if(needsConnectionRemapping && scene_convert_op_pickle_mismatch((u8)id)) {
    u8 skip = scene_convert_op_state_size_071((u8)id);
    src += skip;
} else if(op->unpickle != NULL)  {
    src = (*(op->unpickle))(op, src);
}
```

Because STEP is in the pickle-mismatch list (`scene_convert.c:196`), the first branch is taken. The 4 0.7.1 STEP state bytes are skipped. **0.8's `op_step_unpickle` is never called.**

Consequences:
- `mgrid->focus` keeps the value set by `op_step_init`, which is `0` (`op_step.c:103`).
- The `focus=1` from the 0.7.1 pickle is **not restored**.
- Because `op_step_init` guards its focus call with `if(!recallingScene)` (`op_step.c:105`), and `recallingScene == 1` during `net_add_op`, no focus is grabbed at init either.

---

## 5. Is `recallingScene` set during 0.7.1 conversion?

Yes.

- `scene.c:217..220` sets `needsConnectionRemapping = 1` when `beesVersion.maj == 0 && min < 8`.
- `scene.c:326` calls `scene_convert_v07_to_v08()` because of that flag.
- `scene.c:403..406` sets `recallingScene = 1` around `net_send_params()` only, **not** around `net_unpickle()`.
- But `net_unpickle` itself sets `recallingScene = 1` at `net.c:1676` and clears it at `net.c:1734`.

So during the actual operator load in `net_unpickle`, `recallingScene == 1` for all scenes, including converted 0.7.1 scenes.

---

## 6. Does `op_step_unpickle` still restore focus on 0.8? Is it guarded?

0.8 `op_step_unpickle` (`op_step.c:338..358`):

```c
const u8* op_step_unpickle(op_step_t* mgrid, const u8* src) {
  src = unpickle_io(src, (u32*)&(mgrid->focus));
  src = unpickle_io(src, (u32*)&(mgrid->size));
  ...
  if( mgrid->focus > 0) {
    net_monome_set_focus( &(mgrid->monome), 1);
  }
  return src;
}
```

It **does** restore focus if `focus > 0`, and it is **not** guarded by `if(!recallingScene)` inside the unpickle function. However, as shown in §4, this function is **never invoked** for pre-0.8 STEP operators.

`op_step_init` (`op_step.c:105`) *is* guarded:

```c
op->focus = 0; //OP_ONE;
if(!recallingScene) {
    net_monome_set_focus(&(op->monome), 1);
}
```

That guard prevents STEP from stealing focus while a scene is being recalled.

---

## 7. Does any post-load mechanism restore STEP focus?

The post-load focus restoration added in commit `07d8be55` (`scene.c:360..388`) only scans for `eOpLifeClassic` or `eOpCascades`:

```c
if(wasPre08Scene && monomeOpFocus == NULL) {
    ...
    if(op->type == eOpLifeClassic || op->type == eOpCascades) {
        ...
        net_monome_set_focus(..., 1);
        break;
    }
}
```

It does **not** restore focus to STEP, WW, Kria, or GRID.

Therefore, if a 0.7.1 scene relied on a STEP op's stored `focus=1` to control the grid, that focus is **lost** after conversion.

---

## 8. Do the other grid-capable ops guard focus in init/unpickle?

### Init guards (`if(!recallingScene)`)

| Op | File | Line | Guards init focus call? |
|---|---|---|---|
| STEP | `op_step.c` | 105 | yes |
| LifeClassic | `op_life_classic.c` | 106 | yes |
| Cascades | `op_cascades.c` | 157 | yes |
| WW | `op_ww.c` | 213 | yes |
| Kria | `op_kria.c` | 265 | yes |
| MonomeGridRaw / GRID | `op_monome_grid_raw.c` | 88 | yes |

### Unpickle focus restoration guards

| Op | File | Lines | Restores focus in unpickle? | Guarded by `recallingScene`? |
|---|---|---|---|---|
| STEP | `op_step.c` | 356–358 | yes, if `focus > 0` | **no guard** |
| LifeClassic | `op_life_classic.c` | 331–334 | yes, if `focus > 0` | no guard |
| Cascades | `op_cascades.c` | 455–457 | yes, if `focus > 0` | no guard |
| WW | `op_ww.c` | 1649–1651 | yes, if `focus > 0` | no guard |
| Kria | `op_kria.c` | 1293–1295 | yes, if `focus > 0` | no guard |
| MonomeGridRaw / GRID | `op_monome_grid_raw.c` | 210–213 | **commented out** | N/A |

The unpickle functions all restore focus **unconditionally** (if the stored focus value is non-zero), but for pre-0.8 scenes they are bypassed when the operator is in the mismatch list. For STEP, LifeClassic, Cascades, WW, and GridClassic/MonomeGridRaw, the mismatch list means their 0.8 unpickle is **not** called.

**Kria is not in the mismatch list** (`scene_convert.c:196`). A 0.7.1 scene cannot contain Kria (it is a 0.8.x-only op), so this is academic.

**WW is in the mismatch list** (`scene_convert.c:190`), so its unpickle is also skipped for pre-0.8 scenes.

---

## 9. Key answers to the mission questions

### Q1: Does 0.8 preserve the STEP op's `focus` field when loading 0.7.1 scenes?

**No.** The 4 bytes of 0.7.1 STEP state (which include `focus` and `size`) are read by the converter and then skipped. They are not interpreted, not copied, and not restored. 0.8's `op_step_unpickle` is bypassed because STEP has a pickle-size mismatch.

### Q2: Is `recallingScene` set to 1 during 0.7.1 scene conversion?

**Yes.** `recallingScene = 1` is set by `net_unpickle` at `net.c:1676` for the entire operator loop, regardless of whether the scene was converted.

### Q3: Does `op_step_unpickle` skip `net_monome_set_focus` because of a guard?

**It would not skip it** — `op_step_unpickle` has **no** `if(!recallingScene)` guard around its focus restoration. But for a converted 0.7.1 scene, `op_step_unpickle` is **not called at all**, so the question is moot.

### Q4: Does any other mechanism restore focus after scene load?

**Only for LifeClassic and Cascades.** `scene.c:360..388` scans for those two ops and restores focus if `monomeOpFocus == NULL`. STEP is not in that scan. If the scene contains no Life/Cascades and relied on STEP focus, the grid will have no focus after load.

### Q5: Is the focus field itself preserved in the pickle, just not applied?

The original `focus` byte in the 0.7.1 scene file still exists on disk, but after `scene_convert_v07_to_v08` it is **not** carried forward into any structure or into the converted operator state. In RAM after load, `op->focus == 0`. So it is preserved in the source file but lost in the loaded runtime state.

### Q6: Did 0.8 `op_step_unpickle` change the pickle format?

**Yes.** 0.7.1 STEP state is 4 bytes; 0.8.x STEP state is 264 bytes. A 0.7.1 STEP pickle cannot be read correctly by 0.8's `op_step_unpickle` — it would consume 4 bytes, then try to read 260 more bytes from the next operator's data. That is why the mismatch-skip path exists.

---

## 10. Citation summary

| Claim | File | Line(s) |
|---|---|---|
| STEP mismatch: 0.7.1=4 bytes, 0.8=264 bytes | `scene_convert.c` | 187, 85 |
| STEP in mismatch list | `scene_convert.c` | 196 |
| Converter skips STEP state with `src += 4` | `scene_convert.c` | 297 |
| `net_unpickle` sets `recallingScene = 1` | `net.c` | 1676 |
| `net_unpickle` clears `recallingScene = 0` | `net.c` | 1734 |
| Mismatch skip bypasses `op_step_unpickle` | `net.c` | 1706–1714 |
| `op_step_init` guards focus with `!recallingScene` | `op_step.c` | 103–107 |
| `op_step_unpickle` restores focus, no `recallingScene` guard | `op_step.c` | 338–358 |
| Post-load focus restoration only for Life/Cascades | `scene.c` | 360–388 |
| All grid ops guard init focus calls | see §8 table | — |

---

## 11. Bottom line

The bug described in the task is **confirmed**:

> A 0.7.1 STEP op with `focus=1` in its pickle will load on 0.8.x with `focus=0` and no grid focus, because the scene converter skips the 0.7.1 STEP state bytes and `op_step_unpickle` is never invoked to restore focus.

If 0.7.1 scenes rely on STEP's stored `focus=1` for grid control, those scenes will lose grid focus on 0.8.x unless an additional restoration path is added (e.g., extend the post-load scan in `scene.c` to include STEP, or convert/preserve the `focus` byte in `scene_convert_v07_to_v08`).
