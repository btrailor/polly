---
title: "Double Knot"
created: 2026-04-30
updated: 2026-04-30
domain: signals
stage: project
maturity: sprouting
status: active
tags:
  - norns
  - supercollider
  - shift-register
  - lorre-mill
  - grid
  - instrument
  - stereo
  - sequencer
aliases:
  - "Lorre Mill Double Knot Norns script"
  - "double knot emulation"
---

# Double Knot

*A Norns script emulating the Lorre Mill Double Knot. Two interacting shift registers drive a stereo synthesizer voice and sequencer simultaneously. Each voice is a synthesizer responding to its shift register's outputs; the shift registers can cross-influence each other through a grid-based virtual patch interface.*

## Core concept

The Lorre Mill Double Knot's essence: two 8-stage shift registers that feed and influence each other, clock divisions, logic operations (AND/OR/XOR), and feedback loops creating emergent rhythm and pitch patterns. This script translates that to Norns + Grid 128, using:
- **nmMelodyMagic** as reference for shift register and clock infrastructure
- **o-o-o** as reference for the patching interface paradigm

## Grid layout (Grid 128, 16×8)

```
COLUMNS 1-5:  Shift Register A
  Col 1: Stage outputs (8 pads)
  Col 2: Stage inputs (8 pads)
  Col 3: Clock division select
  Col 4: Stage gate indicators (visual feedback)
  Col 5: Parameter access (probability, etc.)

COLUMNS 6-11: Logic & Routing (the "patch bay")
  Logic operation columns: AND, OR, XOR, NOT/Invert
  Active patches shown as dim LEDs
  Press output → destinations highlight → press destination to patch

COLUMNS 12-16: Shift Register B (mirror of left side)
```

## Patching workflow

1. Press and hold an output pad (stage output or logic output)
2. While held, available destinations highlight
3. Press destination input to create patch
4. Press existing connection again to remove it

## SuperCollider engine architecture

**Engine class:** `Engine_DoubleKnot : CroneEngine`

**Core structures:**
- `shiftRegA`, `shiftRegB` — 8-stage arrays (0/1 values)
- `clockA`, `clockB` — independent Task routines with configurable BPM and clock division
- `patchMatrix` — List tracking `[source_reg, source_stage, dest_reg, dest_stage, logic_op]`
- `voices[2]` — one per shift register

**Voice SynthDef (`dkVoice0`, `dkVoice1`):**
```supercollider
// Oscillator: morphing waveshape via SelectX
sig = SelectX.ar(waveShape, [SinOsc.ar(freq), LFTri.ar(freq), LFSaw.ar(freq)]);
// Envelope: ADSR (0.001, 0.1, 0.7, 0.2)
// Filter: MoogFF.ar(sig, filterFreq, filterRes)
```

Each stage output (0/1) maps to: pitch (quantized or continuous), gate on/off, timbral parameter (filter cutoff, waveshape)

**Clock structure:** Independent Tasks per register. Each `stepShiftRegister` call: shift contents by 1, apply patches and logic ops, update voice parameters, trigger SynthDef gate.

**State management:** Patch matrix must track all connections. Evaluation order prevents infinite loops (one-sample delay for feedback). Save/load patch configurations via params.

## OSC command surface (Lua → SC)

- `/dk/set_freq [voice, freq]`
- `/dk/set_gate [voice, gate]`
- `/dk/set_bpm [value]`
- `/dk/set_division [voice, division]`
- `/dk/add_patch [src_reg, src_stage, dst_reg, dst_stage, logic_op]`
- `/dk/clear_patches`

## Reference scripts

- **nmMelodyMagic** — shift register pattern generation and clock infrastructure
- **o-o-o** — virtual patch interface paradigm on Grid

## Next actions

- [ ] Complete SC engine `makeVoice` method (Synth creation, server sync)
- [ ] Complete `stepShiftRegister` with patch evaluation and logic op application
- [ ] Test basic dual-oscillator playback before adding patching
- [ ] Build Grid 128 layout in Lua
- [ ] Implement patch workflow (hold output → highlight destinations → connect)
- [ ] Add save/load for patch states

*Domain: [[00_Signals Hub]]*
