# Aleph Reference Docs — Agent Entry Point

**Generated**: 2026-07-04, from direct analysis of monome/aleph, btrailor/aleph, btrailor/libavr32, monome/libavr32 git histories and source.
**Purpose**: canonical ground-truth reference for agents working on this project. Read this file first. Every SHA below was verified against the live repos on the generation date.

## The documents

| File | What it answers |
|---|---|
| `01-upstream-architecture-map.md` | How aleph works: processors, boot, events, timers, USB/monome stack, BEES network, params, scenes, DSP protocol. Covers both master (0.7.1) and dev (0.8.1) layouts. |
| `02-master-dev-diff.md` | What changed between upstream master and dev, organized by subsystem. The porting-hazard checklist for moving anything between 0.7.x and 0.8.x. |
| `03-fork-audit.md` | What btrailor/aleph and btrailor/libavr32 branches ACTUALLY contain (vs. what we believed), CDC implementation comparison against monome standards, reproducibility failures, hygiene issues. |
| `04-grid-scene-bug-analysis.md` | Diagnosis of the grid-scene "infinite param loop" on the develop branch: mechanisms ranked by likelihood, disambiguation experiments, fix strategy. |
| `05-roadmap.md` | Long-term strategy synthesis: sequencing from stabilization to v1.0, reconciled with the existing planning docs. |

## Repo / branch cheat sheet (verified 2026-07-04)

### upstream: monome/aleph
- `master` = **bees 0.7.1**, HEAD `656636c7` ("Merge branch 'dev'"). Uses embedded `avr32_lib/` — **no libavr32 submodule**. This is the last official release lineage.
- `dev` = **bees 0.8.1**, HEAD `2275cd49` (default branch). 864 commits ahead of master. Uses `libavr32` submodule **pinned to `a1376d63`** (monome/libavr32, Nov 2017 — pre-CDC by years).
- Scene compatibility between the two was **deliberately broken**; upstream segregated old scenes into `utils/release/scenes-0.7.1/` (`1f843166` "don't include incompatible scenes in the new build").

### fork: btrailor/aleph
- `main` = **bees 0.8.3**, NOT 0.7.1+CDC. It contains upstream dev HEAD in full (merged at `828d0d5d`). Pins libavr32 `f4643808` — that pin lacks `monome_transport.c`, and the dev merge **reverted the poll callback to `ftdi_read()`**: main as committed neither builds cleanly nor reads CDC grids.
- `develop` = upstream dev HEAD + 63 commits (CDC merge `6ac949b2`, scene-convert stub, param debug logging `6e2c7334`). bees 0.8.3. Pins libavr32 `02469a2` — **dangling commit, unfetchable from GitHub; branch is not reproducible from a fresh clone**.
- `cdc-support-clean` / `cdc-dev` = the actual "working CDC" lineage. Base: `bee18b7f` ("Establish clean development baseline") → **bees 0.7.2**, which sits on `3598c16d` (a non-upstream commit) on top of dev-lineage `ecf1b324` — i.e. **upstream dev minus its last ~129 commits**, not master/0.7.1. Its poll callback calls `monome_read_transport()`, a symbol defined in **no pushed libavr32 commit** — the verified-working build used never-pushed local submodule state.
- `bees-1.0-dev-v0.8`, `beekeep-m1` = beekeep/M1 work; merged into main.

### fork: btrailor/libavr32 (vs. monome/libavr32)
- `main` = mirror of upstream (2 commits behind upstream main, which now has **official CDC support** including cdc arc, grid-size query).
- `cdc-transport` = 22 commits on `0ff60de` (upstream, May 2021): parallel transport-abstraction CDC implementation, heavy debug prints, hardcoded 128-grid assumption (`c700eba`). HEAD `4389790` introduces `monome_transport.c`.
- `aleph-cdc-compat` = 4 commits on `0ff60de`: port of upstream's official function-pointer CDC dispatch. HEAD `9d3043b`. Does NOT contain `monome_transport.c`.

### local working copy (this iCloud folder)
- bees 0.8.3, `app_timers.c` calls `monome_transport_read()`, libavr32 working tree contains `monome_transport.c` **plus iCloud conflict duplicates (`monome_transport 2.c` etc.)**. `.git` not visible to sandbox tooling. The local machine is the only place the develop build state fully exists — see audit §reproducibility before doing anything destructive here.

## Rules of thumb for agents

1. **Never trust branch names in this project** — verify with `git merge-base`, `version.mk`, and the submodule pin before reasoning about a branch.
2. Scene files are raw pickled structs with **no version gating** (`scene.c` reads beesVersion but never checks it). Any change to an op's numInputs/numOutputs/pickle size breaks every existing scene silently. Check `02-master-dev-diff.md` §scene-compat before touching ops.
3. libavr32 pins are load-bearing. aleph's dev branch was built against a 2017 libavr32; modern libavr32 main has 8+ years of teletype/ansible-driven drift. Mixing lineages is the project's chief source of mystery bugs.
4. `print_dbg` is a blocking UART write. Instrumentation in per-param or per-poll paths changes timing enough to matter. See `04-grid-scene-bug-analysis.md` §mechanism-C.
5. The existing human-authored docs live in the sibling directories (`../planning/`, `../scene-migration/`, `../cdc-implementation/`, etc.). They are narratively useful but some claims are stale; where they conflict with these reference docs, the reference docs (verified against git) win.
