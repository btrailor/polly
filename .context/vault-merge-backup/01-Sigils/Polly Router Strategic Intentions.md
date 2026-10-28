---
title: "Polly Router — Strategic Intentions Log"
created: 2026-05-12
updated: 2026-05-12
domain: sigils
stage: active
tags:
  - polly
  - routing
  - local-models
  - contract-translation
  - token-optimization
  - future-work
status: active
---

# Polly Router — Strategic Intentions

**Logged by:** Brett (via Polly orchestrator)  
**Context:** Mid-testing session, infrastructure stabilizing, forward-looking priorities emerging.

---

## Intention 1: Broaden Local Model Scope Beyond RAG

**Current State:** Polly Router routes to local models **only** when QMD vault probe returns DIRECT/ADJACENT signal. Local = Ollama (7b/32b/72b) on Mac Studio.

**Future Vision:** Local models should be available for **non-RAG tasks** where:
- The task fits local model capabilities (light reasoning, pattern matching, format conversion)
- Hardware can handle it without disrupting workflows (no cold-load contention)
- Privacy is preferred (sensitive data stays on-device)
- Free tier cloud quotas are exhausted

**Examples:**
- Light text transformation (markdown formatting, frontmatter backfill)
- Simple classification or tagging
- Local file operations without vault lookup
- Fast iteration loops where latency matters more than frontier quality

**Constraints:**
- Must not disrupt larger workflows (Ollama 72b load times, context bloat)
- Must respect contract translation (stripped tools for small context windows)
- Must be opt-in per task type, not default for everything

**Relationship to Current Architecture:**  
This is an **extension**, not a replacement. RAG-based routing remains the primary gate. Non-RAG local routing would be a secondary channel activated when:
- Complexity = LIGHT
- Vault = ABSENT  
- User or agent explicitly opts for local (e.g., `model: ollama-7b` override)
- System detects cloud free tiers are exhausted

**Filed for:** Post-stabilization phase. Do not implement until RAG routing is 100% reliable.

---

## Intention 2: Dynamic Contract Negotiation for Cloud Models

**Current State:** Contract translation strips tools and compresses context **only** for local model dispatch. Cloud models (Groq, Google, Mistral, Copilot, OllamaPro) receive the **full unmodified request**.

**Future Vision:** Polly Router should dynamically negotiate the contract based on:
- **Provider capability** (context window, tool reliability, cost tier)
- **Task requirements** (does this agent actually need all 14 tools for this specific task?)
- **Token budget** (aggressive compression for expensive providers, lighter touch for cheap ones)
- **Agent identity** (cartographer needs `read`/`memory_search`; image-creator needs `image_generate` + `browser`)

**What "Dynamic Contract Negotiation" Means:**
Instead of a static `DEFAULT_LOCAL_SURFACE = ['memory_search', 'memory_get', 'read', 'write', 'update_plan']`, the router would:
1. Inspect the actual task (from `## Your Role` or last user message)
2. Determine which tools are **relevant** to that task
3. Strip **irrelevant** tools and their schemas from the request
4. Rewrite the system prompt to declare only the relevant surface
5. Preserve identity (I3 invariant) always

**Example:**
- Task: "Generate a logo image" → Relevant tools: `image_generate`, `browser` (for reference) → Strip: `exec`, `gateway`, `cron`, `sessions_spawn`, etc.
- Task: "Audit code for dead code" → Relevant tools: `read`, `write`, `edit` → Strip: `image_generate`, `music_generate`, `message`
- Task: "Schedule a weekly reminder" → Relevant tools: `cron`, `write` → Strip everything else

**Why This Is Hard:**
- Requires semantic understanding of the task (LLM call or heuristic classifier)
- Risk of stripping a tool the agent actually needs mid-task
- Must preserve fallback capability (if task pivots, agent needs access to more tools)
- Must not break agent identity (SOUL references to stripped tools must be rewritten)

**Delicate Balance:**
- Too aggressive: agent fails mid-task because a needed tool was stripped
- Too conservative: no token savings achieved
- Solution: tiered surfaces (minimal → standard → full) with escalation path

**Relationship to Current Architecture:**
This replaces the static `DEFAULT_LOCAL_SURFACE` with a **task-aware surface generator**. The existing contract translation infrastructure (I1–I7 invariants) is the foundation. This is a **Phase 7+** feature.

**Filed for:** After local model scope broadening and RAG routing is stable.

---

## Summary

| Priority | Intention | Complexity | Dependencies |
|---|---|---|---|
| 1 | RAG routing 100% reliable | — | Current focus |
| 2 | Broaden local model scope | Medium | Hardware monitoring, task classifier |
| 3 | Dynamic contract negotiation | High | Semantic task parser, tiered surfaces |

**Core principle:** Polly Router is a **token-saving mechanism**. Every evolution must prove it saves tokens without breaking agent capability.

---

*Filed: 2026-05-12 | Review: After Matrix Test Plan completion*
