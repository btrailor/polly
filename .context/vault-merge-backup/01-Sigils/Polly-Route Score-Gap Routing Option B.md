---
title: "Polly-Route Score-Gap Routing — Option B Implementation"
created: 2026-05-22
updated: 2026-05-22
domain: sigils
stage: active
tags:
  - polly-route
  - routing
  - score-gap-routing
  - vault-sensitivity
  - option-b
status: active
aliases:
  - "Score-Gap Routing"
  - "Option B Routing"
---

# Polly-Route Score-Gap Routing (Option B)

**Date:** 2026-05-22  
**Status:** Implemented and verified  
**Replaces:** Previous two-tier vault confidence (DIRECT/ADJACENT/ABSENT)  
**Files modified:** `src/types.ts`, `src/vault.ts`, `src/router.ts`

---

## The Problem

The original vault confidence model had a binary interpretation:

| Score | Tier | Routing |
|-------|------|---------|
| ≥0.75 | DIRECT | Local first — vault has the answer |
| 0.45–0.74 | ADJACENT | Cloud or local — vault has hints |
| <0.45 | ABSENT | Cloud only — no vault content |

**What broke:** Queries like *"Map the conceptual territory of hauntology vs. afrofuturism"* scored 0.807 (DIRECT) because the vault contained Moten's "Fugitivity" — related but not deep. Local model produced thin answers. Cloud model could have thickened them with both vault context and broader knowledge.

**Brett's question:** "If my vault returns Moten stuff — this isn't exactly related. It is only adjacent to the concept queried. What mechanism then for pushing the model to respond from the cloud to thicken the content?"

---

## Solution: Four-Tier Score-Gap Routing

The vault doesn't answer yes/no to "do I know this?" It distinguishes between *having the answer* and *having hints that need thickening*.

| Tier | Score | Meaning | Routing |
|------|-------|---------|---------|
| **DIRECT** | ≥0.85 | Vault has substantive content on this exact topic | **Local first** — answer is in the vault |
| **ADJACENT_HIGH** | 0.70–0.84 | Vault has related concepts, needs synthesis | **Cloud first** with vault context injected — cloud thickens, vault grounds |
| **ADJACENT** | 0.50–0.69 | Weakly related — tangential connection | Cloud with vault context |
| **ABSENT** | <0.50 | No meaningful vault content | Cloud only |

### Key Design Decision: ADJACENT_HIGH Routes Cloud First

When the vault has hints (Moten's fugitivity) but not depth (hauntology/afrofuturism):
- **Cloud model** receives the vault excerpt + its own knowledge
- **Result:** Richer synthesis than either vault-only or cloud-only
- **Term:** *Synthetic depth* — combining vault grounding with frontier model breadth

---

## Routing Matrix (12 Combinations)

| # | Vault | Complexity | Chain | Rationale |
|---|-------|------------|-------|-----------|
| 1 | DIRECT | LIGHT | ollama/32b → groq → google → cerebras → ollamapro → copilot | Vault has answer; local sufficient |
| 2 | DIRECT | MEDIUM | ollama/32b → groq → google → cerebras → ollamapro → copilot | Vault has answer; local sufficient |
| 3 | DIRECT | HEAVY | google → ollama/32b → groq → ollamapro → copilot | Even strong hits get cloud for heavy complexity |
| 4 | ADJACENT_HIGH | LIGHT | groq → google → ollama/any → cerebras → mistral → ollamapro | Cloud thickens hints |
| 5 | ADJACENT_HIGH | MEDIUM | google → groq → mistral → ollama/any → cerebras → ollamapro | Cloud thickens hints |
| 6 | ADJACENT_HIGH | HEAVY | google → groq → ollamapro → copilot | Cloud thickens hints |
| 7 | ADJACENT | LIGHT | ollama/any → groq → cerebras → mistral → google → ollamapro | Weak hints; local can try |
| 8 | ADJACENT | MEDIUM | groq → google → mistral → ollama/any → cerebras → ollamapro | Weak hints; cloud preferred |
| 9 | ADJACENT | HEAVY | google → groq → ollamapro → copilot | Weak hints; cloud only |
| 10 | ABSENT | LIGHT | groq → cerebras → mistral → google → ollamapro | No vault content |
| 11 | ABSENT | MEDIUM | groq → google → mistral → cerebras → ollamapro | No vault content |
| 12 | ABSENT | HEAVY | google → groq → ollamapro → copilot | No vault content |

---

## Implementation Details

### Threshold Calibration

Thresholds were set empirically against Brett's vault (5448 notes, FAISS cosine similarity):

- **0.90+** is rare except for near-verbatim queries — too conservative for real vault content
- **0.85** captures genuine topical matches (e.g., "4-Pillar Creative Process" at 0.895, "Utopian Pedagogy" at 0.861)
- **0.70–0.84** captures related-but-thin matches (e.g., hauntology → Moten's fugitivity at 0.807)
- **<0.70** is genuinely weak — no meaningful content

### Template Filtering

Auto-generated files were producing false positives. The following are filtered from vault results before confidence calculation:

| Pattern | Example | Reason |
|---------|---------|--------|
| `templates/` | `00-System/Templates/Daily Note.md` | Generic boilerplate |
| `00-system/` | `00-System/state-of-play.md` | System files |
| `bridge-workspace` | `sources/bridge-workspace-ws-1774...` | Agent workspace mirrors |
| `memory-archive` | `sources/bridge-workspace-...memory-archive...` | Auto-generated archives |
| `memory-dream` | `sources/bridge-workspace-...memory-dream...` | Dream diaries |
| `/.trash/` | `.trash/VAULT_CONVENTIONS.md` | Deleted notes |
| `/dreaming/` | `memory/dreaming/rem/2026-05-11.md` | Dream reports |

### Subagent Header Fix

When `sessions_spawn mode=run` sends queries through Polly-Route, OpenClaw injects runtime headers (`[Subagent Context] You are running as a subagent...`). The original `getLastUserText()` extracted the system prompt instead of the actual query, causing false vault matches.

**Fix:** Scan ALL user messages in reverse order. Skip subagent headers. Return the first ≥10-char non-header message. Fall back to system prompt extraction only if no real query exists.

---

## Verification Results (2026-05-22)

| Query | Vault | Score | First Provider | Expected |
|-------|-------|-------|----------------|----------|
| "What did I write about Bloom Pipeline?" | ABSENT | 0.000 | Groq | ✅ No dedicated note |
| "Summarize the 4-Pillar Creative Process" | DIRECT | 0.880 | local 32B | ✅ Dedicated note exists |
| "What time is it?" | ABSENT | 0.000 | Groq | ✅ Generic query |
| "Map hauntology vs. afrofuturism" | ADJACENT_HIGH | 0.807 | Google | ✅ Moten is related but thin |
| "Compare Utopian Pedagogy with web" | DIRECT | 0.861 | local 32B | ✅ Dedicated notes + active project |
| "Design distributed vault system" | ABSENT | 0.000 | Google | ✅ Technical query not in vault |
| "Refactor Polly-Route classifier" | DIRECT | 0.860 | Google | ✅ Polly-Route notes in vault (01-Sigils/) |
| "Build algorithmic iconography" | ADJACENT_HIGH | 0.843 | Google | ✅ Design notes in vault (40-Learning/) |

**Pass rate: 8/8 (100%)**

---

## Files Changed

| File | Change |
|------|--------|
| `src/types.ts` | Added `ADJACENT_HIGH` to `VaultConfidence` union type |
| `src/vault.ts` | Four-tier `scoreToTier()`: DIRECT ≥0.85, ADJACENT_HIGH 0.70–0.84, ADJACENT 0.50–0.69, ABSENT <0.50 |
| `src/vault.ts` | Expanded template filter: `bridge-workspace`, `memory-archive`, `memory-dream` |
| `src/vault.ts` | Fixed `getLastUserText()` subagent header extraction — scans all user messages |
| `src/router.ts` | Added `ADJACENT_HIGH` routing chain: cloud first with vault context injected |
| `src/router.ts` | DIRECT+HEAVY now routes to cloud first (google → local 32b) |

---

## Relationship to Strategic Intentions

This implements **Intention 1** from [[Polly Router Strategic Intentions]]:

> *"Broaden Local Model Scope Beyond RAG"*

Before: Local models only for DIRECT vault hits.  
After: Local models for DIRECT (strong matches), cloud for ADJACENT_HIGH (thickening), cloud for ADJACENT/ABSENT.

The router now makes a **semantic distinction** about vault depth, not just presence.

---

## Open Questions

1. **Should DIRECT threshold be dynamic?** Adjust based on query type (technical vs. creative vs. personal)?
2. **Should ADJACENT_HIGH be user-configurable?** Some users may prefer local-first for all vault matches.
3. **How does this interact with progressive autonomy?** ADJACENT_HIGH queries are good candidates for benchmarking local vs. cloud quality.

---

*Implemented by: Polly (main agent) via test suite execution*  
*Document version: 1.0*  
*Next review: After Phase 2 agent competency test completion*
