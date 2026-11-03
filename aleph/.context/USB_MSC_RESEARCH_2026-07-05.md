# USB Mass Storage Research: monome Aleph

**Date:** 2026-07-05
**Researcher:** the-researcher
**Sources:** monome/aleph repo, monome/libavr32 repo, ASF 3.7.3 sources, monome docs, GitHub issues/PRs, forum/web search.

## Executive Summary

USB Mass Storage Class (MSC / UHI_MSC) support was **never implemented for the Aleph**, though the underlying Atmel Software Framework (ASF 3.7.3) and the monome `libavr32` fork do ship the complete USB Host MSC stack and a FAT filesystem layer. It appears to have been an **unrealized aspiration** rather than a removed feature. The `UHI_MSC` symbol was present in the original `conf_usb_host.h` configuration template but the Aleph application layer never wired it to a storage backend or filesystem.

**Recommendation:** Defer re-enabling `UHI_MSC` until after the core sample-transfer workflow (SD card via SPI) is proven and stable. Restoring the USB host MSC class is technically feasible but requires significant integration work (FAT layer, LUN access abstraction, sample-loading UI changes, power/enum validation). It is a reasonable **future enhancement**, not a quick fix.

---

## 1. Was USB mass storage ever implemented or planned for the Aleph?

### 1.1. What the repos say

- **monome/aleph (`dev` branch, current):** `avr32/src/conf/conf_usb_host.h` is identical to the upstream `libavr32/conf/conf_usb_host.h` and only enables:
  - `UHI_HID` (monome grids, HID controllers)
  - `UHI_CDC` (serial / FTDI-style devices)
  There is **no `UHI_MSC` enable** and no mass-storage application code in `avr32/src/`, `avr32/src/filesystem.c`, or the BEES code.

- **Historical commits:** A review of the commit history for `avr32/src/conf/conf_usb_host.h` and `libavr32/conf/conf_usb_host.h` shows the file has largely followed the libavr32 template. No commit message in the Aleph repo mentions "MSC", "mass storage", "USB drive", or "thumb drive".

- **The `sample-transfer` branch (PR #308):** This community branch by `prgmsoftware` implemented faster sample transfer to the **SD card** via SPI. It is **unrelated to USB MSC**; it optimized SD card reads/writes and added a sample-loading path in the modules. This is the closest historical effort to "easier sample loading", and it explicitly uses the SD card, not a USB thumb drive.

### 1.2. GitHub issues / forums

- GitHub search for `repo:monome/aleph "mass storage" OR "thumb drive" OR "USB storage"` returned **zero results**.
- Search for `MSC OR UHI_MSC` returned only unrelated issues (SVF topology).
- Issue #67 ("usb hub support") is the canonical USB-host infrastructure ticket; its discussion covers hubs/HIDs, not MSC.
- Web/forum search for "Aleph USB thumb drive / mass storage" found no user discussion; documentation consistently identifies the **SD card slot** as the sample/preset storage medium.

### 1.3. Conclusion

USB MSC was **never wired into the Aleph firmware**. The `UHI_MSC` bit in `conf_usb_host.h` may have been toggled experimentally at some point, but no application-level code, filesystem bridge, or UI for USB drives exists. It was at best a **planned/aspirational** feature, not a previously working one.

---

## 2. Does upstream monome `libavr32` include `UHI_MSC` support?

**Yes, fully.**

The monome `libavr32` fork of ASF 3.7.3 contains the complete USB Host Mass Storage Class implementation:

| Component | Location in monome/libavr32 |
|-----------|------------------------------|
| Host MSC class driver | `asf/common/services/usb/class/msc/host/uhi_msc.h/.c` |
| Memory/LUN abstraction | `asf/common/services/usb/class/msc/host/uhi_msc_mem.h/.c` |
| Example config template | `asf/common/services/usb/class/msc/host/module_config/conf_usb_host.h` |
| Storage access abstraction (LUNs) | `asf/common/services/storage/ctrl_access/` |
| FAT filesystem wrapper | `asf/common/services/storage/fat/` |
| FatFs third-party library | `asf/thirdparty/fatfs/` |

The example `module_config/conf_usb_host.h` even shows the required `#define USB_HOST_UHI_MSC` enable block, which is commented out by default:

```c
//! To authorize the Host MSC class
//#define USB_HOST_UHI_MSC
//#define UHI_MSC_CHANGE(dev_cmd, dev_status)  // Callback when a MSC device is connected/disconnected
```

The `libavr32/conf/conf_usb_host.h` that the Aleph uses does **not** define `USB_HOST_UHI_MSC`, matching the default template.

---

## 3. Is USB thumb drive sample loading feasible on the Aleph hardware?

### 3.1. Hardware capability

- The Aleph uses an **Atmel AT32UC3A** AVR32 MCU with a built-in **USB 2.0 Full-Speed host** controller (12 Mbit/s).
- ASF 3.7.3 supports USB Host MSC on the UC3A series.
- The board has a dedicated **USB A host port** (intended for grids/MIDI/serial controllers).
- Power: the host port is likely current-limited; many thumb drives enumerate and draw 100–200 mA, which may be within the Aleph's USB VBUS budget, but this would need hardware verification.

### 3.2. Software capability

ASF provides the pieces, but integration is non-trivial:

1. **Enable `UHI_MSC`** in `conf_usb_host.h`.
2. **Implement `UHI_MSC_CHANGE()`** callback to detect MSC device connection/removal.
3. **Implement a LUN access backend** (`ctrl_access`) that routes MSC LUN requests to `uhi_msc_mem` read/write functions.
4. **Mount the FAT filesystem** on the USB LUN and integrate it with the existing file system code (`filesystem.c`).
5. **Update sample-loading logic** in BEES / DSP modules to look for WAV/sample data on the USB volume as well as (or instead of) the SD card.
6. **Add user feedback** (OLED, LEDs) for "USB drive inserted / scanning / reading".

### 3.3. Performance expectations

- USB full-speed MSC throughput is typically ~500–900 KB/s practical read speed with small embedded CPUs.
- The `sample-transfer` PR author reported about **300 KB/s** over the **SD card** interface. USB MSC could be comparable or slightly better for large sequential reads, worse for random access.
- The Aleph has **64 MB SDRAM**, so a few minutes of 16-bit mono samples can be cached; streaming from USB in real time is likely not viable.

### 3.4. Conclusion on feasibility

**Technically feasible**, but not a small change. It is a feature addition, not a bug fix.

---

## 4. What would be required to re-enable or implement USB mass storage support?

### 4.1. Firmware changes

1. **Configuration**
   - Add `#define USB_HOST_UHI_MSC` to `libavr32/conf/conf_usb_host.h` (or the Aleph's override).
   - Add the MSC host driver to the build (`uhi_msc.c`, `uhi_msc_mem.c`).

2. **Storage access layer**
   - Implement or adapt `ctrl_access` LUN functions for the USB MSC LUN.
   - Map the MSC LUN as a new logical drive in the FAT layer.

3. **Filesystem integration**
   - Extend `avr32/src/filesystem.c` / `fs.h` to recognize a second volume (USB).
   - Decide precedence: SD vs. USB, or a combined search path.

4. **Application / UI**
   - Add a BEES op or scene-level option to load samples from USB.
   - Provide connection/disconnection handling and error UI.

5. **Power and enumeration validation**
   - Test a variety of thumb drives and powered/unpowered hubs.
   - Verify VBUS current and hub compatibility.

### 4.2. Build / dependency notes

- `uhi_msc` depends on `uhc` (USB host core), `uhi_msc_mem`, and the `ctrl_access` / `fatfs` services.
- The Aleph already uses `conf_access.h` for SD/MMC access; a similar block can be added for USB.

---

## 5. Recommendation

- **Do not restore `UHI_MSC` now.** There is nothing to "restore" — it was never enabled at the application level. Turning on the class driver alone would not give the user USB sample loading.
- **Defer as a future enhancement.** USB MSC is a viable medium-term feature if there is user demand, but it requires careful integration with the existing SD-card file system and BEES sample workflow.
- **Keep the current SD-card sample-transfer path as the priority.** The `sample-transfer` PR (#308) and any follow-up work should stabilize and document SD-based sample loading first. Once that is solid, USB MSC can be added as a parallel source.
- **If pursued later:** create a spike that (a) enables `UHI_MSC`, (b) enumerates a thumb drive, and (c) reads a file, before attempting BEES integration.

---

## Appendix: Key URLs

- monome/aleph repo: https://github.com/monome/aleph
- monome/libavr32 repo: https://github.com/monome/libavr32
- Aleph docs: https://monome.org/docs/aleph/information/
- Aleph issue #67 (USB hub support): https://github.com/monome/aleph/issues/67
- PR #308 (SD card sample transfer): https://github.com/monome/aleph/pull/308
