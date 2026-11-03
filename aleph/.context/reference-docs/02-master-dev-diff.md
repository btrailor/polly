# Upstream Diff: master (0.7.1) ↔ dev (0.8.1)

Scope: `monome/aleph` `master` HEAD `656636c7` vs `dev` HEAD `2275cd49`. 864 commits, 2185 files changed. This document organizes the delta by subsystem so ports between the lineages can be checked against a hazard list instead of a raw diff. All SHAs verified.

**Orientation note**: master's HEAD is itself "Merge branch 'dev'" — master and dev share history up to `ecf1b324` ("fix cv output (ad5686) by disabling DMA4 autobuffer"). The 864 commits are dev's continuation after the 0.7.1 release point. There is no "clean 0.7.1 without dev ancestry" — 0.7.1 IS an early dev snapshot.

## 1. Platform layer: avr32_lib → libavr32 submodule

The single largest structural change. Master carries `avr32_lib/` in-tree; dev deletes it and vendors **monome/libavr32 @ `a1376d63`** (Nov 2017) as a submodule, moving aleph-specific boilerplate to `avr32/src/` and board config to `libavr32/conf/aleph/`.

Key commits: `9a354ef8` (add submodule) → `b4c6ddf0` (remove avr32_lib) → `b01c3ca5` (aleph boilerplate) → `9d1124f6` (new makefile includes) → `d426a0af`/`3761a7c2` (point at monome upstream) → `60c686f7` (avr32_boot uses libavr32) → `19efc656` (WDT sources hack) → `8d44edab` (re-disable WDT).

**Porting hazards**
- Identically-named files exist in both trees with diverged content (events.c, timers.c, monome.c, ftdi.c, usb stack). A 0.7.1-side change to `avr32_lib/src/monome.c` has no single corresponding file on dev — it maps to the submodule, which is SHARED with teletype/ansible and pinned to 2017.
- `4f09af86`/`f5fc22ee` fixed a software-timers bug in libavr32 that master's avr32_lib still has (or has differently).
- Makefile structure changed completely (`apps/aleph_avr32_src.mk` lists submodule sources explicitly). Adding a source file requires touching this list — nothing is globbed.
- Debug/optimization flags differ: dev switched to `-O2` (`342ec500`) and did size-driven cleanups (`6eb4e8b6`, `fe89d7d6` removed op_life_raw to reclaim flash!).

## 2. BEES network memory model

- PR #274 (`f03df5a9` merge, `edd822f5` core): op memory now allocated from big/small mempools instead of a linear pool; enables **arbitrary op insertion (`5fca75c8`) and deletion (`83727142`)** (master: append-only, delete-last-only).
- `2752576a` always zero op memory before init.
- `ee4da767` bigOps capped at 8 (bfin buffer alloc explosion guard).
- Follow-on preset fixes: `0117ff5a` (preset reshuffling on op insert/delete), `9b18642c`, `89fa6625` (preset param exclude not saved).

**Hazards**: any 0.7.1 code that assumes op order == creation order == memory order is invalid on dev. Beekeep/desktop builds share this code — the fork's "expand dynamic arrays before unpickling" fix (`7a397366`) exists precisely because of this change.

## 3. Operators

### New ops (dev only; class ids appended)
midi_clk (`9d3dd920`, reshuffled into old life_raw slot `ca765f2c` — **slot reuse**), midi program change (`96071eb3`), op_poly (`52523a01`), op_param (`6a4d17d4` lineage), op_mem0d/1d/2d/iter (`3ddfd299`…`75bd93b1`), op_kria (`cd9fb4d5` lineage), op_ww triggering fixes (`ad501dbb`), op_harry/tonality diamond (`2fcf32a4`), op_maginc (`be178212`), and late additions **op_ckdiv (`7df51227`), op_linlin (`e1defac0`), op_list4 (`05439585`)** with `ac386e32` fixing `NUM_USER_OP_TYPES`.

### Changed ops (the scene-format killers — see §7)
- `1e06d544` **add dummy outputs to all zero-output ops** (midi_out_*, op_screen, +8 more files).
- `0f26fd30` **op_ww numInputs 3 → 5** (cut & pattern stubs).
- `1bfce8da` **op_kria +1 input** (pattern-select stub).
- `85898cb6` op_metro reverted to smaller pickle "to break less scene compat" (after `f49f83e8` had grown it).
- `08e8c4d8` op_serial +2 output stubs.
- `fc0c7523` op_step pickles LED buffers; `d42aaa90` op_ww pickles state; `af9506e4` meadowphysics state; `96335e54`/`8522aeb1` kria scales pickled + re-init on recall.
- `581549ed` op_enc doesn't bang outputs when its input changes; `45461f3a` enc delta scaling.
- `4b8d139f` grid raw pickles LEDs.

### Grid/monome op infrastructure
- `57bb9559` improved grid focus functionality; `1fceab98` focus-steal-on-recall hack; `da836542`-class fixes continue in the fork.
- `d369f039` new x-y addressed grid & life ops; renames `07edc08b` (grid_raw→grid_classic), `1e4bd19c` (life→life_classic).
- `98015efe`/`4c8e8c59`/`f2e37667`/`e2cf5f6e` monome+midi poll timer cadence churn, landing at 1ms aggressive polling.

## 4. Parameters / scalers

- Param scaler system with baked lookup tables (`scaler_*.dat_le.inc` in firmware): amp/integrator/note/svf types; `1346bdd7` "do proper param scaling"; label scaler aka patchmatrix (`cd0cbef8`, `a6c9e85a`).
- `86631683`/`bc272195` param op bounds + ordering; `16080939` param 0 blocked bug.
- `43dfa881` params **read back** from bfin each audio frame.
- `64f824b7` param-tx sleep 50µs; `a3eb7441` max 1 bfin param per ms (throttle).
- `0a77e379`/`47e44236` param names displayed (play screen & input pages).
- Late timing-related param churn: `afd75b5c` add dummy param + shuffle timescale, then reverted `d6230fc4`, `b9…` series reverted module dummy params — **param descriptor lists were unstable in the last 40 commits of dev**; module version bumps (`46834039` bees→0.8.0, `927ad2b7` bees version bump, `12b3535b` modules bumped for freq/tune).

## 5. Timing overhaul (late dev — this is most of the "last 129 commits" gap)

- `69ea1e70`/`a0e042fa`/`6ff0858d`/`2737fd5a` DELAY/LINES/METRO/TIMER unified time units, 1ms vs 2ms timebase churn.
- `9b4405d2` avr32 timing correction factor.
- `fa3cef3a`/`7df51227` metro subdivision / ckdiv; `73289d11`/`bef1c1a4` ckdiv reset semantics; `a754dc81` ckdiv unpickle "internal state is weird".
- `c4e21e9a` op_timer reset input.
- `60dfb4e3`/`b0496c9b`/`6e722062` global timescale param for lines.
- Lines DSP rework in parallel (16-bit mixing `430c890b`, equal-power xfades `138afcd5`, slew-sync removal saga `21777c08`/`ebc9ce9a`/`17ff93f3`).

**Hazard**: a scene or op ported across this boundary can be numerically "correct" but musically wrong (time values reinterpreted), and op_metro/op_timer semantics differ.

## 6. Serial protocol, beekeep, desktop simulation (dev only)

- Framed host↔BEES serial protocol (escape/deframe `8ab93708`, optima decode, param/patch/preset commands `f12f6713`/`5cf25429`/`5e379f3e`; stress tests `2761a41f`; picolisp app `e6eb7c97`).
- Bfin module load over serial (`7e70c406`, `f3dad3ed`, `db60e5fe` disables app timer interrupt during load).
- Beekeep JUCE frontend (`26c2e47f` lineage); bfin simulator (`44a5ffcb` bfin_sim), PD externals for BEES and modules (`da5a2e6a`, `d1d62ad8` LED timing, `0aae6def` threadsafety).
- Block-processing DSP lib `bfin_lib_block/` + `rawsc` test module (param FIFO `0e5bd53c`, SPI-ISR vs block-process interplay `99331dba`, pingpong DMA `7a13e9ea`).

## 7. Scene compatibility break (the headline)

Upstream 0.8.1 scenes are **not** compatible with 0.7.1 scenes, and upstream chose segregation over migration:
- `1f843166` "don't include incompatible scenes in the new build"
- scenes moved to `utils/release/scenes-0.7.1/` in the release tree.

Cumulative format-breaking changes since 0.7.1 (each independently fatal to positional decode):

| change | commit(s) | effect on old scene |
|---|---|---|
| mempool net + dynamic arrays | `edd822f5` | unpickle-into-static assumptions gone (desktop esp.) |
| new op classes appended / slot reuse | many; `ca765f2c` reuses life_raw's id | class-id → wrong op if list diverges |
| dummy outputs on zero-output ops | `1e06d544` | global out-index shift ⇒ mis-wire |
| op_ww 3→5 inputs | `0f26fd30` | global in-index shift after any WW op ⇒ mis-wire |
| op_kria +1 input | `1bfce8da` | same |
| op_step/ww/mp/kria/grid_raw pickle growth | `fc0c7523` `d42aaa90` `af9506e4` `96335e54` `4b8d139f` | byte-stream misalignment ⇒ garbage for ALL later ops/nodes/params |
| op_metro grow-then-revert | `f49f83e8`→`85898cb6` | scenes saved in the grown window are orphaned |
| param scaler semantics + module param list churn | §4 | stored values map to wrong DSP values |
| module version bumps + freq/tune changes | `12b3535b` | module param indices differ |

**And `scene.c` performs no version check on read** (verified: beesVersion read into desc, never compared). Old scene + new firmware = silent scramble, not an error.

## 8. What did NOT change (useful anchors)

- `NET_INS_MAX` / `NET_OUTS_MAX` / `NET_PARAMS_MAX` = 256 on both (verified).
- Scene blob top-level ordering (name → versions → module → net → presets).
- SPI protocol basics to bfin (`common/protocol.h` message discipline; dev extends but SET_PARAM path is the same shape).
- Event-type table structure and the one-thread event pump.
- Grid focus singleton model (`net_monome.c`).

## 9. Porting checklist (0.7.x-lineage → dev/0.8.x)

Before moving ANY feature across:
1. Does it touch files that migrated to libavr32? → port against the submodule (and decide WHICH libavr32 lineage — see `03-fork-audit.md` §4).
2. Does it change any op's numInputs/numOutputs or pickle size? → it breaks scenes; must bump scene handling or ship a converter.
3. Does it add ops? → append class ids only; never reorder; check `NUM_USER_OP_TYPES`.
4. Does it assume the linear op pool? → rewrite for mempool net.
5. Does it post events from ISR context? → respect the 40-slot queue; no bursts.
6. Does it print in a per-event/per-param path? → `print_dbg` is blocking UART; strip before real use.
7. Does it interact with scene recall? → test with `recallingScene` flag paths and focus handling; test param flood against DSP readiness.
8. Timer semantics: 1ms timebase, late-dev timescale conventions (`4dfed780` documents radix conventions — read it).
