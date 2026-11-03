# Aleph Emulator — Autonomous Work Tracker

## Goal
Get all existing 0.7.1 scenes operational on 0.8.x firmware with CDC grid support.
Work autonomously; surface blockers for Brett.

## Current State (2026-05-27)
- ✅ Emulator builds (headless + SDL)
- ✅ 92 test assertions pass (scene migration + USB sim)
- ✅ CDC/FTDI transport distinction implemented
- ✅ Scene conversion logic implemented (operator ID remapping)
- ⚠️ Scene conversion has TODOs: output index shifting, full network parsing
- ⚠️ Only 2 of 24 legacy scenes tested; 22 remain unvalidated
- ⚠️ No real `.scn` files loaded end-to-end yet
- ⚠️ Mock DSP returns "NONE" — module descriptors incomplete

## Open Tasks (prioritized)

### P1: Scene Migration ( Critical — blocks all scene loading )
- [ ] **T1.1**: Fix scene conversion output index shifting
  - `scene_convert.c:get_output_shift()` is stubbed for most ops
  - Need to complete `OPERATOR_OUTPUT_CHANGES.h` table
  - File: `apps/bees/src/OPERATOR_OUTPUT_CHANGES.h`
  
- [ ] **T1.2**: Validate all 24 legacy scenes load without errors
  - Location: `utils/release/scenes-0.7.1/`
  - Write test: load each → convert → verify no crash
  - Surface any scenes that fail conversion

- [ ] **T1.3**: Fix any scene-specific conversion bugs
  - Some scenes may use operators not in mapping table
  - Some may have edge cases in network topology

### P2: CDC Grid Integration ( Critical — modern hardware )
- [ ] **T2.1**: Test CDC transport with real serialosc protocol
  - Current CDC stub just captures bytes; doesn't parse serialosc
  - Need to verify LED frames render correctly via CDC path
  
- [ ] **T2.2**: Add CDC-specific test assertions
  - Test monome LED ops via CDC transport (not just FTDI)
  - Verify grid key events inject correctly over CDC

- [ ] **T2.3**: Document CDC vs FTDI differences for firmware
  - Which ops behave differently? (e.g., monome_grid_raw)
  - Any timing differences?

### P3: DSP Module Loading ( Important — audio functionality )
- [ ] **T3.1**: Complete mock DSP module descriptors
  - Current: waves (86 params), lines (95 params)
  - Need: all modules used in legacy scenes
  - Check: `utils/avr32_sim/src/bfin_mock.c`

- [ ] **T3.2**: Test scenes with DSP modules load correctly
  - Scenes like `dsyn_test.scn`, `stepwaves.scn` need DSP
  - Currently fails with "module descriptor not found"

### P4: End-to-End Testing ( Important — real usage )
- [ ] **T4.1**: Load a real 0.7.1 scene in emulator
  - Use SDL build: `./aleph-sdl`
  - Verify operators appear, network connects
  
- [ ] **T4.2**: Test grid interaction with loaded scene
  - Inject grid key events → verify operator responds
  - Check LED feedback renders correctly

- [ ] **T4.3**: Test preset recall
  - Scenes contain 32 presets
  - Verify preset switching updates parameters

## How to Run Tests
```bash
# Headless test suite
cd utils/beekeep
make HEADLESS=1 test-harness
./beekeep-test test/fixtures

# SDL build
cd ../avr32_sim
make -f Makefile.sdl
./aleph-sdl

# Scene conversion test (single scene)
cd utils/beekeep
./beekeep-test test/fixtures/legacy_0.7.1.scn
```

## Key Files
| File | Purpose |
|------|---------|
| `apps/bees/src/scene_convert.c` | Scene migration logic |
| `apps/bees/src/OPERATOR_ID_MAPPING.h` | Op ID remapping table |
| `apps/bees/src/OPERATOR_OUTPUT_CHANGES.h` | Output index shifts |
| `utils/avr32_sim/src/monome_transport_sim.c` | CDC/FTDI abstraction |
| `utils/avr32_sim/src/usb/cdc/cdc_sim.c` | CDC simulation stub |
| `utils/release/scenes-0.7.1/` | Legacy scene files |

## Decision Log
- **2026-05-27**: Scene conversion uses heuristic byte-scan; may miss edge cases. Full network parser is ideal but complex.
- **2026-05-27**: CDC transport mirrors FTDI API but uses separate buffer; no serialosc protocol parsing yet.

## Blockers (awaiting Brett)
- None currently.
