# Aleph Bees Firmware — Codebase Map

> Author: the-cartographer  
> Updated: 2026-08-01 18:53 EDT  
> Repo: `~/aleph` (branch `develop`, commit `07d8be55`)  
> Reference tag: `bees-0.7.1`  

This map is a high-level reference for the Aleph Bees control-network firmware. It covers directory layout, the operator architecture, the grid/monome subsystem, the scene conversion layer, and the known 0.7.1 → 0.8 compatibility fixes. All claims are grounded in the actual source files.

---

## 1. Directory Structure

```
apps/bees/
├── src/
│   ├── app_bees.c              # App lifecycle: init, launch, scene load
│   ├── handler.c               # App-specific UI/system event handlers
│   ├── net.c / net.h           # Control network public API
│   ├── net_protected.h         # Network private types (ctlnet_t, inode/onode/pnode)
│   ├── net_monome.c/h          # Monome/grid operator focus glue
│   ├── net_midi.c / net_hid.c  # MIDI and HID packet dispatch
│   ├── net_poll.c              # Polled-operator timer callback dispatch
│   ├── scene.c / scene.h         # Scene load/save orchestration
│   ├── scene_convert.c/h         # Pre-0.8 → 0.8.x scene format conversion
│   ├── op.c / op.h             # Operator base class and class registry
│   ├── op_pool.c/h             # Static memory pools for operators
│   ├── op_math.c/h             # Fixed-point math helpers
│   ├── param.c/h               # DSP parameter node logic
│   ├── pickle.c/h              # Low-level pickle/unpickle primitives
│   ├── dynamic_network.c/h     # Dynamic array allocation for net arrays
│   ├── files.c/h               # SD-card / flash file I/O
│   ├── render.c/h              # Boot/status text rendering
│   ├── pages.c/h               # UI pages and encoder/switch routing
│   ├── play.c/h                # Play-mode I/O visibility
│   ├── app_timers.c/h          # App timer setup (monome, midi, hid)
│   ├── ops/                    # One source/header pair per operator class
│   │   ├── op_monome_grid_classic.c   # "GRID" op (0.8.x)
│   │   ├── op_monome_grid_raw.c       # "GRIDRW" op (0.8.x) / original GRID (0.7.1)
│   │   ├── op_life_classic.c          # "LIFE" grid-native op
│   │   ├── op_cascades.c              # "MP" grid-native op
│   │   ├── op_step.c                  # "STEP" grid-native op
│   │   ├── op_ww.c                    # "WW" grid-native op
│   │   ├── op_monome_arc.c            # "ARC" ring-native op
│   │   ├── op_kria.c                  # Kria sequencer (arc/grid hybrid)
│   │   └── ... (≈75 operator files)
│   └── pages/                  # UI pages (not covered here)
└── Makefile
```

Source of truth for file counts: `apps/bees/src/` contains ≈22 top-level C/H files plus `ops/` (≈75 operator C/H pairs) and `scalers/` (≈30 fixed-point scaler files). Total source lines in `apps/bees/src/ops/*.c`: ~22,851.

---

## 2. Key Source Files and Responsibilities

### `app_bees.c`
- **Lifecycle order**: `presets_init()` → `net_init()` → `scene_init()` → `files_init()` → `render_init()` → `flash_bees_init()` → `serial_init()`.
- **Launch**: `app_launch(eLaunchState state)`:
  - `eLaunchStateFirstRun` loads default DSP (`waves.ldr`) only; no scene.
  - `eLaunchStateClean` loads `"clean"` scene.
  - default loads `"default"` scene.
- Does **not** create any grid operator at boot.

### `net.c` / `net.h`
- Defines the global `ctlnet_t *net` (dynamic or static allocation).
- **Public API**: `net_add_op()`, `net_remove_op()`, `net_connect()`, `net_disconnect()`, `net_pickle()`, `net_unpickle()`, `net_set_in_value()`, etc.
- `net_init()` creates only **system operators** via `add_sys_ops()`: 4× ENC, 6× SW, 1× ADC, 1× PRESET.
- `net_unpickle()` is the heart of scene recall. It sets `recallingScene = 1` around the operator loop, calls `net_add_op(id)` then either skips mismatched state bytes or calls `op->unpickle()`.
- `net_add_op()` allocates an op from `op_pool.c`, calls `op_init()` (which calls the class `init`), then registers inputs/outputs in the global `net->ins` / `net->outs` arrays.

### `handler.c`
- Assigns Bees-specific handlers into `app_event_handlers[]`.
- **Grid path**: `handle_MonomeConnect()` → `net_monome_connect()`; `handle_MonomeGridKey()` → `(*monome_grid_key_handler)(monomeOpFocus, data)`.
- The connect handler only starts timers; it does **not** create ops or set focus.

### `scene.c`
- `scene_read_buf()` is the top-level scene load path.
- Reads scene name / Bees version / module name / module version.
- Sets `needsConnectionRemapping = (maj == 0 && min < 8)`.
- Optionally calls `scene_convert_v07_to_v08()` for pre-0.8 scenes.
- Calls `net_unpickle(src)`.
- After `net_unpickle()` resets `needsConnectionRemapping` and, for pre-0.8 scenes, restores grid focus to `eOpLifeClassic` or `eOpCascades` if `monomeOpFocus == NULL` (commit `07d8be55`).

### `net_monome.c`
- Manages monome focus state:
  - `monome_grid_key_handler` / `monome_ring_enc_handler` (default `dummyHandler`).
  - `monomeOpFocus` pointer to focused `op_monome_t`.
  - `monomeConnect` bool, timer control via `net_monome_connect()` / `net_monome_disconnect()`.
- `net_monome_set_focus(op_monome_t*, focus)`:
  - Steals focus from previous holder if any.
  - For grid: installs grid key handler and switches `monomeLedBuffer` to the op's `opLedBuffer`.
  - For arc: installs ring encoder handler.
- `net_monome_init()` zeroes the per-op LED buffer.

### `op.c` / `op.h`
- `op.h` defines the base `op_t` struct, `op_id_t` enum (61 user/system operator classes), `op_flag_t`, and function-pointer types.
- `op.c` defines `op_registry[numOpClasses]` (must match `op_id_t` order exactly) and `userOpTypes[]` (UI menu order).
- `op_init(op, opId)` zeroes the allocated memory and calls the class `init`.
- `op_deinit(op)` calls the class `deinit` if present (used to release monome focus).

---

## 3. Operator Architecture

### 3.1 Registry

`op_registry` is a fixed array indexed by `op_id_t`. Each entry:
```c
typedef struct op_desc_struct {
  const char* name;
  const u32 size;
  op_class_init init;
  op_class_deinit deinit;
} op_desc_t;
```

Adding a new operator means:
1. Append a value to `op_id_t` in `op.h`.
2. Append matching `op_registry[]` entry in `op.c`.
3. Add to `userOpTypes[]` if user-creatable.
4. Implement `op_<name>.c` / `op_<name>.h`.
5. Include header in `op_derived.h`.

**Stability rule**: reordering `op_id_t` values breaks scene compatibility. Adding at the end is safe.

### 3.2 Operator Lifecycle

#### Creation (`net_add_op`)
```text
net_add_op(id)
  → alloc op_pool chunk by size
  → op_init(op, id)
     → zero memory
     → call op_registry[id].init(op)
        → set numInputs/numOutputs, in_fn, flags, monome handler, etc.
  → register inputs in net->ins[]
  → register outputs in net->outs[]
```

#### Destruction (`net_remove_op` / `net_deinit`)
```text
op_deinit(op)
  → call op_registry[op->type].deinit(op)
     → for monome ops: net_monome_set_focus(..., 0)
  → free op_pool chunk
```

#### Pickle / Unpickle
- `op->pickle(op, dst)` serializes operator state (if any).
- `op->unpickle(op, src)` deserializes operator state. For 0.8.x grid-native operators, this is also where saved focus is restored (`if(op->focus > 0) net_monome_set_focus(..., 1)`).
- Operators with no state leave `pickle`/`unpickle` NULL.

### 3.3 Operator Flags

Defined in `op.h`:
```c
typedef enum {
  eOpFlagSys,        // system-owned (ENC, SW, ADC, PRESET)
  eOpFlagMenu,       // has a submenu
  eOpFlagMonomeGrid, // grid controller
  eOpFlagMonomeRing, // arc controller
  eOpFlagMidiIn,     // MIDI input
  eOpFlagHid,        // HID receiver
} op_flag_t;
```

Grid/arc operators set `eOpFlagMonomeGrid` / `eOpFlagMonomeRing` and embed an `op_monome_t` struct with `handler`, `focus` pointer, and `opLedBuffer`.

---

## 4. Grid / Monome Subsystem

### 4.1 Detection Path

Monome detection lives in the shared `libavr32` library, not Bees directly:

```text
USB device attach
  → FTDI path: ftdi_change() → kEventFtdiConnect → handler_FtdiConnect() → ftdi_setup()
  → CDC path:  uhi_cdc_enable() → cdc_change()  → kEventSerialConnect → handler_CdcConnect() → cdc_setup()
  → both call check_monome_device_desc(manstr, prodstr, serstr)
     → if serial starts with "cdc": monome_setup_mext() (CDC grid, modern protocol)
     → else: probe mext/series/40h protocol
  → monome_connect_write_event() → kEventMonomeConnect
     → handler_MonomeConnect() in avr32 main stores monomeConnectMain
     → re-posted to app after app_launch()
     → handle_MonomeConnect() in Bees → net_monome_connect() (sets monomeConnect=1, starts timers)
```

### 4.2 Bees Monome Glue (`net_monome.c`)

- `net_monome_connect()` / `net_monome_disconnect()` only manage the timer and `monomeConnect` flag.
- `net_monome_set_focus()` decides which operator receives hardware grid/arc events and which LED buffer is active.
- The hardware connect event **does not** create grid ops.

### 4.3 Grid-Native Operators

| Operator | 0.7.1 focus default | 0.8.x init focus guard | Notes |
|----------|--------------------|------------------------|-------|
| `eOpMonomeGridClassic` ("GRID") | `focus = OP_ONE` | `if(!recallingScene)` | Generic grid I/O (Col/Row/Val) |
| `eOpLifeClassic` ("LIFE") | `focus = 1` | `if(!recallingScene)` | Game-of-life grid UI |
| `eOpCascades` ("MP") | `focus = OP_ONE` | `if(!recallingScene)` | Cascades grid UI |
| `eOpStep` ("STEP") | `focus = 0` | `if(!recallingScene)` | Needs positive FOCUS input |
| `eOpWW` ("WW") | `focus = 0` | `if(!recallingScene)` | Needs positive FOCUS input |
| `eOpMonomeArc` ("ARC") | `focus = OP_ONE` | `if(!recallingScene)` | Arc ring controller |
| `eOpKria` | `focus = ?` | `if(!recallingScene)` | Kria sequencer (also arc hybrid) |

In 0.7.1, Life and Cascades called `net_monome_set_focus(..., 1)` **unconditionally** during `init`. Commit `1fceab98` wrapped these in `if(!recallingScene)` to prevent focus stealing during 0.8 scene recall. For pre-0.8 scenes, this combined with pickle-size mismatches leaves `monomeOpFocus == NULL` after load, which is why the `07d8be55` post-recall focus restoration exists.

### 4.4 Key Files

- `apps/bees/src/ops/op_monome_grid_classic.c` — generic GRID op.
- `apps/bees/src/ops/op_monome_grid_raw.c` — raw GRID op (0.8.x) / original GRID op (0.7.1).
- `apps/bees/src/ops/op_life_classic.c` — Life grid UI.
- `apps/bees/src/ops/op_cascades.c` — Cascades/MP grid UI.
- `apps/bees/src/ops/op_step.c` — Step grid UI.
- `apps/bees/src/ops/op_ww.c` — White Whale grid UI.
- `apps/bees/src/ops/op_monome_arc.c` — Arc base op.
- `apps/bees/src/ops/op_kria.c` — Kria sequencer.
- `apps/bees/src/handler.c` — routes grid/arc key events to focused operator.
- `apps/bees/src/net_monome.c` — focus management.

---

## 5. Scene System

### 5.1 Scene Pickle Layout

A Bees scene file on SD card is a binary blob. `scene_read_buf()` parses it as:

1. **Scene name** — 32 bytes.
2. **Bees version** — `min` (1B), `maj` (1B), `rev` (2B).
3. **Module name** — 32 bytes (DSP .ldr file).
4. **Module version** — 4 bytes.
5. **Network pickle** — operator count + operator list + 256 input nodes + 256 output nodes + param count + param nodes.
6. **Presets** — serialized preset data.

The network region is consumed by `net_unpickle()`.

### 5.2 `scene_read_buf()` Flow

```text
read scene name / Bees version
needsConnectionRemapping = (maj == 0 && min < 8)
read module name / version
load DSP module if name differs
if needsConnectionRemapping:
    scene_convert_v07_to_v08(pickle, size)
src = net_unpickle(src)
wasPre08Scene = needsConnectionRemapping
needsConnectionRemapping = 0
if wasPre08Scene && monomeOpFocus == NULL:
    scan net->ops[] for eOpLifeClassic / eOpCascades
    restore focus to first match
presets_unpickle(src)
net_send_params()  // under recallingScene guard
bfin_enable()
```

### 5.3 Version Detection

The `0.7.1 release` scenes actually embed older Bees versions (0.4.x–0.5.x). Therefore the detection check was changed from `min == 7` to `maj == 0 && min < 8`.

---

## 6. The 0.7.1 → 0.8 Compatibility Layer

### 6.1 Problem Summary

0.7.1 release scenes were created before several breaking 0.8.x changes:

1. Six operators gained an extra dummy output (Bignum, Screen, MidiOutNote, Bars, Bars8, MidiOutCC), shifting later output indices.
2. Twelve operators changed pickle (state) sizes.
3. Grid-native operators changed how they manage focus during scene recall.
4. 0.7.1 scenes do **not** contain a serialized GRID op; grid functionality came from Life/Cascades auto-focus or user-added GRID ops.

### 6.2 `scene_convert.c` — Output-Node Conversion

- Operates in-place on the network pickle region.
- Uses fixed 0.7.1 state-size and output-count tables to walk operators.
- Computes cumulative output shift for the six ops that gained a dummy output.
- Rewrites the 256-entry output-node array, inserting `-1` dummy targets where new outputs appeared. Input targets themselves are not remapped.
- Does **not** convert operator state data.

### 6.3 Pickle-Size Mismatch Handling (`net.c`)

For pre-0.8 scenes, when an operator is in the mismatch list, `net_unpickle()` skips the 0.7.1-sized state bytes instead of calling `op->unpickle()`. The operator keeps its default state from `op_init()`.

Mismatched operators:

| ID | Operator | 0.7.1 size | 0.8.x size | Notes |
|----|----------|-----------|-----------|-------|
| 4  | Gate | 0 | 6 | gained pickle function |
| 5  | MonomeGridClassic | 6 | 262 | gained 256-byte LED buffer |
| 16 | Random | 6 | 8 | gained SEED input |
| 24 | LifeClassic | 12 | 268 | gained life state + LED buffer |
| 30 | Route | 4 | 2 | shrunk |
| 32 | MidiOutNote | 2 | 6 | grew |
| 34 | Step | 4 | 264 | gained state + LED buffer |
| 36 | Cascades | 4 | 60 | gained 56-byte state |
| 39 | Hid | 4 | 0 | lost pickle function |
| 40 | WW | 4 | ~3980 | gained massive whale state |
| 42 | Fade | 8 | 6 | shrunk |
| 49 | MidiOutCC | 4 | 6 | grew |

### 6.4 `recallingScene` and Grid Focus

- `recallingScene` is defined in `net.c` and declared in `net.h`.
- Set to 1 at the start of `net_unpickle()` operator loop, cleared at the end.
- Grid-native ops check `if(!recallingScene)` before calling `net_monome_set_focus()` in their `init` functions.
- For pre-0.8 scenes, Life and Cascades are in the mismatch list, so their `unpickle` (which would otherwise restore focus) is also skipped. Result: `monomeOpFocus == NULL`.
- Current fix in `scene.c` (commit `07d8be55`) scans loaded operators after `net_unpickle()` and restores focus to the first `eOpLifeClassic` or `eOpCascades` for pre-0.8 scenes.

### 6.5 Dynamic Network Pre-Allocation

A latent AVR32 heap issue surfaced once scenes loaded far enough to expand dynamic arrays: `alloc_mem`/`free_mem` fragmentation caused hangs. The fix was to pre-allocate network arrays at their final sizes:

| Constant | Old | New | Rationale |
|----------|-----|-----|-----------|
| `INITIAL_OPS_SIZE` | 16 | 32 | Known 0.7.1 scenes have ≤20 ops |
| `INITIAL_INS_SIZE` | 64 | 256 | = NET_INS_MAX |
| `INITIAL_OUTS_SIZE` | 64 | 256 | = NET_OUTS_MAX |
| `INITIAL_PARAMS_SIZE` | 64 | 128 | waves.ldr needs 74 params |

Important: `dynamic_network.c` redefines these constants locally; both header and C file must match.

### 6.6 Known Open Issues

- **Operator state conversion**: mismatched operators load with default state (blank Life pattern, blank Step sequence, etc.).
- **GRID op output connections**: 0.7.1 scenes did not serialize GRID op connections; users must still wire Col/Row/Val manually when the generic fallback is used.
- **Step/WW scenes**: commit `07d8be55` removed the generic GRID fallback entirely, so scenes containing only Step or WW end with `monomeOpFocus == NULL` unless a saved connection drives the FOCUS input at runtime.

---

## 7. Build and Test Notes

- Build command (Docker on macOS):
  ```bash
  export PATH="/Applications/Docker.app/Contents/Resources/bin:$PATH"
  cd ~/aleph && docker run --rm --platform=linux/amd64 \
    -v "$(pwd):/aleph" -w /aleph/apps/bees aleph-builder \
    bash -c "export PATH=/root/avr32-toolchain-linux/bin:\$PATH && make"
  ```
- Output: `apps/bees/aleph-bees.hex`
- Current build status at `07d8be55`: clean, `text=0x2a370`.

---

## 8. Quick Reference: Who Does What

| Concern | Primary File(s) |
|---------|-----------------|
| App boot order | `app_bees.c` |
| Event dispatch (grid keys, etc.) | `handler.c` |
| Network core (ops, connections, pickle) | `net.c`, `net.h`, `net_protected.h` |
| Operator base class / registry | `op.c`, `op.h` |
| Operator memory pools | `op_pool.c`, `op_pool.h` |
| Scene orchestration | `scene.c`, `scene.h` |
| Pre-0.8 → 0.8 conversion | `scene_convert.c`, `scene_convert.h` |
| Grid/arc focus glue | `net_monome.c`, `net_monome.h` |
| Dynamic network arrays | `dynamic_network.c`, `dynamic_network.h` |
| Pickle primitives | `pickle.c`, `pickle.h` |
| Grid UI operators | `op_monome_grid_classic.c`, `op_life_classic.c`, `op_cascades.c`, `op_step.c`, `op_ww.c` |
| Arc UI operators | `op_monome_arc.c`, `op_kria.c` |

---

*End of map.*
