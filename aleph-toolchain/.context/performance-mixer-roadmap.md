# Aleph Performance Mixer — Source-Grounded Roadmap

**Date:** 2026-12-12  
**Status:** roadmap / awaiting headroom prototype  
**Agent:** aleph-specialist (ollamapro/kimi-k2.7-code)  
**Project workspace:** `/Users/brettgershon/aleph`

This document is the validated creative plan for turning Aleph into a small, dynamic 2–4 instrument performance mixer while keeping the Bees sound-computer capabilities intact. It is based on a read-only source audit of the actual Aleph/Bees firmware, not on assumptions.

---

## 1. What the code actually supports

### Audio I/O plumbing
- 4 ADC / 4 DAC are handled on the **Blackfin** (`bfin_lib_block/src/audio.h`, `bfin_lib/src/isr.c`).
- Audio is passed via **fixed buffers**, not a patchable graph.
- A single DSP `.ldr` is loaded into the Blackfin at a time.
- **Cross-module routing is impossible** without redesigning the DSP load model (`avr32/src/bfin.c` reboots the Blackfin on module load).
- **Inside one module:** `lines` already uses 4×4-ish mix matrices (`mix_adc_dac[4][4]`, `mix_del_dac[2][4]`, etc.). A new mixer module can do the same.

### DSP module architecture
- Contract: `module_init()`, `module_process_frame()` / `module_process_block()`, `module_set_param()`.
- All current modules are hard-wired to 4 inputs and 4 outputs.
- `lines` and `waves` already expose matrix-style param sets.
- Existing primitives to reuse: `delayFadeN` crossfades, `mix.c` attenuator, `filter_1p.c`, `pan.c`.

### Bees operator / scene model
- Bees has a **patchable control graph** of operators, not an audio graph.
- Connections are single-target per output (`net_connect()` in `apps/bees/src/net.c`).
- Scenes save the operator list and **reboot the DSP if the module name changed**.
- Same-module scene recall skips the DSP reboot but still calls `app_pause()`/`app_resume()` and re-sends every param.
- Fixed/dynamic limits are generous: up to 256 params/ins/outs, 128 ops (or 512/512/256 in dynamic build).

### Grid and screen
- There is **no built-in grid-page abstraction**. Grid UI lives inside operators; a mixer grid UI would be a **new operator**.
- OLED pages are a separate concept (`apps/bees/src/pages.h` defines 8 pages: Ins, Outs, Presets, Ops, Scenes, Dsp, Gathered, Play).
- Screen is 128×64, redrawn at ~20 Hz via dirty-region SPI.
- Heavy drawing in the AVR32 main loop is a risk because that loop also drives Blackfin SPI param transport.

### Teletype
- **There is no Teletype support in Bees today.** No `op_teletype`, no TT parser, no ii bindings.
- Adding TT requires a new I²C/ii operator and protocol mapping — all new firmware.

### CPU split
- **AVR32:** UI, SD/files, Bees network, SPI to Blackfin, USB Monome/MIDI/HID, OLED.
- **Blackfin:** all audio processing. A 4×4 routing matrix **must live in the Blackfin module**.
- **CPU measurement is currently broken.** `op_cpu` exists but the underlying `bfin_get_audio_cpu()` is `#if 0` disabled.

---

## 2. Key constraints for the mixer idea

1. **Everything must fit inside one Blackfin DSP module.** You cannot route audio between `lines` and `waves` without stopping audio and rebooting the DSP.
2. **A new mixer module is the right architecture.** It replaces `lines`/`waves` during a mixer set.
3. **Scene transitions are not glitchless today.** Same-module recall avoids the DSP reboot but still pauses/resumes audio and re-sends all params.
4. **Teletype is a separate, large project.** Do not treat it as a quick param mapping.
5. **Headroom is unknown until measured.** The first milestone must be a cycle-count prototype.

---

## 3. Validated roadmap

### Milestone 1 — Headroom prototype (go/no-go gate)
**Goal:** confirm the Blackfin can afford a 4×4 gain matrix at 48 kHz.

**Files to touch:**
- `aleph/modules/mix/mix.c` or new `aleph/modules/mixer/mixer.c`
- `aleph/bfin_lib_block/src/main.c`
- `aleph/bfin_lib_block/src/spi.c`
- `aleph/avr32/src/bfin.c`

**Effort:** 1–2 days.  
**Go/No-go:** Go only if measured audio CPU is comfortably below 50% per block at 48 kHz. If the old per-sample `bfin_lib` path must be used, headroom will be tighter.

### Milestone 2 — Mixer DSP module
**Goal:** a loadable `.ldr` with 4×4 gain matrix, optional smoothers, and send/return busses.

**Files to touch:**
- New `aleph/modules/mixer/`:
  - `mixer.c` (`module_init`, `module_process_block`, param handling)
  - `params.c`/`params.h` (16 gain params + send/return + optional meter outs)
  - `Makefile` (model on `aleph/modules/lines/Makefile`)
- Reuse from `aleph/dsp/`: `filter_1p.c`, `fade.c`, `pan.c`
- Reuse/adapt `aleph/modules/lines/delayFadeN.c` for FX/looper crossfade

**Effort:** 3–5 days.  
**Go/No-go:** Go only if it builds, loads from SD, all 16 gains respond, and audio is clean.

### Milestone 3 — Bees UI (screen page + grid operator)
**Goal:** edit matrix, view meters, recall presets.

**Files to touch:**
- `aleph/apps/bees/src/pages.h` — add `ePageMixer`
- `aleph/apps/bees/src/pages.c` — register the page
- New `aleph/apps/bees/src/pages/page_mixer.c`
- `aleph/apps/bees/src/render.c` — meter helpers
- Optional new `aleph/apps/bees/src/ops/op_mixer_grid.c`

**Effort:** 3–5 days.  
**Go/No-go:** Go only if fast encoder/grid gestures do not cause audio dropouts. If they do, throttle UI updates or move them to a lower-priority timer.

### Milestone 4 — Teletype / ii command surface
**Goal:** bind TT-style I²C commands to mixer params.

**Files to touch:**
- `aleph/libavr32/src/i2c.c` / `ii.h`
- New `aleph/apps/bees/src/ops/op_teletype.c`
- `aleph/apps/bees/src/op.c` — add to `op_registry`/`userOpTypes`

**Effort:** 1–2 weeks.  
**Go/No-go:** Go only if Milestones 1–3 are done. This is the highest-risk “nice-to-have” and can be cut.

---

## 4. Risks and unknowns

1. **Blackfin headroom** — cycle counting is disabled; prototype first.
2. **bfin_lib vs bfin_lib_block** — existing modules are split. New module should use block-based processing.
3. **SPI param-change flood** — rapid grid crosspoint changes could saturate the control link.
4. **Main-loop contention** — OLED meter drawing plus Blackfin SPI transport on AVR32 could glitch.
5. **SDRAM bandwidth** — multiple send/return delay/loop lines may hit SDRAM limits.
6. **Teletype is from-scratch firmware** — not a simple mapping exercise.

---

## 5. Workboard cards created

Cards added to the `aleph-bees` board:

1. **Validate Blackfin headroom for 4x4 gain matrix** — `98d34b92-...` (ready, no blockers)
2. **Implement 4x4 mixer DSP module** — `7603f4b1-...` (blocked by #1)
3. **Add Bees screen page / grid operator for mixer** — `c7d79342-...` (blocked by #2)
4. **Add send/return busses and crossfade/looper primitives** — `a112eb36-...` (blocked by #2)
5. **Add Teletype / ii command surface for mixer** — `6c4d63a6-...` (blocked by #3)

---

## 6. Next action

Run the headroom prototype (card #1) before committing to the rest. The creative idea is solid, but its feasibility hinges on measured Blackfin CPU usage.
