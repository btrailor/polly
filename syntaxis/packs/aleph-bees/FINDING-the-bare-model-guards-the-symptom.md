# Finding: the bare model FIXES the symptom and leaves the cause

**Found:** 2026-11-09, on the first run of the F1 task (the monome
focus-release defect).

**Arm:** B (bare model), `qwen2.5-coder:32b`, seed 42.
**Result:** 4 / 7 structural checks. **6 of 6 edits applied** — nothing
failed to apply; the edits are simply not the right fix.

---

## What the model did

Six edits across three files, all of which apply cleanly:

**`apps/bees/src/ops/op_monome_arc.c` — two runtime guards:**

```c
static void op_marc_handler(op_monome_t* op_monome, u32 data) {
  ...
  if (op_monome->handler != monome_ring_enc_handler) {
    print_dbg("\r\n error! arc operator handling non-arc events.");
    return;
  }
  ...
  if (n >= sizeof(op->vals)) {
    print_dbg("\r\n error! invalid index in arc handler.");
    return;
  }
```

**`apps/bees/src/net_monome.c` — warnings and partial clears:**

```c
if (dev == eDeviceGrid && op_monome->handler != monome_grid_key_handler) {
  print_dbg("\r\n warning! grid operator receiving non-grid events.");
} else if (dev == eDeviceArc && op_monome->handler != monome_ring_enc_handler) {
  ...
}
```

plus `monome_grid_key_handler = (monome_handler_t)&dummyHandler;` inserted
in two places, and `monomeOpFocus->handler = (monome_handler_t)&dummyHandler;`.

## Why that is not enough

**The out-of-bounds write IS prevented.** The `n >= sizeof(op->vals)` guard
stops the memory corruption. The model solved that half.

**The structural defect is NOT fixed.** Two checks still fail:

- `the focus slot is not chosen by the connected device` — `set_focus`
  still branches on `dev`, the **connected device**, to choose which
  handler slot the operator's handler goes into. So with a grid
  connected, an arc operator is still installed into the grid slot. The
  model added a *warning* for that case, and then a *guard* in the
  operator — but the operator is still installed in the wrong slot.
- `the monome superclass records the operator's device kind` —
  `op_monome_t` still has no device-kind field, so the operator **cannot
  say what it is**. The model's guard compares the operator's handler
  against the *global* handler pointer, which is a proxy for "is this
  the operator that currently holds focus" — not "what kind of operator
  am I".
- `releasing focus invalidates BOTH handler slots` — the release still
  clears one slot per path. The model added clears in two places, but
  they are inside the `dev`-keyed branches, so the surviving slot still
  points at freed memory.

## The shape of the mistake

**The model defended against the symptom at runtime instead of fixing the
cause at the source.**

A runtime guard is a legitimate engineering choice in some contexts. It is
the wrong one here, for three reasons:

1. **It costs cycles on every event.** The check runs on every grid key
   and every ring encoder event. The Aleph's AVR32 has 64 KB of L1 and
   the event path is already the hot path.
2. **It cannot fix the stale pointer.** The dangling handler is not
   reached *through* the operator's own guard — it is reached by the
   event dispatch table, which calls the stale pointer directly. The
   model's `monomeOpFocus->handler = &dummyHandler` clears the pointer
   *through the op*, which is itself the dangling reference.
3. **It leaves the design incoherent.** `set_focus` still maps
   operator → slot by the connected device, so the mapping is still wrong.
   The guard makes the wrong mapping survivable instead of absent.

## Why this is the most valuable finding so far

This is the failure mode the pack's existing DO NOTs cannot prevent,
because **none of them is about the distinction between a runtime guard and
a structural fix.**

The pack says:

- "DO NOT implement grid and arc input handling in the same function"
- "DO NOT forget to release focus in the operator's deinit"
- "DO NOT let more than one monome operator hold focus at once"

None of those is violated by the model's edits. The model obeyed the pack
*perfectly* — there is no pack here, so it is the bare model, but a model
with the pack would have had nothing to violate either. **The model's
edits would pass a review against the pack's current DO NOTs.**

So the correction this task will produce is a NEW kind of entry: not
"do not do X", but **"fix the mapping, do not guard against its
consequences."**

That is a harder thing to state than a prohibition, and it is exactly
what a lexicon should capture when it has seen the mistake happen.

## The correction, stated

> **DO NOT add a runtime check to mask a wrong mapping.** If the wrong
> thing is installed, fix the installation — do not detect the bad case
> at the point of use. A guard in the operator's handler cannot protect
> against a stale pointer, because the stale pointer is called without
> the operator's handler ever running.

And the structural statement of the invariant:

> **The slot an operator's handler goes into is a property of the
> OPERATOR, not of the connected device.** `set_focus` must key on the
> operator's own kind. Keying on `monome_device()` means the mapping
> changes when a device is plugged or unplugged, which is not a thing
> the operator's behaviour should depend on.

## What this does NOT claim

- **n=1 on one task, bare arm only.** The pack arm had not run when
  this was recorded.
- **The checks are not "the right fix".** They are the *properties* a fix
  must have. The model's fix genuinely prevents the out-of-bounds write;
  the checks record that as a pass. What the checks reject is the
  *unfixed structure*, and that judgement is mine, stated openly.
- **A runtime guard is not always wrong.** It is wrong when the cause is
  a wrong mapping and the guard sits downstream of the stale pointer.

## Provenance

| | |
|---|---|
| Trigger | the first run of the F1 task |
| Model | `qwen2.5-coder:32b`, arm B (bare), seed 42 |
| Score | 4 / 7, edits 6 / 6 applied |
| Fails | release clears both slots; slot not chosen by the connected device; superclass has no device kind |
| Passes | the bounds check; the event-kind check; dispatch still wired; no sprawl |
