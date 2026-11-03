# Aleph Fork Branch Analysis - btrailor/aleph

**Generated:** 2026-05-29
**Repository:** ~/aleph-repo (btrailor/aleph fork)
**Upstream comparison:** monome/aleph (dev branch)

---

## Executive Summary

The btrailor/aleph fork contains 7 branches with distinct purposes, ranging from the stable `main` integration branch to specialized CDC grid support and M1 Mac beekeep builds. The fork is approximately 29-63 commits ahead of monome/aleph dev, with version 0.8.3 being the latest firmware target.

**Key Findings:**
- **main** and **develop** both target BEES 0.8.3, with develop containing additional scene conversion tools and documentation
- **cdc-support-clean** is the most advanced CDC implementation (libavr32 embedded with full transport abstraction)
- **beekeep-m1** provides the best M1 Mac support for the beekeep desktop application
- **cdc-dev** has an experimental libavr32 fork for CDC transport but libavr32 submodule is not populated
- Scene conversion infrastructure exists only in **develop** branch (stub implementation)
- BEES firmware has been successfully built (hex/elf found at 0.8.3 in detached HEAD)

---

## Branch-by-Branch Analysis

### 1. main
**Commit:** 4db08d25 - "Add beekeep_juce build artifacts to gitignore"
**Version:** BEES 0.8.3 (maj=0, min=8, rev=3)
**Status:** 29 commits ahead of monome/dev, 0 behind

**libavr32 Submodule:**
- URL: https://github.com/monome/libavr32.git
- Commit: f46438086e63a132b9ca9307718950dac109b64e (not initialized/populated)
- Branch tracking: default (no branch specified)

**CDC/FTDI Status:**
- Has `monome_transport.c/h` with unified FTDI+CDC transport abstraction
- `usb/cdc/cdc.h` present with CDC driver interface
- References: ftdi_write, cdc_write, ftdi_setup, cdc_setup, etc.
- The main branch CDC code is present but libavr32 CDC implementation is NOT populated

**Scene/Beekeep:**
- `utils/beekeep/` and `utils/beekeep_juce/` directories exist
- Scene conversion scripts NOT present (only in develop)
- `install.sh` references scene/scaler paths

**Build Status:**
- Makefile: yes
- config.mk: yes
- version.mk: yes
- No prebuilt hex/elf in worktree
- Build would require Docker or local AVR32 toolchain (not present)

**Unique Value:**
- Cleanest integration branch
- Contains all beekeep and CDC features merged together
- Best starting point for understanding the overall fork state
- Has BUILD.md with Docker-based build instructions

---

### 2. develop
**Commit:** 95bfc289 - "Clean up develop: remove unused files and build artifacts"
**Version:** BEES 0.8.3 (maj=0, min=8, rev=3)
**Status:** 63 commits ahead of monome/dev, 0 behind

**libavr32 Submodule:**
- URL: https://github.com/monome/libavr32.git
- Commit: 02469a28a7ac56b2a3e57600ea9c202d1d02bbed (not initialized)
- Branch tracking: `aleph-cdc-compat`

**CDC/FTDI Status:**
- Same CDC transport abstraction as main (monome_transport.c/h)
- libavr32 branch `aleph-cdc-compat` suggests CDC-compatible libavr32
- Has duplicate files (`monome_transport 2.c`, `cdc 2.h`) from merge artifacts

**Scene/Beekeep (MAJOR FEATURE):**
- `scene_convert.c` - Stub implementation for 0.7.1 to 0.8.x scene conversion
- `OPERATOR_ID_MAPPING.h` - Complete operator ID mapping table
- `OPERATOR_OUTPUT_CHANGES.h` - Output count change mapping (5 operators gained dummy outputs)
- `scan_scene.py` - Scene scanner for grid operators
- `parse_scene.py` - Scene parser for operator analysis
- `utils/convert_scenes.sh` - Version byte conversion (0.7 to 0.8)
- `utils/batch_convert_scenes.sh` - Batch scene conversion
- `utils/beekeep-canvas-dev/` - Canvas-based beekeep development

**Build Status:**
- Makefile: yes
- config.mk: yes
- version.mk: yes
- No prebuilt hex/elf

**Unique Value:**
- **Most comprehensive branch for scene migration work**
- Contains complete operator ID mapping documentation
- Has Python tools for scene analysis
- Scene conversion is stub only (not fully implemented)
- Best branch for understanding 0.7 to 0.8 compatibility issues

---

### 3. dev
**Commit:** 2275cd49 - "Merge pull request #311 from monome/revert-308-dev"
**Version:** BEES 0.8.1 (maj=0, min=8, rev=1)
**Status:** 0 commits ahead of monome/dev, 0 behind (identical to upstream)

**libavr32 Submodule:**
- URL: https://github.com/monome/libavr32.git
- Commit: a1376d6308b7ae7efef9ff878d7f2acd36959619 (not initialized)

**CDC/FTDI Status:**
- Only basic FTDI support (no CDC transport abstraction)
- No monome_transport.c/h files
- Standard monome/aleph dev branch state

**Scene/Beekeep:**
- Basic beekeep directories exist
- No scene conversion tools
- Standard upstream state

**Build Status:**
- Makefile: no (missing top-level Makefile)
- apps/bees/Makefile: yes
- config.mk: yes
- version.mk: yes

**Unique Value:**
- **Identical to monome/aleph upstream dev branch**
- Useful as a clean reference point
- No unique changes - purely upstream tracking

---

### 4. cdc-dev
**Commit:** 3db9e541 - "Update libavr32 to use fork with CDC transport support"
**Version:** BEES 0.8.2 (maj=0, min=8, rev=2)
**Status:** 30 commits ahead of monome/dev, 129 behind

**libavr32 Submodule:**
- URL: https://github.com/btrailor/libavr32.git (FORK)
- Commit: 43897902b71e7df084b8770a716dea66c3b17ce3 (NOT INITIALIZED)
- Branch tracking: `cdc-transport`
- **libavr32 directory is NOT populated** - submodule not initialized

**CDC/FTDI Status:**
- Has `cdcConnect` flag and separate CDC/FTDI connection handling in `main.c`
- No monome_transport.c/h (uses direct CDC/FTDI calls)
- libavr32 fork contains CDC transport implementation but NOT CHECKED OUT
- Key code in `main.c` lines 75-122:
  - `ftdiConnect` and `cdcConnect` flags
  - `cdc_setup()` and `ftdi_setup()` called separately
  - CDC disconnect handling

**Scene/Beekeep:**
- Basic beekeep directories
- Has development docs (bees-0.8-analysis.md, beekeep-development-plan.md)
- No scene conversion tools

**Build Status:**
- Makefile: no
- apps/bees/Makefile: yes
- config.mk: yes
- version.mk: yes

**Unique Value:**
- **Experimental CDC transport using forked libavr32**
- libavr32 submodule points to btrailor/libavr32 fork with CDC changes
- **BUT libavr32 is NOT populated - cannot build without submodule init**
- Has development documentation for CDC grid work
- 129 commits BEHIND monome/dev - significantly outdated

---

### 5. cdc-support-clean
**Commit:** 2dbe1408 - "Add USB CDC support for modern monome grids"
**Version:** BEES 0.7.2 (maj=0, min=7, rev=2)
**Status:** 4 commits ahead of monome/dev, 129 behind

**libavr32:**
- **EMBEDDED** (not a submodule) - full libavr32 source in tree
- Commit: f464380 - "Add debug output for transport selection and read functions"
- Contains CDC driver implementation in `libavr32/src/usb/cdc/`
- Contains FTDI driver in `libavr32/src/usb/ftdi/`
- Has transport abstraction in `libavr32/src/monome.c/h`

**CDC/FTDI Status (MOST COMPLETE):**
- Full CDC implementation embedded in libavr32:
  - `cdc.c`, `cdc.h` - CDC driver
  - `uhi_cdc.c`, `uhi_cdc.h` - USB host interface for CDC
  - `ftdi.c`, `ftdi.h` - FTDI driver
  - `uhi_ftdi.c`, `uhi_ftdi.h` - USB host interface for FTDI
- `monome.c` has `monome_check_transport()` for transport switching
- No aleph-level monome_transport.c (handled at libavr32 level)

**Scene/Beekeep:**
- Basic beekeep directories
- Has development docs
- No scene conversion tools

**Build Status:**
- Makefile: no
- apps/bees/Makefile: yes
- config.mk: yes
- version.mk: yes

**Unique Value:**
- **Most complete CDC implementation** - libavr32 fully embedded with CDC drivers
- Self-contained (no submodule dependency for libavr32)
- Debug output for transport selection
- **But:** Only BEES 0.7.2, 129 commits behind upstream
- Best reference for CDC driver implementation details

---

### 6. bees-1.0-dev-v0.8
**Commit:** bee18b7f - "Establish clean development baseline"
**Version:** BEES 0.7.2 (maj=0, min=7, rev=2)
**Status:** 3 commits ahead of monome/dev, 129 behind

**libavr32 Submodule:**
- URL: https://github.com/monome/libavr32.git
- Commit: a1376d6308b7ae7efef9ff878d7f2acd36959619 (not initialized)

**CDC/FTDI Status:**
- Only basic FTDI support
- No CDC transport abstraction

**Scene/Beekeep:**
- Basic beekeep directories
- Has development docs
- No scene conversion tools

**Build Status:**
- Makefile: no
- apps/bees/Makefile: yes
- config.mk: yes
- version.mk: yes

**Unique Value:**
- Minimal clean baseline
- Only 3 commits ahead of monome/dev
- "slew sync" removed from lines, varilines, waves
- Not particularly valuable - superseded by other branches

---

### 7. beekeep-m1
**Commit:** 1739d853 - "Update beekeep binaries with module dropdown and extension fixes"
**Version:** BEES 0.8.3 (maj=0, min=8, rev=3)
**Status:** 20 commits ahead of monome/dev, 129 behind

**libavr32 Submodule:**
- URL: https://github.com/monome/libavr32.git
- Commit: f46438086e63a132b9ca9307718950dac109b64e (not initialized)

**CDC/FTDI Status:**
- Has monome_transport.c/h with FTDI+CDC abstraction
- `usb/cdc/cdc.h` present
- Similar CDC support to main/develop

**Scene/Beekeep (MAJOR FEATURE):**
- `utils/beekeep/` with enhanced M1 Mac support
- `BEEKEEP_M1_BUILD_SUMMARY.md` - Documentation
- `development/malloc_optimization/` - Memory optimization work
- Module dropdown selector in beekeep
- Scene loading improvements for macOS
- `build-output/` directory with build artifacts

**Key beekeep changes:**
- macOS ARM64 binaries
- Embedded DSP parameter descriptors
- Scene loading and UI improvements
- CDC dynamic network support
- Path handling fixes
- Error checking improvements

**Build Status:**
- Makefile: yes
- config.mk: yes
- version.mk: yes
- Has `build-output/` directory

**Unique Value:**
- **Best branch for M1 Mac beekeep development**
- Contains actual beekeep M1 build artifacts
- Scene loading fixes for macOS
- CDC network support in beekeep
- malloc optimization research

---

## Cross-Branch Comparison

### BEES Version Matrix

| Branch | Version | Ahead | Behind | libavr32 State |
|--------|---------|-------|--------|----------------|
| main | 0.8.3 | 29 | 0 | Submodule (uninit) |
| develop | 0.8.3 | 63 | 0 | Submodule (uninit, aleph-cdc-compat) |
| dev | 0.8.1 | 0 | 0 | Submodule (uninit) |
| cdc-dev | 0.8.2 | 30 | 129 | Fork (uninit, cdc-transport) |
| cdc-support-clean | 0.7.2 | 4 | 129 | Embedded |
| bees-1.0-dev-v0.8 | 0.7.2 | 3 | 129 | Submodule (uninit) |
| beekeep-m1 | 0.8.3 | 20 | 129 | Submodule (uninit) |

### CDC Support Matrix

| Branch | monome_transport | cdc.h | FTDI+CDC | libavr32 CDC | Complete |
|--------|-----------------|-------|----------|--------------|----------|
| main | yes | yes | yes | no (uninit) | Partial |
| develop | yes | yes | yes | no (uninit) | Partial |
| dev | no | no | no | no | None |
| cdc-dev | no | no | yes (direct) | no (uninit) | Partial |
| cdc-support-clean | no | yes | yes | yes (embedded) | Most |
| bees-1.0-dev-v0.8 | no | no | no | no | None |
| beekeep-m1 | yes | yes | yes | no (uninit) | Partial |

### Scene Conversion Matrix

| Branch | scene_convert.c | Op Mapping | Output Changes | Python Tools | Shell Scripts |
|--------|----------------|------------|----------------|--------------|---------------|
| main | no | no | no | no | no |
| develop | yes (stub) | yes | yes | yes (2) | yes (2) |
| dev | no | no | no | no | no |
| cdc-dev | no | no | no | no | no |
| cdc-support-clean | no | no | no | no | no |
| bees-1.0-dev-v0.8 | no | no | no | no | no |
| beekeep-m1 | no | no | no | no | no |

---

## Concrete Findings

### BEES Build Status
- **BEES 0.8.3 firmware has been built successfully** (hex/elf found in detached HEAD)
- The build was done in the main working tree (detached at origin/main)
- File: `/Users/brettgershon/aleph-repo/apps/bees/aleph-bees.hex` (509KB)
- File: `/Users/brettgershon/aleph-repo/apps/bees/aleph-bees.elf` (302KB)
- Build requires AVR32 toolchain (not locally installed) or Docker
- Docker build instructions exist in BUILD.md

### libavr32 Submodule Issues
- **ALL branches** have unpopulated libavr32 submodules (except cdc-support-clean which embeds it)
- `main`, `develop`, `dev`, `beekeep-m1` point to monome/libavr32
- `cdc-dev` points to btrailor/libavr32 fork (cdc-transport branch) but NOT initialized
- `cdc-support-clean` has **embedded libavr32** with CDC implementation at commit f464380

### CDC/FTDI Implementation Details

**cdc-support-clean (most complete):**
- libavr32 contains full CDC stack: cdc.c, uhi_cdc.c, ftdi.c, uhi_ftdi.c
- monome.c has `monome_check_transport()` for runtime switching
- USB host interface handles both FTDI and CDC enumeration

**main/develop/beekeep-m1 (transport abstraction):**
- Aleph-level `monome_transport.c` provides unified interface
- Function pointer table switches between FTDI and CDC implementations
- `eTransportFTDI` and `eTransportCDC` enum
- Depends on libavr32 having CDC support (not initialized)

**cdc-dev (direct integration):**
- No transport abstraction at aleph level
- Direct CDC/FTDI calls in main.c
- `cdcConnect` and `ftdiConnect` flags track connection state
- libavr32 fork has CDC but submodule not initialized

### Scene Migration Status
- **develop branch** has the most complete scene migration infrastructure
- `OPERATOR_ID_MAPPING.h` documents 50+ operators, with 2 renames (ID 5 and 24)
- `OPERATOR_OUTPUT_CHANGES.h` tracks 5 operators that gained dummy outputs
- `scene_convert.c` is a **stub** - not fully implemented
- Python tools can scan and parse scenes for analysis
- Shell scripts can do version byte patching (0.7 to 0.8)
- **No fully working scene converter exists**

---

## Recommendations

### If you want to work on CDC grid support:
1. Start with **cdc-support-clean** - has the most complete embedded CDC implementation
2. Consider cherry-picking CDC changes into **main** or **develop**
3. The cdc-dev forked libavr32 might have additional changes worth reviewing

### If you want to build firmware:
1. **main** or **develop** are the best targets (BEES 0.8.3)
2. Need to initialize libavr32 submodules first
3. Use Docker for building (no local AVR32 toolchain)
4. Pre-built hex exists for 0.8.3 in detached HEAD

### If you want to work on scene migration:
1. **develop** has all the research and mapping done
2. `scene_convert.c` needs actual implementation (currently stub)
3. Python tools are useful for analysis
4. Version byte conversion script exists but is basic

### If you want M1 Mac beekeep:
1. **beekeep-m1** has the latest binaries and fixes
2. Contains actual build artifacts
3. Scene loading improvements for macOS

### Branch consolidation suggestion:
- **main** appears to be the integration branch (cleanest)
- **develop** has the most experimental features
- Consider merging develop's scene conversion into main
- Consider merging cdc-support-clean's embedded libavr32 approach

---

## Appendix: libavr32 Submodule Commit Details

| Branch | libavr32 Commit | Source | Initialized |
|--------|----------------|--------|-------------|
| main | f464380 | monome/libavr32 | no |
| develop | 02469a2 | monome/libavr32 (aleph-cdc-compat) | no |
| dev | a1376d6 | monome/libavr32 | no |
| cdc-dev | 4389790 | btrailor/libavr32 (cdc-transport) | no |
| cdc-support-clean | f464380 | Embedded | yes |
| bees-1.0-dev-v0.8 | a1376d6 | monome/libavr32 | no |
| beekeep-m1 | f464380 | monome/libavr32 | no |

---

*Analysis complete.*
