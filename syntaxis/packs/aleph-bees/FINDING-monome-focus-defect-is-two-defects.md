# Finding: the monome focus defect is TWO defects, and the out-of-bounds one is live today

**Found:** 2026-11-09, while scoping the F1 lexicon task (the monome
focus-release defect, `ROADMAP-2026.md` §3.4 item F1).

**Status:** the ROADMAP's account of this defect needs correcting. It says
both defects "become guaranteed once grid and arc are connected together."
One of them is already reachable.

---

## The mechanism

`net_monome_set_focus()` (`apps/bees/src/net_monome.c:48`) chooses which
handler slot to install, and which to clear, from **`dev`**:

```c
void net_monome_set_focus(op_monome_t* op_monome, u8 focus) {
  eMonomeDevice dev = monome_device();     // <-- the CONNECTED device
  ...
  if(focus > 0) {
    if(dev == eDeviceGrid) {
      monome_grid_key_handler = op_monome->handler;   // grid slot
      ...
    } else if(dev == eDeviceArc) {
      monome_ring_enc_handler = op_monome->handler;   // arc slot
    } else {
      // "no handler was set. bad device type maybe?"
      monome_grid_key_handler = op_monome->handler;   // BOTH, as a fallback
      monome_ring_enc_handler = op_monome->handler;
    }
    monomeOpFocus = op_monome;
    *(op_monome->focus) = 1;
  } else {
    if(dev == eDeviceGrid) {
      monome_grid_key_handler = (monome_handler_t)&dummyHandler;   // clears ONE
      monomeLedBuffer = defaultLedBuffer;
    } else if(dev == eDeviceArc) {
      monome_ring_enc_handler = (monome_handler_t)&dummyHandler;   // clears ONE
    }
    monomeOpFocus = NULL;
    *(op_monome->focus) = 0;
  }
}
```

`dev` is `monome_device()` → `mdesc.device`
(`libavr32/src/monome.c:493`), which is the **connected device**, set from
the serial handshake (`monome.c:611` grid / `monome.c:634` arc).

**The branch is chosen by the connected device, but the handler belongs to
the op.** Those are different things, and nothing in the structure keeps
them in agreement.

## Defect 1 — the dangling handler pointer (as the roadmap describes)

The release branch clears **only the slot for the releasing device's
type**. So an **arc** op releasing focus while a **grid** is connected
clears `monome_grid_key_handler` and leaves `monome_ring_enc_handler`
pointing at `op_marc_handler`. The op is then freed
(`net.c`: `op_deinit(op); freeOp(op);`), and the pointer dangles.

## Defect 2 — the out-of-bounds write: **reachable today**, not later

The roadmap says this becomes guaranteed "once grid and arc are connected
together." That is not right as it stands, because of the **install**
branch, not the release branch.

**With a GRID connected and an ARC op taking focus:**

1. `op_marc_init()` calls `net_monome_set_focus(&(op->monome), 1)`
   (`op_monome_arc.c:98`).
2. `dev == eDeviceGrid` (a grid is connected), so the install branch
   takes the **grid** path and sets
   `monome_grid_key_handler = op_monome->handler` — which is
   `op_marc_handler`, the **arc** op's handler
   (`op_monome_arc.c:57`).
3. A grid key event arrives. `handle_MonomeGridKey` calls
   `(*monome_grid_key_handler)(monomeOpFocus, data)`
   (`handler.c:140`) — so **`op_marc_handler` receives a grid event**.
4. Inside `op_marc_handler` (`op_monome_arc.c:150`):
   `monome_ring_enc_parse_event_data(data, &n, &v)` extracts `n` from
   `bdata[0]`. For a grid event that byte is the **grid x coordinate,
   0..15**.
5. `op->vals[n]` — and `op_marc_t.vals` is **`u8 vals[4]`**
   (`op_monome_arc.h:28`).

**So a grid key event writes past the end of `op->vals` — today, with a
grid connected and an arc operator in the patch.** `n` up to 15 into a
4-byte array.

The dispatch table has *separate* pointers per event type
(`handle_MonomeGridKey` → `monome_grid_key_handler`,
`handle_MonomeRingEnc` → `monome_ring_enc_handler`), so the arc handler
is not reached by a *ring* event with a grid-sized index. The path that
reaches it is the **install branch choosing the wrong slot** — the op's
type is never consulted, only the connected device.

This is worth stating precisely because it changes the fix: the bug is
**not** only about release. It is that `set_focus` maps *op → slot* using
the *device* rather than the *op's* kind.

## Why the fix likely needs `net_monome.c`, and what it costs

**The op cannot tell what kind it is.** `op_monome_t`
(`apps/bees/src/net_monome.h:26`) is:

```c
typedef struct _op_monome {
  monome_handler_t handler;
  volatile io_t *focus;
  u8 opLedBuffer[MONOME_MAX_LED_BYTES];
  void* op;
} op_monome_t;
```

**There is no device-type field.** So a fix that keys on the op's kind has
to *add* one, and that touches **nine op headers**
(`op_cascades.h`, `op_kria.h`, `op_life.h`, `op_life_classic.h`,
`op_monome_arc.h`, `op_monome_grid_classic.h`, `op_monome_grid_raw.h`,
`op_step.h`, `op_ww.h`) plus every op that constructs the struct.

**A narrower fix lives entirely in `net_monome.c`:** install the handler
into **both** slots on focus, and clear **both** on release. Then the
connected device no longer decides the mapping, and the release path
cannot leave a stale pointer. The cost is that a grid op would then also
receive ring-encoder events (and vice versa) — which the handlers must
tolerate, and which the arc handler demonstrably does NOT (it writes
`op->vals[n]` from the event's first byte).

So the narrow fix needs the *handlers* hardened as well, which means the
op files.

**Neither answer is obvious, and that is the point:** this is a task where
the fix's *shape* is a judgement, which is exactly the kind of thing a
lexicon should capture once it has been seen work.

## The `monomeConnect` path does not clear focus

`net_monome_connect()` (`net_monome.c:129`) sets `monomeConnect = 1` and
arms the timer. It does **not** touch `monomeOpFocus` or either handler
pointer. So a device change (grid unplugged, arc plugged in) leaves the
previously-installed handler in place, and `dev` now reports the new
device — so the next `set_focus` call takes a different branch than the
one that installed it.

## What this means for the task

The task is well-founded, and **better grounded than the roadmap states**:
the out-of-bounds write is a live bug, not a future one.

But the task must be scoped carefully. A task that says "fix the crash"
leaves the fix's shape unconstrained, and a small model will reach for the
narrowest change that makes a checker pass. The task should therefore
require a fix that is **correct for the general case**, and the lexicon's
job is to teach what "the general case" means here.

---

## Provenance

| | |
|---|---|
| Trigger | scoping the F1 lexicon task from `ROADMAP-2026.md` §3.4 |
| Tree | `~/aleph` at `3c1601ef` |
| Verified | install branch, release branch, `monome_device()`, the two handler assignments, `op_marc_t.vals` size, the grid/ring dispatch table, `op_monome_t` layout |
| Correction to the roadmap | defect 2 is reachable today, not only after grid+arc are connected together |
