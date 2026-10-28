---
title: "Aleph BEES 1.0"
created: 2026-04-30
updated: 2026-04-30
domain: signals
stage: project
maturity: sprouting
status: active
tags:
  - aleph
  - bees
  - monome
  - development
  - embedded
  - c
  - beekeep
aliases:
  - "BEES 1.0"
  - "monome aleph development"
---

# Aleph BEES 1.0

*Picking up the monome Aleph BEES project where community contributors left it. Goal: stable, documented v1.0 release. The Aleph is an ARM-based embedded DSP/controller platform. BEES is its modular patcher firmware. The project has significant community history and an existing 0.8.x branch that resolves several key issues.*

## Context

The monome Aleph repository (github.com/monome/aleph) is active but not actively maintained by its original authors. BEES 0.8.x solves several issues the earlier versions had (memory management, CV precision, preset system). The goal is to build on 0.8.x, not start from scratch.

## Development timeline (from GitHub analysis)

**Phase 0 — Environment verification (Month 0)**
- Verify 0.8.x builds cleanly on current toolchain
- Confirm target hardware (which Aleph revision)
- Document build environment

**Phase 1 — Stabilization (Months 1-2)**
- Audit and fix open issues in 0.8.x
- Establish test procedures
- Improve error handling and stability

**Phase 2 — Architecture + Beekeep M1 fix (Months 3-4)**
- Resolve architectural limitations identified in 0.8.x
- **Beekeep M1 Mac support** (see below — high priority, parallel work)

**Phase 3 — Polish (Months 5-6)**
- Documentation
- Start Teletype port (long-term goal)

**Phase 4 — Testing and release (Months 7-8)**
- Community testing
- Final stabilization

**BEES 1.0 release: Month 9**

## Beekeep M1 Mac support (Phase 2, high priority)

Beekeep is the graphical scene editor for Aleph patches. Currently broken on M1/M2/M3 Macs — last working build was 2014 (Intel only). Without Beekeep, patch editing requires tedious hardware-only navigation. This is a blocker for efficient development iteration.

**Recommended approach: Fix GTK version (4 weeks)**
- Build GTK+3 for ARM64 (Apple Silicon)
- Fix known bugs (destroy handler segfault, file dialog issues)
- Create proper .app bundle
- Target: native ARM64 binary + universal binary (Intel + ARM)

**Alternatives (slower):**
- Complete JUCE version (10 weeks, GUI incomplete)
- Web-based editor (12 weeks, different skill set)

## Longer-term goals

- **Teletype port** (Months 9-12): Port Teletype scripting language to Aleph — enables text-based scripting alongside BEES modular patching
- **Audio FX system** (Year 2): More sophisticated effects processing

## Output documents (from development roadmap session)

All in outputs directory:
- `aleph-bees-1.0-development-pathway.md` — main roadmap
- `bees-0.8-analysis.md` — what 0.8.x solved
- `quick-start-guide.md` — Phase 0 week-by-week tasks
- `beekeep-development-plan.md` — standalone Beekeep M1 plan
- `README.md` — navigation guide

## Connection to other work

The [[BEES Mixer App for Aleph Grid 128]] project is a BEES app that would run on a stable 1.0 firmware — making that project dependent on this one. The BEES development deepens Aleph mastery and produces tools for the live rig architecture described in [[Use Aleph as Performance Mixer Core with Octatrack or Digitakt as Submixer]].

## Next actions

- [ ] Set up ARM cross-compilation toolchain
- [ ] Build BEES 0.8.x to confirm baseline
- [ ] Read through open GitHub issues
- [ ] Begin Phase 0 environment verification

*Domain: [[00_Signals Hub]]*
