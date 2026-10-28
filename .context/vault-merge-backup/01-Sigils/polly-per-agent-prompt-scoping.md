---

title: "Polly Per-Agent Prompt Scoping Defines Transitional Agent Classes for Pre-Contract-Translation Routing"
domain: sigils
stage: agent
tags: [polly, routing, agent-config, prompt-scoping, transitional, systemPromptOverride]
agent_tasks: [agent-configuration, prompt-scoping, local-routing-setup]
aliases: ["Polly Per-Agent Prompt Scoping", "Agent Class B Scoping", "Per-Agent Scoping"]
last_verified: 2026-09-02

---

# Polly Per-Agent Prompt Scoping Defines Transitional Agent Classes for Pre-Contract-Translation Routing

*During the transition before contract translation shipped, agents on local-routing paths required explicit prompt scoping (Class B) to prevent gateway event-loop blocks; the convention also established the `systemPromptOverride` vs. `agentDir/SOUL.md` distinction that became a hard constraint for subagent-capable agents.*

## When to Use

- Understanding why certain agents have tight `tools.allow` and `contextLimits` declarations.
- Configuring a new agent on a local-routing path before contract translation is deployed.
- Diagnosing why an agent with `systemPromptOverride` cannot receive subagent tasks.
- Understanding what changes for each agent class after contract translation ships.

## What This Is

A transitional convention for declaring agent prompt scope explicitly in `agents.list[]`. Applies during the period when polly-router's contract translation is not yet implemented. After contract translation ships, most agents follow the lighter pattern: identity-only `systemPromptOverride`, full tool/skill declarations, router handles reduction at dispatch time.

This convention exists because during the transition:
- polly-router does not yet strip tool schemas when routing local.
- Agents on `polly-route/auto` without scoping cause `session-resource-loader` to block the gateway event loop for 60+ seconds.
- The coach is the only agent currently on a local-routing path.

## Agent Classes

### Class A — Cloud-routed agents
All 59 non-coach agents. No action needed. When the boundary redesign ships and they migrate to `polly-router/auto` with local routing enabled, they need lightweight `systemPromptOverride` (identity only) added — but not Class B full scoping.

### Class B — Interactive local-routed agents (transitional)
Agents explicitly on `polly-route/auto` or direct `ollama-*` before contract translation ships. Required fields:

- `systemPromptOverride` — inline identity + role, target under 4KB
- `skills: []` — no skills enumeration unless explicitly needed
- `tools.allow` — explicit minimum list
- `contextLimits` — tight memory and tool-result budgets
- `skillsLimits.maxSkillsPromptChars: 0`
- `runTimeoutSeconds` — 30s tight conversational, 90s standard

The coach is the canonical example. Its scoping stays in place after contract translation ships because it is a tight-prompt agent by design regardless of routing.

### Class C — Non-interactive local-routed agents
Cron, batch, heartbeat agents on direct `ollama-*`. Blocking acceptable. Class B scoping optional but recommended for GPU memory efficiency.

## What Changes After Contract Translation Ships

| Concern | Class B (transitional) | Post-contract-translation |
|---------|----------------------|--------------------------|
| Tool schema reduction | Agent declares `tools.allow` minimal list | Router reduces at dispatch |
| Context compression | Agent declares `contextLimits` | Router compresses for local path |
| Skills exclusion | Agent declares `skills: []` | Router strips skills for local path |
| Identity | Agent declares `systemPromptOverride` | Same — identity stays agent-declared |
| Tool contract coherence | Agent ensures SOUL matches `tools.allow` | Router ensures SOUL matches reduced surface |

After transition, agents declare:
- `systemPromptOverride` — identity only
- `tools` — full cloud surface
- `skills` — full cloud skills
- `bootstrapExtras` — opt-in list of workspace files to inject

## Bootstrap Extras (Opt-In Environmental Context)

Agents that need environmental awareness (vault path, NAS layout, tool inventory) can opt in to additional workspace file injection via `bootstrapExtras`. This injects specific named files only, not the entire bootstrap chain.

**Default: empty.** Agents do not inherit environmental context unless they declare it.

The question for each agent: Does this agent's job legitimately require knowing where the vault lives, or can it do its job just as well without that knowledge? Most agents should answer "without."

**Measurement required before shipping:** Compare prep traces with and without injection on a Class B agent. If `session-resource-loader` delta is under 2 seconds, proceed. If larger, scope more narrowly. TOOLS.md costs attention budget on every turn, not just bytes at prep time.

## Critical Amendment: systemPromptOverride and Subagent Tasks

**`systemPromptOverride` must not be set on agents that will receive subagent tasks.**

When `systemPromptOverride` is present, OpenClaw skips subagent context assembly — including `## Your Role` (where the task lives). The agent receives the harness preamble saying "your task is in the system prompt under Your Role" but it is never injected. The agent cannot find its task.

**Rule:** If an agent will ever be spawned as a subagent via `sessions_spawn`, it must use `agentDir` + `SOUL.md` instead of `systemPromptOverride`. Setting `systemPromptOverride` makes the agent incapable of receiving subagent tasks.

**Agents not affected:** Interactive-only agents with no `agentDir` — these are never used as subagents. `systemPromptOverride` is appropriate for them.

## Constraints

- This convention is transitional. After contract translation ships, Class B scoping requirements become the router's job.
- Do not apply Class B scoping to cloud-routed agents — there is nothing to fix in those agents during the transition.
- `bootstrapExtras` is a proposed convention pending OpenClaw support verification.
- The audit script (`workspace/scripts/audit-agent-classes.py`) flags any agent on a local model without Class B scoping.
- 72b model is non-interactive only — Class C agents on 72b are acceptable because blocking is expected.

## Known Failure Modes

- **Agent on local-routing path blocks gateway for 60+ seconds** → Cause: no Class B scoping; `session-resource-loader` assembles full bootstrap chain → Fix: apply Class B scoping (identity-only `systemPromptOverride`, `tools.allow` minimal list, `skills: []`, tight `contextLimits`).
- **Subagent completes with `tokens: 0`, no task executed** → Cause: `systemPromptOverride` prevents `## Your Role` injection → Fix: remove `systemPromptOverride`, use `agentDir/SOUL.md` for subagent-capable agents.
- **Agent is blind to vault/filesystem** → Cause: `systemPromptOverride` replaces bootstrap chain, removing TOOLS.md → Fix: this is correct scoping for most agents; only add `bootstrapExtras` if vault access is load-bearing.
- **TOOLS.md injection slows local-routed agent** → Cause: session-resource-loader overhead → Fix: measure delta; if 5+ seconds, restrict to cloud-only agents or trim TOOLS.md.

## Related

- [[polly-router-boundary-redesign-proposal]]
- [[polly-router-boundary-redesign-design]]
- [[polly-router-boundary-redesign-lessons]]
- [[polly-agent-environmental-awareness]]