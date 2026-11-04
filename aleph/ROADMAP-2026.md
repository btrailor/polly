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
| USB hub | **no** | upstream #67, open since 2016 |
| Grid | classic FTDI + CDC | arc operator exists but has issues |

### Teletype capability (verified against `monome/teletype`)

| | |
|---|---|
| CV count | **`#define CV_COUNT 4`** in `src/state.h` — teletype is **4-in / 4-out** |
| CV hardware layer | `adc_convert(&adc)` in `module/main.c` — **structurally near-identical to the Aleph's `adc_poll.c`** |
| I2C / expander support | **already built in**: `src/ops/i2c.c` exposes `IIA`/`IIS`/`IISB1`/`IISB2`/`IISB3`/`IIQ`/`IIQB1`/`IIQB2`/`IIQB3` — this is the **crow** protocol (TXI/TXO/TXB) |
| Screen | 128×64 mono LCD |
| Last push | 2026-06-24 |

**Two findings that materially change the plan:**

1. **The CV mismatch is smaller than expected.** Brett's brief assumed
   teletype has 8 CV in/out and the Aleph has 4. In fact **teletype already
   uses 4** (`CV_COUNT 4`) — because a "CV" on teletype is a *stereo pair* in
   monome's CV convention, so 4 physical channels = 8 logical CVs. The
   Aleph's 4 ADC + 4 DAC channels map onto teletype's model with **no
   channel-count change at all** — only a *scoping* difference (teletype's
   inputs are stereo-paired; the Aleph's are not). That is a mapping problem,
   not a porting problem, and it is far cheaper than a rewrite.

2. **The crow/I2C expansion path already exists in teletype's source.**
   `src/ops/i2c.c` implements the TXI/TXO/TXB protocol. The Aleph's `i2c.c`
   already implements leader-mode reads and writes. So "teletype expander on
   Aleph" is a **wiring problem plus a porting problem**, not a
   from-scratch protocol effort — and the protocol itself is already
   spoken by both sides.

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
| T2 | CV mapping layer | Teletype CV is stereo-paired (`CV_COUNT 4` = 8 logical). Aleph has 4 unpaired ADC + 4 DAC. Write `teletype_cv_bridge.c`: BEES CV in → teletype input pair; teletype output pair → BEES CV out. **This is where the "4 in 4 out" difference actually lands.** |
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

---

## 4. The USB hub track

Upstream issue **#67 "usb hub support"** (open since 2016) — 45 issues are
open and #67 is one of the oldest and most requested.

Why it matters to this roadmap:
- A hub would let the Aleph host **grid + CV interface + a keyboard
  simultaneously** without contention.
- It enables **two grids at once** — directly relevant to a BEES instrument
  with a grid for control and another for display.
- It is a prerequisite for a comfortable "Aleph as a Eurorack hub master"
  workflow, which is where the teensy expanders would live.

**Honest assessment:** USB host hub support in the ASF is a *substantial*
piece of work — it is not a configuration flag. Upstream's `usb.c` has no hub
code at all. This is a genuine multi-week effort with real risk, and it is
the kind of thing that lands as an upstream PR only if it is done properly.

**Recommendation: defer it, but do the groundwork.** Specifically:

- Read the ASF hub support (`asf/common/services/usb/host/`) and the
  USBHUB driver — it may already exist in the ASF, which would make this
  much cheaper than assumed. **Verify this early**; it is the single
  highest-leverage unknown in the track.
- If the ASF ships a hub driver, the work reduces to wiring + enumeration
  policy, which is a plausible PR.
- If not, it is a large project and should be scoped explicitly rather than
  absorbed.

---

## 5. The modules track (Blackfin DSP)

### Never-released modules present in-tree

`modules/varilines/` **exists in source** but has no built `.ldr` and was
never released. Same for `modules/analyser/` and others in the module
directory listing. These are the natural first "new module" candidates
because the source is already there and upstream never finished them.

| # | Item |
|---|---|
| M1 | Build `varilines` — it has `lines.c`, `param_gen.scd`, `param_set.c`, `params.c`, `varilines.lds`, `version.mk`. Find why it never shipped (broken? unfinished? superseded by `lines`?) |
| M2 | Same audit for `analyser`, `pitch_shift`, `grains`, `fmsynth` |
| M3 | **Module versioning + release discipline** — the reason these never shipped may be procedural, not technical. Understand it before adding more. |

### New modules inspired by the OP-1

Brett's framing: expand the Aleph's audio capability using Blackfin DSP
(both OP-1 and Aleph are Blackfin), but with a **more monome aesthetic** —
i.e. generative/algorithmic rather than the OP-1's more traditional
instrument voice.

This is a strong direction and it maps onto what the Aleph's Blackfin is
actually good at: fixed-point DSP with tight timing, and it already hosts
`lines` (a very monome module).

**Concrete module proposals worth scoping:**

| Proposal | Rationale | DSP notes |
|---|---|---|
| **A monome-style generative operator set** — e.g. a "Euclidean" voice, a probability/branching sequencer, a Markov-ish melody generator | Monome's aesthetic *is* generative. Teletype already has `euclid` and `drum` ops. | Fixed-point on Blackfin; pattern data fits the existing `param_set.c` mechanism |
| **A sampler/wavetable voice** | The Aleph's `waves` module is limited; OP-1-style sample playback is a known-good Blackfin workload | Needs SD streaming — see upstream #63/#167 |
| **A spatial/reverb processor** | `space.scn` exists in the scene set; Blackfin has the headroom | Fixed-point convolution is expensive — needs scoping |
| **A "crow"-style expander DSP** | Not a module — an output path (see Teletype track T6) | |

**Recommendation: start with finishing, not new.** M1/M2 first. There is a
strong argument that *four* well-finished modules beat one new one for
adoption, and it builds the module-release tooling that new modules need
anyway.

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
- [ ] Write the 0.8.x CHANGELOG (currently stops at `bees 0.7.1`)
- [ ] Fix the README's 6 references to non-existent files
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
| **USB hub** | **Spike first** — determine whether the ASF ships a hub driver. Then decide scope. |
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

| Step | Deliverable |
|---|---|
| 4a | Ship `varilines` (+ audit the other unfinished modules) |
| 4b | Module release tooling — versioning, params, descriptors, `.ldr` packaging, install |
| 4c | New modules — start with the generative/OP-1-inspired set |

**Gate:** `varilines` released; the module pipeline documented well enough
that a third party can add a module.

### Phase 5 — 1.0 (months 18–30)

| Item |
|---|
| DSP performance audit — the Phase 1 deferrals: buffer circular indexing, interpolation, power-of-2 modulus detection |
| AVR32↔Blackfin IPC optimisation; adaptive performance scaling |
| **72-hour stability run** — the hard gate |
| Comprehensive operator documentation — 76+ operators with examples |
| Operator test framework — this is the piece that makes "95% coverage" real, and it is also the **Syntaxis case study** |
| Beekeep editor decision (GTK+3 ARM64 / JUCE / web) — **still unresolved, 8–12 weeks** |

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

**The strongest candidates for Lexicographer patterns: W1, W3, W5, W7.**
W3 and W5 are pure process (no hardware needed to formalise). W1 and W7
encode the hardware loop.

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
   then W1, then W7.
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
| #67 | usb hub support | 2 | Most-requested old issue |
| #89 | i2c handler | 2 | **Directly on the teletype/expander path** |
| #269 | waves tuning quantization | 3 | Fixed-point quality |
| #271 | SVF topology review | 3 | DSP quality |
| #292 | optimization flags | 3 | Build quality |
| #303 | Release 0.8.0 firmware | 1 | Superseded by v0.8.4 |

**Also: the cascade operator is entirely undocumented upstream.** Writing that
documentation is a low-risk, high-visibility first contribution — and it is
the operator Brett has personally been documenting by reverse-engineering.

---

## 9. Open decisions

| # | Decision | Recommendation |
|---|---|---|
| 1 | **Beekeep editor approach** — GTK+3 ARM64 / JUCE / web | **Defer past 1.0.** It is 8–12 weeks and touches nothing in this roadmap. The community can use the hardware editor meanwhile. Revisit if the roadmap reaches Phase 5 with slack. |
| 2 | **Release numbering** — v0.8.4 then v0.9.0, or straight to v0.9.0? | **v0.8.4 first** (Phase 0) — it is nearly free, and gives the community a stable reference point before the big features land. |
| 3 | **Issue tracking location** | **Enable issues on `btrailor/aleph`.** Cross-reference upstream numbers in each title. Visible, adoptable, and cheap. |
| 4 | **Teletype architecture** — A (embedded interpreter) vs B (cooperative host) | **A**, with B as a later option. Avoids two owners of the screen and two event loops. |
| 5 | **Teletype CV mapping** — stereo-paired (teletype) vs unpaired (Aleph) | **Map in a bridge layer**, leave teletype's model untouched. Do not fork teletype's CV semantics. |
| 6 | **Teensy expander** — build the hardware, or the software side first? | **Software first.** `libavr32/src/i2c.c` already implements leader mode; proving it against any I2C device de-risks the whole track before hardware exists. |
| 7 | **USB hub spike** — how much of the ASF hub stack exists? | **Spike in Phase 2, early.** Single highest-leverage unknown in that track. |
| 8 | **Module focus** — finish `varilines` first, or start the OP-1-inspired set? | **Finish first.** Understanding why `varilines` never shipped prevents repeating it with new modules. |
| 9 | **How far to go on upstream libavr32** — stay a consumer, or propose more? | **Propose where cheap and clearly correct** (events.c, cascade docs, HID). Stay a consumer for the CDC core, where upstream is now actively working. |
| 10 | **Syntaxis/Lexicographer cadence** — when to extract patterns? | **During Phase 1**, one at a time, in the order they get used. Extraction is a byproduct of the work, not a parallel project. |

---

## 10. What this roadmap deliberately does *not* do

- **It does not fork libavr32.** That question is settled — upstream tracks
  upstream.
- **It does not assume the fork's CDC work was needed.** It wasn't, and
  pretending otherwise would waste effort.
- **It does not put Beekeep on the critical path.** It is a real cost with
  no dependency on anything else here.
- **It does not treat the teletype vision as a single project.** It is three
  tracks (I2C, embedded engine, screen view) that each stand alone.
- **It does not make the Syntaxis case study a parallel project.** It is
  the *method* by which the work gets done, not an additional deliverable.

---

## Appendix: verification notes

Every technical claim in this document was checked on 2026-11-03 against:

- `~/aleph` working tree (CV counts, I2C driver, arc operator, module
  sources, BEES page system, app/operator architecture)
- `monome/libavr32` `main` @ `5eca040` and ngwese's
  `fix/general-device-hardening` @ `8141cdd`
- `monome/teletype` `main` (`CV_COUNT 4`, `src/ops/i2c.c` crow operators,
  `module/main.c` CV read path)
- `monome/aleph` issue tracker (45 open issues, #67/#89/#97 details)
- GitHub API for live branch and PR state
