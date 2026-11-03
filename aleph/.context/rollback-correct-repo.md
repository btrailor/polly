# Scene Conversion Rollback — Correct Repo (`~/aleph`)

**Date:** 2026-08-02  
**Agent:** main subagent  
**Repo:** `/Users/brettgershon/aleph`  
**Branch:** `develop`

## Goal
Roll back all scene-conversion / 0.7.1 migration logic from `~/aleph` and produce a clean, freshly-built v0.8.1 firmware that still has CDC grid support.

## What was rolled back

The scene-conversion code entered `develop` across several commits:

| Commit | Summary |
|--------|---------|
| `07d8be55` | fix(scene): restore pre-0.8 grid focus to Life/Cascades, remove generic GRID fallback |
| `3d63c7ad` | fix: 0.7.1 scene conversion — Bugs 1-9 (alloc_mem hang, grid op, pickle mismatch) |
| `12b2d450` | fix: move scene_convert call site to after module name/version |
| `be4af186` | Scene conversion: initial implementation (stub) |
| `9ace6c89` | Fix build system and implement scene conversion stub |
| `c12e7055` | Scene migration analysis complete: operator ID and output mappings |

Because the conversion plumbing was introduced before the CDC-grid merge (`6ac949b2`) and already wired into `scene.c`, a simple reset to `e914a0c8` (the commit immediately after the CDC merge and event-name alignment) was used as the clean baseline, then manual cleanup removed the remaining scene-conversion hooks.

## Commits made

1. `fdb01128` — **Re-pin libavr32 to 162b653 for serial event names**  
   `git reset --hard e914a0c8` reset the submodule pointer to `b37dc3f`; this commit restores the desired `162b653` pin.

2. `34b2f749` — **Revert scene-conversion logic from develop**  
   Removes:
   - `apps/bees/src/scene_convert.c`
   - `apps/bees/src/scene_convert.h`
   - `apps/bees/src/scene_convert.c.bak`
   - `apps/bees/src/OPERATOR_ID_MAPPING.h`
   - `apps/bees/src/OPERATOR_OUTPUT_CHANGES.h`
   - `needsConnectionRemapping` flag and `scene_convert` call site from `scene.c` / `scene.h`
   - legacy Random format detection (`net_detect_legacy_format`, `legacyRandomFormat`) from `net.c` / `net_protected.h`
   - conditional legacy unpickle in `ops/op_random.c`
   - `scene_convert.c` from `apps/bees/config.mk`

## Files removed

- `apps/bees/src/OPERATOR_ID_MAPPING.h`
- `apps/bees/src/OPERATOR_OUTPUT_CHANGES.h`
- `apps/bees/src/scene_convert.c`
- `apps/bees/src/scene_convert.c.bak`
- `apps/bees/src/scene_convert.h`

## Files modified

- `apps/bees/config.mk` — removed `scene_convert.c` from `CSRCS`
- `apps/bees/src/scene.c` — removed `scene_convert.h` include, `needsConnectionRemapping` var, and conversion block in `scene_read_buf()`
- `apps/bees/src/scene.h` — removed `needsConnectionRemapping` extern
- `apps/bees/src/net.c` — removed legacy Random probe and scene-conversion skip logic
- `apps/bees/src/net_protected.h` — removed `legacyRandomFormat` extern
- `apps/bees/src/ops/op_random.c` — always uses standard `op_random_unpickle`

## Verification

```bash
cd /Users/brettgershon/aleph
grep -rn "scene_convert\|needsConnectionRemapping\|OPERATOR_ID_MAPPING\|OPERATOR_OUTPUT_CHANGES" apps/bees/src/ apps/bees/config.mk
# (no output)

git submodule status libavr32
# 162b653c1462ec50e7132ad59f18d39c40bfa2a2 libavr32 (heads/aleph-develop-substrate)

ls -la apps/bees/aleph-bees.hex
# -rw-r--r--  1 brettgershon  staff  499403 Aug  2 21:33 apps/bees/aleph-bees.hex
```

## Build result

Docker build (`aleph-builder`, linux/amd64) completed successfully:

```text
OBJCOPY aleph-bees.hex
OBJCOPY aleph-bees.bin
```

`apps/bees/aleph-bees.hex` is freshly built and has a current timestamp.

## State preserved

- CDC grid support remains intact at `e914a0c8` baseline.
- `libavr32` is pinned at `162b653` (aleph-develop-substrate).
- `~/aleph-repo` was not touched.
