# libavr32 CDC Grid Diff — Verdict Summary

**Review date:** 2026-07-04  
**Submodule:** `aleph/libavr32` @ `f464380` (detached)  
**Files reviewed:** 10 in `libavr32` + 3 related in parent `aleph` repo

## Verdict: Safe to commit, with 3 checks/fixes first.

The uncommitted `libavr32` changes form a single coherent effort: replacing an over-abstracted function-pointer transport layer with a simple `use_cdc` conditional dispatch and completing the USB CDC host driver so modern monome grids work over CDC instead of FTDI.

## What changed

- **`conf/conf_usb_host.h`** — CDC is now first in the USB class list; FTDI/MIDI callbacks are wired; MSC support dropped.
- **`events.c/h`** — `kEventCdcConnect/Disconnect` renamed to generic `kEventSerialConnect/Disconnect`; added `events_flush()`.
- **`monome.c/h`** — Core rewrite: `use_cdc` inline dispatch, `monome_setup_mext()`, `monome_transport_read()`, and all TX/RX paths go through the new abstraction.
- **`cdc.c/h`** — CDC driver now opens/closes the port, defaults to 115200 8N1, deduplicates plug events, and bootstraps the monome layer.
- **`uhi_cdc.c/h`** — Added `uhi_cdc_open/close/is_open` helpers and line-coding storage.
- **`ftdi.c`** — Minor, non-breaking.

## Good news

- The CDC path is properly gated: `use_cdc` defaults to 0 (FTDI); CDC is selected only by `cdc_setup()` or ASCII descriptor detection.
- The monome poll timer change in `app_timers.c` (1 ms → 20 ms) matches the audit doc fix for event-queue thrash.
- The implementation aligns with `01-upstream-architecture-map.md` and `04-grid-scene-bug-analysis.md`.

## Things to fix first

1. **`setup_40h()` and `setup_series()` force `use_cdc = 1;`** — this looks wrong for legacy FTDI grids. Gate or remove it.
2. **`monome_led_set` / `monome_led_toggle` were renamed** to `monome_grid_led_set` / `monome_grid_led_toggle`. Update all callers in `apps/` and `avr32/`.
3. **`UHI_MSC` was removed** — confirm USB mass storage was intentionally dropped.

## Parent-repo changes

- `app_timers.c` 20 ms poll — keep with the CDC commit.
- `op_pool.h` BEEKEEP pool sizing and `op_ww.c` `rand()`→`rnd()` — unrelated; commit separately.

## Report files

- Full review: `/Users/brettgershon/.openclaw/workspace/projects/aleph/.context/LIBAVR32_DIFF_REVIEW_2026-07-04.md`
- This summary: `/Users/brettgershon/.openclaw/workspace/projects/aleph/.context/LIBAVR32_DIFF_REVIEW_SUMMARY.md`
