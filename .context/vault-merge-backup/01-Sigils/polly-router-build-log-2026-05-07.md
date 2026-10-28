---
title: "Polly-Router — Build Log & Decisions (2026-05-07)"
created: 2026-05-07
updated: 2026-05-07
domain: sigils
stage: knowledge
tags:
  - polly
  - routing
  - infrastructure
  - llm-providers
  - build-log
  - decisions
aliases:
  - "Polly Router Build Log"
status: active
bloomed: 2026-05-07
---

# Polly-Router — Build Log & Decisions (2026-05-07)

Full build of `polly-router` completed in a single session. Four phases shipped and pushed to `github.com/btrailor/polly-router`.

---

## What Was Built

A standalone Node.js HTTP proxy that:
- Exposes a single OpenAI-compatible `/v1/chat/completions` endpoint on port 4200
- Is registered in OpenClaw as the `polly-router` custom provider
- Makes intelligent dispatch decisions per request using vault confidence + complexity
- Falls back through a priority chain on any provider failure
- Logs every request with provider, cost, vault signal, and token usage

**Stack:** Node.js (zero npm dependencies), LaunchAgent for auto-start, local git + GitHub.

---

## Phase 1 — Skeleton (proof of life)

**Decision:** Start with a single hardcoded Groq dispatch before building routing intelligence. Reason: establish the OpenClaw ↔ proxy ↔ provider pipeline works end-to-end before adding complexity.

**What shipped:**
- HTTP server on port 4200
- OpenAI-compatible `/v1/chat/completions` (streaming passthrough)
- `/v1/models` returning `[{ id: "auto" }]`
- `/status` health endpoint
- Registered in OpenClaw as `polly-router/auto` via `models.providers`
- `agents.defaults.model.primary` flipped from `iblai-router/auto` → `polly-router/auto`
- LaunchAgent installed at `~/Library/LaunchAgents/dev.polly.router.plist`

---

## Phase 2 — Provider Adapters

**Decision:** Node path for LaunchAgent must be absolute NVM path, not `/usr/local/bin/node` — LaunchAgent shell has no nvm in PATH. Fixed to `/Users/brettgershon/.nvm/versions/node/v22.22.2/bin/node`.

**Providers wired (all OpenAI-compatible adapters):**

| Provider | Base URL | Model | Key |
|---|---|---|---|
| Ollama | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` / `qwen2.5-coder:32b` | none (local) |
| Groq | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` | `gsk_BB…eLpR` |
| Cerebras | `https://api.cerebras.ai/v1` | `llama-3.3-70b` | `csk-rnj…` |
| Google AI Studio | `https://generativelanguage.googleapis.com/v1beta/openai` | `gemini-2.5-flash` | `AIzaSy…` |
| Mistral | `https://api.mistral.ai/v1` | `mistral-small-latest` | `l1LaPu…` |
| Copilot OAuth | `https://api.githubcopilot.com` | `claude-sonnet-4.6` | OAuth token refresh from `~/.config/github-copilot/apps.json` |
| OpenRouter | `https://openrouter.ai/api/v1` | `qwen/qwen3-235b-a22b:free` | existing key |

**Skipped providers:**
- **Moonshot (Kimi)** — requires Chinese phone verification, inaccessible
- **Zhipu (GLM)** — same regional friction
- **Qwen (Dashscope)** — not yet attempted (Alibaba Cloud)

**Complexity chains (Phase 2):**

| Complexity | Chain |
|---|---|
| LIGHT | Ollama 7b → Groq → Cerebras → Mistral → Google → Copilot |
| MEDIUM | Ollama 32b → Groq → Google → Cerebras → Mistral → Copilot |
| HEAVY | Copilot → Google → Ollama 32b → Groq |

**Decision:** Copilot OAuth is the correct integration path (not GitHub Models API). Endpoint is `https://api.githubcopilot.com`, token refreshed from stored OAuth token via `GET /copilot_internal/v2/token`.

---

## Phase 3 — QMD Vault Probe + Routing Intelligence

**Decision: `--no-rerank` for inline probe.** Full `qmd query` with reranking takes 2–3s (reranker model load + inference). `qmd query --no-rerank` runs in ~0.85s — sufficient for routing signal, acceptable accuracy loss.

**Decision: persistent QMD worker process.** Spawning a new `node qmd.js` per request was too slow (cold model load each time). Solution: a persistent child process that stays alive, receives JSON-line queries on stdin, returns results on stdout. Models stay loaded in memory.

**Decision: 2s race timeout.** Vault probe runs in parallel with routing. If it doesn't return within 2s, routing proceeds as ABSENT (never blocks the request). In practice warm probes return in <1s.

**Decision: QMD `--json` output is a raw array, not `{ results: [] }`.** The probe parser was looking for `data.results` — corrected to handle raw array output directly.

**Vault confidence thresholds (from `MODEL_ROUTING_SPEC.md`):**

| Score | Confidence | Meaning |
|---|---|---|
| ≥ 0.75 + ≥2 results + ≥300 chars | DIRECT | Vault has the answer |
| 0.50 – 0.74 | ADJACENT | Vault has partial signal |
| < 0.50 | ABSENT | No vault knowledge |

**Routing decision matrix:**

| Vault | Complexity | Route |
|---|---|---|
| DIRECT | any | Ollama local + vault context injected |
| ADJACENT | LIGHT | Groq/Cerebras/Mistral + vault context |
| ADJACENT | MEDIUM | Groq/Google + vault context |
| ADJACENT | HEAVY | Google/Groq + vault context |
| ABSENT | LIGHT | Groq → Cerebras → Mistral → Google |
| ABSENT | MEDIUM | Ollama 32b → Groq → Google → Cerebras |
| ABSENT | HEAVY | Copilot → Google → Ollama 32b → Groq |

**Vault context injection:** Top 3 vault chunks inserted as a system message before the first non-system message in the conversation.

**Confirmed working:** Query about polly router → `vault=DIRECT score=1.00` → `ollama/qwen2.5:7b` — reply opened with vault context. Copilot not touched.

---

## Phase 4 — Observability

**What shipped:**
- Cost table (USD per 1M tokens): Groq $0.59/$0.79, Cerebras $0.60, Ollama/Google/Mistral $0.00, Copilot flagged as `quota: true` (not cash)
- 200-entry ring buffer logging every request
- `/status` enriched with: `totalRequests`, `totalCostUsd`, `copilotCalls`, `vaultHits`, per-provider call count + cost
- `/log?limit=N` endpoint: last N requests reverse-chronological, with provider, complexity, vault signal, token counts, cost breakdown

---

## Security Decisions

- `config.json` (contains API keys) is gitignored in both `polly-router` and `iblai-router` repos
- `iblai-router/config.json` was previously tracked — untracked via `git rm --cached`; no keys were ever in git history
- `config.example.json` committed as safe reference template
- Keys stored only on disk in `~/.openclaw/workspace/polly-router/config.json`

---

## Infrastructure

| Item | Location |
|---|---|
| Server | `~/.openclaw/workspace/polly-router/server.js` |
| Config (keys) | `~/.openclaw/workspace/polly-router/config.json` (gitignored) |
| Config template | `~/.openclaw/workspace/polly-router/config.example.json` |
| LaunchAgent | `~/Library/LaunchAgents/dev.polly.router.plist` |
| Logs | `~/.openclaw/logs/polly-router.log` / `polly-router.err.log` |
| GitHub | `github.com/btrailor/polly-router` (private) |
| Port | 4200 |
| OpenClaw provider | `polly-router/auto` (set as `agents.defaults.model.primary`) |

---

## Phase 5 — Context Shim + Hot Model Swap (2026-05-08)

### Problem Diagnosed
OpenClaw agent system prompts are ~32k chars before any conversation begins (tool schemas ~21k + skills list ~4k + workspace files ~8k). This exceeded the context window of all local models, causing:
- Ollama 32b returning HTTP 500 on agent session requests
- Groq returning HTTP 413 (request too large) on free tier
- OpenClaw falling back to `github-copilot/claude-haiku-4.5` (first in fallback list)
- Gateway appearing to "die" — actually blocked on long Ollama inference

### nvm Migration (completed same session)
- Service plist updated from Homebrew OpenClaw → nvm-managed
- Confirmed: binary, node, plist all pointing to `/Users/brettgershon/.nvm/versions/node/v22.22.2/`
- Running version: `2026.5.7`
- `OLLAMA_KEEP_ALIVE=1h` added to Ollama LaunchAgent so models stay resident after first load

### Blockrun Provider Removed
- `blockrun` provider (registered at `http://127.0.0.1:8402/v1`) was polluting the model list in ClawTalk
- Removed from `openclaw.json` via node script + gateway restart

### Context Shim — `stripForLocal(body, vaultChunks)`
Polly-router now intercepts all requests destined for local models and rebuilds a minimal system prompt:
- **Keeps:** persona block (first ~3000 chars of system message — SOUL.md equivalent) + vault chunks
- **Strips:** tool JSON schemas, `<available_skills>` XML block, workspace file dumps (AGENTS.md, TOOLS.md, etc.), everything after `OPENCLAW_CACHE_BOUNDARY`
- **Result:** ~32k char system prompt → ~3-5k chars before local dispatch
- Cloud routes (Groq, Google, Copilot) receive full unmodified context as before

### Hot Model Swap — `selectLocalModel(strippedBody)`
Replaces hardcoded `qwen2.5:7b` / `qwen2.5-coder:32b` selection with dynamic sizing:

| Model | Context window | Role |
|---|---|---|
| `qwen2.5:7b` | 8k tokens (~28k chars) | LIGHT stripped prompts |
| `qwen2.5-coder:32b` | 32k tokens (~112k chars) | MEDIUM stripped prompts |
| `qwen2.5:72b` | 128k tokens (~480k chars) | HEAVY / large stripped prompts |

Stripped prompt measured → smallest model that fits selected automatically.

### Updated Routing Chains
- **DIRECT:** local (stripped, hot-swap) → Google → Groq → Cerebras → Copilot
- **ADJACENT LIGHT:** local (stripped) → Groq → Cerebras → Mistral → Google
- **ADJACENT MEDIUM:** Google → Groq → local (stripped) → Cerebras
- **ADJACENT HEAVY:** Google → Groq → Copilot
- **ABSENT LIGHT/MEDIUM:** Groq → Google → Cerebras → Mistral (no local — no vault signal)
- **ABSENT HEAVY:** Copilot → Google → Groq

### Timeout + Probe Fixes
- Ollama dispatch timeout: 15s → 60s (32b cold load)
- QMD vault probe race timeout: 2s → 5s (subprocess needs time to start)
- QMD subprocess inner timeout: 8s → 12s
- `OLLAMA_KEEP_ALIVE=1h` in Ollama LaunchAgent

### Hardware Reality
Brett is on **Mac Studio M4 Max, 64GB** — not waiting for May 28. `qwen2.5:72b` (47GB) pulled 2026-05-08.

### Observability Addition
Every request now logs:
```
context {"fullChars": N, "strippedChars": M, "localModel": "qwen2.5:7b"}
```

---

## Phase 5 Post-Mortem — Context Shim Failure (2026-05-08)

The Phase 5 `stripForLocal()` implementation was diagnosed as **architecturally wrong** and is being replaced.

### What failed
- `stripForLocal()` extracted SOUL/IDENTITY into local variables (lines 361–379) but then built the new system prompt with a hardcoded generic instruction (lines 384–395) — **the extraction code was dead**. Every local-routed request received "You are a helpful assistant" regardless of agent identity.
- The 20-tool orchestrator heuristic incorrectly blocked some agents from local routing.
- Every patch to the strip changed behavior for all agents simultaneously — untestable.
- Root cause: the router was doing config-layer work that OpenClaw already exposes natively.

### Diagnosis
OpenClaw exposes `agents.list[].systemPromptOverride`, `agents.list[].skills`, `agents.list[].contextLimits`, and `agents.list[].skillsLimits.maxSkillsPromptChars` — all of which make the router's stripping unnecessary. The correct architecture is:
- **OpenClaw** owns per-agent prompt composition, tool scoping, context budgeting
- **Polly-route** owns only: vault probe → complexity classification → provider chain selection → vault context injection → dispatch
- The router never modifies `body.messages`, `body.tools`, or `body.tool_choice`

---

## Phase 6 — Boundary Redesign (planned)

See companion documents:
- [[polly-route-boundary-redesign-proposal]]
- [[polly-route-boundary-redesign-design]]
- [[polly-route-boundary-redesign-tasks]]

### What gets deleted from `server.js`
- `stripForLocal()` — deleted entirely
- Orchestrator detection by tool count — deleted
- SOUL/IDENTITY extraction — deleted
- Hot model swap based on **stripped** char count — replaced with selection on unmodified request size
- QMD worker subprocess management — replaced with HTTP calls to `qmd mcp --http --daemon`

### What gets kept and improved
- Vault probe (via QMD HTTP daemon, not subprocess)
- Vault context injection as single appended system message (existing `injectVaultContext` — correct)
- Complexity classifier (regex on last user message)
- Multi-tier fallback chain by `(complexity × vaultSignal)`
- Multi-model Ollama selection by **unmodified** request size (7b → 32b → 72b)
- Cost logging and request log ring buffer

### Router honesty invariant (load-bearing test)
A regression test will assert: `body.messages` going into the router equals `body.messages` going out, modulo a single appended vault context system message. If anyone reintroduces a strip, the test fails.

### Migration plan (5 phases)
1. Reset to TypeScript skeleton, branch `server.js` to `legacy-shim`
2. Port providers, vault probe, classifier, routing matrix — no strip, no orchestrator detection
3. Register ollama-7b/32b/72b and polly-route as OpenClaw providers
4. Migrate each Polly agent to explicit `agents.list[]` declaration (model, tools, skills, context limits, prompt strategy)
5. Decommission legacy-shim once all agents stable

## Outstanding / Future Work

- [ ] Qwen (Dashscope) key — direct API, worth getting for Tier 1 diversity
- [ ] Cost dashboard UI (canvas embed)
- [ ] Learned thresholds — adjust DIRECT/ADJACENT boundaries from observed routing outcomes
- [ ] Pre-commit hook: sync `soul/*.md` → `openclaw.json` `systemPromptOverride` for Pattern 2 agents
- [ ] QMD daemon as LaunchAgent dependency before polly-route starts

## Related Notes

- [[polly-route-intelligent-routing-proxy-spec]] — original pre-build spec
- [[polly-openclaw-guide]] — provider strategy, iblai-router history, QMD setup
- [[polly-memory-architecture-hierarchical-retrieval-beyond-simple-vector-search]] — vault confidence scoring context
