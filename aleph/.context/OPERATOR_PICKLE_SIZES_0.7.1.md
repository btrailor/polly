# Aleph Bees 0.7.1 Operator Pickle State Sizes
**Generated:** 2026-07-28
**Source tag:** `bees-0.7.1` (`656636c788a99ce41d18dd7a4a7c06c5a52cb071`)
**Comparison branch:** `develop` (`e914a0c8f70553bc69d86ced312c127738ad04ed`)

## Key findings
- All 0.7.1 operator state is serialized with the `pickle_io` macro, which maps to `pickle_16((u16)src, dst)` and therefore writes **2 bytes per call**.
- `io_t` is defined as `s16` in `apps/bees/src/op_math.h`.
- No 0.7.1 operator uses `pickle_32`, `pickle_f`, `memcpy`, or loop-based serialization in its `pickle()` function.
- Four 0.7.1 operators have **no active pickle function** and therefore contribute **0 bytes** of state: `eOpGate`, `eOpPreset`, `eOpSplit`, `eOpTimer`, and `eOpSplit4`.
  - `eOpGate` is the special case: it never assigns `op->super.pickle`, so `net_pickle()` skips it entirely.
  - The other four assign a pickle function but the body writes nothing.
- `eOpRandom` changed from 6 bytes to 8 bytes in develop (added `seed` input).
- `eOpGate`, `eOpMidiOutNote`, and `eOpMidiOutCC` grew pickle state in develop.
- `op_monome_grid_raw.c`, `op_step.c`, `op_cascades.c`, and `op_ww.c` became **variable-length** in develop due to struct-dump loops and/or LED-buffer serialization.

## Size table

| ID | Name | File | 0.7.1 bytes | How computed (0.7.1) | develop bytes | How computed (develop) | Notes |
|----|------|------|-------------|----------------------|---------------|------------------------|-------|
| 0 | eOpSwitch | `op_sw.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 1 | eOpEnc | `op_enc.c` | 10 | pickle_io×5 (2 bytes each) | 10 | pickle_io×5 (2 bytes each) | — |
| 2 | eOpAdd | `op_add.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 3 | eOpMul | `op_mul.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 4 | eOpGate | `op_gate.c` | 0 | no state written (empty pickle) | 6 | pickle_io×3 (2 bytes each) | 0.7.1: no pickle assigned (0 bytes); gained state in develop (6 bytes) |
| 5 | eOpMonomeGridRaw | `op_monome_grid_raw.c` | 6 | pickle_io×3 (2 bytes each) | variable | pickle_io×3 (2 bytes each) + for loop×1 (variable) | develop: 3 pickle_io (focus/x/y) + 256 LED bytes = 6 + 256 = 262 bytes (MONOME_MAX_LED_BYTES=256); develop ID mapping drift: 0.7.1 ID 5 = GRID (old raw); develop ID 5 = eOpMonomeGridClassic (in op_monome_grid_classic.c), while op_monome_grid_raw.c is now a different operator |
| 6 | eOpMidiNote | `op_midi_note.c` | 2 | pickle_io×1 (2 bytes each) | 2 | pickle_io×1 (2 bytes each) | — |
| 7 | eOpAdc | `op_adc.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 8 | eOpMetro | `op_metro.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 9 | eOpPreset | `op_preset.c` | 0 | no state written (empty pickle) | 0 | no state written (empty pickle) | — |
| 10 | eOpTog | `op_tog.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 11 | eOpAccum | `op_accum.c` | 8 | pickle_io×4 (2 bytes each) | 8 | pickle_io×4 (2 bytes each) | — |
| 12 | eOpSplit | `op_split.c` | 0 | no state written (empty pickle) | 0 | no state written (empty pickle) | — |
| 13 | eOpDiv | `op_div.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 14 | eOpSub | `op_sub.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 15 | eOpTimer | `op_timer.c` | 0 | no state written (empty pickle) | 0 | no state written (empty pickle) | — |
| 16 | eOpRandom | `op_random.c` | 6 | pickle_io×3 (2 bytes each) | 8 | pickle_io×4 (2 bytes each) | size changed 6→8 |
| 17 | eOpList8 | `op_list8.c` | 18 | pickle_io×9 (2 bytes each) | 18 | pickle_io×9 (2 bytes each) | — |
| 18 | eOpThresh | `op_thresh.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 19 | eOpMod | `op_mod.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 20 | eOpBits | `op_bits.c` | 18 | pickle_io×9 (2 bytes each) | 18 | pickle_io×9 (2 bytes each) | — |
| 21 | eOpIs | `op_is.c` | 8 | pickle_io×4 (2 bytes each) | 8 | pickle_io×4 (2 bytes each) | — |
| 22 | eOpLogic | `op_logic.c` | 10 | pickle_io×5 (2 bytes each) | 10 | pickle_io×5 (2 bytes each) | — |
| 23 | eOpList2 | `op_list2.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 24 | eOpLife | `op_life.c` | 12 | pickle_io×6 (2 bytes each) | 12 | pickle_io×6 (2 bytes each) | — |
| 25 | eOpHistory | `op_history.c` | 2 | pickle_io×1 (2 bytes each) | 2 | pickle_io×1 (2 bytes each) | — |
| 26 | eOpBignum | `op_bignum.c` | 10 | pickle_io×5 (2 bytes each) | 10 | pickle_io×5 (2 bytes each) | — |
| 27 | eOpScreen | `op_screen.c` | 12 | pickle_io×6 (2 bytes each) | 12 | pickle_io×6 (2 bytes each) | — |
| 28 | eOpSplit4 | `op_split4.c` | 0 | no state written (empty pickle) | 0 | no state written (empty pickle) | — |
| 29 | eOpDelay | `op_delay.c` | 2 | pickle_io×1 (2 bytes each) | 2 | pickle_io×1 (2 bytes each) | — |
| 30 | eOpRoute | `op_route.c` | 2 | pickle_io×1 (2 bytes each) | 2 | pickle_io×1 (2 bytes each) | — |
| 31 | eOpMidiCC | `op_midi_cc.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 32 | eOpMidiOutNote | `op_midi_out_note.c` | 2 | pickle_io×1 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | size changed 2→6 |
| 33 | eOpList16 | `op_list16.c` | 34 | pickle_io×17 (2 bytes each) | 34 | pickle_io×17 (2 bytes each) | — |
| 34 | eOpStep | `op_step.c` | 4 | pickle_io×2 (2 bytes each) | variable | pickle_io×2 (2 bytes each) + pickle_32×1 (4 bytes each) + for loop×1 (variable) + while loop×1 (variable) | develop: 2 pickle_io + 19×u32 struct dump + 256 LED bytes = 4 + 76 + 256 = 336 bytes |
| 35 | eOpRoute8 | `op_route8.c` | 2 | pickle_io×1 (2 bytes each) | 2 | pickle_io×1 (2 bytes each) | — |
| 36 | eOpCascades | `op_cascades.c` | 4 | pickle_io×2 (2 bytes each) | variable | pickle_io×2 (2 bytes each) + pickle_32×1 (4 bytes each) + while loop×1 (variable) | develop: 2 pickle_io + 14×u32 struct dump = 4 + 56 = 60 bytes |
| 37 | eOpBars | `op_bars.c` | 14 | pickle_io×7 (2 bytes each) | 14 | pickle_io×7 (2 bytes each) | — |
| 38 | eOpSerial | `op_serial.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 39 | eOpHid | `op_hid_word.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 40 | eOpWW | `op_ww.c` | 4 | pickle_io×2 (2 bytes each) | variable | pickle_io×2 (2 bytes each) + pickle_32×1 (4 bytes each) + while loop×1 (variable) | develop: 2 pickle_io + 994×u32 (whale_set 3976 bytes) = 4 + 3976 = 3980 bytes |
| 41 | eOpMonomeArc | `op_monome_arc.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 42 | eOpFade | `op_fade.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 43 | eOpDivr | `op_divr.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 44 | eOpShl | `op_shl.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 45 | eOpShr | `op_shr.c` | 6 | pickle_io×3 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | — |
| 46 | eOpChange | `op_change.c` | 4 | pickle_io×2 (2 bytes each) | 4 | pickle_io×2 (2 bytes each) | — |
| 47 | eOpRoute16 | `op_route16.c` | 2 | pickle_io×1 (2 bytes each) | 2 | pickle_io×1 (2 bytes each) | — |
| 48 | eOpBars8 | `op_bars8.c` | 22 | pickle_io×11 (2 bytes each) | 22 | pickle_io×11 (2 bytes each) | — |
| 49 | eOpMidiOutCC | `op_midi_out_cc.c` | 4 | pickle_io×2 (2 bytes each) | 6 | pickle_io×3 (2 bytes each) | size changed 4→6 |

## Cross-validation against `life.scn`

The operator region of `utils/release/scenes-0.7.1/life.scn` was walked using the 0.7.1 size table above.

- Operator count at file offset `0x70`: **20**
- Operators consume file bytes `0x74`–`0x144` = **208 bytes** total.
- The next region (input nodes) starts at `0x144`, exactly as expected.
- All 20 operator IDs are in the valid 0–49 range.
- `NET_INS_MAX` = 256 and `NET_OUTS_MAX` = 256; each I/O node is 4 bytes, so the I/O region is 2048 bytes (`0x144`–`0x944`).
- The parameter-count u32 at `0x944` reads **74** (`0x4a`), which is consistent with the expected layout.

| Op index | ID | Name | 0.7.1 state bytes | Offset in file |
|----------|----|------|-------------------|----------------|
| 0 | 1 | eOpEnc | 10 | 0x74 |
| 1 | 1 | eOpEnc | 10 | 0x82 |
| 2 | 1 | eOpEnc | 10 | 0x90 |
| 3 | 1 | eOpEnc | 10 | 0x9e |
| 4 | 0 | eOpSwitch | 6 | 0xac |
| 5 | 0 | eOpSwitch | 6 | 0xb6 |
| 6 | 0 | eOpSwitch | 6 | 0xc0 |
| 7 | 0 | eOpSwitch | 6 | 0xca |
| 8 | 0 | eOpSwitch | 6 | 0xd4 |
| 9 | 0 | eOpSwitch | 6 | 0xde |
| 10 | 7 | eOpAdc | 6 | 0xe8 |
| 11 | 9 | eOpPreset | 0 | 0xf2 |
| 12 | 24 | eOpLife | 12 | 0xf6 |
| 13 | 8 | eOpMetro | 6 | 0x106 |
| 14 | 3 | eOpMul | 6 | 0x110 |
| 15 | 3 | eOpMul | 6 | 0x11a |
| 16 | 12 | eOpSplit | 0 | 0x124 |
| 17 | 2 | eOpAdd | 6 | 0x128 |
| 18 | 26 | eOpBignum | 10 | 0x132 |
| 19 | 12 | eOpSplit | 0 | 0x140 |

## Important caveats

1. The `develop` values above were read from the **same filenames** used in 0.7.1, per the task instructions. Because the operator enum was reordered, some files now implement a different logical operator (most importantly `op_monome_grid_raw.c`). For legacy-scene conversion you must follow the **0.7.1 enum IDs**, not the modern enum IDs.
2. All fixed sizes assume the `pickle_io`/`pickle_16`/`pickle_32` helpers write exactly the documented byte counts. No padding or alignment beyond the helpers themselves is performed by the operator pickle functions.
3. `eOpGate` in 0.7.1 has **no** `.pickle` assignment, so `net_pickle()` simply skips it. Its state size is **0 bytes**, even though its struct has fields (`val`, `gate`, `store`).
4. Develop variable sizes for grid-based operators depend on `MONOME_MAX_LED_BYTES` (256) and the exact struct layouts of `op_step_t`, `op_cascades_t`, and `op_ww_t`. Any future struct change would invalidate the computed maximum.

