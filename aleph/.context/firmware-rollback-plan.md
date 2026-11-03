# Aleph Bees Firmware Rollback Plan

**Goal:** Roll back `~/aleph-repo` branch `cdc-grid-on-0.8.1` to the CDC-grid-working v0.8.1 baseline and strip out scene-conversion logic.

**Date:** 2026-08-02

## 1. Current Branch and HEAD

- **Repository:** `~/aleph-repo`
- **Branch:** `cdc-grid-on-0.8.1`
- **Current HEAD:** `bcfdfa37` — `Fix 0.7.1 scene loading: version-aware unpickle for grid ops`
- **Working tree:** dirty. Uncommitted changes exist in:
  - `apps/bees/src/app_timers.c`
  - `apps/bees/src/op_pool.h`
  - `libavr32` (submodule dirty)
  - `utils/avr32_sim/*`
  - `utils/beekeep/Makefile`
  - `utils/beekeep/src/files.c`
  These must be stashed or discarded before the rollback.

## 2. Target Commit

- **Target:** `f2a3eea2` — `Port CDC grid support to 0.8.1`
- **Reason:** This is the commit immediately before the scene-conversion commit `bcfdfa37` on branch `cdc-grid-on-0.8.1`. It contains the confirmed-working CDC grid support and no scene-conversion code.

## 3. Commits to Remove / Revert

Only one commit on `cdc-grid-on-0.8.1` sits on top of the CDC-grid baseline:

| Commit | Message | Files touched (firmware sources) |
|--------|---------|----------------------------------|
| `bcfdfa37` | Fix 0.7.1 scene loading: version-aware unpickle for grid ops | `apps/bees/src/net.c`, `apps/bees/src/net.h`, `apps/bees/src/scene.c`, `apps/bees/src/ops/op_cascades.c`, `apps/bees/src/ops/op_life_classic.c`, `apps/bees/src/ops/op_step.c`, `apps/bees/src/ops/op_ww.c` plus test harness files under `utils/beekeep/test/` and `utils/beekeep/test-scenes.sh` |

## 4. Entanglement Assessment

**Result: CLEAN / NOT ENTANGLED.**

- CDC-grid baseline `f2a3eea2` touched only: `.gitignore`, `apps/aleph_avr32_src.mk`, `apps/bees/src/app_timers.c`, `avr32/src/main.c`, `libavr32`.
- Scene-conversion commit `bcfdfa37` touched only: `apps/bees/src/net.c`, `apps/bees/src/net.h`, `apps/bees/src/scene.c`, `apps/bees/src/ops/op_cascades.c`, `apps/bees/src/ops/op_life_classic.c`, `apps/bees/src/ops/op_step.c`, `apps/bees/src/ops/op_ww.c`, and test/simulator harness files.

The two file sets do not overlap. Removing `bcfdfa37` will not disturb the CDC grid implementation.

Note: `bcfdfa37` also changed `apps/bees/src/ops/op_ww.c` line `ww->w.wp[...] = rand() % 4092;` to `rnd() % 4092;`. Reverting to `f2a3eea2` restores `rand()`. That change is part of the conversion commit and will be removed with it.

## 5. Exact Commands

```bash
# 1. Move to target repo/branch
cd ~/aleph-repo
git checkout cdc-grid-on-0.8.1

# 2. Handle dirty working tree (stash or discard — see section 7)
git stash push -m "pre-rollback WIP 2026-08-02"

# 3. Execute rollback (non-destructive: revert preserves history)
git revert --no-edit bcfdfa37

# 4. Verify tip is now clean CDC-grid baseline
git log --oneline -5
# Expected:
# <new-revert-commit>  Revert "Fix 0.7.1 scene loading..."
# bcfdfa37             Fix 0.7.1 scene loading...
# f2a3eea2             Port CDC grid support to 0.8.1
# ...

# 5. Verify file contents match target
git diff f2a3eea2 -- apps/bees/src/net.c apps/bees/src/net.h apps/bees/src/scene.c apps/bees/src/ops/op_cascades.c apps/bees/src/ops/op_life_classic.c apps/bees/src/ops/op_step.c apps/bees/src/ops/op_ww.c
# Expected: empty (no differences)

# 6. Verify CDC grid files are still present and unchanged from baseline
git diff f2a3eea2 -- apps/aleph_avr32_src.mk apps/bees/src/app_timers.c avr32/src/main.c libavr32
# Expected: empty (or only expected libavr32 pin drift)
```

## 6. Alternative (Destructive) Approach

If history rewrite is acceptable:

```bash
cd ~/aleph-repo
git checkout cdc-grid-on-0.8.1
git stash push -m "pre-rollback WIP 2026-08-02"
git reset --hard f2a3eea2
# This moves branch tip directly to f2a3eea2; original bcfdfa37 commit is orphaned.
```

**Recommendation:** Prefer `git revert` over `git reset --hard` because it preserves history and is safer for a branch that may have been pushed or shared.

## 7. Risks and Pre-Conditions

- **Dirty working tree must be resolved.** Current uncommitted changes overlap some files touched by the conversion commit (e.g., `apps/bees/src/app_timers.c`). Stash them before reverting to avoid merge conflicts.
- **Submodule `libavr32` is dirty.** It is part of the CDC-grid baseline but is not touched by `bcfdfa37`. Stash/submodule-stash it before the rollback, then reapply if needed, or commit its changes separately afterward.
- **Test/simulator files** under `utils/beekeep/test/` and `utils/beekeep/test-scenes.sh` were added by `bcfdfa37`. Reverting will remove them. They are not part of the firmware build and do not affect CDC grid behavior.
- **Build verification:** After rollback, run the Docker build and confirm `apps/bees/aleph-bees.hex` is produced without errors.

## 8. Files That Will Change

On revert of `bcfdfa37`:

- Restored to `f2a3eea2` state:
  - `apps/bees/src/net.c`
  - `apps/bees/src/net.h`
  - `apps/bees/src/scene.c`
  - `apps/bees/src/ops/op_cascades.c`
  - `apps/bees/src/ops/op_life_classic.c`
  - `apps/bees/src/ops/op_step.c`
  - `apps/bees/src/ops/op_ww.c`
- Removed entirely:
  - `utils/beekeep/test-scenes.sh`
  - `utils/beekeep/test/fixtures/synthetic_071.h`
  - `utils/beekeep/test/harness.c`
  - `utils/beekeep/test/make_fixtures.c`
  - `utils/beekeep/test/test_network_integrity.c`
  - `utils/beekeep/test/test_scene_bulk.c`
  - `utils/beekeep/test/test_scene_migration.c`
  - `utils/beekeep/test/test_usb_sim.c`

## 9. Verification

- `git diff f2a3eea2 HEAD -- apps/bees/src/net.c apps/bees/src/net.h apps/bees/src/scene.c apps/bees/src/ops/op_cascades.c apps/bees/src/ops/op_life_classic.c apps/bees/src/ops/op_step.c apps/bees/src/ops/op_ww.c` should produce no output.
- `grep -r "sceneIsV07" apps/bees/src` should find nothing.
- `grep -r "scene_convert" apps/bees/src` should find nothing.
- `grep -r "needsConnectionRemapping" apps/bees/src` should find nothing.
- CDC grid sources remain: `apps/aleph_avr32_src.mk`, `apps/bees/src/app_timers.c`, `avr32/src/main.c`, and `libavr32` submodule at the CDC-compatible pin.

## 10. Approval Gate

This plan is written before execution. Per task constraints, the actual git mutation (stash + revert) must not be run until after this file exists and a go/no-go decision is made. The plan concludes that rollback is safe because the conversion and CDC-grid changes are disjoint.

**Decision:** GO — execute the rollback using `git revert bcfdfa37` after stashing the dirty working tree.
