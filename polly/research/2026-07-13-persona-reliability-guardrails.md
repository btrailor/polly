# Persona Reliability Feedback Loop — Gateway-Misconfiguration Guardrails

Date: 2026-07-13
Card: R3-F.1 / R3-F

## 1. Problem statement

The requested persona reliability loop logs local model failures and biases future routing toward cloud for any persona+task-type pair whose 7-day local success rate falls below 60%. Without guardrails this creates a dangerous positive feedback loop:

1. Ollama is mis-configured (wrong `num_ctx`, `OLLAMA_CONTEXT_LENGTH` default 4k, proxy 502, timeout, model unloaded, queue full).
2. Local calls fail or return garbage.
3. Reliability logger marks persona+task-type as low success.
4. Router permanently biases that combo to cloud.
5. Local model never gets another chance, even after the misconfiguration is fixed.

Result: **progressive autonomy stalls**; the system pigeonholes itself into cloud.

## 2. Goal

Only count a local failure toward the reliability penalty when the failure is attributable to **model/task capability**, not to **gateway/server configuration** that could be tuned.

## 3. Taxonomy of local failure causes

### 3.1 Gateway / server-side (must **not** penalise reliability)

| Failure | Typical signal | Correctable without changing the model |
|---|---|---|
| Model not loaded / just pulled / missing | 404 or empty `/api/tags` | Yes (`ollama pull`, preload) |
| Ollama server unreachable | ECONNREFUSED, ENOTFOUND, timeout on `/api/tags` | Yes (start server, fix host) |
| Proxy 502/504 | status 502/504, HTML body | Yes (unset `HTTP_PROXY`, use `127.0.0.1`) |
| Context truncation / silent context overflow | `num_ctx` too low, response incoherent but HTTP 200 | Yes (`num_ctx`, `OLLAMA_CONTEXT_LENGTH`) |
| Request too large for configured model | 413 or generation aborts | Yes (pick larger local model, raise context) |
| Timeout under load | status 504, socket timeout | Yes (`OLLAMA_NUM_PARALLEL`, `OLLAMA_MAX_QUEUE`, keep-alive, hardware) |
| Model offloaded to CPU / exhausted VRAM | very slow, timeout, `ollama ps` shows CPU | Yes (keep_alive, fewer loaded models, quantise) |
| Ollama queue full | 503 | Yes (`OLLAMA_MAX_QUEUE`, load shedding) |
| Client/gateway version mismatch | HTTP/2 issues, malformed JSON | Yes (force HTTP/1.1, update Ollama) |

### 3.2 Model / task capability (may penalise reliability)

| Failure | Typical signal | Correctable only by better model / procedure |
|---|---|---|
| Repeatedly fails to follow tool schema | 200 but invalid tool_calls, JSON parse fail after config fixed | Yes — with stronger model or skill |
| Hallucinates on a known procedure despite skill context | 200 but wrong action / wrong parameters | Yes — with stronger model or better skill |
| Cannot complete heavy reasoning within token budget | 200 but truncated or incomplete, larger local also fails | Yes — needs heavier local or cloud |
| Safety refusals for legitimate persona task | 200 with refusal text | Yes — tune system prompt / model |

### 3.3 Ambiguous

- **200 with incoherent output**: must first rule out context truncation and prompt/system issues before blaming the model.
- **Repeated timeout on a specific long task**: may be a capability gap if the task genuinely needs long generation and the local hardware cannot satisfy it within reasonable latency.

## 4. Proposed guardrail architecture

### 4.1 Required preconditions before reliability feedback is active

The persona reliability adjuster must be disabled unless a runtime readiness check passes. Each check is logged; missing any one causes the feedback loop to remain in **pass-through mode** (record, but do not bias).

| Check | How | Gate |
|---|---|---|
| A. Ollama server reachable | `GET /api/tags` returns 200 within 1500ms | Server must be up |
| B. Configured models exist in Ollama | `/api/tags` list includes every model in `config.ollama.models[].id` | No phantom model configs |
| C. Context length is adequate for router complexity classes | Runtime probe: model's effective `num_ctx` (from `/api/show`) ≥ a configured minimum per weight class | Truncation guard |
| D. `num_ctx` matches or exceeds the largest expected dispatch | Router estimates chars per request; effective `num_ctx` ≥ required tokens for the configured max context class | Request-fit guard |
| E. Gateway/proxy sanity | No proxy env var interfering with Ollama localhost; base URL resolves | Avoid 502/504 loops |
| F. Synthetic local capability probe | Each configured model returns a coherent completion for a tiny probe prompt | End-to-end model health |

Minimum defaults for check C (configurable in `polly-router.config.json`):

| Weight class | Minimum effective `num_ctx` |
|---|---|
| light | 4096 |
| medium | 8192 |
| heavy | 32768 |

These are intentionally conservative; the architecture doc §8 suggested 64k for agents/coding tools, so the operator can raise them. Check F is new: a lightweight `/v1/chat/completions` call with `max_tokens: 10` proves that the model is not only present but actually generating.

### 4.2 Failure classification at dispatch time

When a local (`ollama/*`) chain entry fails, classify the error **before** logging to `persona-reliability.jsonl`.

```text
config_error   → log to a separate diagnostic stream, do not count as failure
model_error    → log to persona-reliability.jsonl with success=false
timeout_error  → if context/hardware check passed, count as failure; else config_error
ambiguous      → count as failure but flag for review
```

Classification rules:

| Provider response / exception | Class | Rationale |
|---|---|---|
| HTTP 404 from Ollama | `config_error` | Model missing or wrong base URL |
| HTTP 502/504 / HTML body | `config_error` | Proxy / gateway misconfiguration |
| TCP ECONNREFUSED / ENOTFOUND / timeout on connect | `config_error` | Server not reachable |
| HTTP 503 from Ollama | `config_error` | Queue full / overloaded server |
| HTTP 400 with "context length" / "too many tokens" | `config_error` | Configured context too small |
| Socket timeout after 120s, context check passes | `model_error` | Likely task too heavy for hardware |
| 200 but output is unparseable / wrong tool schema after context check passes | `model_error` | Model capability gap |
| 200 but output is gibberish / repetitive | `ambiguous` | Could be context or model; flag for review |

### 4.3 Retry-with-config-correction (implemented as helper, optional at dispatch)

For some config errors the router can self-heal one request before falling back:

- If the model is not loaded, send a lightweight preload ping to `/api/chat` with `keep_alive: -1`, then retry the original request once.
- If context appears too small, resubmit with `options.num_ctx` set to the configured minimum for the weight class, then retry once.

`src/reliabilityGuard.ts` exposes `retryWithTunedConfig(config, failureClass, attempt)`. It only retries when `failureClass === 'config_error'` and only after refreshing diagnostics. If the retried local call succeeds, the original failure is logged as `config_error` (not counted). If the retry still fails, it remains `config_error` and is **not** counted against reliability. This helper is available for future dispatch integration but is not wired into the hot path in this card, keeping the spec phase separate from the feedback-loop activation.

### 4.4 Reliability bias policy

Only when all gate checks (§4.1) pass and the failure is classified as `model_error` does the router:

1. Append `{persona, task_type, provider, success, ts}` to `persona-reliability.jsonl`.
2. When deciding the frontier target, read the last 7 days of `model_error` entries for the current `(persona, task_type)`.
3. If `local_success_rate < 60%` and `n >= 3` attempts, apply a cloud bias.

The bias is a **soft nudge**, not a hard override:

- If the coverage matrix says `LOCAL` or `LOCAL+CTX`, downgrade one step only when reliability is poor.
- If the matrix already says `CLOUD`, no change.
- Never upgrade a `CLOUD` cell to local because of good reliability.

This preserves the frontier gate's primary role and prevents the reliability loop from overwhelming knowledge coverage.

### 4.5 Anti-pigeonhole decay

Even with guardrails, reliability scores can become stale. Mitigations:

- 30-day garbage collection of all reliability records (already in acceptance criteria).
- Exponential decay: older entries weighted less in the 7-day window.
- Periodic **re-probe**: when a (persona, task_type) has been cloud-biased for N days, deliberately retry local on a LIGHT or low-risk request and log the result, so recovery is measured.

## 5. Implementation plan

### 5.1 New files

- `src/reliability.ts` — append-only JSONL logger, GC, 7-day window aggregation, cloud-bias score.
- `src/ollamaDiagnostics.ts` — runtime readiness checks A–E, failure classifier, and synthetic local capability probe.
- `src/reliabilityGuard.ts` — combines diagnostics + classifier to decide whether reliability feedback is active and whether a given failure is countable; also exposes `retryWithTunedConfig` for future use.

### 5.2 Updated files

- `src/config.ts` — add optional `reliability` section:
  - `enabled: boolean` (default `false`)
  - `windowDays: number` (default `7`)
  - `minSuccessRate: number` (default `0.6`)
  - `minAttempts: number` (default `3`)
  - `gcDays: number` (default `30`)
  - (min context per weight class is currently hardcoded in `ollamaDiagnostics.ts` and can be moved to config in the implementation phase)
- `src/server.ts` — run readiness check at startup; log result in `/status`; classify local HTTP 4xx/5xx and local exceptions before logging reliability.
- `src/router.ts` — already calls `adjustTargetByReliability()`; the bias now only activates when the guard is healthy and only reads `model_error` entries.

### 5.3 Acceptance criteria updated

- `persona-reliability.jsonl` logs `{persona, task_type, provider, success, ts, failure_class}` where `failure_class` is one of `config_error`, `model_error`, `ambiguous`.
- `router.ts` only reads `model_error` entries from the last 7d.
- Cloud bias applied only if local `model_error` success rate < 60% over ≥ 3 attempts AND all readiness checks pass.
- Reliability data garbage-collected after 30 days.
- `/status` returns `reliability: { enabled, active, diagnostics }`.
- No cloud bias is applied when `reliability.enabled` is `false` or diagnostics are not `ok`.

## 6. What remains after this design

1. ~~Implement `ollamaDiagnostics.ts` and `reliabilityGuard.ts`.~~ Done.
2. ~~Implement `reliability.ts` logger.~~ Done.
3. ~~Wire into `server.ts` and `router.ts`.~~ Partially done: server.ts classifies local failures and exposes `/status`; router.ts already applies the bias. Full activation of the feedback loop is gated on `reliability.enabled = true`.
4. Add tests for each failure class and bias condition.
5. Add operator-facing documentation in `polly-router/README.md`.
6. Run full test suite and production dry-run before enabling `reliability.enabled`.

## 7. Checklist before enabling the feedback loop

- [ ] Ollama `/api/tags` reachable and returns 200.
- [ ] Every configured local model id exists in `/api/tags`.
- [ ] Effective `num_ctx` for each model meets the minimum for its weight class.
- [ ] Router estimated max context fits within effective `num_ctx`.
- [ ] No proxy env vars interfering with Ollama base URL.
- [ ] Synthetic capability probe succeeds end-to-end for each configured local model.
- [ ] `reliability.enabled` explicitly set to `true` in `polly-router.config.json`.
- [ ] `reliability.minAttempts` and `reliability.minSuccessRate` reviewed for the persona mix.
- [ ] Dry-run: send a local-routed request, verify `/status` shows `reliability.active: true`, and confirm no unintended cloud bias.
