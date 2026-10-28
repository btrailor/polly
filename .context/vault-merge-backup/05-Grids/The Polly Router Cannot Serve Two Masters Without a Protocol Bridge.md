---
title: "The Polly Router Cannot Serve Two Masters Without a Protocol Bridge"
created: 2026-05-05
updated: 2026-05-05
domain: grids
stage: knowledge
tags:
  - infrastructure
  - ai
  - llm
  - routing
  - ollama
  - iblai-router
  - decision
aliases:
  - "iblai-router architecture problem"
  - "local model routing gap"
status: active
---

# The Polly Router Cannot Serve Two Masters Without a Protocol Bridge

*The iblai-router was built as an Anthropic API proxy. Pointing it at Ollama breaks it silently — the protocol mismatch is not obvious until requests fail.*

---

## What the router actually does

The iblai-router (`~/.openclaw/workspace/router/server.js`) is a cost-optimizing proxy that sits between OpenClaw and an upstream LLM provider. It scores each incoming request across ~14 weighted dimensions (token count, code presence, agentic markers, reasoning depth, etc.) and routes it to one of three tiers:

| Tier | Current model | Intended purpose |
|------|--------------|------------------|
| LIGHT | `groq/llama-3.3-70b-versatile` | Simple questions, heartbeats, acks |
| MEDIUM | `groq/llama-3.3-70b-versatile` | Technical questions, multi-step tasks |
| HEAVY | `github-copilot/claude-sonnet-4.6` | Complex reasoning, code generation |

The routing logic is good. The problem is the transport layer.

## The protocol mismatch

The router's `proxyToAnthropic()` function forwards requests using the **Anthropic Messages API format** (`POST /v1/messages`, `anthropic-version` header, `anthropic`-shaped request body). This works correctly for:

- Anthropic's API directly
- Groq (which accepts Anthropic-format requests on its OpenAI-compatible endpoint with a shim)

It does **not** work for:
- Ollama (`http://127.0.0.1:11434/v1`) — expects OpenAI Chat Completions format
- Any OpenAI-compatible provider (OpenRouter, LM Studio, llama.cpp, vLLM)

When `apiBaseUrl` was set to Ollama and models changed to `ollama/llama3.1:8b`, the router sent Anthropic-formatted payloads to an endpoint that speaks OpenAI. Ollama returned errors. OpenClaw surfaced this as "assistant turn failed before producing content" — the failure was silent at the router level.

## Why this matters architecturally

The Mac Studio has 64GB unified memory and `qwen2.5-coder:32b` fully loaded. Running LIGHT and MEDIUM requests locally would:

- Eliminate Groq API dependency for ~80% of requests
- Reduce latency for local requests (no internet round-trip)
- Remove per-token cost exposure on high-volume routing
- Make the system fully air-gappable for sensitive work

None of that is accessible until the protocol bridge exists.

## The gap in the runbook

The Mac Studio Transition Runbook (Phase 3.2) assumes the router supports local Ollama by changing `apiBaseUrl` and model names. This assumption is wrong. The runbook's config change is structurally valid but architecturally impossible with the current server.js. This gap was not visible during M1 operation because the M1 never had a 32B model worth routing to locally.

## Options for solving this

### Option A — Rewrite the proxy transport layer

Extend `server.js` to detect the target provider from the model name prefix (`ollama/`, `openai/`, `groq/`) and route through provider-specific transport functions:

- `proxyToAnthropic()` — existing, for Anthropic/Groq
- `proxyToOpenAI()` — new, for Ollama/OpenAI-compatible
- Model name prefix stripped before forwarding to the upstream (Ollama expects `llama3.1:8b`, not `ollama/llama3.1:8b`)

**Pros:** Preserves scoring logic, minimal new surface area, single binary  
**Cons:** Requires careful testing; Anthropic and OpenAI response formats differ (need to normalize for OpenClaw)

### Option B — Replace the router with LiteLLM proxy

[LiteLLM](https://github.com/BerriAI/litellm) is a universal proxy that speaks OpenAI format inbound and routes to 100+ providers including Ollama, Groq, Anthropic, and Copilot. Replace iblai-router with LiteLLM running locally; configure routing rules there.

**Pros:** Maintained, battle-tested, rich routing primitives, handles format normalization  
**Cons:** Python dependency, heavier footprint, loses the custom scoring model, new config surface to learn

### Option C — Add an OpenAI→Anthropic shim in front of Ollama

Run a thin adapter (e.g. `ollama-proxy` or a 20-line Express server) that accepts Anthropic-format requests and translates them to OpenAI format before forwarding to Ollama. The existing router stays unchanged.

**Pros:** Zero changes to the router; composable  
**Cons:** Another moving part; adds latency; brittle if Anthropic or Ollama change their schemas

### Option D — Use OpenClaw's native Ollama provider directly

Don't route local models through iblai-router at all. Configure specific agents (code-architect, qa-engineer, etc.) to use `ollama/qwen2.5-coder:32b` directly in `openclaw.json`. Reserve iblai-router for the Groq/Copilot tiers.

**Pros:** No new code; works today; clean separation  
**Cons:** Loses unified routing through a single decision point; scoring logic doesn't apply to direct-model agents; harder to change model assignments globally

## Recommendation (not yet decided)

Option A is the most architecturally coherent — it extends the existing system rather than replacing or fragmenting it. The scoring logic in config.json is genuinely good and worth preserving. The rewrite is probably 100-150 lines of new transport code plus response normalization.

Option D is the pragmatic near-term move — use it while Option A is built. Not a permanent solution; it creates config sprawl and loses the scoring intelligence for local models.

The unresolved question is whether the response format differences between Anthropic and OpenAI (different `content` structures, different streaming event names) require deeper normalization work or whether OpenClaw's provider abstraction handles this transparently.

## Current state (as of 2026-05-05)

- iblai-router running on `127.0.0.1:8402` with Groq for LIGHT/MEDIUM, Copilot for HEAVY
- `qwen2.5-coder:32b` pulled and available locally, not yet routed through iblai-router
- Groq key preserved in `_groq_fallback` block in `config.json`
- Mac Studio has capacity; routing architecture has not caught up to it

## Open questions

- Does OpenClaw's Anthropic provider normalize response format before handing to agents, or does raw format pass through? (Determines depth of Option A rewrite)
- Is there a [[MODEL_ROUTING_SPEC]] already drafted that resolves this at a higher level?
- What's the Cerebras key status? (Listed in runbook post-steps as Groq backup)

---

## Related

- [[Polly Infrastructure Map]] — current state of all services on Mac Studio
- [[MAC-STUDIO-RUNBOOK]] — transition runbook where this gap was discovered
- [[00_Grids Hub]]

*Domain: [[00_Grids Hub]]*
