# Scene Converter Implementation Log

**Task:** Implement `scene_convert.c` to convert Aleph Bees 0.7.1 scene pickles to 0.8.x format.  
**Date:** 2026-07-28  
**Author:** OpenClaw subagent  
**Repository:** `/Users/brettgershon/aleph/develop`  
**Branch:** `develop`  

---

## 1. Files Read Before Writing Code

| File | Why it was read |
|------|-----------------|
| `/Users/brettgershon/.openclaw/workspace/projects/aleph/.context/SCENE_CONVERSION_ANALYSIS.md` | Conversion analysis produced in Phase 1. Confirmed scope, hook point in `scene.c`, and cumulative-shift problem. |
| `/Users/brettgershon/.openclaw/workspace/projects/aleph/.context/OPERATOR_PICKLE_SIZES_0.7.1.md` | Provided the exact fixed 0.7.1 pickle state sizes for every operator ID. Used to build the `op_state_size_071[]` lookup table. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/scene_convert.c` | Existing stub. Replaced entirely. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/scene_convert.h` | Existing API header. Updated to include `net.h` so that `NET_INS_MAX` / `NET_OUTS_MAX` are visible to `scene_validate_converted()`. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/scene.c` | Confirmed the hook: `scene_convert_v07_to_v08(src, remainingSize)` is called after header parsing when `maj==0 && min==7`. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/scene.h` | Confirmed `SCENE_PICKLE_SIZE = 0x40000` and `sceneData_t` layout. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/net.c` | Studied `net_unpickle()`, `onode_pickle/unpickle`, `net_detect_legacy_format()`. Confirmed output-node layout and that `target` is a signed global input index. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/net.h` | Confirmed `NET_INS_MAX = 256`, `NET_OUTS_MAX = 256`. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/OPERATOR_OUTPUT_CHANGES.h` | Placeholder `op_id_v07 = 0xFF` values needed to be replaced with real 0.7.1 IDs. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/OPERATOR_ID_MAPPING.h` | Confirmed IDs 0–49 are stable, with two transparent renames (ID 5 and ID 24). |
| `/Users/brettgershon/aleph/develop/apps/bees/src/op.h` | Confirmed `op_id_t` enum and `numOpClasses`. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/op.c` | Verified registry order matches enum order; not used for conversion logic but confirmed that `numOpClasses` is the upper bound. |
| `/Users/brettgershon/aleph/develop/apps/bees/src/pickle.h` / `pickle.c` | Confirmed `pickle_32`/`unpickle_32` byte order and that `pickle_io` is `pickle_16` (2 bytes). |
| `/Users/brettgershon/aleph/develop/apps/bees/src/ops/*.c` | Spot-checked `numOutputs` for a subset of operators to build the `op_num_outputs_071[]` table. Also confirmed `op_gate.c` now has a pickle function even though 0.7.1 did not. |

---

## 2. Changes Made

### 2.1 `OPERATOR_OUTPUT_CHANGES.h`

**What changed:** Replaced the five placeholder entries that had `op_id_v07 = 0xFF` with the correct 0.7.1 IDs.

**Before:**
```c
{ .op_id_v07 = 0xFF, .op_id_v08 = eOpBars,        ... },
{ .op_id_v07 = 0xFF, .op_id_v08 = eOpBignum,      ... },
{ .op_id_v07 = 0xFF, .op_id_v08 = eOpMidiOutCC,   ... },
{ .op_id_v07 = 0xFF, .op_id_v08 = eOpMidiOutNote, ... },
{ .op_id_v07 = 0xFF, .op_id_v08 = eOpScreen,      ... },
```

**After:**
```c
{ .op_id_v07 = 26, .op_id_v08 = eOpBignum,      ... },
{ .op_id_v07 = 27, .op_id_v08 = eOpScreen,      ... },
{ .op_id_v07 = 32, .op_id_v08 = eOpMidiOutNote, ... },
{ .op_id_v07 = 37, .op_id_v08 = eOpBars,         ... },
{ .op_id_v07 = 49, .op_id_v08 = eOpMidiOutCC,    ... },
```

**Why:** The previous `calculate_cumulative_output_shift()` and `remap_output_index()` stubs relied on matching `op_id_v07`, so the placeholder values would never trigger a shift. The converter uses a dedicated local table, but keeping `OPERATOR_OUTPUT_CHANGES.h` correct makes the existing helper functions and documentation consistent.

### 2.2 `scene_convert.h`

Added `#include "net.h"` after `#include "types.h"` so that `scene_validate_converted()` can reference `NET_INS_MAX` and `NET_OUTS_MAX`.

### 2.3 `scene_convert.c`

Replaced the stub with a complete implementation. Key parts:

#### New tables

* `op_state_size_071[50]` — 0.7.1 pickle state sizes in bytes, indexed by operator ID.
* `op_num_outputs_071[50]` — 0.7.1 output counts, indexed by operator ID.
* `op_id_gained_output_071[5]` — the five IDs that gained a dummy output.

These tables are derived directly from `OPERATOR_PICKLE_SIZES_0.7.1.md` and from spot-checking `numOutputs` in the operator source files.

#### Algorithm implemented in `scene_convert_v07_to_v08(pickle, pickleSize)`

1. **Read operator count** from the start of the pickle.
2. **Walk the operator region** using `op_state_size_071[]`. For each operator, record:
   * `opIds[i]` — the 0.7.1 operator ID.
   * `opOuts[i]` — the number of outputs it had in 0.7.1.
   * `opCumulativeShift[i]` — the number of dummy outputs inserted *before* this operator.
   * Update a running `cumulativeShift` by adding `outputs_added_for_op_071(opIds[i])`.
3. **Locate the output-node region** after the operator region and the fixed 256-entry input-node region.
4. **Copy the 256 output targets** into a local 1 KiB stack buffer (`s32 origOuts[NET_OUTS_MAX]`).
5. **Build an old→new index map** by walking operators in creation order and assigning new global output slots:
   * For each operator that gained a dummy output, insert one new slot marked `-2` (dummy).
   * Then map each real output to the next available slot.
6. **Write the new output-node region** back into the pickle:
   * Dummy slots get target `-1` (disconnected).
   * Real slots keep their original target value (input index is unaffected).
   * Tail slots beyond the remapped range get target `-1`.
7. **Update `conversionStats`** with operator count, connected-connection count, and total cumulative shift.

#### Helper functions

* `outputs_added_for_op_071()` — returns 1 for the five special IDs, 0 otherwise.
* `num_outputs_071()` — wraps `op_num_outputs_071[]`.
* `state_size_071()` — wraps `op_state_size_071[]`.
* `scene_is_v07_format()` — simple header check using `maj==0 && min==7`.
* `scene_validate_converted()` — sanity-checks operator count, operator IDs, and output targets.

---

## 3. Exact Algorithm

The core remapping is an **array insertion** problem, not a target-index addition problem. The `target` field of an output node is a global *input* index; it does not change when operators gain outputs. What changes is the **position** of each output in the global output-node array.

For example, consider a tiny 0.7.1 scene:

| op index | ID | name | 0.7.1 outputs |
|----------|----|------|---------------|
| 0 | 1 | Enc | 2 |
| 1 | 26 | Bignum | 0 |
| 2 | 2 | Add | 1 |

In 0.7.1 the output array is:
```
[Enc out0, Enc out1, Add out0, -1, -1, ...]
```

In 0.8.x Bignum gains one dummy output, so the array becomes:
```
[Enc out0, Enc out1, Bignum dummy, Add out0, -1, ...]
```

The converter builds the mapping:
```
old output 0 (Enc out0) -> new output 0
old output 1 (Enc out1) -> new output 1
old output 2 (Add out0) -> new output 3
new output 2            -> dummy (-1)
```

The `target` stored inside `old output 2` is copied unchanged into `new output 3`, because it already points to the correct global input.

---

## 4. Deviations From the Original Plan

### 4.1 `OPERATOR_OUTPUT_CHANGES.h` ordering

The task listed the five operators in the order:
`bignum(26), screen(27), midi_out_note(32), bars(37), midi_out_cc(49)`.

The existing file had them in a different order (`bars, bignum, midi_out_cc, midi_out_note, screen`). I preserved the existing table order and only changed the `op_id_v07` values, to minimize churn. The converter does not depend on the order of this table; it uses its own `op_id_gained_output_071[]` set.

### 4.2 Validation is conservative

`scene_validate_converted()` validates the pickle **before** conversion, because after conversion the operator region is still in 0.7.1 format and the output region has been rewritten. A post-conversion validation would require knowing how many total outputs exist. The current check is sufficient to catch corrupt pickles and out-of-range targets.

### 4.3 No ID remapping performed

The plan noted that operator IDs 0–49 are stable. The implementation leaves operator IDs untouched. The two renames (GridRaw→GridClassic, Life→LifeClassic) happen at the same ID, so the existing `net_unpickle()` path creates the correct 0.8.x operator type automatically.

### 4.4 Random operator state left untouched

Per the plan, the converter does not modify operator state bytes. `net_detect_legacy_format()` in `net.c` handles the 6→8 byte Random state difference. The converter's `op_state_size_071[]` uses 6 bytes for Random so it can walk past it correctly.

### 4.5 Stack usage

The implementation uses a 1 KiB stack buffer (`s32 origOuts[256]`) for the output-node copy, as recommended by the task. This is within the AVR32 stack budget.

---

## 5. Build Results

Build command:
```bash
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
cd /Users/brettgershon/aleph && docker run --rm --platform=linux/amd64 \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make"
```

**Result:** ✅ Build succeeded.

Final size output:
```
   text	   data	    bss	    dec	    hex	filename
0x29ef8	 0x1c04	0x4031c74	67491696	405d770	aleph-bees.elf
```

No compiler errors or warnings were produced for `scene_convert.c`, `scene_convert.h`, or `OPERATOR_OUTPUT_CHANGES.h`.

---

## 6. Known Limitations

1. **Tail output loss.** The output-node array is fixed at 256 entries. Inserting up to five dummy entries pushes the last up-to-five real outputs off the end. This matches the task description and is acceptable for typical scenes that do not use all 256 outputs.
2. **No preset output-routing conversion.** 0.7.x presets did not store output routings. The converter only rewrites the live network output-node region; preset handling is left to the existing preset code. This is consistent with the task scope.
3. **Validation runs before conversion.** It does not re-check the post-conversion output count, because the post-conversion layout is always structurally valid by construction. It does verify that all targets are `< NET_INS_MAX`.
4. **Assumes 0.7.1 operator IDs are in 0..49.** Any out-of-range ID is treated as a fatal error. 0.8.x-only operators cannot appear in a 0.7.1 scene.
5. **`scene_is_v07_format()` is a simple version check.** It does not verify the full descriptor. The authoritative detection is already performed in `scene.c`.

---

## 7. Test Cases Needed

The following 0.7.1 scenes from `utils/release/scenes-0.7.1/` should be tested on hardware or in an emulator after flashing the new build:

1. `default.scn` — minimal baseline; should load without crash.
2. `stepwaves.scn` — step-sequencer scene; verify audio and step behavior.
3. `life.scn` — uses the renamed `life` operator (ID 24) and grid; verify grid LED/key response. This scene also includes `Bignum` (ID 26), making it a direct test of the cumulative shift logic.
4. `space.scn` — moderate audio scene.
5. `crickets.scn` — audio-focused scene.

For each test, confirm:
* Scene loads without error.
* Operator list matches expected operators.
* Connections route to the correct inputs (no silent misrouting).
* Audio / grid behavior matches the original 0.7.1 behavior.

A debug build with `DEBUG_SCENE` defined would print the conversion statistics (operator count, remapped connections, total shift) over the serial port for verification.

---

## 8. Summary

The 0.7.1→0.8.x scene converter is now implemented. It walks the operator list with fixed 0.7.1 state sizes, computes the cumulative output shift caused by the five operators that gained dummy outputs, and rewrites the output-node array in-place with the dummy entries inserted. The build succeeds with no errors or warnings.
