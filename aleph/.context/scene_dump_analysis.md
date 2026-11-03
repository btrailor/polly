# 0.7.1 Scene Dump Analysis

## Source
- Captured: 2026-07-31 using diag-0.7.1-scene-dump firmware
- File 1: ~/scene_dump.txt (8254 lines, 555KB) — first capture, 8 dumps
- File 2: ~/scene_dump2.txt (9949 lines, 605KB) — second capture with full 256-entry arrays, 9 dumps
- Branch: diag-0.7.1-scene-dump (based on bees-0.7.1 tag)

## Key Finding

**NO scene contains a GRID op (type=5).** Confirmed across all dumps in
both captures. The grid op was never saved in 0.7.1 scene pickles.

In 0.7.1, the grid op was created at runtime via `op_mgrid_raw_init`
which unconditionally calls `net_monome_set_focus`. It existed at runtime
but was never serialized to scene files.

## Orphaned Connections

Every scene has orphaned output targets — output nodes pointing to
input indices beyond `numIns`. These appear to be stale connections
from ops that were deleted before the scene was saved.

### Orphaned targets by scene (from first capture):

**Scene 1**: numOps=15, numIns=39 → Orphaned: 120, 74, 137, 59, 58, 119
**Scene 2**: numOps=13, numIns=38 → Orphaned: 87
**Scene 3**: numOps=24, numIns=64 → Orphaned: 162, 145, 99, 126, 125, 123, 124
**Scene 5**: numOps=15, numIns=37 → Orphaned: 74, 100, 117, 117, 135, 64, 65
**Scene 6**: numOps=14, numIns=39 → Orphaned: 120, 75, 128, 129
**Scene 7 (life.scn)**: numOps=20, numIns=61 → Orphaned: 134, 133, 126, 116, 111
**Scene 8**: numOps=12, numIns=33 → No orphaned targets

## DEFINITIVE FINDING: No Grid Op Was Ever Saved

The full 256-entry dump (second capture) confirms: there are NO ghost
input nodes beyond `numIns`. The ALL INPUT NODES section stops at the
last valid op's inputs. No input nodes exist at indices 111, 116, 126,
133, 134 — they all have `opIdx = -1` (empty/uninitialized).

The orphaned output targets are NOT ghost grid op connections. They
are stale connections from ops that were deleted before the scene was
saved. 0.7.1 pickles ALL 256 output nodes, and when an op is deleted,
its outputs' targets are NOT cleared to -1.

The orphaned outputs in life.scn come from:
- Out[2] (ENC VAL) → 134 — stale, from a deleted op
- Out[6] (ENC VAL) → 133 — stale, from a deleted op
- Out[23] (MUL VAL) → 126 — stale, from a deleted op
- Out[24] (Y A) → 116 — stale, from a deleted op
- Out[25] (Y B) → 111 — stale, from a deleted op

None are grid op outputs (which would be named COL, ROW, VAL with
opIdx pointing to the grid op).

### Why the orphaned targets exist

0.7.1 pickles ALL 256 output nodes (`for(i=0; i < NET_OUTS_MAX; ++i)`),
not just the active ones. Each output node stores only a `target` (s16).
When an op is deleted, its outputs' targets retain stale values pointing
to the (now also empty) input indices of the deleted op.

The 0.7.1 `onode_unpickle` reads only the `target` field. `opIdx` and
`opOutIdx` are reconstructed from the operator list when ops are created
via `net_add_op`.

## System Ops (present in all scenes)
Ops 0-3: ENC (type=1), 4 inputs/2 outputs each
Ops 4-9: SW (type=0), 2 inputs/1 output each
Op 10: ADC/CV-IN (type=7), 3 inputs/4 outputs
Op 11: PRESET (type=9), 2 inputs/0 outputs
Total system ops: 12

## Conclusion

The 0.7.1 grid op was a runtime-only construct. Users who wanted grid
functionality would add a GRID op manually and wire its outputs. If
they saved the scene with the grid op included, it would be in the
pickle. The scenes in the 0.7.1 release (scenes-0.7.1/) simply don't
have a grid op saved — they were created without one.

### What this means for 0.8.x conversion

1. Our Bug 9 fix (adding a default grid op after scene load) is the
   correct approach — it matches 0.7.1 runtime behavior where the grid
   op always existed.
2. The grid op's outputs won't be connected because they never were
   in the scene file. Users need to manually wire them, exactly as
   they would have in 0.7.1.
3. The orphaned output targets should be cleaned up (set to -1) during
   conversion to avoid confusion.
4. The `event queue full` messages in the serial output are from the
   0.7.1 firmware's debug output — not related to our changes.

## Next Steps

1. Keep the Bug 9 fix (add grid op after scene load for pre-0.8 scenes)
2. Add cleanup of orphaned output targets during conversion
3. Document that users need to manually wire grid outputs (this is
   correct 0.7.1 behavior)
4. Switch back to develop branch and continue with any remaining fixes
5. Consider the grid connection issue RESOLVED — the behavior matches 0.7.1