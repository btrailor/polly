# CDC Branch vs 0.8.1 Baseline — Complete Diff Inventory

**Date:** 2026-06-05 20:15 EDT
**Branch:** `cdc-grid-on-0.8.1` (HEAD `f2a3eea2`, libavr32 HEAD `f464380`)
**Baseline:** `2275cd49` (working firmware, libavr32 `a1376d63`)

## Aleph Repo Changes (Tiny — 3 files, 29 lines)

| File | Change |
|------|--------|
| `apps/aleph_avr32_src.mk` | +4 lines: registers `cdc.c`, `uhi_cdc.c` build paths |
| `apps/bees/src/app_timers.c` | 2 lines: `monome_poll_timer_callback` now calls `monome_transport_read()` instead of `ftdi_read()` directly |
| `avr32/src/main.c` | +23 lines: `cdcConnect` flag, `handler_CdcConnect` (with `delay_ms(50)`), `handler_CdcDisconnect`, registrations for `kEventSerialConnect`/`Disconnect`, `check_startup()` replay of `kEventSerialConnect` if grid was plugged at boot |

### app_timers.c WIP (uncommitted)
- `timers_set_monome`: `monomePollTimer` 1ms → 20ms (good fix Brett applied)

### main.c handler_CdcConnect (concerning)
```c
static void handler_CdcConnect(s32 data) {
  if(!launch) { cdcConnect = 1; }
  // delay to let scene loading + bfin_enable() complete before grid activates
  // prevents feedback loops during net_send_params() that overwhelm DSP
  delay_ms(50);   // ← runs in main event loop
  cdc_setup();
}
```
This handler also adds a 50ms blocking delay BUT only fires on connect event — not periodic.

## libavr32 Submodule Changes (Large — 13 files, 767 lines added)

### 22 commits between baseline `a1376d63` and CDC HEAD `f464380`
Most are debug-print additions and incremental CDC integration. Key commits:
- `bc43976` Add CDC wrapper implementation for modern monome grids
- `776f91b` Add CDC events to event system
- `3b502e0` Add CDC to USB host configuration
- `80ab775` Implement transport abstraction layer in monome.c
- `8b3f9ed` Add VID 0x0483 support for modern monome grids (2021+)
- `5bf1123` Enable USB debug messages for connection diagnostics
- `c700eba` Simplify modern grid detection: assume 128 grid, skip problematic query
- `f464380` Add debug output for transport selection and read functions (latest)

### Files Modified
| File | Lines | Notes |
|------|-------|-------|
| `conf/aleph/conf_usb_host.h` | 3 | CDC config |
| `conf/conf_usb_host.h` | 3 | CDC config |
| `src/events.h` | 3 | New: `kEventCdcConnect`/`Disconnect` (later renamed to `kEventSerialConnect`/`Disconnect` in WIP) |
| `src/monome.c` | 282 | Transport abstraction layer + extra debug |
| `src/monome.h` | 3 | New: `monome_check_transport`, `monome_transport_read` |
| `src/usb.c` | 21 | Debug prints uncommented in `usb_connection` / `usb_enum` |
| **`src/usb/cdc/cdc.c`** | **150 (new)** | CDC wrapper |
| **`src/usb/cdc/cdc.h`** | **46 (new)** | Header |
| **`src/usb/cdc/uhi_cdc.c`** | **283 (new)** | USB host interface for CDC |
| **`src/usb/cdc/uhi_cdc.h`** | **43 (new)** | Header |
| `src/usb/ftdi/ftdi.c` | 14 | Added `print_dbg("ftdi_read() called")` (later commented in WIP) + `if(ftdiConnect)` guard in rx callback |
| `src/usb/ftdi/uhi_ftdi.c` | 4 | minor |
| `src/usb/hid/uhi_hid.c` | 3 | minor |

### Major WIP Changes (uncommitted in libavr32, on top of `f464380`)
| File | Lines | Type |
|------|-------|------|
| `src/monome.c` | 558 | **REFACTOR**: replaces function-pointer transport table with simpler `use_cdc` flag dispatch |
| `src/events.h` / `src/events.c` | 40 | Renames `kEventCdcConnect` → `kEventSerialConnect`; adds `events_flush()`; init reseats handler table inside `init_events()` |
| `src/usb/cdc/cdc.c` | 68 | Adds dedup guard in `cdc_change`; adds `cdc_was_plugged()`; comments out `print_dbg` in `cdc_read` hot path |
| `src/usb/cdc/uhi_cdc.c` | 34 | Adds NULL guards in `uhi_cdc_read`/`uhi_cdc_write` |
| `src/usb/ftdi/ftdi.c` | 2 | Comments out `print_dbg` in `ftdi_read` hot path |

## Periodic Sources of `set_param_value` calls (with no grid attached)

### Things that fire at fixed interval, with or without grid
1. **`monomePollTimer` (20ms)** → calls `monome_transport_read()` → dispatches via `use_cdc` flag → defaults to `ftdi_read()` at boot
   - `ftdi_read()` initiates a UHC bulk transfer to non-existent FTDI device
   - If transfer NAKs/times out, `ftdi_rx_done` callback fires with `rxBytes = 0` (subtracts `FTDI_STATUS_BYTES`) — should be safe
   - **WIP guard added**: `if (ftdiConnect) { ... }` around `monome_read_serial()` call in rx callback
   - **Status:** likely benign in WIP, was noisy before

2. **`monomeRefreshTimer` (50ms)** → calls `monome_grid_refresh()`
   - Checks `monomeFrameDirty` quadrant flags
   - **If any quadrant is dirty**, calls `transport->tx_busy()` in a `while(busy)` spinlock until transmit complete
   - **No grid attached AND transport defaults to FTDI**: `ftdi_tx_busy()` returns 0 → loop exits → nothing transmitted → safe
   - BUT: if `monomeFrameDirty` gets set somehow (which the scene's grid ops will do — they push LED buffers), this CAN call into FTDI/CDC write paths that don't have devices
   - **Critical:** scene's grid ops `op_monome_grid_classic` and `op_monome_grid_raw` set `monomeFrameDirty` whenever the scene runs LED updates

3. **`adcPollTimer`** → standard, not CDC-related
4. **`midiPollTimer`** → standard, not CDC-related

### The 47↔73 Param Oscillation — What Could Cause It Without Grid Attached?

Hypothesis path:
1. Scene loads → `net_send_params()` fires every param
2. Some op connections form a cycle that wasn't reachable in pure 0.8.1 because the grid was never registering connect events
3. CDC infrastructure on `cdc-grid-on-0.8.1` may be setting `monomeConnectMain` or firing `kEventMonomeConnect` at boot via `check_startup()` even without hardware
4. Scene's grid ops then run, setting `monomeFrameDirty`, which triggers `monome_grid_refresh` actions
5. Those actions may push events that trigger param changes that feed back into op inputs

**Smoking gun candidate:** `check_startup()` in `main.c`:
```c
if(cdc_was_plugged()) {
  e1.type = kEventSerialConnect;
  event_post(&e1);
}
```
- `cdc_was_plugged()` returns the static `cdcPlugged` flag in `cdc.c`
- `cdcPlugged` is set in `cdc_change(dev, plug=true)` — fires from USB interrupt at enumeration
- **Even without grid attached**, the boot enumeration sequence might fire `cdc_change` once (perhaps from internal CDC state init?) — needs verification
- If so, `kEventSerialConnect` posts → `handler_CdcConnect` calls `cdc_setup()` → which calls `check_monome_device_desc` → which (per `c700eba`) **assumes a 128 grid even with junk strings** and calls `monome_connect_write_event()` → posts `kEventMonomeConnect` → app handler `handler_MonomeConnect` calls `net_handle_monome_connect()` → which sets `mgrid->op->status = kStatusConnected` → scene's grid op activates → starts pushing LED data → `monomeFrameDirty` set → refresh timer fires → triggers TX through non-existent CDC device

**This is the most likely root cause.** The "simplify modern grid detection" commit (`c700eba`) removed the validation step that would have rejected enumeration-on-empty-bus, causing a fake grid to register as connected.

## Recommended Fix (Hypothesis to Test)

**Path A (narrow):** In `check_monome_device_desc`, gate the modern-grid assumption on at least one of:
- A valid `monome` manufacturer string
- A serial that looks like a monome serial (e.g., starts with `m` followed by digits)
- Not the static fallback `"cdc001"` that `uhi_cdc_get_strings` hands back when no real device is enumerated

**Path B (verify first):** Add a one-line check at the very start of `handler_CdcConnect`: log whether `cdc_was_plugged()` was true at boot. Flash, boot WITHOUT grid, watch serial — confirm whether a phantom CDC connect event is firing.

**Path C (deeper):** Trace `cdc_change` callers — is there any path where it fires `plug=true` at boot without a real device on the bus? Check `uhi_cdc_install` → `uhi_cdc_enable` chain and whether it runs even when no USB device is present.

## Next Steps
1. Get user verification of which scenes/conditions trigger the 47↔73 spam (does it happen on every scene or only Snaring-class? Does it happen with a fresh-boot empty bus?)
2. Add ONE diagnostic `print_dbg("\r\n cdc_change: plug=%d", plug)` to `cdc_change()` 
3. Build, flash, boot WITHOUT grid, watch serial
4. If cdc_change fires unexpectedly → root cause confirmed → fix `check_monome_device_desc` to reject the fallback strings
5. If cdc_change does NOT fire → the source is elsewhere; need deeper trace
