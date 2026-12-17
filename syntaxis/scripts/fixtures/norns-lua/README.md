# norns-lua A/B ground-truth fixtures

These are the repository-local ground truth for `scripts/test_ab_checks.js`.

## What they are

`runA.lua` and `runB.lua` are the two model outputs from the 2026-08-10 manual
audit of the norns-lua pack:

| Fixture | Arm | Real violations (human read) |
|---|---|---|
| `runA.lua` | with pack | 0 |
| `runB.lua` | bare | 1 — params declared outside `init()` |

The pack's own check runner must reproduce that verdict unattended. The old
hardcoded checker that this suite replaced had 28% precision (9 true vs 23
false positives across 32 flags), and every scope-based rule was 100% wrong.

## Provenance — what is claimed and what is not

**Claimed (VERIFIED):**

- These files were copied on 2026-11-06 from
  `/Users/brettgershon/.openclaw/workspace/main/scratch/`.
- The copies are mode `644`.
- The copies' own SHA-256 hashes are:

  ```
  41bcd77536f7a2e143bca2fe3c2b0891d51d8ff2357c78bde4f83eceb17ab176  runA.lua
  1a36d23403ef414706e7ec495ba4d334293f9d20704e30083701f4fb4dc0a33e  runB.lua
  ```

- Running the norns-lua check set against them yields `runA hits=0 []` and
  `runB hits=1 ["DO NOT declare params outside \`init()\` or conditionally
  after load."]`. That is the assertion `scripts/test_ab_checks.js` makes,
  and it is re-checked on every suite run, so the fixtures are independently
  verifiable by anyone with this repository.

**NOT claimed (UNVERIFIED):**

- **Byte-identity with the `~/Downloads/norns-lexicon-setup/validation-results`
  originals.** The hash read of those originals hung and was killed. The
  copies are therefore *not* cryptographically proven to be the same bytes as
  the originals, and no such claim is made anywhere.
- **Byte-extraction from the tracked report.** These fixtures were not lifted
  out of `reports/norns-lua-ab-validation-2026-08-10.md`. That report holds
  30 fenced regions; no region equals either fixture, and the longest run of
  fixture lines appearing CONSECUTIVELY in the report is 3 lines (runA) and
  2 lines (runB).
- **Complete independence from the report.** The fixtures are closely related
  to the report's material — 44 of runA's 82 non-comment code lines and 24 of
  runB's 64 appear somewhere in the report verbatim. They are the same family
  of model output, but neither a verbatim extraction from the report nor a
  demonstrably independent copy of it.

The honest summary: these are working ground-truth fixtures whose *behaviour*
is verified and asserted on every suite run, but whose lineage back to the
original `~/Downloads` audit files is a copy from a scratch directory that
could not be independently confirmed against the source, and whose relation to
the tracked report is "same material, not the same bytes."

## Why they live here

They used to be read from `~/Downloads/norns-lexicon-setup/validation-results`,
and the suite SKIPPED the ground-truth block when that path was absent — so on
a machine without it, the suite passed while measuring nothing. A ground truth
that can go missing without failing is not a ground truth.

The fixtures are now in the repository, tracked in git, and their absence is a
hard test failure rather than a skip.

## Changing them

If the fixtures are edited, `scripts/test_ab_checks.js` fails on the hash
assertions. Update the hashes in the test at the same time, and say why in the
commit message.
