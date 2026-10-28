# Weekly Router Audit Report
**Date:** 2026-09-01 06:57 EDT
**Auditor:** Polly (main)

---

## 1. Provider Health Summary

| Provider | Endpoint | Status | Latency | Notes |
|----------|----------|--------|---------|-------|
| **ollamapro** | `https://ollama.com` | ✅ UP | ~3.3s | glm-5.2 responded; auth via stored API key profile |
| **openrouter** | `https://openrouter.ai/api/v1` | ✅ UP | ~1s | deepseek-chat-v3 returned "PONG"; deepseek-r1 responded (used tokens on reasoning) |
| **google** | `generativelanguage.googleapis.com` | ⚠️ DEGRADED | <1s | gemini-2.5-flash ✅ UP; **gemini-3.1-pro-preview ❌ 429 quota exhausted** (free tier limit=0) |
| **ollama-7b** | `localhost:11434` | ✅ UP | ~20s (cold load) | qwen2.5:7b returned "PONG" |
| **ollama-32b** | `localhost:11434` | ✅ UP | ~28s (cold load) | qwen2.5-coder:32b returned "PONG" |
| **ollama-72b** | `localhost:11434` | ✅ UP | ~67s (cold load) | qwen2.5:72b returned "PONG"; 47GB model, slow to load from disk |
| **polly-router** | `127.0.0.1:4200` | ✅ UP | <1s | Node process (pid 88178); `auto` model resolved to `gemini-2.5-flash` |
| **llamacpp-32b** | `127.0.0.1:4210` | ❌ DOWN | — | Connection refused (exit 7); no process listening on port 4210 |

### Auth Status

| Provider | Auth Method | Status |
|----------|-------------|--------|
| ollamapro | SQLite profile (`ollamapro:default`) | ✅ Valid |
| openrouter | SQLite profile + env (`OPENROUTER_API_KEY`) | ✅ Valid |
| google | Env (`GOOGLE_API_KEY`) | ✅ Valid (key works; quota issue is separate) |
| ollama (local) | No auth required | ✅ N/A |
| polly-router | SQLite profile (`polly-router:default`) | ✅ Valid |

---

## 2. Alias Resolution

| Alias | Resolves To | Status |
|-------|-------------|--------|
| `Polly Router` → `polly-router/auto` | Routed to `google/gemini-2.5-flash` | ✅ Working |
| `GLM 5.2 (Ollama Pro)` → `ollamapro/glm-5.2` | Direct provider | ✅ Working |
| `gemini` → `google/gemini-3.1-pro-preview` | Direct provider | ⚠️ Quota exhausted |
| `Gemini Flash (free tier)` → `google/gemini-2.5-flash` | Direct provider | ✅ Working |
| `DeepSeek V3 (cheap cloud)` → `openrouter/deepseek/deepseek-chat-v3-0324` | Direct provider | ✅ Working |
| `DeepSeek R1 (reasoning)` → `openrouter/deepseek/deepseek-r1` | Direct provider | ✅ Working |
| `Qwen 7B/32B/72B (Local)` → `ollama-*` providers | Direct provider | ✅ Working |

**Polly Router resolution:** The `polly-router/auto` alias is healthy. In the test probe, it routed a simple "PONG" request to `gemini-2.5-flash` (likely selected for speed/cost on a trivial prompt). The router process is a Node.js service on port 4200.

---

## 3. Fallback Chain

**Configured chain:** `ollamapro/glm-5.2` (default) → `ollamapro/gemma4:31b` → `google/gemini-2.5-flash` → `openrouter/deepseek/deepseek-chat-v3-0324`

| Position | Model | Reachable | Notes |
|----------|-------|-----------|-------|
| Default | `ollamapro/glm-5.2` | ✅ | Primary model for all sessions |
| Fallback #1 | `ollamapro/gemma4:31b` | ✅ | Same provider as default; would fail together if ollamapro is down |
| Fallback #2 | `google/gemini-2.5-flash` | ✅ | Different provider — good resilience |
| Fallback #3 | `openrouter/deepseek/deepseek-chat-v3-0324` | ✅ | Different provider — good resilience |

**Assessment:** The fallback chain has good provider diversity from position #2 onward. However, fallback #1 (`gemma4:31b`) shares the same provider (`ollamapro`) as the default model — if Ollama Pro has an outage, both the default and first fallback fail before reaching Google. Consider promoting `google/gemini-2.5-flash` to fallback #1 for better provider diversity.

---

## 4. Issues & Recommendations

### Active Issues

1. **`google/gemini-3.1-pro-preview` quota exhausted** — The `gemini` alias targets this model, but the free tier has a limit of 0 for `gemini-3.1-pro`. Any session using the `gemini` alias will fail. **Action:** Either upgrade the Google API plan or repoint the `gemini` alias to `google/gemini-2.5-flash` (which is working).

2. **`llamacpp-32b` provider is down** — Port 4210 has no listener. The `Qwen 32B (llama.cpp)` alias will fail if used. **Action:** Start the llama.cpp server, or remove this provider/alias if it's no longer needed (the `ollama-32b` provider serves the same model).

3. **No connected Ollama nodes** — `node_inference discover` returned zero nodes. The Node service LaunchAgent is installed but not loaded/stopped. This doesn't affect local Ollama (which works via localhost:11434), but means remote node inference is unavailable.

4. **Fallback #1 shares provider with default** — `ollamapro/gemma4:31b` and `ollamapro/glm-5.2` are both on Ollama Pro. A single Ollama Pro outage takes out two positions in the chain.

### Recommendations

1. Repoint `gemini` alias to `google/gemini-2.5-flash` or upgrade Google API quota.
2. Start llama.cpp server or remove the `llamacpp-32b` provider config.
3. Consider reordering fallbacks: `google/gemini-2.5-flash` as #1, `ollamapro/gemma4:31b` as #2, `openrouter/deepseek-v3` as #3.
4. Load the Node service if remote inference is needed: `launchctl load ~/Library/LaunchAgents/com.openclaw.node.plist`.

---

## 5. Model Inventory (Configured)

| Provider | Model | Context | Tags |
|----------|-------|---------|------|
| ollamapro | glm-5.2 | 300k/999k | default |
| ollamapro | gemma4:31b | 131k | fallback#1 |
| ollamapro | kimi-k2.7-code | 200k/262k | — |
| ollamapro | minimax-m3 | 131k | — |
| ollamapro | nemotron-3-super | 131k | — |
| openrouter | deepseek-chat-v3-0324 | 64k | fallback#3 |
| openrouter | deepseek-r1 | 64k | — |
| google | gemini-2.5-flash | 1049k | fallback#2 |
| google | gemini-3.1-pro-preview | 1049k | ⚠️ quota exhausted |
| polly-router | auto | 128k | — |
| ollama-7b | qwen2.5:7b | 33k | — |
| ollama-32b | qwen2.5-coder:32b | 33k | — |
| ollama-72b | qwen2.5:72b | 33k | — |
| llamacpp-32b | qwen2.5-coder:32b | 33k | ❌ down |

---

*Audit complete. Report text only — not delivered to Telegram.*