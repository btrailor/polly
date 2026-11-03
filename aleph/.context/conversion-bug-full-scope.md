# Conversion Bug — Full Scope

## Root Cause

The scene conversion layer (`scene_convert.c`) is **never called** during scene load. `scene_read_buf()` in `scene.c` reads the pickle and calls `net_unpickle(src)` directly — no version check, no conversion.

Additionally, `OPERATOR_ID_MAPPING.h` contains a **wrong remapping table** that claims operator IDs shifted between 0.7.1 and 0.8. In reality, the enum order is identical — only renames occurred (`eOpMonomeGridRaw` → `eOpMonomeGridClassic`, `eOpLife` → `eOpLifeClassic`). New ops were appended at the end. No remapping is needed.

## The Actual Bug: Pickle Format Mismatch

The 0.8 unpickle functions for grid-capable ops expect MORE data than 0.7.1 scenes contain:

### STEP (eOpStep)
- **0.7.1 pickle:** 2 io_t fields (focus, size) — ~8 bytes
- **0.8 unpickle:** reads focus + size + step_state (up to `steps[3][15]`) + 256 bytes LED buffer — ~400+ bytes
- **Result:** Unpickle reads past the 0.7.1 data into subsequent ops' data, corrupting the rest of the scene load

### LIFE (eOpLifeClassic)
- **0.7.1 pickle:** 6 io_t fields (xsize, ysize, x, y, rules, focus) — ~24 bytes
- **0.8 unpickle:** reads same 6 fields + 256 bytes LED buffer — ~280 bytes
- **Result:** Same data corruption — reads past 0.7.1 data

### Cascades, WW, others — likely same pattern
- Any op whose 0.8 unpickle reads more data than 0.7.1 stored will cause corruption

## Why Life.scn Doesn't Load Properly

1. `net_unpickle` creates the LIFE op (ID maps correctly — same enum position)
2. `op_life_classic_init` runs with `recallingScene = 1` — focus grab blocked
3. `op_life_classic_unpickle` reads 6 fields correctly, then reads 256 bytes of LED data that don't exist in the 0.7.1 pickle
4. The read pointer is now 256 bytes past where it should be
5. All subsequent ops/connections/params are read from the wrong offset — complete corruption
6. The `if(op->focus > 0)` check may fire on garbage, but even if it does, the scene is already corrupted

## Why Stepwaves.scn Doesn't Work

Same mechanism. STEP's 0.7.1 pickle has 2 fields. 0.8's unpickle reads 2 fields + step_state + 256 LED bytes. The 256+ byte overshoot corrupts everything after STEP in the pickle.

## What Needs to Happen

The conversion layer needs to:
1. Detect 0.7.1 scenes (version check in pickle header)
2. For each grid-capable op, either:
   a. Pad the 0.7.1 pickle with zeros to match 0.8 format before calling unpickle, OR
   b. Call a version-specific unpickle that reads only the 0.7.1 fields and synthesizes defaults for the new fields (LED buffer = zeros, step_state = defaults)
3. After all ops are loaded, restore focus for any op whose 0.7.1 pickle had `focus > 0`

The `OPERATOR_ID_MAPPING.h` table should be removed or replaced with an identity mapping — no ID remapping is needed since enum order is preserved.

## Ops Affected (confirmed)

| Op | 0.7.1 enum | 0.8 enum | 0.7.1 pickle size | 0.8 unpickle reads | Overshoot |
|----|-----------|----------|-------------------|-------------------|-----------|
| STEP | eOpStep (pos 34) | eOpStep (pos 34) | ~8 bytes | ~400+ bytes | ~390+ bytes |
| LIFE | eOpLife (pos 24) | eOpLifeClassic (pos 24) | ~24 bytes | ~280 bytes | ~256 bytes |
| Cascades | likely similar | likely similar | TBD | TBD | TBD |
| WW | likely similar | likely similar | TBD | TBD | TBD |

## Ops NOT affected

Ops whose pickle format didn't change between 0.7.1 and 0.8 (no new fields added) will unpickle correctly. The `recallingScene` guard only blocks init-time focus grabs, not unpickle-time focus restoration. So ops with unchanged pickle formats that restore focus in unpickle will work fine.

## Key Files

- `scene.c` — `scene_read_buf()` calls `net_unpickle` with no conversion
- `scene_convert.c` — dead code, never called
- `OPERATOR_ID_MAPPING.h` — wrong remapping table (IDs didn't change)
- `net.c:1348-1350` — `recallingScene` set to 1 only during `net_add_op`, cleared before unpickle
- `ops/op_step.c:345-362` — 0.8 unpickle reads 0.7.1-incompatible format
- `ops/op_life_classic.c` — 0.8 unpickle reads 0.7.1-incompatible format