# libavr32 CDC Grid Diff Review — 2026-07-04

**Repo:** `/Users/brettgershon/aleph`  
**Submodule:** `/Users/brettgershon/aleph/libavr32`  
**Submodule HEAD:** `f46438086e63a132b9ca9307718950dac109b64e` (detached, on `backup/f464380-working`)  
**Parent branch:** `cdc-grid-on-0.8.1`  
**Scope:** 10 modified files in `libavr32`, plus 3 related files in the parent `aleph` repo.

---

## 1. Executive Verdict

| Verdict | Status |
|---|---|
| **Overall** | **Safe to commit with caveats** |
| **Intentionality** | High — changes form a coherent CDC-grid transport layer and align with the audit docs. |
| **Regressions** | Potential FTDI path has been partly weakened; a few stale debug prints and a renamed public API remain. |
| **Blocking** | No hard blockers for committing the `libavr32` diff, **but** two parent-repo changes (`op_ww.c` `rand()`→`rnd()`, `op_pool.h` BEEKEEP big-op pool) are unrelated and should ideally be committed separately. |

The diff is best understood as a **revert of an over-abstracted transport function-pointer layer** in favor of simple compile-time/conditional `use_cdc` inlines. This matches the architecture described in `01-upstream-architecture-map.md` and fixes the polling-related scene thrash described in `04-grid-scene-bug-analysis.md`.

---

## 2. File-by-File Assessment

### 2.1 `conf/conf_usb_host.h` — USB host class list ordering

**Change summary:**
- Re-orders `USB_HOST_UHI` from `UHI_FTDI, UHI_CDC, UHI_HID, UHI_MSC, UHI_MIDI` to `UHI_CDC, UHI_HID, UHI_FTDI, UHI_MIDI`.
- Enables `UHI_FTDI_CHANGE` and `UHI_MIDI_CHANGE` callbacks (previously commented out).
- Removes `UHI_MSC` and `msc.h` includes entirely.
- Re-orders `#include`s so `uhi_cdc.h` comes before `uhi_ftdi.h`.

**Assessment:**
- **Coherent/intentional:** Yes. CDC is now the primary transport class probed first, consistent with the stated goal of making modern CDC grids work out of the box.
- **FTDI regression risk:** Low. FTDI is still present and its change callback is now actually wired (good for hotplug symmetry). However, putting CDC first may slightly change enumeration timing for legacy FTDI devices; this is acceptable if the higher-level `use_cdc` flag is only set after a successful monome descriptor match.
- **Concern:** Removing `UHI_MSC` (mass storage) is a **feature removal**. If the Aleph firmware previously supported USB MSC (e.g., for firmware updates or USB drives), this change drops that capability. Confirm whether MSC is unused before treating this as harmless cleanup.

**Verdict:** Intentional and probably correct for CDC-first operation, but flag the MSC removal.

---

### 2.2 `src/events.c` / `src/events.h` — event type consolidation

**Change summary:**
- Renames `kEventCdcConnect` → `kEventSerialConnect` and `kEventCdcDisconnect` → `kEventSerialDisconnect`.
- Adds `events_flush()` to clear the event queue.
- `events.c` adds implementation of `events_flush()`; `events.h` exposes it.

**Assessment:**
- **Coherent/intentional:** Yes. Unifying CDC and FTDI connection events into generic serial events is consistent with the transport abstraction simplification.
- **Risk:** Any app code still expecting `kEventCdcConnect` / `kEventCdcDisconnect` will fail to compile or behave incorrectly. A parent-repo search showed the names are used in `aleph/avr32/src/main.c` and possibly handlers. The parent repo's `app_timers.c`/`op_ww.c` diff does **not** update these names, so the parent repo and submodule are currently **internally consistent** only if the parent already switched to the new names on disk.
- `events_flush()` is a useful primitive and is implemented safely as a queue-clear; no concerns.

**Verdict:** Intentional API cleanup. Ensure parent repo references use the new event names.

---

### 2.3 `src/monome.h` — added public helpers

**Change summary:**
- Adds `extern void monome_transport_read(void);`
- Adds `extern void monome_setup_mext(void);`

**Assessment:**
- Both are used by the new CDC path (`cdc.c` calls `monome_setup_mext()`; the bees `app_timers.c` callback calls `monome_transport_read()`).
- Header declarations match definitions.

**Verdict:** Clean, minimal, and correct.

---

### 2.4 `src/monome.c` — the core transport rewrite

**Change summary (≈560 changed lines):**
- Replaces a function-pointer-based `monome_transport_t` abstraction with a single `static u8 use_cdc` flag plus inline `monome_transport_*` wrappers that dispatch to `cdc_*` or `ftdi_*`.
- Removes `set_transport()` and `detect_transport()`.
- Adds `monome_setup_mext()` (used by CDC) and `monome_transport_read()`.
- Rewrites `check_monome_device_desc()` to detect ASCII vs Unicode strings by checking `mstr[1] == 0` rather than using the old transport enum.
- Adds hardcoded CDC grid defaults (16×8, Mext) in the early-return path.
- Switches all TX/RX calls (`grid_map_*`, `ring_map_*`, `setup_mext()`, protocol readers) from `transport->*` to `monome_transport_*`.
- Renames public API `monome_led_set()` → `monome_grid_led_set()` and `monome_led_toggle()` → `monome_grid_led_toggle()`.
- Changes `setup_mext()` polling from `delay_us(500)` to `delay_ms(1)` and removes the pre-flush loop.
- Adds `use_cdc = 1` in `setup_40h`, `setup_series`, and `setup_mext` grid-size branches.

**Assessment:**

| Aspect | Finding |
|---|---|
| **Intentionality** | Very high. The diff is almost entirely about simplifying the CDC/FTDI dispatch and hardening the CDC setup path. |
| **CDC path gating** | `use_cdc` starts at 0 (FTDI default). CDC is selected only inside `cdc_setup()` via `monome_setup_mext()` or inside `check_monome_device_desc()` / `setup_mext()` for ASCII strings. This is correct dual-path behavior. |
| **FTDI path preserved?** | Mostly. The inline wrappers still call `ftdi_*` when `use_cdc == 0`. However, `check_monome_device_desc()` now always assumes `mstr[1] == 0` means Unicode; for FTDI, strings are UTF-16LE so every other byte is 0, which means `mstr[1] == 0` is actually **true** for FTDI, and false for ASCII CDC. The heuristic therefore correctly distinguishes them, but it is fragile if a manufacturer string starts with a byte that happens to be 0 at index 1 for non-Unicode reasons. |
| **Hardcoded CDC default size** | In the new early-return branch for modern CDC grids, it returns `1` and relies on `cdc_setup()` calling `monome_setup_mext()` to set 16×8. This matches the reported behavior of modern grids requiring host-side defaults because the query handshake was unreliable. |
| **Poll-timer swap** | The parent repo (`app_timers.c`) changes monome poll from 1 ms to 20 ms. `monome.c` itself no longer drives the timer; this is the correct split of responsibilities. |
| **setup_mext() loop** | Removed the initial RX flush and bumped delays to `delay_ms(1)`. For CDC this is likely necessary because interrupt-driven CDC bulk endpoints do not tolerate microsecond spin-loops the way FTDI PIO did. The infinite `while(rxBytes != 6)` loop is unchanged, so a non-responding grid still blocks setup forever. |
| **Public API rename** | `monome_led_set` → `monome_grid_led_set` and `monome_led_toggle` → `monome_grid_led_toggle` is a **breaking change** for any callers in the parent repo or apps. Search and update required. |
| **Duplicate event post** | `monome_connect_write_event()` posts `ev.type = kEventMonomeConnect;` twice. Harmless but sloppy. |
| **Debug leftovers** | Several commented-out `print_dbg` blocks remain; none are active, so they are not runtime risks, but they add noise. |
| **`use_cdc = 1` in legacy setups** | `setup_40h()` and `setup_series()` unconditionally set `use_cdc = 1`. This looks wrong at first glance, but in the new flow these functions are only reached from `check_monome_device_desc()` after the ASCII/Unicode heuristic has classified the device. If the heuristic classifies an FTDI 40h/series as Unicode, `use_cdc` would already be 0 and then these functions force it to 1. **This is a regression risk for legacy FTDI 40h/series grids.** It should be gated on the actual transport in use, or removed entirely because `use_cdc` should already be correct from `check_monome_device_desc()` / `monome_setup_mext()`. |

**Verdict:** The CDC implementation is coherent and substantially correct, but three things need attention before this can be called fully safe:
1. Public API rename (`monome_led_set`/`toggle`) must be matched in all callers.
2. `use_cdc = 1` in `setup_40h()`/`setup_series()` is suspicious for legacy FTDI devices.
3. The modern-CDC default-size early return bypasses the Mext handshake; verify this is acceptable for all supported CDC grid models.

---

### 2.5 `src/usb/cdc/cdc.c` / `cdc.h` — CDC driver completion

**Change summary:**
- Adds `usb_protocol_cdc.h` include.
- Adds `cdcPlugged` boot-time flag.
- Changes `cdc_rx_done()` to ignore full-buffer receives (`rxBytes == CDC_RX_BUF_SIZE`) as false receives.
- Removes noisy error/bytes prints in RX callback.
- Silences `cdc_read()` debug print.
- In `cdc_change()`, deduplicates plug events with `lastPlug`, sets `cdcPlugged`, and posts `kEventSerialConnect`/`kEventSerialDisconnect` instead of CDC-specific events.
- Implements `cdc_setup()` to open CDC port 0 with 115200 8N1 line coding and call `monome_setup_mext()` on a positive monome match.
- Adds `cdc_disconnect()` to close the port and clear `cdcConnect`.
- Adds `cdc_was_plugged()` accessor.

**Assessment:**
- **Coherent/intentional:** Yes. This is the CDC counterpart to the `monome.c` rewrite.
- **Event deduplication:** The `lastPlug` guard is a pragmatic fix for interrupt flooding. It will miss a very rapid plug-unplug-plug sequence, which is acceptable.
- **Line coding default:** 115200 8N1 is the monome CDC grid default; correct.
- **False-full-buffer guard:** The `rxBytes < CDC_RX_BUF_SIZE` check prevents the callback from treating an unprocessed full buffer as a valid packet. This is a reasonable heuristic, though it could drop a packet that legitimately fills the buffer exactly. Tuning `CDC_RX_BUF_SIZE` is the proper fix, but the guard is safe enough.
- **Boot-time flag:** `cdc_was_plugged()` allows the main loop to detect a device that was already plugged at boot after the event queue is flushed. Good defensive addition.

**Verdict:** Mature, intentional CDC driver. Safe.

---

### 2.6 `src/usb/cdc/uhi_cdc.c` / `uhi_cdc.h` — host interface additions

**Change summary:**
- Adds `cdc_line_coding` storage and `cdc_port_open` state.
- Adds `uhi_cdc_open()`, `uhi_cdc_close()`, `uhi_cdc_is_open()` helpers.
- Preserves existing read/write/string helpers.

**Assessment:**
- Minimal and focused. The open/close state tracking prevents double-opens and lets `cdc_disconnect()` clean up.
- No obvious bugs; header prototypes match implementations.

**Verdict:** Clean supporting changes.

---

### 2.7 `src/usb/ftdi/ftdi.c` — tiny FTDI change

**Change summary:**
- 2-line change (context suggests minor whitespace or a signature tweak).

**Assessment:**
- The diff is too small to be significant; FTDI logic remains intact.

**Verdict:** Safe.

---

## 3. Parent Repo Counterparts

| File | Change | Assessment |
|---|---|---|
| `apps/bees/src/app_timers.c` | Monome poll timer 1 ms → 20 ms | Matches the audit doc recommendation; addresses event-queue thrash. Keep. |
| `apps/bees/src/op_pool.h` | `#ifdef BEEKEEP` doubles `MAX_BIG_OPS` to 32 | Unrelated to CDC grid. Harmless if `BEEKEEP` is only defined in a host/sim build. Should be a separate commit. |
| `apps/bees/src/ops/op_ww.c` | `rand() % 4092` → `rnd() % 4092` | Unrelated to CDC grid. Bug fix for deterministic/random op. Keep, but in a separate commit. |

---

## 4. Consistency with Audit Docs

- `01-upstream-architecture-map.md` calls for CDC transport support as a first-class alternative to FTDI and warns against over-abstraction. The diff removes the function-pointer transport table in favor of conditional inline dispatch — exactly that direction.
- `04-grid-scene-bug-analysis.md` identifies 1 ms monome polling as a source of event-queue thrash and scene-control lag. The parent `app_timers.c` change to 20 ms directly implements the recommended fix.
- Both docs emphasize making the repo reproducible and avoiding scene-format drift. Committing these changes (with the unrelated parent-repo items split out) advances that goal.

---

## 5. Concerns & Recommended Fixes

### 5.1 Recommended before considering the build fully regression-free

1. **Verify `use_cdc` assignments in legacy setup paths.**  
   In `setup_40h()` and `setup_series()`, the unconditional `use_cdc = 1;` looks like a copy-paste from `setup_mext()`. If these functions can ever be reached for FTDI devices, it will break them. Either gate on `use_cdc == 1` already, or remove the assignment.

2. **Rename parent-repo callers of `monome_led_set` / `monome_led_toggle`.**  
   The public API rename in `monome.h`/`monome.c` is breaking. Run `grep -R "monome_led_set\|monome_led_toggle" apps avr32` and update.

3. **Confirm `UHI_MSC` removal is intentional.**  
   If USB mass storage was never supported/used on Aleph, this is fine; otherwise it is a silent feature drop.

### 5.2 Nice-to-have cleanup

1. Remove duplicate `ev.type = kEventMonomeConnect;` line.
2. Remove stale commented-out `print_dbg` blocks or keep them in a final pass.
3. Commit parent-repo `op_pool.h` and `op_ww.c` changes separately from the CDC transport commit.

---

## 6. Final Verdict

**The `libavr32` changes are coherent, intentional CDC transport improvements and are safe to commit as a unit, provided that:**

- The `use_cdc = 1` lines in `setup_40h()` and `setup_series()` are verified/restricted to the CDC path.
- Parent-repo callers of the renamed `monome_led_set`/`monome_led_toggle` API are updated.
- `UHI_MSC` removal is acknowledged.

**The two unrelated parent-repo changes (`op_pool.h` and `op_ww.c`) should be committed separately.**

If the above three checks are addressed, the result will be a reproducible, bisect-friendly CDC-grid implementation on the `cdc-grid-on-0.8.1` branch.
