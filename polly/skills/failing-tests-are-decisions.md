# Failing Tests Are Undecided Decisions

When tests fail because behavior drifted rather than broke, the failure is a decision nobody made: which side is authoritative? Leaving it red normalizes red, and then real regressions hide in the noise.

## Rules

1. On any red test, classify first: (a) code is wrong — fix code; (b) test encodes an old decision the code has deliberately moved past — change the test and record the new decision in `.context/MEMORY.md`; (c) nobody decided — that is a decision for Brett, write it up as a question with both sides.
2. Never ship on top of known-red tests without recording, in STATE.md, which failures are accepted drift and why. An unlabeled red suite is indistinguishable from a broken one.
3. Do not "fix" a drift-failure by weakening the assertion to pass both behaviors. That deletes the decision instead of making it.
4. Security-adjacent drift is always category (c). Whether `exec` is exposed to local models is a trust-boundary question, not a test hygiene question — it changes what a lower-capability model can do on the machine.
5. When you make the call, update both artifacts in one commit: the code-or-test change and the MEMORY.md decision line. Split commits get half-applied.

## Worked example

`projects/polly-router/.context/STATE.md` (2026-07-05): "Tests: 62 pass, 6 fail (all in `contractTranslation.test.ts` and `router-honesty.test.ts` around whether `exec` is stripped from local surface; expected behavior drift vs. test assertions)." This is the pattern exactly: the router's contract-translation layer gives local models a reduced tool surface; the tests assert `exec` is stripped; the code now retains it. Six red tests have sat for weeks because the underlying question — do local models get shell execution? — was never decided. Current priority #1 in that STATE file is the decision itself: "decide whether `exec` belongs in local surface and update code or tests." Note it is listed as a decision, not a bugfix. Follow that form.
