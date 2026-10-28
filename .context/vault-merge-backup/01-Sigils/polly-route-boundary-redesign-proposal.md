---
title: "Polly-Route Boundary Redesign — Proposal"
created: 2026-05-08
updated: 2026-05-09
domain: sigils
stage: knowledge
tags:
  - polly
  - routing
  - infrastructure
  - redesign
aliases:
  - "Polly Route Redesign Proposal"
status: active
bloomed: 2026-05-08
---

# Polly-Route Boundary Redesign — Proposal

**Status:** Active — updated 2026-05-09
**Repo:** [btrailor/Polly-Route](https://github.com/btrailor/Polly-Route)
**Companion docs:** [[polly-route-boundary-redesign-design]], [[polly-route-boundary-redesign-tasks]], [[polly-route-coach-failure-fix]], [[polly-local-model-fix]], [[polly-per-agent-prompt-scoping]]

---

## Summary

Polly-router is the routing layer for all 60 agents. Every agent's `model` field is `polly-router/auto`. Per-request, the router decides local vs. cloud based on vault relevance and complexity. When routing local, the router performs **contract translation** — strips tool schemas, compresses context, rewrites the tool contract so the local model knows exactly what it can call. When routing cloud, the router passes through faithfully.

**Agent identity:** Agents that will be used as subagents must declare identity via `SOUL.md` in `agentDir` — NOT via `systemPromptOverride`. This is a hard constraint: `systemPromptOverride` prevents OpenClaw from injecting subagent context (`## Session Context`, `## Runtime`, `## Your Role`) into the system prompt. Agents with `systemPromptOverride` cannot receive tasks as subagents. See [[subagent-task-injection-finding]] for the full diagnostic.

This replaces the previous framing ("move everything to OpenClaw config, router is pass-through") which was too absolute, and the iteration 2 framing ("polly-route works around OpenClaw timeout bugs") which was based on stale issue tracker data. See [[polly-route-boundary-redesign-lessons]] for the full arc.

---

## The Intended Architecture

```
Every agent (subagent-capable):
  model: polly-router/auto
  agentDir: <path to agent directory with SOUL.md>   ← identity lives here
  tools: <full capability declaration — what I can call on cloud>
  skills: <full skill declaration>

Every agent (interactive-only, no subagent delegation):
  model: polly-router/auto
  systemPromptOverride: <lightweight identity — who I am, what I do, ~1-2KB>
  tools: <full capability declaration — what I can call on cloud>
  skills: <full skill declaration>

At request time, polly-router:
  1. Vault probe (QMD) → relevance score
  2. Complexity classification → LIGHT / MEDIUM / HEAVY
  3. Routing decision → local or cloud
  4. If local:
       Contract translation (see below)
       → local model (7b or 32b)
  5. If cloud:
       Pass-through (vault context appended, nothing else modified)
       → frontier model (Sonnet, Gemini, etc.)
```

---

## What "Contract Translation" Means

When the router decides to send a request to a local model, it cannot silently drop tool schemas. The model receives a different contract than the agent declared. That contract must be coherent — the model must know exactly what it can and cannot call, and the system prompt must not promise capabilities the model can't see.

Contract translation is:

1. **Strip tool schemas** — remove schemas for tools the local model cannot reliably call in a short window
2. **Declare the reduced surface** — rewrite the tools-available section of the system prompt to name only the tools whose schemas were preserved
3. **Strip references** — remove SOUL/system prompt references to capabilities not in the reduced surface
4. **Compress context** — trim conversation history, tool results, and memory excerpts to fit small-model windows (8K–32K tokens)
5. **Preserve identity** — SOUL/IDENTITY passes through intact; the model must know who it is

This is not compression. It is a designed rewrite of the agent's contract with the model. It requires explicit invariants (see design.md) and regression tests. Doing it silently or ad-hoc is what caused the failures in the current `stripForLocal()`.

### Why the current strip is broken

`server.js::stripForLocal()` (lines 361–395) extracts SOUL/IDENTITY into local variables, then builds a new system prompt with a hardcoded generic instruction and **never references those variables**. Every local-routed request receives "You are a helpful assistant" regardless of agent. The contract translation happens, but incoherently — identity is stripped, tool references in the SOUL still reference tools whose schemas were also stripped, and the model has no grounded understanding of what it can do.

---

## What Changes From Prior Framing

### vs. Iteration 1 ("router should not transform requests")
That was too absolute. The router should transform requests when routing local — that is its job. What was wrong was uncontrolled transformation without invariants. The right rule: designed transformation, with explicit invariants, tested against regression.

### vs. Iteration 2 ("polly-route works around OpenClaw timeout bugs")
That was based on stale issue tracker data. The bugs cited (#43946/#44936/#60636) were either resolved or misread. The actual gateway-blocking cause (session-resource-loader blocking the event loop during session prep) was unrelated to those bugs. polly-route is the routing layer because it is the right architecture, not because it compensates for platform failures.

### vs. Iteration 6 ("per-agent scoping is the fix")
Per-agent scoping (Class B) solved the immediate coach problem and is the right transitional pattern. But it is not the end state. In the intended architecture, agents don't need to pre-declare tight context budgets — the router handles context reduction at dispatch time. Per-agent scoping becomes lighter: just identity, not full surface management.

---

## Current State vs. Intended State

| | Current | Intended |
|---|---|---|
| Routing layer | 40 agents → `polly-router/auto`, 20 → `github-copilot/claude-sonnet-4.6` (deliberate) | All 60 → `polly-router/auto` |
| Contract translation | ✅ Implemented in `src/contractTranslation.ts`, 64 tests passing | Designed, with invariants, tested |
| Agent config | 16 agents: `agentDir` + `SOUL.md` (subagent-capable). 44 agents: `systemPromptOverride` (interactive-only). All: `skills: []` | Subagent-capable agents: `agentDir` + `SOUL.md`. Interactive-only: `systemPromptOverride`. |
| Identity on local | ✅ Preserved via contract translation identity invariant (I3) | Preserved from SOUL.md or systemPromptOverride depending on agent class |
| Subagent task injection | ⚠️ Broken for agents with `systemPromptOverride` — task never reaches model. Fixed for agents with `agentDir` only. | All subagent-capable agents use `agentDir`. No `systemPromptOverride` on subagent agents. |
| Tool contract on local | ✅ Reduced surface declared, removed tools explicitly disclaimed in prompt | Reduced surface declared explicitly, SOUL references match |
| `runTimeoutSeconds` | `subagents.runTimeoutSeconds: 90` in defaults; no per-agent overrides set | Per-agent overrides for coach (30s), main (180s), cron (300–900s) |
| QMD routing | ✅ Fixed 2026-05-09: `minScore: 0.89` filter, thresholds DIRECT≥0.92/ADJACENT≥0.89 | Accurate vault routing |
| Tool call format | ✅ Fixed 2026-05-09: Ollama forced `stream:false`, SSE delta preserves `tool_calls` | Structured tool_calls returned correctly |

---

## What the Router Does

### Keeps
- Vault probe (QMD HTTP daemon)
- Vault context injection (single appended system message — the only modification in cloud path)
- Complexity classification
- Multi-tier fallback chain by `(complexity × vaultSignal)`
- Multi-model Ollama selection by unmodified request size (7b → 32b; 72b non-interactive only)
- Cost logging and request log ring buffer

### Adds (contract translation, new)
- Tool schema reduction when routing local
- System prompt rewrite to declare reduced tool surface
- SOUL reference stripping for unavailable tools
- Context compression (history, tool results, memory excerpts)

### Removes (from current broken state)
- `stripForLocal()` as currently implemented — replaced with designed contract translation
- Orchestrator detection by tool count — removed
- Hot model swap based on stripped char count — replaced with selection on unmodified size

---

## What Agents Declare

Agents in `agents.list[]` fall into two classes:

**Subagent-capable agents** (16 agents — those with `agentDir`):
```json
{
  "id": "<agent-id>",
  "model": "polly-router/auto",
  "agentDir": "/path/to/agents/<agent-id>/agent",
  "tools": { "profile": "<capability profile for cloud routing>" },
  "skills": []
}
```
Identity lives in `agentDir/SOUL.md`. No `systemPromptOverride`. This is required for subagent task injection to work — OpenClaw only injects `## Your Role` (the task) when `systemPromptOverride` is absent.

**Interactive-only agents** (44 agents — no agentDir):
```json
{
  "id": "<agent-id>",
  "model": "polly-router/auto",
  "systemPromptOverride": "<identity — who I am, ~1-2KB, no tool docs>",
  "tools": { "profile": "<capability profile for cloud routing>" },
  "skills": []
}
```
These agents cannot receive tasks as subagents. If they need subagent capability, an `agentDir` must be created.

Note: `tools` and `skills` declare the full cloud surface. The router reduces at dispatch for local. Agents do not pre-declare a "local surface" — that is the router's job.

Exception: agents that are exclusively non-interactive (cron, batch) may declare `ollama-72b` directly.

---

## Migration Sequence

**Migration status as of 2026-05-09:**
- ✅ 40 agents on `polly-router/auto` (migration happened during build work)
- ✅ 20 agents deliberately on `github-copilot/claude-sonnet-4.6` (code-architect, frontend-dev, backend-arch, security-audit, infra-eng, the-strategist, the-researcher, the-contrarian, systems-thinker, the-philosopher, the-writer, narrative-arch, ceo, engineering-manager, code-reviewer, ai-expert, devops-engineer, product-thinker, data-scientist + 1 more)
- ✅ Contract translation implemented and tested before migration
- ✅ `subagents.runTimeoutSeconds: 90` set in defaults
- ⚠️ Per-agent `runTimeoutSeconds` overrides not set (main=180s, coach=30s, cron=300–900s still pending)
- ✅ Cartographer `systemPromptOverride` removed — subagent task injection now works
- ✅ Cartographer end-to-end validated 2026-05-09: task received → polly-router → qwen2.5-coder:32b (local) → vault file read → result returned. Gateway stayed responsive.

**Remaining sequence:**
1. Validate cartographer works end-to-end (tool calls, no gateway block)
2. Set per-agent `runTimeoutSeconds` overrides for main/coach/cron agents
3. After 2 weeks stable: decommission legacy-shim

---

## Success Criteria

- All 60 agents route through `polly-router/auto`
- Contract translation invariants pass on every CI push
- Local-routed request: `body.messages[system].content` names exactly the tools whose schemas are present
- Local-routed request: `body.tools` contains exactly and only the schemas named in the system prompt
- Cloud-routed request: `body.messages` in = `body.messages` out modulo single vault context append
- Identity preserved on all local-routed requests (SOUL present, not overwritten)
- No agent can block the gateway indefinitely
- Gateway stays responsive during any local model call
- Router code under 500 lines (contract translation adds legitimate complexity)

---

## Related

- [[polly-route-boundary-redesign-design]] — invariants and detailed design
- [[polly-route-boundary-redesign-tasks]] — task phases
- [[polly-route-boundary-redesign-lessons]] — iteration history
- [[polly-local-model-fix]] — operations fixes (separate from architecture)
- [[polly-per-agent-prompt-scoping]] — transitional convention
- [[polly-router-build-log-2026-05-07]] — build history
- [[subagent-task-injection-finding]] — root cause analysis of systemPromptOverride breaking subagent task delivery

---

## ✅ End-to-End Validation — 2026-05-09

The cartographer successfully completed a vault search as a subagent via polly-router. Confirmed working:

1. **Task injection** — `systemPromptOverride` removed; OpenClaw injected task correctly via `## Your Role`
2. **Vault probe** — task text extracted from `## Your Role`, scored DIRECT 0.93
3. **Local routing** — dispatched to `ollama/qwen2.5-coder:32b`
4. **Contract translation** — tools reduced, identity preserved, runtime boilerplate stripped
5. **Tool execution** — `read` on vault file executed correctly
6. **Result** — "Polly-Route Boundary Redesign — Design: details contract translation design for local model routing"
7. **Gateway** — stayed responsive throughout (no lockup)

Runtime: 49s. Gateway response times remained <200ms during inference.

This is the milestone that validates the full polly-router architecture end-to-end.
