# Aleph Bees — Test Card (2026-10-30)

Everything needed for the next hardware session, in one place.

---

## ⚠️ Two separate things go on the card

They are **independent** — the scene files are data, the hex is firmware.
For a cascade that spans the full 16 columns you want **both**.

---

## 1. Firmware → `app/aleph-bees.hex`

```bash
cp ~/aleph/artifacts/size-fix-2026-10-30/aleph-bees.hex \
   /Volumes/ALEPH/app/aleph-bees.hex
```

sha256 `1436cffb5d3ed187771c70ede310724c1cafc6436a764ddcc173f35dc6ca3f0d`

Includes **both** firmware fixes:
- `d80c1798` — `DEBUG_MONOME` gate (removes the blocking `print_dbg` from the
  grid key-event path → **no more audio dropouts**)
- `11b5d6c8` — grid width comes from the detected grid, not the scene

Then: hold **MODE** while powering on the Aleph to flash.

## 2. Scenes → `data/bees/scenes/`

```bash
cp ~/aleph/artifacts/scene-fixes-2026-10-30/scenes/default.scn \
   /Volumes/ALEPH/data/bees/scenes/default.scn
cp ~/aleph/artifacts/scene-fixes-2026-10-30/scenes/mpdrumssss.scn \
   /Volumes/ALEPH/data/bees/scenes/mpdrumssss.scn
```

| File | sha256 (first 16) |
|---|---|
| `default.scn` | `2eec8eeccd8292ed` |
| `mpdrumssss.scn` | `ca82859123869588` |

No flashing needed for scenes — just copy them onto the card.

**Eject the card properly** (Disk Utility, or Cmd+Q in Finder — don't yank it;
it's your only copy of the scenes).

---

## Rollback

```bash
cp ~/aleph/artifacts/baseline-2026-08-03/aleph-bees.hex \
   /Volumes/ALEPH/app/aleph-bees.hex
```

The baseline is the known-good Aug 3 binary (`8305bdc8...a4542`).

---

## What to test

### A. Regression — everything that was working
| Check | Expected |
|---|---|
| Grid enumerates, LEDs light | ✅ |
| Grid keys register | ✅ |
| `stepwaves.scn` loads and plays | ✅ |
| **No audio dropouts during fast grid gestures** | ✅ (fixed by `d80c1798`) |
| **Cascade rows 2–8 fire** | ✅ (fixed by `5168d802`, scene) |

### B. The new thing — grid width
| Check | Expected |
|---|---|
| **`mpdrumssss` cascade spans the full 16 columns** | 🎯 a cascade started at column 12 should now travel to column 1, not stop at column 8 |
| `stepwaves` sequencer width | 🎯 should now span 16 columns instead of 8 — worth checking if it previously wrapped early |
| Cascade still fires for every row | ✅ |
| Audio dropouts still gone | ✅ |

### C. If the cascade still stops at column 8
Then the width is clamped somewhere else. Next place to look is
`op_cascades_trigger()`, where `op->points[op->rule_dests[n]]` is bounded by
`op->XSIZE-1` — confirm `XSIZE` reaches 16 at runtime.

---

## Optional: debug serial capture

```bash
ls /dev/tty.usbmodem* /dev/tty.usb* 2>/dev/null
cat /dev/tty.usbmodem* > /tmp/aleph-cdc.log    # 57600 baud, try 115200 if garbled
```

Useful for checking the CDC enumeration messages
(`CDC: VID accepted (0x483)`). With `DEBUG_MONOME=0` the *grid key* debug
prints are suppressed, but USB enumeration prints remain.

---

## Current repo state

| | |
|---|---|
| Branch | `develop` |
| HEAD | `39117aad` |
| Pushed | ✅ all commits on `origin/develop` |
| Working tree | clean |
| Baseline binary | preserved in git at `artifacts/baseline-2026-08-03/` |

### The chain of fixes so far
| Commit | What | Verified |
|---|---|---|
| `d80c1798` | `DEBUG_MONOME` gate — kills the audio dropouts | ✅ hardware |
| `5168d802` | converter writes cascade init defaults | ✅ hardware |
| `11b5d6c8` | grid width from the detected grid | ⏳ **this session** |
| `43fc3be5` | converter moved into the repo | — |
| `acc2f878` | `.gitmodules` points at the fork branch (no more silent pin drift) | ✅ verified |
| `9d516192` | `BUILD.md` fixed — `aleph-builder` is the one image, both toolchains | ✅ verified |
