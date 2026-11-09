# Measurement: the excerpt fix and the TAB correction

**Date:** 2026-11-08
**Model:** `qwen2.5-coder:32b` at `http://localhost:11434/api/chat`
**Task:** the S5 task — add the `MAX` operator to the BEES firmware
**Arm:** C (pack alone), seeds 42 / 7 / 101

This directory is the verification record for the two changes that closed
the last failure in the codemap grounding correction. It follows
`validation-results/aleph-s5-codemap-anchors/`, which recorded 61/63.

---

## What changed

**1. The `config.mk` excerpt showed none of the 66 `ops/` entries.**

The demo built the excerpt from the block's head (6 lines) and tail (4
lines) with the middle elided. The `ops/` group — the entire
neighbourhood the new source has to be placed in — fell inside the
elided region. **The task was not satisfiable from the given context.**

Seed 101 resolved the impossibility by anchoring on `op_linlin.c` and
`op_list4.c` — the only `op_*` names it had actually been shown, in the
`op.c` excerpt's tail. It transplanted one file's neighbours into
another file's list.

The excerpt now shows the whole `ops/` group. `op_derived.h` already
did this, which is why the include edit succeeded and the makefile edit
did not.

**2. A TAB is a character, not a description.**

With the excerpt fixed, seed 7 still failed — correctly *placed*
(anchored on `op_mem0d.c` with `insert_before`, landing between
`op_maginc.c` and `op_mem0d.c`), but written without its leading TAB.
The pack said "TAB-indented"; a TAB is invisible, so that reads as a
description of the shape rather than a character to type.

The pack now spells the entry out character by character: a TAB, then
`$(APP_DIR)`, then the path, then a space, then a backslash. Plus a
DO NOT.

## The result

| Seed | Structural checks | Edits applied | Failed |
|------|-------------------|---------------|--------|
| 42 | **21 / 21** | 7 / 7 | — |
| 7 | **21 / 21** | 8 / 8 | — |
| 101 | **21 / 21** | 8 / 8 | — |

**63 / 63** — every seed perfect, every edit applied, zero check
failures.

The progression across the three corrections:

| Stage | Score |
|-------|-------|
| before the codemap correction | 17 / 21 |
| after the codemap correction | 61 / 63 |
| after the excerpt fix | 62 / 63 |
| after the TAB correction | **63 / 63** |

## Anchor reality check

Across all three seeds, **17 anchors, zero invented** — every line the
model anchored on exists in the tree.

## Files

| File | What |
|------|------|
| `arm-C-s{42,7,101}-answer.md` | the raw model answers |
| `arm-C-s{42,7,101}-result.json` | the per-run results |
| `summary.json` | the arm C summary (three seeds) |

---

## What this measurement does and does not show

**It shows** that the two remaining failures were not pack defects: one
was a context the model could not have solved from, and the other was an
invisible character that the pack described rather than specified. Both
are closed, and the result is 63/63 on one task.

**It does not show** that the pack beats the bare model. The earlier
`aleph-s5-demo` measurement showed no significant difference between
the pack arms and the bare model against a noise floor of 6, and this
does not overturn that. What changed is what the pack arms do.

**It is n=1 task, one model, three seeds.** The failure taxonomy in
`aleph-s5-demo/failure-taxonomy.json` exists precisely because a single
task does not generalise.

**Two of the three corrections in this line of work were to the
HARNESS, not the pack.** The applier had three bugs, and the excerpt
had one. Each of them had been masquerading as a model failure. The
model output was never repaired — the harness was. The pack changes
are the two that were genuinely the pack's: the anchor lines, and the
tab character.

**Three test suites in this repo fail, and none of them is from this
work.** `scripts/test_ground_truth_harness.js` (the creative-prose
corpus), `scripts/test_pattern_safety.js` (the creative-prose pack), and
`scripts/test_rule_id_references.js` (a string literal in
`scripts/aleph-check-evaluation.js`). Every file this work touched is
under `packs/aleph-bees/`, is `scripts/aleph-s5-demo.js` or
`scripts/apply-correction.js`, or is a validation-results directory —
and none of those three suites reads any of them. The
`aleph-check-evaluation.js` literals come from Brett's own commit
`7327944` at 11:38, hours before this work began.

The pack's own self-consistency checks pass for the entries this work
touched: `check_pack_self_consistency.js` reports no affirmative hit
for any codemap rule, and the two affirmative hits it does report are in
`aleph-bees-monome-focus` and `aleph-avr32-build`, which this work did
not touch.

**The `symbol-registered` gate reports FAIL on these runs, and it is
NOT a failure of the answers.** Read what it actually says:

```
FAIL: operator symbol registration is inconsistent
  op_id_t enum has 67 members, baseline has 66
  op_registry[] has 67 entries, baseline has 66
  NUM_USER_OP_TYPES evaluates to 63, baseline has 62
```

The enum grew by one, the registry grew by one, and
`NUM_USER_OP_TYPES` grew by one. **They grew TOGETHER**, which is
exactly what the operator system requires — the registry is positional,
so the enum and the array must stay the same length.

The gate compares the patched tree against the BASELINE tree and treats
any difference as a problem. That is the right rule for a gate on a
MERGE — an operator must be registered deliberately, not drift in — but
the wrong rule for a gate on a PROPOSED CHANGE, where adding an operator
is the entire point of the task. The gate is doing its job; it is being
asked a question it was not written for.

This is worth recording because the failure is legible: "67 members,
baseline has 66" reads like a defect, and it is not one. The
structural checks — which measure the same property as a DIFFERENCE
rather than a comparison — pass on all three seeds.
