# Hardware Walkthrough — What I Need From You

**Purpose:** everything required from you, in order, to establish the CDC
baseline. This is the blocking step before any upstream-migration work.

**Total time:** ~45-60 minutes across one or two sittings.
**Nothing here changes any code.** It is measurement only.

---

## What you need on hand

| Item | Notes |
|---|---|
| Aleph | with the current firmware already flashed (or we flash it — see step 1) |
| Modern monome grid (2021+, USB-C) | you have this ✓ |
| USB-C cable | grid → Aleph host port |
| SD card | in the Aleph, with the scenes on it |
| USB-to-serial cable | **strongly recommended** — see "Why the debug cable matters" below |
| A USB-C / USB-A hub | **optional but helpful** — see "The power problem" below |
| Your phone or a camera | optional, for recording LED behavior |

---

## Step 0 — Before you unplug anything (2 min)

Confirm we're testing the right binary. On your Mac:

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

If it matches, the binary is the same one that was hardware-verified in August.
If it doesn't, **stop and tell me** — something changed and we want to know
before testing.

A copy of that exact binary is also saved at:
`~/aleph/artifacts/baseline-2026-08-03/aleph-bees.hex`

---

## Step 1 — Flash the known-good firmware (10 min)

The Aleph's SD card should have an `app/` folder. Copy the hex in:

```bash
# 1. Insert the SD card into the Mac (card reader / USB adapter)

# 2. Copy the known-good hex onto the card, into the app/ folder
cp ~/aleph/artifacts/baseline-2026-08-03/aleph-bees.hex \
   /Volumes/<SD_CARD>/app/aleph-bees.hex

# 3. Eject the card, put it back in the Aleph
```

Then flash it to the Aleph: hold **MODE** while switching the Aleph on, and
the bootloader will read the hex from the SD card. (Same procedure as before —
if the specifics differ on your unit, use whatever you've been doing.)

**If the Aleph is already running this exact binary, skip this step.**

---

## Step 2 — Start the debug serial capture (5 min) ← the important one

### Why the debug cable matters

Without the debug cable, we can only answer "does the grid light up?" — a
yes/no. With it, we can see *exactly* which of the CDC enumeration steps
succeed, which is what tells us whether a later change broke something or just
made it slower.

Specifically, the debug output is the **only** way to verify these, which are
the ones most likely to break:

- `CDC: VID accepted (0x483)` — grid accepted (checklist A2)
- `CDC: VID accepted (0x16c0)` — original monome grids still accepted
- exactly one connect event, not a stream (checklist A9)
- which transport got selected (checklist A10)

### Setup

1. Plug the USB-to-serial cable into the Aleph's **debug header** (the small
   3-pin header, not the USB port).
2. Plug the other end into the Mac.
3. Find the device:

```bash
ls /dev/tty.usbmodem* /dev/tty.usb* /dev/tty.serial* 2>/dev/null
```

4. Capture to a file (better than `screen` — we can grep it later):

```bash
# Try 57600 first; if the output is garbage, try 115200
cat /dev/tty.usbmodem* > /tmp/aleph-cdc-baseline.log
```

Leave it running in a terminal. Then power on the Aleph.

**If you can't get the debug cable working, that's fine — tell me and we'll
proceed with behavior-only verification.** It just means a couple of checklist
items get marked "not directly observed" instead of confirmed.

---

## Step 3 — The power question (2 min, but important)

Modern monome grids are USB-C and can draw real power. The Aleph's host port
was designed for older FTDI grids, which drew less.

**So:** if the grid doesn't appear or flickers, try it through a **powered USB
hub** between the grid and the Aleph. This is a known variable and we want to
rule it out early rather than misattribute it to firmware.

---

## Step 4 — Connect the grid and test (15 min)

With the debug capture running:

1. Plug the grid into the Aleph's host port.
2. Watch the debug log — you should see CDC enumeration messages.
3. On the Aleph, go to the **OPS** page. You should see a `MONOME_GRID_CLASSIC`
   operator.
4. **The grid should light up.** (Some grids light all LEDs briefly on connect;
   that's normal.)
5. **Press a key on the grid.** On the Aleph, go to the **INS** page — the
   pressed key should register as an input.
6. Try the encoder — its value should change on the INS page.

### The checklist items this covers

| Check | What to look for |
|---|---|
| **A1** | Grid enumerates (debug: CDC messages appear) |
| **A2** | Debug shows `CDC: VID accepted (0x483)` |
| **A6/A7** | Grid identified as a modern CDC grid |
| **A8** | Connect event fires; grid op appears in OPS |
| **C1** | `MONOME_GRID_CLASSIC` present in the op list |
| **C2** | Grid op has focus (it responds) |
| **C3** | Key press registers on the INS page |
| **C4** | **Grid LEDs light** ← most important single check |
| **B1/B2** | Data flowing both directions |

---

## Step 5 — Scene tests (10 min)

Load the scenes we know about, in this order:

1. **`stepwaves.scn`** — should load, and the grid step sequencer should run.
   This is our most complete known-good scene.
2. **`life.scn`** — should load and function.
3. **Load a second scene after one of those.** ⚠️ This is the important one.
   There's an open, unreproduced issue where loading a second scene caused a
   **lockup requiring a reflash**. It hasn't recurred since August, so if it
   **does** happen now, that's genuinely new information — record it carefully
   (don't reflash until after you've captured the log).
4. **After loading a scene, check the grid still responds** (press a key).

### The checklist items this covers

| Check | What to look for |
|---|---|
| **D1** | `stepwaves.scn` loads; sequencer runs |
| **D2** | `life.scn` loads and functions |
| **D3** | **No lockup on second scene load** |
| **D4** | Grid still works after a scene load |
| **C5/C5a** | Grid op gains focus after load |

---

## Step 6 — Tell me what you saw (5 min)

Report back, and it doesn't need to be formal:

- **Did the grid light up?** (yes/no)
- **Did keys register?** (yes/no)
- **Did the debug log show `CDC: VID accepted (0x483)`?** (yes/no/don't know)
- **Any lockup on the second scene?** (yes/no)
- **Anything else that surprised you?**

That's it. I'll record it against the checklist and we'll have our baseline.

---

## What happens next

With the baseline recorded, I can start **Step 1 of the migration plan** — porting
upstream's libavr32 onto the `feature/upstream-libavr32` branch, with no
behavior changes. Your `develop` branch and this baseline stay untouched as
the fallback the entire time.

Then we verify the ported build against *this* baseline, item by item.

---

## Two things I want to flag honestly

**1. Arc support isn't as trivial as it looked.** You said it should be easy
since both use modern USB-C — and you're right that the *hardware* is the same.
But upstream's arc support is 4 lines of code that only fires **if the grid
size query returns `cols == 0`**, and that query is precisely what our fork
deliberately skipped in commit `c700eba` ("assume 128, skip problematic
query").

So the chain is: **arc support → requires the grid size query → which we
skipped for an undocumented reason.**

Good news: our fork **already contains all the arc machinery**
(`monome_arc_refresh`, `monome_arc_led_set`, `ring_map_mext`, `eDeviceArc`)
— it inherited it from the 2017 base. We're only missing the CDC-specific
detection.

The reason for skipping the query is the real unknown. The baseline session
gives us a natural place to investigate it: with the debug log running, we can
see whether the grid actually answers a size query correctly. If it does, the
skip was probably a workaround for an early bug and upstream's version is
strictly better.

**2. No FTDI hardware means FTDI gets verified by code review, not testing.**
You can't test it, so I'll make sure the FTDI path is preserved *by
construction* — porting our implementation rather than adopting upstream's
CDC-only approach. There are now 8 specific FTDI checks (F1–F8) in the
checklist that get reviewed on every change.

The riskiest one is worth naming: upstream points its shared `setup_mext()` at
CDC function pointers unconditionally, while our fork deliberately does **not**
(there's a comment saying so). Porting upstream's `monome.c` wholesale would
silently break any FTDI grid that reaches that path. That's exactly the kind of
quiet regression you're worried about, and it's now an explicit checklist item.
