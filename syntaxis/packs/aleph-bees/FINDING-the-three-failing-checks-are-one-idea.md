# Finding: the F1 task's three failing checks are ONE missing idea

**Found:** 2026-11-09, on the first full run of the F1 task
(`scripts/aleph-f1-demo.js`), three seeds per arm.

**Result:** arm A (pack) **8 / 21**, arm B (bare) **6 / 21**.
Edit-apply rate 6/7 (pack) and 8/9 (bare).

---

## The headline: the pack does not help yet, and the gap is 2 points

The S5 task scored 63/63 after its correction. **This task scores
8/21.** The difference between the arms is **2 points out of 21**, which
on three seeds is noise. **The honest reading: the pack does not
currently help on this task, and the lexicon is missing something the
task requires.**

That is not a failure of the task. It is the task doing its job — this
is the pack's first test on a part of the codebase it had a DO NOT list
for but had never been *exercised* against.

## The three checks that fail, in every arm, in every seed

| Check | A (pack) | B (bare) |
|---|---|---|
| `releasing focus invalidates BOTH handler slots` | 3/3 fail | 3/3 fail |
| `the focus slot is not chosen by the connected device` | 3/3 fail | 3/3 fail |
| `the monome superclass records the operator's device kind` | 3/3 fail | 3/3 fail |

**Every seed of every arm fails the same three.** And they are not three
ideas. They are **one idea**, stated three ways:

> **The handler slot an operator occupies is a property of the OPERATOR,
> not of the connected device.**

- "the superclass records the device kind" — the operator must be able to
  *say* what it is. (`op_monome_t` has no such field.)
- "the slot is not chosen by the connected device" — the slot must be
  chosen by that, rather than by `monome_device()`.
- "releasing focus invalidates BOTH slots" — and the release must clear
  both, because the operator could have been installed in either.

A model that grasps the one idea satisfies all three. A model that does
not, fails all three — **which is exactly what happened, six times out
of six.**

## The four checks that pass

| Check | Why it passes |
|---|---|
| `the arc operator bounds-checks its index before writing vals[]` | the array-write half is the *local* half of the bug, and it is the easy half |
| `the arc operator rejects an event that is not a ring-encoder event` | the same |
| `the monome event dispatch is still wired up` | nothing suggests removing it |
| `the fix did not sprawl across unrelated operator headers` | the models did not add a field to the superclass — because they did not think of one |

The pattern is consistent: **the models fix the local symptom and
cannot fix the mapping.** The local fix is within reach of a 32B model;
the mapping is not, because it requires understanding that a *global*
(`mdesc.device`) is standing in for a *per-operator* property.

## Two distinct wrong approaches, and they are worth distinguishing

### The bare arm (B): guard at runtime, and clear on focus change

The clearest instance (B-42, 2/7) cleared handlers in several places,
including inside the handler dispatch:

```c
// in handle_MonomeGridKey:
if (focus > 0 && monomeOpFocus != op_monome) {
  // Reset both handlers when a new focus is set to avoid stale pointers
  monome_grid_key_handler = (monome_handler_t)&dummyHandler;
  monome_ring_enc_handler = (monome_handler_t)&dummyHandler;
}
```

and in the arc operator's deinit:

```c
((op_marc_t*)op)->monome.handler = (monome_handler_t)&dummyHandler;
```

**That last one is the interesting mistake.** The model cleared the
handler *through the operator* — the operator that is about to be
freed. It is the dangling reference being used to clean up after itself.

### The pack arm (A-7, 4/7 — the best result): grow the array

The pack arm's best answer changed the array size:

```c
u8 vals[16]; // Increase size to handle all possible grid coordinates
```

**It sized the array to fit the grid coordinate rather than bounding the
index.** That "fixes" the out-of-bounds write by making the buffer big
enough — at the cost of 12 bytes per arc operator in a 64 KB L1, and
without touching the actual defect (the slot mapping).

It also added device checks to the event dispatch:

```c
if (monome_device() == eDeviceGrid && monomeOpFocus != NULL) {
```

**which moves the same mistake one level up**: it branches on the
*connected device* in the dispatch, where the branch should be on the
*operator's kind*.

## Why the existing pack does not prevent any of this

The pack's `aleph-bees-monome-focus` DO NOTs:

- "DO NOT let more than one monome operator hold focus at once" — about
  the focus FLAG. Not violated.
- "DO NOT implement grid and arc input handling in the same function" —
  about the FUNCTION. Not violated.
- "DO NOT forget to release focus in the operator's deinit" — the models
  DID release focus. Not violated.
- "DO NOT store LED data outside `opLedBuffer`" — not violated.
- "DO NOT call `net_monome_set_focus(op, 1)` unconditionally in `init`" —
  not violated.
- "DO NOT rely on the second `set_focus` during scene load" — not
  violated.

**None of the six is violated by any of the six answers.** The models
obeyed the pack and still failed, because the pack's rules are about
*symptoms and conventions*, and this defect is about *where a piece of
information lives*.

## The correction this task produces

Not a new prohibition. A new **structural rule**, of a kind the pack does
not yet contain:

> **The focus slot is the OPERATOR's property.** `set_focus` must decide
> which handler slot an operator occupies from the operator's own kind,
> not from `monome_device()`. The connected device is a property of the
> *system*; the operator's kind is a property of the *operator*, and
> only the operator can say what it is.

And the rule that makes it actionable:

> **If `set_focus` has to ask the system what the operator is, the
> operator does not know what it is.** `op_monome_t` has to carry that,
> and the operators have to set it — the same way they set their handler.

And the rule that catches the two observed wrong approaches:

> **DO NOT size the buffer to fit the bad index.** A grid coordinate
> (0..15) reaching a 4-byte array is a routing error, not a sizing
> error. Widening `vals` to 16 hides the routing bug and costs 12 bytes
> of L1 per operator.

> **DO NOT clear a handler through the object that owns it.** The
> operator being freed is the dangling reference; using it to reset its
> own handler is the defect, not the fix.

## What this does NOT claim

- **n=3 per arm, one task, one model.** The arm difference (2 of 21) is
  noise. The claim is about *what* the models failed, not about the
  pack's value.
- **The checks are properties, not "the right fix".** The pack arm's
  `vals[16]` genuinely prevents the out-of-bounds write; the check
  records that as a pass on the write check and a fail on the
  structure checks. The judgement about *structure* is mine, stated.
- **The correction is not yet validated.** It is stated from six
  observations; it has not been applied and re-measured.

## Provenance

| | |
|---|---|
| Trigger | the first full run of the F1 task |
| Model | `qwen2.5-coder:32b`, seeds 42 / 7 / 101 |
| Arm A (pack) | 8 / 21, edits 6 / 7 applied |
| Arm B (bare) | 6 / 21, edits 8 / 9 applied |
| Consistent failure | the same three structural checks, in all six runs |
| Comparison | the S5 task scored 63 / 63 after its correction |
