# Local-First Enforcement — Why Subagent Work Drifted to Cloud

**Date:** 2026-10-25
**Author:** The Ward (main)
**Trigger:** Brett — "I would want to avoid sending these requests to Kimi k2.7 code. That is
cloud model on my system and the point of Syntaxis is to make local models capable of
performing these tasks through script chaining and other innovative methods of scaffolding tasks."

---

## 1. The Finding

The **story-idea pipeline itself never used a cloud model.** Every content-generation step —
capturing the premise brief, scaffolding the project, generating world bible domains — ran on
local `qwen2.5-coder:32b` via Ollama at `localhost:11434`.

What drifted was the **agent runtime that wrote the scaffolding code**. Those lanes ran on
`polly-router/kimi-k2.7-code`, which is `ollamapro` — the **cloud** provider at
`https://ollama.com/v1`, a different thing from local Ollama at `localhost:11434`.

So the request that should have stayed local was: *"here is a long agentic brief, write me
Python that edits a specific file."* That is exactly the class of task Syntaxis exists to
make local models capable of.

## 2. Root Cause — unified-memory contention crashing the local HEAVY model

My first hypothesis was the complexity classifier. It is a *contributing* factor, but the
**actual** cause is a hardware one, and the router log proves it.

### The failure signature

`polly-router/logs/polly-router.log`, inside the window of the subagent work:

```
[2026-10-26T01:58:48.349Z] dispatch error — trying next {"provider":"ollama/qwen2.5:72b",
  "status":500,"body":"{\"error\":{\"message\":\"model runner has unexpectedly stopped,
  this may be due to resource limitations or an internal error...
[2026-10-26T01:58:48.362Z] dispatch error — trying next {"provider":"ollama/qwen2.5:72b",
  "status":500,"body":"{\"error\":{\"message\":\"llama runner process no longer running:
  2 GGML_ASSERT([rsets->data count] == 0) failed...
```

The local model **crashed**. It did not time out, and it did not refuse the request. The
router then had no local endpoint left and fell through its chain to `ollamapro` — the cloud.

### The arithmetic

| | Size |
|---|---|
| Mac Studio unified memory | **64 GB** |
| `qwen2.5:72b` (disk) | 47.4 GB |
| `qwen2.5-coder:32b` (disk) | 19.9 GB |
| `muse-glimmer-30b` (llama.cpp) | ~19 GB |
| **72b + 32b simultaneously** | **67.3 GB — exceeds physical RAM** |
| 72b + 32b + muse-glimmer | 86.3 GB |

The HEAVY complexity class selects `qwen2.5:72b` as the only local model at `weight: 'heavy'`
(`DEFAULT_OLLAMA_MODELS` in `polly-router/src/config.ts`). But the 32B was already resident
from earlier calls in the same session. 47.4 + 19.9 > 64 → the Ollama runner died with a
GGML assert → `ollamapro` (cloud, `defaultModel: kimi-k2.7-code`) picked up the request.

**So the local-first gate worked correctly. The local endpoint was physically unable to
serve the request, and the fallback chain did exactly what it is designed to do.** The bug
is not in the router's policy — it is that the HEAVY tier points at a model that cannot
coexist with the model actually in use.

### The classifier contributes

`polly-router/src/classifier.ts`:

```ts
const HEAVY_PATTERNS = [
  /architect/i, /refactor/i, /design system/i, /debug.*complex/i,
  /multi.?file/i, /implement.*from scratch/i, /optimize.*algorithm/i,
  /security audit/i, /threat model/i, /distributed/i,
];
...
if (HEAVY_PATTERNS.some(p => p.test(text)) || toks > 800) return 'HEAVY';
```

My task briefs contained the literal phrases *"multi-file"*, *"refactor"*, and *"implement …
from scratch"*. Any one matches a HEAVY pattern, so the briefs were classified HEAVY
**before length was even considered** — and HEAVY selects the 72B. The router log confirms
`"complexity":"HEAVY"` on exactly these calls.

### The size was never the problem

| Brief | Words | ≈ chars | Local budget | Share | Fits? |
|---|---|---|---|---|---|
| Lane A (the-writer) | ~2400 | ~12,000 | 57,344 | 21% | yes |
| Lane B (the-lexicographer) | ~1900 | ~9,500 | 57,344 | 17% | yes |
| Lane C (code-architect) | ~1200 | ~6,000 | 57,344 | 10% | yes |

Local budget as configured = 32,768 ctx − 4,096 headroom = 28,672 usable tokens × 2.0
chars/token = **57,344 chars**. Every brief used under a quarter of it. The `llamacpp-skip-size`
events in the log (muse-glimmer skipped at 24,576 chars) are a *separate* endpoint with a
small budget, not the Ollama path.

## 3. The Capability Question — Does Local Actually Do This Work?

Tested directly against local `qwen2.5-coder:32b` with a realistic agentic task of the kind
that went to Kimi — *add a `--list-domains` flag to `worldbuild.py` plus a
`load_domain_template()` helper, reading the existing file's conventions*:

```
elapsed 23.6s  usage={'prompt_tokens': 235, 'completion_tokens': 142}
```

The local 32B produced correct, idiomatic code in 23.6 seconds, and — notably — it used the
file's existing `normalise_domain_name()` helper rather than inventing its own convention.
It also correctly derived the domain keys from `parse_framework(FRAMEWORK_PATH)` as
instructed.

**Conclusion: the work was comfortably within local capability.** The 32B was the right model
for it. The problem was purely that the HEAVY tier asked for the 72B instead.

## 4. Where the Cloud Path Enters

`polly-router/src/router.ts`, cloud chain assembly:

```ts
} else { // CLOUD
    // Ollama Pro is the primary cloud target (preferred cloud tier).
    push('ollamapro', ollamapro ? () => ollamapro(cloudBody) : null, p.ollamapro, cloudBody);
    push('kimi',      kimi      ? () => kimi(cloudBody)      : null, p.kimi,      cloudBody);
    ...
```

and in `polly-router/config.json`:

```json
"ollamapro": {
  "baseUrl": "https://ollama.com/v1",
  "defaultModel": "kimi-k2.7-code",
  "notes": "Ollama Pro cloud — gemma4:31b primary; kimi-k2.7-code, glm-5.2, minimax-m3, nemotron-3-super available."
}
```

`ollamapro.defaultModel` **is** `kimi-k2.7-code` — the exact model observed. Once a request
reaches the CLOUD branch, Kimi is the first call.

## 5. Existing Levers (already in the codebase, underused)

Polly-Router has a **modes** system at `~/.openclaw/modes.json` with exactly the right
semantics, and it is not being used for this work:

| Mode | routing.target | localFirst | flags.absolute | Notes |
|---|---|---|---|---|
| `default` | auto | false | false | **current default** — this is what drifted |
| `fast` | local-first | true | false | caps at MEDIUM complexity |
| `ops` | **local** | true | false | "Local-only, filesystem-first, no cloud leakage." Denies web tools. `disableSubagents: true` |
| `lockdown` | **local** | true | true | Absolute local-only, no subagents, no cloud models, no network tools |

`lockdown.flags.absolute` sets `forcedTarget = 'LOCAL'` in `server.ts`, which in `router.ts`
**removes the entire cloud fallback chain** — `if (forceLocal) { log('forced-local') } else { ...cloud chain... }`.

The `ops` mode description is literally *"Local-only, filesystem-first, no cloud leakage"*
— exactly Brett's requirement — but it sets `disableSubagents: true`, which forbids the very
delegation pattern that made the pipeline fast.

**The gap:** there is no mode that is *local-absolutely* for the router **while still
allowing subagents**. `ops` and `lockdown` both disable subagents.

## 6. The Conductor Path Was Already Correct

Worth recording, because it is the thing that must not regress: the **story-idea conductor
itself** never touched the cloud. It ran against `http://localhost:11434` with
`qwen2.5-coder:32b` throughout, and the end-to-end verification (capture → scaffold → 3
world bible domains, every gate passing) was entirely local.

That is the Syntaxis thesis working as designed: the *conductor* does a small amount of
action selection, and the *scripts* do the heavy lifting in their own isolated contexts.
The cloud drift was in the one layer that was never supposed to be cloud-bound — the agent
that writes the scaffolding code.

## 7. The Fix — three layers

### Layer 1 — the actual bug: the HEAVY tier pointed at a model that cannot fit

The fix is applied in **two** places, because the source default and the live config are
independent — fixing only one would let the bug return.

**1a. `polly-router/src/config.ts` — the durable fix (source default):**

```ts
export const DEFAULT_OLLAMA_MODELS: OllamaModel[] = [
  { id: 'qwen2.5:7b',        name: 'Qwen 2.5 7B',         maxChars:  28000, weight: 'light',  contextTokens: 32768 },
  { id: 'qwen2.5-coder:32b', name: 'Qwen 2.5 Coder 32B',  maxChars: 112000, weight: 'medium', contextTokens: 32768 },
  { id: 'qwen2.5-coder:32b', name: 'Qwen 2.5 Coder 32B (heavy tier)', maxChars: 112000, weight: 'heavy', contextTokens: 32768 },
];
```

The 72B no longer occupies the heavy slot in the shipped default. This is the part that
survives a `config.json` regeneration — and `config.json` is **gitignored** in that repo,
so a fix living only there would never have been committed.

**1b. `polly-router/config.json` — the live roster (same change, applied to the running
instance).**

Duplicate ids are safe: `OllamaAdapter.fits()` and `timeoutMsFor()` both resolve by model
`id`, so a repeated id behaves exactly like a distinct weight-class entry.

**Verified:** a HEAVY-classified 15,400-char request now returns
`model: qwen2.5-coder:32b` (previously: `ollamapro`). The final end-to-end run took
**16.8s** — markedly faster than the 155.5s measured earlier, because the 72B is no longer
competing for the GPU.

### Layer 2 — a mode that cannot reach cloud, but can still delegate

`~/.openclaw/modes.json` gains a `syntaxis` mode, and `polly-router/src/modes/schema.ts`
gains the matching `ModeId`.

The pre-existing `ops` and `lockdown` modes were both unusable for this work:
`lockdown` is local-absolute but sets `disableSubagents: true`, and `ops` also disables
subagents. **There was no mode that was local-absolute for routing while still allowing
delegation** — which is exactly the pattern the pipeline needs.

```json
"syntaxis": {
  "routing": { "target": "local", "costBias": "free", "localFirst": true },
  "model": { "primary": "ollama/qwen2.5-coder:32b", "fallbacks": ["ollama/qwen2.5:72b"] },
  "flags": { "absolute": true, "disableWeb": true, "disableSubagents": false }
}
```

`flags.absolute: true` is the load-bearing property: in `router.ts`, `forceLocal` removes
the **entire** cloud fallback chain, so a local failure can never be silently absorbed by
a cloud provider. `disableSubagents: false` is what makes it usable for pipeline work.

Also removed `ollamapro/kimi-k2.7-code` from the `ops` mode's fallbacks — it directly
contradicted that mode's own description ("no cloud leakage").

### Layer 3 — regression tests for the property itself

`polly-router/tests/modes/schema.test.ts` gained two tests that assert the *security
property*, not just the count:

- `syntaxis` mode is local-absolute (`routing.target === 'local'`,
  `flags.absolute === true`) **and** still permits subagents
  (`flags.disableSubagents === false`)
- neither `syntaxis` nor `ops` lists any cloud model in `model.primary` or
  `model.fallbacks`

`polly-router/tests/localRoster.test.ts` (new) asserts the **unified-memory invariant**
that caused the crash:

- the heavy tier and medium tier must be able to be resident simultaneously
  (sum < 64 GB)
- *every pair* in the default roster must fit together
- no single model may exceed half the physical RAM
- the heavy tier must be the 32B

**These tests were verified to actually fail on the bug.** The first version of this test
read `loadConfig()` — the live `config.json` — which had *already been fixed*, so the test
passed against the bug and proved nothing. It was rewritten to assert
`DEFAULT_OLLAMA_MODELS` (the source default, now exported for exactly this purpose), then
the bug was re-injected to confirm all four assertions fail:

```
✓ (fixed)                                    ✕ (bug re-injected)
heavy tier does not demand a model that...    ✕
every pair can be resident simultaneously      ✕
heavy tier is served by a capable model        ✕
no model exceeds half the physical RAM         ✕
Tests: 4 passed                               Tests: 4 failed
```

## 8. Verification

**Local model serves the work that previously went to Kimi:**

```
FINAL: 155.5s  model=qwen2.5-coder:32b
local?  YES
```

**Router log for that same request — no cloud provider in the chain at all:**

```
mode-resolved {"mode":"syntaxis","provenance":"command","forcedTarget":"LOCAL",
               "modelChanged":true,"model":"ollama/qwen2.5-coder:32b","temperature":0.2}
forced-local  {"forcedTarget":"LOCAL","complexity":"HEAVY"}
streaming    {"provider":"ollama/qwen2.5-coder:32b"}
```

Note the absence of any `skip-no-credentials` / `budget-skip-size` / `streaming
{"provider":"ollamapro"}` lines between them — in forced-local mode the cloud chain is
never even constructed.

**Cloud usage after the fix** (from 03:22 onward):

| Provider | Count |
|---|---|
| `ollama/qwen2.5-coder:32b` (local) | 7 |
| `google` | 1 |

The single `google` request is a different session's 300K-char request — 2.7× the local
budget, so it genuinely cannot run locally. That is correct behavior, not a regression.

**Router test suite:** 302/302 passing, `tsc --noEmit` clean. The two mode tests that
failed on my change were hardcoded `toHaveLength(6)` count assertions; updated to 7 and
extended with the property assertions above.

**Final end-to-end, after the durable source fix + rebuild + restart:**

```
elapsed 16.8s  model=qwen2.5-coder:32b
LOCAL?  YES
```

Router log for the same request:

```
mode-resolved {"mode":"syntaxis","provenance":"command","forcedTarget":"LOCAL",
               "modelChanged":true,"model":"ollama/qwen2.5-coder:32b","temperature":0.2}
forced-local  {"forcedTarget":"LOCAL","complexity":"HEAVY"}
streaming    {"provider":"ollama/qwen2.5-coder:32b"}
```

**All providers used since the final restart:** `ollama/qwen2.5-coder:32b` — 1 request,
**0 cloud**. (The single `ollamapro` string in the log after the restart is the boot-time
provider inventory line, not a routing event.)

## 9. Change Log

- **2026-10-25** — Diagnosed and fixed. Root cause: the HEAVY complexity tier selected
  `qwen2.5:72b` (47.4 GB) which cannot coexist with the resident 32B (19.9 GB) on a 64 GB
  Mac Studio; the Ollama runner crashed with
  `GGML_ASSERT([rsets->data count] == 0)` and the router fell through its (correctly
  designed) cloud fallback to `ollamapro/kimi-k2.7-code`. Capability confirmed: local 32B
  does the work in 23.6s. Fix applied across three layers (§7). The complexity classifier's
  HEAVY-pattern false positives remain — noted as a lower-priority follow-up, since
  correcting them alone would not have prevented the crash.
