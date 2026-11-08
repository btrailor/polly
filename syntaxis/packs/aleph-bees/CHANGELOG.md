# Changelog

## v0.1.0 — 2026-08-10

Initial pattern pack. Seven entries extracted from the Aleph/BEES firmware
tree (`~/aleph`, fork `btrailor/aleph`, branch `develop`) and from the
Aleph project's own analysis documents:

- aleph-bees-codemap — where things live in the BEES tree
- aleph-bees-operator — the operator pattern and its four registration points
- aleph-bees-event-system — the event enum, the handler table, the NULL contract
- aleph-bees-monome-focus — the focus protocol and its hazards
- aleph-avr32-build — the build contract (image, platform, both toolchains)
- aleph-bfin-module — Blackfin module anatomy and the fixed-point idioms
- aleph-scene-format — the `.scn` format and the 0.7.1 → 0.8.x migration

Each DO NOT is grounded in a source in the tree or in a documented defect
(the monome focus analysis records two real latent defects: a dangling
handler pointer into freed operator memory, and an out-of-bounds write on
the arc operator's `u8 vals[4]`).

## v0.1.0 — 2026-11-08

**The pack was never installed.** The canonical copy existed and passed its
own A/B, but no skill had been folded back into the shared skills directory,
so no agent could load it. All seven entries are now installed and verified
byte-identical to the canonical pack (`fold_back.py --mode check` reports
`[same]` for all seven).

Also added the `staging/` and `review/` directories the pack layout
requires, and this changelog.

Validation: `validation.json` carries 7 graded prompts (simple / medium /
complex) and 41 checks. The A/B against `qwen2.5-coder:32b` is recorded in
`../../reports/snapshots/aleph-bees-ab-run1-complete.md`: 6 violations with
the pack against 9 bare, 6.25 against 7.63 per 100 sentences.

The corpus that calibrated S6's confidence checks is in
`../../validation-results/aleph-s5-demo/`.
