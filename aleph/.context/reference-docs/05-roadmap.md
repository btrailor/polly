# Aleph Long-Term Strategy (reconciled roadmap)

This reorganizes the existing planning corpus (`../planning/aleph-bees-1.0-development-pathway.md`, `bees-0.8-analysis.md`, `beekeep-development-plan.md`, the scene-migration and CDC docs) around what the 2026-07 audit established. It supersedes sequencing in those docs where they conflict; it does not replace their detail.

## Where the plan and reality diverged

The existing pathway doc treats CDC integration, FIXME resolution, and performance work as ✅ COMPLETED on a stable 0.8.x foundation. The audit shows the foundation itself is the open problem: neither main nor develop builds from a fresh clone (stale/dangling submodule pins), develop carries an unverifiable HAL, the repo fights iCloud, and the flagship regression (grid scenes) is a scene-format boundary that no amount of CDC or performance work will fix. The revised strategy: **stop adding features to an unreproducible substrate; make the substrate boring first.** This is also the infinite-game read: the goal isn't shipping v1.0 as an endpoint, it's making the aleph *continuable* — by you, your agents, and anyone who picks it up after monome didn't.

## Phase A — Boring substrate (do before everything; ~1–2 focused sessions)

1. Move canonical repos out of iCloud; purge committed `" 2.*"` / `.bak` / build artifacts; gitignore hardening. (audit §2c, §5)
2. Rescue the submodule pins: push local libavr32 state, re-pin develop; re-pin main/cdc-support-clean to `4389790`; dedupe `aleph_avr32_src.mk`. (audit §2a/2b/2d)
3. **Prove it**: scratch-clone → Docker build → flash, for main and develop. Write the one true build doc from that run (collapse BUILDING_BEES_GUIDE / GETTING_STARTED duplicates).
4. Tag the archaeology: `archive/cdc-transport-poc`, `archive/cdc-support-clean`, etc.; land on the two-branch model GIT_STRATEGY.md already prescribes.
5. Strip debug prints from param/poll hot paths behind a `DEBUG_SCENE` flag. (bug doc, mechanism C)

Exit criteria: any agent, on any machine, can produce a flashable develop build from GitHub alone.

## Phase B — The scene boundary (the actual bug; 1–2 weeks of sessions)

1. Run the disambiguation experiments (bug doc §4) — the fresh-scene test first.
2. Land the beesVersion gate in `scene_read_buf` (refuse + message, never scramble).
3. Regenerate personal grid scenes on 0.8.3 to unblock playing.
4. Build the offline scene converter (desktop-side, on the beekeep/bfin_sim code where tolerant parsing already exists), using `../scene-migration/` mappings. On-device migration is a non-goal.
5. Contribute the version gate + converter upstream (PR to monome/aleph dev). Even if merge is slow, the PR documents the format publicly.

Exit criteria: old scenes either convert cleanly or fail loudly; grid scenes load storm-free on develop.

## Phase C — One CDC, monome's CDC (the strategic simplification; ~2–4 weeks)

Retire both fork CDC implementations in favor of **modern monome/libavr32 main** (official CDC: fn-pointer dispatch, grid-size query, arc support) + an aleph port:
1. Bring `conf/aleph` up against current libavr32 main; bisect the 2017→current HAL gap on aleph hardware in controlled steps (this is the risky part the fork skipped — timers/USB/monome internals; budget real hardware time).
2. Keep the aleph-side pattern from `2dbe1408` (event handlers, poll seam) — it was well done.
3. Fix the hardcoded-128-grid deviation for free (upstream queries size); gain CDC arc support for free.
4. Upstream `conf/aleph` to monome/libavr32 — this is the single highest-leverage contribution: it puts aleph back inside monome's maintained HAL, so teletype/ansible-era fixes flow to aleph forever after.

Exit criteria: develop builds against an unmodified monome/libavr32 main (or a minimal, PR'd delta); grids old and new work; fork libavr32 archived.

## Phase D — v0.9: features on solid ground

Now the existing pathway doc's Phase 2 content applies, in this priority order given your goals:
1. **Beekeep on Apple Silicon** (existing plan doc; the M1 fixes are already the most defensively-coded work in the fork) — the desktop editor is also the scene-converter host and the on-ramp for other users.
2. Operator work: finish the stubbed WW/kria inputs upstream left dangling (`0f26fd30`, `1bfce8da`) — you now own the scene-compat consequences knowingly, with the version gate as the safety net.
3. FIXME catalog triage (`../planning/critical-fixme-comments-catalog.md`) — but only items in subsystems you're touching anyway.
4. Event-loop hardening: queue-depth telemetry, param-rate limiting on recall, panic-to-clean-boot. (bug doc §5.6)

## Phase E — v1.0 and the aspirational horizon

From the pathway doc's Phases 3–4 plus your stated aspirations, filtered through the audit:
- v1.0 = the boring substrate promise made public: reproducible builds, scene versioning + converter, modern grid/arc support, beekeep desktop, docs. That's a release worth the name even with zero new synthesis features.
- Post-1.0 explorations (keep as explorations, not commitments): teletype-op port, audio FX routing, block-processing lib maturation (`bfin_lib_block` is genuinely interesting and half-built upstream), serial-protocol-driven live-coding (the picolisp/lisp harness lineage is a gift for a monome-ecosystem performer).
- Community: the upstream repo is dormant, not dead (issues #267, #294 history shows boqs/rick-monster/catfact eras). Position the fork as the continuation: CHANGELOG discipline, tagged releases, and PRs upstream even if unmerged. The GitHub issue tracker should be mined and mapped to phases in a working session with network access to api.github.com (unavailable in the session that wrote this doc — flagged as follow-up).

## Standing decision rules

1. Substrate before features; reproducibility is the feature.
2. Formats get versions and gates before they get changes.
3. Prefer converging on monome-maintained code over maintaining parallels; upstream every generalizable delta.
4. Instrument in branches, never in baselines.
5. Every session ends with: does a fresh clone still build? do the test scenes still load?
