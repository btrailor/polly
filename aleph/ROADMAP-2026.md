# Aleph BEES — Development Roadmap 2026 → 1.0

**Created:** 2026-11-03
**Supersedes:** `ROADMAP.md` (2026-08-04)
**Status of this document:** a *plan*, not a commitment. Every phase has
explicit gates and every dependency is verified against the current tree.

---

## 0. The strategic premise

Brett's stated goal: build a custom **BEES 0.9 / 1.0** firmware, and make it
adoptable by the community by working through **upstream issues** along the
way rather than presenting a fork and asking people to switch.

That premise is sound and it is now *earned* rather than hoped for. The
2026-11 work established:

- The Aleph repo tracks **upstream `monome/libavr32` main** — no fork.
- The firmware builds reproducibly from a fresh clone, byte-identically.
- CDC grid support works on hardware against upstream's code.
- An upstream PR (#83) is open with a concrete reproduction.
- Greg Wuller (monome member, active on Aleph CDC) has confirmed overlapping
  work and is in discussion.

**The argument for adoption is now: "this fork does the things you asked for
upstream, one issue at a time, and the diffs are reviewable."**

---

## 1. Verified baseline (2026-11-03)

Everything in this section was checked against the working tree, the git
histories, or hardware.

| | |
|---|---|
| Repo | `~/aleph`, branch `develop`, HEAD `666b34cb`, pushed, clean |
| libavr32 | upstream `monome/libavr32` `5eca040` (`main`) |
| Firmware | BEES 0.8.3 |
| Hardware verified | CDC grid (enumeration, LEDs, keys), `stepwaves`, `life`, `mpdrumssss` cascades, no audio dropouts |
| Build | `aleph-builder:latest`; clean clone → identical hex `008854dc...acd` |
| Upstream issues open | **45** (not 15 — the old roadmap undercounted) |

### Hardware capability (verified)

| Capability | Aleph | Notes |
|---|---|---|
| CV inputs | **4** | `avr32/src/adc_poll.c` — 4 ADC channels |
| CV outputs | **4** | `libavr32/src/dac.c` — daisy-chained DACs |
| **I2C / TWI** | **present, unused** | `libavr32/src/i2c.c` implements `i2c_leader_tx`/`i2c_leader_rx`; `conf_board.h` maps TWI to `AVR32_TWI` pins. **Never wired into the Aleph application.** |
| USB host | FTDI + CDC + HID + MIDI | `UHI_HID, UHI_FTDI, UHI_MIDI, UHI_MCDC` |
| USB hub | **no** — but the ASF code exists, unenabled | upstream #67 + #68. `USB_HOST_HUB_SUPPORT` is implemented in the ASF but **not defined** in the Aleph's config; `uhi_ftdi.c` has an explicit `#error` guard against it |
| USB device limit | **1 per device class**, not 1 total | each of the 4 UHI drivers has a singleton slot → CDC grid **+** MIDI **+** HID can coexist; two grids cannot |
| **Monome device limit** | **1 monome device total, regardless of class** | `libavr32/src/monome.c` keeps **global** state: one `mdesc` descriptor (which is how grid-vs-arc is distinguished), one `monomeLedBuffer`, and one set of `serial_*` function pointers. A grid and an arc are both monome devices and **cannot coexist**. Upstream #68 |
| USB power budget | **500 mA** (`USB_HOST_POWER_MAX`) | the ASF overcurrent check is per-device only today (`uhc_power_running` is 0 without hub support). A powered hub is effectively mandatory for m128 + arc4 |
| Grid | classic FTDI + CDC | arc operator exists but has issues |

### Teletype capability (verified against `monome/teletype`)

| | |
|---|---|
| CV count | **`#define CV_COUNT 4`** in `src/state.h` — teletype is **4-in / 4-out** |
| **Trigger inputs** | **`#define TRIGGER_INPUTS 8`** in `src/state.h` — read as **digital GPIO on `A00`–`A07`** (`gpio_get_pin_value(A00 + data)` in `module/main.c`). **The Aleph has none.** |
| **Parameter input** | **Dedicated ADC channel `adc[1]`**, read separately from CV and fed to `ss_set_param()`. The Aleph has **no equivalent** — its 4 ADC channels are all CV-in, and its encoders are 4 rotary encoders (quadrature), not a continuous knob. |
| CV hardware layer | `adc_convert(&adc)` in `module/main.c` — **structurally near-identical to the Aleph's `adc_poll.c`** |
| I2C / expander support | **already built in**: `src/ops/i2c.c` exposes `IIA`/`IIS`/`IISB1`/`IISB2`/`IISB3`/`IIQ`/`IIQB1`/`IIQB2`/`IIQB3` — this is the **crow** protocol (TXI/TXO/TXB) |
| Screen | 128×64 mono LCD |
| Last push | 2026-06-24 |

**Three findings that materially change the plan:**

1. **The real hardware gap is triggers + parameter input, not CV.** Brett's
   correction is right: CV counts are 4/4 on both devices — teletype's
   `CV_COUNT 4` is 4 *stereo-paired* logical CVs, and the Aleph's 4 ADC +
   4 DAC map onto that with only a scoping difference (teletype pairs its
   inputs; the Aleph doesn't). The genuine gaps are:
   - **8 trigger inputs.** Teletype has 8 digital GPIO inputs (`A00`–`A07`)
     that run scripts. The Aleph has **no digital trigger inputs at all** —
     its 8 switch events (`NUM_SW 8`) are the four front-panel function
     keys plus mode/power/foot switches, all physically on the panel.
   - **A parameter input.** Teletype has a dedicated knob ADC channel
     (`adc[1]`) that drives `ss_set_param()`. The Aleph's 4 ADC channels are
     *all* CV-in (`op_adc.c`: "ADC system operator, 4 channels"); the Aleph's
     control surface is 4 quadrature encoders, which are relative, not an
     absolute knob.

   **Consequence:** embedding teletype is not a uniform port. The *script
   engine* ports cleanly (pure logic). The *hardware layer* has two real
   gaps that need design answers, and both have a natural home in the
   expander work — see the trigger-source options below.

2. **The crow/I2C expansion path already exists in teletype's source.**
   `src/ops/i2c.c` implements the TXI/TXO/TXB protocol. The Aleph's `i2c.c`
   already implements leader-mode reads and writes. So "teletype expander on
   Aleph" is a **wiring problem plus a porting problem**, not a
   from-scratch protocol effort — and the protocol itself is already
   spoken by both sides.

3. **libavr32 already defines the event types for both gaps.** In
   `libavr32/src/events.h` there is `kEventTrigger` (*"Trigger EVENT (8
   digital inputs)"*), plus `kEventII`/`kEventIItx`/`kEventIIrx`. These are
   the teletype-shaped events, and they are already in the shared library —
   but the Aleph's `conf_board.h` defines **no trigger pin assignments and
   no II pins**, and `libavr32/src/i2c.c` never posts an II event. So the
   plumbing is *specified but unimplemented* for the Aleph. That makes this
   an "implement a known design" job rather than an "invent one" job.

### Where the 8 triggers could come from

This is the central hardware question for the teletype track. Ranked by
fidelity and effort:

| Source | Fidelity | Effort | Notes |
|---|---|---|---|
| **Crow / TXI expander over I2C** | **High** — the crow protocol carries digital I/O | Medium | Crow's jacks are analog; TXI/TXO are CV. Digital lines would need the ii bus. **Verify the crow's digital-I/O capability over ii before committing.** |
| **Teensy 3 expander (Brett's boards) over I2C** | High — Teensy has abundant GPIO | Medium | A Teensy acting as a **crow-protocol slave** could expose 8 digital inputs to the Aleph. This is new firmware, but it is exactly the "Teensy as expander" idea, and it reuses the protocol both sides already speak. |
| **Free GPIO on the Aleph** | Medium | Medium | `conf_board.h` has unassigned pins (e.g. `PA04` USB detect, `PA07` OLED DC, `PB01` SD write-protect). **Count is small and several are spoken for** — this would not yield 8 clean inputs without a hardware respin. |
| **USB MIDI/CC as triggers** | Low | Low | Mapped, not physical. Cheap fallback. |

**Recommendation:** the **Teensy-as-crow-slave** route is the strongest —
it delivers 8 real digital inputs, reuses the protocol both sides already
speak, and turns Brett's old Teensy 3 boards into the hardware that makes
the teletype track coherent. It also converges with the I2C track, so
the two are not competing work.

### The parameter-input gap

Teletype's `PARAM` is an absolute knob value that scripts read via `P` and
that `ss_set_param()` writes. The Aleph has 4 quadrature encoders, which
are relative and already spoken for by BEES's operator editing.

**Options:**
- **Map the Aleph's encoder 0 to teletype's PARAM** — cheapest, and a
  reasonable approximation (a relative encoder driving an absolute param
  with a reset-to-default modifier).
- **Read the Aleph's ADC channel 3 as PARAM** — but that channel is CV-in 3,
  so this would take a CV input away from the patch. **Not recommended**
  unless the Aleph's I/O can be reconfigured.
- **Add a real knob** — hardware change; out of scope for the software
  roadmap but worth noting if the case is ever opened.

**Recommendation:** encoder 0 ↦ PARAM, with an explicit "param reset"
modifier. It is the same relationship the Aleph already has between
encoders and operator params, so it adds no new hardware concept.

---

## 2. The Teletype-in-BEES architecture

Brett's vision, restated precisely:

> When selected as an operator within BEES, teletype runs underneath what
> else is going on in BEES, allowing teletype to influence and modulate
> parameters within BEES. The teletype screen is reached by a long press on
> the mode switch.

### Why this is hard, precisely

BEES and teletype are **both AVR32 applications that own the entire device**:
screen, encoders, keys, event loop, scene state. They are not libraries that
can coexist — they are two complete programs.

So "teletype underneath BEES" has to be resolved as one of:

| Architecture | Description | Cost | Risk |
|---|---|---|---|
| **A. Embedded interpreter** | Port teletype's *script engine* into BEES as an operator. Teletype's `src/` (script, state, ops, table) is portable C; the `module/` layer (screen, keys, encoders, files) is not. | Medium — port `src/` + `src/ops/`, write a BEES-facing adapter for CV/params. | **Low.** No shared-state corruption. The script engine runs as a normal operator. |
| **B. Cooperative host** | BEES and teletype both run; a mode switch hands the screen/keys to teletype. Teletype's script engine keeps running and modulates BEES params via an API. | Medium–high — needs a shared ABI, careful memory budgeting (AVR32 has 64 KB L1). | **High.** Two event loops, two owners of the screen, one SPI link to the Blackfin. |
| **C. Two binaries** | Separate `bees.hex` and `teletype.hex`, switch at boot. | Low effort. | Doesn't meet the requirement — no live modulation. |

**Recommendation: Architecture A (embedded interpreter), with a deliberate
option for B later.**

Why A is right:
- The "modulate BEES parameters" requirement is naturally an *operator with
  inputs and outputs*. A teletype script inside BEES can expose CV in/out and
  BEES params as operator I/O — which is exactly the monome idiom.
- It avoids two owners of the screen and two event loops, which is where B
  goes wrong.
- The long-press mode switch becomes a **view** of the same running
  interpreter, not a different program: teletype's screen is a rendering of
  the script state, and BEES keeps running underneath. That matches Brett's
  description more literally than B does.
- It is testable without hardware (script engine is pure logic).

**The screen-view insight is the key architectural move.** In architecture B,
switching to teletype means teletype takes over the screen, so BEES is
paused — but Brett wants BEES *running*. In architecture A, teletype is an
operator whose *rendering* can take over the screen on long-press while its
script keeps running and keeps modulating BEES. BEES never stops.

### Concrete work items for the Teletype track

| # | Item | Notes |
|---|---|---|
| T1 | Port teletype `src/` (script engine, state, ops, table, scene serialization) into `apps/bees/src/teletype/` | Pure C, mostly portable. `src/ops/` is ~60 files — the bulk of the work. |
| T2 | CV mapping layer | Teletype CV is stereo-paired (`CV_COUNT 4` = 8 logical). Aleph has 4 unpaired ADC + 4 DAC. Write `teletype_cv_bridge.c`: BEES CV in → teletype input pair; teletype output pair → BEES CV out. **Scoping only — no channel-count change.** |
| T2b | **Trigger input layer (8)** | Teletype's `TRIGGER_INPUTS 8` read from GPIO `A00`–`A07`; the Aleph has no digital inputs. Needs a trigger source (see options above — Teensy-as-crow-slave recommended). libavr32 already defines `kEventTrigger`. |
| T2c | **Parameter input layer** | Teletype's PARAM comes from ADC channel `adc[1]`; the Aleph has 4 quadrature encoders and no absolute knob. Recommended: encoder 0 ↦ PARAM with a reset modifier. |
| T3 | Teletype as a BEES operator | New op (`eOpTeletype`) with inputs (CV in, params, triggers) and outputs (CV out, params, triggers). Script state per-op-instance or global — decide. |
| T4 | Long-press mode switch → teletype view | The mode switch currently toggles play/edit. Add a long-press detection on the same switch; render teletype's screen; BEES continues running. Teletype's `module/` rendering code needs porting to the Aleph's screen driver. |
| T5 | Script → BEES parameter bridge | The core of "teletype modulates BEES params": expose a named-parameter API so scripts can read/write BEES operator params. |
| T6 | Teletype I2C ops → Aleph | Port `src/ops/i2c.c` (crow TXI/TXO/TXB) and wire to the Aleph's existing `libavr32/src/i2c.c`. Verify TXB (bidirectional) is supported by the Aleph's TWI hardware. |
| T7 | Teletype scene/preset coexistence | Teletype has its own scene format. Decide: separate file namespace on the SD card, or a BEES-side container. |

### The teensy expander idea

Brett's plan to use old teensy 3 boards as TXI/TXO/TXB expanders in a
eurorack case is **already the protocol teletype speaks** — so it needs no
new protocol work, only:

- Confirm the Aleph's TWI implementation supports the crow protocol's
  addressing and its 400 kHz-ish timing (the Aleph's `TWI_SPEED` is
  132,000 — crow expects 100 kHz typical, so this should be fine, but
  **verify against the actual crow spec**).
- Write the teensy-side firmware (crow slave). This is genuinely new work
  and is a good candidate for a separate repo.
- Design the case.

**Sequencing note:** T6 and the teensy work are *independent* of T1–T5. The
I2C expander path could be developed and validated **before** teletype is
embedded, because `libavr32/src/i2c.c` already works at the driver level.
That is a much smaller first step with a visible physical result.

---

## 3. The arc track

Upstream issue **#97 "arc operator"** (open since 2014) and the CDC arc
support that landed in libavr32 (`db219e1`, 2025).

Current state on the Aleph:
- `op_monome_arc.c` **exists** in `apps/bees/src/ops/` — it is not a new
  operator to write.
- Upstream libavr32 `main` has `monome_arc_refresh()`, `monome_arc_led_set()`,
  `ring_map_mext()`, `eDeviceArc`, `mdesc.encs`.
- ngwese's unmerged branch (`8141cdd`) adds `monome_mext_identify()`, which
  identifies grid **or arc** over CDC with a live protocol query — and this
  is the piece that makes the arc path work over CDC rather than FTDI.

**So arc over CDC is upstream's work, not ours to write.** Our opportunity is
to *finish* it: the Aleph-side arc operator exists but upstream issue #97 is
still open and the operator has never been validated on hardware.

**Arc track work items:**

| # | Item |
|---|---|
| A1 | Verify the Aleph's `op_monome_arc` against a real arc (arc4/arc5) on hardware |
| A2 | Land/track upstream's `monome_mext_identify()` so arcs enumerate over CDC |
| A3 | Close upstream #97 with hardware evidence |
| A4 | The `cols == 0` detection path (upstream `db219e1`) needs the **grid size query** — which upstream has and we now inherit for free |
| **A5** | **Arc + grid concurrently is blocked by the monome layer's global state, not by USB.** The arc is an **FTDI** device; a 2021+ grid is **CDC**. Different USB classes, so the USB layer could host both — but `libavr32/src/monome.c` keeps **one** `mdesc` (which is precisely how grid-vs-arc is decided) and **one** LED buffer, so the two collide. This is upstream **#68**, and it is the same work the USB track needs. See §4.4. |
| **A6** | **The FTDI arc path is the one to validate first.** The arc connects over FTDI, so `setup_mext()`'s `*prx == 5` branch (`monome.c:633`) is what detects it — and that is the path that does **not** need ngwese's CDC work. A1 can proceed without waiting on A2. |

---

## 4. The USB hub track

Upstream issue **#67 "usb hub support"** — open since 2013-10-27, with
**19 comments of genuine research** (mostly from monome's own `catfact`,
then `tehn`). It is one of the oldest open issues.

**And the answer to Brett's question is precise: the USB port's limit is
not "1 device" — it is "1 device *of each type*."** Details below.

### 4.1 The current limit, exactly

The Aleph's USB host stack has **four UHI drivers**, each with its own
singleton device slot:

| Driver | Source | Singleton check |
|---|---|---|
| `uhi_cdc` (CDC / modern grids) | `libavr32/src/usb/cdc/uhi_cdc.c:63` | `if (uhi_cdc_dev.dev != NULL) return UHC_ENUM_SOFTWARE_LIMIT;` |
| `uhi_ftdi` (classic grids) | `libavr32/src/usb/ftdi/uhi_ftdi.c:87` | same pattern |
| `uhi_hid` (keyboards/controllers) | `libavr32/src/usb/hid/uhi_hid.c:87` | same pattern |
| `uhi_midi` | `libavr32/src/usb/midi/uhi_midi.c:114` | same pattern |

**The constraint is per-driver, not per-device.** So the Aleph *can*
enumerate a CDC grid **and** a MIDI controller **and** an HID device
simultaneously — one of each. It cannot enumerate **two CDC grids** or
**two FTDI grids**.

That is a meaningful distinction for this roadmap: the "Aleph as a Eurorack
hub master" workflow wants grid + CV interface + keyboard, which is
**already possible today** — as long as they are different device *classes*.

### 4.2 The real blockers, in order

**Blocker 1 — the ASF hub code exists but is not enabled.** This is the
single most useful fact in the track, and it corrects the "spike first"
recommendation in the earlier draft of this roadmap:

- `libavr32/asf/common/services/usb/uhc/uhc.h:80` documents
  `USB_HOST_HUB_SUPPORT` — *"Authorize the USB HUB support."*
- The ASF implements it throughout: `uhc.h:155` (hub device in the tree),
  `uhc.c:293` (unlink on disconnect), `uhc.c:639` (power accounting),
  `usbb_host.c:687, 701, 798, 829, 1313, 1369, 1463` (hub-mode enumeration,
  64-byte control pipe, etc.).
- **The Aleph does not define it.** `libavr32/conf/aleph/conf_usb_host.h`
  has no `USB_HOST_HUB_SUPPORT` line at all, and
  `libavr32/src/usb/ftdi/uhi_ftdi.c:21` contains a deliberate guard:

  ```c
  #ifdef USB_HOST_HUB_SUPPORT
  # error USB HUB support is not implemented
  #endif
  ```

  So the Aleph's own FTDI driver **explicitly refuses** hub mode. This is a
  known, marked gap — not an oversight.

**So the "does the ASF ship a hub driver?" spike is already answered: yes,
it does.** The question becomes how much of it is broken. `catfact`'s 2013
assessment was *"there is a kind of hub support implemented in the ASF but it
is not enabled and probably doesn't work. it's also overly generalized for
our purpose."* And `ngwese` diffed asf-3.7.3 against asf-3.24.3 in 2015 and
found *"almost no change."* `tehn` confirmed: *"i don't think the ASF has
improved on the hub front."*

**The scoped version (catfact's, and it is the right one):** implement the
hub class host controller, find up to 2–3 devices, enumerate them. Do not
worry about hub-on-hub, high-speed hubs, or generalisation. That is a
real but bounded job — *much* smaller than "make the ASF hub support work."

**Blocker 2 — the per-driver singletons must become per-device arrays.**
Even with hub enumeration working, `uhi_cdc_dev` is a single static
struct. Two CDC grids need it to become an array. This is mechanical but
touches the FTDI, CDC, HID and MIDI drivers, plus `libavr32/src/monome.c`:
`mdesc` is a single global descriptor with one `.device`, one `.cols`,
one `.rows`, one `.encs`, one `monomeLedBuffer`. Multi-device means an
array of descriptors.

**Blocker 3 — upstream #68 ("monome device management").** Its body is
exactly this: *"eventually will want to abstract/extend interface in
avr32/src/monome.h to support multiple devices. but need hub support first
anyways."* **#68 is blocked by #67.** They must be done together — which
makes them a natural single PR.

**Blocker 4 — power.** `USB_HOST_POWER_MAX` is **500 mA** in the Aleph's
`conf_usb_host.h`. The ASF's hub accounting (`uhc.c:631`) sums
`bus_power + uhc_power_running` and aborts enumeration with
`UHC_ENUM_OVERCURRENT` if it exceeds the max — but note that
`uhc_power_running` is `#define`d to **0** without hub support, so today
the check is per-device only. A classic m128 grid draws over 1A; `catfact`
estimated *"maxing out around 1.5A for the total draw on the aleph+peripherals"*
and recommended a **powered** hub. The Aleph also has `USB_OVERCURRENT_DETECT_PIN`
(`AVR32_PIN_PX33`) defined but unused in `usb.c` — the hook for this exists.

### 4.3 The priority case: grid + arc + keyboard concurrently

**Brett's actual priority (2026-11-03):** *"I'm more interested in grid,
arc, and his keyboard all working concurrently than 2 grids."*

This reframes the track, and — importantly — **the good news is that this
specific combination is the one that is architecturally achievable**, for a
subtle reason:

**The grid and the arc are different USB device classes.**

| Device | USB class | Transport |
|---|---|---|
| Classic grid (m64/m128/m256) | **FTDI** (vendor class) | `uhi_ftdi` |
| **Arc** | **FTDI** (vendor class) | `uhi_ftdi` |
| 2021+ grid (USB-C) | **CDC** (comm class) | `uhi_cdc` |
| Keyboard / MIDI controller | **HID** | `uhi_hid` |

So "grid + arc + keyboard" is really **two FTDI devices + one HID
device** — and that is *exactly* the case the per-driver singleton
structure cannot express, because **both monome devices land in the same
`uhi_ftdi` slot.**

**⇒ The blocking constraint is not USB hub support. It is that the
monome protocol layer is a single global instance.**

### 4.4 The real constraint: the monome layer is global, not per-device

This is the finding that outranks everything else in this track. The
`libavr32/src/monome.c` layer holds **one** device's state in **globals**:

```c
extern void (*serial_read)(void);          // one function pointer set
extern void (*serial_write)(u8*,u32);      // re-pointed per transport
extern volatile u8 (*serial_connected)(void);
extern u8* (*rx_buf)(void);

extern u8 *monomeLedBuffer;                // one LED buffer
extern grid_map_t   monome_grid_map;       // one grid mapper
extern ring_map_t   monome_ring_map;       // one arc mapper
extern refresh_t    monome_refresh;
```

plus one descriptor:

```c
static monomeDesc mdesc = { .protocol, .device, .cols, .rows, .encs, .tilt };
```

**`mdesc` is the killer.** The grid and the arc are distinguished *by
fields in that same struct*:

- FTDI path (`monome.c:633`): `*prx == 5` → `mdesc.device = eDeviceArc`
- CDC path (`monome.c:996`): `if (mdesc.cols == 0) mdesc.device = eDeviceArc`

So the current design can describe **one grid OR one arc — never both**.
Two FTDI monome devices would fight over the same `mdesc`, the same LED
buffer, and the same `serial_*` function pointers.

**This is upstream issue #68 exactly** — *"eventually will want to
abstract/extend interface in avr32/src/monome.h to support multiple
devices."* It is a **bigger** job than the hub work, and the hub work is
**upstream of it**: without a hub you cannot even *plug in* two FTDI
devices.

**⇒ The dependency order is: hub (#67) → monome multi-device (#68) → the
grid+arc+keyboard use case.**

This is the opposite of what the earlier draft of this roadmap assumed,
which deferred #67 as "mostly for two grids." It is not mostly for that —
it is the **enabling step** for the configuration Brett actually wants.

### 4.5 What grid + arc + keyboard needs, concretely

| Layer | Work | Size |
|---|---|---|
| **USB host** | Enable `USB_HOST_HUB_SUPPORT`; remove the `uhi_ftdi.c` `#error` guard; get enumeration of 2 FTDI + 1 HID | Medium — ASF code exists |
| **FTDI driver** | `uhi_ftdi_dev` singleton → **array**; per-device endpoint and buffer state | Mechanical |
| **HID driver** | `uhi_hid_dev` singleton → array (a keyboard is one device, but the slot should be an array for symmetry) | Mechanical |
| **monome layer** | **The big one.** `mdesc` → array of descriptors; `monomeLedBuffer` → per-device; `serial_*` function pointers → per-device (or pass a device context into every call); `monome_grid_map`/`monome_ring_map`/`monome_refresh` → per-device | **Large** |
| **BEES layer** | `net_monome_connect()` currently hard-assumes one device (`if(monomeConnect != 1) ... else "already connected? oops"`). `op_monome_t` becomes per-device. The **ARC op and GRID op must coexist on distinct devices** | Medium |
| **Ops** | `op_monome_arc` already exists but reads the *global* arc state. It must address a specific device. Same for the grid op. | Medium |

**The BEES layer is where it becomes interesting for the roadmap.** Upstream
#257 already did the groundwork here — its checklist includes *"create glue
operators (or refactor GRID, ARC) to talk to the monome driver. this way,
for example, two apps can share one device."* So the *operator* abstraction
already anticipates multiple devices; it is the **driver** layer that has
not caught up.

**Recommended approach: give each op an explicit device target.** An op
instance carries a device index; the grid op and arc op can then each point
at a different device, and two grid ops can point at two different grids.
This is a modest extension of #257's design, not a rewrite.

### 4.6 What this changes in the plan

- **The spike is done — it was the wrong thing to defer.** The ASF hub
  support is present; the honest spike now is *"how much of it works when
  enabled?"* That is a much smaller and much cheaper question than
  *"does a hub driver exist?"* It can be answered by defining
  `USB_HOST_HUB_SUPPORT`, removing the FTDI `#error` guard, and seeing how
  far enumeration gets with a cheap hub and two devices.
- **#67 and #68 must be planned as one unit** — #68's body says so — and
  **#68 is now the dominant half.** The monome-layer refactor is the real
  work; the hub is what makes it reachable.
- **Grid + arc + keyboard is the target use case, not two grids.** Two
  grids need only #67 (a second CDC slot). Grid + arc additionally needs
  #68, because both are monome devices sharing one global `mdesc`.
- **"Aleph as a Eurorack hub master" with different classes (grid + MIDI +
  keyboard) still works today** — as long as they are different device
  classes. Only *monome-class* multiplicity needs #68.
- **Power is a design input, not an afterthought.** A powered hub is
  effectively mandatory for m128 + arc4. `USB_HOST_POWER_MAX` is 500 mA.

### 4.7 Honest assessment

This is a genuine multi-week project with real risk, and it is the kind of
thing that lands as an upstream PR only if it is done properly. But it is
**bounded and now well-characterised**, and the priority is now clear:

- **#67 (hub)** — ASF code exists (unverified); catfact's scoped version is
  2–3 devices and no generalisation; per-driver array-ification is
  mechanical.
- **#68 (monome multi-device)** — the substantial half. A global-state
  module becomes a per-device one. Well-understood, but it touches the hot
  path and the op layer, so it needs care and hardware testing.

**Recommendation: keep the hub work in Phase 2, but move it EARLIER within
Phase 2** — right after the arc work and before the I2C work — because (a)
the scoping question is now answerable cheaply, (b) it is the enabling step
for grid+arc, and (c) two grids as control and display is also a natural
pairing for the modules workflow.

---

## 5. The modules track (Blackfin DSP)

### 5.0 The key architectural fact: one module at a time

This is the answer to "can a patch use two sound modules at once", and it
needs to be stated plainly because it shapes everything below.

**The Aleph runs exactly ONE Blackfin module at a time.** This is not a
performance limit — it is architectural:

- `files_load_dsp_name()` (`apps/bees/src/files.c:181`) opens one `.ldr`,
  calls `bfin_load_buf()` to **reboot the Blackfin with that firmware**,
  then loads one descriptor. There is no notion of a second module.
- `bfin_lib/src/main.c` calls `module_init()` once and then sits in a
  `while(1)` — **one** `gModuleData`, one `module_process_frame()`.
- The module API (`bfin_lib/src/module.h`) is a **singleton**: a single
  global `gModuleData`, `module_set_param(idx, val)`, `IN_PORTS 4` /
  `OUT_PORTS 4`.

**Consequence for your question:** you cannot load `fmsynth` and `lines`
simultaneously. A patch's *audio* comes from exactly one module. What BEES
does is control that one module's parameters and route its 4 CV outputs.

**So the "FM voice plus lines delay" patch is not possible as two modules.**
But it *is* possible, and there are three ways — see 5.2.

### 5.0b The critical distinction: BEES carries CV, not audio

This trips people up and it changes the analogy.

| | OP-1 | Norns | **Aleph** |
|---|---|---|---|
| Patch carries | **audio** (4 tracks) | **audio** (engines + softcut) | **CV only** |
| Multi-instrument? | Tape-layered | **Yes** — any script may use an engine *and* softcut | **No** — one module, but it can contain many voices |
| Constraint model | one active engine at a time, layered by tape | "no two supercolliders", but engine+softcut coexist | one module at a time; **voices within a module** are unlimited by the patch model |

**The norns analogy is closer than the OP-1 analogy — and norns is the one
you named.** On a norns, `softcut` is always available alongside whichever
engine a script chooses, because they are *different subsystems*. On the
Aleph, the equivalent move is **not** "load two modules" — it is **"write a
module that contains both."**

**That is the core insight of this track:** the Aleph's route to
multi-capability is *module composition*, not module concurrency. And
monome has already done this at the BEES level — the Aleph's own `dsp/`
library contains `fm_voice.c`, `grain.c`, `pitch_shift.c`, `osc_polyblep.c`,
`env_*.c`, `filter_*.c`, `delay*.c`. Those are composable DSP building
blocks, and `fmsynth` already assembles `fm_voice` into a voice.

### 5.1 Never-released modules present in-tree

`modules/varilines/` **exists in source** but has no built `.ldr` and was
never released. Same for `modules/analyser/` and others in the module
directory listing. These are the natural first "new module" candidates
because the source is already there and upstream never finished them.

| # | Item |
|---|---|
| M1 | Build `varilines` — it has `lines.c`, `param_gen.scd`, `param_set.c`, `params.c`, `varilines.lds`, `version.mk`. Find why it never shipped (broken? unfinished? superseded by `lines`?) |
| M2 | Same audit for `analyser`, `pitch_shift`, `grains`, `fmsynth` |
| M3 | **Module versioning + release discipline** — the reason these never shipped may be procedural, not technical. Understand it before adding more. |
| M4 | **Only `lines` currently has a built `.ldr`** — every other module is source-only. The build/release pipeline for modules is barely exercised. That is a prerequisite for *any* new module. |

### 5.2 Three routes to a multi-capability patch

Ranked by effort and by how well they fit the existing architecture.

#### Route A — One module, multiple voices (recommended; this is the monome way)

Write a **single module that hosts several voice types internally**, exposing
each as a separate set of parameters and CV outputs. The Aleph's own `lines`
already does this: `NLINES 2`, two delay lines in one module, each with its
own params (`delay0`/`delay1`, `loop0`/`loop1`, `write0`/`write1`…), and
`IN_PORTS 4`/`OUT_PORTS 4` carrying them.

Concretely, a module could contain:
- an **FM voice** (`dsp/fm_voice.h` — `FM_OPS_MAX 8`, `FM_MOD_POINTS_MAX 8`),
- **two delay lines** (`dsp/delayFadeN.h`, as `lines` does),
- a **sampler** (`dsp/grain.c`, `dsp/buffer.c`).

...all inside one `.ldr`, all controlled by one BEES patch, all summed to
the module's 4 outputs.

**Why this is the right shape:**
- It fits the singleton architecture exactly — no framework change.
- It is how monome modules already work (`lines` = 2 voices; `fmsynth` = 1
  FM voice with 4 operators; `grains` = 2 grains).
- BEES's patch then does what BEES does best: sequence, modulate, and route.
- **It preserves the CPU budget** — one module's audio loop, one ISR.

**Cost:** the module must fit in Blackfin CPU at 48 kHz. There is a way to
know: **BEES already has a `CPU` operator** (`apps/bees/src/ops/op_cpu.c`)
that reads `bfin_get_audio_cpu()` and `bfin_get_control_cpu()` and outputs
`AUDIO`/`CONTROL` load. **You can measure headroom from inside a patch.**
That is a genuinely useful tool and it makes this route testable rather than
a guess.

#### Route B — Two modules, sequential or layered in time (partial, cheap)

The Blackfin *can* be rebooted with different firmware mid-session —
`bfin_load_buf()` does exactly that. So:
- A patch could **swap modules** on a trigger (BEES has `op_trigger`/timers),
  achieving the OP-1's *tape-record* feel: run `fmsynth`, record its output
  into `tape`, then switch to `lines` and play back.
- Note `modules/tape/` already exists — **an analogue tape emulator with
  varispeed read/write.** It is not finished, but it is the OP-1's actual
  layering mechanism, and it is *already in the tree*.

**This is remarkably close to the OP-1 model**: one engine at a time, layered
by tape. And it composes with Route A — a tape-based module *plus* a
multi-voice module gives you both.

**Cost:** swapping modules has a real cost — `bfin_load_buf()` reboots the
Blackfin, which is a disruptive event (silence, re-init, descriptor reload).
It is not a seamless voice change. Treat it as a scene-level or
performance-level transition, not a per-note one.

#### Route C — True concurrency (a framework change; not recommended for 1.0)

There is **already an abandoned attempt at this in the tree**:
`bfin_lib_block/` is a *block-processing* framework — `module_process_block(buffer_t *inChannels, buffer_t *outChannels)` with `MODULE_BLOCKSIZE`, plus `modules_block/rawsc/`. It was worked on in **February 2016** (commits `fb7c20c6`, `a4ce5318`, `eb453b81`, …) and **never merged**; `bfin_lib_block/` is **not in the current build**, and its last touch was a 2026 housekeeping commit.

But it is a real prototype, and it points at the right shape:
- **Block processing** is what makes multiple voices affordable — you can
  process a block of N frames at a time, which amortises overhead and makes
  SIMD-style optimisations possible.
- The Aleph's Blackfin is a **BF533** (confirmed: `bfin_lib/src/gpio.h`
  includes `cdefBF533.h`), running at a **108 MHz system clock** (per
  `bfin_lib/src/init.c`), with **64 MB SDRAM** and **48 kHz** audio.

**Recommendation: do not revive `bfin_lib_block` for 1.0.** Revisit it
only if Route A runs out of CPU headroom — which is *measurable* via the
`CPU` op. But note it honestly: this is the *only* path to genuinely
concurrent modules, and upstream issue **#239 ("restructure blackfin SPI
processing")** and **#223 ("bfin profiling")** are adjacent upstream work
that would help.

### 5.3 New modules inspired by the OP-1, in a monome aesthetic

Brett's framing: expand the Aleph's audio capability using Blackfin DSP
(both OP-1 and Aleph are Blackfin), but with a **more monome aesthetic** —
i.e. generative/algorithmic rather than the OP-1's more traditional
instrument voice.

**A note on the OP-1 comparison.** The OP-1's Blackfin runs at **400 MHz**
and does audio at **96 kHz**; the Aleph's runs at **108 MHz** and does
**48 kHz**. The OP-1 is roughly 3.7× the clock and 2× the sample rate, so
it has far more raw headroom. The Aleph cannot be an OP-1. It can be
something the OP-1 is not: **a CV-driven, patchable, modular-generative
instrument** — which is exactly the monome aesthetic, and exactly what
BEES is good at.

**This is the real opportunity.** The OP-1 is a closed, fixed-voice
instrument; you can tape-layer it but not re-patch its signal flow. The
Aleph, via BEES, lets you *re-wire* the signal flow at runtime. The
monome-aesthetic module should therefore be **generative and
patchable**, not a copy of an OP-1 voice.

**Concrete module proposals:**

| Proposal | Rationale | DSP notes | Builds on |
|---|---|---|---|
| **`varilines` finish + a voice-carrying sibling** | `lines` is monome's signature module; `varilines` is the unfinished variant | Fixed-point delay/filter network; 6 MB buffer already allocated | `modules/lines/`, `dsp/delayFadeN.c` |
| **A generative voice** — Euclidean / probability / branching sequencer as *audio* | Teletype has `euclid` and `drum` ops as *CV*; putting the same generative logic in the audio domain is the monome aesthetic on the DSP side | Pattern data fits the existing `param_set.c` mechanism | `dsp/env_*.c`, `dsp/table.c` |
| **A sampler/wavetable voice** | The OP-1's sampler is a known-good Blackfin workload; the Aleph's `waves` is limited | Needs SD streaming — upstream #62/#63 | `dsp/grain.c`, `dsp/buffer.c`, `dsp/table.c` |
| **A spatial/reverb processor** | `space.scn` exists in the scene set; Blackfin has the headroom | Fixed-point convolution is expensive — needs scoping and CPU measurement | `dsp/filter_crossover.c` |
| **A tape-style layering engine** | Route B needs it; `modules/tape/` is the unfinished prototype of exactly this | Varispeed read/write; the OP-1's own layering trick | `modules/tape/` |

**Recommendation: start with finishing, not new.** M1–M4 first. There is a
strong argument that *four* well-finished modules beat one new one for
adoption, and it builds the module-release tooling that new modules need
anyway.

**And the release tooling is itself a deliverable.** Only `lines` has a
built `.ldr`. A community that can build and ship modules is a prerequisite
for the whole track — and it is upstream issue **#131** ("dsp page should
indicate which module is currently loaded") plus issue **#303**
("Release 0.8.0 firmware (modules & BEES)") that show the packaging story
is unfinished.

### 5.4 The one thing that would help most: a CPU headroom workflow

Because Route A's viability depends entirely on Blackfin CPU budget, and
because the `CPU` operator already exists, the single most valuable
addition to the module track is a **disciplined headroom measurement
workflow**:

1. Build the candidate module.
2. Load it with a patch that drives it hard.
3. Read the `CPU` op's `AUDIO` output — what does "comfortable" look like?
4. Record the number in the module's README.

This turns "will it fit?" from an argument into a measurement, and it gives
every future module author a number to aim at. **This is also a natural
Syntaxis/Lexicographer pattern** (see §7, pattern W8).

---

## 6. Phasing

Phases are sequenced by **risk and dependency**, not by excitement. Each has a
gate.

### Phase 0 — Foundations (done, ongoing)

- [x] Reproducible build from a fresh clone
- [x] Upstream libavr32 tracking (no fork)
- [x] CDC grid on hardware
- [x] Baseline + regression checklist + artifacts preserved in git
- [ ] **Hardware-test the 10 untested scenes** — especially `stepcvout`,
      whose behaviour the grid-width fix changes (8 → 16 columns)
- [x] Write the 0.8.x CHANGELOG — **done 2026-11-03.** Entries for 0.8.0
      (reconstructed from upstream's dev history), 0.8.1/0.8.2 (recorded as
      untagged development revisions), and 0.8.3 (this branch). The upstream
      CHANGELOG also stops at 0.7.1, so this fills a real gap for everyone.
- [x] Fix the README's broken references — **done 2026-11-03.** It was
      **2** broken links, not 6 (the earlier estimate was wrong): both
      `BUILD_SYSTEM_README.md` and `ALEPH_SDCARD_BUNDLER.md` — files that
      were **never committed to git at all**. Both pointed at build scripts
      (`build-bees.sh`, `build-dev.sh`, `check-build-env.sh`,
      `bundle-sdcard.sh`, `utils/sdcard-bundler/quick-bundle.sh`) that also
      never existed. The section described a build system that was never
      committed. Replaced with a pointer to `BUILD.md`. Also fixed: the
      clone URL (`tehn/aleph` → `btrailor/aleph`), the missing submodule-init
      step, and two mojibake heading glyphs.
- [x] **Remove 33 iCloud conflict artifacts** — **done 2026-11-03.**
      `* 2.c` / `* 2.h` duplicates throughout `avr32/src`, `apps/bees/src/ops`,
      `dsp/`, and `development/`. All were **untracked** (`.gitignore` already
      has a `* 2.*` rule), and no makefile referenced any of them. Six were
      byte-identical to their originals; all 33 removed. Verified every
      `config.mk`-referenced source still exists.
- [ ] Tag **v0.8.4**

**Gate:** v0.8.4 tagged, all 12 scenes hardware-verified.

*Rationale:* every later phase is easier to demonstrate against a tagged
release, and the CHANGELOG is what makes the work legible to newcomers.

### Phase 1 — Upstream engagement (months 1–3)

*Strategy: work the issue tracker. Each closed issue is a reviewable,
adoptable unit of work.*

| Track | Work |
|---|---|
| **DSP bugs** | #315 (lines crash when loop < delay) — *blocks v0.9*; #304 (lines head clicks); #302 (globalTimescale random bangs); #300 (lines unused slew params) |
| **CV** | #294 (CV output glitches) — verify and close with hardware evidence |
| **Protocol** | #273 (serial protocol crash-prone) — also needed for the teletype bridge |
| **Docs** | #314 (SD card formatting); #281 (BEES pages UI) — *the pages work also serves the teletype view (T4)* |
| **Community** | #269 (waves tuning quantization), #271 (SVF topology), #292 (optimization flags) |

**Also in this phase:**
- Land PR #83 (events NULL-handler) — *already open*
- Follow ngwese's CDC branch: test on Aleph hardware, report back, propose
  any Aleph-side changes as a PR
- Port the **cascade operator documentation** upstream (it is entirely
  undocumented — a low-risk, high-visibility contribution)
- Decide **issue tracking**: enable issues on `btrailor/aleph` so work is
  visibly tracked, and cross-reference upstream numbers

**Gate:** ≥6 upstream issues closed with hardware evidence; PR #83 merged.

### Phase 2 — Grid & device completeness (months 3–6)

| Track | Work |
|---|---|
| **Arc** | A1–A4: validate the arc operator on hardware, get arc enumeration over CDC, close #97 |
| **USB hub** | **Enable + scope the ASF hub code** (it exists; it's just not turned on). Then **#68: refactor the monome layer from globals to per-device.** **#67 + #68 together**, in that order. Move ahead of I2C: this is now the enabling step for grid+arc+keyboard, which is Brett's priority. |
| **I2C** | Wire `libavr32/src/i2c.c` into the Aleph application; expose as a BEES operator. **First physical proof of the expander path.** |
| **Tools** | CI (GitHub Actions, Docker build); CONTRIBUTING.md; issue templates; a **release script** so v0.8.5/v0.9.0 are one command |

**Gate:** arc works over CDC; I2C driver works on hardware; CI green; a
release can be cut without hand-assembly.

### Phase 3 — Teletype (months 6–18)

The long pole. Sequenced so each step is independently valuable:

| Step | Deliverable | Value if the rest is abandoned |
|---|---|---|
| **3a** | **I2C / crow on Aleph** — TEENSY expander hardware + BEES operator exposing expanded CV I/O | **High** — expands the Aleph's CV in/out, enables TXI/TXO/TXB, and is a prerequisite for 3c |
| **3b** | **Teletype script engine embedded in BEES** (T1–T3, T5) — teletype as an operator modulating BEES params | **High** — the core of the vision, usable without any I2C hardware |
| **3c** | **Long-press mode switch → teletype view** (T4) | **Medium** — the "screen" half of the vision |
| **3d** | **Teletype I2C ops on Aleph** (T6) | **Medium** — connects 3a to 3b |
| **3e** | **Scene/preset coexistence** (T7) | Necessary for 1.0 |

**Gate for the Teletype track:** a teletype script running inside BEES,
modulating a BEES parameter from a CV input, visible on the Aleph screen
via the mode switch.

**Note on community adoption:** the teletype-in-BEES work is the most
*distinctive* thing here and also the most likely to be resisted by
upstream as "too big for libavr32." The right framing is: **BEES-side
features live in the Aleph repo; libavr32-side work goes upstream.** The
embedded script engine is entirely Aleph-side. That keeps the upstream
contributions small and reviewable.

### Phase 4 — Modules (months 9–24, parallel)

Runs alongside Phase 3 because it uses the Blackfin, not the AVR32.

| Step | Deliverable | Note |
|---|---|---|
| 4a | Ship `varilines` (+ audit the other unfinished modules) | M1–M3 |
| 4b | **Module release tooling** — versioning, params, descriptors, `.ldr` packaging, install | **Only `lines` has a built `.ldr` today.** Without this, no new module is shippable. Upstream #131, #303 |
| 4c | **CPU headroom workflow** — measure Blackfin audio load per module via the `CPU` op; record in module READMEs | Turns "will it fit?" into a number. Pattern W8 |
| 4d | **First multi-voice module** — a single `.ldr` hosting several voice types (Route A) | The answer to "two sound modules in one patch" |
| 4e | `tape` module finish (Route B layering) | The OP-1 layering mechanism, already prototyped |
| 4f | New modules — the generative/OP-1-inspired set | Only after 4b + 4c exist |

**Gate:** `varilines` released; the module pipeline documented well enough
that a third party can add a module; at least one multi-voice module
shipping with a recorded CPU budget.

### Phase 5 — 1.0 (months 18–30)

| Item |
|---|
| DSP performance audit — the Phase 1 deferrals: buffer circular indexing, interpolation, power-of-2 modulus detection |
| AVR32↔Blackfin IPC optimisation; adaptive performance scaling |
| **72-hour stability run** — the hard gate |
| Comprehensive operator documentation — 76+ operators with examples |
| Operator test framework — this is the piece that makes "95% coverage" real, and it is also the **Syntaxis case study** |
| ~~Beekeep editor decision~~ — **deferred past 1.0** (Brett, 2026-11-03); revisit if slack appears |

---

## 7. The Syntaxis / Lexicographer case study

Brett asked that this roadmap double as a vehicle for building out Syntaxis
by bringing in the Lexicographer — establishing repeatable workflows that
optimise use of local hardware in the development process.

### What that actually means concretely

The Aleph work has a distinctive property: **every meaningful claim requires
physical hardware** — a grid, a CV source, an arc, a Teensy expander. That is
exactly the profile where a repeatable workflow pays for itself.

**Candidate repeatable workflows to formalise (each is a Lexicographer
pattern):**

| # | Workflow | Pattern to extract |
|---|---|---|
| W1 | **Flash-and-verify loop** | build → copy to SD → flash → run scene → assert behaviour → record result. Currently manual and ad-hoc. The artefact registry already does part of this. |
| W2 | **Hardware-test matrix** | a scene × a capability × a firmware build → expected/actual, recorded in the repo. The `CDC-REGRESSION-CHECKLIST.md` is a hand-rolled version of this. |
| W3 | **Per-object build verification** | pristine HEAD vs working tree → per-`.o` hash diff → "only the intended files changed". Used repeatedly this session; highly repeatable. |
| W4 | **Artifact preservation** | every hardware-verified binary → `artifacts/<name>/` + README with sha256, commit, and rollback. Already the practice; worth codifying. |
| W5 | **Upstream issue → local proof** | pick an upstream issue → reproduce on hardware → build → fix → verify → close with evidence. The core loop of Phase 1. |
| W6 | **Bee scene authoring** | build a scene, convert, load, screenshot, iterate. |
| W7 | **Teletype-on-Aleph bring-up** | port step → build → flash → assert. The most complex, most reusable workflow of all. |
| W8 | **Blackfin CPU headroom measurement** | load candidate module → drive it hard with a patch → read the `CPU` op's `AUDIO` output → record the number in the module README. The pattern that makes the modules track measurable rather than argumentative. |

**The strongest candidates for Lexicographer patterns: W1, W3, W5, W7, W8.**
W3 and W5 are pure process (no hardware needed to formalise). W1 and W7
encode the hardware loop. **W8 is the one that unlocks the modules track**,
because every multi-voice module decision downstream depends on a measured
number rather than an opinion.

### How to do this without derailing the firmware work

**The trap to avoid:** making the case study a parallel project that
competes for attention.

The disciplined approach:

1. **Do the Aleph work first.** Every Lexicographer pattern should be
   extracted *after* it has been done manually at least twice and proved
   useful. Patterns invented in the abstract don't survive contact with real
   hardware.
2. **Extract, don't author.** The value is in codifying what already works —
   the artefact registry, the regression checklist, the per-object diff, the
   issue-tracking discipline — not in designing a framework in advance.
3. **One pattern at a time, in the order they get used.** W3 first (it's
   already the most-used and most reusable), then W5 (the Phase 1 core loop),
   then W1, then W7, then W8 (once the modules track starts).
4. **Let Syntaxis consume them.** The patterns live in the Lexicographer; the
   Aleph project consumes them. The case study is real only if the
   extraction happens as a byproduct of the work.

**Where Syntaxis genuinely fits:** Syntaxis is a *scoping and pattern*
system. The Aleph work has a genuine scoping problem — Phase 3 alone
(teletype) has eight interdependent work items across three architectures
(A/B/C) with a hardware dependency in the middle. That is precisely a
Syntaxis-shaped problem: break a large aspiration into scoped,
independently-valuable steps with explicit gates. **Phase 3's 3a–3e
decomposition is the prototype.**

**Recommended sequencing:** begin the extraction during Phase 1, when the
upstream-issue loop (W5) is being run weekly. That gives the Lexicographer
real material at a natural cadence, and the patterns are captured while
fresh.

---

## 8. Issue-driven work list (the adoption strategy)

This is the table that turns the roadmap into adoptable increments.

| Issue | Title | Phase | Why it earns adoption |
|---|---|---|---|
| #83 (ours) | events: make the handler table NULL-safe | 1 | Real crash on teletype; tiny diff |
| #315 | lines crashes when loop < delay | 1 | **Blocks v0.9** — a shipping bug |
| #294 | CV output glitches | 1 | Already fixed; needs hardware confirmation to close |
| #304 | lines write head clicks & pops | 1 | Audible; affects every lines user |
| #302 | globalTimescale random bangs | 1 | Audible; hard to diagnose without instrumentation |
| #300 | lines unused slew params / stuck states | 1 | API cleanliness |
| #273 | serial protocol crash-prone | 1 | **Prerequisite for the teletype bridge** |
| #314 | SD card formatting details | 1 | Trivial; helps everyone |
| #281 | BEES pages UI enhancements | 1–2 | Also serves the teletype view (T4) |
| #97 | arc operator | 2 | Never completed since 2014 |
| #67 | usb hub support | 2 | Oldest open issue (2013), 19 comments of real research; **ASF hub code exists but is unenabled** |
| **#68** | **monome device management** | **2** | **Explicitly blocked by #67** — its body says *"need hub support first anyways."* **This is now the dominant half of the work**: the monome layer keeps one `mdesc`, one LED buffer and one set of `serial_*` pointers in globals. Grid + arc concurrently *requires* this refactor. Plan with #67, in that order. |
| #89 | i2c handler | 2 | **Directly on the teletype/expander path** |
| #269 | waves tuning quantization | 3 | Fixed-point quality |
| #271 | SVF topology review | 3 | DSP quality |
| #292 | optimization flags | 3 | Build quality |
| #303 | Release 0.8.0 firmware | 1 | Superseded by v0.8.4 |
| **#131** | **dsp page should indicate which module is currently loaded** | **4** | **Module release UX — directly gates the modules track** |
| **#239** | **restructure blackfin SPI processing** | 4 | The IPC layer between AVR32 and Blackfin — the constraint on any richer module |
| **#223** | **bfin profiling** | 4 | Profiling is the prerequisite for the CPU-headroom workflow (W8) |
| **#244** | **callback from DSP for reporting analysis parameters** | 4 | There is an **unused pin between AVR32 and BFIN** for exactly this — lets the DSP report analysis results upstream. A free hardware affordance |
| **#245** | **bfin simulator for linux/jack** | 4 | A simulator makes module development testable **without hardware** — directly serves the Syntaxis case study |
| **#62 / #63** | **load bfin audio buffers via SPI / stream audio files** | 4 | Prerequisite for any sampler module |
| **#204** | **time parameters are confusing and limited** | 4 | Time units are inconsistent between module params and metro/timer ops — a real usability blocker for patch building |
| **#87** | **bees: inputs vs params** | 3–4 | Inputs and params share a flat list; separating them would improve both BEES UI and the teletype param bridge |
| **#8** | **interpolated buffer access** | 4 | DSP quality — directly bounds sampler/wavetable quality |
| **#116** | **scaler interpolation, reduced table size** | 4 | Build size + parameter smoothness |

**Also: the cascade operator is entirely undocumented upstream.** Writing that
documentation is a low-risk, high-visibility first contribution — and it is
the operator Brett has personally been documenting by reverse-engineering.

---

## 9. Open decisions

| # | Decision | Recommendation |
|---|---|---|
| 1 | ~~**Beekeep editor approach** — GTK+3 ARM64 / JUCE / web~~ | **DEFERRED past 1.0** — Brett's decision (2026-11-03). Rationale: another solution may become apparent during development (e.g. a quicker graphical way of building patches on Aleph hardware). Revisit only if the roadmap reaches Phase 5 with slack. |
| 2 | **Release numbering** — v0.8.4 then v0.9.0, or straight to v0.9.0? | **v0.8.4 first** (Phase 0) — it is nearly free, and gives the community a stable reference point before the big features land. |
| 3 | **Issue tracking location** | **Enable issues on `btrailor/aleph`.** Cross-reference upstream numbers in each title. Visible, adoptable, and cheap. |
| 4 | **Teletype architecture** — A (embedded interpreter) vs B (cooperative host) | **A**, with B as a later option. Avoids two owners of the screen and two event loops. |
| 5 | **Teletype CV mapping** — stereo-paired (teletype) vs unpaired (Aleph) | **Map in a bridge layer**, leave teletype's model untouched. Do not fork teletype's CV semantics. |
| 5b | **Where do the 8 triggers come from?** — Teensy-as-crow-slave / crow digital I/O / free GPIO / MIDI-CC | **Teensy-as-crow-slave.** It reuses the protocol both sides already speak, delivers real digital inputs, and converges with the I2C track instead of competing with it. **Verify crow's digital-I/O capability over ii first** — if crow carries digital lines natively, that is simpler still. |
| 5c | **How is PARAM provided?** — encoder 0 / an ADC channel / new hardware | **Encoder 0 ↦ PARAM** with a reset modifier. Reuses the Aleph's existing encoder↦param relationship; costs no hardware. |
| 5d | **Multi-capability patch route** — A (one module, many voices) / B (module swap + tape) / C (block framework revival) | **A as the primary**, B for OP-1-style layering. **Do not revive `bfin_lib_block` for 1.0** — revisit only if measured CPU headroom (via the `CPU` op) says Route A is insufficient. |
| 5e | **Beekeep editor approach** — GTK+3 ARM64 / JUCE / web | **Deferred past 1.0** (Brett's decision, 2026-11-03). It may be superseded by a more graphical patch-building approach discovered during development. |
| 6 | **Teensy expander** — build the hardware, or the software side first? | **Software first.** `libavr32/src/i2c.c` already implements leader mode; proving it against any I2C device de-risks the whole track before hardware exists. |
| 7 | **USB hub scope** — enable the ASF code as-is, or write a scoped hub class controller? | **Scoped (catfact's version): implement the hub class host controller, find 2–3 devices, enumerate them; no hub-on-hub, no high-speed, no generalisation.** The ASF's general implementation is unverified and reportedly over-general. **#67 and #68 together** — #68's body says it is blocked by #67. |
| 7b | **Which multi-device combination is the target?** — grid+arc+keyboard (Brett's priority) / two grids / mixed classes | **Grid + arc + keyboard.** It is the combination Brett actually wants, and it is the *harder* one: grid and arc are **both monome devices sharing one global `mdesc`**, so it needs #68's monome-layer refactor, not just a second USB slot. Two grids over CDC would only need #67. Different-class devices (grid + MIDI + keyboard) already work today. |
| 8 | **Module focus** — finish `varilines` first, or start the OP-1-inspired set? | **Finish first.** Understanding why `varilines` never shipped prevents repeating it with new modules. |
| 9 | **How far to go on upstream libavr32** — stay a consumer, or propose more? | **Propose where cheap and clearly correct** (events.c, cascade docs, HID). Stay a consumer for the CDC core, where upstream is now actively working. |
| 10 | **Syntaxis/Lexicographer cadence** — when to extract patterns? | **During Phase 1**, one at a time, in the order they get used. Extraction is a byproduct of the work, not a parallel project. |

---

## 10. What this roadmap deliberately does *not* do

- **It does not fork libavr32.** That question is settled — upstream tracks
  upstream.
- **It does not assume the fork's CDC work was needed.** It wasn't, and
  pretending otherwise would waste effort.
- **It does not put Beekeep on the critical path.** Deferred past 1.0
  (Brett, 2026-11-03) — it is a real cost with no dependency on anything
  else here, and a better solution may emerge during development.
- **It does not treat the teletype vision as a single project.** It is three
  tracks (I2C, embedded engine, screen view) that each stand alone.
- **It does not promise two modules at once.** The Aleph runs one Blackfin
  module at a time; multi-capability comes from module *composition*, not
  concurrency.
- **It does not revive `bfin_lib_block` for 1.0.** The abandoned 2016
  block-processing framework is the only true path to concurrency, but it is
  a framework rewrite — revisit only if measured CPU headroom demands it.
- **It does not make the Syntaxis case study a parallel project.** It is
  the *method* by which the work gets done, not an additional deliverable.

---

## Appendix: verification notes

Every technical claim in this document was checked on 2026-11-03 against:

- `~/aleph` working tree — CV counts (`avr32/src/adc_poll.c`,
  `libavr32/src/dac.c`), switch/encoder layout (`avr32/src/switches.c`
  `NUM_SW 8`, `avr32/src/encoders.c` `NUM_ENC 4`), I2C driver
  (`libavr32/src/i2c.c`), board config (`libavr32/conf/aleph/conf_board.h`),
  module loading (`apps/bees/src/files.c:181`), the module API singleton
  (`bfin_lib/src/module.h`), the Blackfin host loop
  (`bfin_lib/src/main.c`), Blackfin clock (`bfin_lib/src/init.c`), the CPU op
  (`apps/bees/src/ops/op_cpu.c`), the ADC op (`apps/bees/src/ops/op_adc.c`),
  the `dsp/` library, `modules/` (only `lines` has a built `.ldr`),
  `bfin_lib_block/` (abandoned 2016, not in build)
- `monome/libavr32` `main` @ `5eca040` and ngwese's
  `fix/general-device-hardening` @ `8141cdd`; `libavr32/src/events.h`
  (`kEventTrigger`, `kEventII`, `kEventIItx`, `kEventIIrx`)
- `monome/teletype` `main` — `src/state.h` (`CV_COUNT 4`, `TRIGGER_INPUTS 8`),
  `src/ops/i2c.c` crow operators, `module/main.c` (trigger GPIO `A00`–`A07`,
  PARAM on `adc[1]`, CV on `adc[0]`),
  `libavr32/conf/teletype/conf_board.h` (`A00`–`A07`, `TWI_SPEED 100000`)
- `monome/aleph` issue tracker — 45 open / 194 closed; issue bodies for
  #131, #223, #239, #244, #245, #62, #63, #87, #204, #8, #116
- GitHub API for live branch and PR state
- External hardware specs: OP-1 BF533 @ 400 MHz / 96 kHz; Aleph BF533 @
  108 MHz / 48 kHz; crow 2 in / 4 out; teletype 8 trigger inputs
