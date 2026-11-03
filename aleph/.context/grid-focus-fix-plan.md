# Aleph Bees — Proper Grid Focus Fix for Pre-0.8 Scenes

> Repository: `/Users/brettgershon/aleph`, branch `develop` at commit `3d63c7ad`.  
> Task: replace the Bug 9 workaround (injected generic `GRID` op in `scene.c`) with a fix that reproduces 0.7.1 focus semantics for converted scenes.  
> Status: analysis complete; **implementation deliberately not performed**.

---

## 1. Executive Summary

The Bug 9 fix is safe and functional, but it is a **workaround**. The proper fix is **Option C with a selective twist**: after `net_unpickle()` finishes loading a pre-0.8 scene, scan the loaded operators and restore grid focus to the **single grid-native operator** that would have grabbed focus in 0.7.1 (`eOpLifeClassic`, `eOpCascades`). Only if no such operator exists (or focus is ambiguous) should we fall back to creating a default `eOpMonomeGridClassic`.

Recommended approach: **Option C — post-recall focus restoration, scoped to pre-0.8 scenes**.

Why not A or B:
- **Option A** (remove the `!recallingScene` guard for pre-0.8 scenes) is invasive, requires touching 7 operator files, and reintroduces the focus-stealing bug the guard was meant to fix during 0.8 scene recall.
- **Option B** (clear `recallingScene` during conversion) is fragile: it would cause every grid-native op's `init` to grab focus during the operator loop, re-creating the exact focus-stealing race that `1fceab98` fixed.
- **Option C** restores 0.7.1 semantics **only** for pre-0.8 scenes, **after** the recall window, without changing operator `init` logic or the global recall flag semantics.

---

## 2. Root Cause

### 2.1 What 0.7.1 did

In 0.7.1, grid-native operators such as **Life** and **Cascades** called `net_monome_set_focus(..., 1)` **unconditionally** in their `init` functions:

```c
// bees-0.7.1:apps/bees/src/ops/op_life.c
life->focus = 1;
net_monome_set_focus(&(life->monome), 1);   // ALWAYS
```

This meant that as soon as a scene containing Life or Cascades finished `net_unpickle()`, the operator owned the global grid handler and LED buffer. No physical grid needed to be connected at load time; the connect event only started timers later.

### 2.2 What 0.8.x changed

Commit `1fceab98` ("hack to fix focus-stealing on scene recall") wrapped those focus grabs:

```c
// apps/bees/src/ops/op_life_classic.c:106
life->focus = 1;
if(!recallingScene) {
  net_monome_set_focus(&(life->monome), 1);
}
```

The same guard appears in:
- `apps/bees/src/ops/op_cascades.c:157`
- `apps/bees/src/ops/op_step.c:105`
- `apps/bees/src/ops/op_ww.c:213`
- `apps/bees/src/ops/op_monome_grid_classic.c:84`
- `apps/bees/src/ops/op_monome_grid_raw.c:88`
- `apps/bees/src/ops/op_monome_arc.c:97`
- `apps/bees/src/ops/op_kria.c:265`

Each operator's `unpickle` function was also changed to restore focus **if the saved `focus` field was positive**. For example:

```c
// apps/bees/src/ops/op_life_classic.c ~op_life_classic_unpickle
if(op->focus > 0) {
  net_monome_set_focus( &(op->monome), 1);
}
```

### 2.3 Why pre-0.8 scenes still lose focus

`net_unpickle()` sets `recallingScene = 1` around the operator loop (`apps/bees/src/net.c:1676`), and clears it at line 1734. For pre-0.8 scenes, a set of operators have **mismatched pickle sizes** and their `unpickle` is intentionally skipped:

```c
// apps/bees/src/net.c:1706
if(needsConnectionRemapping && scene_convert_op_pickle_mismatch((u8)id)) {
  u8 skip = scene_convert_op_state_size_071((u8)id);
  src += skip;
} else if(op->unpickle != NULL)  {
  src = (*(op->unpickle))(op, src);  // restores focus for 0.8 scenes
}
```

The mismatch list (`apps/bees/src/scene_convert.c:208`) includes **Life** (ID 24) and **Cascades** (ID 36). Therefore:

1. Their `init` runs under `recallingScene == 1` → focus grab skipped.
2. Their `unpickle` is skipped → focus restoration skipped.
3. `monomeOpFocus` remains `NULL` after scene load.

The current Bug 9 fix then creates a generic `eOpMonomeGridClassic` after `net_unpickle()` returns (`apps/bees/src/scene.c:366`). Because `recallingScene == 0` at that point, the new GRID op grabs focus. This gives the user a working grid, but it is **not** the same operator that owned the grid in 0.7.1; its outputs are unconnected and its behavior is generic.

---

## 3. Where `recallingScene` Lives

| Variable | File | Lines | Purpose |
|----------|------|-------|---------|
| `u8 recallingScene` | `apps/bees/src/net.c` | 1426 | Definition |
| `extern u8 recallingScene` | `apps/bees/src/net.h` | 194 | Header export |
| `extern u8 recallingScene` | `apps/bees/src/scene.c` | 41 | Used in `scene_read_buf()` |
| `recallingScene = 1` | `apps/bees/src/net.c` | 1676 | Start of `net_unpickle()` operator loop |
| `recallingScene = 0` | `apps/bees/src/net.c` | 1699 | On `net_add_op()` failure |
| `recallingScene = 0` | `apps/bees/src/net.c` | 1734 | End of operator loop |
| `recallingScene = 1` | `apps/bees/src/scene.c` | 386 | Around `net_send_params()` (BEEKEEP else path) |
| `recallingScene = 0` | `apps/bees/src/scene.c` | 388 | After `net_send_params()` |

The only place `recallingScene` is observed by operator code is during the `net_unpickle()` operator loop.

---

## 4. `net_unpickle` / Scene-Recall Code Path

Entry: `scene_read_buf()` in `apps/bees/src/scene.c`.

High-level flow:

1. Read scene descriptor.
2. Set `needsConnectionRemapping = (maj == 0 && min < 8)` (`scene.c:218`).
3. For pre-0.8 scenes, call `scene_convert_v07_to_v08()` to rewrite output-node array (`scene.c:324`).
4. Call `net_unpickle(src)` (`scene.c` ~line 348).
5. Inside `net_unpickle`:
   - Reset network (`net_deinit`).
   - Read operator count.
   - `recallingScene = 1`.
   - Loop: `net_add_op(id)` → operator `init` runs with `recallingScene == 1`.
   - For mismatch ops: skip old state bytes.
   - For matching ops: call `op->unpickle` (may restore focus).
   - `recallingScene = 0`.
   - Unpickle input/output nodes and reconnect.
   - Unpickle params.
6. Back in `scene_read_buf`:
   - Save `wasPre08Scene = needsConnectionRemapping` then clear it.
   - Current Bug 9 fix: if pre-0.8 and `monomeOpFocus == NULL`, call `net_add_op(eOpMonomeGridClassic)`.
7. Continue unpickling presets, send params, enable audio.

The Bug 9 injection point is **after** `recallingScene` has been cleared and **after** all scene connections have been restored, so the new GRID op has no output connections.

---

## 5. Evaluation of Fix Options

### Option A — Remove the `if(!recallingScene)` guard for pre-0.8 scenes

**Idea:** In each grid-native operator, change the guard to something like:
```c
if(!recallingScene || needsConnectionRemapping) {
  net_monome_set_focus(..., 1);
}
```

**Why it is wrong:**
- Requires editing 7 operator files.
- `needsConnectionRemapping` is reset to 0 immediately after `net_unpickle()` returns, so by the time the guard runs it is already 0 — this would not actually help.
- If we instead checked a new per-operator "converted scene" flag, we would reintroduce focus stealing inside the operator loop whenever multiple grid-native operators exist.
- Breaks the abstraction the guard was meant to preserve for 0.8 scene recall.

**Verdict:** rejected.

---

### Option B — Set `recallingScene = 0` before operator inits during conversion

**Idea:** In `net_unpickle()`, skip setting `recallingScene = 1` when `needsConnectionRemapping` is true, or clear it right before each `net_add_op()`.

**Why it is wrong:**
- This is exactly the focus-stealing behavior `1fceab98` fixed. If a pre-0.8 scene contains Life and then Step, Life grabs focus, Step tries to steal it, and the last grid-native op in the file wins.
- In 0.7.1 the same race existed, but 0.8 deliberately changed semantics; we should not reintroduce the bug for converted scenes.
- Operator `unpickle` functions for matching-size ops still run and may call `net_monome_set_focus`, adding a second focus grab.

**Verdict:** rejected.

---

### Option C — After scene recall, restore focus on grid-native operators for pre-0.8 scenes

**Idea:** After `net_unpickle()` returns and `recallingScene == 0`, scan `net->ops[]` for operators with `eOpFlagMonomeGrid`. If exactly one such op would have grabbed focus in 0.7.1 (Life, Cascades — i.e. it has `focus == 1` by default), call `net_monome_set_focus(&(op->monome), 1)`. If no such op exists, fall back to the current Bug 9 default GRID op creation.

**Why it is correct:**
- Reproduces 0.7.1 semantics: the scene's own grid-native operator owns the grid after load.
- Does not modify operator `init` or `unpickle` logic.
- Does not touch `recallingScene`, so 0.8 scene recall remains protected.
- Scoped to pre-0.8 scenes via `wasPre08Scene`.
- Avoids creating a redundant generic GRID op when Life/Cascades is present.
- Safe for Step/WW scenes: their default `focus` is 0, so they are ignored and the generic GRID fallback still applies.

**Operators to consider for auto-focus restoration:**

| Operator | Default `focus` after `init` | Should auto-restore in pre-0.8 scene? |
|----------|-----------------------------|----------------------------------------|
| `eOpLifeClassic` | 1 | **Yes** |
| `eOpCascades` | 1 (`OP_ONE`) | **Yes** |
| `eOpStep` | 0 | No — original 0.7.1 behavior left it unfocused |
| `eOpWW` | 0 | No — original 0.7.1 behavior left it unfocused |
| `eOpMonomeGridClassic` / `eOpMonomeGridRaw` | 1 | Only if present in scene; 0.7.1 release scenes do not contain it |
| `eOpMonomeArc` / `eOpKria` | 1 | N/A for grid scenes; arc focus path is separate |

A simple and robust rule: scan for `eOpFlagMonomeGrid`; pick the **first** op whose `*(op->monome.focus) != 0` and call `net_monome_set_focus(&(op->monome), 1)`. This gives priority to the first focused grid op in the scene, matching 0.7.1 load order. If none are found, inject the default GRID op as before.

**Verdict:** recommended.

---

### Option D — Something else the code suggests

Two additional ideas surfaced:

1. **Add a dedicated "post-conversion focus restore" flag.**  
   Similar to `recallingScene`, add `restoringPre08Focus` and let operators check it.  
   *Why rejected:* adds another global coupling to operator code; no better than Option C and more invasive.

2. **Convert operator state for Life/Cascades so their `unpickle` runs and restores focus.**  
   *Why rejected:* state conversion is large and out of scope. The immediate bug is focus, not LED buffer content. Option C achieves focus without converting 256/56 bytes of state.

---

## 6. Exact Code Locations for the Fix

### Place to insert the fix

`apps/bees/src/scene.c`, immediately after the existing block:

```c
// Reset the pre-0.8 scene flag now that net_unpickle is done.
u8 wasPre08Scene = needsConnectionRemapping;
needsConnectionRemapping = 0;
```

and before:

```c
if(wasPre08Scene && monomeOpFocus == NULL) {
    print_dbg("\r\n no grid op in scene; adding default GRID op");
    net_add_op(eOpMonomeGridClassic);
}
```

### Required declarations

`scene.c` already includes `net_monome.h` (added for Bug 9) and has `extern op_monome_t* monomeOpFocus` implicitly through that header. It already has `extern u8 recallingScene`. No new externs are needed.

`op.h` defines `eOpFlagMonomeGrid` at line 33 and the `op_t` struct exposes `u32 flags` and `void* child`.

### Operator types to scan

Use `net->ops[i]->flags & (1 << eOpFlagMonomeGrid)` to detect grid-native operators. The `op_monome_t` pointer is the operator's own `monome` field; its location varies by subclass, so the safest way to call `net_monome_set_focus` from generic code is to rely on the fact that each grid operator stores its `op_monome_t` at a known offset. However, `net_monome_set_focus` takes an `op_monome_t*`, and there is no generic accessor.

**Practical approach:** only restore focus for the two operators we know have a fixed `op_monome_t` member and a default focus of 1:
- `eOpLifeClassic` (`apps/bees/src/ops/op_life_classic.c`)
- `eOpCascades` (`apps/bees/src/ops/op_cascades.c`)

Both embed `op_monome_t monome;` in their structs and set `monome.focus` to point to their `focus` field. A small helper in `scene.c` can switch on `op->type`:

```c
static void scene_restore_pre08_grid_focus(op_t* op) {
  switch(op->type) {
    case eOpLifeClassic:
      net_monome_set_focus(&(((op_life_classic_t*)op)->monome), 1);
      break;
    case eOpCascades:
      net_monome_set_focus(&(((op_cascades_t*)op)->monome), 1);
      break;
    default:
      break;
  }
}
```

If you prefer to avoid per-operator casting, add a public accessor in `net_monome.c`/`net_monome.h` that takes an `op_t*` and returns its `op_monome_t*` for grid ops, but that is more code than the targeted switch.

---

## 7. Proposed Code Change

No edits made; here is the exact recommended patch for `apps/bees/src/scene.c`.

```c
  // Reset the pre-0.8 scene flag now that net_unpickle is done.
  // This prevents the flag from affecting any subsequent network operations.
  u8 wasPre08Scene = needsConnectionRemapping;
  needsConnectionRemapping = 0;

  if(src == NULL) {
    print_dbg("\r\n ERROR: network unpickling failed, scene load aborted");
    render_boot("ERROR: scene load failed");
    app_resume();
    return;
  }

  // For pre-0.8 scenes, restore grid focus to grid-native operators that
  // unconditionally grabbed focus in 0.7.1 (Life, Cascades). In 0.8.x,
  // commit 1fceab98 suppressed focus grabs during scene recall, and because
  // pre-0.8 scenes skip op state unpickling for mismatched operators, the
  // fallback focus restoration in *_unpickle never runs either. This leaves
  // monomeOpFocus NULL and breaks grid control for scenes that relied on
  // Life/Cascades as the grid UI.
  if(wasPre08Scene && monomeOpFocus == NULL) {
    u32 i;
    for(i=0; i<net->numOps; ++i) {
      op_t* op = net->ops[i];
      if(op->flags & (1 << eOpFlagMonomeGrid)) {
        if(op->type == eOpLifeClassic || op->type == eOpCascades) {
          print_dbg("\r\n restoring pre-0.8 grid focus to operator ");
          print_dbg_ulong(op->type);
          // These operators set focus=1 by default; net_monome_set_focus
          // checks *(op_monome->focus), so we can call it unconditionally.
          // Only the first matching operator gets focus (load order).
          if(op->type == eOpLifeClassic) {
            net_monome_set_focus(&(((op_life_classic_t*)op)->monome), 1);
          } else {
            net_monome_set_focus(&(((op_cascades_t*)op)->monome), 1);
          }
          break;  // first one wins, matching 0.7.1 load-order behavior
        }
      }
    }
  }

  // Fallback for pre-0.8 scenes that have no grid-native operator (or none
  // with default focus): create a default GRID op, exactly as 0.7.1 runtime
  // always had a grid op available.
  if(wasPre08Scene && monomeOpFocus == NULL) {
    print_dbg("\r\n no grid op in scene; adding default GRID op");
    net_add_op(eOpMonomeGridClassic);
  }
```

### Notes on the above

- `op_life_classic_t` and `op_cascades_t` types must be visible in `scene.c`.  
  Add forward includes or forward declarations in `scene.c`:
  ```c
  #include "ops/op_life_classic.h"
  #include "ops/op_cascades.h"
  ```
  (Verify these headers exist and export the struct types; if not, add minimal forward struct declarations.)
- The `break` ensures only the first grid-native operator with default focus gets focus. This matches the 0.7.1 "last init wins" behavior when `net_monome_set_focus` steals focus, with the nuance that in 0.7.1 the last such op in pickle order would win. Using first-match is conservative and reproducible; if a scene legitimately has multiple focused grid ops, the generic GRID fallback or manual FOCUS input is more appropriate.
- The fallback preserves the existing Bug 9 behavior for scenes that genuinely have no grid-native controller.

---

## 8. Safety Analysis

### Why this won't break 0.8 scene recall

- The new code is gated by `wasPre08Scene`.
- It does not change `recallingScene`, operator `init`, or operator `unpickle`.
- 0.8 scenes call `op->unpickle`, which already restores focus based on saved `focus` state, so `monomeOpFocus` is normally non-`NULL` after `net_unpickle()`. The new block only runs when it is still `NULL`.

### Why this won't break scenes that DO contain a GRID op

- If a pre-0.8 scene contains `eOpMonomeGridClassic` (ID 5), it is in the pickle-mismatch list and its `unpickle` is skipped. Its `init` ran with `recallingScene == 1`, so it did not grab focus; `monomeOpFocus` remains `NULL`.
- The scan would skip it because its type is not `eOpLifeClassic` or `eOpCascades`, so it falls through to the existing default-GRID fallback. This is the same behavior as today (a second GRID op is created). To avoid duplication, extend the scan to handle `eOpMonomeGridClassic` / `eOpMonomeGridRaw` as well, but that is optional.

### Why this is safe for Step/WW scenes

- Step and WW default to `focus = 0` after `init` even in 0.7.1. The scan only calls `net_monome_set_focus` for Life/Cascades, so Step/WW are left unfocused, matching 0.7.1. Users who wired `FOCUS` > 0 in the saved scene will still have that connection once the output-node converter issue is fixed; the input handler will then set focus at runtime.

---

## 9. What the Fix Does and Does Not Fix

**Fixes:**
- `life.scn` and other Life-based pre-0.8 scenes will have Life own the grid focus after load, exactly as in 0.7.1.
- Cascades-based pre-0.8 scenes will have Cascades own the grid focus after load.
- Reduces reliance on the injected generic GRID op for scenes that already contain a grid-native operator.

**Does NOT fix (out of scope):**
- Output connections to `GRID/Col`, `GRID/Row`, `GRID/Val`. Those were never serialized in 0.7.1; users still need to rewire them if using the generic GRID fallback.
- Operator state conversion for mismatched operators (Life pattern, Cascades state, LED buffers). Those will still load as defaults until per-operator state conversion is implemented.
- The separate issue of orphaned output-node targets pointing beyond `numIns`.

---

## 10. Implementation Checklist

If/when approved to implement:

1. Add includes/forward declarations for `op_life_classic_t` and `op_cascades_t` in `apps/bees/src/scene.c`.
2. Insert the focus-restoration block shown in §7 above.
3. Build (`make` in `apps/bees` via `aleph-builder` container).
4. Hardware test with:
   - `life.scn` — confirm grid keys route to Life, LEDs update.
   - A Cascades scene — confirm grid keys route to Cascades.
   - A Step/WW scene — confirm generic GRID fallback still appears and works.
   - A 0.8 native scene — confirm no regression in focus recall.
5. Remove or keep the now-redundant Bug 9 default-GRID fallback? **Recommendation:** keep it as a safety net for scenes with no grid-native operator.

---

## 11. References

- `apps/bees/src/scene.c` — scene load and current Bug 9 fix.
- `apps/bees/src/net.c` — `recallingScene` lifecycle, `net_unpickle()` operator loop.
- `apps/bees/src/net.h` — `recallingScene` extern.
- `apps/bees/src/net_monome.c` — `net_monome_set_focus()`, `monomeOpFocus`.
- `apps/bees/src/op.h` — `eOpFlagMonomeGrid`, `op_t` flags.
- `apps/bees/src/ops/op_life_classic.c` — Life focus guard.
- `apps/bees/src/ops/op_cascades.c` — Cascades focus guard.
- `apps/bees/src/ops/op_step.c`, `op_ww.c` — Step/WW default `focus = 0`.
- `apps/bees/src/scene_convert.c` — mismatch list including Life and Cascades.
- Commit `1fceab98b57d0e7a44eda8ace0244d01096bf3c1` — introduced `recallingScene` guard.
- `.context/grid-functionality-source.md` — prior investigation establishing 0.7.1 focus semantics.
- `.context/grid-cdc-investigation.md` — prior investigation of grid-op creation vs CDC detection.
- `.context/STATE.md` — project state and Bug 8/9 fix history.
