---
title: "Ciat-Lonbarde Essential IC and Component Reference for Eurorack Builds"
created: 2026-04-30
updated: 2026-04-30
domain: signals
stage: knowledge
tags:
  - ciat-lonbarde
  - eurorack
  - components
  - cd4000
  - ic
  - reference
  - hardware
aliases:
  - "Ciat IC sourcing list"
  - "CD4000 component reference"
---

# Ciat-Lonbarde Essential IC and Component Reference for Eurorack Builds

*Core ICs and passive components for building Ciat-Lonbarde-inspired Eurorack modules on the Otto DIY system. The CD4000 series is the backbone — CMOS logic running as oscillators, sequencers, mixers, and switches simultaneously.*

## CD4000 Series (CMOS Logic — the Ciat backbone)

| IC | Function | Primary uses |
|----|----------|-------------|
| **CD4093** | Quad Schmitt NAND | Relaxation oscillators, trigger conditioning, clock generation |
| **CD4046** | Phase-locked loop | Tracking oscillators, frequency multiplication/division |
| **CD4070** | Quad XOR | Ring modulation, logic mixing, chaotic behavior |
| **CD4040** | 12-stage ripple counter | Sub-oscillators, rhythm generation, pitch division |
| **CD4051/4052/4053** | Analog mux/demux | Sequential switching, sample-hold matrices, audio routing |
| **CD4017** | Decade counter | Sequencing, rotating trigger distribution, polyrhythm |
| **CD4069** | Hex inverter | Simple oscillators, waveshaping, logic inversion |
| **CD4024** | 7-stage counter | Division, binary rhythm patterns |

**Sourcing note:** Order DIP package (through-hole), suffix BE or BE (standard). Mouser, Digi-Key, or AliExpress for bulk. Stock all of these as they cross-circuit.

## Operational amplifiers

| IC | Notes |
|----|-------|
| **TL072/TL074** | Dual/quad JFET — general mixing, buffering, scaling. Default choice. |
| **LM13700** | Dual OTA — voltage-controlled amplification, filtering, waveshaping. Used in Rolz-style filters. |
| **NE5532** | Low-noise dual — audio-path amplification where noise floor matters |

## Vactrols

- **VTL5C series** (VTL5C3 is standard) — slow, non-linear, hysteretic. Make things feel alive rather than responsive.
- **DIY vactrol:** LED + photoresistor (GL5528 or similar) in black heat-shrink tubing. Sonically similar to commercial, and buildable with common parts.

## Supporting components

| Component | Values to stock |
|-----------|----------------|
| Transistors (NPN/PNP) | 2N3904, 2N3906 — discrete mixing, level shifting |
| Signal diodes | 1N4148 — rectification, waveshaping |
| LEDs | 3mm, various colors — feedback paths, visual division indicators |

## Passives (stock these ranges)

**Resistors:** 1k–1M range. Focus on: 1k, 10k, 100k, 1M for audio/CV work.

**Capacitors:**
- Ceramic 100pF–1µF for oscillator timing
- Film 1nF–100nF for audio coupling (better stability than ceramic for audio)
- Electrolytic 1µF–100µF for power decoupling and slow modulation

**Potentiometers:**
- B10k (linear) for CV inputs
- B100k (linear) for audio level
- B1M for very slow oscillator tempo controls
- Audio-taper pots for timbre controls

## Design principles

The voltage-dependent behavior of CD4000 series is a feature, not a bug. Don't over-regulate power supplies — let rail sag slightly affect behavior. This is what creates the organic character of Ciat instruments.

Signal levels: CMOS outputs swing rail-to-rail (0-12V). For audio output, add DC-blocking cap (10µF) + 10k/10k voltage divider to center at 0V. For CV, raw CMOS levels are fine — Eurorack standard is 0-10V.

## Related

- [[Ciat-Lonbarde Eurorack Modules]] — project note with circuit designs
- [[Fnirsi Budget Oscilloscope Is Adequate for Audio-Rate CMOS Circuit Debugging]] — test equipment

*Domain: [[00_Signals Hub]]*
