# Aleph Bees v0.8 — Minimal CDC Grid Test Scene

A step-by-step, beginner-friendly guide for building the simplest possible Bees scene that exercises a modern USB-CDC monome grid on an Aleph running Bees v0.8 (`develop` branch, commit `e914a0c8` and later).

This does **not** require writing any code. Everything is done on the Aleph hardware with the Bees UI.

---

## 1. Prerequisites

| Item | Why you need it |
|------|-----------------|
| **Aleph** with v0.8 firmware flashed | This guide targets the `develop` (Bees 0.8) branch. |
| **Modern monome grid** (2021+, USB-C, STM32) | These grids use CDC serial-over-USB instead of the old FTDI transport. |
| **USB cable** | Grid to Aleph host port. |
| **SD card** in the Aleph | Scenes are stored on SD. |
| **A clean/default scene loaded** | Makes it easier to reason about what you built. |
| (Optional) **USB-to-serial cable** to the Aleph debug header | Lets you see `print_dbg` CDC enumeration messages at 57600 baud. Helpful, but not required. |

### Verify the firmware build

If you built the firmware yourself, confirm it includes the grid operators. In your repo:

```bash
cd /Users/brettgershon/aleph/develop/apps/bees
grep -E "op_monome_grid_classic|op_monome_grid_raw" config.mk src/op*.mk 2>/dev/null
```

You should see both `op_monome_grid_classic.c` and `op_monome_grid_raw.c` compiled into Bees.

---

## 2. Booting up

1. Insert the SD card.
2. Power on the Aleph.
3. You will see boot text, then the **SCENES** page.
4. The default scene loads automatically. You should be looking at a list of scene names with one highlighted.

If the screen is blank or shows an error, the SD card may be missing, the DSP module may be missing, or the default scene may be corrupt. Fix that first before testing the grid.

---

## 3. Bees UI navigation basics

The Aleph front panel has:

- **Four encoders** (ENC0, ENC1, ENC2, ENC3), top-left to top-right.
- **Four soft keys** (SW0, SW1, SW2, SW3), bottom-left to bottom-right.
- **MODE switch** above the encoders (toggles Play mode).
- **POWER switch** (press-and-hold to shut down).

### Global navigation rules

| Control | What it does almost everywhere |
|---------|--------------------------------|
| **ENC0** (top-left) | Scroll the **page** (INS → OUTS → PRESETS → OPS → SCENES → DSP and back). |
| **ENC1** (top-right) | Scroll the **selection** (the highlighted line) on the current page. |
| **SW3** (bottom-right) | Hold to enter **ALT mode**. Many keys have an alternate function while SW3 is held. |
| **SW0..SW2** | Context functions shown in the bottom footer labels. |
| **MODE switch** | Toggle **Play mode**. In Play mode, encoders/switches become network inputs instead of menu controls. |

The bottom four footer rectangles show the current function of SW0–SW3. Learn to read those labels; they change per page and per ALT state.

---

## 4. Adding a grid operator

We will add a `GRID` operator (`MONOME_GRID_CLASSIC`). It is the simplest grid operator for testing: it gives you key X/Y/VAL outputs and lights LEDs automatically when you press keys.

### Step-by-step

1. **Turn ENC0** until the header says **OPERATORS**. You are on the OPS page.

2. **Look at the bottom-right footer.** It should show `+GRID` (or similar) in a small box above the normal footer. This is the operator type that will be created next.

3. **Turn ENC3** (top-right, the "fast" encoder on this page) to scroll through operator types. Stop when the box shows **`+GRID`**.
   - The list is alphabetical-ish. Grid-related operators include `ARC`, `GRID`, `GRIDRAW`, `LIFE`, `MP`, `STEP`, `WW`.
   - For this test, pick `GRID` (`MONOME_GRID_CLASSIC`).

4. **Press SW2** (bottom-middle, labeled **CREATE** in normal mode). A new `GRID` operator is inserted into the list at the highlighted position.

5. **Confirm it exists.** The OPS page now lists something like:

   ```
   9. GRID
   ```

   The exact index number depends on how many operators are already in the scene.

> **Tip:** If you accidentally add the wrong operator, hold **SW3** (ALT) and press **SW2** (now labeled **DELETE**) to remove the highlighted operator.

---

## 5. Connect the grid (hardware)

1. **Plug the grid into the Aleph host USB port** using a USB cable.
2. Wait a few seconds.

### What should happen

- The grid should light up briefly or respond in some way once the scene is focused (next section).
- If you have a debug serial connection, you should see CDC enumeration messages ending with something like:

  ```
  CDC: SUCCESS - device installed!
  got CDC monome device connection
  ```

If nothing lights up yet, that is normal until the operator gets **focus**.

---

## 6. Give the grid operator focus

The `GRID` operator has an input called **FOCUS**. When FOCUS is `1`, the operator owns the grid; when `0`, it ignores it.

By default, a newly created `GRID` operator should already have focus set to `1`. But we will verify and set it explicitly so you learn the Inputs page.

### Inspect/set FOCUS

1. **On the OPS page**, make sure `GRID` is highlighted.
2. **Press SW0** (bottom-left, labeled **INPUTS**). The screen jumps to the **INPUTS** page and the selection is positioned on the first input of that GRID operator.
3. You should see a line like:

   ```
   9.GRID/FOCUS    1
   ```

   (The number in front is the global input index; the operator index and input name come after.)

4. If the value is not `1`, **turn ENC2** or **ENC3** to change it to `1`.
   - ENC2 = slow change.
   - ENC3 = fast change.

5. The operator now has focus. The grid LEDs should respond to key presses in the next section.

---

## 7. Test key presses (verify events reach the operator)

The `GRID` operator has three outputs:

| Output | Meaning | Range |
|--------|---------|-------|
| **COL** | Column of the key pressed | 0–15 |
| **ROW** | Row of the key pressed | 0–7 (for 8-row grids) or 0–15 |
| **VAL** | Press (`1`) or release (`0`) | 0 or 1 |

### Watch the outputs

1. **Press a grid key.**
2. Look at the Aleph screen. If you are still on the **INPUTS** page, nothing will show the output directly. We need to go to the **OUTPUTS** page.

3. **Turn ENC0** until the header says **OUTPUTS**.
4. Scroll to the outputs of your `GRID` operator. You will see lines like:

   ```
   9.GRID/COL  -> ?
   9.GRID/ROW  -> ?
   9.GRID/VAL  -> ?
   ```

5. **Press and release a grid key.** You will not see a live value printed here, but you can **connect** these outputs to something visible (a parameter, an LED, or the Play screen). The next section does exactly that.

### Why this is a valid test

If the grid is connected via CDC and the operator has focus, every key press/release fires `GRID/COL`, `GRID/ROW`, and `GRID/VAL`. Even without a visible target, the event has arrived. We will make it visible next.

---

## 8. Test LED output (make the grid light up)

`MONOME_GRID_CLASSIC` lights its own LEDs automatically when you press keys, **if** the operator has focus and the input mode is right.

The operator has two mode inputs that affect LED behavior:

| Input | Meaning |
|-------|---------|
| **TOG** | `0` = momentary LEDs (light only while held). `1` = toggle LEDs (press to toggle on/off). |
| **MONO** | `0` = polyphonic (many LEDs can be lit). `1` = monophonic (only one LED lit at a time). |

### Make LEDs light on press

1. Go back to the **INPUTS** page (`ENC0` until header says **INPUTS**).
2. Scroll to your `GRID` operator inputs if needed.
3. Set:
   - `GRID/FOCUS = 1`
   - `GRID/TOG = 0`
   - `GRID/MONO = 0`
4. Press a grid key. The corresponding LED should light while you hold it and turn off when you release.

### Try toggling LEDs

1. Set `GRID/TOG = 1`.
2. Press a key once → LED turns on.
3. Press the same key again → LED turns off.

If this works, CDC grid communication is working in both directions: key events from the grid **to** the Aleph, and LED commands from the Aleph **to** the grid.

---

## 9. Optional: connect GRID output to an on-screen value

If you want to see numbers change on the Aleph screen when you press the grid, route `GRID/VAL` to a visible input.

The simplest visible target is a **BIGNUM** operator or the `ENABLE` input of a **SCREEN** operator, but those require understanding more operators. For a pure CDC connectivity test, the LED feedback in step 8 is enough.

If you do want a numeric display:

1. Add a **BIGNUM** operator on the OPS page.
2. Go to **OUTPUTS**, select `GRID/VAL`.
3. Press **SW2** (bottom-middle). The footer label changes to **CONN** (connect), indicating you are choosing a target.
4. Turn **ENC3** to scroll through available inputs. Find the BIGNUM `VAL` input.
5. Press **SW2** again to confirm the connection.
6. Go to **PLAY** mode (MODE switch). You should see a large number that flips between `0` and `1` as you press/release the grid.

---

## 10. Saving the scene

Once the test works, save it so you do not have to rebuild it.

1. **Turn ENC0** to the **SCENES** page (header says **SCENES**).
2. The current scene name is shown in the header. If it is `_`, you need to name it.
3. **Hold SW3** (ALT). The header becomes an editable string with a cursor.
4. **Turn ENC2** to move the cursor left/right.
5. **Turn ENC3** to change the character under the cursor.
6. Name it something like `cdc_grid_test`.
7. **Release SW3** to exit ALT mode.
8. **Press SW0** (bottom-left, labeled **STORE**). The Aleph writes the scene to the SD card.

> **Important:** Bees scenes are tied to the DSP module named in the scene. Saving a scene also records which module it expects. For a grid-only test, the default module is fine.

---

## 11. Troubleshooting

| Symptom | Likely cause | What to check |
|---------|--------------|---------------|
| **Grid does nothing when plugged in** | No operator has focus, or CDC enumeration failed. | Verify `GRID/FOCUS = 1`. Check debug serial for CDC messages. |
| **Debug serial shows `CDC: unsupported VID, rejecting`** | Wrong VID or firmware missing VID fix. | Modern grids report `VID=0x0483`. If you see a different VID, the grid may not be a monome device or the VID fix did not make it into your build. |
| **CDC enumerates, but no key events** | Grid operator not focused, or another grid operator stole focus. | Go to INPUTS and confirm `GRID/FOCUS = 1`. Only one grid operator can have focus at a time. |
| **Key events but no LEDs** | TOG/MONO inputs set oddly, or the grid's LED range is not being refreshed. | Verify `FOCUS=1`, then try `TOG=0`, `MONO=0`. |
| **LEDs light on press but not on release** | Normal for `TOG=0, MONO=0` momentary mode. If release stays lit, you may have `TOG=1`. | Toggle `TOG` to `0`. |
| **Grid works, then stops after loading another scene** | The other scene has no grid operator, or it has one with `FOCUS=0`. | Rebuild or edit the scene, or recall your saved test scene. |
| **Screen freezes or makes noise on scene recall** | Version mismatch between scene and DSP module, or a corrupt scene. | Power-cycle, load a known-good scene, then save a new clean test scene. |
| **Cannot find `GRID` in the operator list** | Firmware was not built with `op_monome_grid_classic.c`. | Rebuild Bees with the grid operators enabled. |

### Quick serial debug check

If you have a serial terminal:

```bash
screen /dev/cu.usbmodem* 57600
```

Then plug in the grid. A successful connection looks like:

```
run uhi_cdc_install
CDC install: VID=0x0483 PID=0x...
CDC: VID accepted, parsing descriptors...
found CDC communication interface
found CDC data interface
allocating bulk endpoint
allocating bulk endpoint
CDC: interface check - comm:1 data:1 ep_in:0x82 ep_out:0x02
CDC: SUCCESS - device installed!
CDC: uhi_cdc_enable called
CDC: device enabled, calling cdc_change(true)
got CDC monome device connection
```

If you do not see that, the problem is below the Bees scene layer (firmware, cable, grid, or USB host hardware).

---

## 12. Summary of the minimal test

1. Boot Aleph with v0.8 firmware.
2. Navigate to **OPS** page (`ENC0`).
3. Select operator type `GRID` with `ENC3`.
4. Press **SW2** to create it.
5. Plug in the modern grid.
6. On **INPUTS** page, set `GRID/FOCUS = 1`, `GRID/TOG = 0`, `GRID/MONO = 0`.
7. Press a grid key → LED lights under your finger.
8. Release → LED turns off.
9. If that works, CDC grid connectivity is verified end-to-end.
10. Save the scene on the **SCENES** page: hold **SW3** (ALT), name it, release **SW3**, press **SW0** (STORE).

---

## References

- Firmware source (this build): `/Users/brettgershon/aleph/develop`
- Grid operator source:
  - `apps/bees/src/ops/op_monome_grid_classic.c` / `.h`
  - `apps/bees/src/ops/op_monome_grid_raw.c` / `.h`
- Bees UI/scene docs: `apps/bees/docs/guide.txt`, `apps/bees/docs/ops.md`
- CDC debug guide: `development/docs/testing/CDC_DEBUG_GUIDE.md`
- Project state: `projects/aleph/.context/STATE.md`
