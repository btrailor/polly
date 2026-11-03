# Upstream libavr32 Convergence — Migration Plan

**Goal:** move Aleph from `btrailor/libavr32:aleph-develop-substrate` (`162b653`)
onto upstream `monome/libavr32` main, **without losing any CDC grid capability**.

**Status:** plan written, nothing implemented. Branch `feature/upstream-libavr32`
exists but is empty (at `c6d3a8a3`). `develop` is the working branch and is
unaffected.

**Why now:** upstream `monome/libavr32` main is `5eca040` (2026-08-02) and PR #82
"dev-1-aleph-enhancements" by Greg Wuller includes `4979de6` "aleph: enable cdc
uhi" — upstream now enables CDC **for the Aleph target**. The long-standing goal
of putting Aleph back inside monome's maintained HAL is reachable.

**Hard rule for this work:** the CDC implementation we spent months getting right
must not regress. Every step is gated on the hardware checklist in
`docs/CDC-REGRESSION-CHECKLIST.md`.

---

## Safety model

| Layer | Status |
|---|---|
| `develop` branch | **Untouched.** Builds to `8305bdc8...a4542`. This is the fallback. |
| Known-good binary | Preserved in `artifacts/baseline-2026-08-03/` |
| CDC behavior spec | `docs/CDC-REGRESSION-CHECKLIST.md` (32 checks, all source-verified) |
| Work branch | `feature/upstream-libavr32` |
| Submodule pin | Protected by tag `aleph-cdc-substrate-2026-07-13` on the fork |

**Rule: no commit lands on `develop` until the checklist passes on real hardware.**

---

## What upstream gains us

| Feature | Upstream commit | Value |
|---|---|---|
| CDC grid support (official) | `98d6b60` (2021) | Maintained upstream |
| CDC grid **size query** | `d173d0e` (2023) | Correct 16×8 detection instead of assuming 128 |
| CDC **arc** support | `db219e1` (2023) | Arc4/Arc5 support |
| CDC enabled for Aleph target | `4979de6` (2025) | Aleph back in monome's HAL |
| Font glyph bounds fix | `c28fd0b` | Correctness |
| `app_idle_handler` | `8fc8579` | Extensibility |
| HID error-check inversion | `b37dc3f` | Upstream bug fix |

## What we must port (upstream lacks these)

These are the reasons our fork exists. **All must survive the migration.**

| # | Our delta | Where | Upstream equivalent | Risk |
|---|---|---|---|---|
| P1 | `cdc_setup()` / `cdc_disconnect()` | `src/usb/cdc/cdc.c` | **None.** Upstream's `cdc_change()` posts `kEventSerialConnect`/`Disconnect` directly. Aleph's `avr32/src/main.c` calls `cdc_setup()` and `cdc_disconnect()`. | **HIGH** — aleph's main.c depends on these symbols |
| P2 | CDC line coding, 115200 8N1 | `src/usb/cdc/cdc.c` (`uhi_cdc_open`) | **None.** Upstream has no line coding in `src/usb/cdc/` | **HIGH** — grid may not accept the port without it |
| P3 | VID `0x0483` (2021+ grids) | `src/usb/cdc/uhi_cdc.c:104` | **None.** Upstream accepts any CDC-class device | MEDIUM — upstream is more permissive; verify behavior |
| P4 | Transport abstraction (FTDI **and** CDC) | `src/monome.c` (`use_cdc`, `monome_transport_*`) | Upstream uses function pointers (`serial_read = &cdc_read`) and points `setup_mext` at CDC only | **HIGH** — our dual-transport support is the core of the fork |
| P5 | ASCII vs UTF-16 descriptor parsing | `src/monome.c:234` | Upstream monome.c has no `isUnicode` handling | MEDIUM — verify upstream handles CDC ASCII descriptors |
| P6 | FTDI RX callback guard | `src/usb/ftdi/ftdi.c:54` | Upstream has no such guard | LOW — but our guard prevents cross-talk |
| P7 | Driver order FTDI, CDC, HID | `conf/aleph/conf_usb_host.h:16` | Upstream: `HID, FTDI, MIDI, MCDC` (HID first) | **HIGH** — HID first means HID may claim the grid |
| P8 | `UHI_CDC` vs `UHI_MCDC` macro name | `src/usb/cdc/uhi_cdc.h` | Upstream renamed the macro | LOW — mechanical |

---

## Proposed sequence

### Step 0 — Establish the hardware baseline (BLOCKING, no code changes)

Before touching anything, flash the **current** `develop` build
(`8305bdc8...a4542`) to the Aleph with the CDC grid attached and run the full
checklist. Record every result.

**Rationale:** we currently have **zero** hardware evidence that the CDC path
works on the Aug 3 binary. Without a baseline, a post-migration failure is
unattributable. If something is already broken, we must know that *before* the
migration, not after.

**This step requires Brett** (physical hardware).

### Step 1 — Port to upstream, minimal, no behavior change

Work on `feature/upstream-libavr32`.

1. Point the submodule at upstream `5eca040`.
2. Remove Aleph's stale `avr32/src/usb/cdc/cdc.h` (it shadows upstream's).
3. Resolve P1: upstream's `cdc_change()` posts events directly, but aleph's
   `main.c` calls `cdc_setup()`/`cdc_disconnect()`. **Decision needed:** either
   (a) adapt `main.c` to upstream's model, or (b) add thin
   `cdc_setup()`/`cdc_disconnect()` shims to upstream's `cdc.c`.
   *Recommendation: (b) first* — it keeps aleph's `main.c` untouched and is
   strictly additive to upstream, making the eventual PR cleaner.
4. Resolve P7: set upstream's `conf/aleph/conf_usb_host.h` driver order to
   `UHI_FTDI, UHI_MCDC, UHI_HID, UHI_MIDI` to match our proven order.
5. Resolve P4: bring back the transport abstraction, or verify upstream's
   function-pointer dispatch is sufficient for dual FTDI+CDC.
6. Resolve P2: port CDC line coding into upstream's `cdc.c`.
7. Resolve P5/P6/P8 as needed.

**Rule for this step: no new features.** Do **not** enable upstream's grid size
query or arc support yet. Get a byte-for-byte behavioral match to our current
fork first. That isolates "migration broke something" from "new feature
behaves differently."

### Step 2 — Build + static verification

- Clean build succeeds.
- No new compiler warnings vs the 42-warning baseline.
- Diff `.text`/`.data`/`.bss` against `0x299d8 / 0x1c04 / 0x4031c5c` and
  account for every difference.
- Confirm `net.c` capacity check and `INITIAL_PARAMS_SIZE 128` intact.

### Step 3 — Hardware verification (BLOCKING)

Flash the Step-2 build, run the **full** checklist, compare to the Step 0
baseline. **Every item must match.** Any deviation = revert to Step 1.

### Step 4 — Enable upstream's grid size query (separate, isolated)

Only after Step 3 passes. This is where our fork's `c700eba` ("assume 128, skip
problematic query") diverges from upstream.

**Open question that must be answered first:** *why* was the query skipped?
The commit message says "problematic" but does not say what. Until that is
known, enabling it is a gamble. Investigate on hardware with the Step 0
baseline: does the grid answer the size query correctly? If yes, the skip was
probably a workaround for an early bug and upstream's version is strictly
better.

Test in isolation: **one** change (the query), full checklist, compare.

### Step 5 - Enable CDC arc support (REQUIRED by Brett, but NOT trivial)

**Correction to the initial assumption that arc support would be trivial.**
Analysis on 2026-10-30 shows it is **not** a simple port.

Upstream's "cdc arc" commit `db219e1` is a **4-line diff** in `src/monome.c`:
```c
 mdesc.device = eDeviceGrid;
+if(mdesc.cols == 0) // it's actually an arc
+    mdesc.device = eDeviceArc;
```
That is tiny, but it is **inert without the grid size query** - it only fires
when the size query returns `cols == 0`, which is how an arc identifies itself.
So upstream's arc support is **built on top of the grid size query**, which our
fork **deliberately skipped** (commit `c700eba`).

The dependency chain:
```
upstream db219e1 (cdc arc)
  +-- needs cols == 0 from the size query
       +-- needs upstream d173d0e (check cdc grid size)
            +-- our fork SKIPPED this in c700eba, reason UNVERIFIED
```

Our fork **already contains the arc machinery** - it inherits it from the 2017
base, which predates upstream's arc support (arc4/arc5 are mext-era devices):
- `monome_arc_refresh()`, `monome_arc_led_set()`, `ring_map_mext()`,
  `eDeviceArc`, `mdesc.encs` all exist in our `src/monome.c`
- The **shared** `setup_mext()` path already handles arc (`prx == 5` ->
  `eDeviceArc`, sets `mdesc.encs`)

What our fork **lacks** is only the **CDC-specific** arc detection, because
`monome_setup_mext()` (the CDC path) skips the query and hardcodes 16x8.

**Therefore arc support requires the grid size query.** That makes Step 4 a
**prerequisite** of Step 5, not an optional extra. The unknown reason for
skipping the query in `c700eba` must be answered on hardware before either
step proceeds.

### Step 5 detail
1. Once the size query works (Step 4), add the `cols == 0` -> `eDeviceArc`
   check to the CDC path, matching upstream.
2. Verify `mdesc.encs` is set for the arc case (upstream sets it in the shared
   path; the CDC path must do the same).
3. Full checklist pass, plus arc-specific checks:
   - Grid/arc enumerates as the correct device type
   - Ring encoder LEDs light
   - Ring encoder values are read correctly
   - The arc does NOT get mistaken for a grid (and vice versa)

**Note:** no arc hardware was available to test with as of 2026-10-30. Arc
changes must be verified by inspection against upstream's implementation until
real arc hardware is available, and should be flagged as hardware-unverified
rather than claimed as working.

## Step 6 — Upstream our deltas

Once we are running on upstream main and everything passes, contribute the
pieces upstream does not have, as separate PRs to `monome/libavr32`:

1. `cdc_setup()` / `cdc_disconnect()` (P1) — or the `main.c` adaptation.
2. CDC line coding (P2) — likely the most broadly useful.
3. VID `0x0483` explicitness (P3).
4. Dual FTDI+CDC transport (P4).
5. ASCII/UTF-16 descriptor handling (P5).

PR #82 shows upstream accepts Aleph-targeted contributions. Each PR is small,
reviewable, and independently revertible — which means the fork stops being a
liability and starts being a contribution.

### Step 7 — Retire the fork

Only once upstream carries our deltas and Aleph builds against **unmodified**
upstream main. Then:
- Remove the fork pin; point `.gitmodules` at `monome/libavr32` + `branch = main`.
- Keep the fork repo and its tags archived (do not delete) — historical record.
- Update `GIT_STRATEGY.md`, `BUILD.md`, and `.context/STATE.md`.

---

## Rollback

At every step:

```bash
cd ~/aleph
git checkout develop
cp artifacts/baseline-2026-08-03/aleph-bees.hex apps/bees/aleph-bees.hex
```

The `develop` branch plus `artifacts/baseline-2026-08-03/` is a complete,
working, hardware-verified fallback. Nothing in this plan can lose it.

---

## What this plan does NOT change

- The scene-conversion work (host-side `tools/scene_converter.py`, 12 converted
  scenes) — untouched.
- The `net.c` params-overflow fix — untouched.
- The `aleph-bees` workboard structure — untouched.
- Firmware version numbering — stays 0.8.3 until a release is tagged.

---

## Decision points for Brett

1. **Step 0 baseline first?** (Recommended yes.) It costs one hardware session
   and de-risks everything after it.
2. **P1 approach:** adapt aleph's `main.c` to upstream's model, or add shims to
   upstream's `cdc.c`? *Recommendation: shims* — less churn in the Aleph repo,
   cleaner upstream PR.
3. **Do we need FTDI support at all?** If only the modern CDC grid is ever
   used, P4 (dual transport) becomes much simpler — upstream's CDC-only path may
   suffice, dropping the largest and riskiest port.
   **RESOLVED 2026-10-30: YES — FTDI support must be preserved.** Brett no
   longer has a classic FTDI grid, but explicitly wants FTDI support retained
   because other Aleph users still use them. P4 therefore stays HIGH risk and
   **cannot** be dropped. There will be **no FTDI hardware test** — so the FTDI
   path must be preserved by construction (port our code, do not replace it
   with upstream's CDC-only path) and verified by code review against the
   checklist items B3/B4.
4. **Arc support: REQUIRED (Brett, 2026-10-30)** — but it depends on the grid
   size query, so Step 4 becomes a prerequisite rather than an optional extra.
   See Step 5. No arc hardware available for testing yet.
