# Aleph Bees 0.7.1 → 0.8 Grid / CDC Investigation

> Subagent investigation tracing how grid detection and grid-op creation interact with the CDC vs FTDI transport layers, and why 0.7.1 scenes appeared to lose grid functionality on v0.8 with a CDC grid.
> Repository: `/Users/brettgershon/aleph`, branch `develop` at commit `3d63c7ad`.
> Reference 0.7.1 source tag: `bees-0.7.1`.

## TL;DR

Brett's hypothesis — "no grid op is being created because there is no grid recognized since he's using a CDC grid" — is **mostly wrong in a subtle, important way**.

Grid-op **creation** is **not gated by physical grid detection** in either 0.7.1 or 0.8. The grid op is created either at system init (0.7.1) or by `net_add_op()` / `scene_read_buf()` (0.8 scene load), both of which happen unconditionally. The thing that **is** gated by a live, enumerated grid is the **routing of hardware key/LED events to the op**: `net_monome_set_focus()` inspects `monome_device()` and only installs the grid key handler and LED buffer when it sees `eDeviceGrid`.

The actual observed failure in the 0.7.1 scenes was caused by a different mismatch:

1. 0.7.1 release scenes **do not contain a grid operator** in their pickle.
2. 0.7.1 firmware always created a grid op at init and **unconditionally** called `net_monome_set_focus(..., 1)`.
3. 0.8.x `op_mgrid_classic_init` was changed to **skip** the focus grab when `recallingScene == 1`, so a grid op loaded during scene recall never got focus.
4. Since the 0.7.1 scenes had no grid op anyway, 0.8 scene loading ended with `monomeOpFocus == NULL` and grid key events were routed to `dummyHandler`.

The Bug 9 fix in `scene.c` (add a default `eOpMonomeGridClassic` after `net_unpickle()` for pre-0.8 scenes when `monomeOpFocus == NULL`) resolves this. The remaining behavior — grid op outputs are unconnected — is correct 0.7.1 behavior, because the grid op was user-added and its connections were never serialized.

CDC enumeration works and does set `monomeConnect` / post `kEventMonomeConnect` **provided the device presents a serial string starting with `"cdc"`** and `check_monome_device_desc()` accepts it. The only transport-related risk is that a non-CDC grid (or a grid whose descriptor strings don't pass the heuristic) will fail to enumerate and therefore never post the connect event, leaving the global timer/refresh path unstarted.

## 1. How grid detection works: FTDI vs CDC

### 1.1 Common entry point: `check_monome_device_desc()`

File: `libavr32/src/monome.c`

Both FTDI and CDC setup paths call `check_monome_device_desc(manstr, prodstr, serstr)`. The function tries to identify a monome device from USB string descriptors:

- Match manufacturer `"monome"`.
- If serial starts with `"a40h"` → 40h/arduinome protocol, 8×8 grid.
- If serial starts with `"m64-"`, `"m128-"`, `"m256-"` → series protocol.
- If serial starts with `"cdc"` → **modern CDC grid**, return 1 without further setup (`cdc_setup()` later calls `monome_setup_mext()`).
- Otherwise → extended/mext protocol: issue queries over the active transport.

Key lines (`libavr32/src/monome.c`):

```c
// for CDC devices with "cdc" serial prefix, assume modern grid
if( strncmp(buf, "cdc", 3) == 0 ) {
  // modern CDC grid - assume 128 (16x8) with mext protocol
  // Note: cdc_setup() will call monome_setup_mext() which sets up
  // function pointers and posts connect event. Just return 1 here.
  return 1;
}
```

### 1.2 FTDI path

Files: `libavr32/src/usb/ftdi/ftdi.c`, `libavr32/src/usb/ftdi/ftdi.h`

- `ftdi_change(dev, plug)` posts `kEventFtdiConnect` / `kEventFtdiDisconnect`.
- `handler_FtdiConnect()` in `avr32/src/main.c` calls `ftdi_setup()`.
- `ftdi_setup()` sets `ftdiConnect = 1` and calls `check_monome_device_desc()`.
- If the device is a monome, `check_monome_device_desc()` calls `setup_series()` / `setup_40h()` / `setup_mext()` as appropriate, which call `monome_connect_write_event()` → posts `kEventMonomeConnect`.
- `handle_MonomeConnect()` in `apps/bees/src/handler.c` calls `net_monome_connect()`.
- `net_monome_connect()` sets `monomeConnect = 1` and starts the monome poll/refresh timers via `timers_set_monome()`.

### 1.3 CDC path

Files: `libavr32/src/usb/cdc/cdc.c`, `libavr32/src/usb/cdc/cdc.h`, `libavr32/src/usb/cdc/uhi_cdc.c`

- `uhi_cdc_enable()` calls `cdc_change(dev, true)`.
- `cdc_change()` sets `cdcPlugged = 1` and posts `kEventSerialConnect`.
- `handler_CdcConnect()` in `avr32/src/main.c` calls `cdc_setup()`.
- `cdc_setup()`:
  1. Opens CDC port 0 at 115200 8N1.
  2. Sets `cdcConnect = 1`.
  3. Calls `uhi_cdc_get_strings()`.
  4. Calls `check_monome_device_desc()`.
  5. If it returns 1, calls `monome_setup_mext()`.
- `monome_setup_mext()` (`libavr32/src/monome.c`):
  - Sets descriptor defaults (`eDeviceGrid`, 16×8, mext protocol, varibright, tilt).
  - Sets `use_cdc = 1` so the transport layer routes to `cdc_write()` / `cdc_read()`.
  - Calls `set_funcs()` and `monome_connect_write_event()` → posts `kEventMonomeConnect`.

Important note: the **CDC grid is assumed to be a modern grid**; it does not issue the mext attribute query inside `setup_mext()`. Size is defaulted to 128 and may be refined by later protocol traffic.

### 1.4 Boot-time re-posting of connect events

File: `avr32/src/main.c`

After `app_launch()` finishes, the main loop re-sends any connect events that arrived before the app assigned its own handlers:

```c
if(ftdiConnect)  { e1.type = kEventFtdiConnect;    event_post(&e1); }
if(cdcConnect)   { e1.type = kEventSerialConnect;  event_post(&e1); }
if(monomeConnectMain) { e2.type = kEventMonomeConnect; event_post(&e2); }
```

`monomeConnectMain` is set by `handler_MonomeConnect()` in `main.c`. `cdcConnect` is set inside `cdc_setup()`.

## 2. Grid-op creation vs physical grid detection

### 2.1 0.7.1 behavior: unconditional creation at init

File: `bees-0.7.1:apps/bees/src/ops/op_monome_grid_raw.c`

0.7.1 had a single grid operator type, `eOpMonomeGridRaw` (op string `"GRID"`). Its init:

```c
void op_mgrid_raw_init(void* mem) {
  // ... setup op structure ...
  op->focus = OP_ONE;
  net_monome_set_focus(&(op->monome), 1);   // ALWAYS called
}
```

The `net_monome_set_focus()` call is **unconditional** — it does not check whether a grid is connected. However, `net_monome_set_focus()` itself **does** check the connected device type:

File: `bees-0.7.1:apps/bees/src/net_monome.c`:

```c
void net_monome_set_focus(op_monome_t* op_monome, u8 focus) {
  eMonomeDevice dev = monome_dev_type();
  if(focus > 0) {
    if(dev == eDeviceGrid) {
      monome_grid_key_handler = op_monome->handler;
      op_monome->op->focus = 1;   // 0.7.1 used direct field, not pointer
    } else if(dev == eDeviceArc) {
      monome_ring_enc_handler = op_monome->handler;
    } else {
      // fallback: set both handlers by default
      monome_grid_key_handler = op_monome->handler;
      monome_ring_enc_handler = op_monome->handler;
    }
    monomeOpFocus = op_monome;
  }
}
```

So in 0.7.1:

- If no grid was connected, the op was created but `monome_grid_key_handler` might be set to a grid handler even though `dev == eDeviceNumDevices` (the fallback branch).
- As soon as a grid connected, `kEventMonomeConnect` fired and `net_monome_connect()` started timers. The existing focus state meant key events would flow.

### 2.2 0.8 behavior: focus deferred during scene recall

File: `apps/bees/src/ops/op_monome_grid_classic.c`

0.8 renamed the operator `eOpMonomeGridClassic` (still op string `"GRID"`) and added a second raw variant `eOpMonomeGridRaw` (op string `"GRIDRW"`). The classic init changed the focus logic:

```c
void op_mgrid_classic_init(void* mem) {
  // ... setup op structure ...
  op->focus = OP_ONE;
  if(!recallingScene) {
    net_monome_set_focus(&(op->monome), 1);
  }
}
```

And the unpickle function deliberately does **not** restore focus:

```c
const u8* op_mgrid_classic_unpickle(...) {
  // ... read focus, tog, mono, 256-byte LED buffer ...
  // Don't restore focus during scene recall
  // if(mgrid->focus > 0) { net_monome_set_focus(...); }
  return src;
}
```

This means:

- When `recallingScene == 1` (inside the operator loop of `net_unpickle()`), a grid op loaded from a scene gets `focus = 1` but **does not** grab `monomeOpFocus`.
- `recallingScene` is set back to 0 **after** the operator loop, at which point `scene_read_buf()` can safely create/restore focus.

### 2.3 Scene files do not contain a grid op

The `diag-0.7.1-scene-dump` firmware (branch based on `bees-0.7.1`) dumped network state after `net_unpickle()`. The definitive finding in `.context/scene_dump_analysis.md`:

> **NO scene contains a GRID op (type=5).** Confirmed across all dumps in both captures. The grid op was never saved in 0.7.1 scene pickles.

Examples from `.context/STATE.md`:

- `life.scn`: 20 ops, IDs = `[1,1,1,1,0,0,0,0,0,0,7,9,24,8,3,3,12,2,26,12]` — no `5`.
- `stepwaves.scn`: 23 ops, IDs = `[1,1,1,1,0,0,0,0,0,0,7,9,34,8,2,2,3,3,2,12,12,18,3]` — no `5`.

Because 0.7.1 `net_pickle()` pickles **all** operators in `net->ops[]`, a grid op saved in a scene would appear as ID `5`. Its absence is conclusive: the 0.7.1 release scenes were created without a grid op in the network.

### 2.4 Why did grid work in 0.7.1 then?

Because 0.7.1 created the grid op unconditionally during system initialization or at runtime, separate from the scene. The user manually added the grid op and wired it; if they then saved a scene **without** the grid op in the network, the scene itself had no grid functionality, and the user would re-add the grid op after loading. This matches the observed 0.8 behavior after Bug 9 was fixed: the grid op is present and LEDs respond, but its outputs are unconnected because the connections were never in the scene file.

## 3. Scene compatibility / conversion layer

### 3.1 Version detection

File: `apps/bees/src/scene.c`

```c
needsConnectionRemapping = (sceneData->desc.beesVersion.maj == 0 && sceneData->desc.beesVersion.min < 8) ? 1 : 0;
```

The original code checked `min == 7`, but the 0.7.1 release scenes embed older beesVersion values (0.4.x/0.5.x), so it never triggered. The fix checks any pre-0.8 minor version.

### 3.2 Converter (`scene_convert_v07_to_v08`)

File: `apps/bees/src/scene_convert.c`

The converter rewrites the 256-entry output-node array because six operators gained an extra dummy output in 0.8:

- `eOpBignum` (26)
- `eOpScreen` (27)
- `eOpMidiOutNote` (32)
- `eOpBars` (37)
- `eOpBars8` (48)
- `eOpMidiOutCC` (49)

It uses fixed 0.7.1 operator state-size and output-count tables to walk the operator region, then inserts dummy `-1` output slots before the real outputs of those operators. Input targets are unchanged; only output indices shift.

It does **not** convert operator state data. Operators with mismatched pickle sizes are handled later in `net_unpickle()` by skipping the old-sized state bytes.

### 3.3 Pickle-size mismatch handling

File: `apps/bees/src/net.c`

```c
if(needsConnectionRemapping && scene_convert_op_pickle_mismatch((u8)id)) {
  u8 skip = scene_convert_op_state_size_071((u8)id);
  src += skip;
} else if(op->unpickle != NULL) {
  src = (*(op->unpickle))(op, src);
}
```

This is why a grid op that *was* present in a 0.7.1 scene would keep default state: its 6 bytes of 0.7.1 state are skipped, and the 0.8 `op_mgrid_classic_unpickle` (which expects 262 bytes: focus/tog/mono + 256 LED bytes) is not called.

### 3.4 Default grid-op creation for pre-0.8 scenes

File: `apps/bees/src/scene.c` (Bug 9 fix)

```c
u8 wasPre08Scene = needsConnectionRemapping;
needsConnectionRemapping = 0;
// ...
if(wasPre08Scene && monomeOpFocus == NULL) {
    print_dbg("\r\n no grid op in scene; adding default GRID op");
    net_add_op(eOpMonomeGridClassic);
}
```

At this point `recallingScene == 0`, so `op_mgrid_classic_init` calls `net_monome_set_focus(..., 1)`, giving the new grid op focus. This matches the 0.7.1 runtime behavior of always having a grid op available.

## 4. Could a missing CDC grid cause the grid op to never be created?

No. The grid op is created by `net_add_op(eOpMonomeGridClassic)` in `scene.c` regardless of whether a physical grid is present. The only grid-detection-gated behavior is:

1. `net_monome_connect()` setting `monomeConnect = 1` and starting timers.
2. `net_monome_set_focus()` choosing whether to install `monome_grid_key_handler` and `monomeLedBuffer` based on `monome_device()`.

If a CDC grid is **not** enumerated, the following chain is broken:

- `cdc_change()` never fires → `cdc_setup()` never runs → `monome_setup_mext()` never runs → `kEventMonomeConnect` never posts → `monomeConnect` stays `0` → `timers_set_monome()` never called.

But even without the connect event, if `scene.c` adds a default grid op, the op itself exists. The failure mode is:

- Grid key events never arrive (no CDC RX path active) OR arrive but go to `dummyHandler` because `monomeOpFocus` is `NULL`.
- In the fixed code, `monomeOpFocus` is set, so if the CDC grid enumerates correctly, keys and LEDs work.

The real problem observed with the 0.7.1 scenes was the **focus-not-set-during-recall** issue combined with the **absence of a grid op in the pickle**, not CDC enumeration.

## 5. Key identifiers and file paths

### Code paths

- FTDI transport: `libavr32/src/usb/ftdi/ftdi.c`, `libavr32/src/usb/ftdi/ftdi.h`
- CDC transport: `libavr32/src/usb/cdc/cdc.c`, `libavr32/src/usb/cdc/cdc.h`, `libavr32/src/usb/cdc/uhi_cdc.c`
- Monome abstraction / detection: `libavr32/src/monome.c`, `libavr32/src/monome.h`
- Main event handlers: `avr32/src/main.c`
- Bees handlers: `apps/bees/src/handler.c`
- Bees monome glue: `apps/bees/src/net_monome.c`, `apps/bees/src/net_monome.h`
- Grid op 0.8: `apps/bees/src/ops/op_monome_grid_classic.c`
- Grid op 0.7.1: `apps/bees/src/ops/op_monome_grid_raw.c` (via `git show bees-0.7.1:...`)
- Network unpickle / scene integration: `apps/bees/src/net.c`
- Scene load: `apps/bees/src/scene.c`
- Scene converter: `apps/bees/src/scene_convert.c`

### Exact identifiers

- `eOpMonomeGridClassic` — 0.8 grid operator (op string `"GRID"`).
- `eOpMonomeGridRaw` — 0.8 raw grid operator; in 0.7.1 this was the only grid op (`eOpMonomeGridRaw`, ID 5, op string `"GRID"`).
- `monomeConnect` — global bool in `net_monome.c`.
- `cdcConnect` / `ftdiConnect` — flags in `cdc.c` / `ftdi.c`.
- `monomeOpFocus` — pointer to the focused grid op; `NULL` means no grid op has focus.
- `monome_grid_key_handler` / `monome_ring_enc_handler` — function pointers, default to `dummyHandler`.
- `recallingScene` — global u8; grid op init skips focus grab when set.
- `needsConnectionRemapping` — set by `scene_read_buf()` for pre-0.8 scenes.
- `check_monome_device_desc()` — common descriptor matcher.
- `monome_setup_mext()` — CDC grid setup path.
- `net_monome_set_focus()` — sets grid/arc handler and `monomeOpFocus`.
- `kEventFtdiConnect`, `kEventSerialConnect`, `kEventMonomeConnect` — event types from `libavr32/src/events.h`.
- `DEFAULT_SCENE_NAME` = `"default"`, `CLEAN_SCENE_NAME` = `"clean"`.

## 6. What was missed in the CDC hypothesis

The CDC-grid-not-recognized theory misses three things:

1. **Grid-op creation is not detection-gated.** Whether a grid is connected or not, `net_add_op()` can create a grid op. The failure mode of a missing CDC grid is "no key events arrive / no LED refresh", not "no grid op exists".

2. **The 0.7.1 scenes don't contain a grid op at all.** The scene dump from diagnostic 0.7.1 firmware proved this conclusively. Therefore any theory that assumes the scene file should have loaded a grid op is wrong.

3. **0.8 `op_mgrid_classic_init` defers focus during recall.** Even if the scenes *had* contained a grid op, the op would be loaded with `recallingScene == 1` and would not grab focus. After `recallingScene` was cleared, `monomeOpFocus` would still be `NULL` unless the scene loading code (or another mechanism) explicitly restored focus. The Bug 9 fix does this explicitly for pre-0.8 scenes.

A secondary miss is that the 0.8 `net_monome_set_focus()` now also switches the global `monomeLedBuffer` to the focused op's `opLedBuffer` (0.7.1 did not do this; it used the global `monomeLedBuffer` directly). This means grid LED state is per-op in 0.8. If a default grid op is added after scene load, its `opLedBuffer` is zeroed from `net_monome_init()`, so LEDs start blank — but key presses will still work and toggle LEDs locally.

## 7. Recommendations / open questions

1. **Keep the Bug 9 fix.** Adding a default grid op for pre-0.8 scenes is the correct way to reproduce 0.7.1 runtime behavior.

2. **Consider scanning for existing grid ops before adding a default one.** `.context/STATE.md` notes that if a 0.7.1 scene *did* contain a grid op, the current fix creates a second grid op because the first one loaded without focus. A scan for any op with `eOpFlagMonomeGrid` and `monomeOpFocus == NULL` would avoid duplication.

3. **Orphaned output targets.** The converter could clean stale output targets (targets pointing to input indices beyond `numIns`) to `-1`, since these are leftover from deleted ops and are not meaningful after conversion.

4. **CDC enumeration sanity.** The current CDC detection assumes serial prefix `"cdc"`. If a future CDC grid uses a different serial prefix, `check_monome_device_desc()` will fall through to the mext query path. That path is still transport-abstracted via `monome_transport_*`, but `use_cdc` is only set inside `monome_setup_mext()`. A grid that falls into `setup_mext()` via CDC would need `use_cdc` to be forced true, or the FTDI transport functions would be called instead. This is a latent bug for non-`"cdc"` serial CDC grids.

5. **Document user workflow.** Because 0.7.1 scenes never saved grid connections, users must manually wire `GRID/Col`, `GRID/Row`, and `GRID/Val` after loading a converted scene. This matches 0.7.1 behavior and is not a bug.
