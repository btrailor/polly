# Aleph BEES — Prioritized Roadmap

**Created:** 2026-08-04
**Synthesizes:** `.context/STATE.md` (Aug 3), `.context/repo-analysis.md` (Aug 4), existing 4-phase development pathway

---

## Current Status

Firmware is at v0.8.3 on the `develop` branch (synced with `main`). All 12 scenes from `scenes-0.7.1/` have been converted to 0.8.x format and verified on hardware (stepwaves and life fully tested; 10 scenes structurally validated but not yet hardware-tested). A critical dynamic network params overflow bug in `net.c` was fixed (commit `2e3189f8`), bumping `INITIAL_PARAMS_SIZE` from 64 to 128 and adding a capacity check in `net_add_param()`. Phase 0 (toolchain setup) and Phase 1 core optimizations (O(1) network lookup, dynamic graphics buffers, fixed-point math) from the existing roadmap are complete. The project is now at the boundary between Phase 1 completion and Phase 2 initiation, with significant repository cleanup and documentation debt blocking forward progress.

---

## Completed Work

- **Phase 0 — Toolchain establishment** (Nov 2025): AVR32 GCC 4.4.7 toolchain built, Blackfin ADI 2014R1-RC2 deployed, dual-container Docker setup working
- **0.8.x discovery and strategy pivot** (Nov 2025): Identified community work (boqs et al, 2014–2018) as the real baseline; revised plan from "rebuild" to "complete and polish"
- **Phase 1 — Network performance** (Nov 2025): O(n)→O(1) operator lookup via `net_optimization.c/h`
- **Phase 1 — Graphics memory** (Nov 2025): Dynamic allocation for BIGNUM/BARS8 operators (88% memory reduction for inactive ops)
- **Phase 1 — Fixed-point math** (Nov 2025): Modulus elimination in `libavr32/src/fix.c`, 1031 correctness tests pass
- **Phase 1 — Critical FIXME resolution** (Nov 2025): All 7 critical Phase 1 FIXMEs resolved
- **CDC integration** (Nov 2025): Transport abstraction layer for modern monome grids (FTDI + CDC), zero breaking changes
- **Dynamic network feature**: `malloc`-backed arrays for ops/ins/outs/params with auto-expansion (`DYNAMIC_NETWORK_ENABLED` in `config.mk`)
- **Scene conversion** (Aug 2026): All 12 scenes converted from 0.7.1→0.8.x format, operator state sizes expanded, dummy output slots inserted for 6 operators
- **net.c overflow fix** (Aug 2026, commit `2e3189f8`): Capacity check + `INITIAL_PARAMS_SIZE` bumped to 128 — root cause of scene load corruption
- **Repository consolidation**: Two-branch model (main + develop) documented in `GIT_STRATEGY.md`, `BUILD.md` consolidated build guide

---

## Immediate Priorities (next 1–2 weeks)

1. **Hardware-test remaining 10 scenes** — Load each untested scene on the Aleph and verify operators, connections, grid, audio. This is the gating item for merging develop→main and tagging a release.
2. **Monitor second-scene lockup** — Loading stepwaves after life caused a one-time lockup requiring reflash. If it recurs, capture serial output during the transition. Likely related to DSP/SPI state transitions when the same module is already loaded.
3. **Repository cleanup pass** — Remove ~119MB of stale branch checkouts, stale debug logs, tracked-but-gitignored scripts, and old build artifacts (see Repository Cleanup Checklist below). Low effort, high clarity impact.
4. **Fix README references to non-existent files** — `build-bees.sh`, `build-dev.sh`, `check-build-env.sh`, `BUILD_SYSTEM_README.md`, `ALEPH_SDCARD_BUNDLER.md`, `bundle-sdcard.sh` are referenced but don't exist. Either restore or remove references.
5. **Resolve submodule branch mismatch** — `.gitmodules` says `branch = main` but libavr32 is pinned at `162b653` on `aleph-develop-substrate`. Update `.gitmodules` to `branch = aleph-develop-substrate` or re-pin to a `main` commit.

---

## Short-term Goals (next 1–2 months)

1. **Write 0.8.x CHANGELOG entry** — The CHANGELOG stops at 0.7.1. Four years of community work and all of Brett's 2025–2026 work are undocumented. Cover dynamic memory (#267), CV fixes (#294), preset stability, lines improvements, Phase 1 optimizations, scene conversion, CDC integration.
2. **Address op_gate pickle mismatch** — 0.7.1 has 0 pickle bytes, 0.8.x expects 6. Not blocking (no test scene uses gate), but should be fixed for migration completeness.
3. **Triage and resolve high-priority upstream issues** — Focus on DSP bugs that affect real-world usage (see Open Issues Triage below).
4. **Tag v0.8.4 release** — Once all 12 scenes pass hardware testing and the CHANGELOG is updated, tag a proper release. This makes the current state official and provides a stable reference point.
5. **Consolidate operator documentation** — Currently spread across `README-OP-DOCUMENTATION.md` (26KB), `README-OP-GUIDE.txt` (2KB), `docs/ops.md` (16KB), `docs/guide.txt`. Merge into a single comprehensive operator reference.
6. **Resolve `~/aleph-repo` vs `~/aleph-monome` redundancy** — Determine if `~/aleph-repo` has unique work. If not, delete and keep only `~/aleph-monome` as the upstream reference.

---

## Medium-term Goals (next 3–6 months)

These map to the existing roadmap's **Phase 2 (Feature Completion, v0.9)** — still valid but needs timeline adjustment since the original target was July–August 2026:

1. **Beekeep editor decision and implementation** — The beekeep development plan proposes three approaches (fix GTK, complete JUCE, or web-based). Brett needs to decide. This is the single biggest Phase 2 deliverable and has 8–12 weeks of estimated work.
2. **Complete operator documentation with examples** — 76+ operators need full documentation. Phase 2 success criteria: "All operators fully documented with examples."
3. **Operator testing framework** — Automated validation for operator behavior. Phase 2 success criteria: "95% test coverage for all operator implementations."
4. **Serial protocol stabilization** (upstream #273) — Make BEES serial protocol less crash-prone. Update `host-serial-protocol.org` which is acknowledged as out of date.
5. **SD card formatting guide** (upstream #314) — Document SD card formatting details for reliable operation.
6. **CI/CD pipeline** — Set up GitHub Actions for automated Docker-based builds. No CI exists currently despite historical mentions.
7. **CONTRIBUTING.md and issue templates** — Add `.github/` directory with contribution guide and issue templates. Enable issues on btrailor/aleph or create local issue tracker.

**Assessment of existing Phase 2:** Still valid. The operator documentation, beekeep editor, and testing framework goals are unchanged. The timeline needs revision — original target was months 3–4 (March–April 2026 from Nov 2025 start); realistic target is now Sept–Oct 2026.

---

## Long-term Vision (1.0 release)

Maps to existing roadmap **Phase 3 (Performance and Polish, v1.0-rc)** and **Phase 4 (Release and Community, v1.0)**:

1. **DSP performance audit and optimization** — Profile all critical code paths, implement adaptive performance scaling, optimize AVR32↔Blackfin IPC. Includes the buffer circular indexing and interpolation optimizations identified during Phase 1 but deferred.
2. **72-hour stability testing** — Continuous operation without performance degradation. This is the hard gate for 1.0-rc.
3. **Community release infrastructure** — Beta testing program, support forum presence, patch library. The existing Phase 4 vision is sound.
4. **Formal 1.0 release** — Official binaries, comprehensive documentation, long-term maintenance plan.

**Assessment of existing Phases 3–4:** Largely valid. The performance optimization items (buffer circular indexing, interpolation, power-of-2 modulus detection) are still relevant and were explicitly deferred from Phase 1. The community infrastructure items are aspirational but reasonable. Timeline was months 5–8 from Nov 2025 (April–July 2026); realistic target is now Dec 2026 – March 2027.

**Revised timeline estimate:**

```
Aug 2026:  Scene testing complete, repo cleanup, v0.8.4 tagged
Sep 2026:  CHANGELOG, operator docs consolidated, Phase 2 begins
Oct 2026:  Beekeep decision and implementation starts
Dec 2026:  Phase 2 complete (operator docs, testing framework)
Jan 2027:  Phase 3 — Performance audit and optimization
Mar 2027:  Phase 3 complete, 1.0-rc tagged
Apr 2027:  Phase 4 — Stability testing, community infrastructure
Jun 2027:  BEES 1.0 release
```

---

## Open Issues Triage

Upstream monome/aleph issues (15 open). Prioritized by relevance to Brett's work and real-world impact:

| Issue # | Title | Priority | Action |
|--------|-------|----------|--------|
| #294 | CV output glitches | ✅ Resolved | Already fixed in 0.8.x. Verify on hardware during scene testing. Close with comment if confirmed. |
| #303 | Release 0.8.0 firmware | High | Tag v0.8.4 release (supersedes this — 0.8.0 was never officially released, we're going straight to a tagged 0.8.x). |
| #315 | Lines module crashes when loop < delay | High | Reproduce on hardware. If still present, fix in `modules/lines/`. Block for v0.9. |
| #304 | Lines write head clicks & pops | Medium | Partially fixed in 0.8.x. Verify during scene testing. Close if resolved. |
| #302 | globalTimescale random bangs | Medium | Reproduce. If present, debug `dsp/` timescale handling. Monitor during scene testing. |
| #300 | Lines unused slew params & stuck states | Medium | Reproduce. Clean up unused params in lines module. |
| #273 | Serial protocol crash-prone | Medium | Phase 2 work. Stabilize serial protocol, update `host-serial-protocol.org`. |
| #314 | SD card formatting details | Medium | Document SD card formatting requirements. Add to BUILD.md or new guide. |
| #281 | BEES pages UI enhancements | Low | Phase 2/3. Review UI enhancement list, prioritize after beekeep decision. |
| #292 | Optimization flags | Low | Review compiler optimization flags for both AVR32 and Blackfin builds. |
| #271 | SVF topology review | Low | DSP optimization. Phase 3. |
| #269 | Waves tuning quantization | Low | Fixed-point math improvement. Phase 3. |
| #278 | BEES MAGINC operator | Low | Feature request. Evaluate for Phase 2 operator completion. |
| #276 | PD op emulator & patch editor | Low | Feature request. Long-term, post-1.0. |
| #270 | Aleph-serial → OSC bridge in C | Low | Feature request. Long-term, post-1.0. |

---

## Repository Cleanup Checklist

- [ ] Delete stale repo-root files: `aleph-debug.log`, `aleph_debug_000057.log`, `build_output.log`, `amp` (0-byte)
- [ ] Remove tracked-but-gitignored scripts: `check_scene_version.py`, `parse_scene.py`, `scan_scene.py`, `cleanup-duplicates.sh`
- [ ] Remove legacy branch checkouts (~119MB): `develop/`, `dev/`, `beekeep-m1/`, `bees-1.0-dev-v0.8/`, `cdc-dev/`, `cdc-support-clean/` (all archived as tags)
- [ ] Clean stale build artifacts in `apps/bees/`: `aleph-bees-0.7.1-dbg.hex`, `aleph-bees-0.8.1-dbg.hex`, `aleph-bees-monomeLedBuffer-fix.hex`
- [ ] Remove FUSE artifact: `apps/bees/src/.fuse_hidden000022de00000003`
- [ ] Remove macOS duplicate files (" 2" suffix) in `development/malloc_optimization/` and `development/optimization/`
- [ ] Fix `.gitmodules` submodule branch: change `main` → `aleph-develop-substrate` (or re-pin to a `main` commit)
- [ ] Update README.md: remove references to non-existent files (`build-bees.sh`, `build-dev.sh`, `check-build-env.sh`, `BUILD_SYSTEM_README.md`, `ALEPH_SDCARD_BUNDLER.md`, `bundle-sdcard.sh`)
- [ ] Run `make clean` in `apps/bees/` to clear `.o`/`.d` build artifacts
- [ ] Resolve `~/aleph-repo` vs `~/aleph-monome` redundancy (check for unique work, delete if redundant)
- [ ] Archive or delete `cdc-grid-on-0.8.1` branch (WIP, likely superseded by CDC in develop)
- [ ] Archive or delete `diag-0.7.1-scene-dump` branch (diagnostic, no longer needed)

---

## Documentation Debt

- [ ] **CHANGELOG**: Write 0.8.x entry covering community work (2014–2018) and Brett's work (2025–2026). Currently stops at 0.7.1.
- [ ] **Operator reference**: Consolidate `README-OP-DOCUMENTATION.md`, `README-OP-GUIDE.txt`, `docs/ops.md`, `docs/guide.txt` into a single comprehensive manual.
- [ ] **Serial protocol doc**: `host-serial-protocol.org` is self-described as "somewhat out of date." Update or archive.
- [ ] **CONTRIBUTING.md**: Create at repo root. No contributor guide exists.
- [ ] **Issue templates**: Create `.github/` directory with issue/PR templates.
- [ ] **CI/CD**: Add GitHub Actions workflow for Docker-based builds.
- [ ] **Building guide stub**: `development/docs/building/BUILDING_BEES_GUIDE.md` is 384 bytes — expand or remove reference.
- [ ] **Planning documents refresh**: Update `aleph-bees-1.0-development-pathway.md` to reflect Aug 2026 status. Mark Phase 1 ✅ complete, revise Phase 2–4 timelines, resolve beekeep approach decision.

---

## Decision Points

1. **Beekeep editor approach** — Fix GTK, complete JUCE, or build web-based? This is the single biggest Phase 2 decision and blocks ~8–12 weeks of work. The `beekeep-development-plan.md` lays out three options but doesn't settle on one.

2. **Issue tracking location** — Enable issues on btrailor/aleph (currently disabled), or maintain a local issue tracker in `development/docs/planning/known-issues.md`? Upstream monome/aleph has 15 open issues that are relevant but can't be closed from a fork.

3. **Release versioning** — Tag the current state as v0.8.4, or go straight to v0.9? The upstream #303 asks for a 0.8.0 release that never happened. Brett's work substantially exceeds what 0.8.0 was meant to be.

4. **Submodule strategy** — Keep libavr32 pinned to `aleph-develop-substrate` branch (update `.gitmodules`), or re-pin to a `main` commit? The current mismatch means `git submodule update --remote` would pull the wrong branch.

5. **Scope of 1.0** — Is beekeep a 1.0 blocker, or can 1.0 ship with the firmware alone and beekeep follows as 1.1? The existing roadmap treats beekeep as Phase 2 (pre-1.0), but the timeline is already slipped by 2+ months.

6. **Teletype port** — The update summary mentions a parallel Teletype port starting at month 5. Is this still in scope, or deferred to post-1.0?

7. **Community engagement** — The update summary's "contact boqs" and "reach out to 0.8.x user community" items are marked ✅ but it's unclear if contact was actually made. Determine current community engagement status before planning Phase 4.

---

## Existing Roadmap Phase Assessment Summary

| Phase | Original Timeline | Status | Assessment |
|-------|-------------------|--------|------------|
| Phase 0 | Month 0 (Nov 2025) | ✅ Complete | Valid — toolchain setup done |
| Phase 1 | Months 1–2 (Dec 2025–Jan 2026) | ✅ Complete | Valid — all 7 critical FIXMEs resolved, core optimizations done. Scene conversion and net.c fix were additional work beyond original scope. |
| Phase 2 | Months 3–4 (Feb–Mar 2026) | ⏳ Not started | **Needs timeline revision.** Goals (operator docs, beekeep, testing framework) are still valid. Realistic start: Sep 2026. |
| Phase 3 | Months 5–6 (Apr–May 2026) | ⏳ Not started | **Valid but delayed.** Performance optimization items (buffer indexing, interpolation, power-of-2 modulus) are still relevant. Realistic: Jan 2027. |
| Phase 4 | Months 7–8 (Jun–Jul 2026) | ⏳ Not started | **Valid but aspirational.** Community infrastructure depends on engagement. Realistic: Apr 2027. |

**Bottom line:** The 4-phase structure is sound. The phases, dependencies, and success criteria are all still correct. The timeline has slipped ~4 months from the original Nov 2025 start estimate, driven by the depth of Phase 1 work (scene conversion, CDC integration, net.c fix were beyond the original scope). Revised 1.0 target: mid-2027.