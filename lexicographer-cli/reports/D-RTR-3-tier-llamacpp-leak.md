# D-RTR-3 — a `tier` request is served by the llama.cpp endpoint, not the tier's model

**Found:** 2026-11-03 21:47 EST, live probe against the running router on :4200
**Severity:** high — this breaks the contract the CLI's tier templates depend on
**Status:** OPEN (not fixed; no code changed by this investigation)

---

## The claim in the contract

`projects/syntaxis/specs/router-tier-contract.md` §3 (resolution order), step 2:

> `metadata.tier` — map to a weight class and select within it:
> - `light` → weight `light` → `qwen2.5:7b`
> - `medium` → weight `medium` → `qwen2.5-coder:32b`
> - `heavy` → weight `heavy` → `qwen2.5-coder:32b` (heavy entry)

And §2d's model registry table lists `light | qwen2.5:7b | 57,344 | 60 s`.

The tier is also the mechanism the whole "isolate inference" goal rests on:
> A tier pin forces the LOCAL target. That override is deliberate — a tier is a
> caller's statement about which model class to use.

## What actually happens

A request with `metadata.tier: "light"` and `metadata.localOnly: true` is
served by **`llamacpp/muse-glimmer-30b`** — a 30B model on the llama.cpp
endpoint — not `qwen2.5:7b`.

Reproduced 3/3 times, deterministically:

```
$ curl -s -X POST http://127.0.0.1:4200/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"auto","metadata":{"tier":"light","localOnly":true,
       "chainId":"tier-repro","chainStep":"run1"},
       "messages":[{"role":"user","content":"Reply with exactly: PONG"}],
       "max_tokens":200,"temperature":0}'

served: muse-glimmer-30b
content: 'PONG'
usage: {'completion_tokens': 81, 'prompt_tokens': 473, 'total_tokens': 554}
```

Router log for the same request (`~/.openclaw/logs/polly-router.log`):

```
contract-translation {"model":"muse-glimmer-30b",...}
contract-translation {"model":"qwen2.5:7b",...}
forced-local {"complexity":"MEDIUM","localOnly":true,"chainId":"tier-repro",...}
local-dispatch-body {"provider":"llamacpp/muse-glimmer-30b",...}
complete {"provider":"llamacpp/muse-glimmer-30b",...,"ms":5216,"costUsd":"0"}
```

Both models were translated into the chain. The llamacpp one ran first and won.

## Root cause

`polly-router/src/router.ts`, in the LOCAL branch (read at lines ~436–515):

1. **llamacpp endpoints have no weight class.** The endpoint schema in
   `polly-router/config.json` is `{baseUrl, model, minCtx, timeoutMs}` — there
   is no `weight` field, and no `weight` field in
   `polly-router/src/types.ts`'s llamacpp endpoint type. The tier→weight
   mapping (`tierToWeight()`, router.ts:97) applies only to Ollama models.

2. **The llamacpp loop is unconditional and comes first.** The llamacpp
   adapters are pushed onto the chain *before* the tier-aware Ollama pick, and
   the only filter applied is a **size** check
   (`if (maxChars > 0 && localChars > maxChars) continue`). A 447-token request
   fits inside the llamacpp endpoint's 24,576-char budget, so it is never
   skipped.

3. **The chain is tried in order.** The tier-selected Ollama model is appended
   *after* the llamacpp entries, so the first entry that succeeds wins. The
   `tier` is honoured in the sense that `ollama/qwen2.5:7b` is *in* the chain —
   it is simply never reached.

So `tier` selects a model that is placed last in the chain behind an
unweighted, size-only-filtered endpoint.

## Why the existing test does not catch it

`polly-router/tests/router-tier.test.ts:75`:

```ts
test('metadata.tier selects within the requested weight class', async () => {
  const light = await chainNames(bodyWith({ tier: 'light', localOnly: true }));
  expect(light).toContain('ollama/qwen2.5:7b');
  expect(light).not.toContain('ollama/qwen2.5-coder:32b');
  ...
});
```

The assertion is `toContain` — it checks that the tier's model is *present in
the chain*. It never asserts that the tier's model is **first**, and it never
asserts that an unweighted llamacpp endpoint is absent from a tier-pinned
request. The test config does register a llamacpp endpoint
(`tests/router-tier.test.ts:34`), so the fixture is representative — the blind
spot is in the assertion, not the fixture.

The same blind spot is visible in the contract's own §"Verified defects" list:
D-RTR-1 was "the router ignores an explicitly requested local model", proven by
a request for the 7B being served the 32B. **This is the same defect class,
one layer down.** The exact-model pin was fixed; the tier pin was not, because
the tier pin is a *preference* rather than an exact id and the code path that
honours it runs after the unweighted endpoints are already queued.

## Consequence

1. **The CLI's central mechanism is not trustworthy.** Brett's design has agent
   templates bound to light/medium/heavy/system tiers so that a light step runs
   on a small local model. Today a "light" step runs on a 30B model. The
   template would be lying about what it runs.
2. **It inverts the local-first intent.** `localOnly` is doing its job — nothing
   left the machine — but `tier: light` is *more* expensive than `tier: heavy`
   would be. A caller asking for the cheapest class may get a bigger model than
   one asking for heavy.
3. **The cost is not just memory.** muse-glimmer-30b is the endpoint with a
   measured **8.8% `decode() failed` rate** (contract §D-RTR-2, 150/1706
   dispatches). A tier-pinned request that lands on it fails intermittently
   instead of escalating — and with `localOnly` set, there is no cloud to
   escalate to.
4. **It makes the hardware-aware tier table (gap G2) unshippable.** That table
   is supposed to map a machine's RAM to the largest model each tier may use.
   If the tier does not control which model actually runs, the table is
   documentation.

## The fix (proposed, not applied)

The llamacpp endpoints need a **weight class** so the tier can filter them the
same way it filters Ollama models, and the tier-pinned chain needs to prefer
the tier's class over unweighted endpoints.

Two candidate shapes:

- **(a) Add `weight` to the llamacpp endpoint schema.** `muse-glimmer-30b` is a
  30B model, so it is plausibly `heavy`. Then a tier pin filters llamacpp
  endpoints the same way it filters Ollama models: `light` → skip it,
  `heavy` → allow it. Blast radius: `config.json` schema, `types.ts`,
  `LlamacppAdapter`, `router.ts` tier filter, plus new tests.
- **(b) Treat every llamacpp endpoint as `heavy` by default**, with no config
  change, and let a tier pin deprioritise it. Smaller blast radius; less
  honest, since the endpoint could be a small model.

Either way, the fix must also make the **ordering** explicit: when a tier is
pinned, the chain should be ordered by tier class, not by provider family.

**A regression test is required either way:** assert that a tier-pinned request
puts the tier's model **first** in the chain, and that no endpoint outside the
tier's class can precede it.

## Status

**OPEN.** No code changed. The investigation was read-only plus live probes
against the running router (local-only requests; no cloud traffic).

## Evidence trail

| Claim | How verified |
|---|---|
| `tier: light` serves muse-glimmer-30b | 3 live POSTs to :4200, all served muse-glimmer-30b |
| Chain contains both models | router log `contract-translation` lines for the same request id |
| llamacpp is queued before the tiered Ollama pick | read `polly-router/src/router.ts` ~lines 436–515 |
| llamacpp endpoints have no weight field | read `polly-router/config.json` (`llamacpp.endpoints`) and `src/types.ts` |
| The tier test does not assert ordering | read `polly-router/tests/router-tier.test.ts:75` |
| The empty-content result was a probe artifact, not a second defect | re-ran with `max_tokens: 200` → content `'PONG'`, usage reported normally |
| muse-glimmer-30b 8.8% failure rate | `projects/syntaxis/specs/router-tier-contract.md` §D-RTR-2 |

## Related

- `projects/syntaxis/specs/router-tier-contract.md` — the shared source of truth
  for the flow↔router integration. Both build lanes code against it, so this
  defect belongs there, not in a report alone.
- `projects/lexicographer-cli/BRIEF.md` §4 G2 — the hardware→tier→model table
  the CLI depends on.
