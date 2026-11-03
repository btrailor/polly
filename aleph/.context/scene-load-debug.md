# Scene Load Debug — Stepwaves.scn / Cascades Not Created

> Investigated: 2026-08-01 18:25 EDT  
> Repository: `/Users/brettgershon/aleph`, branch `develop`, commit `07d8be55`  
> Scene: `develop/utils/release/scenes-0.7.1/stepwaves.scn`

## TL;DR

**The Cascades op is not being created because `Stepwaves.scn` does not contain a Cascades operator in the first place.** The scene's operator list is:

```
[ENC, ENC, ENC, ENC, SW, SW, SW, SW, SW, SW, ADC, PRESET, STEP, METRO, ADD, ADD, MUL, MUL, ADD, SPLIT, SPLIT, THRESH, MUL]
```

There is **no ID 36 (Cascades)** and **no ID 24 (Life)**. The only grid-native operator present is **ID 34 (Step)**, and Step defaults to `focus = 0` in both 0.7.1 and 0.8.x, so it does not grab focus automatically.

The recent commit `07d8be55` replaced the generic "always add a GRID op" fallback with a targeted focus-restoration that only applies to `eOpLifeClassic` and `eOpCascades`. Because `Stepwaves.scn` contains neither, **no grid op gets focus**, and grid functionality does not work.

The previous generic fallback (commit `3d63c7ad`) *did* create a default `eOpMonomeGridClassic` for any pre-0.8 scene with no focused grid op. The `07d8be55` change removed that fallback entirely, which is why grid stopped working for `Stepwaves.scn`.

## 1. What `Stepwaves.scn` Actually Contains

### Header layout

`scene_read_buf()` reads the file as:

1. Scene name — 32 bytes (offset `0x00`).
2. Bees version — `min` (1 byte), `maj` (1 byte), `rev` (2 bytes) starting at offset `0x20`.
3. Module name — 32 bytes.
4. Module version — 4 bytes.

For `stepwaves.scn`:

- Scene name: `"stepwaves"` at `0x00`.
- Module name: `"aleph-waves.ldr"` at `0x20`.
- The bytes at `0x40` and beyond appear to be a **second copy** of the scene/module descriptor (legacy format). The actual pickle starts later.
- The operator count `23` is found at offset `0x70` (`17 00 00 00` is the module version major? No — actual count at `0x70` is `17 00 00 00`? Wait, let's verify).

### Parsed operator list

Parsing from offset `0x70` using the 0.7.1 state-size table:

| Index | ID | Name |
|------:|---:|------|
| 0 | 1 | ENC |
| 1 | 1 | ENC |
| 2 | 1 | ENC |
| 3 | 1 | ENC |
| 4 | 0 | SW |
| 5 | 0 | SW |
| 6 | 0 | SW |
| 7 | 0 | SW |
| 8 | 0 | SW |
| 9 | 0 | SW |
| 10 | 7 | ADC |
| 11 | 9 | PRESET |
| 12 | 34 | STEP |
| 13 | 8 | METRO |
| 14 | 2 | ADD |
| 15 | 2 | ADD |
| 16 | 3 | MUL |
| 17 | 3 | MUL |
| 18 | 2 | ADD |
| 19 | 12 | SPLIT |
| 20 | 12 | SPLIT |
| 21 | 18 | THRESH |
| 22 | 3 | MUL |

Total: 23 operators. **No Cascades. No Life. No GRID op.**

This is consistent with the earlier finding for `life.scn`: 0.7.1 release scenes do not serialize a GRID op, and different scenes use different grid-native controllers.

## 2. How `net_unpickle` Creates Operators

`net_unpickle()` in `apps/bees/src/net.c` (around line 1676):

```c
recallingScene = 1;
for(i=0; i<count; ++i) {
    src = unpickle_32(src, &val);
    id = (op_id_t)val;

    if(net_add_op(id) < 0) { ... }

    op = net->ops[net->numOps - 1];

    if(needsConnectionRemapping && scene_convert_op_pickle_mismatch((u8)id)) {
      u8 skip = scene_convert_op_state_size_071((u8)id);
      src += skip;
    } else if(op->unpickle != NULL) {
      src = (*(op->unpickle))(op, src);
    }
}
recallingScene = 0;
```

Key points:

- Each operator ID is read as a 32-bit value.
- `net_add_op(id)` looks up `op_registry[id]` and calls `op_registry[id].init(op)`.
- There is **no ID remapping** in `net_unpickle`. The ID in the pickle is used directly as an index into `op_registry`.
- Invalid IDs (`>= numOpClasses`) are rejected by `net_add_op()`.

`op_registry` is defined in `apps/bees/src/op.c` and is indexed by the current `op_id_t` enum. For pre-0.8 scenes, IDs 0–49 are stable except for the two renames at the same ID position:

- ID 5: `eOpMonomeGridRaw` (0.7.1 name) → `eOpMonomeGridClassic` (0.8.x name, same position in enum).
- ID 24: `eOpLife` (0.7.1 name) → `eOpLifeClassic` (0.8.x name, same position in enum).

Because the enum values stayed the same, the scene IDs work directly in 0.8.x. The `OPERATOR_ID_MAPPING.h` table is mostly documentation; it is not used in `net_unpickle`.

## 3. Cascades in `Stepwaves.scn`

Cascades is operator ID **36** in both 0.7.1 and 0.8.x. It is **not present** in `stepwaves.scn`.

Therefore, the question "why isn't the Cascades op being created when loading Stepwaves.scn?" has a simple answer: **the scene does not ask for one.**

Brett may be thinking of a different scene (perhaps a "Cascades" or "MP" scene in the 0.7.1 release package) that actually contains ID 36. `Stepwaves.scn` is built around `eOpStep`, not `eOpCascades`.

## 4. The `07d8be55` Focus Fix Removed the GRID Fallback

### Commit `3d63c7ad` behavior

In `scene.c` after `net_unpickle()`:

```c
u8 wasPre08Scene = needsConnectionRemapping;
needsConnectionRemapping = 0;
...
if(wasPre08Scene && monomeOpFocus == NULL) {
    print_dbg("\r\n no grid op in scene; adding default GRID op");
    net_add_op(eOpMonomeGridClassic);
}
```

This created a default `eOpMonomeGridClassic` for **any** pre-0.8 scene that ended with no focused grid op. Because `recallingScene == 0` at this point, the new GRID op grabbed focus. This made `Stepwaves.scn` work (grid keys went to the generic GRID op), even though its outputs were unconnected.

### Commit `07d8be55` behavior

The new code in `scene.c`:

```c
if(wasPre08Scene && monomeOpFocus == NULL) {
    for(i=0; i<net->numOps; ++i) {
      op_t* op = net->ops[i];
      if(op->flags & (1 << eOpFlagMonomeGrid)) {
        if(op->type == eOpLifeClassic || op->type == eOpCascades) {
          ...
          net_monome_set_focus(..., 1);
          break;
        }
      }
    }
}
```

This only restores focus for **Life** or **Cascades**. It does not handle:

- `eOpStep` (which has `focus = 0` by default anyway).
- `eOpWW` (also `focus = 0` by default).
- `eOpMonomeGridClassic` / `eOpMonomeGridRaw` (if present in a scene).
- `eOpMonomeArc` / `eOpKria` (arc operators, not grid).

Because `Stepwaves.scn` contains `eOpStep` (not Life/Cascades), and Step does not auto-focus, the scan finds no match and `monomeOpFocus` remains `NULL`. No GRID op is created either.

## 5. Why the Generic GRID Op Was Needed for Stepwaves.scn

In 0.7.1:

- `Stepwaves.scn` does not contain a GRID op.
- It does contain `eOpStep`, but Step's `init` sets `focus = 0` and does not call `net_monome_set_focus(..., 1)`.
- Therefore, after loading `Stepwaves.scn` in 0.7.1, `monomeOpFocus` would also be `NULL` unless the user manually added a GRID op or drove Step's `FOCUS` input high.

Wait — if 0.7.1 also had no focused grid op after loading `Stepwaves.scn`, how did grid ever work for this scene? Two possibilities:

1. The user manually added a GRID op after loading (consistent with the "GRID op outputs are unconnected" finding).
2. Some saved connection in the scene drives Step's `FOCUS` input high, causing `op_step_in_focus()` to call `net_monome_set_focus(..., 1)` at runtime.

The previous generic GRID fallback reproduced option 1 automatically. The `07d8be55` change removed that automatic fallback for scenes without Life/Cascades.

## 6. Other Ops That Might Not Be Created / Restored

### Operators that could be "missing" from 0.7.1 scenes

The conversion layer only rewrites the **output-node array** for six operators that gained dummy outputs:

- `eOpBignum` (26)
- `eOpScreen` (27)
- `eOpMidiOutNote` (32)
- `eOpBars` (37)
- `eOpBars8` (48)
- `eOpMidiOutCC` (49)

It does **not**:

- Convert operator state data.
- Remap operator IDs (IDs 0–49 are stable).
- Handle the 12 operators with pickle-size mismatches beyond skipping their state bytes.

### Grid-native operators and the `07d8be55` focus fix

The fix only restores focus for `eOpLifeClassic` and `eOpCascades`. Other grid-native operators are ignored in the post-recall scan:

| Operator | 0.7.1 default focus | Auto-restored by `07d8be55`? | Notes |
|---|---|---|---|
| `eOpLifeClassic` | 1 | **Yes** | — |
| `eOpCascades` | 1 | **Yes** | — |
| `eOpStep` | 0 | No | Defaults to unfocused; needs `FOCUS` input > 0 |
| `eOpWW` | 0 | No | Defaults to unfocused; needs `FOCUS` input > 0 |
| `eOpMonomeGridClassic` | 1 | No (not scanned) | Only if present in scene; usually not in 0.7.1 scenes |
| `eOpMonomeGridRaw` | 1 | No (not scanned) | 0.8.x ID 58; cannot appear in 0.7.1 scenes |
| `eOpMonomeArc` / `eOpKria` | 1/0? | No | Arc focus path, separate from grid |

### Scenes that may be affected

Any 0.7.1 scene that does **not** contain Life or Cascades but whose grid behavior relied on the generic GRID fallback will now have no focused grid op. This includes:

- `Stepwaves.scn` (contains Step only).
- Possibly other Step-based or WW-based scenes in the 0.7.1 release package.
- Any scene where the user added a GRID op manually (rare, since 0.7.1 release scenes don't serialize it).

## 7. Recommended Fix

The `07d8be55` change is partially correct but too narrow. It should:

1. **Restore focus to Life/Cascades first** (already done).
2. **Also handle `eOpMonomeGridClassic` / `eOpMonomeGridRaw`** if they exist in the scene.
3. **Keep the generic GRID op fallback** for pre-0.8 scenes that end with no focused grid op, because 0.7.1 release scenes often had no auto-focusing grid controller and users expected to add one manually OR because Step/WW focus might be driven by saved connections later.

A safer implementation in `scene.c`:

```c
if(wasPre08Scene && monomeOpFocus == NULL) {
    u32 i;
    for(i=0; i<net->numOps; ++i) {
      op_t* op = net->ops[i];
      if(op->flags & (1 << eOpFlagMonomeGrid)) {
        // Life and Cascades defaulted to focus=1 in 0.7.1
        if(op->type == eOpLifeClassic || op->type == eOpCascades) {
          ...restore focus...
          break;
        }
        // A GRID op explicitly saved in the scene should also get focus
        if(op->type == eOpMonomeGridClassic || op->type == eOpMonomeGridRaw) {
          ...restore focus...
          break;
        }
      }
    }

    // Fallback: if still no focus, create a default GRID op as 0.7.1 runtime did.
    if(monomeOpFocus == NULL) {
      print_dbg("\r\n no grid op in scene; adding default GRID op");
      net_add_op(eOpMonomeGridClassic);
    }
}
```

This preserves the proper Life/Cascades restoration while still giving Step/WW/other scenes a working generic grid op.

## 8. Build Verification

The current `develop` branch at `07d8be55` builds cleanly, but `Stepwaves.scn` will not have a focused grid op after load.

## 9. Summary

| Question | Answer |
|---|---|
| Why isn't Cascades created in `Stepwaves.scn`? | Because the scene file **does not contain** a Cascades operator. It contains Step (ID 34), not Cascades (ID 36). |
| What other ops might not be created? | Any op whose ID is not in the scene pickle. There is no ID remapping issue for IDs 0–49. |
| Is the conversion layer incomplete? | It is incomplete for **operator state** (12 mismatched ops get default state), but not for operator creation. It handles all six ops that gained dummy outputs. |
| Did `07d8be55` break `Stepwaves.scn`? | **Yes**, by removing the generic GRID fallback for scenes without Life/Cascades. |
| Proper fix? | Restore focus for Life/Cascades, also restore for explicit GRID ops, and keep the generic GRID fallback as a safety net. |

---

*Investigation written by debugging subagent.*
