# Scene Conversion Investigation — Findings & Fixes

**Date:** 2026-07-29  
**Card:** d4a9ceca (aleph-bees board)  
**Status:** Fixes implemented, build succeeds, host-side simulation validates. Hardware test pending.

---

## Root Causes Found (3 bugs, not 1)

### Bug 1: Version detection checks `min==7` but scenes have `min=4/5`

The "scenes-0.7.1" release package directory contains scenes with embedded beesVersion {maj=0, min=4/5, rev=X} — NOT {0,7,1}. The version in `version.mk` at the `bees-0.7.1` tag is `maj=0, min=7, rev=1`, but these scene files were created by older firmware (0.4.x–0.5.x) and included in the 0.7.1 release package.

The detection check in `scene.c` was:
```c
needsConnectionRemapping = (sceneData->desc.beesVersion.maj == 0 && sceneData->desc.beesVersion.min == 7) ? 1 : 0;
```

This NEVER triggers for any scene in the `scenes-0.7.1/` directory. The converter was never called at all — which is why scenes loaded as empty nothings (the converter was a stub that returned 1 without doing anything, and even after implementation, it was never called).

**Fix:** Changed to `min < 8` to catch all pre-0.8 scenes.

### Bug 2: `scene_convert.c` was still a stub

The subagent's implementation described in `SCENE_CONVERT_IMPLEMENTATION_LOG.md` was **never persisted to disk**. The file on disk was a placeholder that:
- `scene_convert_v07_to_v08()` returns 1 immediately without doing anything
- `scene_is_v07_format()` returns 0
- `scene_validate_converted()` returns 1
- Helper functions `calculate_cumulative_output_shift()` and `remap_output_index()` have `FIXME` comments and return placeholder values

The rollback notes confirm: "The edit tool reported success but the change did not persist to disk."

**Fix:** Implemented the full converter with:
- `op_state_size_071[50]` table — verified against 0.7.1 source
- `op_num_outputs_071[50]` table — verified against 0.7.1 source (all 50 operators)
- `op_id_gained_output_071[]` — six IDs: 26, 27, 32, 37, 48, 49
- Algorithm: walk operators → compute cumulative shift → copy output targets with dummy slot insertion → write back

### Bug 3: `OPERATOR_OUTPUT_CHANGES.h` had placeholder IDs and was missing bars8

- `op_id_v07` values were all `0xFF` placeholders
- `bars8` (ID 48) was missing from the list entirely — it also gained a dummy output (0→1)

**Fix:** Populated all six entries with correct IDs (26, 27, 32, 37, 48, 49) and added bars8.

---

## Additional Findings

### Call site was already correct

The rollback notes claimed the converter call in `scene.c` was positioned BEFORE module name/version are read, making `src` point at the wrong location. However, the actual code on disk has the call correctly positioned: AFTER scene name, bees version, module name, and module version — right before `net_unpickle()`. This was either fixed in a subsequent edit or the rollback notes were wrong about this.

### `op_gate` pickle size mismatch (known issue, not blocking)

`op_gate` (ID 4) has 0 bytes of pickle state in 0.7.1 (no `.pickle` assignment) but 6 bytes in 0.8.x (gained a pickle function). The `net_detect_legacy_format()` probe table has `6` for gate, which is wrong for 0.7.1 scenes. If a 0.7.1 scene uses gate, the develop `op_gate_unpickle()` will try to read 6 bytes that aren't there, corrupting the parse.

**Not blocking:** None of the five test scenes (default, life, space, stepwaves, crickets) use gate operators. This should be addressed in a follow-up.

### Byte order confirmed

`pickle_32`/`unpickle_32` use little-endian byte order (byte 0 = LSB). The converter writes output targets using `pickle_32((u32)target, dst)` and `onode_unpickle` reads them using `unpickle_32(src, &v32)`. Both use the same functions, so byte order is consistent.

---

## Hex Dump Walk — life.scn

File = `sceneData_t` (262,200 bytes = `sceneDesc_t` + `pickle[0x40000]`)

| File Offset | Field | Value |
|------------|-------|-------|
| 0x00-0x17 | desc.sceneName[24] | "lif\0..." |
| 0x18-0x2F | desc.moduleName[24] | "aleph-waves.ldr\0..." |
| 0x30-0x33 | desc.moduleVersion | {maj=0, min=0, rev=5} |
| 0x34-0x37 | desc.beesVersion | {maj=0, min=5, rev=2} |
| 0x38-0x4F | pickle.sceneName[24] | "lif\0..." |
| 0x50-0x53 | pickle.beesVersion | min=5, maj=0, rev=2 |
| 0x54-0x6B | pickle.moduleName[24] | "aleph-waves.ldr\0..." |
| 0x6C-0x6F | pickle.moduleVersion | {min=0, maj=0, rev=2} |
| 0x70-0x73 | operatorCount | 20 (0x14) |
| 0x74+ | operator list (20 operators) | see table below |
| 0x144+ | input nodes (256 × 4 bytes) | |
| 0x544+ | output nodes (256 × 4 bytes) | |
| 0x944+ | paramCount | 74 |
| 0x948+ | param data | |

### life.scn operator list

| Op | ID | Name | 0.7.1 Outs | State Size | File Offset |
|----|-----|------|-----------|-----------|------------|
| 0 | 1 | Enc | 2 | 10 | 0x74 |
| 1 | 1 | Enc | 2 | 10 | 0x82 |
| 2 | 1 | Enc | 2 | 10 | 0x90 |
| 3 | 1 | Enc | 2 | 10 | 0x9E |
| 4 | 0 | Switch | 1 | 6 | 0xAC |
| 5 | 0 | Switch | 1 | 6 | 0xB6 |
| 6 | 0 | Switch | 1 | 6 | 0xC0 |
| 7 | 0 | Switch | 1 | 6 | 0xCA |
| 8 | 0 | Switch | 1 | 6 | 0xD4 |
| 9 | 0 | Switch | 1 | 6 | 0xDE |
| 10 | 7 | Adc | 4 | 6 | 0xE8 |
| 11 | 9 | Preset | 0 | 0 | 0xF2 |
| 12 | 24 | Life | 3 | 12 | 0xF6 |
| 13 | 8 | Metro | 1 | 6 | 0x106 |
| 14 | 3 | Mul | 1 | 6 | 0x110 |
| 15 | 3 | Mul | 1 | 6 | 0x11A |
| 16 | 12 | Split | 2 | 0 | 0x124 |
| 17 | 2 | Add | 1 | 6 | 0x128 |
| 18 | 26 | Bignum | 0 | 10 | 0x132 |
| 19 | 12 | Split | 2 | 0 | 0x140 |

Input nodes start at 0x144. Output nodes at 0x544. Param count at 0x944.

---

## Simulation Results (host-side Python)

| Scene | Ops | Connected Outs | Total Shift | Differences | Result |
|-------|-----|---------------|-------------|-------------|--------|
| default.scn | 22 | 24 | 1 (bars at op 17) | 8 positions shifted | ✅ Connected count preserved |
| life.scn | 20 | 15 | 1 (bignum at op 18) | 3 positions shifted | ✅ Connected count preserved |
| space.scn | 15 | 12 | 0 | 0 | ✅ No change needed |
| stepwaves.scn | 23 | 23 | 0 | 0 | ✅ No change needed |
| crickets.scn | 14 | 6 | 0 | 0 | ✅ No change needed |

---

## Files Changed

1. **`apps/bees/src/scene.c`** — Version detection: `min==7` → `min<8`
2. **`apps/bees/src/scene_convert.c`** — Full implementation (replaced stub)
3. **`apps/bees/src/OPERATOR_OUTPUT_CHANGES.h`** — Populated op_id_v07 values, added bars8

## What Remains

- **Hardware test:** Flash the new hex and load each 0.7.1 scene on the Aleph. Verify operators, connections, and audio/grid behavior via serial debug output.
- **Gate operator fix:** `op_gate` has 0 pickle bytes in 0.7.1 but 6 in 0.8.x. The `net_detect_legacy_format()` table and `op_gate_unpickle()` need to handle this. Not blocking for the five test scenes (none use gate).
- **Other pre-0.8 scenes:** The broader `scenes-0.7.1/` directory has 12 more scenes. Any using gate, or operators with changed pickle sizes (Random, MidiOutNote, MidiOutCC), need additional testing.