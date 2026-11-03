# Polly Router — OpenClaw Integration Spec
**Version:** 0.1 (draft)  
**Status:** Pre-development  
**Author:** Polly / Brett Gershon  
**Date:** 2026-05-06  

---

## Overview

Polly Router is a standalone Node.js OpenAI-compatible HTTP proxy that registers as a single custom provider inside OpenClaw. All traffic from all agents flows through it. It makes one intelligent routing decision per request and dispatches to the right model/provider from a priority-ordered provider mesh.

It replaces iblai-router, OpenRouter (as a catch-all), and the current sprawling fallback list in `openclaw.json`.

From OpenClaw's perspective: one provider, one model (`polly-router/auto`), always available.

---

## Design Principles

1. **Cheapest capable model wins.** Cost pressure is always on; frontier is the last resort.
2. **Local is free. Use it first.** Ollama on Mac Studio gets first right of refusal for anything within its capability range.
3. **Vault signal beats prompt heuristics.** When QMD returns strong RAG confidence, local handles it regardless of surface complexity.
4. **Copilot is a scarce resource, not a default.** Route to it only when no other provider can handle the task adequately.
5. **Provider diversity over provider concentration.** Chinese model providers (Kimi, GLM, Qwen direct) unlock free/cheap capacity that OpenRouter's shared pool can't reliably deliver.
6. **One seam.** The router is the only place provider logic lives. Agents have no provider opinions.

---

## Architecture

```
OpenClaw Agent
     │
     ▼
POST /v1/chat/completions  (polly-router, port 4200)
     │
     ├─ 1. Classify complexity  (LIGHT / MEDIUM / HEAVY)
     ├─ 2. QMD vault probe      (DIRECT / ADJACENT / ABSENT)
     ├─ 3. Check Ollama health  (models available?)
     ├─ 4. Select provider tier (see routing table)
     ├─ 5. Dispatch + stream
     └─ 6. On failure → next in fallback chain
```

The router exposes a single OpenAI-compatible endpoint. OpenClaw sees it as a custom provider via `models.providers`.

---

## Provider Mesh

### Tier 0 — Local (Ollama, free, private, no latency cost)

| Model | Size | Use |
|-------|------|-----|
| `qwen2.5-coder:32b` | 32B | MEDIUM code + reasoning |
| `qwen2.5:7b` | 7B | LIGHT general |
| `llama3.1:8b` | 8B | LIGHT general fallback |
| `mistral:7b` | 7B | LIGHT, fast |

Routing condition: Ollama running + task within model capability range.

### Tier 1 — Free/Generous Cloud (direct API, not via OpenRouter)

| Provider | Model(s) | Free Tier | Notes |
|----------|----------|-----------|-------|
| **Groq** | `llama-3.3-70b-versatile` | ~100 req/day free | LPU — fastest cloud inference |
| **Cerebras** | `llama3.1-70b` | Generous free | Groq backup, LPU-style |
| **Google AI Studio** | `gemini-2.5-flash` | 1500 req/day | 1M context, long docs |
| **Moonshot (Kimi)** | `kimi-k2` | Free tier + cheap paid | Strong reasoning, Chinese infra |
| **Zhipu (GLM direct)** | `glm-4-flash` | Free tier | Direct access (no VPN needed via API) |
| **Qwen (Alibaba Cloud)** | `qwen-turbo`, `qwen-plus` | Free quota | Direct Dashscope API |
| **Mistral La Plateforme** | `mistral-small-latest` | Free tier | Structured JSON output, reliable |

**Critical note on Kimi/GLM/Qwen:** These are accessed via their own direct APIs (not OpenRouter's shared pool). OpenRouter's GLM/Kimi access is via partnership agreements that throttle under load. Direct keys unlock full rate limits and lower latency.

- Kimi API: `https://api.moonshot.cn/v1` (OpenAI-compatible)
- GLM API: `https://open.bigmodel.cn/api/paas/v4` (OpenAI-compatible)
- Qwen API: `https://dashscope.aliyuncs.com/compatible-mode/v1` (OpenAI-compatible)

### Tier 2 — Paid Cloud (use when free tiers exhausted or task demands it)

| Provider | Model(s) | Cost | Notes |
|----------|----------|------|-------|
| **OpenRouter** | `qwen3-235b-a22b`, `deepseek-r1`, `glm-4.7` | ~$0.001–0.01/1K | Exotic models, overflow only |
| **Anthropic direct** | `claude-haiku-3.5` | Cheap | High throughput, structured output |
| **GitHub Copilot (OAuth)** | `claude-sonnet-4.6`, `gpt-4o` | Monthly quota | **Last resort — scarce resource** |

### Tier 3 — GitHub Copilot via OAuth (special case)

Copilot access is via OAuth device flow (already authenticated at `~/.config/github-copilot/apps.json`), **not** the GitHub Models API key path. The Copilot API endpoint differs:

- Endpoint: `https://api.githubcopilot.com`
- Auth: Bearer token refreshed from the stored OAuth token
- Models: `claude-sonnet-4.6`, `claude-haiku-4.5`, `gpt-4o`

This is distinct from GitHub Models (`https://models.inference.ai.azure.com`), which is rate-limited and token-gated differently.

---

## Routing Decision Logic

```
INPUT: messages, optional task_hint

STEP 1 — Complexity classification
  Analyze last user message for signals:
  - LIGHT:  factual lookup, short generation, simple Q&A (score 1-3)
  - MEDIUM: multi-step reasoning, code generation, summarization (score 4-7)
  - HEAVY:  architecture, complex debugging, novel multi-file reasoning (score 8-10)

STEP 2 — Vault probe (QMD HTTP API, port 8181)
  POST /query with lex + vec search on user message
  Evaluate top result score:
  - DIRECT   (score ≥ 0.75, ≥2 results, ≥500 chars): vault has the answer
  - ADJACENT (score 0.5-0.75): vault has partial context
  - ABSENT   (score < 0.5):    vault has nothing

STEP 3 — Route decision matrix

  DIRECT + LIGHT   → Tier 0 (Ollama small)
  DIRECT + MEDIUM  → Tier 0 (Ollama 32b) 
  DIRECT + HEAVY   → Tier 0 (Ollama 32b) + ADJACENT escalation if fails
  ADJACENT + LIGHT → Tier 1 (Groq/Kimi/GLM) with vault context injected
  ADJACENT + MEDIUM→ Tier 1 (Kimi k2 / Groq 70b)
  ADJACENT + HEAVY → Tier 1 (Kimi k2 / Gemini Flash) or Tier 2
  ABSENT + LIGHT   → Tier 1 (GLM flash / Groq / Mistral free)
  ABSENT + MEDIUM  → Tier 1 (Kimi / Gemini / Groq)
  ABSENT + HEAVY   → Tier 2 → Tier 3 (Copilot last)

STEP 4 — Fallback chain
  On any provider error (429, 5xx, timeout):
  Move to next provider in tier, then next tier.
  Log all failures with provider + error code.
  If all fail → return structured error (do not silently drop).
```

---

## Implementation Plan

### Phase 1 — Skeleton (working proxy, no intelligence)
- [ ] Node.js HTTP server on port 4200
- [ ] OpenAI-compatible `/v1/chat/completions` endpoint (streaming)
- [ ] `/v1/models` endpoint returning `[{ id: "auto" }]`
- [ ] Single hardcoded dispatch to Groq (proof of life)
- [ ] Register in OpenClaw as `models.providers.polly-router`
- [ ] Confirm OpenClaw routes through it successfully

### Phase 2 — Provider adapters
- [ ] Base adapter interface: `complete(messages, options)` → async stream
- [ ] Adapter: Ollama (local)
- [ ] Adapter: Groq
- [ ] Adapter: Google AI Studio (Gemini)
- [ ] Adapter: Moonshot (Kimi) — `https://api.moonshot.cn/v1`
- [ ] Adapter: Zhipu (GLM) — `https://open.bigmodel.cn/api/paas/v4`
- [ ] Adapter: Qwen / Dashscope — `https://dashscope.aliyuncs.com/compatible-mode/v1`
- [ ] Adapter: Mistral La Plateforme
- [ ] Adapter: GitHub Copilot OAuth — token refresh from `~/.config/github-copilot/`
- [ ] Adapter: OpenRouter (overflow/exotic)
- [ ] Health check + availability probe per adapter

### Phase 3 — Routing intelligence
- [ ] Complexity classifier (keyword + heuristic, no LLM call — must be synchronous)
- [ ] QMD vault probe (HTTP POST to port 8181, timeout 500ms, non-blocking on failure)
- [ ] Route decision matrix (pure function, easily testable)
- [ ] Fallback chain executor

### Phase 4 — Config + observability
- [ ] `polly-router.config.json` — API keys, model preferences, tier overrides
- [ ] Per-request logging: provider selected, fallback chain, vault score, complexity, latency, cost estimate
- [ ] LaunchAgent plist for auto-start on Mac Studio
- [ ] `/status` endpoint for health dashboard

---

## OpenClaw Registration

Add to `openclaw.json` under `models.providers`:

```json
"polly-router": {
  "api": "openai-completions",
  "baseUrl": "http://127.0.0.1:4200/v1",
  "apiKey": "polly-internal",
  "models": [
    {
      "id": "auto",
      "name": "Polly Router (Intelligent)",
      "api": "openai-completions",
      "contextWindow": 2000000,
      "maxTokens": 128000,
      "input": ["text"],
      "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
      "reasoning": false
    }
  ]
}
```

Set as default:
```json
"agents.defaults.model.primary": "polly-router/auto"
```

Remove iblai-router and the current fallback list entirely.

---

## API Keys Needed

| Provider | Status | Where to get |
|----------|--------|--------------|
| Groq | Get now | console.groq.com |
| Google AI Studio | Renew expired key | aistudio.google.com/app/apikey |
| Moonshot (Kimi) | Get now | platform.moonshot.cn |
| Zhipu (GLM) | Get now | open.bigmodel.cn |
| Qwen (Dashscope) | Get now | dashscope.aliyuncs.com |
| Mistral | Get now | console.mistral.ai |
| GitHub Copilot OAuth | ✅ Already present | `~/.config/github-copilot/apps.json` |
| Anthropic | Optional | console.anthropic.com |
| OpenRouter | ✅ Already configured | overflow/exotic only |
| Ollama | ✅ Running | local, no key |

---

## Repository

New repo: `polly-router` (standalone, no Polly electron app dependency)

Reference files from `btrailor/polly`:
- `core/router_v2.py` — tier + fallback logic (port to Node.js)
- `core/providers/base.py` — adapter interface (port to TypeScript interface)
- `core/polly.py` `_should_use_local_model()` — RAG routing gate (port directly)
- `docs/RAG_ROUTING_ARCHITECTURE.md` — threshold values and decision logic

---

## What This Does NOT Do (yet)

- No fine-tuned routing per agent (all agents share same policy in v1)
- No per-agent budget caps (global only)
- No learned thresholds from feedback
- No cost dashboard UI
- No streaming aggregation across multiple providers (one provider per request)
- No multi-modal routing (images, audio — future)
