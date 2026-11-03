# Aleph Bees 0.7.1 Grid Focus Behavior — Factual Findings

Tag: `bees-0.7.1`
Repository: `~/aleph-repo`
Source path prefix in tag: `apps/bees/src/`

---

## 1. There is no `app/aleph-bees/src/` directory in 0.7.1

`git ls-tree -r bees-0.7.1 --name-only` shows the Bees source lives at `apps/bees/src/`, not `app/aleph-bees/src/`.
Relevant files in this tag:
- `apps/bees/src/app_bees.c`
- `apps/bees/src/net.c`
- `apps/bees/src/scene.c`
- `apps/bees/src/op.c`
- `apps/bees/src/net_monome.c`
- `apps/bees/src/ops/op_monome_grid_raw.c`
- `apps/bees/src/handler.c`

There is no `setup.c` or `main.c` under `apps/bees/src/`. The top-level AVR32 `main()` is in `avr32_lib/src/main.c`, which calls `app_init()` and later `app_launch()` via the app abstraction.

---

## 2. Boot initialization sequence (`app_bees.c`)

`void app_init(void)` at `apps/bees/src/app_bees.c:47` calls, in order:
1. `presets_init()` (`app_bees.c:50`)
2. `net_init()` (`app_bees.c:54`)
3. `scene_init()` (`app_bees.c:57`)
4. `files_init()` (`app_bees.c:60`)
5. `render_init()` (`app_bees.c:65`)
6. `flash_bees_init()` (`app_bees.c:69`)

There is **no grid/monome op creation** in `app_init()`.

`u8 app_launch(eLaunchState state)` at `app_bees.c:76` handles:
- `eLaunchStateFirstRun`: loads default DSP (`waves.ldr`), does **not** load a scene.
- `eLaunchStateClean`: calls `scene_read_clean()` (`app_bees.c:111`).
- default: calls `scene_read_default()` (`app_bees.c:116`).

There is **no direct creation of `op_mgrid_raw` in `app_launch()`**.

---

## 3. `net_init()` does NOT create grid ops

`void net_init(void)` at `apps/bees/src/net.c:214`:
- zeros the operator pool (`net.c:217-220`)
- resets counts and I/O nodes (`net.c:221-234`)
- calls `add_sys_ops()` (`net.c:258`)
- sets `netActive = 1` (`net.c:260`)

`add_sys_ops()` at `net.c:83` creates only system operators:
- 4× `eOpEnc` (`net.c:101-107`)
- 6× `eOpSwitch` (`net.c:110-121`)
- 1× `eOpAdc` (`net.c:124`)
- 1× `eOpPreset` (`net.c:127`)

There is **no `net_add_op(eOpMonomeGridRaw)` in `net_init()` or `add_sys_ops()`**.

---

## 4. `op_mgrid_raw_init` is the constructor, called only when op is instantiated

`void op_mgrid_raw_init(void* mem)` at `apps/bees/src/ops/op_monome_grid_raw.c:41`:
- sets operator type to `eOpMonomeGridRaw` (`op_monome_grid_raw.c:63`)
- sets `op->super.flags |= (1 << eOpFlagMonomeGrid)` (`op_monome_grid_raw.c:66`)
- initializes 3 inputs and 3 outputs (`op_monome_grid_raw.c:68-76`)
- sets default `op->focus = OP_ONE` (`op_monome_grid_raw.c:82`)
- calls `net_monome_set_focus(&(op->monome), 1)` (`op_monome_grid_raw.c:83`)

So **whenever a grid raw op is instantiated, it immediately claims focus**.

`void op_mgrid_raw_deinit(void* op)` at `op_monome_grid_raw.c:86` releases focus:
- `net_monome_set_focus(&(((op_mgrid_raw_t*)op)->monome), 0)` (`op_monome_grid_raw.c:87`)

---

## 5. `op_mgrid_raw_init` is registered in `op_registry`, not called at boot

`apps/bees/src/op.c` operator class registry entry for `GRID` (`op.c:105-109`):
```c
{
  .name = "GRID",
  .size = sizeof(op_mgrid_raw_t),
  .init = &op_mgrid_raw_init,
  .deinit = &op_mgrid_raw_deinit
},
```

`op_mgrid_raw_init` is **only invoked via `net_add_op()` when a user or scene requests `eOpMonomeGridRaw`**.

---

## 6. All `op_mgrid_raw_init` / `net_monome_set_focus` / `monomeOpFocus` call sites

From `git grep` over `bees-0.7.1 -- apps/bees/src/`:

`op_mgrid_raw_init`:
- `apps/bees/src/op.c:106` — registry pointer only.
- `apps/bees/src/ops/op_monome_grid_raw.c:41` — definition.

`net_monome_set_focus` callers:
- `apps/bees/src/ops/op_monome_grid_raw.c:83` — `_init`, focus = 1.
- `apps/bees/src/ops/op_monome_grid_raw.c:87` — `_deinit`, focus = 0.
- `apps/bees/src/ops/op_monome_grid_raw.c:99` — input `FOCUS` changes.
- `apps/bees/src/ops/op_monome_grid_raw.c:198` — `_unpickle` restores focus.
- `apps/bees/src/ops/op_cascades.c:144,153,167,428` — cascades op focus.
- `apps/bees/src/ops/op_life.c:111,117,128` — life op focus.
- `apps/bees/src/ops/op_monome_arc.c:96,102,115,187` — arc op focus.
- `apps/bees/src/ops/op_step.c:123,137,345` — step op focus (init focus call is commented out at `op_step.c:107`).
- `apps/bees/src/ops/op_ww.c:275,286,330,1663` — white whale op focus.

`monomeOpFocus`:
- Defined/initialized to `NULL` at `apps/bees/src/net_monome.c:60`.
- Updated in `net_monome_set_focus()` at `net_monome.c:115` (set) and `net_monome.c:125` (clear).
- Read/dereferenced in `handler.c:124-131` for grid key events.

---

## 7. Scene load is where grid ops come from, not boot

`apps/bees/src/scene.c`:
- `scene_read_default()` at `scene.c:399` calls `files_load_scene_name(DEFAULT_SCENE_NAME)` (`scene.c:405`).
- `scene_read_clean()` at `scene.c:412` calls `files_load_scene_name(CLEAN_SCENE_NAME)` (`scene.c:416`).
- `scene_read_buf()` at `scene.c:193` calls `net_unpickle(src)` (`scene.c:334`).

`net_unpickle()` at `apps/bees/src/net.c:1167`:
- calls `net_deinit()` (`net.c:1174`)
- reads operator count (`net.c:1185`)
- loops operators, calling `net_add_op(id)` then `op->unpickle()` (`net.c:1190-1203`)

Therefore, a grid raw op is created (and focus set) **only when it exists in the loaded scene pickle**.

---

## 8. Key answer

**Was `op_mgrid_raw_init` called at BOOT time in `main.c` / `setup.c` / `net_init()`?**

No.

- There is no `setup.c` in the Bees app directory on `bees-0.7.1`.
- `avr32_lib/src/main.c` does not directly touch Bees operators.
- `app_bees.c:app_init()` does not create any grid ops.
- `net_init()` (`net.c:214`) creates only system operators (`ENC`, `SW`, `ADC`, `PRESET`) via `add_sys_ops()`.
- `op_mgrid_raw_init` is called only:
  1. When a user explicitly adds a `GRID` op (via `net_add_op(eOpMonomeGridRaw)`).
  2. During `net_unpickle()` when loading a scene that contains a grid op.

At boot, grid focus is set to `NULL` (`net_monome.c:60`) and remains unset until a scene containing a grid op is loaded or a grid op is manually added.
