# Scene Converter Feasibility: Expanding 0.7.1 → 0.8.x Operator State

## Status

**Done.** The standalone Python converter now expands operator state bytes from 0.7.1 sizes to 0.8.x sizes. It was tested on the three 0.7.1 release scenes and produces files that remain exactly 262,200 bytes.

## Root cause

The original converter only remapped output-node indices for operators that gained a dummy output in 0.8.x. It copied operator state bytes unchanged. However, several operators grew their pickled state between 0.7.1 and 0.8.x (LED buffers, larger pattern structs, new inputs). When 0.8.x firmware unpickles a scene, each operator's `unpickle` reads the new, larger byte count. If the file still contains the old, smaller state, the read crosses into the next operator / input node / output node region and corrupts the network layout. This is why connections appeared to vanish or connect to wrong inputs.

## Fix

`/Users/brettgershon/.openclaw/workspace/projects/aleph/tools/scene_converter.py` now:

1. Walks the 0.7.1 operator region using the known 0.7.1 state sizes.
2. For each operator, copies the old state bytes into a new 0.8.x-sized region and zero-pads the remainder. New fields are therefore initialized to 0, which the 0.8.x unpickle functions tolerate (LED buffers and scratch arrays are overwritten on use).
3. Rewrites the fixed-size output-node array, inserting dummy `-1` slots for operators that gained an output in 0.8.x and shifting later connections.
4. Copies the input-node region and the params/presets region to their new offsets.
5. Trims or zero-pads the rebuilt pickle to exactly `SCENE_PICKLE_SIZE` (262,144 bytes), so the full scene file stays 262,200 bytes.

## Operator state-size table

| ID | Operator | 0.7.1 size (bytes) | 0.8.x size (bytes) | Why it changed |
|----|----------|-------------------:|-------------------:|----------------|
| 5  | eOpMonomeGridClassic | 6  | 262 | Added 256-byte LED buffer |
| 16 | eOpRandom            | 6  | 8   | Added `seed` input |
| 24 | eOpLifeClassic       | 12 | 268 | Added `lifenow[256]` LED/state buffer |
| 34 | eOpStep              | 4  | 336 | Added step/loop state + 256-byte LED buffer |
| 36 | eOpCascades          | 4  | 60  | Added positions/points/rules state |
| 40 | eOpWW                | 4  | 3980| Added `whale_set` (994 × 4-byte words) |
| 55 | eOpMonomeGridRaw     | 6  | 262 | Added 256-byte LED buffer |
| 58 | eOpKria              | 8  | 4920| Added `kria_set` (4,912 bytes) |

Other operators keep their 0.7.1 sizes because their current `pickle` functions write the same number of bytes they did in 0.7.1. The old in-firmware converter intentionally left `Random` untouched because `net_detect_legacy_format()` handles it at load time; the standalone converter pre-expands it anyway so the resulting file is fully 0.8.x-native.

## Test results

```bash
python3 /Users/brettgershon/.openclaw/workspace/projects/aleph/tools/scene_converter.py \
  /Users/brettgershon/aleph/utils/release/scenes-0.7.1/life.scn \
  /Users/brettgershon/aleph/utils/release/scenes-0.7.1/life_v08.scn

python3 /Users/brettgershon/.openclaw/workspace/projects/aleph/tools/scene_converter.py \
  /Users/brettgershon/aleph/utils/release/scenes-0.7.1/stepwaves.scn \
  /Users/brettgershon/aleph/utils/release/scenes-0.7.1/stepwaves_v08.scn

python3 /Users/brettgershon/.openclaw/workspace/projects/aleph/tools/scene_converter.py \
  /Users/brettgershon/aleph/utils/release/scenes-0.7.1/mpdrumssss.scn \
  /Users/brettgershon/aleph/utils/release/scenes-0.7.1/mpdrumssss_v08.scn
```

| Scene | Expansion observed | Dummy outputs inserted | Output file size |
|-------|--------------------|------------------------|------------------|
| `life.scn` | eOpLifeClassic 12 → 268 bytes | 1 (eOpBignum gained an output) | 262,200 |
| `stepwaves.scn` | eOpStep 4 → 336 bytes | 0 | 262,200 |
| `mpdrumssss.scn` | eOpCascades 4 → 60 bytes | 1 (eOpBars gained an output) | 262,200 |

In each case:

- `num_ops` is preserved.
- `num_params` is preserved.
- Output indices for connections after any dummy-output insertion are shifted by exactly the number of inserted dummy slots.
- The Bees version header is updated to `(0, 8, 1)`.
- The pickle blob remains 262,144 bytes.

## Caveats

1. **Fixed pickle size.** State expansion pushes the input-node, output-node, and params/presets regions later in the pickle. The trailing `0xDEADBEEF` fill (or unused preset space) is what gets trimmed. If a 0.7.1 scene happened to serialize params/presets all the way to byte 262,143, expansion would truncate real data. The three release scenes do not hit this limit.
2. **New fields are zeroed.** This is safe for LED buffers and rule arrays, but any operator whose new fields contain non-trivial defaults would load with zero defaults instead. None of the expanded operators appear to require non-zero defaults for correct basic operation.
3. **Kria is included but untested.** No 0.7.1 release scene contains `eOpKria`. Its 0.8.x size was computed from the struct layout in `op_kria.h` and should be verified against an actual Kria scene before relying on it.
4. **Not a firmware change.** This tool only produces files; it does not modify `~/aleph` firmware source.

## Files changed

- `/Users/brettgershon/.openclaw/workspace/projects/aleph/tools/scene_converter.py`
- `/Users/brettgershon/.openclaw/workspace/projects/aleph/.context/scene-converter-feasibility.md` (this document)
