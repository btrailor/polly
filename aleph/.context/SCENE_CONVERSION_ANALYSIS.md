# Aleph Bees Scene Conversion (0.7.1 → 0.8.x) — Deep Dive Analysis

**Date:** 2026-07-28
**Status:** Phase 1 (analysis) complete; Phase 2 (implementation) not started
**Priority:** #1 — foundation for all further Aleph development

---

## 1. Executive Summary

The scene converter is the critical foundation piece. Without it, loading any 0.7.1 scene on v0.8 firmware produces **silent connection misrouting** — scenes appear to load but outputs connect to wrong inputs because five operators gained dummy outputs, shifting every subsequent output index.

**What's done:**
- Complete operator ID mapping (IDs 0–49 stable, 2 transparent renames)
- Complete output-count change analysis (5 operators, +1 dummy output each)
- Mapping headers created (`OPERATOR_ID_MAPPING.h`, `OPERATOR_OUTPUT_CHANGES.h`)
- Stub `scene_convert.c` wired into `scene.c` load path
- Legacy Random format detector already in `net.c`

**What's missing:**
- Actual byte-level conversion logic in `scene_convert.c` (currently a no-op stub)
- Complete 0.7.1 operator state size table (needed to parse the pickle)
- Cumulative output-index remapping algorithm
- `OPERATOR_OUTPUT_CHANGES.h` has placeholder `op_id_v07 = 0xFF` values (should be 26, 27, 32, 37, 49)
- Preset data conversion (0.7.x presets omit output routings)
- Testing with real 0.7.1 scenes

**Estimated effort:** 2–4 focused sessions. The analysis is thorough; the implementation is well-scoped. The hard part is getting operator state sizes right for variable-length operators.

---

## 2. Scene Format Comparison

### File structure (identical outer container)

Both 0.7.1 and 0.8.x scenes are **262,200 bytes** — fixed `sceneData_t` buffer:

```
sceneDesc_t desc;           // textual header (scene name, module name, versions)
u8 pickle[0x40000];        // serialized network + presets
```

### Pickle layout (structurally identical)

```
u32  operatorCount
[operatorCount × (u32 opType + opStateBytes)]   // operator list
[256 × 4-byte inode records]                     // input nodes (play flags)
[256 × 4-byte onode records]                     // output nodes (target indices)
u32  paramCount
[paramCount × paramRecord]                        // preset data
```

### What changed

| Aspect | 0.7.1 | 0.8.x | Impact |
|--------|-------|-------|--------|
| Operator IDs 0–49 | Stable | Stable | No remapping needed |
| Operator renames | `eOpMonomeGridRaw` (5), `eOpLife` (24) | `eOpMonomeGridClassic` (5), `eOpLifeClassic` (24) | Same IDs, transparent |
| New operators | — | IDs 50–65 (17 new) | Can't appear in 0.7.1 scenes |
| Output counts | 5 operators had 0 outputs | Same 5 now have 1 dummy output | **+5 cumulative shift** |
| Random state | 6 bytes | 8 bytes (added SEED input) | Already handled by `net_detect_legacy_format()` |
| Preset format | No output routings | Includes output routings | Presets will lose output routing |

### The five operators that gained dummy outputs

| Operator | 0.7.1 ID | 0.7.1 outputs | 0.8.x outputs | Shift |
|----------|----------|---------------|---------------|-------|
| `bignum` | 26 | 0 | 1 | +1 |
| `screen` | 27 | 0 | 1 | +1 |
| `midi_out_note` | 32 | 0 | 1 | +1 |
| `bars` | 37 | 0 | 1 | +1 |
| `midi_out_cc` | 49 | 0 | 1 | +1 |

These are the **only** operators that changed output counts. Every other operator has the same output count in both versions.

### Binary hexdump comparison

**0.7.1 `life.scn` header (offset 0x34):**
```
00000034: 00 05 00 02 6c 69 66 00 00 00 00 00 00 00 00 00
```
Version bytes: min=5(?), appears as 0.7.2. Scene name: "lif".

**0.8.x `Aiecho.scn` header (offset 0x34):**
```
00000034: 00 08 00 01 41 69 65 63 68 6f 37 00 00 00 00 00
```
Version bytes: min=8, rev=1. Scene name: "Aiecho7".

> Note: The exact byte mapping of `maj`/`min`/`rev` within the descriptor is slightly ambiguous from hexdump alone. The code reads them as: `min = *src++; maj = *src++; unpickle_16(src, &rev)`. The loader's check `maj == 0 && min == 7` is the authoritative detection.

---

## 3. Operator ID Mapping

Full mapping from `OPERATOR_ID_MAPPING.h`:

| ID | 0.7.1 Name | 0.8.x Name | Changed? |
|----|------------|------------|----------|
| 0 | `eOpSwitch` | `eOpSwitch` | — |
| 1 | `eOpEnc` | `eOpEnc` | — |
| 2 | `eOpAdd` | `eOpAdd` | — |
| 3 | `eOpMul` | `eOpMul` | — |
| 4 | `eOpGate` | `eOpGate` | — |
| 5 | `eOpMonomeGridRaw` | `eOpMonomeGridClassic` | Renamed |
| 6 | `eOpMidiNote` | `eOpMidiNote` | — |
| 7 | `eOpAdc` | `eOpAdc` | — |
| 8 | `eOpMetro` | `eOpMetro` | — |
| 9 | `eOpPreset` | `eOpPreset` | — |
| 10–23 | (stable) | (stable) | — |
| 24 | `eOpLife` | `eOpLifeClassic` | Renamed |
| 25–49 | (stable) | (stable) | — |
| 50–65 | n/a | 17 new operators | New (can't appear in 0.7.1) |

**Key insight:** Operator ID remapping is trivial. IDs 0–49 are identical. The two renames are at the same ID, so no index change is needed — just the behavioral expectation that `GRID` at ID 5 now means `GridClassic` not `GridRaw`.

---

## 4. Operator Output Changes

### The cumulative shift problem

Output nodes are stored as global indices in creation order. When operator N gains an output, every output after operator N shifts forward by 1. With five operators each gaining +1, worst-case shift is +5.

Example: If a scene has operators in order `[enc, enc, enc, enc, switch, switch, switch, switch, switch, switch, adc, preset, life, ...]`:
- `life` is operator 12 (0-indexed). No output-shift operators appear before it, so its outputs are unaffected.
- But if `bignum` (ID 26) appears before other operators with outputs, everything after `bignum` shifts by +1.

The remapping algorithm must:
1. Walk operators in creation order (as stored in the pickle)
2. For each operator, check if it's one of the five that gained outputs
3. Maintain a running cumulative shift
4. Apply that shift to every output `target` index that falls after the shifted operator

### Current state of `OPERATOR_OUTPUT_CHANGES.h`

```c
static const OpOutputChangeMap outputChanges[] = {
  { .op_id_v07 = 0xFF, .op_id_v08 = eOpBars,        .num_outputs_v07 = 0, .num_outputs_v08 = 1, .outputs_added = +1 },
  { .op_id_v07 = 0xFF, .op_id_v08 = eOpBignum,      .num_outputs_v07 = 0, .num_outputs_v08 = 1, .outputs_added = +1 },
  { .op_id_v07 = 0xFF, .op_id_v08 = eOpMidiOutCC,   .num_outputs_v07 = 0, .num_outputs_v08 = 1, .outputs_added = +1 },
  { .op_id_v07 = 0xFF, .op_id_v08 = eOpMidiOutNote, .num_outputs_v07 = 0, .num_outputs_v08 = 1, .outputs_added = +1 },
  { .op_id_v07 = 0xFF, .op_id_v08 = eOpScreen,      .num_outputs_v07 = 0, .num_outputs_v08 = 1, .outputs_added = +1 }
};
```

**Gaps:**
- `op_id_v07` is `0xFF` placeholder. Should be: `bignum=26`, `screen=27`, `midi_out_note=32`, `bars=37`, `midi_out_cc=49`.
- `calculate_output_shift()` helper returns `0` (unimplemented).
- No table of output counts for **unchanged** operators (needed to compute global indices).

---

## 5. Scene Load Path

### Current flow in `scene.c`

```
files_load_scene_name(name)
  → reads SD card into sceneData->pickle
  → scene_read_buf()
      → parse sceneName
      → parse beesVersion (min, maj, rev)
      → set needsConnectionRemapping = (maj==0 && min==7) ? 1 : 0
      → if (needsConnectionRemapping)
            scene_convert_v07_to_v08(src, remainingSize)  // ← STUB: returns 1, does nothing
      → parse moduleName, moduleVersion
      → net_unpickle(src)       // ← trusts operator IDs and target indices as-is
      → presets_unpickle(src)
```

### Where conversion hooks in

`scene_convert_v07_to_v08()` is called **after** header parsing but **before** `net_unpickle()`. It has access to the raw pickle buffer and can modify it in-place. This is the correct insertion point.

### What `net_unpickle()` expects

```c
src = unpickle_32(src, &count);       // operator count
for (i=0; i<count; ++i) {
    src = unpickle_32(src, &val);      // operator ID
    net_add_op(id);                    // creates operator, appends inputs/outputs
    op->unpickle(op, src);             // restores operator state
}
// read 256 input nodes
// read 256 output nodes → reconnect using stored target indices
```

`net_unpickle()` trusts that operator IDs and target indices are valid for 0.8.x. The converter must transform the pickle before this point.

### Legacy Random detection

`net.c` already has `net_detect_legacy_format()` which detects the 0.7.1 Random operator state size (6 bytes vs 8 bytes). This runs inside `net_unpickle()` and handles the size difference transparently. The converter must **not** interfere with this — it should leave operator state bytes untouched and only remap IDs and output targets.

---

## 6. `scene_convert.c` Current State

### What exists

```c
u8 scene_convert_v07_to_v08(u8* pickle, u32 pickleSize) {
    memset(&conversionStats, 0, sizeof(SceneConversionStats));
    // TODO: Implement actual conversion logic
    return 1;  // Placeholder: return success
}
```

Two helper stubs exist but are unwired:
- `calculate_cumulative_output_shift()` — returns 0
- `remap_output_index()` — returns the index unchanged

`scene_is_v07_format()` returns 0 (unimplemented).
`scene_validate_converted()` returns 1 (unimplemented).

### What the `.bak` file contains

Identical logic. The only difference is uncommented `print_dbg` calls in the `.bak` (commented out in current to avoid a `print_dbg` dependency issue in the libavr32 build).

### Other branches

`cdc-dev` and `bees-1.0-dev-v0.8` do **not** contain `scene_convert.c`. All conversion work exists only on `develop`.

---

## 7. Implementation Plan

### Step 1: Fix `OPERATOR_OUTPUT_CHANGES.h`

Fill in the placeholder `op_id_v07` values:
- `bignum` → 26
- `screen` → 27
- `midi_out_note` → 32
- `bars` → 37
- `midi_out_cc` → 49

### Step 2: Build a complete 0.7.1 operator state size table

The converter must know the exact byte size of each operator's pickled state in 0.7.1 to walk the operator list. This is the hardest prerequisite.

For fixed-size operators, check the 0.7.1 source (`bees-0.7.1` branch or tag) for each operator's `pickle()` function.

For variable-size operators (`screen`, `cascades`, `bars`, grid ops, `life`), the state size depends on runtime configuration. Options:
- Use the same heuristic approach as `net_detect_legacy_format()` in `net.c`
- Store a lookup table of 0.7.1 pickle sizes indexed by operator ID
- Forward-scan using known delimiters (risky)

**Action item:** Read the `bees-0.7.1` branch to extract every operator's pickle size.

### Step 3: Implement the conversion algorithm

```c
u8 scene_convert_v07_to_v08(u8* pickle, u32 pickleSize) {
    // 1. Parse operator list using 0.7.1 state sizes
    //    - Walk: read u32 opId, skip opStateSize[opId] bytes
    //    - Record each operator's ID and byte offset in the pickle
    //    - Build an array: {opId, offset, outputs_v07, outputs_v08}
    
    // 2. Compute cumulative output shift
    //    - Walk operators in creation order
    //    - For each of the five changed operators, increment shift by +1
    //    - Record the shift value at the point where each operator's outputs end
    
    // 3. Remap output targets
    //    - Locate the output-node region (after operator list + input nodes)
    //    - For each of 256 output nodes:
    //      - Read target (s32)
    //      - If target >= 0, add the cumulative shift that was in effect
    //        at the source operator's output position
    //      - Write back the adjusted target
    
    // 4. Operator IDs need no remapping (0-49 stable)
    //    - The two renames are at the same ID
    
    // 5. Leave operator state bytes untouched
    //    - net_detect_legacy_format() handles Random size difference
    
    // 6. Return success
}
```

### Step 4: Handle the output-index remapping correctly

The tricky part: the `target` field in an output node points to a **global input index**, not an output index. The shift affects **which output** a connection originates from, not which input it goes to.

Actually, re-reading the source: `onode_t` stores `target` (the input index it connects to) and is indexed by **global output index**. The connection is: `output[globalOutputIdx].target = globalInputIdx`.

When an operator gains a dummy output, it inserts a new entry in the output array, shifting all subsequent outputs' indices up by 1. The `target` values (input indices) don't change — but the **position** of each output in the array changes.

So the remapping is: the output-node array itself needs to have entries inserted at the right positions (for the new dummy outputs), and the existing entries shifted down. The `target` values inside each entry stay the same.

**Correction:** The converter must:
1. Walk the output-node array
2. At the position where each dummy-output operator's new output would fall, insert a dummy entry (target = -1, disconnected)
3. Shift all subsequent entries down by 1

This is an in-place array transformation — the trickiest part since it requires careful buffer manipulation.

### Step 5: Test with 0.7.1 scenes

Test order (simplest to most complex):
1. `default.scn` — minimal scene, few operators
2. `stepwaves.scn` — moderate complexity
3. `life.scn` — uses the renamed `life` operator + grid
4. `space.scn` — another moderate scene
5. `crickets.scn` — audio-focused

For each: load on hardware, verify operators appear, verify connections route correctly, verify audio/output behavior matches 0.7.1.

### Step 6: Handle presets

0.7.x presets omit output routings. Options:
- Default missing output routings to disconnected (-1)
- Attempt to infer from the network state
- Accept partial preset loss (user can re-save presets after loading)

Recommend: default to disconnected and log a warning. Presets are a secondary concern; getting scenes to load correctly is the primary goal.

---

## 8. Risk Assessment

| Risk | Severity | Mitigation |
|------|----------|------------|
| Wrong operator state size → misaligned parse | **High** — corrupts everything after | Build complete size table from 0.7.1 source; validate against known scenes |
| Variable-length operator state | **Medium** — screen, cascades, grid ops | Use same heuristics as `net_detect_legacy_format()`; test each operator type individually |
| Output array insertion errors | **High** — silent misrouting | Add validation step: after conversion, verify all target indices < NET_INS_MAX |
| Grid operator behavioral change (ID 5) | **Low** — same ID, different impl | `GridClassic` at ID 5 should work for old scenes that used `GridRaw` at ID 5, since classic is the "simple" mode |
| Preset data loss | **Low** — secondary concern | Default to disconnected; document as known limitation |
| Edge case: operator that exists in 0.7.1 but was removed in 0.8.x | **None** — no operators were removed, only renamed | All 0.7.1 operators have a 0.8.x equivalent |

### Unknowns requiring experimentation

1. **Exact 0.7.1 pickle sizes for variable-length operators** — must be extracted from the `bees-0.7.1` source code
2. **Whether `net_detect_legacy_format()` interacts correctly with a pre-converted pickle** — the converter leaves operator state untouched, so this should work, but needs testing
3. **Whether the output-node array insertion approach is correct** — needs verification against the actual `net_unpickle()` reconnection logic

---

## 9. Test Plan

### Phase A: Build the size table
- Checkout `bees-0.7.1` branch
- Extract `pickle()` function from every `op_*.c` file
- Record state size for each operator ID (0–49)
- Cross-check against `net_detect_legacy_format()` for Random

### Phase B: Implement converter on a feature branch
- `feature/scene-migration-0.7.1-to-0.8.x`
- Implement the algorithm from Step 3 above
- Add debug logging (gated behind `DEBUG_SCENE`)

### Phase C: Test with 0.7.1 scenes (on hardware)
1. `default.scn` — load, verify operators, verify no crash
2. `stepwaves.scn` — load, verify step sequencer plays
3. `life.scn` — load, verify grid responds (this is the grid test scene)
4. `space.scn` — load, verify audio
5. `crickets.scn` — load, verify audio

### Phase D: Verify with debug serial
- Connect serial debug cable
- Load each converted scene
- Check for `print_dbg` output showing conversion stats
- Check for any error messages

### Success criteria
- All five test scenes load without crash
- `life.scn` grid interaction works (key presses → LEDs)
- `stepwaves.scn` audio plays correctly
- No silent connection misrouting (verify by checking operator outputs page)

---

## 10. References

### Source files
- `apps/bees/src/scene.c` — scene load path, conversion hook
- `apps/bees/src/scene.h` — data structures
- `apps/bees/src/scene_convert.c` — stub converter
- `apps/bees/src/scene_convert.h` — converter API
- `apps/bees/src/scene_convert.c.bak` — previous attempt (identical logic)
- `apps/bees/src/net.c` — `net_unpickle()`, `net_detect_legacy_format()`
- `apps/bees/src/op.h` — `op_id_t` enum
- `apps/bees/src/op.c` — `op_registry[]`
- `apps/bees/src/OPERATOR_ID_MAPPING.h` — ID mapping table
- `apps/bees/src/OPERATOR_OUTPUT_CHANGES.h` — output change table

### Migration docs
- `development/docs/scene-migration/SCENE_MIGRATION_STRATEGY.md`
- `development/docs/scene-migration/OPERATOR_ID_MAPPING_ANALYSIS.md`
- `development/docs/scene-migration/OPERATOR_OUTPUT_ANALYSIS_RESULTS.md`
- `development/docs/scene-migration/OPERATOR_OUTPUT_ANALYSIS_SUMMARY.md`
- `development/docs/scene-migration/OPERATOR_OUTPUT_CHANGES_TODO.md`
- `development/docs/scene-migration/SCENE_MIGRATION_PHASE1_COMPLETE.md`

### Test scenes
- 0.7.1: `utils/release/scenes-0.7.1/{default,life,space,stepwaves,crickets}.scn`
- 0.8.x: `utils/release/scenes/{Aiecho,Sniarg_1a}.scn`

### Git history
- `be4af186` — Scene conversion: initial implementation (stub)
- `9ace6c89` — Fix build system and implement scene conversion stub
- `c12e7055` — Scene migration analysis complete: operator ID and output mappings
- `5296083c` — Phase 2: scene migration tests + USB simulation layer