# Aleph Bees — Memory

## Decisions
- Two active CDC branches:
  - `cdc-grid-on-stable` (0.7.1): fully functional, all bugs fixed.
  - `cdc-grid-on-0.8.1` (0.8.1): clean build succeeds, CDC support ported; needs hardware flash test.
- CDC transport layer ported from `libavr32/src/usb/cdc/*`.
- Added `monome_setup_mext()` and `monome_transport_read()` declarations for 0.8.x.

## Constraints
- Docker-based AVR32 toolchain required (`aleph-builder`, linux/amd64).
- `monomeLedBuffer` is a pointer in 0.8.x (was array in 0.7.1); added `defaultLedBuffer[MONOME_MAX_LED_BYTES]`.
- `uhi_cdc.h` must include `uhc.h` for type definitions.

## Reusable Patterns
- CDC port workflow: diff CDC branch vs baseline → copy changes → fix API shifts → build → test.
- Use `CDC_DIFF_INVENTORY.md` to enumerate exact files changed.

## Tooling & Environment
- Docker image: `aleph-builder`
- Host: Brett-Mac-Studio (Apple Silicon)
- Hex output: `apps/bees/aleph-bees-0.8.1-dbg.hex`

## Notes
- Build sizes for 0.8.1-dbg: text 0x285fc, data 0x1ce0, bss 0x4030978.

## 2026-07-14 monome_transport cleanup
- Cleaned stale `monome_transport.c` references and files from all four worktree branches (cdc-dev, beekeep-m1, main, develop).
- All `.gitmodules` updated to `btrailor/libavr32` fork. All submodules initialized and pushed to remote.
- **Follow-up needed**: `beekeep-m1` and `main` pin `f4643808` (older commit on `aleph-develop-substrate`). Branch head is `162b653` (used by `cdc-grid-on-0.8.1`). Update both pins to `162b653` when ready.
- See `.context/STATE.md` → "Open follow-ups" for details.
