# Aleph Architecture Map (upstream monome/aleph)

Covers `master` (bees 0.7.1, HEAD `656636c7`) and `dev` (bees 0.8.1, HEAD `2275cd49`). Where the two differ structurally, the difference is called out inline; the exhaustive change list is in `02-master-dev-diff.md`. File paths are given for the dev branch unless noted.

## 1. Hardware topology

Two processors with a hard division of labor:

- **AVR32 (Atmel AT32UC3A0512)** — the "control" computer. Runs bare-metal C (no RTOS). Owns: OLED screen, 4 encoders, 4+ switches, footswitch jacks, CV inputs (ADC), SD card (FAT), USB host port, and the SPI link to the DSP. All of BEES runs here.
- **Blackfin (ADI BF533)** — the DSP. Boots a module (`.ldr`) pushed over SPI by the AVR32. Processes audio + CV out. Exposes numbered parameters; knows nothing about ops, scenes, or the UI.

The only channel between them is **SPI** (plus a READY GPIO the AVR32 polls). Everything BEES does to sound ultimately reduces to `param index + 32-bit value` messages across this link.

## 2. Source layout

### master (0.7.1)
```
avr32_lib/        - ALL avr32 platform code (events, timers, usb, ftdi, screen, sd, ...)
apps/bees/        - BEES application
bfin_lib/         - blackfin-side runtime (SPI slave, param system, audio framework)
modules/          - DSP modules (lines, waves, dsyn, ...)
common/           - shared types, protocol.h (SPI message spec), param_common.h
dsp/              - shared DSP primitives (fract math, filters, buffers)
utils/            - beekeep, avr32_boot (bootloader), release packaging
```

### dev (0.8.1)
```
libavr32/         - SUBMODULE (monome/libavr32 @ a1376d63) - shared HAL used by
                    teletype/ansible/trilogy; provides events, timers, usb stack,
                    ftdi, monome protocol, midi, hid, screen/font, fat_io_lib
avr32/src/        - aleph-SPECIFIC boilerplate that used to be in avr32_lib:
                    main.c (event loop + handler table), bfin.c (SPI to DSP),
                    control.c, filesystem.c, flash.c, memory.c, adc.c, app.c ...
libavr32/conf/aleph/ - board conf (conf_usb_host.h etc.) selected by makefiles
apps/bees/        - BEES (heavily evolved; mempool net, new ops, serial protocol)
bfin_lib/         - as before + serial-load path
bfin_lib_block/   - NEW: block-processing DSP runtime (param FIFO between blocks)
modules_block/    - modules for the block runtime
utils/beekeep/, utils/bees_juce/ - desktop BEES editors
```

The migration commits: `b4c6ddf0` (remove old avr32_lib) → `b01c3ca5` (aleph boilerplate into avr32/) → `9a354ef8`/`d426a0af` (libavr32 submodule, pointed at monome upstream). **Anything that touches events, timers, USB, or the monome protocol on dev lives in the submodule, not in the aleph repo.**

## 3. Control flow: boot, events, timers

### Boot sequence (`avr32/src/main.c: main()`, dev)
1. `init_events()` — zero the event queue.
2. `init_avr32()` — clocks, GPIO, ADC, SPI, TC interrupt, USART (debug UART), screen.
3. `init_mem()` — SDRAM allocator (bees allocates net/scene/preset memory from this).
4. `fat_init()` — SD card.
5. `init_usb_host()` — UHC + registered UHI drivers.
6. App launch: `check_startup()` → replays deferred connect events (`ftdiConnect`, `monomeConnectMain`, `hidConnect`, `midiConnect` flags captured before launch) → `app_launch()` (bees: load default/last scene, or clean boot on SW2).
7. `while (1) { check_events(); }` — the entire runtime is this single-threaded event pump.

### Event system (libavr32 `src/events.c`)
- Fixed ring buffer, **`MAX_EVENTS 40`**, entries are `{u8 type, s32 data}`.
- `event_post()` is called from interrupt context (timer ISR, USB callbacks) and from handlers themselves.
- `check_events()` pops one event and dispatches through `app_event_handlers[type]` — a flat function-pointer table populated by `assign_main_event_handlers()` (avr32/src/main.c) and then re-assigned per-page by BEES (`apps/bees/src/handler.c`, page system swaps subsets).
- **Queue overflow behavior (dev)**: `a2c36b9f` — the queue is allowed to wrap after stalling; the screen flashes. A saturated queue = the "laggy, half-dead interface" failure mode. There is no priority scheme; UI events starve behind floods.

### Timers (libavr32 `src/timers.c`, driven from TC ISR at 1ms)
Software timer list; each `timer_add(&t, period_ms, callback, obj)`. BEES registers (`apps/bees/src/app_timers.c`, dev):

| timer | period | action |
|---|---|---|
| screenTimer | 50ms | post refresh if screen dirty |
| encTimer | 50ms | poll encoder deltas → events |
| monomePollTimer | **1ms** | `ftdi_read()` — start async USB IN transfer |
| monomeRefreshTimer | 50ms | post `kEventMonomeRefresh` if LED buffer dirty |
| midiPollTimer | 1ms | `midi_read()` |
| hidPollTimer | 20ms | hid poll |
| adcPollTimer | (app) | CV-in polling |
| metro/op timers | per-op | `op_metro` etc. add custom timers → `kEventAppCustom` |

Timer callbacks run in interrupt context: they must only start USB transfers or post events. On master the equivalent lives in `avr32_lib/src/timers.c` with the same design (dev fixed a stale-pointer bug: `4f09af86` / `f5fc22ee`).

## 4. USB / monome stack

### Layers (dev; master identical in design, different tree)
1. **UHC** (ASF USB host core, `common/services/usb/uhc/`) — enumeration; walks registered UHI drivers until one claims the device.
2. **UHI drivers** (libavr32 `src/usb/`): `uhi_ftdi` (monome grids/arcs via FTDI serial), `uhi_midi`, `uhi_hid`, (`uhi_msc` in newer libavr32). Registration order matters — first claimant wins. **Upstream dev's pinned libavr32 (`a1376d63`) has NO CDC driver**; official CDC exists only in modern monome/libavr32 main.
3. **ftdi.c** — on connect: reads FTDI string descriptors → `check_monome_device_desc()` (libavr32 `src/monome.c`) parses manufacturer/product/serial ("m64/m128/m256/mk/arc..." → protocol + quadrant count) → sets up protocol → posts `kEventMonomeConnect`.
4. **monome.c** (libavr32) — protocol abstraction. Key function pointers assigned at setup: `monome_read_serial` (parse rx bytes → post `kEventMonomeGridKey` / `kEventMonomeRingEnc`), `monome_grid_led`/`monome_arc_led`, `monome_refresh` (serialize dirty LED quadrants → tx). Two protocols: 40h/series (legacy) and **mext** (all modern devices).

### Grid input path (end to end)
```
1ms timer ISR: ftdi_read() → async bulk IN
  → USB done callback: posts kEventMonomePoll (data = rx byte count)
    → main loop: handler_MonomePoll → monome_read_serial()
      → mext parser → event_post(kEventMonomeGridKey, packed x/y/z)
        → BEES handle_MonomeGridKey (apps/bees/src/handler.c:204)
          → net_monome_grid_key handler of the FOCUSED grid op
            → op sets outputs → net_activate() cascade
```

### Grid LED path
```
op draws into monomeLedBuffer (shared) + sets dirty flag per quadrant
  → 50ms monomeRefreshTimer → kEventMonomeRefresh
    → (*monome_refresh)() → mext frame tx via ftdi_write
```

### Focus model (`apps/bees/src/net_monome.c`)
Exactly **one** grid op holds focus (`monomeOpFocus`); only it receives key events and owns the LED buffer. `net_monome_set_focus()` steals/releases. Known-fragile on scene recall — see `1fceab98` ("hack to fix focus-stealing on scene recall") and the double-set comment in `net_monome_set_focus`. Grid ops carry `eOpFlagMonomeGrid`; focus is itself a pickled op input (`focus` in `op_ww`/`op_kria`/`op_monome_grid_*`), so scene data can re-assert focus at load time.

## 5. BEES: the op network

### Data model (`apps/bees/src/net.c`, `net_protected.h`)
- `net->ops[]` — op instances. Master: ops placed in a static pool (`NET_OP_POOL_SIZE` 256KB, linear allocation, delete = only last op). Dev: **mempool allocation** (`edd822f5`, big/small op pools; arbitrary insert `5fca75c8` / delete `83727142`).
- `net->ins[NET_INS_MAX=256]` — **flat, global** array of input nodes `{opIdx, opInIdx, play flag}` in op-creation order. An op's inputs occupy a contiguous run; "input index" in the UI and in connections is the GLOBAL index.
- `net->outs[NET_OUTS_MAX=256]` — flat global array of output nodes `{opIdx, opOutIdx, target}` where `target` is a global input index (or param index offset past `net->numIns`, or -1).
- `net->params[NET_PARAMS_MAX=256]` — param nodes (see §6).
- Constants identical on master and dev (verified) — but the MEANING of any given index depends on the op list, which is exactly why op i/o-count changes break scenes.

### Activation
`net_activate(op, outIdx, value)` → looks up `outs[].target` → if input: `op->in[target]()` runs immediately (synchronous, recursive); if param: param change → DSP. There is **no cycle detection** — cycles are "broken" only by ops that don't re-emit synchronously (metro, delays via timers). Mis-wired nets can therefore create synchronous or timer-driven storms.

### Ops
`op.c` registry maps `op_id_t` (numeric class id, order-sensitive) → class init. Ops declare `numInputs`/`numOutputs`, input handler fns, and optional `pickle`/`unpickle` for internal state. Grid ops on dev: `op_monome_grid_raw` (GRID), `op_monome_grid_classic`, `op_ww` (white whale), `op_kria`, `op_mp`? (mp lives inside kria-family history), `op_step`, `op_life_classic`, `op_monome_arc`.

### Play mode / presets
Inputs flagged `play` are visible on the play screen; presets store/recall subsets of input values and connections (`preset.c`). Dev overhauled preset reshuffling on op insert/delete (`0117ff5a`, `9b18642c`-era fixes).

## 6. Parameters and the DSP link

- On module load, the AVR32 reads the module's **param descriptors** (label, type, min/max, radix) — from the `.dsc` file next to the `.ldr` (master) / embedded+serial paths (dev variants).
- BEES wraps each DSP param as a `pnode_t` (`apps/bees/src/param.c`) appended to the SAME index space as op inputs (input index ≥ `net->numIns` ⇒ param `idx - numIns`).
- Dev adds **param scalers** (`scaler.c` + `scaler_*.dat` lookup tables in the firmware image): Bool/Fix/Amp/Integrator/Note/SvfFreq/Short/Label... translating between UI values, stored values, and DSP values. Master had simpler scaling. **Scaler type enum and .dat tables are firmware-baked; param VALUES in scenes are stored post-scaler** — a scaler change alters what a stored value means.
- Send path: `ctl_param_change(idx, val)` (avr32/src/control.c) → `bfin_wait_ready()` (spin on READY GPIO) → 50µs delay (`64f824b7`) → `bfin_set_param()` over SPI (`common/protocol.h` message spec: MSG_SET_PARAM et al.).
- Dev adds param **read-back** from the DSP at end of audio frame (`43dfa881`) and (block lib) a **param FIFO** on the bfin, applied between blocks (`0e5bd53c`). Known historical failure: scene recall with param flood → full FIFO → avr32 crash or zeroed params (`fdd70f4f` commit message documents it). Throttle: "max 1 bfin param per ms" (`a3eb7441`).

## 7. Scenes (the critical subsystem for this project)

### Format (`apps/bees/src/scene.c`, `net_pickle` in net.c — verified on dev HEAD)
A scene = one flat binary blob (RAM copy in SDRAM, file on SD):

```
sceneName[24]
beesVersion  (min u8, maj u8, rev u16)      ← WRITTEN BUT NEVER CHECKED ON READ
moduleName[..]  moduleVersion
NET:
  u32 opCount
  per op: u32 classId, then op->unpickle(...)  ← RAW struct-specific bytes,
                                                  size depends on firmware version
  inode_unpickle × NET_INS_MAX (256)  — play flag + 3 pad bytes each, POSITIONAL
  onode_unpickle × NET_OUTS_MAX (256) — target/preset/... POSITIONAL; target is a
                                        GLOBAL input index; net_connect() re-wires
  u32 numParams
  param_unpickle × numParams  — value + play + full ParamDesc (label/type/min/max/radix)
PRESETS: presets_unpickle(...)
```

### Load sequence (`scene_read_buf`)
`app_pause()` → header → if moduleName differs: DSP reboot with module load → `net_unpickle` (rebuilds ops via `net_add_op(classId)` with `recallingScene=1`, restores op state, re-connects all outs) → `presets_unpickle` → `bfin_wait_ready()` → **`net_send_params()` (blasts every param value to the DSP)** → `bfin_enable()` → `app_resume()`.

### Compatibility invariants (all implicit, none enforced)
1. Op class-id ordering must be identical between save and load firmware.
2. Every op's `unpickle` must consume EXACTLY the bytes its `pickle` wrote on the saving firmware — struct growth breaks the whole downstream stream, not just that op.
3. Every op's numInputs/numOutputs must match, or all global in/out indices after the first changed op shift and `net_connect` mis-wires silently.
4. Param scaler semantics must match, or stored values map to wrong DSP values.
5. Module param ordering must match the saved ParamDescs (only name is checked, and only to skip DSP reload).

Violating 2–3 doesn't error — it produces a plausible-looking but scrambled network. **This is the mechanism class behind "old scene loads then goes haywire."** See `04-grid-scene-bug-analysis.md`.

## 8. Blackfin side (brief)

`bfin_lib/`: SPI slave ISR ↔ param array; `module.h` interface (`module_process_frame`, param get/set); modules compiled against it produce `.ldr` (boot image) + `.dsc` (param descriptors) + (dev) `.lab` label data. Dev also has `bfin_lib_block/` (block processing, param FIFO, CPU metering via cycle counter `fb7c20c6`). Module loading: AVR32 streams `.ldr` over SPI boot mode; dev adds serial-host module load (`7e70c406` lineage) for development without SD swaps.

## 9. Host serial protocol / beekeep (dev only)

Dev grew a framed serial protocol over the USB-device UART for host control of BEES (op creation, patching, param set/get, preset save/recall, module hotswap experiments): `utils/serial-com-proto/`, handlers threaded through `apps/bees/src/serial.c` (`6348fda9` lineage). Beekeep (GTK) and bees_juce (JUCE) desktop editors build the BEES network code for desktop (`BEEKEEP` #ifdefs guard hardware paths — grep for `#if BEEKEEP` when porting; the fork's M1 work extends these guards).

## 10. Known-fragile zones (upstream, before any fork changes)

- Scene recall + monome focus (`1fceab98` is labeled a hack by its author).
- Scene recall param flood vs. DSP readiness (`fdd70f4f`, `97db6f53`).
- Event queue saturation behavior (`a2c36b9f` — wrap + screen flash, not a real fix).
- Preset indices across op insert/delete (multiple fix rounds: `0117ff5a`, `9b18642c`).
- `op_metro`/timer ops during mis-configuration: a 0/garbage period is a legal input that produces an event storm.
- `bfin_wait_ready()` is an unbounded spin on upstream — any DSP hang freezes the UI thread entirely.
