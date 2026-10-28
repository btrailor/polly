---
title: "BEES Mixer App for Aleph Grid 128"
created: 2026-04-30
updated: 2026-04-30
domain: signals
stage: project
maturity: sprouting
status: active
tags:
  - aleph
  - bees
  - grid-128
  - live-rig
  - mixer
  - monome
aliases:
  - "Aleph BEES mixer"
  - "Grid 128 mixer app"
---

# BEES Mixer App for Aleph Grid 128

*A custom BEES application that turns the Aleph into a 4-channel performance mixer with scene recall, mute/solo, pan, and routing matrix — controlled via Grid 128.*

## Goal

Build a working BEES mixer app that handles the core mixing duties in the [[Use Aleph as Performance Mixer Core with Octatrack or Digitakt as Submixer]] rig architecture. The app makes Aleph's 4 inputs into a live-performance-capable mixing surface, eliminating the need for a separate hardware mixer.

## Grid 128 Layout (16×8)

```
COLUMNS 1-4: Channel 1 | COLUMNS 5-8: Channel 2 | COLUMNS 9-12: Channel 3 | COLUMNS 13-16: Channel 4

Within each 4-column channel:
  Row 1:     [MUTE] [SOLO] [FX SEND] [ROUTE SELECT]
  Rows 2-7:  Vertical fader (6 LED steps, brightness = level)
  Row 8:     Pan [<<] [<] [>] [>>]

Alternative bottom section (mode toggle):
  Row 7: [M1][M2][M3][M4] [S1][S2][S3][S4] [Scene 1][Scene 2][Scene 3][Scene 4]
  Row 8: [Pan controls per ch ×4]           [XFADE] [MASTER] [ROUTE] [FX]
```

## Routing matrix page (press ROUTE button)

```
     OUT1  OUT2  OUT3  OUT4
IN1  [ ]   [ ]   [ ]   [ ]
IN2  [ ]   [ ]   [ ]   [ ]
IN3  [ ]   [ ]   [ ]   [ ]
IN4  [ ]   [ ]   [ ]   [ ]
Lit = active routing. Press to toggle.
```

## LED states

| State | Meaning |
|-------|---------|
| Off | Inactive |
| Dim | Available, unselected |
| Medium | Active/selected |
| Bright | Active + being touched |
| Slow pulse | Scene active |
| Fast pulse | Crossfade in progress |

## BEES DSP architecture

```
[adc 0-3] → [MIX 1-4] → [PAN 1-4] → [SW 1-4] → [ROUTE MATRIX] → [MASTER] → [dac 0-3]
              ↑                         ↑
          Level control             Mute switches
```

**Key modules:** `MIX`, `PAN`, `SPLIT`, `SW`, `BIGNUM` (scene storage), `ACCUM` (crossfade interpolation), `METRO` (crossfade timing), `GATE`/`THRESH` (button hold), `TIMER`

## Scene system

- 8 scene slots (4 accessible directly, 4 via SHIFT+Scene 1-4)
- Each scene stores: 4 levels, 4 pan positions, 4 mutes, routing matrix state, master level, FX send amounts
- Single press: instant recall
- Hold + press: save current state to scene
- Hold Scene A + press Scene B: crossfade between scenes

## Development roadmap

**Phase 1 — Core Mixer (MVP)**
- [ ] 4 vertical faders with LED feedback
- [ ] Level control 0-100%
- [ ] Simple stereo output (all inputs → main L/R)
- [ ] Mute per channel
- Test: clean audio through with no artifacts

**Phase 2 — Scene System**
- [ ] 4 scene slots with save/recall
- [ ] Scene LED indicators
- Test: instant recall without clicks/pops

**Phase 3 — Routing**
- [ ] Routing matrix page
- [ ] Flexible output assignment
- [ ] Visual routing state feedback
- Test: route Input 1 to Output 3-4 cleanly

**Phase 4 — Polish**
- [ ] Scene crossfade
- [ ] Pan controls
- [ ] Solo functionality
- [ ] Effect sends (DSP budget permitting)

## Starting points in BEES ecosystem

- Study `STEP` app (has Grid fader concepts)
- Study `LEVELS` or similar mixing modules in existing apps
- Build audio path first (no Grid), then add visualization, then add Grid control
- Test each feature in isolation before integrating

## Context

This is simultaneously a practical tool and a deepening of [[Two Tangles]]-style instrument-building practice. Unlike Two Tangles (generative), this is utilitarian — but the BEES mastery gained transfers.

*Domain: [[00_Signals Hub]]*
