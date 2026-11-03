# CDC Grid Investigation Plan - Aleph Synth Firmware

## Investigation Status (2026-06-05 Evening)

### Phase 0: Pre-Investigation (COMPLETED)
- [x] Identify exact branch: `cdc-grid-on-0.8.1`
- [x] Identify exact commit range: `2275cd49` (baseline) → `f2a3eea2` (CDC branch)
- [x] Build pure 0.8.1 baseline → 467,757 bytes (matches shipped hex)
- [x] Confirm CDC branch builds: 475,929 bytes (+8,172 bytes)

### Phase 1: Inventory (COMPLETED)
- [x] Full diff inventory: Aleph repo = 3 files, 29 lines; libavr32 = 13 files, ~767 lines
- [x] Key files identified: `cdc.c`, `cdc.h`, `uhi_cdc.c`, `monome.c` (transport layer), `events.h`, `app_timers.c`

### Phase 2: Reproduce Baseline (COMPLETED - CRITICAL FINDING)
- [x] Build 0.8.1 baseline at `2275cd49` (byte-identical to shipped hex)
- [x] Flash and test on hardware → `Snaring_1a` loads perfectly, controls responsive
- [x] **CONFIRMED**: Bug is in CDC port, not baseline 0.8.1
- [x] **CRITICAL DISCOVERY**: Bug occurs even with NO GRID PLUGGED IN
  - Serial output shows memory corruption during scene initialization
  - Corrupted strings: "`bel: hz0Slew`", "`scaler_integratotype`", "`ng integrator scaler`"
  - Function: `scaler_integrator_in` with `x: 0x76000000`
  - This means: CDC code path is corrupting memory even when idle

### Phase 3: Additive Bisection (IN PROGRESS)
- [x] H1: Timer fix applied (1ms → 20ms) — partial win, fixed grid lag but not scene load
- [x] H2: Param debug commit `6e2c7334` investigated — NOT present on CDC branch (no-op)
- [x] H3: Revert param debug on CDC branch — done, build succeeded (484,963 bytes)
- [ ] **NEXT**: Flash current build (debug removed) and test Snaring_1a
- [ ] **ALTERNATE**: Trace `scaler_integrator_in` to find memory corruption source

### Phase 4: Fix (PENDING)
- [ ] Identify root cause of memory corruption in `scaler_integrator_in`
- [ ] Apply minimal fix
- [ ] Build with `make R=1` (release, 467,757-byte target)
- [ ] Flash and verify
- [ ] Commit with docs

## Key Findings

### Bug Manifestations
1. **Black screen on boot** → FIXED: NULL deref `monomeLedBuffer` uninitialized
2. **Dead controls before/after grid connect** → FIXED: `print_dbg` spam in `handle_MonomeGridKey`
3. **Scene load lockup** (`Snaring_1a`) → IN PROGRESS: memory corruption in `scaler_integrator_in`
4. **Grid lag before scene load** → FIXED: 1ms poll timer → 20ms
5. **Glitchy controls after scene load** → UNRESOLVED (likely related to #3)

### Hardware Evidence
- Baseline 0.8.1: smooth boot, Snaring_1a loads fine
- CDC branch: corrupted serial output during integrator init even without grid
- Corruption pattern: strings overlap/garbled, suggesting stack overflow or buffer overrun

### Code Changes Under Suspicion
- `libavr32/src/monome.c`: +282 lines (transport abstraction, CDC/FTDI dual path)
- `libavr32/src/usb/cdc/cdc.c`: new file (150 lines)
- `libavr32/src/usb/cdc/uhi_cdc.c`: new file (283 lines)
- `libavr32/src/events.h`: `MAX_EVENTS` 40→128
- `apps/bees/src/app_timers.c`: timer values changed
- `avr32/src/main.c`: +23 lines (CDC init?)

## Branch Structure (if bisection needed)
```
081-baseline (2275cd49)
  └── step-1-cdc-build
    └── step-2-cdc-event
      └── step-3-cdc-usb
        └── step-4-monome-transport
          └── step-5-cdc-handlers
            └── step-6-monome-poll
              └── step-7-full-cdc (f2a3eea2)
```

## Next Steps (Tomorrow)

**Option A**: Flash current build (param debug removed) → test Snaring_1a
**Option B**: Trace `scaler_integrator_in` to find what changed between baseline/CDC
**Option C**: Apply 3 audit fixes (handler.c:125-131, uhi_cdc.c:225,236, events.c:24) in one flash

## Files
- `/Users/brettgershon/aleph-repo/` — working directory (cdc-grid-on-0.8.1 branch)
- `/Users/brettgershon/aleph-081-baseline/` — clean baseline (DO NOT MODIFY)
- Build command: `docker run --rm --platform=linux/amd64 -v "$(pwd):/aleph" -w /aleph/apps/bees aleph-builder bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make"`
- Release build: `make R=1` (467,757 bytes)
