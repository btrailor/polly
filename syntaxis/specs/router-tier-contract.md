# Router Tier Contract (shared by both build lanes)

Source of truth for the `Flow` → Polly Router integration. Both the router lane
and the flow-runner lane code against this. Do not diverge without updating
this file.

## Where the code lives

| Thing | Path |
|---|---|
| Live Polly Router source | `/Users/brettgershon/.openclaw/workspace/polly-router/` |
| Live router config | `/Users/brettgershon/.openclaw/workspace/polly-router/config.json` |
| Router HTTP endpoint | `http://127.0.0.1:4200/v1/chat/completions` (OpenAI-compatible) |
| Router source of truth for types | `src/types.ts` |
| Router chain construction | `src/router.ts` (`buildChain`) |
| Router request entrypoint | `src/server.ts` (`handleCompletions`) |
| Syntaxis project | `/Users/brettgershon/.openclaw/workspace/projects/syntaxis/` |
| Conductor runtime | `.../syntaxis/conductor/conductor.py` (1506 lines) |
| Flow + Epitome draft spec | `.../syntaxis/specs/local-model-workflows.md` (§4.1 flow schema, §4.2 epitome schema) |

> `~/Polly-Route/` is a STALE COPY. Do not edit it. The live one is the path above.

> **Naming (2026-10-31):** the Syntaxis execution unit was renamed
> **Chain → Flow**. The router's `metadata.chainId` / `metadata.chainStep`
> wire fields keep their names on purpose — in the ROUTER, "chain" means the
> **provider fallback chain** (`ChainEntry` is one attempt at one provider),
> which is a different concept. The producer is
> `conductor/flow_runner.py`; it sends the flow id in the `chainId` field.

## The contract

### 1. `types.ts` additions

```ts
export type ModelTier = 'light' | 'medium' | 'heavy' | 'none' | 'cloud';

export interface RoutingMetadata {
  tier?: ModelTier;        // requested model class
  model?: string;          // exact model id; WINS over tier
  localOnly?: boolean;     // strip cloud fallback entirely
  chainId?: string;        // attribution
  chainStep?: string;      // attribution
}
```

`RequestBody` gains an optional `metadata?: RoutingMetadata`.

### 2. Wire format

The flow runner calls the router as a normal OpenAI-compatible request, with
routing hints in `metadata`:

```json
{
  "model": "auto",
  "metadata": {
    "tier": "light",
    "model": "qwen2.5:7b",
    "localOnly": true,
    "chainId": "story-idea-capture",
    "chainStep": "decide_target"
  },
  "messages": [ ... ],
  "max_tokens": 400,
  "temperature": 0.2
}
```

### 2b. What happens when the request does not fit

A tier pin forces the LOCAL target. That override is deliberate — a tier is a
caller's statement about which model class to use — but it must not produce an
opaque failure.

If a tier forces local and **no local endpoint can hold the request**, the
router returns a 502 whose body names the reason:

```
All providers failed: No local model can serve this request: request is
92485 chars; largest local budget is 57344 chars (ollama/qwen2.5:7b: 57344,
..., llamacpp/muse-glimmer-30b: 24576). The requested tier forces the local
path, so it cannot fall back to cloud. Shorten the request, raise the tier's
model budget, or allow cloud.
```

A tier is a *preference for a model class*, not a promise that the class can
serve any size. The caller gets the actual size, the actual budget, and the
two ways out.

**Without a tier**, an oversized request is not an error at all: the router
routes it to cloud and returns 200. The tier-forced path is the only one that
can fail this way.

### 2c. Local budgets

Budgets are **recomputed from `contextTokens`**, not read from the configured
`maxChars` field, which is ignored. `maxCharsFor(contextTokens)` reserves
output headroom and applies a chars-per-token estimate.

Measured 2026-11-02: Ollama reports `qwen2.context_length = 32768` for both
the 32B and the 72B, so every registered Ollama model holds **57,344 chars**.
The llama.cpp endpoint on :4211 holds 24,576.

### 2d. Model registry

| Weight | Model | Budget | Timeout |
|---|---|---|---|
| `light` | `qwen2.5:7b` | 57,344 | 60 s |
| `medium` | `qwen2.5-coder:32b` | 57,344 | 300 s |
| `heavy` | `qwen2.5-coder:32b` | 57,344 | 300 s |

`qwen2.5-coder:32b` is registered at two weight classes on purpose: one model
must be selectable at more than one class. `qwen2.5:72b` is installed and has a
timeout configured, but is **not registered** — see the note below.

> **Deferred (2026-11-02): registering `qwen2.5:72b` as the `heavy` model.**
> Measured cost: loading it drops free memory from 85% to 9%, evicts the
> production llama-server, and slows an unrelated trivial request from 15 s to
> 44 s. `heavy` tier currently has zero users — all four live flows use
> `tier: light` — so registering it would degrade the machine for a capability
> nothing wants. Revisit when a flow genuinely needs 72B-class quality.

### 3. Resolution order (router side)

1. `metadata.model` — exact model id. Must be a registered Ollama model id OR a
   configured llama.cpp endpoint model. If it is not resolvable, **fail loudly**
   (do NOT silently fall back to a different model — a flow step that asked for
   a specific model must not get another one).
2. `metadata.tier` — map to a weight class and select within it:
   - `light` → weight `light`  → `qwen2.5:7b`
   - `medium` → weight `medium` → `qwen2.5-coder:32b`
   - `heavy` → weight `heavy`  → `qwen2.5-coder:32b` (heavy entry)
   - `none` → no model call at all (caller should not make the request)
   - `cloud` → opt into the cloud chain (never selected implicitly)
3. No metadata → existing behaviour unchanged (complexity + vault + skill signals).

### 4. `localOnly`

When `metadata.localOnly === true`, the cloud fallback chain is stripped exactly
like the existing `forcedTarget === 'LOCAL'` path. A local failure then surfaces
as an error instead of silently escalating to `ollamapro` / `kimi` / `glm` / `qwen`
/ `deepseek` / `google` / `groq` / etc.

### 5. Backward compatibility

Existing behaviour with no `metadata` must be **byte-identical**. The router's
302-test suite must still pass unchanged, plus new tests for the above.

## Verified defects this contract exists to fix

### D-RTR-1 — the router ignores an explicitly requested local model (PROVEN)

Reproduction (run against the live router on :4200):

```bash
curl -s -X POST http://127.0.0.1:4200/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen2.5:7b","messages":[{"role":"user","content":"Reply with exactly: PONG"}],"max_tokens":20,"temperature":0}'
```

Observed response: `"model":"qwen2.5-coder:32b"` — the request asked for the 7B
and got the 32B.

Root cause: `src/router.ts` `buildChain()` never reads `body.model` for the
local path. `pickLocalModel()` selects purely from `complexity` +
`estimateChars()`. `grep -n "body.model" src/router.ts` returns nothing.

Consequence: a flow step that declares `tier: light` cannot actually be
guaranteed a light model today. The whole "isolate inference" goal depends on
this being fixed.

### D-RTR-2 — local failures leak to cloud (measured)

`llamacpp/muse-glimmer-30b` fails with `decode() failed: failed to process
speculative batch` at an 8.8% rate (150 failures / 1706 dispatches in
`~/.openclaw/logs/polly-router.log`). Measured over the last 4000 completions:
984 were served by a cloud provider.

`localOnly` is the mechanism that stops this leak for flow steps.

## Installed local models (2026-10-28)

| Model | Size | Registered in router config? |
|---|---|---|
| `qwen2.5:7b` | 4.7 GB | yes (`light`) |
| `qwen2.5-coder:32b` | 19.9 GB | yes (`medium` + `heavy`) |
| `qwen2.5-coder:32b-8k` | 19.9 GB | **no** |
| `qwen2.5:72b` | 47.4 GB | **no** (47.4 + 19.9 > 64 GB RAM → runner crash; see `tests/localRoster.test.ts`) |
| `mistral:7b` | 4.4 GB | **no** |
| `llama3.1:8b` | 4.9 GB | **no** |
| `muse-glimmer-30b` | 19.0 GB | yes, via llama.cpp on :4211 |
| `nomic-embed-text` | 0.3 GB | embedding only |

The router registers 3 entries covering 2 distinct models. The tier table
above intentionally covers only the registered, RAM-safe set.

## Local-first mode

`~/.openclaw/modes.json` defines a `syntaxis` mode with
`flags.absolute: true` (strips the whole cloud chain),
`disableSubagents: false`, and a `systemSuffix` that instructs the agent to
keep orchestration contexts small.

A flow runner can achieve the same guarantee per-request via
`metadata.localOnly: true`, which is stronger than a mode because it is
per-step rather than per-session.
