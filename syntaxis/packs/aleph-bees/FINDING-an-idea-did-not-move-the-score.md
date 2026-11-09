# Finding: the first correction derived from an IDEA did not move the score

**Found:** 2026-11-09, on the re-measurement of the F1 task after the
monome-focus correction (`acb0edf`).

**Result: 8 / 21 — unchanged from before the correction.**

| | before the correction | after |
|---|---|---|
| arm A (pack) | 8 / 21 | **8 / 21** |
| arm B (bare) | 6 / 21 | — (not re-run) |
| edit-apply rate | 6 / 7 | **25 / 28** |

**This is the first correction in this line of work that did not move the
score.** The two before it (the operator entry, the codemap anchor lines)
each moved it substantially. So the finding is about *what kind of
knowledge a lexicon can carry*.

---

## What the model did with the new rule

The model **read the new rule and used it**. The correction says the slot
must be chosen by the operator's kind, not by the connected device — and
the model wrote:

```c
// anchored on: //// FIXME: differentiate on device type (grid/arc)
    if (op_monome->handler == monome_grid_key_handler) {
      print_dbg("\r\n op_monome is a grid handler");
      dev = eDeviceGrid;
    } else if (op_monome->handler == monome_ring_enc_handler) {
      print_dbg("\r\n op_monome is a ring handler");
      dev = eDeviceArc;
    }
```

**It tried to DERIVE the operator's kind — and derived it circularly.**

The operator's kind is inferred by comparing the operator's handler
pointer against the global handler pointer. But the global is set *by the
operator*, when it takes focus. So the comparison answers "what did this
operator install last time", not "what kind of operator is this". If the
operator has never taken focus, both comparisons fail and the kind is
unknown. If a previous operator installed the global, the answer is
*that* operator's kind.

**The rule reached the model and the model could not execute it**, because
the rule says the kind must be a property of the operator, and the model
had no way to *make* it one. It looked for the information in the place
the information was not.

## And a worse failure in the same answer

```c
// anchored on: // we don't want the second call to *unset* focus!
    if (focus == 0) {
      return; // skip clearing focus if deinitializing
    }
```

**That returns from the release path before any handler is cleared.** It
makes the *symptom* the stale pointer go away — by never releasing focus
at all. The operator's focus flag stays set, the global handler pointer
keeps pointing at it, and the operator is freed anyway.

This is the same failure the bare arm showed in the first run, in a
different costume: **make the bad path unreachable instead of fixing the
mapping.** The new rule ("do not choose the slot by the connected
device") does not prevent it, because the model is not disobeying the
rule — it is applying it in a way that makes the rule irrelevant.

The other answers in this run show the same shape: a NULL-check on
`monomeOpFocus` in the dispatch, a bounds check in the arc handler, and
`op->super.flags |= (1 << eOpFlagMonomeRing);` — a *flag* on the
operator, which is the right idea, but set in the wrong place and never
read.

## Why this is not a failure of the correction's wording

I checked the alternative explanations before recording this:

**"The rule was too abstract."** Possible. The rule says "the slot is
the operator's property" and the model needed to know *how* to make it
so. The pack's positive statement says `op_monome_t` carries the kind
"alongside its handler" — but it does not say **where the operator sets
it**, and that is exactly the step the model could not take.

**"The excerpt did not show the place to set it."** **This is the
measurable cause, and it is checkable.** The excerpt shows the arc op's
`init` and `deinit`, and the superclass — but the model would have to
*add* a field to `op_monome_t` and *set* it in each operator's init.
Setting it in the arc op's init requires knowing that
`op->monome.deviceKind = eDeviceArc;` goes next to
`op->monome.handler = ...` — which the excerpt *does* show. So the
information was present.

**But the excerpt did NOT show any operator that already sets a device
kind**, because none exists. The model had to invent the convention
*and* apply it. Inventing a convention is a different task from applying
one, and the pack's job is to apply, not to invent.

**"The check is too strict."** The check requires a device-kind field.
The model set `op->super.flags |= (1 << eOpFlagMonomeRing);` — a flag on
the operator. That IS the operator carrying its kind. The check does not
recognise it, because it looks for a field in `op_monome_t` specifically.

**That one is a real finding about the check.** The model's flag-based
approach is a legitimate way for an operator to record its kind, and my
check rejects it for a reason that is about *where* the kind is stored,
not about *whether* it is stored. A check that only accepts one
representation will reject valid alternatives, and that is how a
measurement starts to enforce a style rather than a property.

## What this changes

**The three failing checks are not one idea after all.** They are one
idea *plus* a representation requirement, and I had conflated them:

- The *idea*: the slot is the operator's property. — the correction
  teaches this, and the model reached for it.
- The *representation*: the kind must be in `op_monome_t`. — the check
  requires this, and nothing taught it.

**So the correction is probably right and the CHECK is wrong.** The next
step is to widen the check to accept *any* per-operator record of the
kind — a field in `op_monome_t`, a superclass flag, anything the operator
sets at init and the dispatch can read.

**And the deeper lesson, which is the valuable part of this finding:**

> **A pack can carry an IDEA only if the idea names the MECHANISM that
> implements it.** The codemap anchor-lines correction worked because
> "the anchor line is `const op_desc_t op_registry[numOpClasses] = {`"
> is a *quotable fact* — the model could copy it. "The slot is the
> operator's property" is a *principle* — the model could not execute it
> without being told the mechanism, and inventing the mechanism is a
> different kind of work.

That is why the S5 corrections worked and this one did not: both of the
S5 corrections were about **facts the model could copy**, and this one
was about **a principle the model had to instantiate**.

**And the corollary for the check:** a check that encodes one
representation of a principle will reject the other valid
representations, and will report "the model did not understand" when the
truth is "the model chose a different encoding". That is a false
negative dressed as a finding.

## What this does NOT claim

- **n=3, one task, one model, arm A only.** The bare arm was not re-run,
  so the arm comparison after the correction is unknown.
- **The correction is not disproven.** It may be exactly right and simply
  incomplete. The likely next step is to add the MECHANISM — *where the
  kind is recorded and where it is set* — and to widen the check.
- **The check is not proven wrong.** It is proven **narrow**. It accepts
  one representation and rejects another that may be equivalent. That
  is enough to make its 3/3 failures partly an artifact.

## Provenance

| | |
|---|---|
| Trigger | the re-measurement of the F1 task after `acb0edf` |
| Model | `qwen2.5-coder:32b`, arm A (pack), seeds 42 / 7 / 101 |
| Score | 8 / 21 — unchanged from before the correction |
| Edit-apply rate | 25 / 28 — up from 6 / 7 |
| The model's attempt | derives the operator's kind by comparing the handler pointer to the global handler pointer — circular |
| The model's worse attempt | `if (focus == 0) { return; }` in the release path — skips the release entirely |
