# Finding: 11% of every edit had an ambiguous anchor, and the applier guessed

**Found:** 2026-11-10, while investigating whether the F1 task's headline
finding — "the release path fails 3/3 in both arms" — was a model failure
or a harness failure.

**Answer: partly harness.** The models wrote the correct fix more often
than the score showed, because the applier put their edits in the wrong
place.

---

## The mechanism

The edit format asks the model to name the line its edit is positioned
against. The applier resolved that anchor with `findAnchorLine`, which
takes the **first** line that matches.

**An anchor that matches four lines is not an anchor.** It is a location
the model did not specify, and taking the first match is a guess.

Measured across every answer in every corpus — the S5 corpora and the F1
corpus, 129 edits:

> **14 of 129 edits (11%) had an anchor that matched more than one line.**

## What it cost

The clearest instance is **A-42 on the F1 task**, and it is the seed that
carried the headline finding.

The model wrote a **correct** fix — clear both handler slots,
unconditionally:

```c
// clear both handlers to prevent stale references
monome_grid_key_handler = (monome_handler_t)&dummyHandler;
monome_ring_enc_handler = (monome_handler_t)&dummyHandler;
```

Its anchor was `} else {`, which appears **four times** in
`net_monome_set_focus()`. The applier took the first — which is in the
**install** branch — so the fix landed in the wrong place, the release
path was never fixed, and the model was scored for a defect **the applier
introduced**.

With the resolver in place, A-42's release check **passes**. The score
for that seed went from 4/9 to 5/9.

## The fix

`resolveAmbiguousAnchor()` scores each candidate line by how much of the
**edit's own content** appears near it, and takes the best:

```c
// an edit that says `dummyHandler` belongs beside the other
// `dummyHandler` lines
const tokens = (code || '').split(/\W+/).filter(w => w.length >= 4);
```

This is the same principle the generic-anchor path already used —
**resolve by the code, not by position** — applied to a case the
original code did not consider.

The ambiguity is also **recorded** per edit (`anchorMatches`,
`ambiguousAnchor`), so a measurement can tell "the model put the fix in
the wrong place" from "the model specified the fix ambiguously". Those
are different failures and they teach different things.

## The measurements, before and after

| | before | after |
|---|---|---|
| F1, arm A (pack) | 14 / 27 | **15 / 27** |
| F1, arm B (bare) | 12 / 27 | 12 / 27 |
| S5, arm C (the 63/63 record) | 21 / 21 | **21 / 21** |

**No regression on S5** — the resolver does not move the 63/63 record,
which is the important negative result. The S5 corpus had 2 ambiguous
anchors of 25; both now resolve to the same place they did before, or to
a better one, and the score is unchanged.

## And the release finding, restated

**The release path still fails in 5 of 6 seeds.** That much is real — the
resolver does not change it. But the *reason* is now clearer:

| Seed | Release check | What it did |
|------|--------------|------------|
| A-42 | **PASS** | cleared both handlers, unconditionally — the correct fix |
| A-7, A-101, B-42, B-7, B-101 | FAIL | cleared the slots **conditionally**, keyed on the operator's kind |

A conditional release is still conditional: it clears one slot per path,
and the other still points at freed memory. **There is no operator to ask
on the way out — the operator is the thing being freed.**

So the correction's next revision needs to say that the release is
**unconditional**, not merely "keyed on the operator's kind".

## Two more harness gaps found alongside

**1. The re-apply mode never persisted its results.** `reapply()` pushed
each run into the results array and wrote the summary, but never wrote
the per-run `*-result.json` files. So the files left in the output
directory were the **previous generation run's** — and anything that read
them got a stale number that looked fresh. It now writes them, and the
console and the files agree.

**2. The F1 harness's `runGates` ran the wrong gates.** It ran
`symbol-registered` — which compares the patched tree against the
**baseline** and reports any difference as a failure. Adding an operator
*is* a difference, so that gate can never pass on a correct answer to
this task. It is the right gate for a merge and the wrong gate for a
proposed change. The F1 task's gates should be the compile and event
contract gates; `symbol-registered` belongs to the operator task.

## The lesson

> **A measurement that silently resolves ambiguity reports the
> instrument's guess as the subject's failure.** 11% of edits had an
> ambiguous anchor, and every one of them was resolved by taking the
> first match — with no record that a guess had been made.

The generalisation is the same one that keeps recurring in this work:
**a harness defect presents as a model defect, and the model defect is
what gets "fixed"** — by making the pack bigger, teaching the model to
avoid a shape the harness was misreading.

## Provenance

| | |
|---|---|
| Trigger | asking whether "the release path fails 3/3" was a model failure |
| Measured | 14 of 129 edits across the S5 and F1 corpora have an ambiguous anchor |
| Fix | `resolveAmbiguousAnchor()` in `scripts/aleph-s5-demo.js` — resolve by the edit's own content |
| Also | the re-apply now persists per-run results; the F1 harness's gate list is wrong for this task |
| After | F1 arm A 14/27 → 15/27; S5 arm C unchanged at 21/21 |
