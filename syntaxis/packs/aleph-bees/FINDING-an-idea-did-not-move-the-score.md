# Finding: the first correction derived from an IDEA did not move the score

**Found:** 2026-11-09, on the re-measurement of the F1 task after the
monome-focus correction (`acb0edf`).

**Result: 8 / 21 — unchanged from before the correction.**

> **SUPERSEDED BY THE MEASUREMENT BELOW.** The score did not move, but
> the CAUSE turned out to be the check, not the correction: the check
> required a device-kind field in `op_monome_t` when the codebase
> **already has** the mechanism (`eOpFlagMonomeGrid` / `eOpFlagMonomeRing`,
> set by every monome operator). The model found the flag and used it,
> and the check rejected it for being in the wrong place. The check was
> fixed (`f9aec4e`) and the re-measurement is at the end of this file.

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


---

# AFTER THE CHECK WAS FIXED: 12 / 24

With the check corrected to accept any per-operator record of the kind
(`f9aec4e`), the same pack and the same task score **12 / 24**:

| Seed | Score | Edits applied |
|------|-------|---------------|
| 42 | 3 / 8 | 9 / 11 |
| 7 | 5 / 8 | 7 / 7 |
| 101 | 4 / 8 | 9 / 10 |

**The score moved from 8/21 to 12/24, and every point of that move is
attributable to the check fix, not to the correction.** The correction
was already in the pack for both runs.

## What changed, exactly

**`the operator can say what kind of device it is` now PASSES in all
three seeds.** It failed 3/3 before, because it demanded a field the
codebase does not need.

**`set_focus reads the operator's declared kind` passes in ONE seed
(A-101) and fails in two.**

A-101's answer is the one that got it:

```c
} else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
  monome_grid_key_handler = op_monome->handler;
} else if (op_monome->super.flags & (1 << eOpFlagMonomeRing)) {
  monome_ring_enc_handler = op_monome->handler;
```

**It used the mechanism the codebase already has, and keyed the install
on the operator's declared kind.** That is exactly the correct fix — one
seed out of three found it, *after* the pack told it the principle.

And its release edit:

```c
} else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
  monome_grid_key_handler = dummyHandler;
} else if (op_monome->super.flags & (1 << eOpFlagMonomeRing)) {
  monome_ring_enc_handler = dummyHandler;
```

**which is right in principle and still leaves the other slot stale** —
so `releasing focus invalidates BOTH handler slots` fails. The model
understood "key on the operator's kind" and carried the *conditional*
structure along with it. The release must clear both, unconditionally.

## The shape of the remaining failure, across all three seeds

| Check | fails |
|-------|-------|
| `releasing focus invalidates BOTH handler slots` | 3/3 |
| `the focus slot is not chosen by the connected device` | 3/3 |
| `set_focus reads the operator's declared kind` | 2/3 |
| `the arc operator bounds-checks its index` | 2/3 |
| `the arc operator rejects an event that is not a ring-encoder event` | 2/3 |

**The release path is the one that never gets fixed.** Every seed
attempted it and every seed got it partly wrong — the commonest answer
clears the slots *conditionally*, keyed on the operator's kind, which
still leaves the other slot pointing at freed memory.

**That is the sharpest thing the task has taught so far, and it is a
statement about the release path specifically:** knowing the rule
("the slot is the operator's property") is not the same as knowing that
the release must be *unconditional*. A conditional release is still
conditional — it still clears one slot per path.

## The corrected statement of the correction

The correction as applied says the slot is the operator's property. That
is right and it demonstrably moved one seed to the correct install. What
it does not yet say is what the release must do. The next revision needs:

> **The release path clears BOTH slots, unconditionally.** Keying the
> release on the operator's kind is still conditional, and a conditional
> release leaves one slot pointing at freed memory. There is no operator
> to ask on the way out — the operator is the thing being freed.

## The lesson, corrected

The first version of this finding concluded:

> *A pack can carry an IDEA only if the idea names the MECHANISM that
> implements it.*

**That was half right, and the wrong half was mine.** The pack did not
need to name the mechanism — the codebase already had it, and the model
found it once the principle told it to look. What the pack needed to say
was the principle, and the CHECK needed to accept the mechanism the
codebase already used.

The corrected lesson:

> **A check that encodes ONE representation of a principle rejects the
> other valid representations, and reports "the model did not understand"
> when the truth is "the model chose a different encoding."** The
> correction was right; the instrument was narrow. When a measurement
> does not move after a correction, **check the instrument before
> concluding the correction was wrong** — and check it by asking whether
> a legitimate alternative would have been accepted.

That check is cheap and it is mechanical: write the reference fix in the
*other* representation and see whether the checks accept it. The first
version of the reference fix added a field to `op_monome_t`; the
codebase's own convention is a flag. Both are legitimate; only one was
accepted.

## The numbers, honestly

| | before the correction | after the correction, before the check fix | after both |
|---|---|---|---|
| arm A (pack) | 8 / 21 | 8 / 21 | **12 / 24** |
| arm B (bare) | 6 / 21 | not re-run | not re-run |
| edit-apply rate | 6 / 7 | 25 / 28 | 25 / 28 |

**The bare arm has not been re-run against the corrected check**, so the
arm comparison after the fix is unknown. It was 2 points out of 21
before — noise — and it is not claimed to be anything else now.


---

# ADDENDUM: THE HARNESS HAD NO COMPILE GATE, AND THAT WAS A REAL GAP

**Found while re-measuring with the member-existence check added.**

The seed-101 answer wrote:

```c
} else if (op_monome->super.flags & (1 << eOpFlagMonomeGrid)) {
  monome_grid_key_handler = op_monome->handler;
}
```

**`op_monome_t` has no `super` member.** It has `handler`, `focus`,
`opLedBuffer` and `op`. So that does not compile — and the answer scored
**4/8** on it, because every check in the harness is a TEXT check. The
check `set_focus reads the operator's declared kind` saw
`eOpFlagMonomeGrid` and passed it.

**Neither harness compiles the model's output.** The `c-compile` gate
exists in the conductor domain, but it is wired to the `build_bees`
action and requires the Docker toolchain, which is not available here.
The S5 harness runs `symbol-registered` and `event-contract`; the F1
harness runs the same two. Neither is a compiler.

**So a fix that cannot be built scored 4/8.** That is the worst class of
measurement defect: it reports success for code that does not exist.

## What was added

A ninth check: **the fix names only members of `op_monome_t` that
exist.** The struct's members are parsed from the header, and every
`op_monome->X` reference in the edited function is checked against them.
It also rejects dereferencing `op_monome->op`, which is a `void*`.

This is not a substitute for a compile gate — it catches one class of
error, the class that bit us. A real compile gate needs the AVR32
toolchain, and the honest statement is that **the F1 task is not
compile-verified.** What it *is* is now free of the specific failure
where a text check passes an unbuildable answer.

**The corrected reference fix went through the same defect twice**, and
that is the most instructive part:

- Version 1 read `op_monome->flags` — a member that does not exist.
- Version 2 added a `deviceKind` field to `op_monome_t` and read it —
  but nothing ever SET it, so it read an uninitialised field. **The
  same defect as the model's answer, in my own harness.**
- Version 3 reads the flag the operators already set:
  `((op_t*)op_monome->op)->flags & (1 << eOpFlagMonomeGrid)`.

**Version 2 is the one worth remembering.** It "fixed" the check by
adding a field, and the check passed — but the fix was incomplete in
exactly the way the model's answer was: it read something nothing
assigns. **A check that passes a reference fix is not proof the
reference fix works.** The reference fix has to be *read*, not just
applied.

And a fourth version's worth of trap, this one in the patch strings
themselves: the C source contains a LITERAL backslash-r inside
`print_dbg("\r\n ...")`. In a JavaScript template literal `\r` is an
escape that evaluates to a carriage return, so a find string written
that way does not match the file — and the patch silently fails to
apply. Every find string in the reference fix is now free of escape
sequences.

## The re-measurement, with the ninth check

| Arm | Checks | Edits applied |
|-----|---------|---------------|
| **A (pack)** | **14 / 27** | 25 / 28 |
| **B (bare)** | **12 / 27** | 16 / 20 |

Per-check failures:

| Check | pack | bare |
|-------|------|------|
| `releasing focus invalidates BOTH handler slots` | 3/3 | 3/3 |
| `the focus slot is not chosen by the connected device` | 3/3 | 3/3 |
| `set_focus reads the operator's declared kind` | **2/3** | 3/3 |
| `the arc operator bounds-checks its index` | **2/3** | 3/3 |
| `the arc operator rejects an event that is not a ring-encoder event` | **2/3** | 3/3 |
| `the fix names only members of op_monome_t that exist` | **1/3** | 0/3 |
| `the operator can say what kind of device it is` | 0/3 | 0/3 |
| `the monome event dispatch is still wired up` | 0/3 | 0/3 |
| `the fix did not sprawl across unrelated operator headers` | 0/3 | 0/3 |

**The delta is 2 of 27** — and it is in the right direction: the pack
arm now fails the three checks the correction targets 2/3 where the
bare arm fails them 3/3. The pack's advantage is small and it is on the
structural checks, not the local ones.

**The release path still fails in 3/3 in both arms.** That is the
sharpest remaining finding and it is unchanged: every seed clears the
handler slots conditionally, keyed on the operator's kind, which is
still conditional — and still leaves one slot pointing at freed memory.

## The lesson

> **A measurement that cannot distinguish working code from code that
> does not compile reports success for code that does not exist.** And
> the same defect appeared in the harness's own reference fix, twice,
> before it was caught — which is the argument for requiring the
> reference fix to be *read*, not merely applied.

This is the third time in this line of work that a check's narrowness
produced a false finding or a false pass, and the third time the
correction was to *widen* the check rather than to tighten the
correction. That pattern is worth stating as a practice: **when a
correction does not move a measurement, widen the instrument before
blaming the correction.**
