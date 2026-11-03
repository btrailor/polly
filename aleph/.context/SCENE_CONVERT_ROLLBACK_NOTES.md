# Scene Converter — Rollback Notes & Investigation Guide

**Date:** 2026-07-28  
**Author:** Polly (orchestrator), with subagent implementation  
**Status:** Converter does not work. Scenes load without crash but are functionally empty.

---

## What Was Done

### Commit at HEAD: `e914a0c8` (on `develop`)

This commit was originally just the CDC event-name fix, but the subagent's converter implementation was written to disk and included in the build. The subagent apparently committed its work as part of this commit or a closely related one.

**Files changed by the converter implementation:**

1. **`apps/bees/src/scene_convert.c`** — Replaced the previous stub (from commit `5296083c`) with a full implementation containing:
   - `op_state_size_071[50]` — fixed 0.7.1 pickle state sizes
   - `op_num_outputs_071[50]` — 0.7.1 output counts
   - `op_id_gained_output_071[5]` — the five operator IDs that gained dummy outputs
   - `scene_convert_v07_to_v08()` — walks operator list, computes cumulative output shift, remaps output-node array
   - `scene_is_v07_format()` — version check
   - `scene_validate_converted()` — sanity check
   - `scene_get_conversion_stats()` / `scene_reset_conversion_stats()` — debug stats

2. **`apps/bees/src/scene_convert.h`** — Added `#include "net.h"` for `NET_INS_MAX`/`NET_OUTS_MAX`

3. **`apps/bees/src/OPERATOR_OUTPUT_CHANGES.h`** — Replaced placeholder `op_id_v07 = 0xFF` values with correct IDs: 26, 27, 32, 37, 49

4. **`apps/bees/src/scene.c`** — The converter call site was added in a previous commit. It currently calls `scene_convert_v07_to_v08((u8*)src, remainingSize)` **immediately after the bees version bytes are read**, which is BEFORE the module name and module version are consumed. This means `src` points at the module name bytes, not at the operator count.

### Attempted fix (not persisted)

Polly attempted to move the converter call to after module name/version (right before `net_unpickle`). The edit tool reported success but the change did not persist to disk. The hex flashed to hardware was built from the old source.

### Process log

`/Users/brettgershon/.openclaw/workspace/projects/aleph/.context/SCENE_CONVERT_IMPLEMENTATION_LOG.md` — Full implementation log from the subagent.

### Reference docs

- `OPERATOR_PICKLE_SIZES_0.7.1.md` — Complete 0.7.1 operator state size table (cross-validated against `life.scn`)
- `SCENE_CONVERSION_ANALYSIS.md` — Phase 1 analysis of the conversion problem
- `PICKLE_EXTRACTION_PROCESS.md` — Process log for the size extraction

---

## Known Bug: Call Site Position

The converter is called at the wrong position in `scene.c`. The current call site (line ~216) is:

```
[sceneName: 24 bytes] [beesVersion: 4 bytes] → CONVERTER CALLED HERE ← src points at module name
[moduleName: 24 bytes] [moduleVersion: 4 bytes] [network pickle: operator count + ops + ins + outs + params]
```

The converter expects `src` to point at the operator count (start of network pickle), but `src` actually points at the module name. So it reads "aleph-oscillos..." bytes as the operator count.

**This fix was attempted but did not persist to disk.** The correct position is after module name + module version, right before `net_unpickle(src)`.

**However**, this may NOT be the only bug. Even if the call site is fixed, the converter logic itself may have additional issues. The investigation card should verify the converter end-to-end.

---

## How to Roll Back

To revert to the pre-converter state (the `5296083c` implementation or the original stub):

```bash
cd /Users/brettgershon/aleph

# Option A: Revert just scene_convert.c to the previous Phase 2 implementation
git checkout 5296083c -- apps/bees/src/scene_convert.c apps/bees/src/scene_convert.h

# Option B: Revert to the original stub (be4af186)
git checkout be4af186 -- apps/bees/src/scene_convert.c apps/bees/src/scene_convert.h

# Option C: Disable the converter entirely by commenting out the call in scene.c
# In scene.c, comment out the `if (needsConnectionRemapping)` block that calls scene_convert_v07_to_v08
```

After any rollback, rebuild:
```bash
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
cd /Users/brettgershon/aleph && docker run --rm --platform=linux/amd64 \
  -v "$(pwd):/aleph" -w /aleph/apps/bees \
  aleph-builder bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make clean && make"
```

---

## What the Investigation Card Should Cover

1. **Verify the call-site bug** — Confirm that `src` position at the converter call points at module name, not operator count. Fix and rebuild.
2. **Test with debug output** — Build with `DEBUG_SCENE` defined to see conversion stats over serial.
3. **Hex-dump a 0.7.1 scene** — Walk `life.scn` byte-by-byte: header, operator count, each operator ID + state, input nodes, output nodes. Compare with what the converter produces.
4. **Test the converter offline** — If possible, write a host-side test harness that runs the converter on a scene file and validates the output before flashing.
5. **Check `net_unpickle()` interaction** — After the converter rewrites the output-node array, verify `net_unpickle()` reads it correctly. The converter writes `s32` target values; `onode_unpickle()` must read them in the same byte order.
6. **Check byte order** — `pickle_32` / `unpickle_32` use a specific byte order. The converter writes targets via `pickle_32((u32)target, dst)`. Verify this matches what `onode_unpickle()` expects.
7. **Check the 0.7.1 output count table** — The `op_num_outputs_071[]` table was derived by the subagent. Cross-check each value against the actual 0.7.1 source code.
8. **Consider whether the converter should even modify the pickle in-place** — An alternative approach: don't rewrite the pickle at all. Instead, apply the shift in `net_unpickle()` when reading output nodes, using the same operator walk but adjusting target indices on the fly.

---

## Current State of the Build

- **Hex file:** `apps/bees/aleph-bees.hex` — builds clean, loads on hardware, firmware runs
- **0.8.x scenes:** Work fine (Aiecho.scn, Sniarg_1a.scn)
- **0.7.1 scenes:** Load without crash (improvement over pre-converter), but are functionally empty — no operators, no connections, only Enc inputs visible
- **Root cause:** Converter call site reads wrong data; possible additional bugs in converter logic

---

## Files on Disk (current HEAD)

| File | State |
|------|-------|
| `apps/bees/src/scene_convert.c` | Full implementation (subagent), 213 lines |
| `apps/bees/src/scene_convert.h` | Updated with `net.h` include |
| `apps/bees/src/OPERATOR_OUTPUT_CHANGES.h` | Placeholder values fixed (26, 27, 32, 37, 49) |
| `apps/bees/src/scene.c` | Converter call at WRONG position (before module name) |
| `apps/bees/src/scene.c` (my fix) | NOT PERSISTED — edit did not take |