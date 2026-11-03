# Connection Failure Investigation — `stepwaves_v08.scn` on v0.8.1 Firmware

> Date: 2026-08-02  
> Investigating: `/Users/brettgershon/aleph` (NOT `~/aleph-repo`)  
> Scene files: `utils/release/scenes-0.7.1/stepwaves.scn`, `utils/release/scenes-0.7.1/stepwaves_v08.scn`, `utils/release/scenes/Aiecho.scn`

## TL;DR

**The output-node array format is NOT the problem.** `onode_t.target` is stored as a 4-byte signed value in the scene pickle by both 0.7.1 and 0.8.x firmware. Our Python converter correctly preserves that layout, and a native 0.8 scene uses the same 4-byte output-node entries.

**The real cause of the zero-output-connections failure is a pickle-size mismatch for `eOpStep` (ID 34).**

- 0.7.1 `op_step_pickle` writes only **4 bytes** (`focus` + `size`, two `io_t` values).
- Current v0.8.1 `op_step_pickle`/`op_step_unpickle` write/read **336 bytes**: `focus` + `size` + internal step state (76 bytes via `u32` walk) + 256-byte LED buffer.
- The converted `stepwaves_v08.scn` still contains the original 4-byte Step state. When v0.8.1 firmware loads it, `op_step_unpickle` consumes 332 extra bytes from the pickle stream. That misaligns every operator, input node, output node, and parameter that follows Step.
- The result is what Brett observed: the Step operator appears (it was already created before its state was read), grid focus can still be restored because the first two bytes are the focus field, but **all subsequent network data is garbage, so output connections are gone**.

This also explains why the earlier in-firmware conversion had the same symptom: the conversion logic only remapped the output-node array for the six operators that gained dummy outputs; it never expanded the Step operator state from 4 bytes to 336 bytes.

---

## 1. Scene file layout is the same in all files

All three scene files are exactly **262200 bytes**:

```
262200  utils/release/scenes-0.7.1/stepwaves.scn
262200  utils/release/scenes-0.7.1/stepwaves_v08.scn
262200  utils/release/scenes/Aiecho.scn
```

That size equals `56 bytes (sceneDesc_t) + 0x40000 (SCENE_PICKLE_SIZE)`.

The on-card file contains the scene descriptor once, then the pickle blob. The network pickle starts at **offset `0x70`** in the file, after a 56-byte on-disk header that includes a second copy of scene/module/version metadata.

### Header comparison (first 0x70 bytes)

| Offset | `stepwaves.scn` | `stepwaves_v08.scn` | `Aiecho.scn` |
|---|---|---|---|
| `0x00` scene name | `stepwaves` | `stepwaves` | `Aiecho7` |
| `0x18` module name | `aleph-waves.ldr` | `aleph-waves.ldr` | `lines` |
| `0x30` version area | `40 06 51 03 00 05 00 00` (0.7.x: maj=0, min=5) | same as original, then rewritten to `08 00 01 00` by converter | `00 00 00 00 00 08 00 01` (0.8.1) |
| `0x40` second name copy | `stepwaves` | `stepwaves` | `Aiecho7` |
| `0x58` second module copy | `aleph-waves.ldr` | `aleph-waves.ldr` | `lines` |
| `0x70` `numOps` | `23` | `23` | `49` |

The converted file's only intentional header change is the Bees version marker at the version bytes (from 0.7.x to 0.8.1). Otherwise the header structure matches.

---

## 2. Output-node array format

### 2.1 Source code

`apps/bees/src/net_protected.h`:

```c
typedef struct _onode {
  u8 opOutIdx;
  s16 target;
  s32 opIdx;
} onode_t;
```

The **runtime** struct uses `s16 target`, but the **pickle** code in `apps/bees/src/net.c` stores/loads it as a 4-byte value:

```c
static u8* onode_pickle(onode_t* out, u8* dst) {
  dst = pickle_32((u32)(out->target), dst);
  return dst;
}

static const u8* onode_unpickle(const u8* src, onode_t* out) {
  u32 v32;
  src = unpickle_32(src, &v32);
  out->target = (s16)v32;
  ...
}
```

`pickle_32` / `unpickle_32` are 4-byte little-endian functions in `apps/bees/src/pickle.c`.

**Conclusion:** every output-node entry is **4 bytes** in the scene file, regardless of the in-memory `s16`. Our converter's use of `<i` (signed 32-bit) for each target is correct.

### 2.2 Raw output-node region comparison

For the converted `stepwaves_v08.scn`, the output-node region is at pickle offset `0x51c` and its first 64 entries are identical to the original 0.7.1 `stepwaves.scn`:

```
out   0 -> in  37
out   2 -> in 124
out   4 -> in  55
out   6 -> in  54
out   8 -> in  56
out   9 -> in  56
out  10 -> in  56
out  11 -> in  56
out  21 -> in  58
out  22 -> in  39
out  24 -> in  42
out  26 -> in  35
out  27 -> in  45
out  28 -> in  48
out  29 -> in 134
out  30 -> in 133
out  31 -> in  43
out  32 -> in  51
out  33 -> in  40
out  34 -> in  64
out  35 -> in  63
out  37 -> in  31
out  38 -> in 128
```

The converter did not need to shift any outputs because `stepwaves.scn` does not contain the six operators that gained dummy outputs in 0.8.x (Bignum, Screen, MidiOutNote, Bars, Bars8, MidiOutCC). The output-node content is byte-identical between original and converted.

`diff` of our converter's output against the existing `stepwaves_v08.scn` shows **zero differing bytes**, confirming the converter reproduces that file exactly.

### 2.3 Native 0.8 scene (`Aiecho.scn`)

`Aiecho.scn` is a genuine native 0.8 scene. It includes a 0.8-only operator (`eOpLinlin`, ID 64) and cannot be parsed with the 0.7.1 operator state-size table — the table goes off the rails after a few operators. This confirms it was written by 0.8.x firmware and uses the same 4-byte output-node entries; only the operator-region sizes differ because of 0.8-only operators and state-format changes.

---

## 3. Why connections are missing: `eOpStep` pickle-size explosion

### 3.1 0.7.1 firmware wrote only 4 bytes for Step

At tag `bees-0.7.1` (commit `13687c17`), `apps/bees/src/ops/op_step.c` was:

```c
u8* op_step_pickle(op_step_t* mgrid, u8* dst) {
  dst = pickle_io(mgrid->focus, dst);
  dst = pickle_io(mgrid->size, dst);
  /// no state...???
  return dst;
}
```

`pickle_io` is a 2-byte `pickle_16` macro. Total Step state size in 0.7.1 scenes: **4 bytes**.

This is exactly what `utils/release/scenes-0.7.1/stepwaves.scn` contains for its Step operator at index 12.

### 3.2 Current v0.8.1 firmware expects 336 bytes for Step

In current `apps/bees/src/ops/op_step.c` (and in `archive/cdc-grid-on-0.8.1`):

```c
u8* op_step_pickle(op_step_t* mgrid, u8* dst) {
  dst = pickle_io(mgrid->focus, dst);          // 2 bytes
  dst = pickle_io(mgrid->size, dst);           // 2 bytes
  u32 *step_state = (u32*)&mgrid->s_start;
  while ((u8*)step_state <= (u8*) &(mgrid->steps[3][15])) {
    dst = pickle_32(*step_state, dst);         // 19 iterations = 76 bytes
    step_state +=1;
  }
  int i;
  for (i=0; i < 256; i++) {
    *dst = mgrid->monome.opLedBuffer[i];       // 256 bytes
    dst++;
  }
  return dst;
}
```

Total: **2 + 2 + 76 + 256 = 336 bytes**.

The LED-buffer pickle was introduced by commit `fc0c7523 pickle ledBuffers in op_step`. That commit is present in both `archive/cdc-grid-on-0.8.1` and the current `develop` branch.

### 3.3 What happens when v0.8.1 loads the converted scene

`stepwaves_v08.scn` still stores Step state as 4 bytes. The firmware:

1. Reads `numOps = 23` at `0x70`.
2. Creates operators in order: ENC, ENC, ENC, ENC, SW×6, ADC, PRESET, **STEP**, METRO, ADD×2, MUL×2, ADD, SPLIT×2, THRESH, MUL.
3. When it reaches Step at pickle offset `0xbe`, it reads 4 bytes of real Step state (`focus`, `size`) and then **332 extra bytes** from the pickle stream as state/LED-buffer data.
4. Those 332 bytes include the next operators: METRO (6 bytes), ADD (6), ADD (6), MUL (6), MUL (6), ADD (6), SPLIT (0), SPLIT (0), THRESH (4), MUL (6) — total 40 bytes — plus the first 292 bytes of the **input-node region**.
5. After "unpickling" Step, the firmware thinks the next operator starts at pickle offset `0x212`, which is inside the input-node zeros. It reads garbage operator IDs (mostly `0` = SW) to satisfy the remaining `numOps` count.
6. The operator list ends at the wrong offset (`~0x276` instead of `0x11c`), so the firmware reads input nodes, output nodes, parameters, and presets from completely wrong locations.
7. The output-node region it reads is therefore garbage, and effectively **no valid output connections** are restored.

### 3.4 Why grid focus still works

- `op_step_init` sets `op->monome.focus = &(op->focus)` and **does not** call `net_monome_set_focus` while `recallingScene == 1`.
- `op_step_unpickle` reads `focus` as its first 2 bytes. In the 0.7.1 scene, that focus value is non-zero (the scene had grid focus enabled).
- `op_step_unpickle` then calls `net_monome_set_focus(&(mgrid->monome), 1)` if `focus > 0`, even though the rest of the state read is garbage.
- So the grid gets focus, but the network around Step is destroyed.

This matches Brett's report exactly: **operators present, grid focus works, zero output connections**.

---

## 4. Other operator state-size changes

The only operator present in `stepwaves.scn` whose pickle size changed is **Step**. However, the broader 0.7.1 → 0.8.x transition has other pickle mismatches that any robust converter must handle. From prior notes in `.context/conversion-bug-full-scope.md`:

| Op | 0.7.1 pickle size | 0.8.x unpickle reads | Overshoot |
|---|---|---|---|
| `eOpStep` | 4 bytes | 336 bytes | 332 bytes |
| `eOpLifeClassic` | ~24 bytes | ~280 bytes | ~256 bytes (LED buffer) |
| `eOpRandom` | 6 bytes | 8 bytes | 2 bytes (new SEED input) |

`stepwaves.scn` contains none of the other affected grid ops, so padding Step alone is sufficient for this scene. A general fix must handle all of them.

---

## 5. Recommendations

### Immediate: fix the Python converter for Step (and other state-mismatched ops)

The converter must rewrite operator state bytes when a 0.7.1 operator's pickle size differs from the current 0.8.x expectation. For Step:

1. Read the old 4 bytes: `focus` (2 bytes) + `size` (2 bytes).
2. Write the new 336-byte state:
   - `focus` and `size` from the old pickle.
   - Internal step state (`s_start` … `steps[3][15]`) can be defaulted to zeros or sensible defaults (size-based start/end values).
   - 256-byte LED buffer initialized to zeros.

For `eOpLifeClassic`, similar expansion is needed.

For `eOpRandom`, expand from 6 to 8 bytes by inserting a default SEED value.

### Firmware side

The reverted in-firmware conversion logic (`scene_convert.c`) had the same omission: it remapped output-node indices but did not expand operator state sizes. If that logic is restored, it must include a per-operator state-size mapping and padding step, not just the dummy-output insertion.

### Regression test

Create a test that parses a converted scene with current firmware state sizes and verifies:

1. `numOps` operators are parsed and the parser ends exactly at the input-node region.
2. All 256 input nodes and all 256 output nodes are read from the expected offsets.
3. The output-node targets match the original 0.7.1 connections (after any required output-index shift).
4. `numParams` is read from the expected offset and parameter parsing succeeds.

This test would have caught the Step misalignment immediately.

---

## 6. Summary

| Question | Answer |
|---|---|
| Is the output-node array `s16` vs `s32`? | Runtime struct uses `s16`, but file format uses 4 bytes per target. **Not the cause.** |
| Does the converter write the same output-node layout as native 0.8? | Yes. Byte-identical for `stepwaves_v08.scn` and correct 4-byte entries. |
| Why are there zero output connections? | `op_step_unpickle` in v0.8.1 reads 336 bytes, but the converted scene only provides 4 bytes of Step state. The extra 332 bytes are stolen from later operators and the input/output node regions, misaligning the whole network. |
| Why does grid focus still work? | The first 2 bytes of Step state are `focus`, which is non-zero in the original scene, so `op_step_unpickle` restores monome focus before the corruption fully manifests. |
| What must the converter do? | Pad/expand operator state for all ops whose 0.8.x pickle size exceeds their 0.7.1 size. For `stepwaves.scn`, the critical one is `eOpStep` (4 → 336 bytes). |

---

*Investigation performed on `/Users/brettgershon/aleph` at commit `34b2f749` (current `develop` after scene-conversion revert) and cross-checked against `archive/cdc-grid-on-0.8.1` and tag `bees-0.7.1`.*
