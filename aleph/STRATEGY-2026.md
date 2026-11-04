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

### 1. Teletype's CV count is already 4, not 8

Brett's brief assumed teletype has 8 CV in/out and the Aleph has 4. In fact
teletype's `src/state.h` has `#define CV_COUNT 4`.

Why: in monome's CV convention a "CV" is a **stereo pair**. So 4 physical
channels = 8 logical CVs.

**Consequence:** the Aleph's 4 ADC + 4 DAC map onto teletype's model with
**no channel-count change** — only a *scoping* difference (teletype's inputs
are stereo-paired, the Aleph's are not). This is a mapping layer, not a
porting effort. Far cheaper than a rewrite.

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
| 3a | I2C/crow on Aleph + Teensy expander + BEES operator for expanded CV I/O | **High** — expands CV in/out, enables TXI/TXO/TXB |
| 3b | Teletype script engine embedded as a BEES operator (modulating BEES params) | **High** — the core vision, no I2C hardware needed |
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
3. **One at a time, in use order.** W3 → W5 → W1 → W7.
4. **The Lexicographer holds the patterns; the Aleph project consumes them.**
   The case study is only real if extraction is a byproduct of the work.

---

## Immediate next actions

| # | Action | Why now |
|---|---|---|
| 1 | Hardware-test the 10 untested scenes, `stepcvout` first | It's the one scene the grid-width fix changes. Closes the last Phase 0 gap. |
| 2 | Write the 0.8.x CHANGELOG | The work is currently illegible to newcomers. Highest-visibility single item. |
| 3 | Tag v0.8.4 | Nearly free; gives the community a stable reference before features land. |
| 4 | Fix README's 6 broken file references | Trivial; visible on every clone. |
| 5 | Enable issues on `btrailor/aleph` | Makes the work visibly tracked. |
| 6 | Reply to ngwese / mark PR #83 ready | The relationship is warm right now. |
| 7 | Document the cascade operator upstream | Entirely undocumented; low risk; high visibility. |
| 8 | Close upstream #294 (CV glitches) with hardware evidence | Quick win; first issue closed. |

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
- `op_monome_arc.c` exists in `apps/bees/src/ops/`
