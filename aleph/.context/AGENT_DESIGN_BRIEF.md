# Aleph Bees — Agent Design Brief

**Date:** 2026-07-31  
**Purpose:** Reference document for designing a specialized agent workspace for monome Aleph firmware work.  
**Sources:** `~/.openclaw/workspace/projects/aleph/.context/`, `~/aleph`, vault 20-active, workboard, memory, TOOLS.md.

---

## 1. What the Aleph project actually is

### 1.1 Hardware
The **monome Aleph** is a standalone sound computer / DSP platform with two processors:
- **Atmel AVR32 UC3A0512** — the "controller": handles screen, encoders, switches, USB host, SD card, I2C, CV input, and communication with the DSP.
- **Analog Devices Blackfin BF533** — the "DSP": handles audio I/O and DSP processing.

The controller boots from internal flash and loads `.ldr` DSP module images over SPI at runtime. A custom bootloader allows flashing new controller firmware from SD card.

### 1.2 Firmware
- **Repository:** `~/aleph` (canonical, non-iCloud). GitHub remote is `btrailor/aleph`; upstream is `monome/aleph`.
- **Branch model (per `GIT_STRATEGY.md`):** only `main` and `develop` long-lived on GitHub; feature branches archived as `archive/*` tags.
- **libavr32 submodule:** hardware abstraction library. Currently points to `monome/libavr32` `main` (commit `b37dc3f`). Local worktree sometimes drifts to `162b653` (btrailor `aleph-develop-substrate` branch) for CDC work.

### 1.3 The BEES app
`apps/bees/` is the main controller application. It is a general-purpose, dynamic patching environment for control-rate operators and DSP modules. It has been the primary target of all recent work.

Other apps under `apps/`:
- `apps/mix/` — simpler mixer app (historically, rarely built recently)
- `apps/picolisp/`
- `apps/asf/` — Atmel Software Framework bits

The current active work focuses almost exclusively on `apps/bees`.

### 1.4 Scene files
- Scenes live on the SD card as `.scn` files.
- A scene contains: name, DSP module name/version, bees version, operator network (inputs/outputs/params), and presets.
- Recent work is dominated by **loading 0.7.1 release scenes on 0.8.x firmware**.

---

## 2. Build system and toolchain

### 2.1 Docker-based AVR32 build
**Command (current, from `TOOLS.md` and `BUILD.md`):**
```bash
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
cd ~/aleph

# Build in /tmp inside the container for performance, copy artifacts back
docker run --rm --platform linux/amd64 \
  -v "$(pwd):/host" -w /tmp \
  aleph-builder:latest bash -c \
  'cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees && export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make && cp aleph-bees.hex aleph-bees.elf /host/apps/bees/'
```

- **Image:** `aleph-builder:latest` (linux/amd64). Restored from `/volume1/docker/aleph-builder-backup.tar.gz` on the NAS.
- **Toolchain inside container:** `/root/avr32-toolchain-linux/bin`
- **Output artifacts:** `apps/bees/aleph-bees.hex` (flashable), `.elf`, `.bin`, `.lss`, `.map`, `.sym`

### 2.2 Makefiles and source lists
- `apps/bees/Makefile` includes `../aleph_avr32_config.mk` and `../aleph_avr32_src.mk`.
- `apps/bees/config.mk` lists the BEES-specific C source files (alphabetized).
- `apps/aleph_avr32_src.mk` defines the low-level AVR32/ASF/libavr32 sources.
- **Historical gotcha:** `monome_transport.c` was removed upstream but remained referenced in `aleph_avr32_src.mk` — fixed 2026-05/07. New stale-reference bugs can reappear after upstream refactorings.

### 2.3 Build sizes (representative)
- 2026-07-28 build: `.text` 0x29ef8, `.data` 0x1c04, `.bss` 0x4031c74 (BSS is huge due to static/dynamic network allocations and DSP buffers; the `.elf` is ~67 MB but hex is ~500 KB).
- Older 2026-05-29 build: `.text` 0x29edc, `.data` 0x1ce4, `.bss` 0x8840 (before dynamic-network BSS expansion).

### 2.4 Emulator / test harness
- `utils/beekeep/` — headless test harness and SDL emulator for the Aleph controller.
- `make HEADLESS=1` → `beekeep-0.8.3`
- `./test-scenes.sh` — runs scene loads against the harness.
- `utils/avr32_sim/` — SDL visual emulator (`make -f Makefile.sdl` → `./aleph-sdl`).
- Cron job `aleph-test.sh` runs `utils/beekeep` tests daily at 9am and reports to Telegram topic 4 (aleph).

---

## 3. Known patterns, conventions, and gotchas

### 3.1 Git / submodule
- **Always run `git submodule update --init --recursive` after clone/branch switch.**
- The submodule URL has flipped between `monome/libavr32` and `btrailor/libavr32` several times. The canonical direction is `monome/libavr32` `main`.
- Local worktree often shows `M libavr32` because the checked-out commit `162b653` differs from the pinned commit `b37dc3f`.
- Do **not** force-push public branches unless explicitly authorized.

### 3.2 Coding constraints for AVR32
- **Stack is only 4 KB.** Large local arrays must be `static` or BSS. The 2026-07-29 scene converter initially crashed because it put 2.5 KB of arrays on the stack.
- **Heap is small and fragments easily.** Dynamic network expansion (`alloc_mem(128)`) hangs on hardware when the heap is fragmented. Recent fix: pre-allocate `INITIAL_OPS_SIZE=32` instead of 16.
- **Serial buffer is small.** Verbose `print_dbg` floods scrollback. Remove debug prints before flashing.
- **Flash size is a hard ceiling.** Adding too much debug code can push `.text` past capacity and crash before USB initializes.

### 3.3 Scene conversion rules
- 0.7.1 release scenes actually embed beesVersion 0.4.x/0.5.x, **not** 0.7.1. Version detection uses `maj==0 && min<8`.
- Five operators gained dummy outputs in 0.8.x: **Bignum (26), Screen (27), MidiOutNote (32), Bars (37), MidiOutCC (49), plus Bars8 (48).**
- Output-node remapping is an **array insertion** problem: the `target` (global input index) does not change, but the slot positions do.
- 12 operators have different pickle (state) sizes in 0.7.1 vs 0.8.x; for mismatched operators `net_unpickle` now skips the old-sized state bytes rather than calling the 0.8.x unpickler.
- `net_detect_legacy_format()` uses 0.8.x size tables and misaligns on 0.7.1 data; it is bypassed for pre-0.8 scenes.

### 3.4 CDC grid support
- Modern monome grids (2021+) use USB-CDC serial-over-USB, not FTDI.
- The Aleph only has CDC path available for grid communication in this setup.
- Key files: `libavr32/src/usb/cdc/cdc.c/h`, `libavr32/src/monome.c/h`, `apps/bees/src/net_monome.c`, `apps/bees/src/app_timers.c`.
- Event names changed upstream: `kEventCdcConnect` → `kEventSerialConnect`, `kEventCdcDisconnect` → `kEventSerialDisconnect`.

### 3.5 Hardware test loop
- Typical cycle: edit C source → Docker build → copy `.hex` to SD card `app/` folder → power-cycle Aleph with mode switch held → load hex → test scene → capture serial debug.
- Serial debug is at 115200 or 57600 baud depending on build; modern USB-CDC device appears as `/dev/tty.usbmodem*`.
- `print_dbg` output is the primary diagnostic channel on hardware.

---

## 4. Prior work sessions and their outcomes

### 2026-05-27 — Real AVR32 firmware build
- Located `aleph-builder` Docker image on NAS and produced first valid `aleph-bees.hex`.
- Required many manual hacks; Brett corrected the agent to delegate to subagents instead of grinding manually.

### 2026-05-28 — Clean build + CDC implementation
- Achieved byte-for-byte reproducible build.
- Forked `libavr32` to `btrailor/libavr32:aleph-cdc-compat` with full CDC driver implementation.
- Updated `.gitmodules` to fork.
- CDC read/write working; +616 bytes text.

### 2026-05-29 — Branch analysis
- Mapped 7 branches (`main`, `develop`, `dev`, `cdc-dev`, `cdc-support-clean`, `bees-1.0-dev-v0.8`, `beekeep-m1`).
- Determined `cdc-support-clean` had most complete embedded CDC, `develop` had scene conversion stubs, `beekeep-m1` had M1 Mac support.

### 2026-07-04 to 2026-07-14 — Repo hardening / branch consolidation
- Canonicalized repo at `~/aleph` (moved out of iCloud).
- Deduplicated `monome_transport.c` across branches.
- Re-pinned `libavr32` to `monome/libavr32` `main`.
- Archived one-off branches as `archive/*` tags.
- Wrote `GIT_STRATEGY.md` and `BUILD.md`.

### 2026-07-28 — Scene converter implementation
- Replaced stub `scene_convert.c` with full 0.7.1→0.8.x converter.
- Fixed `OPERATOR_OUTPUT_CHANGES.h` placeholder IDs and added `bars8`.
- Build clean; host-side simulation validated five test scenes.

### 2026-07-29 — Eight bug fix wave
- Bug 1: version detection `min==7` → `min<8`.
- Bug 2: converter was a stub — persisted full implementation.
- Bug 3: `OPERATOR_OUTPUT_CHANGES.h` incomplete.
- Bug 4: heap buffer overflow in `net_add_param` (`INITIAL_PARAMS_SIZE` 64→128, added capacity check).
- Bug 5: converter call site positioned after module name/version.
- Bug 6: operator pickle size mismatch — skip mismatched state bytes in `net_unpickle`.
- Bug 7: `net_detect_legacy_format` hang — bypass for pre-0.8 scenes.
- Bug 8 (partial): heap alloc hang during ops expansion — increased `INITIAL_OPS_SIZE` 16→32; `INITIAL_PARAMS_SIZE=128` reverted to 64 because it broke grid functionality.

### 2026-07-30 — Hardware validation
- Confirmed on hardware: converter runs, legacy format bypass works, pickle-mismatch skip works, operators 0-15 load correctly.
- Hit `alloc_mem(0x80)` hang at Op 16; resolved by `INITIAL_OPS_SIZE=32`.
- Build clean as of 2026-07-31 06:33; awaiting hardware test of `life.scn` with the new fix.

---

## 5. What kinds of tasks get sent to Aleph

| Category | Examples |
|----------|----------|
| **Firmware builds** | Docker build of `aleph-bees.hex`, verify clean, copy artifacts |
| **Scene compatibility** | Debug why 0.7.1 scenes load empty/misconnected; fix `scene_convert.c` |
| **Hardware debugging** | Serial capture, grid LED/input issues, heap hangs, flash failures |
| **CDC grid support** | Port or validate modern monome grid over USB-CDC |
| **Code changes** | Operator fixes, network memory expansion, version detection, event naming |
| **Repo maintenance** | Submodule pins, branch cleanup, deduplication, documentation |
| **Emulator tests** | Run `beekeep` test harness, add test fixtures, validate SDL build |
| **Documentation** | Build guides, test-scene guides, rollback records, unblock guides |

---

## 6. Existing agents that have handled Aleph work

There is **no dedicated Aleph specialist agent** yet. The work has been done by:
- **`main`** — the orchestrator / conductor; most recent deep work (2026-07 bugs) was driven directly by `main` or via short-lived subagents.
- **`infra-eng`** — Docker-based AVR32 firmware builds, flashing, hardware test loop.
- **`backend-arch`** — BEES scene format, operator/DSP changes between 0.7.1 and 0.8.x.
- **`devops-engineer`** — build reproducibility and artifact tracking.
- **`performance-tester`** — runtime validation on hardware.
- **`code-architect`** — reviewed build hacks and proposed proper fixes.
- **`the-cartographer`** — mapped repo structure and migration artifacts.

The `aleph-bees` workboard exists, but there is no agent whose `DOMAIN.md` / `SOUL.md` is permanently scoped to Aleph. The proposed agent would be the first one.

---

## 7. File structure and key source files

### 7.1 Workspace project files
```
~/.openclaw/workspace/projects/aleph/.context/
├── AGENTS.md                  # Collaborator roles
├── BOOTSTRAP.md               # Quick-start for CDC grid work
├── CDC_TEST_SCENE_GUIDE.md    # Beginner hardware test guide
├── CONTINUATION.md            # Handoff notes
├── LIBAVR32_DIFF_REVIEW_*.md  # Submodule change reviews
├── MEMORY.md                  # CDC porting decisions
├── OPERATOR_PICKLE_SIZES_0.7.1.md
├── PICKLE_EXTRACTION_PROCESS.md
├── REPO_AUDIT_2026-07-04.md
├── ROLLBACK_RECORD_2026-07-28.md
├── SCENE_CONVERSION_ANALYSIS.md
├── SCENE_CONVERT_IMPLEMENTATION_LOG.md
├── SCENE_CONVERT_INVESTIGATION_2026-07-29.md
├── SCENE_CONVERT_ROLLBACK_NOTES.md
├── STATE.md                   # Current status and bug list
├── UNBLOCK_GUIDE_2026-07-28.md
├── USB_MSC_RESEARCH_2026-07-05.md
├── WORKBOARD-SETUP.md
├── extract_pickles.py
├── gen_final_docs.py
├── pickle_analysis.json / .txt
├── struct_sizes.c / binary
└── reference-docs/
```

### 7.2 Repository files (`~/aleph`)
- **Top-level:** `BUILD.md`, `GIT_STRATEGY.md`, `README.md`, `Makefile`, `parse_scene.py`, `scan_scene.py`, `check_scene_version.py`
- **Build:** `apps/bees/Makefile`, `apps/aleph_avr32_config.mk`, `apps/aleph_avr32_src.mk`, `apps/bees/config.mk`, `apps/bees/version.mk`
- **BEES core:**
  - `apps/bees/src/scene.c` — scene load/save, version detection, converter hook
  - `apps/bees/src/scene_convert.c/h` — 0.7.1→0.8.x conversion
  - `apps/bees/src/net.c` — network unpickle, legacy detection, pickle mismatch skip
  - `apps/bees/src/dynamic_network.c/h` — dynamic arrays for ops/ins/outs/params
  - `apps/bees/src/param.c` — parameter handling, debug prints removed
  - `apps/bees/src/files.c` — SD/file loading
  - `apps/bees/src/app_timers.c` — main timer callback, CDC grid read
  - `apps/bees/src/op.c`, `op_pool.c`, `op_gfx.c`, `op_math.c` — operator registry
  - `apps/bees/src/ops/` — individual operators (e.g., `op_monome_grid_classic.c`, `op_life_classic.c`)
  - `apps/bees/src/OPERATOR_ID_MAPPING.h`, `OPERATOR_OUTPUT_CHANGES.h` — conversion tables
- **Emulator/tests:**
  - `utils/beekeep/`
  - `utils/avr32_sim/`
- **Scenes:**
  - `utils/release/scenes-0.7.1/` — 12 legacy scenes
  - `utils/release/scenes/` — 0.8.x scenes
- **libavr32 submodule:** `libavr32/src/monome.c/h`, `libavr32/src/usb/cdc/`, `libavr32/src/usb/ftdi/`

### 7.3 Scripts and cron
- `~/.openclaw/workspace/scripts/crons/aleph-test.sh` — daily emulator test

### 7.4 Vault
- `/Volumes/polly-workspace/vault/20-active/Bees Development.md` — brief vault-level note on Docker build and scene conversion.

---

## 8. Open issues and next steps

As of 2026-07-31 06:33:
1. **Hardware test pending** — flash latest `aleph-bees.hex` and load `life.scn` to verify the `INITIAL_OPS_SIZE=32` fix does not break grid behavior.
2. **Gate scene-load debug prints** behind `DEBUG_SCENE` macro (workboard card `ab53c3d6`).
3. **Move canonical repos out of iCloud** — mostly done; card `67d0dc2f` tracks final cleanup.
4. **Potential future work:** proper operator state conversion for the 12 mismatched operators (currently state is reset to defaults).
5. **libavr32 drift** — local worktree at `162b653` vs pinned `b37dc3f` needs reconciliation.

---

## 9. Agent design implications

A specialized Aleph agent should have:
- **Domain:** embedded AVR32 firmware, monome Aleph, BEES app, CDC grid, scene format.
- **Tools:** Docker build invocation, git/submodule handling, serial capture, hex flashing guidance.
- **Memory:** maintain `STATE.md`, `MEMORY.md`, and per-bug notes in `.context/`.
- **Workboard:** use the `aleph-bees` board; claim cards, heartbeat, complete with proof.
- **Preflight discipline:** path checks before `read`/`memory_get`, patch checks, plan checks, node health checks per `SOUL.md` §11.
- **Safety:** never live-edit `~/.openclaw/openclaw.json`; propose config changes in `workspace/proposals/`.
- **Reporting:** Telegram topic 4 (aleph) for cron/job announcements; concise human updates otherwise.
