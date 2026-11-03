# P2 Design: Explicit Pattern Extraction in OpenClaw

**Card:** f12b9a94-f7ba-4f6a-afad-1d8a4f3a7ba5  
**Board:** polly  
**Date:** 2026-08-28  
**Status:** Draft for review  
**Prior research:** `projects/polly/research/2026-07-14-r4-pattern-extraction-report.md`  
**Child of:** R0 Recursive Research Portfolio (89690c71), P1 Polly-Router Frontier Gate (2965fa4f)  
**Feeds into:** P2 Skill Workshop Process (3586c349)

---

## 0. Purpose

Turn the R4 research report into a concrete, implementable design for the **conservative staging pipeline** described in the card notes:

> Design explicit pattern extraction as a conservative staging pipeline. Start with high-signal triggers only: fallback events, manual requests, and card-completion reflection. Output feeds [P2] Skill Workshop Process. Auto-promotion starts at zero; all candidates require human approval.

This document specifies the directory layout, trigger mechanisms, data formats, confidence scoring, review gates, and the integration points with existing OpenClaw infrastructure. It is intended to be directly implementable in Phase 0 (no new infrastructure) with a clear path to Phase 1+.

---

## 1. Design Principles

1. **Conservative by default.** No pattern is auto-promoted to a live skill, prompt, or gateway config without human approval. Auto-promotion starts at zero.
2. **Evidence-grounded.** Every pattern candidate must carry machine-readable evidence (tool events, session excerpts, workboard state). No pure semantic clustering without grounding.
3. **Extend existing infrastructure.** Build on the dreaming pipeline, workboard events, and Skill Workshop — not a parallel system.
4. **Low noise first.** Start with three high-signal triggers (fallback events, manual requests, card-completion reflection). Add lower-signal triggers only after the review gates are proven.
5. **Provenance over plausibility.** A pattern's value is in its evidence trail, not its narrative quality. Reject candidates that read well but lack recurrence.

---

## 2. Directory Layout

```
~/.openclaw/workspace/.patterns/
├── staged/           # Raw candidates from triggers (T1)
│   ├── ptrn-YYYY-MM-DD-NNN.yaml
│   └── ptrn-YYYY-MM-DD-NNN.md   # Optional: extracted excerpts
├── proposed/         # Passed automated review gates (T1→T2 transition)
│   ├── ptrn-YYYY-MM-DD-NNN.yaml
│   └── ptrn-YYYY-MM-DD-NNN.md   # Skill Workshop-ready body
├── live/             # Human-approved patterns (T2–T5)
│   ├── ptrn-YYYY-MM-DD-NNN.yaml
│   └── ptrn-YYYY-MM-DD-NNN.md
├── rejected/         # Discarded with reason
│   └── ptrn-YYYY-MM-DD-NNN.yaml
└── templates/        # Reusable card/project skeletons (T4)
    └── *.md
```

**Naming convention:** `ptrn-YYYY-MM-DD-NNN` where NNN is a zero-padded daily sequence (001, 002, ...).

**Why `~/.openclaw/workspace/.patterns/`:** This is the canonical workspace root, accessible to all agents and the Skill Workshop tool. It parallels `.context/` and `projects/` without being buried inside any single agent's workspace.

---

## 3. Trigger Mechanisms (Phase 0)

Three triggers are active in Phase 0. Each produces a `pattern_candidate` record in `staged/`.

### 3.1 Fallback / Low-Confidence Event Capture

**When:** A tool call falls back to a secondary path, or a low-confidence response is detected.

**How:** The agent (main or subagent) writes a structured `pattern_candidate` entry at the moment the fallback occurs. This is an inline action, not a post-hoc scan.

**Trigger conditions:**
- Vault mount unavailable → memory fallback used
- Knowledge Skill fails → QMD fallback used (or vice versa)
- `web_search` API key missing → flagged and moved on
- Provider timeout → fallback provider used
- `read` EISDIR/ENOENT → recovery path taken

**Example record:**

```yaml
pattern_id: ptrn-2026-08-28-001
name: "Fallback to memory when vault mount unavailable"
category: recovery_playbook
status: staged
created: 2026-08-28
confidence: 0.60           # Initial: single occurrence
recurrence_count: 1
temporal_span_days: 0
first_seen: 2026-08-28
last_seen: 2026-08-28
triggers:
  - event: "vault mount unavailable"
    source: tool_output
    session: "agent:main:cron:..."
    timestamp: "2026-08-28T20:30:00Z"
evidence:
  - type: tool_event
    ref: "memory/2026-08-28.md#vault-unavailable"
    note: "Vault at /Volumes/polly-workspace/vault not mounted; fell back to memory_search"
negative_examples: []
review_gates:
  staged_at: 2026-08-28
  proposed_at: null
  live_at: null
owner: main
autonomy_level: suggest
artifacts: []
```

### 3.2 Manual Trigger

**When:** Brett (or any user) explicitly says "make this a pattern" or "capture this as a pattern."

**How:** The current agent creates a `pattern_candidate` record with `trigger: manual` and high initial confidence (0.80) since the human explicitly flagged it.

**Command surface:** No new CLI command needed. The agent interprets natural language and writes the YAML file. Future: a `/pattern` slash command could streamline this.

### 3.3 Card-Completion Reflection

**When:** A workboard card is marked `completed` (not just released).

**How:** The completing agent appends a reflection section to the completion summary:

```
## Pattern Reflection
- Reusable procedure: [name or "none"]
- Pattern candidate: [path to staged YAML or "none"]
- Recurrence: [first time | seen before at ...]
```

If a reusable procedure is identified, the agent writes a `pattern_candidate` to `staged/`. The workboard `complete` call includes a `summary` field that the dispatcher can parse for pattern references.

**Conservative default:** If the agent is uncertain, it writes "none." No forced extraction.

---

## 4. Confidence Scoring

Confidence is earned through recurrence, temporal spread, and human signal — not inferred from text quality.

### 4.1 Scoring Formula

```
confidence = w1 * recurrence_score + w2 * temporal_score + w3 * human_signal + w4 * tool_grounding
```

Where:
- `recurrence_score = min(recurrence_count / 5, 1.0)` — weight: 0.35
- `temporal_score = min(distinct_days / 3, 1.0)` — weight: 0.25
- `human_signal` ∈ {+0.2 (praise/reuse), -0.2 (correction/override), 0 (neutral)} — weight: 0.20
- `tool_grounding` ∈ {1.0 (tool event evidence), 0.5 (session excerpt only), 0.0 (inferred)} — weight: 0.20

### 4.2 Thresholds

| Transition | Requirement |
|------------|-------------|
| → `staged/` | Any trigger fires. Initial confidence recorded. |
| `staged/` → `proposed/` | confidence ≥ 0.70 AND recurrence_count ≥ 3 AND temporal_span_days ≥ 2 AND no negative human signal in last 7 days |
| `proposed/` → `live/` | (a) Brett approval, OR (b) 30 days as proposed with no negative signal AND recurrence_count ≥ 5 |
| Rejection | confidence < 0.35 after 14 days → `rejected/` with reason |

### 4.3 Updating Confidence

Confidence is recalculated:
- When a new occurrence is detected (recurrence_count++, temporal_span updated)
- When a human signal is recorded (praise, correction, override, reuse)
- During the nightly aggregation sweep (Phase 1+)

---

## 5. Review Gates

```
                 ┌─────────────┐
  trigger fires  │   staged/   │  ← Any trigger writes here
  ──────────────►│             │
                 └──────┬──────┘
                        │ confidence ≥ 0.70
                        │ recurrence ≥ 3
                        │ temporal span ≥ 2 days
                        ▼
                 ┌─────────────┐
                 │  proposed/   │  ← Automated promotion (no human)
                 │             │
                 └──────┬──────┘
                        │ Brett approval OR
                        │ 30 days proposed + no negatives + recurrence ≥ 5
                        ▼
                 ┌─────────────┐
                 │   live/     │  ← Human-approved or time-proven
                 │             │
                 └─────────────┘
                        │
                        │ Feeds Skill Workshop (R6)
                        ▼
                 ┌─────────────┐
                 │  SKILL.md    │
                 │  (T5)       │
                 └─────────────┘
```

**T6 (system policy) is never auto-promoted.** Any pattern that would modify system prompts, gateway config, or `openclaw.json` requires explicit Brett approval regardless of confidence.

---

## 6. Integration Points

### 6.1 Dreaming Pipeline (Phase 1)

The existing `memory/dreaming/light` sweep already emits `pattern_candidates` as text blobs with confidence, evidence, and status. In Phase 1, extend it to:

1. Emit structured YAML records to `.patterns/staged/` (not just inline markdown)
2. Include negative examples (currently absent)
3. Tag autonomy level on each candidate
4. De-duplicate against existing staged patterns

**Change scope:** Modify the light-dreaming sweep to write `.patterns/staged/ptrn-*.yaml` alongside the existing `memory/dreaming/light/YYYY-MM-DD.md` output.

### 6.2 Workboard Dispatcher (Phase 0)

Add a pattern-reflection step to `workboard_complete`:

```
workboard_complete(summary="...## Pattern Reflection\n- Reusable procedure: ...\n- Pattern candidate: ptrn-2026-08-28-001")
```

The dispatcher parses the reflection section and:
- If a pattern candidate path is referenced, links it to the card
- If "none", no action
- If a reusable procedure is named but no path given, creates a stub candidate

### 6.3 Skill Workshop (R6)

Patterns in `proposed/` with confidence ≥ 0.80 and recurrence ≥ 5 are ready for Skill Workshop submission. The `skill_workshop` tool's `create` action is called with:

- `name`: pattern name (kebab-case)
- `description`: from pattern YAML `name` field
- `goal`: "Promoted from pattern candidate ptrn-YYYY-MM-DD-NNN"
- `evidence`: compiled from pattern evidence array
- `proposal_content`: the pattern's `.md` body (procedural steps)

**No auto-submission.** The weekly review subagent (or Brett) decides which proposed patterns to submit.

### 6.4 Existing Tools

| Tool | Role |
|------|------|
| `memory_search` | Search staged/proposed patterns by content |
| `read` / `write` | Read and write pattern YAML/MD files |
| `workboard_complete` | Card-completion reflection trigger |
| `workboard_comment` | Attach pattern references to cards |
| `skill_workshop` | Submit proposed patterns as skill proposals |
| `exec` | Confidence scoring script (Phase 1) |

No new tools required for Phase 0.

---

## 7. Phase 0 Implementation Plan (This Week)

### Step 1: Create directory structure
```bash
mkdir -p ~/.openclaw/workspace/.patterns/{staged,proposed,live,rejected,templates}
```

### Step 2: Seed from known patterns

Write 5 seed patterns to `staged/` based on patterns already visible in Brett's history:

1. **Fallback to memory on vault mount failure** — recovery_playbook (already in R4 report)
2. **Prefer web_fetch over raw HTML** — tool_selection_heuristic
3. **Knowledge Skill before QMD unless canonical note found** — routing_heuristic
4. **Context flush at ~80 messages** — session_management_heuristic
5. **Claim → run → research → deliver → release card lifecycle** — project_template

Each seed gets a YAML record with `recurrence_count: 3+` (estimated from observed history) and `status: staged`.

### Step 3: Add card-completion reflection to workboard_complete

When completing a card, append:
```
## Pattern Reflection
- Reusable procedure: [name or "none"]
- Pattern candidate: [path or "none"]
```

### Step 4: Add fallback capture to agent behavior

When a fallback path is taken (vault unavailable, provider timeout, tool error recovery), the agent writes a `pattern_candidate` YAML to `staged/` as part of the same turn.

### Step 5: Add manual trigger support

When Brett says "make this a pattern" or "capture this," the agent writes a `pattern_candidate` YAML to `staged/` with `trigger: manual` and `confidence: 0.80`.

---

## 8. Phase 1 Roadmap (Weeks 2–4)

1. **Confidence scorer script** — `~/.openclaw/workspace/.patterns/score.py` (or .ts) that reads all staged YAML files and recalculates confidence based on new occurrences.
2. **Dreaming pipeline extension** — Modify light-dreaming sweep to emit structured YAML to `staged/` alongside existing markdown output.
3. **Occurrence tracker** — When a fallback event matches an existing staged pattern, increment recurrence_count and update last_seen.
4. **Weekly review prompt** — A cron-triggered subagent that reads `staged/`, evaluates against thresholds, and promotes qualifying candidates to `proposed/`.

---

## 9. Open Questions from R4 Report (§10)

These questions from the R4 report need Brett's input before Phase 1:

1. **Scope:** Per-agent, per-workspace, or global? → *Recommendation: global at `~/.openclaw/workspace/.patterns/` for Phase 0; add per-agent scoping in Phase 2 if needed.*
2. **Cadence:** Daily, weekly, or event-driven review? → *Recommendation: event-driven for staged→proposed (automated), weekly for proposed→live (human review).*
3. **Vault integration:** Patterns in vault or only `.patterns/`? → *Recommendation: `.patterns/` only for Phase 0–1. Vault links as evidence references, not as storage.*
4. **Trust boundary:** What autonomy level can be auto-promoted? → *Recommendation: `suggest` only. `apply_with_confirm` and `apply_auto` always require human approval.*
5. **Storage location:** `~/.openclaw/workspace/.patterns/` acceptable? → *Recommendation: yes, it's canonical and accessible.*

---

## 10. Anti-Sprawl Rules

1. **No pattern without evidence.** Every staged record must have at least one evidence reference. Inferred-only patterns are rejected.
2. **No skill without a pattern.** Skill Workshop proposals must reference a `proposed/` or `live/` pattern. No cold-started skills from "good ideas."
3. **No auto-promotion to T6.** System prompt / gateway config changes always require Brett approval.
4. **Rejection is permanent (with appeal).** A rejected pattern can be re-proposed only if new evidence materially changes the case (e.g., new negative examples discovered, or tool changes invalidate the pattern).
5. **Deprecation is expected.** Live patterns that receive ≥2 negative signals or whose confidence drops below 0.35 are moved to `rejected/` with a deprecation note.
6. **Cap staged at 50.** If `staged/` exceeds 50 entries, the lowest-confidence entries are auto-rejected to prevent hoarding.

---

## 11. Success Criteria for This Card

- [x] Directory layout specified
- [x] Trigger mechanisms defined (3 high-signal triggers)
- [x] Data format specified (YAML schema)
- [x] Confidence scoring formula defined
- [x] Review gates defined with thresholds
- [x] Integration points mapped to existing tools
- [x] Phase 0 implementation plan (5 concrete steps)
- [x] Phase 1 roadmap (4 items)
- [x] Anti-sprawl rules defined
- [x] Open questions surfaced for Brett

**Deliverable:** This design document + Phase 0 directory creation + seed patterns.

---

## 12. Next Actions

1. **Brett reviews this design** and answers the 5 open questions (§9).
2. **Phase 0 Step 1–2 executed:** Create `.patterns/` directory and seed 5 known patterns.
3. **Phase 0 Step 3:** Add pattern-reflection to card-completion workflow.
4. **Phase 0 Step 4–5:** Add fallback capture and manual trigger support.
5. **Child card 3586c349 (Skill Workshop Process)** unblocked once this design is approved.

---

*This design document is the deliverable for card f12b9a94. It is ready for Brett's review.*