# Aleph Bees — Project State

**Last updated:** 2026-10-30 17:00 EDT
**Canonical repo:** `~/aleph` (branch `develop`) — `https://github.com/btrailor/aleph`

> This is the **current-state** document. The full working detail behind it
> lives in `SESSION-2026-10-30.md` (this session's log) and the other
> `.context/` reference docs. If something here contradicts an older
> `.context/` doc, **this file wins** — it was re-verified against the working
> tree, the git histories, and hardware.

---

## TL;DR — where things stand

**The project is in good shape.** CDC grid support works, the two bugs found
this session are fixed, the build loop is restored and reproducible, and
everything is committed and pushed.

| | Status |
|---|---|
| CDC grid support | ✅ working — hardware-verified **on upstream libavr32** |
| Build toolchain | ✅ restored — verified reproducible |
| **Phase A criterion (fresh clone builds)** | ✅ **met 2026-10-30** — was never met before |
| Audio dropouts on grid gestures | ✅ fixed — hardware-verified |
| Cascade operator (rows 2–8) | ✅ fixed — hardware-verified |
| Grid width (cascade spanning 16 cols) | ⏳ built, awaiting flash |
| libavr32 fork | ✅ **retired** — repo now tracks upstream `main` |
| Upstream contribution | 📬 PR #83 open as draft |
| 10 scenes never hardware-tested | ⚠️ outstanding |
| CHANGELOG, repo hygiene, v0.8.4 tag | ⚠️ outstanding |

---

## What works (hardware-verified)

| Thing | Evidence |
|---|---|
| CDC grid enumeration, LEDs, key input | Brett, 2026-10-30: *"the cdc implementation is still working seamlessly"* |
| `stepwaves.scn` load + grid sequencer | Aug 3 and re-confirmed 2026-10-30 |
| `life.scn` load + function | Aug 3, re-confirmed 2026-10-30 |
| `mpdrumssss.scn` usable | Brett, 2026-10-30: *"I am able to use mpdrumssss"* |
| No audio dropouts during fast grid gestures | Brett, 2026-10-30: *"No audio drop outs observed now"* |
| Firmware build is deterministic | Clean build reproduces the hardware-tested binary byte-for-byte |
| DSP module build (`modules/lines`) | `lines.ldr` builds |

---

## The three fixes landed today

| Commit | What | Why it was wrong |
|---|---|---|
| `d80c1798` | `DEBUG_MONOME` flag (default 0) gates 7 `print_dbg` calls in the grid key-event path + 2 in the cascade trigger path | `print_dbg` is a **blocking UART write** (~11.4 ms per grid key event at 115200 baud). It stalled the main loop, which also drives the AVR32↔Blackfin SPI transport → audible audio dropouts during fast gestures |
| `5168d802` | Converter writes the 0.8.x **init defaults** instead of zeros for the expanded cascade state | 0.7.1 never serialized cascade state, so the runtime state was always the file-scope defaults. Zero-padding wiped them → `rule_dests` all zero → every row resolved to row 0 |
| `11b5d6c8` | `op_cascades` / `op_step` take grid width from the **detected** grid, not the scene or the network input | The correct value (16) was available from `monome_size_x()` but got clobbered twice — by `unpickle` (scene's stale 8) and by the SIZE input (fed an ENC's VAL of **1254**, the scene's clock bus) |

**Verification method used for all three:** build a pristine `HEAD` checkout
and the working tree, compare **every object file**. Only the intended
objects differ; all CDC-critical objects stay byte-identical.

---

## Immediate next step

**The upstream alignment is merged, pushed, and hardware-verified.** Nothing
is blocked on code.

**The card already has the right hex** (`008854dc...acd`) — the aligned build
Brett confirmed working.

Remaining work, roughly in order of value:

1. **Mark PR #83 ready** and let Greg Wuller review it
   (`gh pr ready 83 --repo monome/libavr32`).
2. **Hardware-test the 10 untested scenes** — `stepcvout` in particular, since
   the grid-width fix changes its behaviour (8 → 16 columns).
3. **Write the 0.8.x CHANGELOG entry** — stops at `bees 0.7.1`.
4. **Repo hygiene** — README's 6 broken file references, the `INITIAL_PARAMS_SIZE`
   macro conflict, the misfiled Roblox research doc.
5. **Tag v0.8.4** and merge `develop` → `main`.
6. **Decide the Beekeep editor approach** (GTK+3 ARM64 / JUCE / web).

**Note on the grid-width fix:** it changed behaviour in only ONE scene
(`stepcvout`, whose ENC bus value is 6 → old code set width 8, new code keeps
the detected 16). For `mpdrumssss`/`default`/`stepwaves` the runtime width was
already 16, because the ENC bus value was >= 9. So the fix is **hardening, not
the reason the cascade works** — `5168d802` (the converter writing init
defaults) is what made the cascade work. See `SESSION-2026-10-30.md` §9.

---

## Repo state

| Fact | Value |
|---|---|
| Branch | `develop` |
| HEAD | `666b34cb` |
| Push state | ✅ synced with `origin/develop` — 0 unpushed |
| Working tree | clean |
| Other branches | `main` (`407a9c47`), `feature/align-upstream-libavr32` (merged, can be deleted) |
| Archived as tags | `cdc-grid-on-0.8.1`, `diag-0.7.1-scene-dump` |
| Firmware version | 0.8.3 |
| Repo size | 192 MB |

### Toolchain
`aleph-builder:latest` (ID `059b369b464d`, 2.53 GB, linux/amd64) — present
locally, **never needed rebuilding**. Carries both toolchains (neither on the
image's default `PATH`):

- AVR32 `/root/avr32-toolchain-linux/bin` — GCC 4.4.7
- Blackfin `/opt/uClinux/bfin-elf/bin` — GCC 4.3.5

```bash
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
docker run --rm --platform=linux/amd64 -v "$HOME/aleph:/host" -w /tmp aleph-builder:latest bash -c '
  cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees && \
  export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH && \
  make clean && make && sha256sum aleph-bees.hex'
```
Expected: `8305bdc882cb4d6e53da155bf4ba8197a6813411c11ca5afac7f9f3e5e3a4542`

`BUILD.md` was corrected in `9d516192` — it had been wrong in three ways.

### libavr32 submodule — now upstream
Points at `https://github.com/monome/libavr32.git`, `branch = main`, pinned to
`5eca040` (`c2c39cb8`).

**Verified from a fresh clone:** resolves correctly, builds clean, and
produces `008854dc...acd` — byte-identical to the hardware-verified build.
`git submodule update --remote` now correctly tracks upstream `main`, so
upstream improvements (grid size query, CDC arc, and future work) arrive
automatically.

Our fork is **archived, not deleted**: `btrailor/libavr32` with protective
tags. `artifacts/archived-libavr32-fork/README.md` records the history and
the analysis that led to retiring it.

### Preserved artifacts
| Path | What |
|---|---|
| `artifacts/baseline-2026-08-03/` | The hardware-verified Aug 3 binary (`8305bdc8...a4542`) — previously gitignored and therefore unrecoverable |
| `artifacts/size-fix-2026-10-30/` | Grid-width candidate (`1436cffb...f0d`) — awaiting flash |
| `artifacts/debug-monome-fix/` | print_dbg-fix build (`3bed1f2d...f1fba`) |
| `artifacts/scene-fixes-2026-10-30/` | The two corrected scenes |
| `tools/scene_converter.py` | The converter — moved into the repo (`43fc3be5`); it lived only in the non-git-tracked workspace |

---

## The libavr32 fork — RETIRED (2026-10-30)

**New position: the fork can be retired.** An upstream-aligned build
(`ff473b6c`) compiles and links cleanly, with an aleph-side diff of
**7 insertions / 48 deletions across 3 files**.

**Why our fork's CDC work turned out to be unnecessary** (verified in the
sources, not assumed):
- **Line coding:** our `uhi_cdc_open()` has the `SET_LINE_CODING` request
  **commented out**; the value is written to a static and never read for
  transmission. Upstream has no line coding at all → **zero bytes differ on
  the wire**.
- **VID `0x0483`:** upstream reads `vid`/`pid` but **never checks them** —
  it accepts any CDC-class device.
- **ASCII/UTF-16 descriptors:** ours exists only because we read USB string
  descriptors to find the `"cdc"` prefix. Upstream identifies the device with
  a live protocol query instead.
- **Dual FTDI/CDC:** upstream defaults the transport pointers to FTDI and
  `monome_setup_mext()` repoints them at CDC — equivalent to our `use_cdc`.

**Driver order is not a risk** (contrary to my earlier concern): upstream's
aleph config lists HID first, but the HID driver only claims **HID-class**
interfaces and a CDC grid presents **CDC-class**, so HID declines it.

**Status: DONE — hardware-verified by Brett ("working just dandy"),
merged to `develop` (`a2499d82`), submodule re-pointed at upstream
(`c2c39cb8`), and the fork archived (`666b34cb`).** The fork was retired by:
1. Merge `feature/align-upstream-libavr32` → `develop`
2. Re-point `.gitmodules` at `monome/libavr32` + `branch = main`
3. Keep the fork repo archived with its protective tags — don't delete it
4. `events.c` fixes (PR #83) remain the contribution path for future changes

**What we keep:** all Aleph-side work (grid width `11b5d6c8`, cascade scene
`5168d802`, `DEBUG_MONOME` `d80c1798`) — none depend on libavr32.
**What we gain:** grid size query and CDC arc, both of which upstream has.

### Earlier position (superseded)
**Position: keep the fork. Do not merge upstream libavr32 main. Port
upstream's improvements one at a time as focused ports.**

**Why this is right (verified against git history):**

| | Ours | Upstream |
|---|---|---|
| Aleph-side CDC work started | **2025-11-11** | **2026-07-14** |
| Size | full implementation | 28 insertions |
| `cdc_setup()`/`cdc_disconnect()` | ✅ | ❌ not in upstream's `cdc.h` |
| CDC line coding (115200) | ✅ | ❌ zero references |
| VID `0x0483` (2021+ grids) | ✅ | ❌ zero occurrences |
| Dual FTDI + CDC transport | ✅ | ❌ function-pointer dispatch only |
| ASCII vs UTF-16 descriptors | ✅ | ❌ no `isUnicode` |
| Grid size query | ❌ | ✅ |
| CDC arc | ❌ | ✅ |

**We did not duplicate solved work** — upstream's Aleph CDC work is ~8 months
newer and much smaller. Neither implementation is a superset.

**What upstream has that we want:**
- Grid size query (`d173d0e`) — port ~10 lines into OUR `monome_setup_mext()`
- CDC arc (`db219e1`) — 4 lines, depends on the above
- font OOB fix (`c28fd0b`), `app_idle_handler` (`8fc8579`) — cherry-picks
- **Not** upstream Aleph `dev`'s block-DSP work (PR #319, +2362 lines)

**Risk if merging instead:** `git merge-tree` shows **7 conflicting files,
all CDC/transport core** — the exact code that took months to get working.

Full analysis: `SESSION-2026-10-30.md` §2, `UPSTREAM_MIGRATION_PLAN.md`.

---

## Upstream contribution — PR #83 (DRAFT, revised)

**https://github.com/monome/libavr32/pull/83**
`events: make the handler table NULL-safe`

- base `main` ← `btrailor:feature/events-null-safety`, MERGEABLE, **1 file +17/−3**
- Branch from **upstream `5eca040`** — the diff shows only the fix
- Verified by building the Aleph firmware with the change applied
- **No CI** — upstream libavr32's Travis is dormant

**What it fixes:** `app_event_handlers[]` is declared
`= { handler_Ignore }`, which only initialises the **first** slot. Every
other slot stays NULL until a product assigns it, and dispatch is unguarded
(`(app_event_handlers)[e.type](e.data)`) — so an unhandled event type calls
through a NULL function pointer.

**Concrete case:** teletype compiles `libavr32/src/usb/msc/msc.c` and the
shared conf enables `UHI_MSC`, so `msc.c` posts `kEventMscDisconnect` on
unplug. teletype handles `kEventMscConnect` but not `kEventMscDisconnect` →
NULL dispatch.

**Reduced from three changes to one** (2026-10-30 17:05):
- `events_flush()` — removed; speculative API, zero callers
- `MAX_EVENTS` 40→128 — removed; the grid connects fine at 40, so the
  original justification didn't hold, and 704 B of RAM on every product is a
  poor trade for a hypothetical overflow

**Why it matters more after the alignment, not less:** all three issues are
still live in upstream `main`, and the aleph repo now tracks upstream's
`events.c` verbatim — so upstream's bugs are now ours too, until upstream
fixes them. The fix route is a PR, not a local patch.

**Upstream contact:** Greg Wuller (`ngwese`) — monome/aleph contributor since
2017, currently doing Aleph CDC work himself (libavr32 PR #82, aleph
PRs #318/#319). His stated preference: *"improvements can come as part of
other changes."*

Strategy and drafts: `OUTREACH-NGWESE.md`.

---

## Open items

### Needs hardware
| Item | Note |
|---|---|
| **Grid-width fix** | built, awaiting flash — `TEST_CARD.md` |
| `INITIAL_OPS_SIZE` 16→32 not in repo | `AGENT_DESIGN_BRIEF.md` calls it hardware-verified; `git log -S` finds nothing. Needs a re-check |
| 10 scenes never hardware-tested | only `stepwaves` + `life` have been run |
| Second-scene lockup | never reproduced since Aug 3; no serial capture taken |
| eOpStep / eOpWW / eOpKria state zero-padding | same bug class as cascade; likely harmless (LED/table regions re-init at runtime) but unproven |

### Code / docs
| Item | Note |
|---|---|
| `op_gate` pickle mismatch | 0.7.1 has 0 bytes, 0.8.x expects 6. Not blocking — no test scene uses gate |
| CHANGELOG 0.8.x entry | stops at `bees 0.7.1` (May 27, 2026). Four years of community work undocumented |
| Repo hygiene | 52 `" 2.*"` duplicates, 6 broken README refs, stale branches, misfiled Roblox research doc, stray `aleph-dev` image, `INITIAL_PARAMS_SIZE` macro conflict |
| Tag v0.8.4 + merge develop→main | after the above |
| Beekeep editor decision | GTK+3 ARM64 / JUCE / web — 8–12 weeks, largest Phase 2 item |
| Cascade operator documentation | **completely undocumented upstream** — a genuine contribution opportunity |

### Set aside
- **Emulator test harness** — stale and unrebuildable (test `.c` sources
  deleted). Brett's call: not useful for this work.

---

## Reference docs

| Doc | What |
|---|---|
| `SESSION-2026-10-30.md` | This session's full working detail |
| `TEST_CARD.md` | Current hardware test checklist — **start here** |
| `UPSTREAM_MIGRATION_PLAN.md` | 7-step upstream-convergence plan, risk-rated |
| `OUTREACH-NGWESE.md` | PR strategy + drafts for upstream |
| `HARDWARE_WALKTHROUGH.md` | Hardware session guide |
| `CDC_BASELINE_TEST_GUIDE.md` | Baseline checklist reference |
| `reference-docs/05-roadmap.md` | Long-term strategy (Phases A–E) |
| `reference-docs/00-INDEX.md` | Architecture / fork-audit / grid-bug-analysis references |

In the repo: `docs/CDC-REGRESSION-CHECKLIST.md` (32 hardware + 8 FTDI checks),
`artifacts/*/README.md`, `BUILD.md`, `GIT_STRATEGY.md`.

---

## Long-term direction

Unchanged and still sound (`reference-docs/05-roadmap.md`): **boring substrate
first, features second.**

Phase A (boring substrate) is now essentially done — reproducible builds,
protected pins, preserved artifacts, real documentation. Phase B (scene
boundary) completed by a different route than planned: conversion moved
host-side to Python, which the workboard recorded as a deliberate
supersession.

Phase 2 (v0.9 features) is the next frontier: Beekeep on Apple Silicon,
operator documentation, an operator testing framework, serial protocol
stabilisation, CI/CD.
