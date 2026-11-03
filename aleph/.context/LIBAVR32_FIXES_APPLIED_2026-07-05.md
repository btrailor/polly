# libavr32 Fixes Applied — 2026-07-05

**Repo:** `/Users/brettgershon/aleph`
**Submodule:** `/Users/brettgershon/aleph/libavr32`
**Parent branch:** `cdc-grid-on-0.8.1`
**Submodule HEAD:** `f46438086e63a132b9ca9307718950dac109b64e` (detached, on `backup/f464380-working`)

---

## Fix #1: Remove `use_cdc = 1` from legacy FTDI setup functions

**File:** `libavr32/src/monome.c`

The original `libavr32` diff had placed `use_cdc = 1;` inside `setup_40h()` and `setup_series()`. These functions are the legacy FTDI grid setup paths; forcing CDC there would route all 40h/series grids to the CDC transport, which is incorrect.

### Changes made

- **Removed the `use_cdc = 1;` line from `setup_40h()`** (now no CDC side-effect).
- **Removed the `use_cdc = 1;` line from `setup_series()`** (now no CDC side-effect).
- **Removed the `use_cdc = 1;` line from the grid branch of `setup_mext()`**. `setup_mext()` is used for both FTDI and CDC modern grids, so it must not force CDC either. The proper CDC enable point is `monome_setup_mext()` (called from `cdc_setup()`).

### Verification

- `use_cdc` is still declared and initialized to `0` near the top of `src/monome.c`.
- After the removals, the only remaining unconditional `use_cdc = 1;` assignments are:
  - `monome_setup_mext()` at line 416 — the intentional CDC-only entry point.
- No other code in `setup_40h()`, `setup_series()`, or the FTDI grid path of `setup_mext()` sets `use_cdc = 1`.

---

## Fix #2: Update callers of renamed `monome_led_set` / `monome_led_toggle`

**Files touched:**
- `libavr32/src/monome.h` — declarations updated
- `utils/avr32_sim/src/monome.h` — declarations updated
- `utils/avr32_sim/src/monome.c` — definitions updated
- `utils/beekeep/test/test_usb_sim.c` — test comments and calls updated

The canonical function names are:
- `monome_grid_led_set(u8 x, u8 y, u8 val)`
- `monome_grid_led_toggle(u8 x, u8 y)`

### Changes made

1. **`libavr32/src/monome.h`**
   - `extern void monome_led_set(u8 x, u8 y, u8 val);` → `extern void monome_grid_led_set(u8 x, u8 y, u8 val);`
   - `extern void monome_led_toggle(u8 x, u8 y);` → `extern void monome_grid_led_toggle(u8 x, u8 y);`

2. **`utils/avr32_sim/src/monome.h`**
   - Added `extern void monome_grid_led_set(u8 x, u8 y, u8 val);`
   - Added `extern void monome_grid_led_toggle(u8 x, u8 y);`
   - Removed stale `extern void monome_led_set(...);` that was leftover from the previous partial rename.

3. **`utils/avr32_sim/src/monome.c`**
   - Renamed the old stub `monome_led_set` to `monome_grid_led_set`.
   - Added a matching stub for `monome_grid_led_toggle`.
   - Note: `avr32_sim` already contained another set of real implementations at lines ~482/488 named `monome_grid_led_set` / `monome_grid_led_toggle`; the stub at line 983 was the leftover old-name version. We renamed it and added the missing toggle so all declarations have definitions.

4. **`utils/beekeep/test/test_usb_sim.c`**
   - Updated comment text: `monome_led_set` → `monome_grid_led_set`.
   - Updated call sites from `monome_led_set(...)` to `monome_grid_led_set(...)`.
   - Updated assertion failure messages to reference the new function name.

### What was NOT changed

- `monome_led_col_set`, `monome_led_row_set`, `monome_led_all`, and `monome_led_map` were **not** renamed (they still exist under their original names).
- No function signatures were altered; only names were updated.

### Verification

After the edits, ran a full-repo search:

```bash
cd /Users/brettgershon/aleph && \
grep -rn "monome_led_set\b\|monome_led_toggle\b" --include="*.c" --include="*.h" .
```

- The only remaining hits are in a separate reference checkout `./cdc-support-clean/libavr32/src/monome.c` and `./cdc-support-clean/libavr32/src/monome.h`, which is an older comparison branch and was intentionally not modified.
- All active files in `apps/`, `avr32/`, `utils/`, and `libavr32/` now use `monome_grid_led_set` / `monome_grid_led_toggle`.

---

## Summary

- Applied the two requested fixes without touching unrelated uncommitted changes in the submodule or parent repo.
- No commits or pushes were made.
- No Docker build was run; the only verification performed was grep-based name/symbol inspection.
