---
title: "How to Fix a Supernote Template That Won't Appear in MyStyle"
created: 2026-04-30
updated: 2026-04-30
domain: grids
stage: knowledge
tags:
  - supernote
  - template
  - troubleshooting
  - mystyle
  - sop
aliases:
  - "Supernote template not showing"
  - "Supernote MyStyle fix"
---

# How to Fix a Supernote Template That Won't Appear in MyStyle

*Two separate failure modes: (1) file specification wrong — template uploads but doesn't show as selectable, (2) sync failure — file never reaches the device. Diagnose which before troubleshooting.*

## Device and resolution specs

| Model | Resolution |
|-------|-----------|
| A5X | 1404×1872px |
| A6X2 Nomad | 1404×1872px |
| A6X | 1404×1872px |

**Bit depth required:** 8-bit grayscale PNG (not RGB or RGBA)

## Problem 1: Template uploads but doesn't appear as selectable

The file arrived but Supernote won't recognize it.

**Check file specs:**
```bash
file /path/to/your/template.png
# Or with ImageMagick:
identify /path/to/your/template.png
```
You're looking for: PNG, correct resolution, 8-bit grayscale.

**Convert RGB to grayscale if needed:**
```bash
convert input.png -colorspace Gray -depth 8 output.png
```

**If specs are correct:** Restart the device. Templates sometimes don't appear until after a reboot.

## Problem 2: File not syncing to device at all

The file never reached the MyStyle folder.

**If using Supernote Partner app:**
1. Quit and reopen the Partner app — it sometimes loses connection state while appearing functional
2. Check whether the Partner app shows the file in MyStyle on *its* end (not the device)
3. Try dragging the file in again — uploads can silently fail
4. If still failing: upload directly via the cloud web interface (cloud.supernote.com) to bypass the Partner app entirely

**If device thinks sync is complete but file is missing:**
- Check cloud.supernote.com — does the PNG appear there?
- If yes in cloud, not on device: sync issue on device side. Force sync: Settings → Account → Sync Now
- If no in cloud: upload never completed

**Rule out file naming:** Strip spaces and special characters. Try something simple like `template-test.png`.

**Rule out storage:** Check if device internal storage is full.

## Diagnosis sequence

1. Is file in cloud.supernote.com? → No: upload problem. Yes: sync problem.
2. Is file correct specs (1404×1872, 8-bit grayscale)? → No: convert it. Yes: restart device.
3. Still not appearing after restart? → Re-upload via cloud web interface directly.

*Domain: [[00_Grids Hub]]*
