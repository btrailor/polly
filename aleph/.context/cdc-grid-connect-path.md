# Aleph Bees — Full Grid Connect / Focus / LED Path: FTDI vs CDC

> Investigation completed: 2026-08-01 18:50 EDT  
> Repository: `/Users/brettgershon/aleph`, branch `develop`, commit `07d8be55`  
> Reference 0.7.1 source tag: `bees-0.7.1`  

## TL;DR

**The CDC transport is not the reason grid functionality broke for pre-0.8 scenes.** Both FTDI and CDC grids post the same `kEventMonomeConnect` event and the Bees app handler treats them identically. The actual regression is entirely in **scene-load focus management**:

1. In 0.7.1, grid-native operators (`Life`, `Cascades`) **unconditionally** called `net_monome_set_focus(..., 1)` during their `init`, so the scene's own operator owned the grid immediately after load.
2. In 0.8.x, commit `1fceab98` added `if(!recallingScene)` guards to prevent focus-stealing during scene recall.
3. Pre-0.8 scenes skip `*_unpickle()` for mismatched operators (including `Life`/`Cascades`), so the fallback focus restoration in `*_unpickle` never runs.
4. The result: after loading a pre-0.8 scene, `monomeOpFocus == NULL`, grid key events go to `dummyHandler`, and no LEDs update.
5. The current `07d8be55` fix only restores focus for `eOpLifeClassic`/`eOpCascades`. Scenes like `stepwaves.scn` that rely on `eOpStep` (default `focus = 0`) or a generic `GRID` op therefore still have no focused grid controller.

**No part of the hardware connect path creates a grid op or sets focus.** The connect event only starts the monome poll/refresh timers. Focus must already be established by scene-load-time operator init, user-added operator, or a saved connection driving a `FOCUS` input.

---

## 1. Common Monome Detection Layer

### 1.1 `libavr32/src/monome.c`

Both FTDI and CDC setup paths end up in `check_monome_device_desc()`:

```c
u8 check_monome_device_desc(char* mstr, char* pstr, char* sstr)
```

This function:
- Detects whether strings are Unicode (FTDI) or ASCII (CDC) by checking `mstr[1] == 0`.
- Matches manufacturer `"monome"`.
- For serial prefixes:
  - `"a40h"` → `setup_40h(8,8)`
  - `"m64-"` / `"m128-"` / `"m256-"` → `setup_series(...)`
  - `"cdc"` → returns 1 immediately (CDC setup will call `monome_setup_mext()`)
  - anything else → `setup_mext()` (issues mext attribute queries)

Each successful setup path calls `monome_connect_write_event()` which posts `kEventMonomeConnect`.

### 1.2 Transport abstraction

`monome.c` uses function pointers selected by `set_funcs()`:

```c
static inline void set_funcs(void) {
  monome_read_serial = readSerialFuncs[mdesc.protocol];
  monome_grid_map    = gridMapFuncs[mdesc.protocol];
  monome_grid_level_map = gridMapFuncs[mdesc.protocol];
  monome_ring_map    = ringMapFuncs[mdesc.protocol];
  monome_set_intense = intenseFuncs[mdesc.protocol];
  monome_refresh       = refreshFuncs[mdesc.device == eDeviceArc];
}
```

Transport read/write is further abstracted:

```c
static u8 use_cdc = 0;

static inline void monome_transport_write(u8* data, u8 bytes) {
  if(use_cdc) { cdc_write(data, bytes); } else { ftdi_write(data, bytes); }
}
extern void monome_transport_read(void) {
  if(use_cdc) { cdc_read(); } else { ftdi_read(); }
}
```

`use_cdc` is set **only inside `monome_setup_mext()`**. A CDC grid that falls into `setup_mext()` via a non-`"cdc"` serial prefix would have `use_cdc == 0` and call FTDI transport functions — a latent bug, but not the observed one.

---

## 2. FTDI Grid Connect Path (0.7.1 and 0.8)

### 2.1 USB host enumeration

File: `libavr32/src/usb/ftdi/uhi_ftdi.c`

- `uhi_ftdi_install()` matches VID/PID `FTDI_VID`/`FTDI_PID`.
- Allocates bulk IN/OUT endpoints.
- Returns `UHC_ENUM_SUCCESS`.

### 2.2 Enable / connect event

File: `libavr32/src/usb/ftdi/uhi_ftdi.c`

```c
void uhi_ftdi_enable(uhc_device_t* dev) {
  // ... set bit mode, line properties, baud rate ...
  delay_ms(200);
  ftdi_change(dev, true);
}
```

### 2.3 `ftdi_change()` → event post

File: `libavr32/src/usb/ftdi/ftdi.c`

```c
void ftdi_change(uhc_device_t* dev, u8 plug) {
  if(plug) {
    e.type = kEventFtdiConnect;
  } else {
    ftdiConnect = 0;
    e.type = kEventFtdiDisconnect;
  }
  event_post(&e);
}
```

### 2.4 Main firmware handler

File: `avr32/src/main.c`

```c
static void handler_FtdiConnect(s32 data) {
  if(!launch) { ftdiConnect = 1; }
  ftdi_setup();
}
```

### 2.5 `ftdi_setup()` → descriptor check → monome setup

File: `libavr32/src/usb/ftdi/ftdi.c`

```c
void ftdi_setup(void) {
  ftdiConnect = 1;
  ftdi_get_strings(&manstr, &prodstr, &serstr);
  check_monome_device_desc(manstr, prodstr, serstr);
}
```

For a modern FTDI grid whose serial doesn't match series/40h, `check_monome_device_desc()` falls through to `setup_mext()`, which:
- Issues mext attribute queries over `ftdi_write()`/`ftdi_read()` (`use_cdc == 0`).
- Sets `mdesc.device = eDeviceGrid`, rows/cols, protocol.
- Calls `set_funcs()`.
- Calls `monome_connect_write_event()` → posts `kEventMonomeConnect`.

### 2.6 `handler_MonomeConnect()` in main

File: `avr32/src/main.c`

```c
static void handler_MonomeConnect(s32 data) {
  if (!launch) { monomeConnectMain = 1; }
}
```

**It only stores a flag.** It does not create ops, set focus, or send LED data.

### 2.7 Re-post after app launch

File: `avr32/src/main.c`, in `check_startup()` after `app_launch()` succeeds:

```c
if(ftdiConnect)  { e1.type = kEventFtdiConnect;    event_post(&e1); }
if(cdcConnect)   { e1.type = kEventSerialConnect;  event_post(&e1); }
if(monomeConnectMain) { e2.type = kEventMonomeConnect; event_post(&e2); }
```

### 2.8 Bees app handler

File: `apps/bees/src/handler.c`

```c
static void handle_MonomeConnect(s32 data) {
  net_monome_connect();
  print_dbg("\r\n received MonomeConnect event in BEES");
}
```

### 2.9 `net_monome_connect()`

File: `apps/bees/src/net_monome.c`

```c
void net_monome_connect(void) {
  if(monomeConnect != 1) {
    monomeConnect = 1;
    timers_set_monome();
  }
}
```

This starts the monome timers (poll every 1 tick, refresh every 50 ticks). It does **not** touch `monomeOpFocus`, `monome_grid_key_handler`, or create operators.

---

## 3. CDC Grid Connect Path (0.8)

### 3.1 USB host enumeration

File: `libavr32/src/usb/cdc/uhi_cdc.c`

- `uhi_cdc_install()` accepts VID `0x16c0` (monome) or `0x0483` (STM32 grids).
- Finds CDC COMM (ACM) and CDC DATA interfaces.
- Allocates bulk IN/OUT endpoints.
- Returns `UHC_ENUM_SUCCESS`.

### 3.2 Enable / connect event

File: `libavr32/src/usb/cdc/uhi_cdc.c`

```c
void uhi_cdc_enable(uhc_device_t* dev) {
  print_dbg("\r\n CDC device enabled");
  delay_ms(100);
  cdc_change(dev, true);
}
```

### 3.3 `cdc_change()` → event post

File: `libavr32/src/usb/cdc/cdc.c`

```c
void cdc_change(uhc_device_t* dev, u8 plug) {
  static u8 lastPlug = 0xff;
  if(plug == lastPlug) { return; }
  lastPlug = plug;

  if(plug) {
    cdcPlugged = 1;
    e.type = kEventSerialConnect;
  } else {
    cdcConnect = 0;
    e.type = kEventSerialDisconnect;
  }
  event_post(&e);
}
```

Note: CDC uses `kEventSerialConnect`, not `kEventCdcConnect`.

### 3.4 Main firmware handler

File: `avr32/src/main.c`

```c
static void handler_CdcConnect(s32 data) {
  if(!launch) { cdcConnect = 1; }
  cdc_setup();
}
```

### 3.5 `cdc_setup()` → descriptor check → `monome_setup_mext()`

File: `libavr32/src/usb/cdc/cdc.c`

```c
void cdc_setup(void) {
  usb_cdc_line_coding_t conf = {
    .dwDTERate   = 115200,
    .bCharFormat = CDC_STOP_BITS_1,
    .bParityType = CDC_PAR_NONE,
    .bDataBits   = 8
  };

  if (!uhi_cdc_open(0, &conf)) {
    print_dbg("\r\n CDC setup: failed to open port");
    return;
  }

  cdcConnect = 1;
  uhi_cdc_get_strings(&manstr, &prodstr, &serstr);
  result = check_monome_device_desc(manstr, prodstr, serstr);

  if(result) {
    print_dbg("\r\n CDC setup: monome device detected");
    monome_setup_mext();
  }
}
```

### 3.6 `monome_setup_mext()`

File: `libavr32/src/monome.c`

```c
void monome_setup_mext(void) {
  rxBytes = 0;
  mdesc.device = eDeviceGrid;
  mdesc.rows = 8;
  mdesc.cols = 16;
  mdesc.protocol = eProtocolMext;
  mdesc.vari = 1;
  mdesc.tilt = 1;
  use_cdc = 1;                 // ← critical: routes transport to CDC
  set_funcs();
  monome_connect_write_event(); // ← posts kEventMonomeConnect
}
```

From this point onward the CDC path is **identical** to the FTDI path:
- `kEventMonomeConnect` is posted.
- `handler_MonomeConnect()` in `main.c` stores `monomeConnectMain`.
- After app launch, the event is re-posted.
- `handle_MonomeConnect()` in `apps/bees/src/handler.c` calls `net_monome_connect()`.
- `timers_set_monome()` starts poll/refresh.

**No difference in the connect handler chain affects focus or LED initialization.**

---

## 4. `setup_mext()` vs `monome_setup_mext()` — Key Difference

| Aspect | `setup_mext()` (FTDI / non-CDC fallthrough) | `monome_setup_mext()` (CDC) |
|---|---|---|
| Called from | `check_monome_device_desc()` when serial is not series/40h/"cdc" | `cdc_setup()` after `check_monome_device_desc()` returns 1 for "cdc" |
| Queries device | Yes — sends mext attribute queries and reads response | No — assumes modern grid, 128 size |
| Sets `use_cdc` | **No** (commented out: `use_cdc = 1; // REMOVED`) | **Yes** (`use_cdc = 1;`) |
| Posts connect event | Yes (`monome_connect_write_event()`) | Yes (`monome_connect_write_event()`) |
| Default size | Determined by query | 16×8 assumed |

**The only functional difference** is `use_cdc`, which selects the transport read/write functions. Both post `kEventMonomeConnect`.

A CDC grid whose serial string does **not** start with `"cdc"` would fall through to `setup_mext()` and **not** set `use_cdc`, causing the transport layer to call FTDI functions. This is a latent bug for non-standard CDC grids, but the current monome CDC grids use the `"cdc"` prefix.

---

## 5. Grid Op Auto-Creation and Focus

### 5.1 No auto-creation on connect

There is **no code** in any connect handler that:
- Scans existing operators for grid-native ops.
- Creates a `GRID` op if none exists.
- Calls `net_monome_set_focus()`.
- Sends initial LED data to the grid.

The connect chain is purely:

```
enumerate → post transport event → setup transport → post kEventMonomeConnect
→ start timers
```

### 5.2 Where focus actually comes from: operator init

File: `apps/bees/src/ops/op_life_classic.c`

```c
void op_life_classic_init(void* mem) {
  // ... setup op structure ...
  life->focus = 1;
  // ...
  if(!recallingScene) {
    net_monome_set_focus(&(life->monome), 1);
  }
}
```

File: `apps/bees/src/ops/op_cascades.c`

```c
op->focus = OP_ONE;
if(!recallingScene) {
  net_monome_set_focus(&(op->monome), 1);
}
```

File: `apps/bees/src/ops/op_step.c`

```c
op->focus = 0; //OP_ONE;
if(!recallingScene) {
  net_monome_set_focus(&(op->monome), 1);  // focus == 0, so effectively no-op
}
```

File: `apps/bees/src/ops/op_ww.c`

```c
// ...
if(!recallingScene) {
  net_monome_set_focus( &(op->monome), 1);  // focus == 0, so no-op
}
```

### 5.3 `net_monome_set_focus()` assigns handler + LED buffer

File: `apps/bees/src/net_monome.c`

```c
void net_monome_set_focus(op_monome_t* op_monome, u8 focus) {
  eMonomeDevice dev = monome_device();

  if(focus > 0) {
    if((monomeOpFocus != NULL) && (monomeOpFocus != op_monome)) {
      *(monomeOpFocus->focus) = 0;
    }
    if(dev == eDeviceGrid) {
      monome_grid_key_handler = op_monome->handler;
      monomeLedBuffer = op_monome->opLedBuffer;
      monome_set_quadrant_flag(0);
      monome_set_quadrant_flag(1);
    } else if(dev == eDeviceArc) {
      monome_ring_enc_handler = op_monome->handler;
    } else {
      // no device yet known: set both handlers by default
      monome_grid_key_handler = op_monome->handler;
      monome_ring_enc_handler = op_monome->handler;
    }
    monomeOpFocus = op_monome;
    *(op_monome->focus) = 1;
  } else {
    // ... release handler / buffer ...
  }
}
```

**Important:** in 0.8.x, `monomeLedBuffer` is switched to the focused op's `opLedBuffer`. In 0.7.1 there was a single global `monomeLedBuffer`; operators wrote directly to it. The 0.8 per-op buffer means that even if a grid connects, the **visible** LED buffer depends on which operator currently has focus.

---

## 6. Scene Load Focus Regression

### 6.1 `net_unpickle()` sets `recallingScene = 1`

File: `apps/bees/src/net.c`

```c
u8 recallingScene = 0;

// ...

recallingScene = 1;
for(i=0; i<count; ++i) {
  src = unpickle_32(src, &val);
  id = (op_id_t)val;

  if(net_add_op(id) < 0) { ... }

  op = net->ops[net->numOps - 1];

  if(needsConnectionRemapping && scene_convert_op_pickle_mismatch((u8)id)) {
    u8 skip = scene_convert_op_state_size_071((u8)id);
    src += skip;              // ← skips *_unpickle for mismatched ops
  } else if(op->unpickle != NULL) {
    src = (*(op->unpickle))(op, src);
  }
}
recallingScene = 0;
```

### 6.2 `net_add_op()` → `op_init()` calls guarded focus grab

File: `apps/bees/src/net.c`

```c
s16 net_add_op(op_id_t opId) {
  // ... allocate from op pool ...
  if(op_init(op, opId) < 0) { ... }
  // ... add to net->ops[], connect in/out nodes ...
}
```

Because `recallingScene == 1` during the loop, `op_life_classic_init()` and `op_cascades_init()` **do not** call `net_monome_set_focus(..., 1)`.

### 6.3 Pickle mismatch skips `*_unpickle()` focus restoration

File: `apps/bees/src/scene_convert.c`

The mismatch list includes `eOpLifeClassic` and `eOpCascades`. Their 0.7.1 state bytes are skipped, so the 0.8 `*_unpickle()` functions — which restore focus from saved state — are **not called**.

### 6.4 Post-`net_unpickle()` focus fix (`07d8be55`)

File: `apps/bees/src/scene.c`

```c
u8 wasPre08Scene = needsConnectionRemapping;
needsConnectionRemapping = 0;

// ... error check ...

if(wasPre08Scene && monomeOpFocus == NULL) {
  for(i=0; i<net->numOps; ++i) {
    op_t* op = net->ops[i];
    if(op->flags & (1 << eOpFlagMonomeGrid)) {
      if(op->type == eOpLifeClassic || op->type == eOpCascades) {
        if(op->type == eOpLifeClassic) {
          net_monome_set_focus(&(((op_life_classic_t*)op)->monome), 1);
        } else {
          net_monome_set_focus(&(((op_cascades_t*)op)->monome), 1);
        }
        break;
      }
    }
  }
}
```

This restores 0.7.1 behavior for `Life`/`Cascades` scenes. It does **not**:
- Restore focus for `eOpMonomeGridClassic`/`eOpMonomeGridRaw` if one happens to be in a scene.
- Create a generic `GRID` op fallback for scenes without `Life`/`Cascades`.

Therefore `stepwaves.scn` (contains `eOpStep`, default `focus = 0`) ends with `monomeOpFocus == NULL` and grid does not work.

---

## 7. LED Initialization Path

### 7.1 Where initial lights come from

1. **Operator `init()` draws into its own `opLedBuffer`.**
   - `op_life_classic_init()` calls `life_init(life)`, which may set LEDs.
   - `op_cascades_init()` calls `op_cascades_redraw(&(op->monome))`.
   - `op_step_init()` sets some LEDs directly:
     ```c
     op->monome.opLedBuffer[monome_xy_idx(0, 0)] = 15;
     op->monome.opLedBuffer[monome_xy_idx(0, 2)] = 15;
     for(i=0;i<op->size;i++) {
       op->monome.opLedBuffer[monome_xy_idx(i, 1)] = 15;
       op->monome.opLedBuffer[monome_xy_idx(i, 3)] = 15;
     }
     monome_set_quadrant_flag(0);
     ```
   - `op_ww_init()` calls `op_ww_redraw(&op->monome)`.

2. **Focus determines which buffer is visible.**
   - `net_monome_set_focus()` assigns `monomeLedBuffer = op_monome->opLedBuffer` for grid devices.
   - Until focus is set, `monomeLedBuffer` stays as `defaultLedBuffer` (all zeros after `init_monome()`).

3. **The refresh timer sends the visible buffer.**
   - `monome_refresh_timer_callback()` posts `kEventMonomeRefresh` when `monomeFrameDirty > 0`.
   - `handler_MonomeRefresh()` in `main.c` calls `(*monome_refresh)()`.
   - For a grid, `monome_refresh` points to `monome_grid_refresh()`, which calls `monome_grid_map()` for dirty quadrants.
   - `monome_grid_map()` sends `monomeLedBuffer` out via the selected transport.

### 7.2 CDC vs FTDI LED initialization

**There is no difference.** Once `monome_setup_mext()` has run:
- `use_cdc` selects `cdc_write()` for transport output.
- `monome_refresh` points to `monome_grid_refresh()`.
- `monome_grid_map` points to `grid_map_mext()`.
- The refresh timer drives the same LED update path regardless of transport.

The only way a CDC grid would get different LED behavior is if:
- It never enumerated (`uhi_cdc_install()` rejected the device), so `kEventMonomeConnect` never fired and timers never started.
- `monomeOpFocus` is `NULL`, so `monomeLedBuffer` remains the zeroed `defaultLedBuffer`.

Both of those are focus/enumeration issues, not transport-specific LED logic.

---

## 8. Exact Answers to Brett's Questions

### A. FTDI grid connect path (0.7.1)

- **Detection:** `uhi_ftdi_install()` matches VID/PID; `uhi_ftdi_enable()` calls `ftdi_change()` → posts `kEventFtdiConnect`.
- **Connect handler:** `handler_FtdiConnect()` in `main.c` calls `ftdi_setup()`.
- **`ftdi_setup()`:** gets string descriptors and calls `check_monome_device_desc()` → `setup_mext()` → `monome_connect_write_event()` → posts `kEventMonomeConnect`.
- **Bees handler:** `handle_MonomeConnect()` calls `net_monome_connect()` → sets `monomeConnect = 1` and starts timers.
- **Does it create an op? Set focus? Send LED data?** **No.** None of the connect handlers create ops, set focus, or send LEDs.
- **Does it iterate ops and call connect/init?** **No.** There is no per-op connect callback. Grid functionality depends on whatever operator already grabbed focus earlier (usually during scene load).

### B. CDC grid connect path (0.8)

- **Detection:** `uhi_cdc_install()` accepts monome/STM32 VID; `uhi_cdc_enable()` calls `cdc_change()` → posts `kEventSerialConnect`.
- **Connect handler:** `handler_CdcConnect()` in `main.c` calls `cdc_setup()`.
- **`cdc_setup()`:** opens CDC port, gets strings, calls `check_monome_device_desc()`, and if it returns 1 calls `monome_setup_mext()` → posts `kEventMonomeConnect`.
- **Is it the same event?** Yes, both paths eventually post `kEventMonomeConnect`. CDC uses `kEventSerialConnect` as an intermediate transport event, but the monome-level event is the same.
- **Does it go through the same handler?** Yes, `kEventMonomeConnect` is handled by `handler_MonomeConnect()` in `main.c` and then `handle_MonomeConnect()` in `apps/bees/src/handler.c`.
- **Anything different that skips focus/LED init?** **No.** The CDC path sets `use_cdc = 1` and assumes 128 size, but otherwise posts the same connect event and starts the same timers.

### C. Grid op auto-creation on connect

- **Does the system scan existing ops and set focus on connect?** **No.**
- **Is there an `op->connect` or `op->handler` callback on grid connect?** **No.** The only grid-related callbacks are the per-op `monome.handler` function pointer, which is installed into `monome_grid_key_handler` by `net_monome_set_focus()`.
- **Does the connect handler look at `monomeOpFocus` and create/restore focus if NULL?** **No.** The connect handler ignores `monomeOpFocus` entirely.

### D. LED initialization

- **What sends initial grid lights?** The focused op's `init()` or `redraw()` sets values in its `opLedBuffer`. After focus is set, `monomeLedBuffer` points to that buffer. The refresh timer then sends dirty quadrants via `monome_grid_refresh()`.
- **Would a CDC grid get the same LED init as FTDI?** Yes, once `monome_setup_mext()` has run and timers are started, the refresh path is identical.

### E. `setup_mext()` vs `monome_setup_mext()`

- `setup_mext()` queries the device for attributes and **does not** set `use_cdc`.
- `monome_setup_mext()` assumes a modern 128 grid, **does** set `use_cdc = 1`, and is called only from the CDC path.
- Both call `set_funcs()` and `monome_connect_write_event()`.
- Neither skips anything relevant to focus or LED init.

---

## 9. Why 0.7.1 "Just Worked"

### 9.1 Life/Cascades grabbed focus unconditionally

From `bees-0.7.1:apps/bees/src/ops/op_life.c`:

```c
void op_life_init(void* mem) {
  // ...
  life->focus = 1;
  // ...
  net_monome_set_focus(&(life->monome), 1);  // no guard
}
```

From `bees-0.7.1:apps/bees/src/ops/op_cascades.c`:

```c
op->focus = OP_ONE;
net_monome_set_focus(&(op->monome), 1);      // no guard
```

When `life.scn` loaded, the `Life` operator immediately owned the grid handler and LED buffer. Plugging in a grid later simply started the timers; key events already had a destination.

### 9.2 Release scenes did not contain a GRID op

Diagnostic dumps from `diag-0.7.1-scene-dump` branch confirmed:

- `life.scn`: IDs `[1,1,1,1,0,0,0,0,0,0,7,9,24,8,3,3,12,2,26,12]` — contains `eOpLife` (24), no GRID (5).
- `stepwaves.scn`: IDs `[1,1,1,1,0,0,0,0,0,0,7,9,34,8,2,2,3,3,2,12,12,18,3]` — contains `eOpStep` (34), no GRID (5), no Cascades (36).

The grid functionality came from the scene's grid-native operator, not from a serialized GRID op.

---

## 10. Current `07d8be55` Behavior vs Needed Fix

### 10.1 What `07d8be55` does

- After `net_unpickle()`, if the scene was pre-0.8 and `monomeOpFocus == NULL`, scan operators.
- If a grid-native operator is `eOpLifeClassic` or `eOpCascades`, call `net_monome_set_focus(..., 1)`.
- **No generic GRID op fallback.**

### 10.2 What this breaks

- `stepwaves.scn` and any other pre-0.8 scene built around `eOpStep` or `eOpWW` (which default to `focus = 0`) will have no focused grid controller after load.
- Any pre-0.8 scene that happens to contain an explicit `eOpMonomeGridClassic` (rare) will also not have focus restored.

### 10.3 Recommended fix

In `apps/bees/src/scene.c`, keep the Life/Cascades restoration but also:
1. Handle `eOpMonomeGridClassic` / `eOpMonomeGridRaw` if present in the scene.
2. Restore the generic `GRID` op fallback for pre-0.8 scenes that still have no focused grid op after the scan.

The generic fallback reproduces 0.7.1 runtime behavior: users could always add a GRID op manually after load, and scenes without an auto-focusing grid controller needed one.

---

## 11. Code References

- `libavr32/src/monome.c` — `check_monome_device_desc()`, `setup_mext()`, `monome_setup_mext()`, `monome_connect_write_event()`, `monome_grid_refresh()`.
- `libavr32/src/usb/ftdi/ftdi.c` — `ftdi_change()`, `ftdi_setup()`.
- `libavr32/src/usb/ftdi/uhi_ftdi.c` — FTDI USB host install/enable.
- `libavr32/src/usb/cdc/cdc.c` — `cdc_change()`, `cdc_setup()`.
- `libavr32/src/usb/cdc/uhi_cdc.c` — CDC USB host install/enable, `uhi_cdc_get_strings()`.
- `avr32/src/main.c` — `handler_FtdiConnect()`, `handler_CdcConnect()`, `handler_MonomeConnect()`, re-post logic in `check_startup()`.
- `apps/bees/src/handler.c` — `handle_MonomeConnect()`, `handle_MonomeGridKey()`.
- `apps/bees/src/net_monome.c` — `net_monome_set_focus()`, `net_monome_connect()`, `monomeOpFocus`, `monome_grid_key_handler`.
- `apps/bees/src/net.c` — `net_unpickle()`, `recallingScene`, `net_add_op()`.
- `apps/bees/src/scene.c` — `scene_read_buf()`, pre-0.8 focus restoration block.
- `apps/bees/src/scene_convert.c` — mismatch list including Life/Cascades.
- `apps/bees/src/op.c` / `op.h` — `eOpFlagMonomeGrid`, operator registry.
- `apps/bees/src/ops/op_life_classic.c`, `op_cascades.c`, `op_step.c`, `op_ww.c`, `op_monome_grid_classic.c` — focus guards and default focus values.
- `apps/bees/src/app_timers.c` — `timers_set_monome()`, monome poll/refresh callbacks.
- `libavr32/src/timers.c` — soft timer implementation.

---

## 12. Conclusion

Brett's observation — "grid lights lit on scene load, immediate tactile control, no manual focus needed" — was produced in 0.7.1 by **grid-native operators inside the scene** calling `net_monome_set_focus()` unconditionally during their `init`. It was **not** produced by the FTDI connect handler creating a grid op or sending initial LED data. The CDC connect path in 0.8 posts the same `kEventMonomeConnect`, starts the same timers, and uses the same refresh path.

The real regression is that 0.8's `recallingScene` guard + pickle-mismatch skipping prevents Life/Cascades from grabbing focus, and the `07d8be55` fix is too narrow because it removed the generic GRID op fallback. To restore 0.7.1 behavior for all release scenes, the focus-restoration scan should be broadened and the generic GRID fallback should be kept.
