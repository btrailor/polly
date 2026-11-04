# Aleph BEES 2026 → 1.0 — Working Strategy

**Companion to `ROADMAP-2026.md`.** The roadmap is the plan; this is the
working surface for the decisions and evidence as they accumulate.

---

## The strategic thesis

**Adoption comes from incrementing upstream, not from offering a fork.**

The 2026-11 work put that in a concrete position:

- No libavr32 fork — we track upstream `main`.
- Reproducible builds from a clean clone, byte-identical.
- CDC grid works on hardware against upstream's code.
- An open upstream PR with a real reproduction.
- Greg Wuller (monome member, actively working on Aleph CDC) has confirmed
  overlap and is in discussion.

**The argument to the community is therefore:** *"this does the things you
asked upstream, one issue at a time, and every diff is reviewable."*

---

## Key findings that changed the plan

### 1. The real hardware gap is TRIGGERS + PARAM, not CV

**Brett's correction (2026-11-03, 21:15):** *"teletype has the 8 trigger
inputs that aleph does not have + a parameter input which is dedicated to
modulating the parameter knob."*

Verified:
- `monome/teletype` `src/state.h`: `#define TRIGGER_INPUTS 8`
- Read as **digital GPIO on `A00`–`A07`**: `gpio_get_pin_value(A00 + data)`
  in `module/main.c` (`handler_Trigger`); `A00` is `AVR32_PIN_TDI` in
  `libavr32/conf/teletype/conf_board.h`
- **Parameter input**: dedicated ADC channel `adc[1]` → `ss_set_param()`,
  separate from CV (`adc[0]` → `ss_set_in()`)

Aleph side:
- **No digital trigger inputs at all.** `avr32/src/switches.c` has
  `NUM_SW 8` but those are the 4 front-panel function keys + mode/power +
  2 footswitches — on the panel, not external inputs.
- **No absolute knob.** 4 quadrature encoders (`NUM_ENC 4`); the 4 ADC
  channels are **all CV-in** (`apps/bees/src/ops/op_adc.c`: "ADC system
  operator, 4 channels").

CV counts are 4/4 on both — teletype's `CV_COUNT 4` is 4 *stereo-paired*
logical CVs. The Aleph's 4 ADC + 4 DAC map on with only a scoping
difference. So CV is a bridge layer; triggers and PARAM are real gaps.

**libavr32 already has the event types:** `libavr32/src/events.h` defines
`kEventTrigger` (*"Trigger EVENT (8 digital inputs)"*) plus
`kEventII`/`kEventIItx`/`kEventIIrx`. But the Aleph's `conf_board.h` defines
**no trigger pins and no II pins**, and `libavr32/src/i2c.c` never posts an
II event. **Specified but unimplemented** — so this is "implement a known
design", not "invent one".

**Where the 8 triggers could come from:** Teensy-as-crow-slave (recommended
— real digital inputs, reuses the protocol both sides speak, converges with
the I2C track) > crow digital I/O over ii (verify first) > free GPIO
(count is small, several pins spoken for) > MIDI-CC (mapped, not physical).

**How PARAM is provided:** encoder 0 ↦ PARAM with a reset modifier —
reuses the Aleph's existing encoder↦param relationship, costs no hardware.

### 1b. One module at a time — and BEES carries CV, not audio

**The Aleph runs exactly ONE Blackfin module at a time.** Architectural, not
a performance limit:
- `files_load_dsp_name()` (`apps/bees/src/files.c:181`) loads one `.ldr`,
  `bfin_load_buf()` **reboots the Blackfin** with it, loads one descriptor.
- `bfin_lib/src/main.c`: `module_init()` once, then `while(1)`.
- `bfin_lib/src/module.h`: singleton `gModuleData`, `IN_PORTS 4`,
  `OUT_PORTS 4`.

**BEES carries CV, not audio** — it is a modulation environment, not a mixer.

| | OP-1 | Norns | Aleph |
|---|---|---|---|
| Patch carries | audio (4 tracks) | audio (engine + softcut) | **CV only** |
| Multi-instrument? | tape-layered | **yes** (engine *and* softcut) | **no** — one module, but many voices *within* it |

**⇒ The norns analogy Brett drew is the right one.** Norns gets
engine+softcut because they are different subsystems; on the Aleph the
equivalent is not "load two modules" but **"write one module containing
both."** Module *composition*, not module *concurrency*.

Three routes (see ROADMAP §5.2):
- **A. One module, many voices** — recommended. `lines` already does this
  (`NLINES 2`). `dsp/` already has `fm_voice.h` (`FM_OPS_MAX 8`),
  `grain.c`, `pitch_shift.c`, `osc_polyblep.c`, `env_*.c`, `delay*.c`.
- **B. Module swap + tape** — `bfin_load_buf()` can swap modules mid-session;
  `modules/tape/` is the unfinished analogue tape emulator with varispeed.
  This IS the OP-1 layering model. Swaps are disruptive (reboot).
- **C. True concurrency** — `bfin_lib_block/` is an **abandoned 2016
  block-processing framework** (`module_process_block(buffer_t*, buffer_t*)`,
  `MODULE_BLOCKSIZE`), not in the current build. The only true path; not
  recommended for 1.0.

**Blackfin facts:** BF533 (`bfin_lib/src/gpio.h` → `cdefBF533.h`), **108 MHz**
system clock (`bfin_lib/src/init.c`), 64 MB SDRAM, 48 kHz audio.
The OP-1's BF533 runs at **400 MHz** and **96 kHz** — so the Aleph cannot be
an OP-1. It can be what the OP-1 is not: a CV-driven, patchable,
modular-generative instrument.

**And the Aleph can measure itself:** `apps/bees/src/ops/op_cpu.c` reads
`bfin_get_audio_cpu()` / `bfin_get_control_cpu()` and outputs `AUDIO`/
`CONTROL` load. **That makes CPU headroom a measurement, not an argument** —
and it is the basis of pattern W8.

### 2. The crow I2C protocol already exists on both sides

Teletype's `src/ops/i2c.c` implements the crow TXI/TXO/TXB protocol
(`IIA`, `IIS`, `IISB1-3`, `IIQ`, `IIQB1-3`). The Aleph's
`libavr32/src/i2c.c` implements `i2c_leader_tx`/`i2c_leader_rx` and follower
buffers.

**Consequence:** "teletype expander on Aleph" is a wiring + porting problem,
not a protocol effort. The Teensy side is genuinely new work.

### 3. The I2C path is independently valuable

`libavr32/src/i2c.c` is already in the Aleph's build
(`apps/aleph_avr32_src.mk:26`) with `TWI` mapped to `AVR32_TWI` pins in
`conf_board.h`. It has simply **never been wired into the application**.

**Consequence:** the I2C track (Phase 2) delivers expanded CV I/O *before* any
teletype work, and can be validated against any I2C device — no Teensy
required.

### 4. The CV read layers are near-identical

| | Teletype | Aleph |
|---|---|---|
| read | `adc_convert(&adc)` in `module/main.c` | `adc_convert(&adcVal)` in `avr32/src/adc_poll.c` |
| out | `dac_set_value()` | `dac_set_value()` / `dac_set_value_noslew()` |

**Consequence:** the bridge is thin.

### 5. Arc over CDC is upstream's work, not ours

Upstream libavr32 `main` has `monome_arc_refresh()`, `monome_arc_led_set()`,
`ring_map_mext()`, and the `cols == 0` detection (`db219e1`). ngwese's
unmerged `8141cdd` adds `monome_mext_identify()`, which identifies grid **or
arc** over CDC.

**Consequence:** our arc work is *finishing and validating*, not building.
The Aleph's `op_monome_arc.c` already exists; upstream #97 (open since 2014)
is the tracker.

---

## Architectural decision: teletype inside BEES

BEES and teletype **both own the entire AVR32 device** — screen, encoders,
keys, event loop, scene state. They are two complete programs, not
co-locatable libraries.

| | A. Embedded interpreter | B. Cooperative host | C. Two binaries |
|---|---|---|---|
| Shape | Port teletype `src/` (script engine + ops) into BEES as an operator; teletype's `module/` layer (screen/keys/files) is *not* ported wholesale | Both apps run; mode switch hands screen+keys to teletype; teletype modulates BEES via an API | Separate hex files |
| Meets "runs underneath"? | ✅ yes | ✅ yes | ❌ no |
| Meets "long-press to teletype screen"? | ✅ (teletype renders as a *view*) | ✅ but BEES pauses | n/a |
| Cost | Medium | Medium–high | Low |
| Risk | **Low** — no shared-state corruption | **High** — two event loops, two owners of the screen, one SPI link | — |
| Testable without hardware | ✅ script engine is pure logic | ❌ | — |

### Recommendation: Architecture A

The key insight is that in architecture B, switching to teletype **pauses
BEES** — but Brett wants BEES *running underneath*. In architecture A,
teletype is an operator whose *rendering* can take the screen on long-press
while its script keeps running and keeps modulating BEES. **BEES never
stops.** That matches the stated requirement more literally than B does.

### Teletype track, decomposed so every step stands alone

| Step | Deliverable | Value if the rest is abandoned |
|---|---|---|
| 3a | I2C/crow on Aleph + **Teensy expander** + BEES operator for expanded CV I/O **and 8 digital trigger inputs** | **High** — expands CV in/out, enables TXI/TXO/TXB, and supplies the trigger gap. The Teensy-as-crow-slave route makes this the natural home for the 8 triggers. |
| 3b | Teletype script engine embedded as a BEES operator (modulating BEES params) | **High** — the core vision, no I2C hardware needed |
| 3b′ | **Trigger + PARAM bridge** (T2b/T2c) — the two real hardware gaps | **High** — makes 3b actually usable |
| 3c | Long-press mode switch → teletype view | Medium — the "screen" half |
| 3d | Teletype I2C ops wired to the Aleph | Medium — connects 3a and 3b |
| 3e | Scene/preset coexistence | Required for 1.0 |

**Adoption framing:** the engine port is *entirely Aleph-side*. Only
libavr32-level work goes upstream. That keeps upstream contributions small
and reviewable — which is the whole strategy.

---

## The Syntaxis / Lexicographer case study

### The property that makes Aleph work a good fit

**Every meaningful claim requires physical hardware** — a grid, a CV source,
an arc, a Teensy expander. That is exactly the profile where a repeatable
workflow pays for itself.

### Candidate patterns, in the order they get used

| # | Workflow | Already manual? | Notes |
|---|---|---|---|
| **W3** | **Per-object build verification** — pristine HEAD vs working tree → per-`.o` hash diff → "only intended files changed" | ✅ done repeatedly this session | **Pure process, no hardware.** Best first extraction. |
| **W5** | **Upstream issue → local proof** — reproduce → fix → verify → close with evidence | Partly | The Phase 1 core loop. Runs weekly. |
| **W1** | **Flash-and-verify loop** — build → copy to SD → flash → run → assert → record | ✅ ad hoc | Needs the artefact registry formalised. |
| **W8** | **Blackfin CPU headroom measurement** — load module → drive hard → read the `CPU` op's `AUDIO` output → record in README | New | **Unlocks the modules track.** Makes "will it fit?" a number, not an argument. |
| **W4** | **Artifact preservation** — hardware-verified binary → `artifacts/<name>/` + README + sha256 + rollback | ✅ practice | Codify. |
| **W2** | **Hardware-test matrix** — scene × capability × build → expected/actual | Partly (`CDC-REGRESSION-CHECKLIST.md`) | Hand-rolled version exists. |
| **W6** | **Bee scene authoring** — build, convert, load, screenshot, iterate | Ad hoc | |
| **W7** | **Teletype-on-Aleph bring-up** — port step → build → flash → assert | Not yet | Most complex, most reusable. |

### Where Syntaxis genuinely fits

Phase 3 alone has eight interdependent work items across three architectures
with a hardware dependency in the middle. Breaking that into 3a–3e — each
independently valuable, each with a gate — **is** a Syntaxis-shaped
decomposition. **3a–3e is the prototype for how the rest of the roadmap gets
scoped.**

### How to do this without derailing the firmware work

1. **Aleph work first.** Extract a pattern only after doing it manually
   twice and proving it useful. Patterns invented in the abstract don't
   survive contact with hardware.
2. **Extract, don't author.** Codify what already works — artefact registry,
   regression checklist, per-object diff, issue discipline.
3. **One at a time, in use order.** W3 → W5 → W1 → W8 → W7.
4. **The Lexicographer holds the patterns; the Aleph project consumes them.**
   The case study is only real if extraction is a byproduct of the work.

---

## Architectural decision: multi-capability patches (modules)

**One module at a time is architectural, not a limit.** `files_load_dsp_name()`
reboots the Blackfin with a single `.ldr`; the module API is a singleton.

**But BEES carries CV, not audio** — it is a modulation environment, not a
mixer. So the norns analogy is the right one, and the answer to "FM plus a
lines delay in one patch" is:

> **Not two modules — one module that contains both.**

Routes A (one module, many voices) / B (module swap + tape layering) /
C (revive the abandoned `bfin_lib_block` block framework). **A is
recommended; C is not for 1.0.**

The enabling insight: **the Aleph can measure its own DSP headroom** via
the existing `CPU` op. Every module decision becomes a measurement.

**OP-1 framing correction:** the OP-1's BF533 runs at 400 MHz / 96 kHz; the
Aleph's runs at 108 MHz / 48 kHz. The Aleph cannot be an OP-1. It can be
what the OP-1 is not — a patchable, CV-driven, modular-generative
instrument. That is the monome aesthetic, and BEES is already good at it.

---

## Immediate next actions

| # | Action | Why now |
|---|---|---|
| 1 | Hardware-test the 10 untested scenes, `stepcvout` first | It's the one scene the grid-width fix changes. Closes the last Phase 0 gap. |
| 2 | ~~Write the 0.8.x CHANGELOG~~ | **DONE 2026-11-03.** Entries for 0.8.0/0.8.1/0.8.2/0.8.3 added to `CHANGELOG`. Upstream's also stops at 0.7.1, so this fills a gap for everyone. |
| 3 | Tag v0.8.4 | Nearly free; gives the community a stable reference before features land. |
| 4 | ~~Fix README's broken references~~ | **DONE 2026-11-03.** Was **2** broken links (not 6) plus 5 missing scripts — all describing a build system never committed. Now points at `BUILD.md`. |
| 5 | Enable issues on `btrailor/aleph` | Makes the work visibly tracked. |
| 6 | Reply to ngwese / mark PR #83 ready | The relationship is warm right now. |
| 7 | Document the cascade operator upstream | Entirely undocumented; low risk; high visibility. |
| 8 | Close upstream #294 (CV glitches) with hardware evidence | Quick win; first issue closed. |
| 9 | **Verify crow's digital-I/O capability over ii** | Decides the trigger-source question (5b) — the cheapest way to retire the biggest unknown in the teletype track. |
| 10 | **Measure `lines` CPU headroom via the `CPU` op** | First data point for the modules track; establishes the budget every future module is measured against. |

---

## Evidence log

Append dated entries here as claims are verified.

**2026-11-03** — Baseline audit:
- Aleph CV: 4 in (`avr32/src/adc_poll.c`), 4 out (`libavr32/src/dac.c`)
- Aleph I2C: `libavr32/src/i2c.c` present and in the build; `TWI` on
  `AVR32_TWI`; `conf_board.h` `TWI_SPEED 132000`
- Teletype: `CV_COUNT 4` (`src/state.h`); crow ops in `src/ops/i2c.c`;
  CV read via `adc_convert(&adc)` (`module/main.c`)
- Upstream issues open: 45. #67 (usb hub), #89 (i2c handler), #97 (arc
  operator), #315/#304/#302/#300 (lines/CV), #273 (serial protocol)
- libavr32: `main` = `5eca040`; ngwese's `fix/general-device-hardening` =
  `8141cdd` + `fd0dc50` (CDC ACM open + identify mext; refresh on TX complete)
- `modules/varilines/` has source, no built `.ldr`
- **Only `modules/lines/lines.ldr` is built** — every other module is
  source-only. Module release tooling is essentially unexercised.
- Upstream issue counts: **45 open, 194 closed**

**2026-11-03 (21:15) — Brett's correction + module investigation:**
- Teletype `TRIGGER_INPUTS 8`, read as GPIO `A00`–`A07`
  (`gpio_get_pin_value(A00 + data)`, `module/main.c` `handler_Trigger`)
- Teletype PARAM = dedicated ADC `adc[1]` → `ss_set_param()`; CV = `adc[0]`
  → `ss_set_in()`
- Aleph has **no digital trigger inputs**; `NUM_SW 8` are panel keys +
  mode/power/footswitches (`avr32/src/switches.c`)
- Aleph has **no absolute knob**; `NUM_ENC 4` quadrature encoders; the 4 ADC
  channels are all CV-in (`ops/op_adc.c`)
- `libavr32/src/events.h` defines `kEventTrigger` ("Trigger EVENT (8 digital
  inputs)"), `kEventII`, `kEventIItx`, `kEventIIrx` — but the Aleph's
  `conf_board.h` defines no trigger pins and no II pins, and
  `libavr32/src/i2c.c` never posts an II event
- **One module at a time**: `files.c:181 files_load_dsp_name()` →
  `bfin_load_buf()` reboots the Blackfin; `bfin_lib/src/main.c` calls
  `module_init()` once; `bfin_lib/src/module.h` is a singleton with
  `IN_PORTS 4` / `OUT_PORTS 4`
- **BEES carries CV, not audio** — `ops/op_cpu.c` is the only op reading
  bfin besides `ops/op_param.c`
- `bfin_lib_block/` = abandoned 2016 block-processing framework
  (`module_process_block(buffer_t*, buffer_t*)`, `MODULE_BLOCKSIZE`),
  **not in the current build**
- Blackfin = **BF533**, **108 MHz** (`bfin_lib/src/init.c`), 64 MB SDRAM,
  48 kHz. OP-1's BF533 = 400 MHz / 96 kHz.
- `dsp/` building blocks: `fm_voice.h` (`FM_OPS_MAX 8`, `FM_MOD_POINTS_MAX 8`),
  `grain.c`, `pitch_shift.c`, `osc_polyblep.c`, `env_*.c`, `delay*.c`,
  `filter_*.c`, `table.c`
- `lines` = `NLINES 2` (two voices in one module — the Route A precedent)
- `fmsynth` = one `fm_voice` with `FM_VOICE_NOPS 4`
- `modules/tape/` = unfinished analogue tape emulator (varispeed) — the
  Route B / OP-1 layering mechanism, already prototyped
- **`ops/op_cpu.c` reads `bfin_get_audio_cpu()` / `bfin_get_control_cpu()`**
  → Blackfin CPU headroom is measurable from inside a patch (pattern W8)
- Upstream module-relevant issues: #131 (dsp page module indicator),
  #239 (restructure bfin SPI), #223 (bfin profiling), #244 (DSP→AVR32
  callback — **an unused pin already exists** for this), #245 (bfin
  simulator), #62/#63 (load/stream audio buffers), #204 (time params
  confusing), #87 (inputs vs params), #8 (interpolated buffer access),
  #116 (scaler interpolation)
- `op_monome_arc.c` exists in `apps/bees/src/ops/`

---

## USB topology — the precise answer (2026-11-03, 22:18)

Brett asked: is there an open issue about USB hubs for multi-device use, or
does the one USB port have a hard 1-device limit regardless of hub support?

**Both questions answered:**

**1. Yes, there is an issue — #67 "usb hub support"**, open since 2013-10-27
with **19 comments of genuine research** (monome's own `catfact`, then
`tehn`). And a companion: **#68 "monome device management"**, whose body
says *"need hub support first anyways"* — **explicitly blocked by #67**.

**2. The limit is NOT "1 device." It is "1 device per CLASS."** The Aleph has
4 UHI drivers, each with a singleton slot:
- `uhi_cdc.c:63` — `if (uhi_cdc_dev.dev != NULL) return UHC_ENUM_SOFTWARE_LIMIT;`
- `uhi_ftdi.c:87` — same
- `uhi_hid.c:87` — same
- `uhi_midi.c:114` — same

⇒ **A CDC grid + a MIDI controller + an HID keyboard CAN coexist today.**
Two grids cannot. "Aleph as Eurorack hub master" is partly achievable
*now* with different device classes.

**3. The ASF hub support EXISTS — it's just not enabled.** This corrects the
"spike first" recommendation from the earlier draft:
- `libavr32/asf/common/services/usb/uhc/uhc.h:80` documents
  `USB_HOST_HUB_SUPPORT` — "Authorize the USB HUB support."
- Implemented throughout: `uhc.h:155`, `uhc.c:293/639`, `usbb_host.c:687,701,
  798,829,1313,1369,1463` (hub-mode enum, 64-byte control pipe).
- **The Aleph does not define it.** `conf/aleph/conf_usb_host.h` has no
  such line, and `libavr32/src/usb/ftdi/uhi_ftdi.c:21` has a deliberate guard:
  ```c
  #ifdef USB_HOST_HUB_SUPPORT
  # error USB HUB support is not implemented
  #endif
  ```
- `catfact` (2013): *"there is a kind of hub support implemented in the ASF
  but it is not enabled and probably doesn't work. it's also overly
  generalized for our purpose. all we really need to do is implement the hub
  class host controller, find up to 2 or maybe 3 devices, and enumerate them.
  we don't have to worry about hubs-on-hubs, high-speed hubs."*
- `ngwese` (2015) diffed asf-3.7.3 vs 3.24.3: *"almost no change."*
  `tehn`: *"i don't think the ASF has improved on the hub front."*

**⇒ The spike question is already answered. The real spike is "how much of
the ASF hub code works when enabled?" — which is far cheaper to test.**

**4. Remaining blockers beyond enabling the flag:**
- Per-driver singletons must become **per-device arrays** (4 drivers)
- `libavr32/src/monome.c` `mdesc` is a **single global descriptor**
  (one `.device`, `.cols`, `.rows`, `.encs`, one `monomeLedBuffer`)
  → needs an array
- **#68** — the monome.h multi-device abstraction, blocked by #67
- **Power**: `USB_HOST_POWER_MAX 500` mA. The ASF overcurrent check
  (`uhc.c:631`) sums `bus_power + uhc_power_running`, but
  `uhc_power_running` is `#define`d to **0** without hub support → today
  the check is per-device only. `catfact` estimated ~1.5A total for
  aleph+peripherals and recommended a **powered** hub for m128 + arc4.
  `USB_OVERCURRENT_DETECT_PIN` (`AVR32_PIN_PX33`) is defined but unused.

**5. Recommendation change:** keep the hub work in Phase 2 but **move it
ahead of the I2C work** — the scoping question is now cheap, and multi-grid
also serves the modules workflow (control grid + display grid). Plan
**#67 + #68 as one unit**. Decision 7 rewritten; decision 7b added
(defer the array-ification — different-class multi-device already works).

**Scoping note:** catfact's version (hub class controller, 2–3 devices, no
hub-on-hub, no high-speed, no generalisation) is a *bounded* job — much
smaller than "make the ASF hub support work."

---

## USB track REPRIORITIZED (2026-11-03, 22:23)

Brett: *"I'm more interested in grid, arc, and his keyboard all working
concurrently than 2 grids."*

### 🔑 The finding that outranks the hub question

**The blocking constraint is NOT USB hub support — it is that the monome
protocol layer is a single global instance.**

`libavr32/src/monome.c` holds ONE device's state in globals:
- `static monomeDesc mdesc` — one descriptor
- `extern u8 *monomeLedBuffer` — one LED buffer
- `extern grid_map_t monome_grid_map` / `ring_map_t monome_ring_map` / `refresh_t monome_refresh`
- `extern void (*serial_read)(void)` etc. — one set of function pointers,
  re-pointed per transport (`ftdi_*` at :220-227, `cdc_*` at :966-972)

**And `mdesc` is exactly where grid-vs-arc is decided:**
- FTDI path `monome.c:633`: `*prx == 5` → `mdesc.device = eDeviceArc`
- CDC path `monome.c:996`: `if (mdesc.cols == 0) mdesc.device = eDeviceArc`

⇒ **The current design can describe one grid OR one arc — never both.**

### Device classes (the key table)
| Device | USB class | Driver |
|---|---|---|
| classic grid m64/m128/m256 | **FTDI** | `uhi_ftdi` |
| **arc** | **FTDI** | `uhi_ftdi` |
| 2021+ grid (USB-C) | **CDC** | `uhi_cdc` |
| keyboard / MIDI | HID | `uhi_hid` |

⇒ "grid + arc + keyboard" = **two FTDI monome devices + one HID**. Both
monome devices land in the **same `uhi_ftdi` slot** — so this is exactly the
case the per-driver singleton cannot express.

### 🔑 The dependency order is the opposite of the earlier draft
**hub (#67) → monome multi-device (#68) → grid+arc+keyboard.**
The earlier draft deferred #67 as "mostly for two grids." Wrong.
- Two grids over CDC need only a second **CDC** slot (#67).
- Grid + arc need #68's **monome-layer refactor**, because they are both
  monome devices sharing one global `mdesc`.

**#68 is now the dominant half of the work** — a global-state module becomes
a per-device one. Upstream #257 already did the operator-side groundwork:
*"create glue operators (or refactor GRID, ARC) to talk to the monome
driver. this way, for example, two apps can share one device."* The
**operator** abstraction anticipates multiple devices; the **driver** layer
has not caught up.

### BEES layer findings
- `net_monome_connect()` hard-assumes one device:
  `if(monomeConnect != 1) {...} else { print_dbg("already connected? oops"); }`
  (`apps/bees/src/net_monome.c:129`)
- `op_monome_arc.c` exists and reads **global** arc state → must address a
  specific device
- **Recommended: give each op an explicit device target** (device index on
  the op instance). Then grid op and arc op can point at different devices,
  and two grid ops at two grids. A modest extension of #257's design, not a
  rewrite.

### Arc track consequence
- A5: arc+grid concurrently is blocked by #68, not by USB
- A6: **the FTDI arc path can be validated first** — `setup_mext()`'s
  `*prx == 5` branch is what detects an arc over FTDI, and it does **not**
  need ngwese's CDC work. A1 can proceed without waiting on A2.

### Plan changes
- Baseline table: added a **"Monome device limit"** row (1 monome device
  total, regardless of class)
- §4 restructured: 4.3 (the priority case) / 4.4 (global-state constraint)
  / 4.5 (what grid+arc+keyboard needs, layer by layer) / 4.6 (plan
  changes) / 4.7 (honest assessment)
- Decision 7b rewritten: target = grid+arc+keyboard
- Arc track: A5, A6 added
- Issue table: #68 marked as the dominant half
