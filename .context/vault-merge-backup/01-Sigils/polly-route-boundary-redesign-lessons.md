---
title: "Polly Route — Iteration Lessons"
created: 2026-05-08
updated: 2026-05-08
domain: sigils
stage: knowledge
tags:
  - polly
  - routing
  - infrastructure
  - retrospective
status: active
bloomed: 2026-05-08
---

# Polly Route — Iteration Lessons

**Period:** May 2026
**Iterations:** 7
**Outcome:** Coach working. Architecture clarified. Contract translation identified as the load-bearing next step.

---

## The Arc

### Iteration 1 — "Move everything to OpenClaw config"

**Trigger:** Coach failing. `stripForLocal()` deleting agent identity.

**Diagnosis:** polly-route is transforming requests OpenClaw config already handles. Move per-agent scoping to `agents.list[]`. Reduce router to honest pass-through.

**What was right:** The architectural direction. `agents.list[]` is the right layer for per-agent config. The strip producing "helpful assistant" for every agent is clearly broken.

**What was wrong:** "Router should not transform requests" was too absolute. The router should transform when routing local — that is part of its job. The problem was uncontrolled transformation, not transformation itself. Conflated the two.

---

### Iteration 2 — "polly-route works around OpenClaw timeout bugs"

**Trigger:** Phase 0 attempt with direct `ollama-7b` blocked gateway for 8.7s. Searched issue tracker, found #43946/#44936/#60636.

**Diagnosis:** OpenClaw cannot reliably abort hung local providers. polly-route's 120s abort and fallback chain are the workaround. Interactive agents must route through polly-route.

**What was right:** Empirical finding that 72b cold-load starved 7b. Recommendation to set `runTimeoutSeconds` everywhere. Interactive vs. non-interactive distinction.

**What was wrong:** Issue tracker reasoning without checking whether bugs were resolved in the running version. #43946's request had been implemented — `provider.timeoutSeconds` was a working knob. Spec added "load-bearing polly-route" for a reason that wasn't true.

**Pattern:** Issue trackers are timeless; platform docs are versioned. When reasoning from open issues, read the current docs for that feature first.

---

### Iteration 3 — "Use native Ollama and keep_alive"

**Trigger:** Reading OpenClaw provider docs more carefully. Found `provider.timeoutSeconds`, `params.keep_alive`, native `api: "ollama"`.

**Diagnosis:** OpenClaw has timeout primitives we said it didn't. Real bugs are in `openai-completions` mode. Native Ollama doesn't have those bugs.

**What was right:** Recognizing the spec was reasoning from outdated platform knowledge.

**What was missing:** Still no model of why gateway blocks when local models are slow. Even a "use native Ollama" fix wouldn't have caught the slug generator hook.

---

### Iteration 4 — The Reddit post (five knobs)

**Trigger:** Community post from someone who debugged the same class of problem.

**Diagnosis:** Five discrete root causes — slug generator hook, 38K prompt prefill time, 60s idle timeout, Ollama serial processing, thinking mode latency.

**What was right:** Moved from architectural reasoning to operational diagnosis. Fixed actual failure modes.

**What was missing:** Fix 2 (bootstrap strip) was still framed as a global knob. The per-agent vs. global distinction wasn't sharp yet.

---

### Iteration 5 — "Drop Fix 2, accept the physics"

**Trigger:** Fix 2 (`skipBootstrap: true` globally) stripped identity from all agents.

**Diagnosis:** Local model first-token latency is physics. Apply four safe fixes, skip Fix 2, accept the latency.

**What was right:** Global bootstrap stripping is the wrong shape. Per-agent scoping is the right layer.

**What was wrong:** "Physics" framing was too defeatist. The slow part wasn't the model's first token — it was OpenClaw's session preparation, which is configurable. Per-agent scoping could fix it; "accept the physics" couldn't.

---

### Iteration 6 — "session-resource-loader is the block"

**Trigger:** Brett pulled gateway log timeline. Prep trace showed `session-resource-loader: 64799ms`. The model call hadn't started.

**Diagnosis:** OpenClaw spends 65 seconds synchronously assembling session context before any model call. That blocks the event loop. Per-agent scoping (Class B) cuts this to seconds.

**What this revealed:** The slow part was session preparation, not model prefill. Per-agent scoping targets the right thing. Coach config was already correct; it just hadn't been tested with current gateway state.

**What was premature:** Claiming "polly-route calling Ollama synchronously inside the gateway process" — wrong. polly-route is already a separate process on :4200. The event loop block was OpenClaw's own session loader.

---

### Iteration 7 — "Contract translation, not compression" (this iteration)

**Trigger:** Brett observed coach working but raised architectural concern: all 59 agents are on cloud, only coach on polly-route. That's not the intended architecture. The intent is all 60 agents on polly-router with local/cloud decided per request.

**Diagnosis (Brett's framing, correct):** The strip can't be silent compression. When the router routes local and drops tool schemas, it must also rewrite the tool contract — tell the model exactly what it can call, strip SOUL references to tools it can't see. Otherwise the model hallucinates against SOUL promises. This is contract translation, not compression. It requires explicit invariants.

**What's now clear:**
- All 60 agents should be on `polly-router/auto`
- Router performs contract translation when routing local
- Per-agent Class B scoping is transitional — needed now because contract translation isn't built yet
- After contract translation ships, agents declare full surface; router reduces at dispatch

**The honest correction on iteration 1:** "No transformation" was wrong. The right rule is "designed transformation with invariants." The thing worth defending against was uncontrolled transformation (the current `stripForLocal()`), not transformation itself.

---

### Iteration 8 — "Default-on vs. opt-in environmental context"

**Trigger:** Phase 4 complete — all 60 agents have `systemPromptOverride`. Test revealed agents are blind to the vault: they search OpenClaw memory and come up empty when asked about vault content. Proposed fix was bootstrap-extra-files injecting TOOLS.md for all agents.

**Diagnosis (Brett's pushback, correct):** "3KB is negligible" needs measurement, not assertion. We just spent six iterations learning that small additions have outsized effects on local-model agents. TOOLS.md costs attention budget on every turn, not just bytes at prep time. Default-on global injection is easy to ship and hard to rescind.

**What's now clear:**
- Agents earn context by needing it. They don't inherit it by default.
- The Coach being blind to NAS paths is correct scoping, not a bug.
- `bootstrapExtras` should be opt-in, empty by default, declared explicitly by agents whose job depends on it.
- Vault-primary agents (the-archivist, the-cartographer, the-researcher) need literacy in their SOUL — identity-level understanding of the vault as medium — not just operational instructions.

**The pattern named:** Default-on global behaviors are easy to ship and hard to rescind. Default-off opt-in behaviors are the inverse. This is the second time this session the question came up (first: global bootstrap strip in Fix 2). The convention from per-agent-prompt-scoping applies here too: explicit declarations, no inheritance of context that isn't earned.

**Shipped:** `polly-agent-environmental-awareness.md` specifying the opt-in convention. The-archivist SOUL updated with vault literacy paragraph. Measurement step specified before any `bootstrapExtras` rollout.

---

## Meta-Patterns

### Specs grow when avoiding the real question
Each spec revision added more architecture in response to symptoms. When a spec gets more elaborate without resolution, the underlying model is probably wrong. The right move: stop adding layers, re-investigate the problem.

### Issue trackers are timeless; platform docs are versioned
Reasoning from open GitHub issues without checking whether they're resolved in the running version produced iteration 2's worst mistake. Check current docs for the feature, not just whether the issue is open.

### Timing data beats architectural reasoning
The `session-resource-loader: 64799ms` finding in one log line resolved what five iterations of reasoning couldn't. Capture timing data before proposing architectural fixes. For any "platform is slow" problem: where are the seconds going?

### Community debugging beats theoretical architecture
The Reddit post (iteration 4) resolved a class of problems in one day of someone's actual labor. For platform-bug-shaped problems, search community channels before opening a spec.

### "Physics" framings hide configurable constraints
"Local model first-token latency is physics" was wrong. The slow part (session preparation) was configurable. Be careful of framing constraints as fixed when they might be knobs.

### Transformation vs. uncontrolled transformation
Iteration 1's "router should not transform" and iteration 7's "router should do contract translation" look contradictory. They're not. The distinction is between uncontrolled transformation (what `stripForLocal()` does — silently rewrites things in ways no spec captures) and designed transformation (contract translation with invariants and regression tests). Don't conflate them.

---

## For the Next Platform-Bug-Shaped Problem

Suggested order of operations:

1. **Reproduce** — capture the symptom precisely. What blocks? When? How long?
2. **Capture timing** — prep traces, millisecond logs. Where are the seconds going? This is the highest-leverage step.
3. **Search community** — "platform-name + symptom" on Reddit, Discord, GitHub Discussions. 10–15 minutes.
4. **Read current docs** — for the subsystem the timing data implicated. Not the issue tracker — the docs.
5. **Test with platform primitives** — curl the underlying API. Bypass abstractions. Establish what's actually slow.
6. **Only then propose architecture** — if after steps 1–5 the architecture is still the problem.

For Polly specifically: when something OpenClaw-shaped breaks, read the prep trace first. Then community sources. Then docs. Then spec.

---

## Related

- [[polly-route-boundary-redesign-proposal]]
- [[polly-route-boundary-redesign-design]]
- [[polly-route-boundary-redesign-tasks]]
- [[polly-local-model-fix]]
- [[subagent-task-injection-finding]] — iteration 9 root cause
- [[polly-per-agent-prompt-scoping]]

---

### Iteration 9 — "systemPromptOverride breaks subagent task injection"

**Trigger:** Cartographer subagents completing with `tokens: 0`, no task executed. Agents responding "I don't see a Your Role section in the system prompt."

**Investigation path (what we chased before finding the root cause):**
- Blamed polly-router contract translation stripping the task
- Blamed OpenClaw 2026.5.7 regression (prepared a full bug report)
- Blamed Copilot prompt caching (`tokens: 0` pattern misread as cache hit)
- Edited `systemPromptOverride` in openclaw.json for all agents (irrelevant — agentDir SOUL.md takes precedence)
- Added subagent skip instructions to SOUL.md (correct but insufficient — task still absent)

**Key diagnostic move:** Compared trajectory files between a working May 1 session and broken May 9 sessions. Working session: system prompt 13,881 chars with `## Your Role` at index 13,881. Broken session: 7,114 chars, SOUL only, no `## Your Role`. The 6,000-char gap revealed that `## Session Context`, `## Runtime`, and `## Your Role` were being skipped.

**Confirming test:** Temporarily removed `systemPromptOverride` from the cartographer. Result: `tokens: 9 (in 3 / out 6)`, "Task received." — task executed correctly.

**Root cause:** When `systemPromptOverride` is set, OpenClaw treats it as the complete, final system prompt and skips subagent context assembly. `## Your Role` (where the task lives) is never injected. The harness still sends "your task is in the system prompt under Your Role" — but it isn't there.

**Fix:** Remove `systemPromptOverride` from agents that need to work as subagents. Use `agentDir/SOUL.md` instead. Applied to `the-cartographer`. Remaining 15 agentDir agents pending.

**What this means for architecture:** The intended pattern was "all agents declare identity via `systemPromptOverride`, router handles reduction." This is wrong for subagent-capable agents. Correct pattern:
- Subagent-capable agents: `agentDir` + `SOUL.md`, no `systemPromptOverride`
- Interactive-only agents: `systemPromptOverride` acceptable

**Pattern named:** Context reduction was being conflated with identity declaration. `systemPromptOverride` was doing two jobs — providing identity AND keeping prompts lean. The router (contract translation + context compression) should handle the lean part. Identity should live in SOUL.md for agents that need subagent capability.

**Meta-lesson:** We nearly filed a bug report against OpenClaw for behavior we caused. The discipline of "check what we changed before blaming the platform" — applied explicitly in this case — saved us. One more question before filing: "Is there anything we might have done in the config that could have broken this?" That question found the root cause in one test.
