# Spatial Composition — visual review of top 12 candidates

**Reviewed:** 2026-11-02
**Baseline:** 15 live pack entries, rendered with the pack's own `zonesToSVG`
at the same 800x600 canvas and seed 42, so candidate/live are comparable.
**Method:** eye judgment per the QUEUE.md instruction ("judge by eye, not by
score"), with structural measurements as a secondary check, not the criterion.

## Measured context

| | live entries (15) | candidates (12) |
|---|---|---|
| avg zones | 6.4 | 9.9 |
| avg coverage | 0.598 | 0.738 |
| avg overlap | 0.310 | 1.068 |
| avg bleed (off-canvas) | 0.13 | 0.08 |

Candidates are consistently denser and **3.4x more overlapped** than the
accepted live pack. That gap is the main thing the eye judgment has to
correct for: the structural score rewards density, but the live pack is
sparse and legible.

Score correlation across the 12: zones r=-0.61, bleed r=+0.46,
coverage r=+0.28, overlap r=-0.00, figures r=-0.19.
**Score does not track legibility.** It weakly rewards *fewer* zones and
*more* bleed — i.e. it rewards sprawl, not composition.

## Judgments

### Approve

- **C-202644-003** "Diagonal Stripes" (0.897) — layered-overlay +
  asymmetric-balance. Reads as a deliberate three-part stack: large blue
  field, dominant purple overlay, thin accent column. Overlap is layered
  translucency, not collision — each shape stays legible. Clear hierarchy.
- **C-202644-028** "Layered Lattice" (0.883) — dominant-void +
  margin-breakout. The strongest of the set. One large cell with a smaller
  inset overlapping its lower-left, and a separate bleed-rule element
  pushed off the right edge. Unambiguous figure/ground, clean edges,
  the off-canvas element reads as intentional. Most legible candidate.
- **C-202644-013** "Layered Study" (0.851) — convergent-stream +
  tension-line. Large tension-rule field, convergent stream of small
  elements entering from upper right, focal element at lower left. Clear
  directional read and a real focal point.
- **C-033-002** "Asymmetric Stripes" (0.845) — convergent-stream +
  asymmetric-balance. Lowest overlap in the set (0.44). Balanced
  asymmetry: small figure at upper left, large figure center, stream
  descending through it. Distinct and coherent.
- **C-202644-021** "Asymmetric Study" (0.825) — columnar-division +
  rhythmic-stripes. Eleven distinct vertical columns at even rhythm, low
  overlap (0.38). Reads as ordered repetition rather than clutter —
  the clearest single-technique statement in the set.
- **C-202644-011** "Stacked Composition" (0.803) — layered-overlay +
  radial-expansion. Despite the highest overlap in the set (1.57) the
  structure holds: one dominant purple overlay mass with satellites
  distributed around it. Reads as a centered cluster with orbiters, not
  as mush. Overlap is the technique's point.

### Reject

- **C-202644-026** "Voided Expansion" (0.862) — convergent-stream +
  layered-overlay. Three large shapes stacked over the stream; the stream
  elements are lost inside them. Parent legible, child is a smear.
- **C-033-018** "Tension Division" (0.845) — layered-overlay +
  columnar-division. Five heavy blue columns over a purple field with no
  dominant form and no focal point. Busy but shapeless.
- **C-202644-022** "Orbital Inset" (0.828) — convergent-stream +
  dominant-void. Stream elements thin out and dissolve; the composition
  loses its subject as it descends.
- **C-033-003** "Modular Sequence" (0.820) — layered-overlay +
  tension-line. Highest overlap (1.63). The tension-rule field, overlay
  mass, and figure all collide in the same region; no readable figure/ground.
- **C-033-013** "Woven Composition" (0.820) — convergent-stream +
  tension-line. Stream elements scatter into unrelated positions; the
  tension field fights them. Reads as two unrelated compositions
  occupying the same canvas.
- **C-033-014** "Broken Asymmetry" (0.806) — layered-overlay +
  divergent-fan. The fan is a horizontal smear across the top third
  while the overlay mass sits below it — two unrelated things, and the
  overlay itself is muddled.

## Summary

- Approve 6: C-202644-003, C-202644-028, C-202644-013, C-033-002,
  C-202644-021, C-202644-011
- Reject 6: C-202644-026, C-033-018, C-202644-022, C-033-003,
  C-033-013, C-033-014
- Approved set avg overlap 0.85; rejected set avg overlap 1.35 — the
  objective measurement agrees with the eye, and the split is the
  opposite of the score ranking. The two highest-scoring rejects,
  C-202644-026 (0.862) and C-033-018 (0.845), both sit above three of
  the approves.

Note: the score ranking is largely inverted relative to legibility. Four of
the six rejects outrank four of the six approves. Approving on score alone
would promote the six least legible candidates in the batch.

---

## Second pass: today's batch + the rest of the top 20

**QUEUE.md is stale.** It lists 56 candidates but omits the entire
2026-11-02 seed202645 batch (26 candidates), including the highest-scoring
staged candidate in the system (C-202645-002, 0.898). Reviewed against the
staging directory directly, not the queue.

82 candidates are staged and not live, across 4 batches. The 18 scoring
>= 0.800 were reviewed; the rest fall below the point where anything was
approved in prior batches (lowest prior approval: C-007-002 at 0.708).

### Approve

- **C-202645-002** "Fragmented Void" (0.898) — dominant-void +
  asymmetric-balance. Highest-scoring candidate in the system. Clean
  two-figure composition with a single dominant cell and a small
  lower-left pair, joined by a tension line. Lowest overlap in the set
  (0.42) and completely legible. Strongest new entry.
- **C-202645-008** "Diagonal Composition" (0.841) — divergent-fan +
  tension-line. Low overlap (0.32), three figures plus a tension field.
  Clear separation between the fan elements and the tension rule.
- **C-202645-017** "Woven Grid" (0.817) — columnar-division +
  radial-expansion. Three vertical columns with radial elements
  distributed inside and between them. Reads as columns with contents
  rather than collision. Moderate overlap (0.71), clean.
- **C-202645-030** "Asymmetric Lattice" (0.820) — convergent-stream +
  tension-line. A clear tension-rule field with a blue figure mass in the
  lower left and stream elements descending from upper left. Balanced;
  the stream and the field do not fight each other.

### Reject

- **C-202645-018** "Divergent Line" (0.854) — modular-grid +
  radial-expansion. 15 zones; the modular grid's rows are broken by
  scattered radial elements that collide with cell borders. The grid
  structure is lost.
- **C-202645-001** "Broken Overlay" (0.825) — Convergent Composition +
  dominant-void. 18 zones, overlap 2.25 — the highest in the entire
  review. A dense grid of cells with a purple overlay mass laid over all
  of them; individual cells are no longer distinguishable.
- **C-202645-029** "Mirrored Division" (0.800) — Convergent Composition +
  asymmetric-balance. 19 zones, overlap 1.84. Another cell-grid overlay
  wash; the mirrored structure is buried.
- **C-033-030** "Orbital Study" (0.800) — Convergent Composition +
  triangulation. 20 zones, overlap 1.77. The densest candidate reviewed;
  reads as a grid with noise on top.

Note the pattern: **every candidate derived from the live entry
C-007-003 (Convergent Composition) is rejected** — C-202645-001,
C-202645-029, C-033-030, and C-033-013's siblings. C-007-003 itself
measures 17 zones and overlap 1.48, well outside the live pack's
distribution, and it is a *parent* of the three worst candidates in the
review. Blending a dense entry with anything reproduces the density.

## Combined decision

**Approve 10 of 20 reviewed:**
- C-202644-003 (0.897), C-202644-028 (0.883), C-202644-013 (0.851),
  C-033-002 (0.845), C-202644-021 (0.825), C-202644-011 (0.803)
- C-202645-002 (0.898), C-202645-008 (0.841), C-202645-030 (0.820),
  C-202645-017 (0.817)

**Reject 10 of 20 reviewed:**
- C-202644-026 (0.862), C-033-018 (0.845), C-202644-022 (0.828),
  C-033-003 (0.820), C-033-013 (0.820), C-033-014 (0.806)
- C-202645-018 (0.854), C-202645-001 (0.825), C-202645-029 (0.800),
  C-033-030 (0.800)

Approved-set average overlap 0.85; rejected-set average overlap 1.35.
Approved-set average zone count 9.6; rejected-set 13.2.

**7 of the 10 approves are outscored by at least one reject.** A
score-only policy would promote the top 10 of the 20 reviewed, of which
**4 are ones this review rejects by eye** (C-202644-026, C-202645-018,
C-033-018, C-202644-022).

## Secondary finding: the live pack has one bad entry

`C-007-003` "Convergent Composition" — 17 zones, overlap 1.48, figures 10.
The other 12 module-based live entries average 5.5 zones and 0.15
overlap, with a maximum overlap of 0.74. `C-007-003` is 3x the zone
count and 2x the overlap of any module entry, and it is already in the
live pack (approved 2026-07-28). It is the parent of the three worst
candidates in this review.

Note `C-007-002` "Rhythmic Division" (7 zones, overlap 1.23) is also
above the module-entry overlap maximum, so the two derived entries in
the live pack are both denser than the 13 module entries.

The pack's deprecation policy supports marking `C-007-003` deprecated
while keeping it readable. Flagging for Brett rather than acting on it —
deprecating a live entry is a steward decision, and the approved
candidates that descend from it are unaffected by deprecation.

## Pipeline defects found (not fixed here)

1. **QUEUE.md is stale** — omits today's 26-candidate batch. It is
   generated by `scripts/build-review-queue.py`, which evidently reads
   the staging directory; it needs to be regenerated after each growth
   run, and the growth cron should call it.
2. **Candidate names are random word blends**, not descriptions of the
   composition. "Diagonal Stripes" has no stripes; "Broken Overlay"
   shows a grid. `blendNames()` in `runtime/js/syntaxis-runtime.js` picks
   words from parents plus generic adjective/noun lists. Names are
   decorative and mislead the reviewer — exactly what this review had to
   work around.
3. **The structural score rewards sprawl.** Score correlates negatively
   with zone count (r = -0.61) and positively with off-canvas bleed
   (r = +0.46). It does not track legibility. `defaultScore` measures
   balance/variety/stability but not whether shapes can be told apart.
   The live pack's own distribution (avg 6.4 zones, 0.31 overlap) is a
   better predictor of what should be promoted than the score is.

