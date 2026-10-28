---
title: "Polly-Route Coach Failure Fix — Triage"
created: 2026-05-08
updated: 2026-05-08
domain: sigils
stage: knowledge
tags:
  - polly
  - routing
  - accountability-coach
  - triage
  - infrastructure
status: active
bloomed: 2026-05-08
---

# Coach Failure Fix — Triage

**Companion to:** [[polly-route-boundary-redesign-proposal]], [[polly-route-boundary-redesign-tasks]] Phase 0b
**Estimate:** ~30 minutes

---

## Hypothesis

The coach is failing because:
1. Router classifies it as "orchestrator" (>20 tools heuristic) and forces cloud-only routing
2. When it does route local, `stripForLocal()` deletes the coach's SOUL — local model has no persona
3. 32KB request body overwhelms small models even partially stripped

## Important Revision (May 2026)

The original spec recommended `model: "ollama-7b/qwen2.5:7b"` (direct Ollama) for the coach. **That recommendation has been revised.**

After Phase 0 triage, a direct Ollama interactive failure surfaced three OpenClaw bugs:
- **#43946:** No `requestTimeout` at provider level
- **#44936:** Fallback chain doesn't trigger on timeout
- **#60636:** `agents.defaults.timeoutSeconds` not respected for local providers

**Directly observed:** 7b call starved by 72b cold-load contention → gateway event loop blocked 8.7s → `agent cleanup timed out` at 60s.

**The correct interactive routing is `model: "polly-route/auto"`**, not direct `ollama-7b`. Polly-route's 120s per-provider abort and fallback chain protect the gateway. Direct Ollama remains correct for non-interactive agents.

---

## Prerequisites

Before the coach triage:
1. Complete Phase 0a (timeouts + QMD supervision)
2. `agents.defaults.runTimeoutSeconds: 90` must be set
3. `qmd mcp --http --daemon` must be running under LaunchAgent supervision

---

## The Change

```json
{
  "id": "accountability-coach",
  "model": "polly-route/auto",
  "skills": [],
  "tools": { "allow": ["memory_search", "memory_get", "cron", "read", "write"] },
  "skillsLimits": { "maxSkillsPromptChars": 0 },
  "contextLimits": {
    "memoryGetMaxChars": 4000,
    "toolResultMaxChars": 4000,
    "postCompactionMaxChars": 800
  },
  "systemPromptOverride": "<inline coach SOUL — source: workspace SOUL.md, ~2261 chars>",
  "runTimeoutSeconds": 30
}
```

Polly-route handles local-first routing: probes vault → LIGHT complexity → Ollama 7b with 120s abort → Groq/Cerebras fallback. OpenClaw's `runTimeoutSeconds: 30` is the outer cap.

---

## Test Checklist

After applying config and restarting:
- [ ] Request size < 8KB (was 33k chars)
- [ ] No `<available_skills>` block in system prompt
- [ ] No tool schemas beyond declared tools
- [ ] System prompt is the inline SOUL, not assembled bootstrap
- [ ] Polly-router log shows routing decision (DIRECT/ADJACENT/ABSENT)
- [ ] Coach responds in-character (direct, energizing, drill-sergeant/hype-person tone)
- [ ] Gateway stays responsive on other channels during coach turn

---

## Outcomes

**Outcome A — Works, gateway responsive:** Diagnosis confirmed. Ship fix. Proceed to Phase 1.

**Outcome B — Works, gateway still blocks:** Polly-route timeout may not be enforcing. Check `ollama ps` — if 72b is loaded, unload it (`ollama stop qwen2.5:72b`) and retest. Set `agents.defaults.runTimeoutSeconds: 90` if not done.

**Outcome C — Fails differently (model capability):** Polly-route should escalate to 32b on MEDIUM. Check router log for complexity classification. If 32b still can't handle it, accept this agent needs a frontier model.

**Outcome D — Same failure mode:** Check polly-route is being hit (`curl http://127.0.0.1:4200/log`). Check QMD is running (`curl http://localhost:8181/query`). Capture failing request body and router decision for analysis.

---

## What This Does NOT Fix

- Does not refactor the router (still has `stripForLocal` for everyone else)
- Does not migrate other agents
- Does not add regression test invariant
- Does not delete orchestrator detection

Those are Phases 1–4. This is load-bearing test of the diagnosis and a real improvement for one agent.

---

## Triage Result (2026-05-08)

- **Phase 0a:** NOT YET COMPLETE — `runTimeoutSeconds` not set, QMD LaunchAgent not yet created
- **Phase 0b:** Partially attempted — direct `ollama-7b` path tried (now known wrong), gateway hung
- **Status:** Ready to retry with `polly-route/auto` once Phase 0a is complete

## Related

- [[polly-route-boundary-redesign-proposal]]
- [[polly-route-boundary-redesign-tasks]]
- [[polly-route-boundary-redesign-design]]
