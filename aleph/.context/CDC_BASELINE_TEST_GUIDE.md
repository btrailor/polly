# CDC Baseline Test — Hardware Session Guide

**For:** the first hardware session on the current `develop` build, to establish
a CDC grid baseline **before** any upstream-migration work begins.

**Why this comes first:** we have months of CDC debugging, but **no recorded
hardware evidence** against the current Aug 3 binary. Without a baseline, any
post-migration failure is unattributable. This session produces the reference
point that every later change is measured against.

**Time needed:** ~30-45 minutes.

---

## Before you start

### 1. Build and verify the binary

```bash
cd ~/aleph
export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
docker run --rm --platform=linux/amd64 -v "$HOME/aleph:/host" -w /tmp aleph-builder:latest bash -c '
  cp -r /host /tmp/aleph && cd /tmp/aleph/apps/bees && \
  export PATH=/root/avr32-toolchain-linux/bin:/opt/uClinux/bfin-elf/bin:$PATH && \
  make clean && make && sha256sum aleph-bees.hex'
```

**Expected:**
```
8305bdc882cb4d6e53da155bf4ba8197a6813411c11ca5afac7f9f3e5e3a4542
```

If the hash differs, stop — something changed. A copy of the known-good binary
also lives at `~/aleph/artifacts/baseline-2026-08-03/aleph-bees.hex`.

### 2. Flash to the Aleph

Copy the hex to the Aleph's SD card and flash it. If you already have the
Aug 3 binary on the device, you can skip this — but **confirm the device is
running `8305bdc8...`** (see step 3) so the baseline is unambiguous.

### 3. Capture the debug serial output (strongly recommended)

A USB-to-serial cable on the Aleph's debug header gives you `print_dbg` output,
which is the primary diagnostic channel and the only way to verify the
enumeration items (A1-A11) directly.

- Baud: **57600** or **115200** depending on build — try 57600 first.
- Device: `/dev/tty.usbmodem*` (USB-CDC) or `/dev/tty.usb*`.

```bash
# capture to a file for later reference
screen /dev/tty.usbmodem* 57600
# or
cat /dev/tty.usbmodem* > /tmp/aleph-cdc-baseline.log
```

If you skip this, items A1-A11 can only be assessed by *behavior* (does the
grid light up?) rather than by direct observation. Behavior alone is weaker
evidence — please do it if you can.

### 4. Connect the grid

Grid → Aleph host port, USB-C.

---

## Run the checklist

Work through `docs/CDC-REGRESSION-CHECKLIST.md` and fill in the results table.
Focus on these, in priority order:

### Tier 1 — Does CDC work at all? (if these fail, stop)

- [ ] **A1/A2** — Grid enumerates. Debug output shows `CDC: VID accepted (0x483)`.
- [ ] **A6/A7** — Grid is identified as a modern CDC grid (not falling through
      to the mext query path).
- [ ] **A8** — `kEventMonomeConnect` fires; the grid op appears and is focused.
- [ ] **C4** — **Grid LEDs light up.** This is the single most important check.
- [ ] **C3** — Pressing a grid key changes a value visible on the Aleph.

### Tier 2 — Scene behavior

- [ ] **D1** — `stepwaves.scn` loads; grid step sequencer runs.
- [ ] **D2** — `life.scn` loads and functions.
- [ ] **D3** — **Second-scene load does not lock up.** Load one scene, then
      another. (Known open issue — never reproduced after Aug 3, so if it *does*
      happen now, that is important information.)
- [ ] **D4** — Grid still works after a scene load.

### Tier 3 — Detailed enumeration (if you have serial capture)

- [ ] **A3/A4** — Driver order correct; HID did not claim the grid.
- [ ] **A5** — Port opened with 115200 8N1.
- [ ] **A9** — Exactly one connect event, not a stream.
- [ ] **A10/A11** — `use_cdc` routing correct; FTDI path untouched.

### Tier 4 — Build integrity (no hardware needed)

- [ ] **E2** — `net.c` capacity check present.
- [ ] **E3** — `INITIAL_PARAMS_SIZE` = 128 in `dynamic_network.c`.
- [ ] **E4** — 42 compiler warnings (no new ones).
- [ ] **E6** — Two clean builds → identical sha256.

---

## Record the results

Fill in the results table at the bottom of
`docs/CDC-REGRESSION-CHECKLIST.md` and note anything that surprised you.

**Specifically record:**
1. Whether the grid enumerated, and the VID reported.
2. Whether LEDs lit and keys registered.
3. Whether the second-scene lockup occurred.
4. Any item that was already failing.

---

## If something is broken

That is **valuable data**, not a failure. It means the baseline documents a
pre-existing problem, and the upstream migration can be evaluated against a
known state rather than a hopeful one.

Do **not** try to fix CDC issues during the baseline session — record and
move on. Fixes belong in their own change with their own checklist pass.

---

## After the baseline

Once this session is complete, the upstream migration (see
`projects/aleph/.context/UPSTREAM_MIGRATION_PLAN.md`) can start from Step 1 with
a real reference point. Steps 1-3 of that plan are code-only; Step 3's
verification is compared against **this** baseline.
