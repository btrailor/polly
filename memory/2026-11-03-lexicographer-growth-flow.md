# 2026-11-03 — The lexicographer-growth flow: the Lexicographer runs on Syntaxis

Brett: *"I want whatever is going to be optimal. Sounds like flow as cron itself."*

## What shipped

**`lexicographer-growth` flow — live, promoted, hash-bound, and the weekly cron
now calls IT.**

```
1 inventory              script   record the before-picture
2 stage_candidates       script   deterministic mutation + staging
3 render_gallery         script   render candidates and parents
4 build_queue            script   rebuild the consolidated queue
5 summarise_candidates   script   reduce to model-facing facts
6 review_note            infer    tier:light -> the human-facing summary
```

**5 script + 1 infer. One model call per run, on a local model (qwen2.5:7b).**

The cron script (`~/.openclaw/workspace/scripts/crons/repertoire-growth.sh`) is
now only a trigger — it calls `flow_runner.py --flow .../live/lexicographer-growth.flow.json`.

## The human gate is NOT weakened

Verified all three cases:
- the approved live spec runs
- an **edited** live spec is refused — `FLOW_APPROVAL_STALE`, exit 3
- a **staging** spec is refused — `FLOW_NOT_PROMOTED`, exit 3

The gate moved from "the cron script is trusted" to "the flow spec is signed
off." `promote-flow.js` prints every shell command and the one model call at
sign-off time, so what will execute is auditable before it runs.

## Running it for real exposed THREE silent bugs in the shared runner

These affected **every flow in the system**, not just the new one. None raised
an error — each quietly degraded what the model was shown.

1. **`emits` published an EMPTY artifact.** The collection code read
   `outcome.get("value", "")` — the *artifact key* — instead of the *field
   name* the step declared. Every flow in the repo uses `{"value": "stdout"}`,
   so **every infer step had been running blind to the script output it was
   supposed to summarise.** The infer steps still ran (the epitome carries
   deltas and gate results) but were missing their actual input.

2. **The epitome character cap was never enforced.** The trimmer only popped
   `deltas`, which is usually EMPTY, while the real bulk — the artifacts blob —
   was never touched. And the artifacts were stored TWICE (under
   `symbols.artifacts` and at top level), so the cap was exceeded ~2x before
   any trimming happened.

3. **A malformed model response CRASHED the flow instead of degrading.**
   `parse_model_json` let a bare `JSONDecodeError` escape; the caller's
   `except FlowError` missed it, so `on_fail: fallback` never applied. A 7B
   emitting bad JSON took the whole pipeline down.

Plus a prompt fix: the runner said `Return JSON with keys: summary,
worthWatching, firstToLook` — naming keys but not **shapes**. The 7B guessed
`worthWatching` was an array of objects, ran past its token ceiling mid-object,
and produced malformed JSON. The prompt now says `worthWatching (array)` with a
length bound. Measured over 8 runs each: **old 7/8 valid, new 8/8 valid and
8/8 correctly shaped.**

## Verification

- Full suite green: **8 python suites + 4 js suites**
- New tests: `conductor/test_flow_epitome.py` (14 checks),
  `conductor/test_flow_fallback.py` (11 checks)
- Live run: 6/6 steps PASS, 1 model call, model received real candidate data
  and correctly named candidates from it

Commits: `2c5f46f` (flow + scripts), `2fa530b` (emits + epitome),
`91b3ee8` (parse + prompt), `c04317a` (cron), plus state/report commits.

## The lesson

**A framework that has never been run end to end has bugs you cannot find by
reading it.** The flow was promoted and looked correct. Actually running it
against a local model surfaced four defects in the shared runner — three of
which had been silently degrading every other flow in the system since the
framework was built. The fix that mattered most (`emits`) was one line.

<!-- project: path:/Users/brettgershon/.openclaw/workspace/main -->
