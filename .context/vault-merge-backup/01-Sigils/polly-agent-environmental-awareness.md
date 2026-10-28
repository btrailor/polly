---

title: "Polly Agent Environmental Awareness Establishes Opt-In Convention for Context Injection"
domain: sigils
stage: agent
tags: [polly, agents, context-injection, bootstrap, opt-in, vault, environmental-awareness]
agent_tasks: [agent-configuration, context-management, bootstrap-extras]
aliases: ["Polly Agent Environmental Awareness", "Opt-In Context Convention"]
last_verified: 2026-09-02

---

# Polly Agent Environmental Awareness Establishes Opt-In Convention for Context Injection

*Agents earn context by needing it; they do not inherit context by default — environmental awareness is added back selectively via opt-in `bootstrapExtras` declarations only when an agent's job genuinely depends on filesystem or vault knowledge.*

## When to Use

- Deciding whether an agent should receive TOOLS.md or other environmental context.
- Configuring vault-primary agents that need vault literacy in their SOUL.
- Diagnosing why an agent is "blind" to the vault or filesystem (this is often correct scoping, not a bug).
- Measuring the overhead of context injection before shipping.

## The Core Principle

Agents earn context by needing it. They do not inherit context by default.

When `systemPromptOverride` is set, the full bootstrap chain (including TOOLS.md, MEMORY.md, HEARTBEAT.md) is replaced by the SOUL. This is correct — the bootstrap chain caused 65-second session-resource-loader blocks for local-routed agents. The trade is intentional.

The consequence is that agents are environmental blind by default. Most should stay that way. An accountability coach that doesn't know about NAS SSH paths is correctly scoped. A scheduler that doesn't know about vault domains is correctly scoped. Blindness is not always a problem.

Environmental awareness is added back selectively, via opt-in `bootstrapExtras` declarations, only when an agent's job genuinely depends on it.

## The Decision Question

For each agent, ask: **Does this agent's job legitimately require knowing where the vault lives, or can it do its job just as well without that knowledge?**

Not: "could this agent theoretically benefit from knowing the vault path?"
Not: "would it be convenient if this agent had more context?"
But: "is vault/filesystem access load-bearing for this agent's core function?"

## Agent Categories

### Never needs TOOLS.md
Pure-conversation agents. Injecting TOOLS.md would consume attention budget on irrelevant infrastructure context every turn.
- Life team (coach, fitness, wellness, career, money, parenting, chef, travel, shopper)
- Reflection/reasoning (the-mirror, the-philosopher, the-contrarian)
- Pure writing (the-writer, copywriter, the-editor, narrative-arch)

### May need TOOLS.md (ops and coordination agents)
Agents that occasionally read/write files or coordinate work, but vault access is not their primary function. Candidates for `bootstrapExtras: ["TOOLS.md"]` after measurement.
- ops-coordinator, the-scheduler, team-lead, release-captain
- devops-engineer, infra-eng
- the-generalist, the-experimentalist

### Needs TOOLS.md (filesystem and vault adjacent)
Agents that routinely use `read`/`write` as part of their primary workflow.
- the-archivist, the-cartographer, the-researcher
- data-analyst, data-scientist
- the-janitor, the-ambient-agent

## Vault-Primary Agents: Literacy vs. Instructions

For agents whose job is fundamentally about the vault, TOOLS.md injection is not enough. These agents need vault literacy in their SOUL — not operational instructions, but identity-level understanding of what the vault is and their relationship to it.

**Instructions (wrong shape):** Config-file style. Breaks if the path changes. Doesn't tell the agent why the vault matters.

**Literacy (right shape):** Identity-level. The operational details are present but supporting context. If the path changes, the SOUL still works because the agent knows *what it is*, not just *where to look*.

## Measurement Before Shipping

Before adding `bootstrapExtras: ["TOOLS.md"]` to any agent, measure the overhead:

1. Send a test message to a Class B agent and note `session-resource-loader` time in the prep trace.
2. Add `bootstrapExtras: ["TOOLS.md"]` to that agent's config.
3. Restart gateway, send same message, note `session-resource-loader` time again.
4. If delta is under 2 seconds: proceed with opt-in rollout.
5. If delta is 5+ seconds: TOOLS.md injection is too heavy for local-routed agents; restrict to cloud-only agents or trim TOOLS.md first.

This measurement is required before any rollout.

## Declaration Format

```json
{
  "id": "the-archivist",
  "model": "polly-router/auto",
  "systemPromptOverride": "<vault-literate SOUL>",
  "bootstrapExtras": ["TOOLS.md"],
  "tools": { "profile": "coding" }
}
```

`bootstrapExtras` is a list of workspace file names relative to the agent's workspace root. Only files that exist are injected; missing files are silently skipped.

## Constraints

- `bootstrapExtras` is a proposed convention pending OpenClaw support verification. If it only supports global injection, the alternative is to inline relevant TOOLS.md sections directly into the SOUL for vault-primary agents.
- Default-on global injection is easy to ship and hard to rescind — this pattern appeared twice in the iteration history.
- The measurement step is required; session-resource-loader overhead varies by agent and must be quantified before rollout.
- No agents have opted in yet (as of the source date). Candidates pending measurement: the-archivist, the-cartographer, the-researcher.

## Known Failure Modes

- **Agent is blind to vault content** → Cause: `systemPromptOverride` replaces bootstrap chain, removing TOOLS.md → Fix: this is correct scoping for most agents; only add `bootstrapExtras` if vault access is load-bearing for the agent's core function.
- **TOOLS.md injection slows local-routed agents** → Cause: session-resource-loader overhead from additional bootstrap files → Fix: measure overhead first; if 5+ seconds, restrict to cloud-only agents or trim TOOLS.md.
- **Vault-primary agent has operational instructions but no identity understanding** → Cause: SOUL contains config-file-style path instructions → Fix: rewrite SOUL with vault literacy — identity-level understanding of what the vault is and the agent's role within it.
- **Global TOOLS.md injection harms all agents** → Cause: default-on behavior shipped without per-agent measurement → Fix: opt-in, empty by default, explicitly declared per agent.

## Related

- [[polly-per-agent-prompt-scoping]]
- [[polly-router-boundary-redesign-proposal]]
- [[polly-router-boundary-redesign-lessons]]