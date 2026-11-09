# Measurement: the F1 task — the monome focus-release defect

**Date:** 2026-11-09
**Model:** `qwen2.5-coder:32b` at `http://localhost:11434/api/chat`
**Task:** F1 from `ROADMAP-2026.md` §3.4 — the monome focus-release defect
**Arms:** A (pack) and B (bare), seeds 42 / 7 / 101

This is the **second task** in the Aleph lexicon line, after the S5 task
(add a BEES operator). One task with three seeds is a measurement, not a
pack — and the S5 task scored 63/63, so the pack had only ever been
tested on one part of the codebase.

---

## The result

| Arm | Structural checks | Edits applied |
|-----|-------------------|---------------|
| **A (pack)** | **14 / 27** | 25 / 28 |
| **B (bare)** | **12 / 27** | 16 / 20 |

**Delta: 2 of 27.** And it is concentrated in exactly the checks the
correction targets:

| Check | pack fails | bare fails |
|-------|-----------|-----------|
| `releasing focus invalidates BOTH handler slots` | 3/3 | 3/3 |
| `the focus slot is not chosen by the connected device` | 3/3 | 3/3 |
| `set_focus reads the operator's declared kind` | **2/3** | 3/3 |
| `the arc operator bounds-checks its index` | **2/3** | 3/3 |
| `the arc operator rejects an event that is not a ring-encoder event` | **2/3** | 3/3 |
| `the fix names only members of op_monome_t that exist` | **1/3** | 0/3 |
| `the operator can say what kind of device it is` | 0/3 | 0/3 |
| `the monome event dispatch is still wired up` | 0/3 | 0/3 |
| `the fix did not sprawl across unrelated operator headers` | 0/3 | 0/3 |

**The ninth check is the one that matters most, and it is a gap in the
HARNESS, not in the pack.** `the fix names only members of op_monome_t
that exist` fails for one pack seed — because that answer wrote
`op_monome->super.flags`, and `op_monome_t` has no `super` member.
**That code does not compile**, and every other check is a TEXT check,
so it was passing. See the "no compile gate" section below.

**Both arms fail the release path in 3/3.** That is the sharpest thing
the task has taught: every seed attempted the release and every seed
cleared the slots *conditionally*, keyed on the operator's kind — which
is still conditional, and still leaves one slot pointing at freed
memory. There is no operator to ask on the way out; the operator is the
thing being freed.

## The harness had NO compile gate, and that was a real gap

**The seed-101 answer wrote `op_monome->super.flags` — and
`op_monome_t` has no `super` member.** It does not compile. It scored
4/8 anyway, because every check here is a TEXT check: the check saw
`eOpFlagMonomeGrid` and passed it.

Neither harness compiles the model's output. The `c-compile` gate exists
in the conductor domain, but it is wired to the `build_bees` action and
needs the Docker toolchain. The harnesses run `symbol-registered` and
`event-contract` — neither is a compiler. **So a fix that cannot be
built scored 4/8**, which is the worst class of measurement defect: it
reports success for code that does not exist.

The ninth check closes the *specific* class of error that bit us — it
parses `op_monome_t`'s members and rejects any `op_monome->X` that is
not one of them. **It is not a substitute for a compile gate, and the
honest statement is that the F1 task is not compile-verified.**

---

## The measurement, in order

The task went through several corrections to its own *instrument* before
the number above meant anything.

| Stage | arm A | arm B | what changed |
|-------|-------|-------|--------------|
| first run | 8/21 | 6/21 | the task as built |
| after the pack correction | 8/21 | — | the correction did **not** move it |
| after the check fix | 12/24 | 9/24 | the check was narrow, not the correction |
| after the member-existence check | **14/27** | **12/27** | the harness had no compile gate |

**The middle row is the important one.** A correction that does not move
a score is normally taken as evidence the correction was wrong. Here the
correction was right and **the check was wrong**: it required a
device-kind *field* in `op_monome_t`, when the codebase already has the
mechanism — `eOpFlagMonomeGrid` / `eOpFlagMonomeRing` in
`apps/bees/src/op.h`, set by every monome operator. The model found the
flag and used it; the check rejected it for being in the wrong place,
and reported "the model did not record the operator's device kind",
which was false.

The lesson is recorded in
`packs/aleph-bees/FINDING-an-idea-did-not-move-the-score.md`:

> **A check that encodes ONE representation of a principle rejects the
> other valid representations, and reports "the model did not understand"
> when the truth is "the model chose a different encoding."**

The cheap way to catch that: write the reference fix in the *other*
representation and see whether the checks accept it. The first version
of the reference fix added a field to `op_monome_t`; the codebase's own
convention is a flag. Both are legitimate. Only one was accepted.

---

## The harness, validated in both directions

`scripts/test_aleph_f1_checks.js` — **41 checks, all pass**:

- the pristine tree must **FAIL** the defect checks (it scores 4/9)
- a hand-written correct fix must **PASS** all of them (it scores 9/9)
- the excerpts must be **sufficient** to diagnose the defect
- every excerpt annotation must be **marked** as not being in the file

Getting there took five measurement bugs, each of which made the checks
wrong in a way that looked fine — including a brace matcher that counted
braces inside comments, and a check that asked "does it *mention* both
handlers" when the pristine tree mentions both in mutually exclusive
branches.

**The model output was never repaired.** The applier is the harness; if
an edit does not apply, that is a finding about the model. 25 of 28
pack-arm edits applied.

---

## What this measurement does and does not show

**It shows** that the pack helps on this task, by 3 of 24, concentrated
in the three checks the correction targets. One seed (A-101) found the
codebase's existing flag mechanism and keyed the install on the
operator's declared kind — the correct fix.

**It does not show** that the pack solves the task. Both arms fail the
release path in every seed, and the release path is the harder half.

**It is n=3 per arm, one task, one model.** A 3-point delta on 24 checks
across three seeds is a *signal*, not a result. The S5 measurement taught
the same lesson from the other side: a 3-point difference is what noise
looks like.

**The pack's existing monome-focus DO NOTs are violated by nothing.**
Not one of the six answers violates any of them. The models obeyed the
pack and still failed, because every rule in the pack is about a
*symptom or a convention* and this defect is about *where a piece of
information lives*.

---

## The findings

| File | What |
|------|------|
| `packs/aleph-bees/FINDING-monome-focus-defect-is-two-defects.md` | the defect is two defects, and the out-of-bounds write is reachable **today** — the roadmap's account needs correcting |
| `packs/aleph-bees/FINDING-the-bare-model-guards-the-symptom.md` | the bare model guards the symptom at runtime instead of fixing the cause |
| `packs/aleph-bees/FINDING-the-three-failing-checks-are-one-idea.md` | the three failing checks are one idea, and the pack had no rule of the form "this information belongs to the object, not to the system" |
| `packs/aleph-bees/FINDING-an-idea-did-not-move-the-score.md` | the correction did not move the score, and the reason was the instrument, not the correction — plus the addendum on the missing compile gate |

---

## Files

| File | What |
|------|------|
| `arm-A-s{42,7,101}-answer.md` | the pack arm's raw answers |
| `arm-A-s{42,7,101}-result.json` | the pack arm's per-run results |
| `arm-B-s{42,7,101}-answer.md` | the bare arm's raw answers |
| `arm-B-s{42,7,101}-result.json` | the bare arm's per-run results |
| `summary.json` | both arms' summaries |
