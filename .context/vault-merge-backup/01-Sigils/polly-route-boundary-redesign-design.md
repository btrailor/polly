---
title: "Polly-Route Boundary Redesign — Design"
created: 2026-05-08
updated: 2026-05-09
domain: sigils
stage: knowledge
tags:
  - polly
  - routing
  - infrastructure
  - redesign
  - architecture
status: active
bloomed: 2026-05-08
---

# Polly-Route Boundary Redesign — Design

**Companion to:** [[polly-route-boundary-redesign-proposal]], [[polly-route-boundary-redesign-tasks]]

---

## Contract Translation Invariants

This is the most important section. If these invariants are specified correctly and tested on every push, the implementation can drift and we'll catch it. If they're wrong or missing, we end up at iteration 1 again.

### What contract translation is

When polly-router routes a request to a local model, the model receives a different tool surface than the agent declared. That surface change must be coherent — the model must know exactly what it can and cannot call, and the system prompt must not promise capabilities the model can't see.

Contract translation is a designed rewrite of the agent's contract with the model. It is not compression. It is not a performance optimization. It is a correctness requirement: a local model that receives 5 tool schemas but a SOUL that says "you can also create cron jobs and search the web" will hallucinate calls to unavailable tools. That failure is worse than an explicit error because it's silent and unpredictable.

### The five operations

1. **Tool schema reduction** — select which tool schemas to preserve for the local model
2. **Tool contract rewrite** — rewrite the tools-available section of the system prompt to name exactly and only the preserved tools
3. **SOUL reference strip** — remove or replace SOUL references to tools not in the preserved set
4. **Context compression** — trim conversation history, tool results, and memory excerpts to fit the target model's window
5. **Identity preservation** — SOUL/IDENTITY block passes through intact except for operation 3

### Invariants (each must have a passing unit test)

#### I1 — Tool schema coherence (local path)
> After contract translation, the set of tool names in `body.tools[*].function.name` is identical to the set of tool names referenced as available in the system prompt.

No extras in either direction. If the system prompt mentions `memory_search`, its schema must be present in `body.tools`. If a schema is present, the system prompt must reference it as available.

**Test shape:**
```typescript
const translated = contractTranslate(request, localSurface, tokenBudget);
const schemaNames = new Set(translated.tools.map(t => t.function.name));
const promptNames = extractToolNamesFromPrompt(translated.messages[0].content);
expect(schemaNames).toEqual(promptNames);
```

#### I2 — No phantom tool references (local path)
> The system prompt does not reference any tool by name that is absent from `body.tools`.

This is the specific hallucination-prevention invariant. A SOUL that says "use the `cron` tool to schedule reminders" when `cron` is not in `body.tools` violates this invariant.

**Test shape:**
```typescript
const allToolNamesInPrompt = extractAllToolMentions(translated.messages[0].content);
for (const name of allToolNamesInPrompt) {
  expect(schemaNames.has(name)).toBe(true);
}
```

#### I3 — Identity preserved (local path)
> The identity block (SOUL/IDENTITY content) in the system prompt is present and substantially unchanged after contract translation. Specifically: agent name, role, and behavioral instructions are intact.

The contract translation strips tool references but must not strip who the agent is.

**Test shape:**
```typescript
const originalIdentity = extractIdentityBlock(request.messages[0].content);
const translatedIdentity = extractIdentityBlock(translated.messages[0].content);
expect(translatedIdentity).toContain(originalIdentity.agentName);
expect(translatedIdentity).toContain(originalIdentity.role);
```

#### I4 — Cloud path pass-through
> On the cloud path, `body.messages` and `body.tools` are passed through unmodified except for a single optional vault context append.

This is the original honesty invariant, now scoped to the cloud path only.

**Test shape:**
```typescript
const dispatched = captureCloudPathCall(request);
expect(dispatched.messages[0]).toEqual(request.messages[0]); // system unchanged
expect(dispatched.tools).toEqual(request.tools);             // tools unchanged
// Vault append allowed only
if (dispatched.messages.length > request.messages.length) {
  const appended = dispatched.messages[dispatched.messages.length - 1];
  expect(appended.role).toBe('system');
  expect(appended.content).toMatch(/vault/i);
}
```

#### I5 — Token budget respected (local path)
> After contract translation, the total token count of `body.messages` does not exceed the target model's budget.

Budget by model: `qwen2.5:7b` → 8,000 tokens, `qwen2.5-coder:32b` → 32,000 tokens. Tool schemas are counted toward the budget.

**Test shape:**
```typescript
const translated = contractTranslate(request, localSurface, { maxTokens: 8000 });
const totalTokens = estimateTokens(translated.messages) + estimateTokens(translated.tools);
expect(totalTokens).toBeLessThanOrEqual(8000);
```

#### I6 — Local surface is a strict subset
> Every tool in the local surface (tools preserved after contract translation) was present in the original request's tool list. The translation cannot introduce tools the agent didn't declare.

**Test shape:**
```typescript
const originalNames = new Set(request.tools.map(t => t.function.name));
const translatedNames = new Set(translated.tools.map(t => t.function.name));
for (const name of translatedNames) {
  expect(originalNames.has(name)).toBe(true);
}
```

#### I7 — Deterministic for same inputs
> Given the same request body, local surface, and token budget, `contractTranslate()` always produces the same output.

No randomness, no timestamp-based decisions, no external calls. Pure function.

**Test shape:**
```typescript
const a = contractTranslate(request, localSurface, tokenBudget);
const b = contractTranslate(request, localSurface, tokenBudget);
expect(a).toEqual(b);
```

---

## Local Tool Surface

### Selection criteria

A tool belongs in the default local surface if ALL of the following are true:
1. **Small schema** — schema fits in ~500 tokens. Large schemas consume window budget disproportionately.
2. **No event-loop risk** — the tool call does not block the OpenClaw gateway event loop (the `cron` lesson).
3. **Locally meaningful** — the tool produces useful output without network calls or system-level access.
4. **Broadly needed** — most interactive agents plausibly call it. Niche tools belong in per-agent overrides, not the default surface.
5. **Safe by default** — calling it on a local small model that might hallucinate arguments does not cause irreversible harm.

### Default local surface

Derived from the actual deny lists across all 60 agents plus the criteria above:

| Tool | Default local surface | Rationale |
|---|---|---|
| `memory_search` | ✅ | Core recall. Small schema. Broadly needed. |
| `memory_get` | ✅ | Core recall. Small schema. Broadly needed. |
| `update_plan` | ✅ | Lightweight plan state. Small schema. Safe. |
| `read` | ✅ | Vault/file read. Small schema. Broadly needed. |
| `write` | ✅ | Vault/file write. Small schema. Broadly needed. |
| `message` | ❌ | Denied by 57/59 cloud agents. Per-agent opt-in only. |
| `cron` | ❌ | Blocks gateway event loop. Excluded until that bug is fixed. |
| `edit` | ❌ | Risky with hallucinated oldText on small models. Cloud-only. |
| `exec` | ❌ | System-level. Dangerous with hallucinated args. |
| `web_search` | ❌ | `group:web` — denied by most agents. Not locally meaningful. |
| `web_fetch` | ❌ | `group:web` — denied by most agents. Not locally meaningful. |
| `browser` | ❌ | `group:web` — large schema, not locally meaningful. |
| `image_generate` | ❌ | `group:ui` — not meaningful for local text models. |
| `sessions_spawn` | ❌ | `group:sessions` — orchestration. Not appropriate locally. |
| `gateway` | ❌ | Admin tool. Explicitly denied by all agents. |
| `nodes` | ❌ | `group:nodes` — explicitly denied by all agents. |
| All others | ❌ default | Per-agent opt-in only. |

### Per-agent surface override

An agent that needs `message` or another non-default tool on the local path declares:

```json
{
  "id": "the-scheduler",
  "localTools": ["memory_search", "memory_get", "update_plan", "read", "write", "message", "cron"]
}
```

Note: `cron` can be added to a per-agent local surface once the event-loop blocking issue is resolved. Track that separately.

The invariants (I1–I7) apply regardless of whether the default surface or a per-agent override is in use.

---

## Contract Translation — System Prompt Rewrite

When routing local, the system prompt needs a tools-available section that matches the reduced surface exactly. Format:

```
[after identity block]

You have access to the following tools. You may only call tools listed here. Do not attempt to call any tool not in this list.

Available tools: memory_search, memory_get, update_plan, message, read, write
```

This replaces any prior tools-available section in the SOUL. If the SOUL doesn't have an explicit tools-available section, one is appended.

The SOUL reference strip (I2) works by:
1. Parsing the system prompt for tool name mentions outside the tools-available section
2. For each mention of a tool not in the local surface, replacing it with a neutral description of the capability (e.g. "schedule reminders via the main agent" instead of "use the `cron` tool")
3. Alternatively, deleting the sentence if no neutral replacement is possible

This is where careful implementation matters. A simple regex substitution will miss contextual references. The implementation needs to understand sentence-level context around tool mentions.

---

## Context Compression Rules

When routing to a local model, compress the request to fit the token budget:

### Conversation history
- Keep the most recent N turns, where N is the largest that fits within budget after tools and system prompt
- Minimum: always keep the current user message
- If compaction is needed beyond the minimum, summarize older turns rather than dropping them entirely

### Tool results
- Cap at `contextLimits.toolResultMaxChars` (default 4000 chars) per result
- If a tool result exceeds the cap, truncate with a marker: `[truncated — N chars omitted]`

### Memory excerpts
- Cap at `contextLimits.memoryGetMaxChars` (default 4000 chars) total
- Prefer more recent memory over older

### Priority order (what survives when budget is tight)
1. System prompt (identity + tool contract) — never compressed
2. Current user message — never compressed
3. Most recent assistant + user turns (at least 2 turns)
4. Tool results for the current turn
5. Older conversation history
6. Memory excerpts

---

## Routing Matrix

| Complexity | Vault | Primary chain |
|---|---|---|
| LIGHT | DIRECT | ollama-fits → google → groq → cerebras → copilot |
| LIGHT | ADJACENT | ollama-fits → groq → cerebras → mistral → google |
| LIGHT | ABSENT | groq → cerebras → mistral → google |
| MEDIUM | DIRECT | ollama-fits(min:32b) → google → groq → copilot |
| MEDIUM | ADJACENT | google → groq → ollama-fits → cerebras |
| MEDIUM | ABSENT | groq → google → cerebras → mistral |
| HEAVY | DIRECT | google → groq → copilot |
| HEAVY | ADJACENT | google → groq → copilot |
| HEAVY | ABSENT | copilot → google → groq |

`ollama-fits` = `OllamaAdapter.pickModel(requestChars)`. If null (request too large), entry silently skipped. HEAVY routes cloud-only — prompts too large for 32b, 72b is non-interactive.

When `ollama-fits` is selected: apply contract translation before dispatch.
When a cloud provider is selected: apply vault context injection only (cloud path pass-through).

---

## Module Layout (TypeScript)

```
src/
  types.ts                 # Message, Complexity, VaultSignal, RoutingDecision, ContractTranslation
  config.ts                # loadConfig(), localToolSurface config
  classifier.ts            # classifyComplexity(messages) → Complexity
  vault.ts                 # probeVault(messages) → VaultProbeResult (HTTP to QMD daemon)
  router.ts                # selectChain(messages, complexity, vault) → ProviderChain
  contractTranslation.ts   # contractTranslate(body, localSurface, tokenBudget) → body  ← NEW
  injector.ts              # injectVaultContext(body, chunks) → body (cloud path only)
  providers/
    base.ts                # ProviderAdapter interface, shared dispatchOpenAI()
    ollama.ts              # Multi-model: pickModel(requestChars) → model | null
    cloud.ts               # Groq, Cerebras, Google, Mistral adapters
    copilot.ts             # OAuth token caching
    openrouter.ts
  server.ts                # HTTP server, /v1/chat/completions, SSE streaming
  log.ts                   # Request log ring buffer, /log endpoint
  cost.ts                  # Cost estimation table
```

`contractTranslation.ts` is a pure module. No I/O, no external calls. Takes a request body, a local surface spec, and a token budget. Returns a translated body. All seven invariants are tested against this module directly.

---

## Timeout Discipline

Every agent declares explicit `runTimeoutSeconds`. No indefinite blocking.

| Agent class | `runTimeoutSeconds` | Rationale |
|---|---|---|
| Tight-prompt interactive (coach) | 30 | Fast or fail fast. User is waiting. |
| Standard interactive | 90 | Local attempt + cloud fallback. |
| Orchestrator (main) | 180 | Multi-step with cloud calls. |
| Heartbeat | 45 | Match heartbeat timeout. |
| Cron / batch | 300–900 | No user waiting. |

Global default: `agents.defaults.subagents.runTimeoutSeconds: 90`.

---

## Model Selection for Local Routing

Empirical results on Mac Studio M4 Max (64 GB RAM):

| Model | Cold-load | Warm response | Interactive viable? |
|---|---|---|---|
| `qwen2.5:7b` | ~2s | ~0.2s | ✅ Yes |
| `qwen2.5-coder:32b` | ~5s | ~1.7s | ✅ Yes |
| `qwen2.5:72b` | ~44s | ~5–8s | ❌ No — non-interactive only |

72b loading starves 7b/32b calls for memory/GPU. `OllamaAdapter` omits 72b from interactive model list.

---

## Agent Configuration Pattern (Post-Contract-Translation)

Two agent classes exist. The distinction is critical — it determines whether subagent task injection works.

**Subagent-capable agents** (have `agentDir`):
```json
{
  "id": "<agent-id>",
  "model": "polly-router/auto",
  "agentDir": "/path/to/agents/<agent-id>/agent",
  "tools": { "profile": "<full capability profile for cloud routing>" },
  "skills": []
}
```

Identity lives in `agentDir/SOUL.md`. **Do not set `systemPromptOverride`** — it prevents OpenClaw from injecting the subagent task (`## Your Role`) into the system prompt. See [[subagent-task-injection-finding]].

**Interactive-only agents** (no `agentDir`):
```json
{
  "id": "<agent-id>",
  "model": "polly-router/auto",
  "systemPromptOverride": "<identity — who I am, role, behavior — ~1-2KB, no tool docs>",
  "tools": { "profile": "<full capability profile for cloud routing>" },
  "skills": []
}
```

These agents cannot be used as subagents. If subagent capability is needed, create an `agentDir` with `SOUL.md` and remove `systemPromptOverride`.

The agent declares its full cloud surface. The router reduces to the local surface at dispatch when routing local. Agents do not pre-declare a "local surface" — that is the router's job.

**Exception:** Tight-prompt agents (coach) may still declare `tools.allow` explicitly.

**Exception:** Non-interactive agents (cron, batch) declare `model: "ollama-72b/qwen2.5:72b"` directly.

> **Note on context reduction:** `systemPromptOverride` was previously used to keep system prompts lean for local models. This is now the router's job via contract translation and context compression. Do not use `systemPromptOverride` for context reduction — use it only for agents that are genuinely interactive-only.

---

## Decisions Captured

- Contract translation is required when routing local. It is not optional compression.
- The seven invariants above are load-bearing. They must pass on every CI push.
- Cloud path: `body.messages` and `body.tools` pass through unmodified except vault context append.
- Local path: contract translation fires before dispatch to every local model.
- `contractTranslation.ts` is a pure function — deterministic, no side effects, no I/O.
- The local tool surface is configurable, not hardcoded. Default surface defined above.
- Every agent declares `runTimeoutSeconds`. No indefinite blocking.
- 72b is non-interactive-only. Not in the interactive `OllamaAdapter` model list.
- QMD daemon and polly-route run under LaunchAgent supervision with `KeepAlive`.
- `systemPromptOverride` must NOT be set on agents that receive subagent tasks. Use `agentDir/SOUL.md` instead. Setting `systemPromptOverride` silently prevents OpenClaw from injecting `## Your Role` (the task) into the system prompt.
- The router should strip OpenClaw runtime boilerplate (`## Session Context`, `## Runtime`) from the system prompt before dispatching to local models — these sections add ~6KB of noise irrelevant to the task.
- The original honesty invariant (messages-in = messages-out) now applies to cloud path only.

---

## Related

- [[polly-route-boundary-redesign-proposal]] — why and what
- [[polly-route-boundary-redesign-tasks]] — phases and checklist
- [[polly-route-boundary-redesign-lessons]] — iteration history
- [[polly-local-model-fix]] — operations fixes (separate)
- [[polly-per-agent-prompt-scoping]] — transitional convention
- [[subagent-task-injection-finding]] — why systemPromptOverride breaks subagent task delivery
