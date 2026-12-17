# muse-glimmer-30b: every answer is a truncated reasoning trace

**Date:** 2026-12-17
**Status:** Root cause confirmed. Not fixed — the fix is a model/runtime change, not a scorer change.
**Measured on:** `llamacpp/muse-glimmer-30b` at `http://127.0.0.1:4211` (llama.cpp), serving 68% of router decisions.

## The finding

The router's confidence scorer reported muse-glimmer-30b as `no-content` 84% of the
time, always at a perfect 1.0/high. That looked like a scorer defect, and part of it
was: `extractAssistantContent()` reads only `message.content`, so a response made of
tool calls was indistinguishable from an empty one.

But the scorer was not the whole story. With the scorer fixed, muse-glimmer scores
**0.36 / low / escalate=true** — and an A/B against the pre-fix scorer proves that
score is *pre-existing behavior*, not a regression introduced by the fix.

## What muse-glimmer actually does

Direct call to the llama.cpp endpoint, `max_tokens: 200`:

```
finish_reason:     length
content:           ""            <-- empty
reasoning_content: 1,077 chars   <-- all the budget went here
```

The response body:

> Explain in 2 sentences what a knowledge graph is.
>
> Explain in 2 sentences what a knowledge graph is.
>
> We need 2 sentences. Probably concise. Should be 2 sentences exactly. Ensure
> punctuation. Let's produce two sentences.
>
> Knowledge graph is a structured representation of entities and their
> relationships... Could be: A knowledge graph is a network of interconnected
> entities, concepts, and facts represented as nodes and edges. It organizes
> information to enable machines to understand relationships and infer new
> insights beyond simple keyword matching.
>
> That's two sentences. Ensure it's 2 sentences. Count: Sentence1: "A knowledge
> graph is a network of interconnected entities, concepts, and fact

**The model writes its own answer, then burns the rest of its token budget
verifying that answer against the instruction, and gets cut off before it can emit
the final message.** `content` stays empty; `reasoning_content` holds the whole
trace.

`finish_reason: length` is the tell. It is present on every failing response.

## Why the score is 0.36

`extractAssistantContent()` has a pre-existing rule (added 2026-10-29): when `content`
is empty but `reasoning_content` is not, return the reasoning so the prose checks can
judge it. That rule is doing its job correctly here:

```
prose-substantive   FAILED  59 words but no conclusion (reasoning trace, not an answer)
prose-not-truncated FAILED  answer appears truncated mid-reasoning (no conclusion reached)
```

Two checks fail, weights 0.30 + 0.15. The remaining eight checks pass. Score 0.36,
tier low, `shouldEscalate: true`.

**This is the scorer telling the truth.** A truncated trace that never produced an
answer should not be trusted, and should escalate. Before the fix the router could not
express that, because a response with no prose *always* scored 1.0.

## Evidence that this is not a scorer regression

Both scorer versions built from git and run against the same captured body:

| Response body | Pre-fix (`d07e090`) | Post-fix (`c3f8bcd`) | Changed? |
|---|---|---|---|
| REAL muse (reasoning only, `finish=length`) | 0.36 low, escalate | 0.36 low, escalate | no |
| tool call, good args | 1.00 high, `no-content` | 1.00 high, `tool-name-present`/`tool-args-json`/`tool-args-populated` | checks only |
| truly empty | 1.00 high, `no-content` | 1.00 high, `no-content` | no |
| good prose | 0.57 medium | 0.57 medium | no |

The muse score is identical before and after. The fix changes only *which check
names* accompany an already-correct score, and only for tool calls.

## What the historical data shows

From the decision log, 601 pre-fix muse rows:

```
tiers:        high 579 | medium 17 | low 5
no_content:   497 of 601 (83%)
```

The 497 `no-content` rows are the truncated traces whose `reasoning_content` was
**empty as well** — a stricter failure than the ones reproduced above (where reasoning
was present and correctly got flagged). The 104 rows that went through the prose path
scored normally, and the 5 `low` rows are truncated traces detected by the pre-existing
rule.

So muse-glimmer was producing three distinct outcomes, all collapsed into one
"perfect 1.0" bucket by the old scorer:

1. **Truncated trace, reasoning present** — now correctly 0.36/low/escalate.
2. **Truncated trace, no reasoning at all** — now correctly 1.0 but flagged
   `no-content`, which the decision-log sidecar records as quality **UNKNOWN**
   rather than as a pass.
3. **A genuine short prose answer** — 0.57/medium, unchanged.

## Why it matters

muse-glimmer serves **68% of all routing decisions** and `supportsToolUse: false`,
so the router already excludes it from agentic requests. But it carries general
prose traffic, and on that traffic it has been returning empty answers at a high
success rate for as long as the logs go back.

The router's own escalation machinery now *sees* the problem. The question is
whether the chain has another provider to escalate to for those requests.

## Open items (not actions taken)

- **Why does muse-glimmer not terminate?** It is a reasoning model running under
  llama.cpp. The likely cause is a reasoning-token budget that is not being bounded
  against `max_tokens`, so the model keeps "thinking" until the hard ceiling. The
  llama.cpp server parameters (`--reasoning-budget`, or equivalent) were not
  inspected as part of this work.
- **Does the chain escalate away from muse on a 0.36?** Not verified. The local
  buffered path (`server.ts`, ~line 660) sets `escalateToNext` from
  `signal.shouldEscalate`; whether a real request escalates rather than returning
  the truncated answer was not traced end-to-end.
- **`supportsToolUse: false` is honored** for agentic requests via
  `router.ts` (`agenticToolUse && !adapter.supportsToolUse()`). Confirmed by code
  read, not by measurement.

## Reproduction

```bash
curl -s -m 60 -X POST http://127.0.0.1:4211/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"muse-glimmer-30b",
       "messages":[{"role":"user","content":"Explain in 2 sentences what a knowledge graph is."}],
       "max_tokens":200}'
```

Look for `finish_reason: "length"`, empty `content`, and non-empty `reasoning_content`.
