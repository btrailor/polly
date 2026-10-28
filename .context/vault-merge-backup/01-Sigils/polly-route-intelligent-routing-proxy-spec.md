---
title: "Polly-Route — Intelligent Routing Proxy Spec"
created: 2026-05-06
updated: 2026-05-08
domain: sigils
stage: knowledge
tags:
  - polly
  - routing
  - infrastructure
  - llm-providers
  - openai-compatible
  - ollama
  - nodejs
aliases:
  - "Polly Router Spec"
  - "polly-route"
status: superseded
bloomed: 2026-05-07
---

> ⚠️ **Status: Superseded.** This spec described the Phase 1–5 architecture. Phase 5's `stripForLocal()` approach was diagnosed as wrong on 2026-05-08. See [[polly-router-build-log-2026-05-07]] for the post-mortem and Phase 6 redesign plan. The new design is documented in the Boundary Redesign docs.

# Polly-Route — Intelligent Routing Proxy Spec

**Version:** 0.1 (original draft — historical reference only)
**Status:** Superseded by Boundary Redesign
**Repo:** `btrailor/Polly-Route`

---

## Problem

iblai-router and OpenRouter free tier have both failed as reliable routing layers. The result is near-total dependency on GitHub Copilot OAuth tokens — a scarce monthly resource. The goal is a routing proxy that makes Copilot the last resort, not the default.

---

## What It Is

A standalone Node.js HTTP proxy that:
- Exposes a single OpenAI-compatible `/v1/chat/completions` endpoint
- Registers in OpenClaw as a custom provider (`polly-router/auto`)
- Replaces all other provider config as the single routing seam
- Makes one intelligent dispatch decision per request and streams the response
- Falls back through a priority chain on any provider failure

From OpenClaw's perspective: one provider, always available.

---

## Design Principles

1. **Cheapest capable model wins.** Cost pressure is always on; frontier is last resort.
2. **Local is free. Use it first.** Ollama on Mac Studio gets first right of refusal.
3. **Vault signal beats prompt heuristics.** Strong QMD RAG confidence → local, regardless of surface complexity.
4. **Copilot is a scarce resource, not a default.** Route to it only when nothing else is adequate.
5. **Provider diversity over concentration.** Direct keys to Kimi, GLM, Qwen unlock capacity OpenRouter's shared pool can't deliver reliably.
6. **One seam.** All provider logic lives here. Agents have no provider opinions.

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

---

## Provider Mesh

### Tier 0 — Local (Ollama, free, private)

| Model | Size | Use |
|-------|------|-----|
| `qwen2.5-coder:32b` | 32B | MEDIUM code + reasoning |
| `qwen2.5:7b` | 7B | LIGHT general |
| `llama3.1:8b` | 8B | LIGHT fallback |
| `mistral:7b` | 7B | LIGHT, fast |

Already running on Mac Studio as of 2026-05-06.

### Tier 1 — Free/Generous Cloud (direct API, not via OpenRouter)

| Provider | Model(s) | Free Tier | Notes |
|----------|----------|-----------|-------|
| **Groq** | `llama-3.3-70b-versatile` | ~100 req/day | LPU — fastest cloud inference |
| **Cerebras** | `llama3.1-70b` | Generous | Groq backup |
| **Google AI Studio** | `gemini-2.5-flash` | 1500 req/day | 1M context |
| **Moonshot (Kimi)** | `kimi-k2` | Free + cheap paid | Strong reasoning |
| **Zhipu (GLM direct)** | `glm-4-flash` | Free tier | `open.bigmodel.cn/api/paas/v4` |
| **Qwen (Dashscope)** | `qwen-turbo`, `qwen-plus` | Free quota | `dashscope.aliyuncs.com/compatible-mode/v1` |
| **Mistral La Plateforme** | `mistral-small-latest` | Free tier | Structured JSON |

**Key insight:** Kimi, GLM, Qwen all expose OpenAI-compatible APIs. Direct keys give full rate limits. OpenRouter's access to these is throttled shared-pool access — not suitable as primary.

### Tier 2 — Paid Cloud (overflow/exotic)

| Provider | Use |
|----------|-----|
| OpenRouter | Exotic models, last paid resort |
| Anthropic direct | `claude-haiku-3.5` for high-throughput structured work |

### Tier 3 — GitHub Copilot OAuth (last resort)

- Endpoint: `https://api.githubcopilot.com` (not GitHub Models)
- Auth: Bearer token refreshed from `~/.config/github-copilot/apps.json`
- Models: `claude-sonnet-4.6`, `claude-haiku-4.5`, `gpt-4o`
- **Treat as scarce. Only when all other tiers fail or task genuinely requires frontier quality.**

---

## Routing Decision Logic

```
STEP 1 — Complexity classification (synchronous, heuristic only — no LLM call)
  LIGHT:  factual lookup, short generation, simple Q&A (score 1-3)
  MEDIUM: multi-step reasoning, code generation, summarization (score 4-7)
  HEAVY:  architecture, complex debugging, novel multi-file reasoning (score 8-10)

STEP 2 — Vault probe (QMD HTTP API port 8181, 500ms timeout, non-blocking on failure)
  DIRECT   (score ≥ 0.75, ≥2 results, ≥500 chars): vault has the answer
  ADJACENT (score 0.50–0.75): partial signal
  ABSENT   (score < 0.50): no vault signal

STEP 3 — Route decision matrix

  DIRECT + LIGHT    → Tier 0 (Ollama small)
  DIRECT + MEDIUM   → Tier 0 (Ollama 32b)
  DIRECT + HEAVY    → Tier 0 (Ollama 32b), escalate on failure
  ADJACENT + LIGHT  → Tier 1 (GLM flash / Mistral free) + vault context injected
  ADJACENT + MEDIUM → Tier 1 (Kimi / Groq 70b)
  ADJACENT + HEAVY  → Tier 1 (Kimi / Gemini) or Tier 2
  ABSENT + LIGHT    → Tier 1 (GLM / Groq / Mistral)
  ABSENT + MEDIUM   → Tier 1 (Kimi / Gemini / Groq)
  ABSENT + HEAVY    → Tier 2 → Tier 3 (Copilot last)

STEP 4 — Fallback chain
  On any provider error (429, 5xx, timeout): next in tier, then next tier.
  Log all failures. Never silently drop.
```

---

## Implementation Phases

### Phase 1 — Skeleton (working proxy, no intelligence)
- [ ] Node.js/TypeScript HTTP server on port 4200
- [ ] OpenAI-compatible `/v1/chat/completions` (streaming)
- [ ] `/v1/models` returning `[{ id: "auto" }]`
- [ ] Single hardcoded dispatch to Groq (proof of life)
- [ ] Register in OpenClaw as `models.providers.polly-router`
- [ ] Confirm traffic flows end-to-end

### Phase 2 — Provider adapters
- [ ] Base `ProviderAdapter` TypeScript interface
- [ ] Adapter: Ollama (local)
- [ ] Adapter: Groq
- [ ] Adapter: Google AI Studio (Gemini)
- [ ] Adapter: Moonshot (Kimi) — `https://api.moonshot.cn/v1`
- [ ] Adapter: Zhipu (GLM) — `https://open.bigmodel.cn/api/paas/v4`
- [ ] Adapter: Qwen / Dashscope — `https://dashscope.aliyuncs.com/compatible-mode/v1`
- [ ] Adapter: Mistral La Plateforme
- [ ] Adapter: GitHub Copilot OAuth (token refresh from `~/.config/github-copilot/`)
- [ ] Adapter: OpenRouter (overflow)
- [ ] Health probe per adapter

### Phase 3 — Routing intelligence
- [ ] Complexity classifier (synchronous heuristic)
- [ ] QMD vault probe (HTTP, 500ms timeout, graceful degradation)
- [ ] Route decision matrix (pure function, unit testable)
- [ ] Fallback chain executor

### Phase 4 — Config + observability
- [ ] `polly-router.config.json` — keys, model preferences, tier overrides
- [ ] Per-request logging: provider, fallback chain, vault score, complexity, latency, cost estimate
- [ ] LaunchAgent plist for auto-start on Mac Studio
- [ ] `/status` endpoint

---

## OpenClaw Registration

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

Set as default: `agents.defaults.model.primary: "polly-router/auto"`

---

## API Keys Needed

| Provider | Status | Where |
|----------|--------|-------|
| Groq | ⬜ Get now | console.groq.com |
| Google AI Studio | ⬜ Renew expired | aistudio.google.com/app/apikey |
| Moonshot (Kimi) | ⬜ Get now | platform.moonshot.cn |
| Zhipu (GLM) | ⬜ Get now | open.bigmodel.cn |
| Qwen (Dashscope) | ⬜ Get now | dashscope.aliyuncs.com |
| Mistral | ⬜ Get now | console.mistral.ai |
| GitHub Copilot OAuth | ✅ Present | `~/.config/github-copilot/apps.json` |
| OpenRouter | ✅ Configured | overflow only |
| Ollama | ✅ Running | local |

---

## Source Reference

Original routing logic ported from `btrailor/polly` (Python):
- `core/router_v2.py` — tier + fallback logic
- `core/providers/base.py` — adapter interface
- `core/polly.py` `_should_use_local_model()` — RAG routing gate
- `docs/RAG_ROUTING_ARCHITECTURE.md` — threshold values (validated Feb 1, 2026)

---

## Related Notes

- [[polly-openclaw-guide]] — provider strategy, iblai-router history, QMD setup
- [[polly-memory-architecture-hierarchical-retrieval-beyond-simple-vector-search]] — vault confidence scoring context
