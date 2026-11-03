# How Grid Functionality Worked in Aleph Bees 0.7.1

> Repository: `/Users/brettgershon/aleph`, branch `develop` at commit `3d63c7ad`.  
> Reference 0.7.1 source tag: `bees-0.7.1`.  
> Investigated: 2026-08-01.

## TL;DR

**The 0.7.1 release scenes did not need a serialized `GRID` op because several operators in those scenes *were themselves grid controllers*.**

In 0.7.1, operators such as **Life** and **Cascades** called `net_monome_set_focus(..., 1)` **unconditionally during their `init` functions**. That meant the moment a scene containing one of those operators finished loading, that operator grabbed the global grid-key handler and LED buffer. When an FTDI (or CDC) grid was later plugged in, key events simply flowed to the already-focused operator.

There is **no runtime mechanism that creates a grid op when a grid is plugged in**. The hardware connect event only starts the monome poll/refresh timers. Focus is determined by whatever operator last called `net_monome_set_focus` — and in 0.7.1 that happened at scene-load time for Life/Cascades, or manually via the `FOCUS` input for Step/WW/the GRID op.

The reason 0.8.x broke this is commit `1fceab98` ("hack to fix focus-stealing on scene recall"), which wrapped those unconditional focus grabs with `if(!recallingScene)`. Because pre-0.8 scenes skip operator-state unpickling due to pickle-size mismatches, the fallback focus restoration in `*_unpickle` is also skipped, leaving `monomeOpFocus == NULL` after the scene loads. The Bug 9 fix (adding a default `eOpMonomeGridClassic`) works around this by manufacturing a new grid op after `net_unpickle()`, but it does not reproduce the original 0.7.1 per-operator focus semantics for Life/Cascades.

---

## 1. What the 0.7.1 scene files actually contain

The diagnostic 0.7.1 dump (`.context/scene_dump_analysis.md`) and `STATE.md` confirm:

- **No 0.7.1 release scene contains a `GRID` operator** (`eOpMonomeGridRaw`, class ID 5).
- Example operator lists from the scene pickles:
  - `life.scn`: IDs = `[1,1,1,1,0,0,0,0,0,0,7,9,24,8,3,3,12,2,26,12]` — contains **ID 24 = Life**.
  - `stepwaves.scn`: IDs = `[1,1,1,1,0,0,0,0,0,0,7,9,34,8,2,2,3,3,2,12,12,18,3]` — contains **ID 34 = Step**.

So the question is not "where is the GRID op?" but "which operator in the scene provided the grid UI?"

---

## 2. What happens when a monome grid connects

### 2.1 Common detection path (`libavr32` / `avr32_lib`)

Both FTDI and CDC grids end up in `monome.c` calling `check_monome_device_desc()` and then `setup_series()`, `setup_40h()`, or `setup_mext()`, each of which calls:

```c
monome_connect_write_event();   // posts kEventMonomeConnect
```

(`avr32_lib/src/monome.c`, 0.7.1 tag, around lines 335/526/539/656).

### 2.2 Main firmware handler

`avr32_lib/src/main.c` (0.7.1 tag):

```c
static void handler_MonomeConnect(s32 data) {
  // this just stores a flag to re-send connection event to app
  if(!launch) {
    monomeConnectMain = 1;
  }
}
```

After `app_launch()` finishes, the main loop re-posts the event:

```c
e.type = kEventMonomeConnect;
event_post(&e);
```

### 2.3 Bees app handler

`apps/bees/src/handler.c` (0.7.1 tag):

```c
static void handle_MonomeConnect(s32 data) {
  net_monome_connect();
  print_dbg("\r\n received MonomeConnect event in BEES");
}
```

`net_monome_connect()` (`apps/bees/src/net_monome.c`, 0.7.1 tag):

```c
void net_monome_connect(void) {
  if(monomeConnect != 1) {
    monomeConnect = 1;
    timers_set_monome();
  }
}
```

**Key observation:** the connect event handler does **not** create a grid operator, does **not** call `net_monome_set_focus`, and does **not** inspect `monomeOpFocus`. It only sets `monomeConnect = 1` and starts the monome timers. The global key handler is whatever was already stored in `monome_grid_key_handler` (default `dummyHandler`).

Therefore, grid functionality on connect depends entirely on something **else** having already set `monomeOpFocus` and `monome_grid_key_handler`.

---

## 3. Where focus actually came from: operator init

### 3.1 The GRID op (not system-created, not auto-created on connect)

In 0.7.1 the only places `eOpMonomeGridRaw` is created are:

1. `apps/bees/src/net.c:1193` — inside `net_unpickle()`, only if the scene file actually lists it.
2. `apps/bees/src/pages/page_ops.c:256` — when the user manually presses the key to add an operator.

There is **no** system-level auto-creation in `net_init()`, `app_launch()`, or any connect handler. The GRID op is purely user/scene data.

### 3.2 Grid-native operators grab focus during init

Several operators declare themselves as grid controllers (`eOpFlagMonomeGrid`) and install their own handler by calling `net_monome_set_focus` in their `init` functions. In 0.7.1 this was unconditional for Life and Cascades:

#### Life (`apps/bees/src/ops/op_monome_grid_raw.c` is not the only grid source)

`apps/bees/src/ops/op_life.c`, 0.7.1 tag:

```c
void op_life_init(void* mem) {
  op_life_t* life = (op_life_t*)mem;
  ...
  life->super.flags |= (1 << eOpFlagMonomeGrid);
  ...
  life->focus = 1;
  ...
  net_monome_set_focus(&(life->monome), 1);   // UNCONDITIONAL
}
```

#### Cascades

`apps/bees/src/ops/op_cascades.c`, 0.7.1 tag:

```c
void op_cascades_init(void* mem) {
  ...
  op->focus = OP_ONE;
  net_monome_set_focus(&(op->monome), 1);   // UNCONDITIONAL
}
```

#### Step

`apps/bees/src/ops/op_step.c`, 0.7.1 tag:

```c
op->focus = 0; //OP_ONE;
//net_monome_set_focus(&(op->monome), 1);   // COMMENTED OUT
```

Step does **not** grab focus by default; it waits for a positive value on its `FOCUS` input.

#### WW

`apps/bees/src/ops/op_ww.c`, 0.7.1 tag:

```c
op->focus = 0;
...
net_monome_set_focus( &(op->monome), op->focus > 0);   // focus == 0, so no grab
```

WW also does **not** grab focus by default; it requires a positive `FOCUS` input.

### 3.3 What `net_monome_set_focus` actually does

`apps/bees/src/net_monome.c`, 0.7.1 tag:

```c
void net_monome_set_focus(op_monome_t* op_monome, u8 focus) {
  eMonomeDevice dev = monome_dev_type();

  if(focus > 0) {
    if((monomeOpFocus != NULL) && (monomeOpFocus != op_monome)) {
      monomeOpFocus->focus = 0;   // steal focus from previous holder
    }
    if(dev == eDeviceGrid) {
      monome_grid_key_handler = op_monome->handler;
    } else if(dev == eDeviceArc) {
      monome_ring_enc_handler = op_monome->handler;
    } else {
      // no device yet known: set both handlers by default
      monome_grid_key_handler = op_monome->handler;
      monome_ring_enc_handler = op_monome->handler;
    }
    monomeOpFocus = op_monome;
    op_monome->focus = 1;
  }
  ...
}
```

**Critical:** `monomeOpFocus` is assigned **regardless of whether a grid is physically connected**. If no device is connected yet (`dev == eDeviceNumDevices`), the code still records the focused operator and points the grid key handler at it. When the grid later connects, `handle_MonomeGridKey` simply calls `(*monome_grid_key_handler)(monomeOpFocus, data)`.

So for `life.scn` on 0.7.1:
1. `scene_read_buf()` calls `net_unpickle()`.
2. `net_unpickle()` creates the Life operator via `net_add_op(eOpLife)` → `op_life_init()`.
3. `op_life_init()` unconditionally calls `net_monome_set_focus(..., 1)`.
4. `monomeOpFocus` now points to the Life operator and `monome_grid_key_handler` points to `op_life_handler`.
5. User plugs in FTDI grid.
6. `kEventMonomeConnect` fires, `handle_MonomeConnect` starts timers, key events now route to Life.

This is exactly how Brett used `life.scn` with grid functionality on 0.7.1 — **the Life operator itself was the grid controller**.

---

## 4. Why 0.8.x broke it

### 4.1 The `recallingScene` guard

Commit `1fceab98` ("hack to fix focus-stealing on scene recall") changed the monome ops so they skip the focus grab during scene recall:

```diff
-  net_monome_set_focus(&(life->monome), 1);
+  if(!recallingScene) {
+    net_monome_set_focus(&(life->monome), 1);
+  }
```

This touched `op_life_classic.c`, `op_cascades.c`, `op_step.c`, `op_ww.c`, `op_monome_grid_classic.c`, `op_monome_grid_raw.c`, `op_monome_arc.c`, and `op_kria.c`. It also added focus restoration into each operator's `unpickle` function so that saved focus state could be restored **after** the operator loop.

### 4.2 Pre-0.8 scenes skip `unpickle`

In current `apps/bees/src/net.c` (`net_unpickle`):

```c
recallingScene = 1;
for(i=0; i<count; ++i) {
    ...
    net_add_op(id);   // calls *_init, which now skips focus grab

    if(needsConnectionRemapping && scene_convert_op_pickle_mismatch((u8)id)) {
      u8 skip = scene_convert_op_state_size_071((u8)id);
      src += skip;                       // skip 0.7.1 state bytes
    } else if(op->unpickle != NULL)  {
      src = (*(op->unpickle))(op, src); // would restore focus, but not called
    }
}
recallingScene = 0;
```

Life is in the pickle-mismatch list (0.7.1 state = 12 bytes, 0.8.x state = 268 bytes). Its `unpickle` is therefore **not called** for pre-0.8 scenes. As a result:

- `op_life_classic_init()` does **not** grab focus (guarded by `recallingScene`).
- `op_life_classic_unpickle()` is **not** called to restore focus.
- `monomeOpFocus` remains `NULL`.
- Grid keys go to `dummyHandler`.

The same applies to Cascades and to a default-focused GRID op if one had been present.

### 4.3 What the Bug 9 fix actually does

Current `apps/bees/src/scene.c`:

```c
u8 wasPre08Scene = needsConnectionRemapping;
needsConnectionRemapping = 0;
...
if(wasPre08Scene && monomeOpFocus == NULL) {
    print_dbg("\r\n no grid op in scene; adding default GRID op");
    net_add_op(eOpMonomeGridClassic);
}
```

Because `recallingScene` is now 0, `op_mgrid_classic_init()` calls `net_monome_set_focus(..., 1)` and a grid op gets focus. This restores *a* grid-key handler, but it is the generic `GRID/Col/Row/Val` handler, not the scene-specific Life/Cascades handler. That is why the Bug 9 hardware test showed grid LEDs responding but no output connections: the new GRID op has no wiring because it was never part of the original scene.

---

## 5. Operator-by-operator breakdown for release scenes

| Operator | 0.7.1 default focus | 0.7.1 grabs focus at init? | 0.8.x grabs focus at init? | Notes |
|---|---|---|---|---|
| `eOpMonomeGridRaw` ("GRID") | focus = 1 | Yes, unconditional | No, guarded by `!recallingScene` | Not present in release scenes |
| `eOpLife` / `eOpLifeClassic` | focus = 1 | **Yes, unconditional** | No, guarded | Provides grid UI for `life.scn` |
| `eOpCascades` ("MP") | focus = 1 | **Yes, unconditional** | No, guarded | Provides grid UI for cascades scenes |
| `eOpStep` | focus = 0 | No (commented out) | No | Needs positive `FOCUS` input |
| `eOpWW` | focus = 0 | No | No | Needs positive `FOCUS` input |

So:
- **`life.scn`** worked on 0.7.1 because Life grabbed focus at scene load.
- Scenes built around **Cascades** worked for the same reason.
- Scenes built around **Step/WW** only worked if the user (or a saved connection) drove their `FOCUS` input high. Since those scenes don't serialize a GRID op either, the user likely wired `FOCUS` manually after loading, exactly as with the GRID op.

---

## 6. Was grid functionality triggered by hardware connect? No.

To answer Brett's specific question directly:

**No, the grid op was not created when the grid was plugged in, and focus was not set on the connect event.**

The hardware connect path is:

```
FTDI/CDC enumeration
  → monome_connect_write_event() → kEventMonomeConnect
  → handler_MonomeConnect() (main.c) → set monomeConnectMain flag
  → re-posted to app after app_launch()
  → handle_MonomeConnect() (handler.c) → net_monome_connect()
  → monomeConnect = 1; timers_set_monome();
```

Nothing in that chain touches `monomeOpFocus`, `monome_grid_key_handler`, or creates operators. Those were already configured earlier, either by:

1. **Scene-load-time operator init** (Life, Cascades), or
2. **Manual user action** (adding a GRID op, toggling Step/WW FOCUS).

The FTDI vs CDC transport is irrelevant to focus management: both transports eventually post `kEventMonomeConnect`, and the Bees handler treats them identically.

---

## 7. Why the prior "0.7.1 always creates a grid op at init" claim was wrong

The earlier investigation stated:

> 0.7.1 firmware always created a grid op at init and unconditionally called `net_monome_set_focus`.

Reading the actual 0.7.1 source contradicts this. `net_init()` only creates system operators (`ENC`, `SW`, `ADC`, `PRESET`). There is no system-created GRID op. The unconditional focus grab came from **grid-native operators inside the scene** (Life, Cascades), not from a hidden system grid op.

The practical effect of the Bug 9 fix is similar — a grid op ends up with focus — but the *source* of that focus in 0.7.1 was the scene's own operators, not an injected default op.

---

## 8. Recommendations

1. **Keep the Bug 9 default-grid-op fix** for pre-0.8 scenes, because 0.8.x deliberately suppresses scene-load focus grabs and there is no other automatic source of focus.

2. **Consider restoring original 0.7.1 behavior for converted scenes.** If a pre-0.8 scene contains a grid-native operator (Life, Cascades) whose 0.7.1 init unconditionally grabbed focus, the converted scene should probably restore that focus after `net_unpickle()`. A robust fix would be:
   - After `net_unpickle()` and before adding the default GRID op, scan `net->ops[]` for any op with `eOpFlagMonomeGrid`.
   - If exactly one such op exists and `monomeOpFocus == NULL`, call `net_monome_set_focus(&(op->monome), 1)` for it.
   - Only fall back to creating a default `eOpMonomeGridClassic` if no grid-native op is present, or if multiple are present and focus is ambiguous.

   This would make `life.scn` behave on 0.8.x exactly as it did on 0.7.1: Life itself would receive grid keys and LEDs.

3. **For Step/WW scenes**, the original 0.7.1 behavior was that focus defaulted to off, so a default GRID op is arguably the correct fallback. But if a saved connection drove the Step/WW `FOCUS` input high, that connection should still work once the output-node converter issue is resolved.

4. **Remove or clarify the dead `op_life.c` file.** It is not referenced by `op_registry` or `op_derived.h` and contains a stale `net_monome_set_focus` call that is never executed. It can be deleted to avoid confusion.

---

## 9. Exact code references

### 0.7.1 tag

- `bees-0.7.1:apps/bees/src/ops/op_life.c` — `op_life_init()` unconditionally calls `net_monome_set_focus(..., 1)`.
- `bees-0.7.1:apps/bees/src/ops/op_cascades.c` — `op_cascades_init()` unconditionally calls `net_monome_set_focus(..., 1)`.
- `bees-0.7.1:apps/bees/src/ops/op_step.c` — `op_step_init()` leaves `focus = 0` and does not grab focus.
- `bees-0.7.1:apps/bees/src/ops/op_ww.c` — `op_ww_init()` leaves `focus = 0` and calls `net_monome_set_focus(..., 0)`.
- `bees-0.7.1:apps/bees/src/ops/op_monome_grid_raw.c` — `op_mgrid_raw_init()` unconditionally grabs focus (but the op is not in release scenes).
- `bees-0.7.1:apps/bees/src/net_monome.c` — `net_monome_set_focus()` assigns `monomeOpFocus` regardless of device connection state.
- `bees-0.7.1:apps/bees/src/handler.c` — `handle_MonomeConnect()` only calls `net_monome_connect()`; no op creation or focus logic.
- `bees-0.7.1:avr32_lib/src/main.c` — `handler_MonomeConnect()` only stores `monomeConnectMain` flag.
- `bees-0.7.1:avr32_lib/src/monome.c` — `monome_connect_write_event()` posts `kEventMonomeConnect`.

### Current `develop`

- `apps/bees/src/ops/op_life_classic.c:93` — `if(!recallingScene) { net_monome_set_focus(...); }`.
- `apps/bees/src/ops/op_cascades.c:128` — same guard.
- `apps/bees/src/ops/op_step.c:96` — same guard (but `focus = 0`).
- `apps/bees/src/ops/op_ww.c:235` — same guard.
- `apps/bees/src/ops/op_monome_grid_classic.c:82` — same guard.
- `apps/bees/src/net.c:1668` — `recallingScene = 1` around operator loop.
- `apps/bees/src/net.c:1709` — pickle-mismatch skip path that bypasses `*_unpickle()`.
- `apps/bees/src/scene.c` — Bug 9 default grid op creation after `net_unpickle()`.
- Commit `1fceab98b57d0e7a44eda8ace0244d01096bf3c1` — "hack to fix focus-stealing on scene recall", introduced the `recallingScene` guard.
