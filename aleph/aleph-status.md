# Aleph Emulator — Status Summary (2026-05-27)

## What Works

### Scene Loading
- ✅ All 12 legacy 0.7.1 scenes load successfully
- ✅ Scene conversion (0.7.1 → 0.8.x) remaps operator IDs correctly
- ✅ DSP modules load (aleph-lines, aleph-dsyn with 86/95 params)
- ✅ Operator counts: 12–32 per scene (verified all 12 scenes)

### Build System
- ✅ Headless: `make HEADLESS=1` → `beekeep-0.8.3`
- ✅ SDL: `make -f Makefile.sdl` → `aleph-sdl`
- ✅ Tests: `make test-harness` → `beekeep-test`

### USB Simulation
- ✅ FTDI transport: LED buffer capture, MIDI output capture
- ✅ CDC transport: separate buffer, distinct from FTDI
- ✅ Transport switching: `usb_sim_monome_connect_ftdi()` / `_cdc()`
- ✅ Event injection: grid keys, MIDI packets, connect/disconnect

### Test Results
- 92 assertions pass (34 scene migration + 58 USB sim)
- 0 failures in current test suite

## What's Partial / Needs Work

### Scene Conversion
- ⚠️ Output index shifting is incomplete (`OPERATOR_OUTPUT_CHANGES.h` has only 5 entries)
- ⚠️ Some operators may have gained outputs in 0.8.x that aren't in the shift table
- ⚠️ No end-to-end test of operator network functionality after conversion

### CDC Grid Integration
- ✅ Transport layer works (CDC vs FTDI distinct)
- ⚠️ No actual serialosc protocol parsing in CDC stub (just captures bytes)
- ⚠️ No test verifies LED frames over CDC path (only buffer capture)
- ⚠️ Modern grid detection (device descriptors) not implemented

### DSP / Audio
- ⚠️ Mock DSP exists but only waves (86 params) and lines (95 params) have descriptors
- ⚠️ Scenes requesting other DSP modules will fail (e.g., aleph-mono, aleph-waves)
- ⚠️ No audio processing in emulator (expected — it's a control simulator)

### Missing for Full Autonomy
- ❌ No automatic regression testing of real scenes (just manual `test-scenes.sh`)
- ❌ No test of preset recall (32 presets per scene)
- ❌ No test of grid interaction with loaded scenes
- ❌ No CI for SDL build (GitHub Actions only tests headless)

## Known Blockers for Brett
1. **Output index shifting table incomplete** — Need to verify all operators that gained outputs in 0.8.x. May cause network connections to point to wrong outputs in some scenes.

2. **DSP module coverage** — Only 2 of ~6 modules have descriptors. Need to add descriptors for: aleph-mono, aleph-waves, aleph-mix, etc.

3. **Real grid integration** — CDC stub doesn't parse serialosc. For actual modern grid testing, need libmonome or serialosc integration.

## How to Continue Autonomously

I can run `test-scenes.sh` periodically and report which scenes fail. But to go deeper (fix conversion bugs, add DSP descriptors), I need Brett's input on:
- Which operators definitely gained outputs in 0.8.x (from actual firmware history)
- Which DSP modules need descriptors added
- Priority: scenes vs grid vs DSP

## Quick Commands
```bash
cd utils/beekeep
make HEADLESS=1              # Build
./test-scenes.sh             # Test all legacy scenes
./beekeep-test test/fixtures # Run full test suite

cd ../avr32_sim
make -f Makefile.sdl         # Build SDL version
./aleph-sdl                  # Run visual emulator
```
