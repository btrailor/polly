# Grid-Scene "Infinite Param Loop" on develop — Diagnosis

**Symptom**: on the `develop` build (bees 0.8.3 + CDC), loading grid-oriented scenes typically triggers what looks like an infinite param loop; the interface becomes so laggy the unit must be power-cycled. Non-grid behavior is comparatively usable.

**TL;DR**: the highest-probability cause is not the CDC code at all. It is **scene-format drift across the ~129-commit gap between the firmware that saved your grid scenes (bees 0.7.2 lineage) and dev HEAD (0.8.1/0.8.3)** — a gap that specifically changed the input/output counts and pickle sizes of the grid ops. The scrambled network the loader silently produces then generates an event/param storm. CDC-layer divergence and the added debug logging are plausible amplifiers, not root cause. Below: mechanisms ranked, evidence, the experiments that disambiguate them, and the fix strategy.

## 0. Ground truth about the loader (all verified on dev HEAD source)

1. `scene.c` reads `beesVersion` from the file and **never checks it** — no gate, no warning, no migration hook.
2. `net_unpickle` (net.c:1312) rebuilds ops by numeric class id, then calls each op's own `unpickle` on the raw byte stream. **Byte counts must match the saving firmware exactly**; there are no lengths, tags, or checksums per op.
3. Input/output nodes are decoded **positionally** into flat global arrays (256 each); `onode.target` is a global input index; `net_connect()` re-wires without validating that the target is the same *semantic* input it was at save time.
4. After unpickling, `net_send_params()` blasts every param value to the DSP, then `bfin_enable()` + `app_resume()`.

So: any mismatch produces a **plausible-looking but mis-wired network with garbage values**, which then runs at full speed. Nothing errors.

## 1. Mechanism A (primary suspect): op i/o-count and pickle drift → mis-wired net

Your working grid scenes were saved on the `cdc-support-clean`/main-lineage build = bees **0.7.2** baseline (`bee18b7f`), which is upstream dev **minus its last ~129 commits**. Inside exactly that gap, upstream changed the grid ops and pickle formats:

| change | commit | class of damage |
|---|---|---|
| op_ww numInputs 3 → 5 | `0f26fd30` | every global input index after any WW op shifts by 2 ⇒ all downstream connections mis-target |
| op_kria +1 input | `1bfce8da` | same, shift by 1 |
| dummy outputs on all zero-output ops | `1e06d544` | global output indices shift ⇒ onode targets land on wrong (op,output) rows |
| op_metro pickle grown then reverted | `f49f83e8`→`85898cb6` | scenes from the window decode misaligned |
| new ops ckdiv/linlin/list4 appended | `7df51227` `e1defac0` `05439585` | ids appended (safe) but NUM_USER_OP_TYPES churn `ac386e32` |
| module param list/version churn | `12b3535b` `927ad2b7` etc. | stored param values ↔ wrong DSP params |

Why it presents as an "infinite param loop" specifically on **grid** scenes:
- Grid scenes are the ones containing op_ww / op_kria / op_monome_* — precisely the ops whose input counts changed. Non-grid scenes may decode with little or no shift.
- A shifted `onode.target` doesn't point at garbage memory — it points at a *different legal input*, e.g. a clock output landing on a METRO period input (period ≈ 0 ⇒ timer storm) or directly on a PARAM input (param spam to the DSP ⇒ every write costs `bfin_wait_ready` + 50µs + SPI, serialized in the event loop).
- Grid ops re-draw LEDs on activation; each spurious activation also dirties the LED buffer, adding 50ms-cadence monome refresh TX into the storm.
- The event queue is **40 slots** (libavr32 events.c); when a timer/param storm saturates it, dev's behavior is "wrap and flash the screen" (`a2c36b9f`). UI events (encoders, switches, screen) starve ⇒ the observed near-dead interface. It is not literally an infinite loop — it's a self-sustaining storm faster than the drain rate, which is why it feels unrecoverable but the unit isn't hard-frozen.
- Additionally `op_ww_unpickle` reads focus/param/state directly (`op_ww.c:1612`); if WW's pickle size changed relative to save-time, **everything after the first WW op in the stream is garbage** — including all 256 onodes and the param values that then get sent to the DSP. Focus is itself pickled state, and focus handling on recall is already flagged fragile upstream (`1fceab98`).

Confidence: high that this is the dominant mechanism **if the failing scenes were created on the older build** (or came from 0.7.x releases — upstream itself declared those incompatible: `1f843166`).

## 2. Mechanism B: develop's CDC/HAL layer is unverifiable and internally inconsistent

Documented fully in `03-fork-audit.md` §2–3; the bug-relevant parts:
- develop pins libavr32 `02469a2` — **dangling**; what actually compiles locally can't be independently inspected or reproduced. Its lineage (aleph-cdc-compat) swaps aleph's 2017 HAL for a 2021 HAL + CDC in one unbisectable step (timers, USB, monome.c internals all move).
- develop's aleph tree AND its makefile carry duplicated/mismatched monome_transport/cdc units (dup .mk lines 28/43; parallel copies under avr32/src).
- The 1ms monome poll calls `monome_transport_read()`; the fork's CDC read path contains debug prints (cdc-transport lineage) — if the pinned commit inherits them, that's blocking UART work at 1ms cadence whenever bytes flow.

This layer could independently cause event floods (e.g., rx-ready misreporting → poll storm; his own commit `4bb68a78` "prevent infinite loop in grid query" shows this class of bug existed during bring-up). But: the same general CDC design works on main-lineage hardware builds, and the symptom is scene-load-correlated, not connect-correlated. Treat B as a secondary/compounding suspect.

## 3. Mechanism C (amplifier): scene-load debug logging

`6e2c7334` adds ~30 `print_dbg` calls per param to `param_unpickle`/`pdesc_unpickle` on develop. `print_dbg` is a blocking UART write. A ~90-param module ⇒ multiple KB of serialized UART traffic per scene load, inside `app_pause()`. On top of a mechanism-A storm, every subsequent param activation that goes through instrumented paths adds latency to the event loop. This won't create the loop, but it deepens the lag and distorts any timing you observe while debugging. Strip it (or gate behind a build flag) before trusting measurements.

## 4. Disambiguation experiments (cheapest first — do these in order)

1. **Fresh-scene test (kills or convicts mechanism A, ~15 min)**: on the develop build, from a clean boot, build a minimal grid scene by hand (GRID or WW op + a couple of connections), save it, power-cycle, reload it. If it loads clean and old scenes don't → mechanism A confirmed as dominant. If a develop-native grid scene ALSO storms → mechanism B rises to primary.
2. **Non-grid old scene test**: load an old scene with no grid ops. Clean load supports A (shift requires the changed ops); a dirty load implicates pickle-size drift in non-grid ops too (metro window) or B.
3. **Grid-disconnected test**: load a failing grid scene with NO grid plugged in. If the storm still happens, CDC runtime input is exonerated for the loop itself (focus/LED paths mostly idle without a device); points harder at A.
4. **Serial capture**: attach the debug UART during a failing load. Mechanism A shows as a burst of param sets / metro-rate activity after "sending param values"; the PDESC/PARAM_DEBUG dumps also let you literally see garbage labels/radix values if the stream misaligned (that logging is useful exactly once, here — then remove it).
5. **Pickle-stream audit (desktop, no hardware)**: run the same scene file through beekeep/bfin_sim built from bee18b7f vs dev HEAD and diff the decoded op/in/out tables. The scene-migration docs (`../scene-migration/`) already contain the op-table mapping needed to predict the exact shifts.

## 5. Fix strategy

**Don't chase the storm; fix the boundary.** Recommended order:

1. **Restore reproducibility first** (audit §2): push/repin the dangling libavr32 commit, dedupe the makefile, scratch-clone + Docker build. Until develop builds from clean clone, every observation is provisional.
2. **Add the missing version gate** (small, upstream-worthy): in `scene_read_buf`, compare stored `beesVersion` to firmware; on mismatch, refuse with a screen message instead of silently scrambling. This converts the failure from "haywire instrument" to "informative error" for everyone, forever.
3. **Choose the scene strategy** per scene: (a) **regenerate** — rebuild your grid scenes by hand on the new firmware (fastest, and scenes are small); or (b) **finish `scene_convert`** — the stub + the mapping analysis in `../scene-migration/` are most of the design; implement as an offline converter (beekeep/desktop-side, where tolerant parsing already exists) rather than on-device. Given the small number of personal scenes, (a) unblocks playing while (b) matures.
4. **Converge CDC on upstream** (roadmap Phase C): retire the parallel transport-table CDC in favor of modern monome/libavr32 main (official CDC, grid-size query, arc support) + `conf/aleph`. That removes mechanism B's whole surface and the hardcoded-128 deviation, and shrinks the fork to an upstreamable delta.
5. **Strip instrumentation** from param/poll paths (mechanism C); keep a build-flag for scene-load tracing.
6. Optional hardening (nice for v1.0, see roadmap): event-queue depth telemetry, param-send rate limiting on scene recall (upstream already has `a3eb7441`'s 1/ms — verify it's active on the recall path), and a watchdog-friendly "panic to clean boot" instead of power-cycling.

## 6. What would falsify this analysis

- A develop-native (freshly created and saved on 0.8.3) grid scene reproducing the storm → A is wrong or incomplete; escalate B: rebuild develop against a live, inspectable libavr32 pin and bisect the HAL swap.
- The storm occurring before "sending param values" in the load sequence (serial capture) → look at module load / DSP boot interplay instead (`fdd70f4f` history: full param FIFO on scene load crashing avr32).
- Old NON-grid scenes failing identically → widen from grid ops to general pickle drift (metro window scenes, module param churn).
