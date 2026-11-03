# Aleph Repository Analysis

**Date**: August 4, 2026
**Repo**: `~/aleph` (origin: `git@github.com:btrailor/aleph.git`, upstream: `~/aleph-monome`)
**Firmware Version**: 0.8.3 (in `apps/bees/version.mk`)
**Current Branch**: `develop`

---

## Repository Structure

### Top-level layout (`~/aleph/`)

```
aleph/
├── .git/                  (46MB git database)
├── .gitmodules            libavr32 → monome/libavr32.git (branch: main)
├── .gitignore             comprehensive; ignores *.o, *.d, *.hex, *.elf, logs, dev scripts
├── .clang-format
├── Makefile
├── README.md              main readme with build + device docs
├── README_DEV.md          dev quick-start, links to development/docs/
├── BUILD.md               consolidated build guide (Docker-based)
├── CHANGELOG              historical changelog (0.0.0 → 0.7.1)
├── GIT_STRATEGY.md        two-branch model (main + develop)
├── LICENSE.TXT
├── aleph-debug.log        ⚠ stale debug log (tracked?)
├── aleph_debug_000057.log ⚠ empty stale log
├── amp                    ⚠ empty file, 0 bytes
├── build_output.log       ⚠ stale build log
├── check_scene_version.py ⚠ in .gitignore but still present
├── parse_scene.py         ⚠ in .gitignore but still present
├── scan_scene.py          ⚠ in .gitignore but still present
├── cleanup-duplicates.sh  ⚠ in .gitignore but still present
│
├── apps/
│   ├── bees/              main firmware application (v0.8.3)
│   ├── aleph_avr32_config.mk
│   ├── aleph_avr32_src.mk
│   ├── asf/               Atmel Software Framework
│   ├── bees/              (duplicate listing?)
│   ├── mix/               simple mixer app
│   ├── picolisp/          picolisp app
│   ├── readme.txt
│   ├── src/               shared app sources
│   └── startup/           startup code
│
├── avr32/                 AVR32 board config
├── bfin_lib/              Blackfin DSP library sources
├── bfin_lib_block/       Blackfin block processing lib
├── common/                shared routines (SPI protocol, fixed-point math)
├── dsp/                   74 entries — common audio DSP functions
├── libavr32/              submodule → monome/libavr32 (pinned at 162b653)
├── modules/               DSP audio modules (lines, waves, dsyn, etc.)
├── modules_block/         block-based modules
├── utils/                 beekeep, avr32_boot, release scripts, pd externals
├── docs/                  operator diagram SVG, params.txt, modules docs
│
├── development/           dev environment docs, testing, optimization
├── develop/               ⚠ 113MB — full repo clone on develop branch (worktree?)
├── dev/                   ⚠ 20K — another dev checkout
├── beekeep-m1/            ⚠ 64K — archived branch checkout (beekeep M1 work)
├── bees-1.0-dev-v0.8/     ⚠ 48K — archived branch checkout
├── cdc-dev/               ⚠ 996K — archived CDC dev branch checkout
├── cdc-support-clean/    ⚠ 4.8M — archived CDC support branch checkout
└── install.sh             SD card install script
```

### `apps/bees/` structure

```
apps/bees/
├── Makefile
├── config.mk              build configuration
├── version.mk             maj=0, min=8, rev=3
├── aleph-bees.hex         (499KB, built Aug 3) — current build output
├── aleph-bees.elf         (295KB)
├── aleph-bees.bin         (178KB)
├── aleph-bees.lss         (1.9MB disassembly)
├── aleph-bees.map         (822KB map file)
├── aleph-bees.sym         (56KB symbols)
├── aleph-bees-0.7.1-dbg.hex  ⚠ stale build artifact
├── aleph-bees-0.8.1-dbg.hex  ⚠ stale build artifact
├── aleph-bees-monomeLedBuffer-fix.hex ⚠ stale build artifact
├── aleph-bees.lds         linker script
├── README-OP-DOCUMENTATION.md  (26KB operator docs)
├── README-OP-GUIDE.txt    (2KB operator guide)
├── host-serial-protocol.org  (serial protocol notes)
├── avr32/                  AVR32-specific sources
├── common/                 shared sources
├── docs/                   bees-specific docs (guide.txt, ops.md, scalers.txt)
└── src/                    main bees source code
    ├── app_bees.c/h         application entry
    ├── app_timers.c/h       timer management
    ├── dynamic_flash_buffer.c/h  dynamic flash allocation
    ├── dynamic_network.c/h  dynamic network allocation (0.8.x feature)
    ├── files.c/h            file I/O
    ├── flash_bees.c/h       flash storage
    ├── handler.c/h          event handler
    ├── net.c/h              network routing (core)
    ├── net_hid.c/h          HID input
    ├── net_midi.c/h         MIDI I/O
    ├── net_monome.c/h       monome grid I/O
    ├── net_poll.c/h         polling
    ├── net_protected.h      network internals
    ├── op.c/h               operator system
    ├── op_derived.h         operator macros
    ├── op_gfx.c/h           graphics operators
    ├── op_math.c/h          math operators
    ├── op_pool.c/h          operator memory pool
    ├── pages/               UI pages (dsp, gathered, ins, ops, outs, play, presets, scenes)
    ├── param.c/h            parameter system
    ├── param_scaler.c/h     parameter scaling
    ├── pickle.c/h           serialization
    ├── play.c/h             play mode
    ├── preset.c/h           preset system
    ├── render.c/h           screen rendering
    ├── scene.c/h            scene load/save
    ├── ser.c/h              serial communication
    ├── ui.h                 UI definitions
    ├── util.c/h             utilities
    ├── ops/                 275 entries — 76+ operator implementations
    └── scalers/             42 entries — parameter scalers
```

---

## Roadmap & Planning Documents Found

### Primary Planning Documents

Located in `development/docs/planning/`:

1. **`aleph-bees-1.0-development-pathway.md`** (27KB) — Comprehensive 4-phase roadmap:
   - Phase 1: Foundation Stabilization (v0.8) — memory, fixed-point, real-time
   - Phase 2: Feature Completion (v0.9) — operators, beekeep editor, dev tools
   - Phase 3: Performance and Polish (v1.0-rc) — DSP optimization, documentation
   - Phase 4: Release and Community (v1.0) — QA, community infrastructure
   - Includes success metrics, risk assessment, resource requirements
   - Phase 0 (environment setup) marked COMPLETED ✅

2. **`PHASE_0_EXECUTION_PLAN.md`** (4.6KB) — Environment setup, marked COMPLETED ✅
   - AVR32 toolchain (GCC 4.4.7) built and working
   - Blackfin toolchain (ADI 2014R1-RC2, GCC 4.3.5) working
   - Dual-container Docker setup established

3. **`beekeep-development-plan.md`** (17KB) — Desktop editor roadmap:
   - Three approaches: fix GTK, complete JUCE, or web-based
   - M1 Mac support is high priority
   - Scene migration system design
   - Phase 2A: Modern grid support (CDC) — 4 weeks
   - Phase 2B: M1 Beekeep + scene migration — 8 weeks

4. **`bees-0.8-analysis.md`** (7.8KB) — Analysis of 0.8.x state and outstanding issues:
   - Memory pool issues, fixed-point optimization needs
   - Operator system gaps, beekeep editor issues
   - Development priorities for v0.8

5. **`critical-fixme-comments-catalog.md`** (11.8KB) — Catalog of 108 FIXME/TODO comments:
   - 12 critical, 28 high, 45 medium, 23 low priority
   - By component: apps/bees (31), dsp (23), modules (18), bfin_lib (15)
   - All 7 critical Phase 1 issues marked COMPLETED ✅

6. **`development-pathway-update-summary.md`** (5.4KB) — Strategy revision based on 0.8.x discovery:
   - Community (boqs) solved major issues 2014-2018
   - Dynamic memory, CV stability, preset system all already fixed in 0.8.x
   - Revised timeline: 8-9 months instead of 12+
   - Key decision: build on `dev` branch, not `master`

### Additional Planning Artifacts

- `development/docs/scene-migration/` — 6 files on scene migration strategy (0.7→0.8)
  - Operator ID mapping analysis, output change analysis, migration strategy
- `development/docs/architecture/` — 5 files on memory and performance architecture
  - Fixed-point math audit, graphics memory, memory pool analysis, real-time baseline
- `development/docs/testing/` — 3 test result files (Blackfin, CDC debug, test results)
- `development/docs/building/` — Beekeep M1 build summary, building guide
- `development/docs/archive/` — Developer guide, development environment docs

### Other Planning Artifacts

- `CHANGELOG` — Historical changelog from bees 0.0.0 (Jan 2014) through 0.7.1
- `GIT_STRATEGY.md` — Two-branch model documentation (main + develop)
- `libavr32/test/TODO.txt` — 5 items for libavr32 test suite
- `libavr32/CHANGELOG.md` — libavr32 changes (Oct 2016)
- No `.github/` directory exists (no issue templates, no GitHub Actions workflows)
- No `ROADMAP.md` file at repo root

---

## Git State & Branches

### Remotes

- **origin**: `git@github.com:btrailor/aleph.git` (btrailor's fork)
- **monome**: `~/aleph-monome` (local clone of upstream monome/aleph)

### Branches

| Branch | Type | Description |
|--------|------|-------------|
| `develop` | local (current) | Active development branch — default |
| `main` | local | Stable releases, tracks upstream monome |
| `cdc-grid-on-0.8.1` | local | WIP: porting CDC grid support to 0.8.1 |
| `diag-0.7.1-scene-dump` | local | Diagnostic: scene dump for 0.7.1 analysis |
| `remotes/origin/develop` | remote | origin's develop branch |
| `remotes/origin/main` | remote | origin's main branch |
| `remotes/monome/dev` | remote | upstream monome dev branch (HEAD) |

### Recent History (develop, last 50 commits)

Most recent activity (top of develop):
1. `407a9c47` — Merge remote-tracking branch 'origin/main' into develop
2. `2e3189f8` — fix: dynamic network params overflow + convert all 0.7.1 scenes to 0.8.x format
3. `34b2f749` — Revert scene-conversion logic from develop
4. `fdb01128` — Re-pin libavr32 to 162b653 for serial event names
5. `e914a0c8` — fix: align CDC event names with upstream libavr32
6. `3f9924c2` — docs: add GIT_STRATEGY.md
7. `06142539` — chore(submodule): re-pin libavr32
8. `bec4cba5` — Update libavr32 submodule URL to btrailor fork
9. `4cd8117b` — Remove stale monome_transport.c duplicates
10. `ed722408` — Docs: collapse BUILDING_BEES_GUIDE into BUILD.md
11. `acae4bf4` — Phase A: make develop reproducible and buildable from fresh clone
12. `95bfc289` — Clean up develop: remove unused files
13. Earlier: CDC merge, beekeep M1 work, scene migration analysis, DSP optimization phases

### Branch Divergence

- `main` and `develop` appear to be in sync (no commits ahead/behind each other after recent merge)
- `cdc-grid-on-0.8.1` branch has WIP work on CDC grid support with a stash
- `diag-0.7.1-scene-dump` has 2 diagnostic commits for scene analysis

### Tags (30+)

- Historical release tags: `140113` through `aleph-150718`
- Binary release tags: `bees-0.3.8` through `bees-0.5.0`, `beekeep-0.6.0-*`
- Archive tags: `archive/beekeep-m1`, `archive/cdc-support-clean`, `archive/cdc-grid-on-0.8.1`, etc.

### Submodule

- `libavr32` pinned at `162b653` (heads/aleph-develop-substrate)
- `.gitmodules` says URL is `https://github.com/monome/libavr32.git`, branch `main`
- Note: actual pin is on `aleph-develop-substrate` branch, not `main` — potential mismatch

---

## Open Issues (GitHub)

### btrailor/aleph (origin fork)

**Issues are DISABLED** on the btrailor/aleph repository. No issues can be filed there.

### monome/aleph (upstream)

**80 issues found** (15 open, 65 closed). Issues date from 2014–2018.

#### Open Issues (15 total)

| # | Title | Labels | Date |
|---|-------|--------|------|
| 315 | Lines module crashes when loop < delay | — | 2018-08-26 |
| 314 | SD card formatting details | — | 2018-05-02 |
| 304 | lines write head clicks & pops | — | 2017-12-20 |
| 303 | Release 0.8.0 firmware (modules & BEES) | — | 2017-12-21 |
| 302 | globalTimescale seems to be getting intermittently banged with random numbers | — | 2017-12-21 |
| 300 | lines unused slew params & 'stuck states' | — | 2017-12-18 |
| 294 | CV output glitches | — | 2017-12-21 |
| 292 | optimization flags | — | 2017-11-15 |
| 281 | BEES pages UI enhancements | — | 2017-04-25 |
| 278 | Create BEES MAGINC operator | FEATURES | 2017-04-27 |
| 276 | PD op emulator & patch editor | FEATURES, OPTIMIZE | 2017-04-19 |
| 273 | Make BEES serial protocol less crash-prone | — | 2016-11-06 |
| 271 | SVF topology review | OPTIMIZE | 2016-11-12 |
| 270 | Build aleph-serial -> OSC bridge in pure C | FEATURES | 2016-11-09 |
| 269 | waves: tuning quantization (or: better 16.16 math intrinsics) | OPTIMIZE | 2017-04-15 |

#### Notable Recently Updated Open Issues

- **#294** (CV output glitches) — updated 2026-08-03 (likely by Brett's activity)
- **#167** (stream scene files to storage) — updated 2026-08-03
- **#250** (improve CV output handling for block processing) — CLOSED 2026-08-03

#### Open Issues by Category

- **DSP/audio bugs**: #315, #304, #302, #300, #294, #271, #269, #199
- **UI/UX**: #281, #252, #204
- **Feature requests**: #278, #276, #270, #251, #245, #244, #223, #222
- **Protocol/stability**: #273, #314
- **Build**: #292

#### No Pull Requests

`gh pr list --repo btrailor/aleph` returned no PRs.

### No Local Issue Tracking

No local issue tracking files found beyond the GitHub issues.

---

## Documentation Assessment

### Quality: Moderate, with significant gaps

#### Root-level docs

| File | Quality | Notes |
|------|---------|-------|
| `README.md` | Good | Comprehensive device description, build instructions, branch model. Mixes old monome instructions with new Brett-specific additions (build scripts, SD card bundler) |
| `BUILD.md` | Good | Clean Docker-based build guide. Current and accurate. References v0.8.3 |
| `README_DEV.md` | Fair | Brief, links to development/docs/. Notes Docker bug block (2026-01-11) that may be resolved |
| `CHANGELOG` | Stale | Stops at bees 0.7.1. No entries for 0.8.x changes. 4 years of community work undocumented |
| `GIT_STRATEGY.md` | Good | Clear two-branch model. Well-written, current |

#### Development docs (`development/docs/`)

| Area | Files | Quality | Notes |
|------|-------|---------|-------|
| `planning/` | 6 files | Excellent | Comprehensive roadmap, analysis, FIXME catalog. Most detailed planning |
| `architecture/` | 5 files | Good | Memory, performance, fixed-point analysis. Technical depth |
| `scene-migration/` | 6 files | Good | Detailed operator ID/output mapping for 0.7→0.8 migration |
| `building/` | 2 files | Fair | Beekeep M1 build summary, minimal building guide |
| `testing/` | 3 files | Fair | Blackfin test results, CDC debug guide, general test results |
| `archive/` | 3 files | Fair | Historical developer guide, environment setup |
| `getting-started/` | — | Not checked | Likely basic setup docs |
| `workflow/` | — | Not checked | Git workflow docs |
| `history/` | — | Not checked | Historical docs |

#### App-level docs (`apps/bees/`)

| File | Quality | Notes |
|------|---------|-------|
| `README-OP-DOCUMENTATION.md` | Good (26KB) | Detailed operator documentation |
| `README-OP-GUIDE.txt` | Fair (2KB) | Brief operator guide |
| `host-serial-protocol.org` | Poor | Self-described as "somewhat out of date" |
| `docs/guide.txt` | Fair | User guide |
| `docs/ops.md` | Good (16KB) | Operator reference |
| `docs/scalers.txt` | Fair | Scaler reference |

#### Documentation Gaps

1. **No CHANGELOG for 0.8.x** — The CHANGELOG stops at 0.7.1. All 0.8.x improvements (dynamic memory, CV fixes, preset stability) are undocumented in the changelog
2. **No operator reference manual** — Despite 76+ operators, there's no comprehensive reference
3. **Stale serial protocol doc** — `host-serial-protocol.org` is acknowledged as out of date
4. **No API documentation** — No Doxygen or similar generated docs
5. **No contributor guide** — No CONTRIBUTING.md at repo root
6. **No issue templates** — `.github/` directory doesn't exist
7. **No CI/CD** — No GitHub Actions workflows (though a CI workflow was mentioned in historical commits)
8. **README references files that don't exist** — `build-bees.sh`, `build-dev.sh`, `check-build-env.sh`, `BUILD_SYSTEM_README.md`, `ALEPH_SDCARD_BUNDLER.md`, `bundle-sdcard.sh` are referenced in README.md but not present in the repo root (they may have been cleaned up or are on another branch)

---

## Stale Files & Cleanup Candidates

### Repo Root — Stale Files

| File | Issue | Recommendation |
|------|-------|----------------|
| `aleph-debug.log` | Debug log in repo root (2.8KB) | Delete; add to .gitignore (already ignored but file is tracked) |
| `aleph_debug_000057.log` | Empty debug log (0 bytes) | Delete |
| `build_output.log` | Stale build log (395 bytes) | Delete |
| `amp` | Empty 0-byte file, Aug 2 | Delete — likely accidental creation |
| `check_scene_version.py` | In .gitignore but still present | Delete from tracking |
| `parse_scene.py` | In .gitignore but still present | Delete from tracking |
| `scan_scene.py` | In .gitignore but still present | Delete from tracking |
| `cleanup-duplicates.sh` | In .gitignore but still present | Delete from tracking |

### Legacy Branch Checkouts at Repo Root

These appear to be git worktrees or separate clones left inside the repo directory:

| Directory | Size | Status | Recommendation |
|-----------|------|--------|----------------|
| `develop/` | 113MB | Full repo checkout on develop branch | Remove — redundant with main checkout |
| `dev/` | 20KB | Minimal dev checkout | Remove |
| `beekeep-m1/` | 64KB | Archived branch (has tag `archive/beekeep-m1`) | Remove — use tag to access history |
| `bees-1.0-dev-v0.8/` | 48KB | Archived branch (has tag `archive/bees-1.0-dev-v0.8`) | Remove — use tag |
| `cdc-dev/` | 996KB | Archived CDC dev branch (has tag `archive/cdc-transport-poc`) | Remove — use tag |
| `cdc-support-clean/` | 4.8MB | Archived CDC support (has tag `archive/cdc-support-clean`) | Remove — use tag |

**Total wasted space**: ~119MB of redundant checkouts inside the repo

### Stale Build Artifacts in `apps/bees/`

| File | Issue | Recommendation |
|------|-------|----------------|
| `aleph-bees-0.7.1-dbg.hex` | Old 0.7.1 debug build (547KB) | Delete — old version |
| `aleph-bees-0.8.1-dbg.hex` | Old 0.8.1 debug build (486KB) | Delete — old version |
| `aleph-bees-monomeLedBuffer-fix.hex` | Old fix build (485KB) | Delete — ad-hoc build |

### Stale Files in `apps/bees/src/`

- `.fuse_hidden000022de00000003` (23KB) — FUSE filesystem artifact in ops directory. Delete.
- Build artifacts (`.o`, `.d` files) are present but gitignored, so they won't be committed. However, they could be cleaned with `make clean`.

### `development/malloc_optimization/` and `development/optimization/`

These directories contain files with " 2" suffix (e.g., `IMPLEMENTATION_SUMMARY 2.md`, `dynamic_flash_buffer 2.c`) — these appear to be macOS duplicate file artifacts. Should be cleaned up.

### `~/aleph-repo/` (separate clone)

This is a separate clone of the monome upstream repo at `~/aleph-repo/`. It has its own git history (latest commit: `da6b2542` — "Re-pin libavr32 to match event names in main.c"). It appears to be the monome upstream with some CDC work.

**Recommendation**: This repo overlaps with `~/aleph`'s `monome` remote (which points to `~/aleph-monome`). Determine if `~/aleph-repo` is still needed — if `~/aleph-monome` serves the same purpose, `~/aleph-repo` can be archived/deleted.

---

## Observations & Recommendations

### 1. Repository Hygiene — Immediate Actions

**Priority**: High, low effort

- Delete stale files at repo root: `aleph-debug.log`, `aleph_debug_000057.log`, `build_output.log`, `amp`
- Remove tracked analysis scripts that are already gitignored: `check_scene_version.py`, `parse_scene.py`, `scan_scene.py`, `cleanup-duplicates.sh`
- Remove legacy branch checkouts: `develop/`, `dev/`, `beekeep-m1/`, `bees-1.0-dev-v0.8/`, `cdc-dev/`, `cdc-support-clean/` — these are archived as tags
- Clean stale build artifacts in `apps/bees/`: old `.hex` files from 0.7.1, 0.8.1, and monomeLedBuffer-fix
- Remove macOS duplicate files (" 2" suffix) in `development/malloc_optimization/` and `development/optimization/`
- These cleanups would reclaim ~119MB+ of disk space and significantly improve repo clarity

### 2. CHANGELOG Gap

**Priority**: High

The CHANGELOG stops at bees 0.7.1 (2014). Four years of community development (0.8.x, 2014–2018) and all of Brett's 2025–2026 work are undocumented in the changelog. The `development/docs/planning/` directory has the information, but the canonical CHANGELOG needs updating.

**Recommendation**: Write a 0.8.x changelog entry covering dynamic memory (#267), CV fixes (#294), preset stability, lines improvements, and Brett's Phase 1 optimizations (network O(1), graphics memory, fixed-point math, flash buffer).

### 3. README Inconsistencies

**Priority**: Medium

README.md references `build-bees.sh`, `build-dev.sh`, `check-build-env.sh`, `BUILD_SYSTEM_README.md`, `ALEPH_SDCARD_BUNDLER.md`, and `bundle-sdcard.sh` — none of which exist in the current checkout. These may have been cleaned up during branch consolidation.

**Recommendation**: Either restore the missing files or update README.md to remove references to non-existent files.

### 4. Submodule Branch Mismatch

**Priority**: Medium

`.gitmodules` says `branch = main` for libavr32, but the actual pin is at `162b653` which is on `aleph-develop-substrate` branch. This means `git submodule update --remote` would pull from `main`, not from the branch actually being used.

**Recommendation**: Either update `.gitmodules` to `branch = aleph-develop-substrate` or re-pin to a commit on `main` and document the rationale.

### 5. GitHub Issues Strategy

**Priority**: Medium

Issues are disabled on btrailor/aleph. The upstream monome/aleph has 15 open issues, some actively relevant to Brett's work (e.g., #294 CV glitches, #303 release 0.8.0, #273 serial protocol stability).

**Recommendation**: Either enable issues on btrailor/aleph for local tracking, or create a local issue tracker (e.g., in `development/docs/planning/known-issues.md`) that references the upstream issues.

### 6. Documentation Debt

**Priority**: Medium

- `host-serial-protocol.org` is acknowledged as out of date — either update or archive
- No CONTRIBUTING.md exists despite the project being open source
- No CI/CD pipeline (GitHub Actions workflow was mentioned in historical commits but doesn't exist now)
- Operator documentation is spread across multiple files (`README-OP-DOCUMENTATION.md`, `README-OP-GUIDE.txt`, `docs/ops.md`, `docs/guide.txt`)

**Recommendation**: Consolidate operator docs into a single comprehensive reference. Add a CONTRIBUTING.md. Consider whether a CI pipeline is worth setting up for the Docker-based build.

### 7. `~/aleph-repo` vs `~/aleph-monome`

**Priority**: Low

Two upstream monome repo clones exist: `~/aleph-repo` (separate git repo) and `~/aleph-monome` (configured as `monome` remote in `~/aleph`). This is redundant.

**Recommendation**: Verify if `~/aleph-repo` has any unique work not in `~/aleph-monome`. If not, delete `~/aleph-repo` and keep only `~/aleph-monome` as the upstream reference.

### 8. Feature Branch Status

**Priority**: Low

- `cdc-grid-on-0.8.1` has WIP work (CDC grid support port to 0.8.1) with a stash. The planning docs say CDC integration is COMPLETED, but the branch hasn't been merged to develop. Determine if this work is superseded by the CDC integration in develop.
- `diag-0.7.1-scene-dump` has diagnostic commits for scene analysis. This can likely be deleted or archived as a tag.

### 9. Planning Document Cohesion

**Priority**: Low

The planning documents in `development/docs/planning/` are comprehensive but have some inconsistencies:
- Phase 1 success criteria are marked ✅ but Phase 2-4 are not started
- The timeline (8-9 months from Nov 2025) puts 1.0 release around July–August 2026 — we're now at August 2026
- The beekeep development plan proposes 3 approaches but doesn't settle on one
- Scene migration is documented extensively but the actual implementation had a revert (`34b2f749`)

**Recommendation**: Refresh the planning documents to reflect current status (August 2026). Update the timeline, mark completed/incomplete items, and resolve the beekeep approach decision.

### 10. Build System

**Priority**: Low (working, but could be cleaner)

The Docker-based build is functional (BUILD.md documents it well). The `aleph-builder` image for AVR32 and `pf0camino/cross-bfin-elf` for Blackfin are both working. However:
- The build produces `.o` and `.d` files that clutter `apps/bees/src/` (114 entries, many are build artifacts)
- No `make clean` target appears to be documented
- The BUILD.md references `development/docs/building/BUILDING_BEES_GUIDE.md` which is a 384-byte stub

**Recommendation**: Add `make clean` documentation. Either expand the building guide stub or remove the reference.