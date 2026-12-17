# Why the confidence score is saturated — measured 2026-12-17

The router computes a confidence score per response. It is never
persisted to the metrics log, and where it does appear it saturates:
median 1.00, 92% "high". Two separate causes, both measured.

## Cause 1 — a tool call is scored as a PERFECT response

`confidenceScorer.ts` `extractAssistantContent()` reads only
`message.content` (and `message.reasoning_content`). It never looks at
`message.tool_calls`.

When there is no prose content, `scoreResponse()` returns:

    score: 1.0, tier: 'high', checks: [{name:'no-content', passed:true, weight:0}]

So a response that is a **successful tool call** and a response that is
**completely empty** produce the SAME score: 1.0, high, "no-content:
true".

Proven against the compiled scorer:

    tool call only     score=1  tier=high  checks=no-content:true
    tool call + prose  score=0.57 tier=medium (10 checks)
    prose only         score=0.57 tier=medium (10 checks)
    empty              score=1  tier=high  checks=no-content:true

## Cause 2 — `no-content` is the common case, not the exception

Measured over 1,395 confidence-score events in polly-router.log:

    no-content responses: 1049 of 1395 (75%)
    actually scored:       346 of 1395 (25%)

Every one of the 1,049 no-content events scored exactly 1.0.

By provider:

    no-content            actually scored
    580  qwen3-coder:30b       243  qwen3-coder:30b
    466  muse-glimmer-30b        89  muse-glimmer-30b
      3  qwen3.6-colibri         8  qwen3.6-colibri
                                 6  qwen3:8b-ctx40k

muse-glimmer-30b returns no-content 84% of the time. That is the
provider serving 68% of all traffic.

## What this means for the training-data loops

The score cannot currently distinguish:

  - a correct tool call          (score 1.0, "high")
  - an empty response            (score 1.0, "high")
  - a REFUSED tool call          (score 1.0, "high")

The third case is the muse-glimmer `apply_patch` refusal measured
separately: the model declines the tool, returns no content, and the
router records a successful response with a perfect quality score.

That is why `local_first_success_rate` reads 98.5%: it is an HTTP-200
rate. A model that declines to do the work looks identical to one that
does it perfectly.

## The fix (scorer, not telemetry)

`extractAssistantContent` must consider `tool_calls`. A response whose
content is empty but which carries tool calls is NOT no-content. It
should be scored on the tool call itself — valid name, valid JSON
arguments, required parameters populated — which is exactly the
measurement already built in
`scripts/measure-nas-tool-fidelity.py`.

A separate check should distinguish "declined the tool" (tool
available in the schema, no call emitted) from "answered in prose".

## Telemetry sidecar (separate, also needed)

Even with the scorer fixed, the score must be PERSISTED. Today
`grep -c confidence workspace/system/polly-metrics.jsonl` is 0: the
score exists only in the router log, which rotates. The sidecar fuses:

  polly-router.log   -> confidence score, per-check results, provider,
                        complexity, vault signal, pack/skill injected,
                        conductor match, latency
  polly-metrics.jsonl -> outcome, tokens, cost

Join key: `confidence-score` and `complete` share an identical
millisecond timestamp. Measured: 1,224 of 2,061 distinct timestamps
carry both.
