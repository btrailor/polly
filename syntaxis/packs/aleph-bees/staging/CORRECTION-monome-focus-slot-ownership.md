# Staged correction: `aleph-bees-monome-focus` — the focus slot belongs to the operator

**Status:** STAGED — derived from six model answers (three seeds × two
arms) on the F1 task. Not yet applied; applying it and re-measuring is
the next step.
**Raised by:** the F1 task's first full run (`scripts/aleph-f1-demo.js`).
**Date:** 2026-11-09.

---

## Why this correction exists

The F1 task asks the model to fix the monome focus defect. **Every seed
of every arm failed the same three structural checks** — arm A (pack)
8/21, arm B (bare) 6/21, and the gap between them is 2 points out of 21,
which on three seeds is noise.

The three failing checks are not three ideas. They are one idea stated
three ways:

> **The handler slot an operator occupies is a property of the OPERATOR,
> not of the connected device.**

**The existing pack's six monome-focus DO NOTs are not violated by any of
the six answers.** Not one. The models obeyed the pack and still failed,
because every rule in the pack is about a *symptom or a convention*, and
this defect is about **where a piece of information lives**.

That is the gap this correction closes: the pack has no rule of the form
"this information belongs to the object, not to the system."

## What the models actually did

Two distinct wrong approaches, both worth naming because the correction
has to catch both.

**The bare arm: guard at runtime, and clear the handler through the
object that owns it.**

```c
// in the arc operator's deinit:
((op_marc_t*)op)->monome.handler = (monome_handler_t)&dummyHandler;
```

The operator that is about to be freed is the dangling reference, and it
is being used to clean up after itself.

**The pack arm's best answer (4/7): size the buffer to fit the bad
index.**

```c
u8 vals[16]; // Increase size to handle all possible grid coordinates
```

A grid coordinate (0..15) reaching a 4-byte array is a **routing**
error, not a **sizing** error. And it also added a device check to the
event dispatch:

```c
if (monome_device() == eDeviceGrid && monomeOpFocus != NULL) {
```

which moves the same mistake one level up — branching on the connected
device where the branch belongs on the operator's kind.

---

## The fix

### Edit 1 of 2 — `packs/aleph-bees/patterns/aleph-bees-monome-focus.json`

Two rules added to the DO NOT list, in the pack's usual shape.

```replace
FIND:
- DO NOT store LED data outside `opLedBuffer` — `net_monome_set_focus()` points the global `monomeLedBuffer` at the operator's `opLedBuffer[MONOME_MAX_LED_BYTES]`.

REPLACE:
- DO NOT store LED data outside `opLedBuffer` — `net_monome_set_focus()` points the global `monomeLedBuffer` at the operator's `opLedBuffer[MONOME_MAX_LED_BYTES]`.
- DO NOT choose the focus slot by the CONNECTED DEVICE — `net_monome_set_focus()` must decide which handler slot an operator occupies from the OPERATOR'S OWN KIND, not from `monome_device()`. `monome_device()` is a property of the SYSTEM; the operator's kind is a property of the OPERATOR, and only the operator can say what it is. Keying on the connected device means the mapping changes when a device is plugged or unplugged, and an arc operator then occupies the grid slot and receives grid key events.
- DO NOT size the buffer to fit a bad index — a grid coordinate (0..15) reaching `op_marc_t.vals[4]` is a ROUTING error, not a sizing error. Widening `vals` to 16 hides the routing bug and costs 12 bytes of L1 per operator on a 64 KB part. Fix where the index comes from, or bound the index where it is used.
- DO NOT clear a handler through the object that owns it — an operator being freed IS the dangling reference, so resetting its handler from its own deinit uses the defect to clean up after itself. The handler slots are globals; clear them as globals.
```

### Edit 2 of 2 — `packs/aleph-bees/patterns/aleph-bees-monome-focus.json`

A positive statement of the invariant, so the rules above have
something to point at. The pack's style is a mix of prohibitions and
positive statements; a structural invariant needs the positive form.

```replace
FIND:
## Rules

REPLACE:
## The focus model

`net_monome_set_focus()` maps an operator to one of TWO handler slots:
`monome_grid_key_handler` for grid key events, `monome_ring_enc_handler`
for ring encoder events. `handle_MonomeGridKey()` and
`handle_MonomeRingEnc()` each call the pointer in their own slot.

**The slot an operator occupies is the OPERATOR's property.** An operator
is a grid operator or an arc operator, and that is true regardless of
which device is plugged in. So:

- `op_monome_t` carries the operator's kind, alongside its handler. This
  is what the operator uses to say what it is.
- `set_focus` reads that field, never `monome_device()`.
- The release path clears **both** slots, because the operator that is
  going away may have occupied either one, and the other would then point
  at freed memory.
- An operator's handler must tolerate an event of the wrong kind, because
  the dispatch table is a pair of globals and a stale one can be called.

The three rules below follow from that.

## Rules
```

---

## Why these exact words

**"The slot is the operator's property"** is the positive statement; the
DO NOTs are its consequences. A model that grasps the positive statement
can derive the rules; a model given only the rules has to memorise them.

**"The connected device is a property of the system"** — the distinction
that makes the rule actionable. `monome_device()` is not wrong to exist;
it is wrong to *ask*. The failure is asking the system about the
operator.

**"An operator being freed IS the dangling reference"** — this names the
circularity in the bare model's fix, which is otherwise invisible: the
code looks correct because it does clear the handler.

**"A ROUTING error, not a sizing error"** — names the category error in
the pack arm's fix. `vals[16]` compiles, silences the corruption, and
costs memory. The rule has to say *why* that is wrong, or a model will
keep choosing it.

**The three rules are stated with the mechanism, not just the
prohibition.** Each names what the code does and what it should do
instead, because a rule that only says "don't" leaves the model to
invent an alternative — and the observed failure was inventing a *plausible
but wrong* alternative.

---

## What this correction does NOT claim

- **It is not validated.** It is derived from six answers and has not
  been applied and re-measured. Applying it and re-running the F1 task
  is the next step, and the result is not yet known.
- **It does not claim the pack will now win.** The F1 arm difference is
  currently noise (2 of 21). This correction is aimed at a *specific*
  gap — the pack's rules are all symptom-shaped, and this defect is
  structure-shaped.
- **It does not change the operator or codemap entries.** The defect is
  in the monome layer.
- **It changes no confidence check.**

---

## How to approve it

```bash
cd ~/.openclaw/workspace/projects/syntaxis

node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-monome-focus-slot-ownership.md \
  --dry-run

node scripts/apply-correction.js --pack packs/aleph-bees \
  --correction packs/aleph-bees/staging/CORRECTION-monome-focus-slot-ownership.md
```

---

## The verification that comes after

```bash
cd ~/.openclaw/workspace/projects/syntaxis
node scripts/aleph-f1-demo.js --seeds 42,7,101 --out /tmp/aleph-f1-v3
```

**The prediction to test:** the three structural checks that failed in
all six runs should now pass in at least some of them — the models had
the *information* (the excerpt showed the whole function and the
superclass); what they lacked was the *idea* that the slot belongs to
the operator.

**The honest caveat:** this is the first correction in this line of work
that is not derived from a *missing file* or a *missing anchor line*. It
is derived from a missing **idea**, and whether the pack can carry an
idea to a 32B model is a different question from whether it can carry a
file path. If the score does not move, that is the finding.

---

## Provenance

| | |
|---|---|
| Trigger | the F1 task's first full run |
| Model | `qwen2.5-coder:32b`, seeds 42 / 7 / 101, arms A and B |
| Arm A (pack) | 8 / 21, edits 6 / 7 applied |
| Arm B (bare) | 6 / 21, edits 8 / 9 applied |
| Failing in 6/6 runs | release clears both slots; slot not chosen by the connected device; superclass has no device kind |
| Existing pack rules violated | **none** |
| Full diagnosis | `packs/aleph-bees/FINDING-the-three-failing-checks-are-one-idea.md` |
