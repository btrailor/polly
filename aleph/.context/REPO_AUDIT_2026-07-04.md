# Aleph Bees — Repo Audit Report

**Date:** 2026-07-04  
**Auditor:** devops-engineer subagent  
**Card:** 67d0dc2f-a4e7-43bf-898f-55a456325373 — "Move canonical repos out of iCloud"  

## Executive summary

- **Canonical Aleph repo chosen:** `/Users/brettgershon/aleph` (verified byte-for-byte copy of `/Users/brettgershon/aleph-repo`).
- The current working git tree `~/aleph-repo` is **already outside iCloud**; `/Users/brettgershon/aleph` was created as a clean, non-iCloud canonical home and verified identical at the object/ref level.
- No authoritative git repo exists in iCloud. All iCloud copies are flat, non-git snapshots; the largest one contains unique 2026-07-04 reference docs that were rescued to the workspace `.context`.
- The repo carries iCloud-style conflict artifacts (`* 2.*`, `* 3.*`, `*.bak`, `.DS_Store`) in ignored branch directories and at root; none are git-tracked.
- `libavr32` HEAD matches the parent pin (`f464380`) on the active branch, but the submodule has **10 uncommitted files** that must be committed/pushed for reproducibility.
- The `develop-local` branch pins a **dangling libavr32 commit (`a007578`)** that does not exist on any remote.

## Canonical repo choice and verification

| Item | Value |
|------|-------|
| **Source (current working tree)** | `/Users/brettgershon/aleph-repo` |
| **New canonical home** | `/Users/brettgershon/aleph` |
| **Path under iCloud?** | No for both |
| **Current branch** | `cdc-grid-on-0.8.1` (ahead 1 of `origin/cdc-grid-on-0.8.1`) |
| **Remotes** | `origin=https://github.com/btrailor/aleph.git`, `monome=/Users/brettgershon/aleph-monome` (local) |
| **Total commits** | ~2,181 |
| **Untracked/modified files** | 58 (see status section) |

### Verification performed

1. `rsync -a --delete /Users/brettgershon/aleph-repo/ /Users/brettgershon/aleph/`
2. File counts match: source and destination both have the same number of files and bytes.
3. `git show-ref` output is identical in both repos.
4. `git rev-list --all --objects | sort` diff is empty — object graph is identical.
5. `git status --short -uall` output is identical.
6. Parent repo HEAD, submodule HEAD, and submodule working-tree status are identical.
7. `git bundle create --all` sizes differ by <0.01% due to non-deterministic pack ordering, but bundle `list-heads` and object sets match.

## iCloud and other copies found

| Path | Type | Status | Notes |
|------|------|--------|-------|
| `~/Library/Mobile Documents/…/audio-development/aleph` | directory | empty / stale | 0 files, mtime 2026-06-25 07:27 |
| `…/_merged-from-01-sigils-2026-06-25/aleph` | flat snapshot | stale + unique docs | 6,115 files; contains 2026-07-04 `development/docs/reference/` docs not found elsewhere. **Rescued to workspace `.context/reference-docs/`.** |
| `…/_merged-from-01-sigils-2026-06-25/Aleph-backup` | flat snapshot | stale | 14 files, mtime 2026-06-25 21:53 |
| `…/_merged-from-01-sigils-2026-06-25/Aleph-broken` | flat snapshot | stale / incomplete | 1,650 files, mtime 2026-06-25 22:04 |
| `…/_merged-from-01-sigils-2026-06-25/aleph-beekeep-new` | flat snapshot | stale / beekeep-only | 1,354 files, mtime 2026-06-25 21:52 |
| `~/aleph-monome` | git repo | reference remote | `dev` branch at `2275cd49`; used as local `monome` remote |
| `~/aleph-boqs`, `~/aleph-baseline-test`, `~/aleph-081-baseline`, `~/aleph-development/aleph`, `~/aleph-development/aleph-builder-main/aleph`, `~/Downloads/aleph-151104`, `~/.openclaw/workspace-code-architect/aleph-phase1` | various | not canonical | Older forks/snapshots; not authoritative |

**Conclusion:** `~/aleph-repo` (now mirrored at `/Users/brettgershon/aleph`) is the only git working tree with the full branch set and uncommitted work, so it is canonical.

## Conflict artifact manifest

**Counts:**
- iCloud-style conflict files (`* 2.*` / `* 3.*`): **71**
- `*.bak`: **1**
- `.DS_Store`: **2**
- git-tracked build artifacts: **0**

All conflict files are inside git-ignored branch directories (`cdc-dev/`, `develop/`) except for the two `.DS_Store` files at the repo root and `apps/.DS_Store`.

### Full list

```
./cdc-dev/avr32_lib/asf-3.7.3/avr32/utils/libs/dsplib/at32ucr3/gcc/libdsp-at32ucr3-dspaccandsize_opt 2.a
./cdc-dev/avr32_lib/asf-3.7.3/avr32/utils/libs/dsplib/at32ucr3/gcc/libdsp-at32ucr3-dspaccuracy_opt 2.a
./cdc-dev/avr32_lib/asf-3.7.3/avr32/utils/libs/dsplib/at32ucr3/gcc/libdsp-at32ucr3-dspsize_opt 2.a
./cdc-dev/avr32_lib/asf-3.7.3/avr32/utils/libs/dsplib/at32ucr3/gcc/libdsp-at32ucr3-dspspeed_opt 2.a
./cdc-dev/avr32_lib/asf-3.7.3/avr32/utils/linker_scripts/at32uc3a/0128/gcc/link_uc3a0128 2.lds
./cdc-dev/avr32_lib/asf-3.7.3/avr32/utils/linker_scripts/at32uc3a/1128/gcc/link_uc3a1128 2.lds
./develop/apps/bees/src/ops/op_ckdiv 2.c
./develop/apps/bees/src/ops/op_ckdiv 2.h
./develop/apps/bees/src/ops/op_linlin 2.c
./develop/apps/bees/src/ops/op_linlin 2.h
./develop/apps/bees/src/ops/op_list4 2.c
./develop/apps/bees/src/ops/op_list4 2.h
./develop/apps/picolisp/version 2.mk
./develop/avr32/src/app 2.c
./develop/avr32/src/app 2.h
./develop/avr32/src/control 2.h
./develop/avr32/src/debug 2.h
./develop/avr32/src/encoders 2.c
./develop/avr32/src/fat_io_lib/API 2.txt
./develop/avr32/src/fat_io_lib/Configuration 2.txt
./develop/avr32/src/fat_io_lib/History 2.txt
./develop/avr32/src/fat_io_lib/License 2.txt
./develop/avr32/src/fat_io_lib/fat_access 2.c
./develop/avr32/src/fat_io_lib/fat_access 2.h
./develop/avr32/src/fat_io_lib/fat_access 3.c
./develop/avr32/src/fat_io_lib/fat_cache 2.c
./develop/avr32/src/fat_io_lib/fat_cache 2.h
./develop/avr32/src/fat_io_lib/fat_filelib 2.c
./develop/avr32/src/fat_io_lib/fat_format 2.c
./develop/avr32/src/fat_io_lib/fat_format 2.h
./develop/avr32/src/fat_io_lib/fat_format 3.h
./develop/avr32/src/fat_io_lib/fat_list 2.h
./develop/avr32/src/fat_io_lib/fat_misc 2.h
./develop/avr32/src/fat_io_lib/fat_write 2.h
./develop/avr32/src/flash 2.h
./develop/avr32/src/monome_transport 2.c
./develop/avr32/src/monome_transport 2.h
./develop/avr32/src/print_funcs 2.h
./develop/avr32/src/usb/cdc/cdc 2.h
./develop/bfin_lib_block/UNLICENSE 2.TXT
./develop/bfin_lib_block/bfin_lib_block 2.mk
./develop/development/malloc_optimization/IMPLEMENTATION_SUMMARY 2.md
./develop/development/malloc_optimization/dynamic_flash_buffer 2.c
./develop/development/malloc_optimization/dynamic_flash_buffer 2.h
./develop/development/malloc_optimization/dynamic_network 2.c
./develop/development/malloc_optimization/dynamic_network 2.h
./develop/development/malloc_optimization/flash_bees_dynamic_integration 2.c
./develop/development/malloc_optimization/malloc_optimization_test 2.c
./develop/development/optimization/graphics_memory_optimization 2.c
./develop/development/optimization/graphics_memory_optimization 2.h
./develop/development/optimization/net_optimization 2.c
./develop/development/optimization/net_optimization 2.h
./develop/development/testing/graphics_memory_test 2.c
./develop/docs/operator-diagram 2.svg
./develop/utils/avr32_sim/src/compiler 2.h
./develop/utils/beekeep/src/embedded_descriptors 2.c
./develop/utils/beekeep/src/embedded_descriptors 2.h
./develop/utils/beekeep/src/embedded_descriptors_data 2.c
./develop/utils/beekeep/src/main_headless 2.c
./develop/utils/release/scenes-0.7.1/crickets 2.scn
./develop/utils/release/scenes-0.7.1/cvtest 2.scn
./develop/utils/release/scenes-0.7.1/default 2.scn
./develop/utils/release/scenes-0.7.1/dsyn_test 2.scn
./develop/utils/release/scenes-0.7.1/life 2.scn
./develop/utils/release/scenes-0.7.1/mpdrumssss 2.scn
./develop/utils/release/scenes-0.7.1/skitter 2.scn
./develop/utils/release/scenes-0.7.1/space 2.scn
./develop/utils/release/scenes-0.7.1/stepcvout 2.scn
./develop/utils/release/scenes-0.7.1/stepwaves 2.scn
./develop/utils/release/scenes-0.7.1/stepwavescv 2.scn
./develop/utils/release/scenes-0.7.1/this 2.scn
./develop/apps/bees/src/scene_convert.c.bak
./.DS_Store
./apps/.DS_Store
```

## `.gitignore` assessment

The parent `.gitignore` covers most build artifacts:

```
*.o
*.d
*.ldr
*.hex
*.elf
*.bin
*.lss
*.map
*.sym
*.dsc
*_desc_build
beekeep-m1
bees-1.0-dev-v0.8
cdc-dev
cdc-support-clean
dev
develop
main
develop-local
```

### Gaps

| Missing pattern | Risk |
|-----------------|------|
| `* 2.*`, `* 3.*` | iCloud conflict files can be committed if they ever land in tracked directories |
| `*.bak` | Backup files can be committed |
| `.DS_Store` | macOS metadata already present at root and `apps/.DS_Store` |
| `build-output/` | Build output directory seen in iCloud snapshot; not currently in repo |
| `firmware/` | Appears in iCloud snapshot; not currently tracked |
| `development/` | Untracked top-level directory name; ambiguous intent |

The submodule `.gitignore` (`libavr32/.gitignore`) is adequate for build artifacts but also lacks iCloud conflict patterns and `.DS_Store` at the parent level.

## Submodule status (`libavr32`)

| Item | Value |
|------|-------|
| **Current HEAD** | `f46438086e63a132b9ca9307718950dac109b64e` |
| **Parent repo pin (`cdc-grid-on-0.8.1`)** | `f46438086e63a132b9ca9307718950dac109b64e` ✅ |
| **State** | Detached HEAD; `backup/f464380-working` branch at same commit |
| **Reachability** | `f464380` is on `origin/cdc-transport` and `btrailor-fork/cdc-transport` ✅ |
| **Conflict artifacts** | 0 |
| **Working tree changes** | 10 files modified, uncommitted (see below) |

### Uncommitted changes in `libavr32`

```
 conf/conf_usb_host.h  |  17 +-
 src/events.c          |  30 +-
 src/events.h          |  10 +-
 src/monome.c          | 558 ++++++++++++++++++++++----------------------------
 src/monome.h          |   6 +
 src/usb/cdc/cdc.c     |  70 +++++--
 src/usb/cdc/cdc.h     |   4 +
 src/usb/cdc/uhi_cdc.c |  34 +++
 src/usb/cdc/uhi_cdc.h |  10 +
 src/usb/ftdi/ftdi.c  |   2 +-
 10 files changed, 388 insertions(+), 353 deletions(-)
```

These changes are **not captured by the parent repo's submodule SHA**. A fresh clone will checkout `f464380` without them.

### Submodule pins across parent branches

| Parent branch | libavr32 pin | Status |
|---------------|--------------|--------|
| `cdc-grid-on-0.8.1` | `f464380` | reachable ✅ |
| `cdc-grid-on-stable` | `f464380` | reachable ✅ |
| `backup/origin-main-working` | `f464380` | reachable ✅ |
| `dev` | `a1376d6` | reachable from `btrailor-fork/main` / likely monome main ancestry |
| `develop-local` | `a007578` | **local-only / not on any remote** ⚠️ dangling |
| `backup/develop-local-before-revert` | `a007578` | **dangling** ⚠️ |

### `.gitmodules` / remote mismatch

- `.gitmodules` in the worktree says: `https://github.com/monome/libavr32.git`, branch `aleph-cdc-compat`.
- `.git/config` override and actual submodule remotes point to: `git@github.com:btrailor/libavr32.git`.

The canonical remote for libavr32 needs a decision (monome upstream vs. btrailor fork) and then `git submodule sync` must be run.

## Working tree status summary (canonical repo)

```
 M apps/bees/src/app_timers.c
 M apps/bees/src/op_pool.h
 M apps/bees/src/ops/op_ww.c
 m libavr32
 M utils/avr32_sim/adc_poll.h
 M utils/avr32_sim/src/adc.c
 M utils/avr32_sim/src/events.c
 M utils/avr32_sim/src/events.h
 M utils/avr32_sim/src/monome.c
 M utils/avr32_sim/src/monome.h
 M utils/avr32_sim/src/usb/ftdi/ftdi.c
 M utils/avr32_sim/src/usb/ftdi/ftdi.h
 M utils/avr32_sim/src/usb/midi/midi.c
 M utils/avr32_sim/src/usb/midi/midi.h
 M utils/beekeep/Makefile
 M utils/beekeep/src/files.c
A  utils/beekeep/test-scenes.sh
A  utils/beekeep/test/fixtures/synthetic_071.h
A  utils/beekeep/test/harness.c
A  utils/beekeep/test/make_fixtures.c
A  utils/beekeep/test/test_network_integrity.c
A  utils/beekeep/test/test_scene_bulk.c
A  utils/beekeep/test/test_scene_migration.c
A  utils/beekeep/test/test_usb_sim.c
?? .DS_Store
?? apps/.DS_Store
?? apps/bees/src/OPERATOR_ID_MAPPING.h
?? apps/bees/src/OPERATOR_OUTPUT_CHANGES.h
?? apps/bees/src/scene_convert.c
?? apps/bees/src/scene_convert.h
?? utils/avr32_sim/src/adc_poll.h
?? utils/avr32_sim/src/bfin_mock.c
?? utils/avr32_sim/src/bfin_mock.h
?? utils/avr32_sim/src/compiler.h
?? utils/avr32_sim/src/event_inject.c
?? utils/avr32_sim/src/event_inject.h
?? utils/avr32_sim/src/filesystem_host.c
?? utils/avr32_sim/src/filesystem_host.h
?? utils/avr32_sim/src/monome_transport_sim.c
?? utils/avr32_sim/src/monome_transport_sim.h
?? utils/avr32_sim/src/usb/cdc/cdc_sim.c
?? utils/avr32_sim/src/usb/cdc/cdc_sim.h
?? utils/avr32_sim/src/usb_sim.c
?? utils/avr32_sim/src/usb_sim.h
?? utils/beekeep/Sniarg_1a.scn
?? utils/beekeep/beekeep-0.8.1
?? utils/beekeep/beekeep-test
?? utils/beekeep/make_fixtures
?? utils/beekeep/output.json
?? utils/beekeep/src/embedded_descriptors.c
?? utils/beekeep/src/embedded_descriptors.h
?? utils/beekeep/src/embedded_descriptors_data.c
?? utils/beekeep/src/main_headless.c
?? utils/beekeep/test/fixtures/empty.scn
?? utils/beekeep/test/fixtures/legacy_0.7.1.scn
?? utils/beekeep/test/fixtures/ni_roundtrip.scn
?? utils/beekeep/test/fixtures/output.scn
?? utils/beekeep/test/fixtures/roundtrip.scn
```

Notable: `scene_convert.c/h`, `OPERATOR_*` analysis files, and the `utils/beekeep/test/` harness are new, untracked work that should be committed or intentionally ignored.

## Recommended cleanup commands

**Run only after Brett approves.**

```bash
# 1. Harden .gitignore in both repos
cat >> /Users/brettgershon/aleph/.gitignore <<'EOF'
# iCloud / macOS noise
* 2.*
* 3.*
*.bak
.DS_Store
# build / generated output
build-output/
firmware/
*.tar.gz
*.zip
EOF

cat >> /Users/brettgershon/aleph/libavr32/.gitignore <<'EOF'
* 2.*
* 3.*
*.bak
.DS_Store
EOF

# 2. Stage/commit valuable untracked work and remove the rest
cd /Users/brettgershon/aleph
git add -N apps/bees/src/scene_convert.c apps/bees/src/scene_convert.h
# (review, then commit; do NOT blindly add .DS_Store or build binaries)

# 3. Remove ignored conflict artifact directories if they are no longer needed
rm -rf /Users/brettgershon/aleph/cdc-dev /Users/brettgershon/aleph/develop

# 4. Commit/push the uncommitted libavr32 changes
cd /Users/brettgershon/aleph/libavr32
git add -A
git commit -m "cdc-transport: commit working libavr32 changes"
git push btrailor-fork cdc-transport:cdc-transport   # or chosen branch

# 5. Fix libavr32 remote alignment and sync submodules
cd /Users/brettgershon/aleph
# edit .gitmodules to the chosen canonical remote (monome or btrailor)
git submodule sync

# 6. Re-pin or rescue the dangling develop-local submodule commit
cd /Users/brettgershon/aleph/libavr32
git log -1 a007578d1d698044b0aaa0d247d8af46fa5b6ee0   # inspect
git push btrailor-fork a007578d1d698044b0aaa0d247d8af46fa5b6ee0:refs/heads/aleph-cdc-compat-2026-07-04
# then update parent repo develop-local pin

# 7. iCloud snapshots (after confirming the unique docs are safe)
# The 2026-07-04 reference docs were already copied to:
# /Users/brettgershon/.openclaw/workspace/projects/aleph/.context/reference-docs/
# The iCloud snapshots can then be moved to Trash / archived.
```

## Risks and decisions needing Brett’s input

1. **Canonical libavr32 remote:** Should it be `monome/libavr32` (converge upstream) or `btrailor/libavr32` (keep fork for CDC work)? Current uncommitted changes only exist locally.
2. **Commit libavr32 working changes now?** The 10 modified files are likely the "local state" that makes a CDC build work. If not committed and pushed, the repo is not reproducible.
3. **Dangling `develop-local` pin (`a007578`):** This commit is only in the local object database. It needs to be pushed or the `develop-local` branch re-pinned to a reachable commit (e.g., `f464380`).
4. **Keep `~/aleph-repo` or retire it?** `/Users/brettgershon/aleph` is now the verified canonical copy. Decide when to archive or delete `~/aleph-repo` to avoid dual-home confusion.
5. **Ignored branch directories (`cdc-dev`, `develop`, `main`, `beekeep-m1`):** They contain stale snapshots and conflict artifacts. Confirm none contain wanted uncommitted work before deleting.
6. **Untracked test/scene-convert work:** `scene_convert.c/h`, `utils/beekeep/test/`, `utils/avr32_sim/src/*_sim.*` need to be committed or added to `.gitignore`.
7. **iCloud snapshots:** Once docs are confirmed rescued, the iCloud folders (`_merged-from-01-sigils-2026-06-25/aleph`, `Aleph-backup`, `Aleph-broken`, `aleph-beekeep-new`, and empty `audio-development/aleph`) can be moved to Trash.

## Next recommended action

1. Decide the canonical libavr32 remote and commit/push the 10 uncommitted submodule changes.
2. Rescue or re-pin the dangling `a007578` commit on `develop-local`.
3. Harden `.gitignore`, delete the ignored conflict directories, and commit the valuable untracked work.
4. After approval, move the iCloud snapshots to Trash and retire `~/aleph-repo` in favor of `/Users/brettgershon/aleph`.
