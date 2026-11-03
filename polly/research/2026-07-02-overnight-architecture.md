# Polly Overnight Architecture — Expanded Vision & Integrated Design

**Date:** 2026-07-02  
**Author:** Overnight research sprint (subagent)  
**Artifact:** `projects/polly/research/2026-07-02-overnight-architecture.md`  
**Status:** Research-only; no implementation committed.  
**Intent:** Merge Brett’s original sticky-list vision, the Week 1 research tracks, and the Fable 5 critique into a single, implementable architecture report.

---

## 1. Executive Summary

Polly is the **progressive-autonomy layer for OpenClaw**: a system that lets frontier/cloud models explore the unknown, then **captures, compresses, and migrates what was learned** so that local/edge models + the vault + versioned skills handle an increasing fraction of the work.

This report expands Brett’s original eight sticky-list items and the six Week 1 research tracks (R1–R6) into one unified architecture. It also directly addresses the Fable 5 critique:

- **Compression language** is reclaimed as a *human-readable/auditable pattern-storage notation*, not infrastructure plumbing.
- **Customizable mental models and conversational self-development** are restored as first-class concerns.
- **Progressive autonomy** is measured by two axes: cloud-dependency ratio *and* personalization/reuse coefficient.
- **Recovery from failure** is treated as signal and codified as the first anti-sprawl rule.
- The **runtime-patch → upstream-fix cycle** is defined as the first end-to-end R6 test case.

The output is a complete design artifact: system diagrams, component specs, schemas, protocols, APIs, metrics, and a phased roadmap. No code, config, gateway, cron, or workboard changes are included.

---

## 2. Foundational Intent: Brett’s Original Sticky List

| # | Original item | Architectural home in this report |
|---|---------------|-----------------------------------|
| 1 | Pattern Learning | §4.4 Pattern Foundry (R4) + §5.4 Adaptive Router updates |
| 2 | Model Routing for progressive autonomy | §4.2 Polly-Router + §7.1 dual-axis autonomy metric |
| 3 | Compression language for efficient summarization, pattern storage, etc. | §4.1 Polly-Σ (compression notation) + §5.3 Context Packer |
| 4 | Agentic personas | §4.5 Persona Substrate + §5.6 Persona Consistency Engine |
| 5 | Definable procedures for project process and coding project development etc. | §4.6 Procedure Forge + §6 Skill Workshop lifecycle |
| 6 | A modular system for chatting with Polly to develop features within Polly itself. | §4.7 Conversation Self-Development Shell (CSDS) |
| 7 | Customizable Mental Models and Definable SKILL calls. | §4.3 Mental Model Library + §6.2 Skill Manifest schema |
| 8 | Dual Persona and Mode system with Orchestration toggling. | §4.2 Modes + §5.1 Mode Controller + §7 metrics |

---

## 3. Core Design Principles (from SOUL.md, AGENTS.md, Fable 5)

1. **Local-first, frontier-second.** Route to cloud only when local coverage, skills, or model capability are insufficient.
2. **Human retains veto; automation earns trust.** Every new autonomy is gated by confidence and proven reuse.
3. **Recover from failure in public.** A failed delivery (e.g., R6) is signal, not shame. The first anti-sprawl rule is: *patch the runtime, then file the upstream fix.*
4. **Auditable compression.** Any compressed representation must be reversible or interpretable by a human operator without re-running the model.
5. **Identity is load-bearing.** Persona substrate files (SOUL, IDENTITY, DOMAIN, TOOLS, PROCEDURES) are not decoration; they are the contract under which agents operate.
6. **Skills are the unit of reuse.** Patterns become skills; skills become router inputs; skills reduce cloud dependence.
7. **Dual-axis autonomy.** Success is measured by (a) cloud-dependency ratio *and* (b) personalization/reuse coefficient.

---

## 4. System Architecture

### 4.1 High-Level Data Flow

```mermaid
flowchart TB
    subgraph Input["Incoming Request / Chat"]
        U[User message]
        M[Mode hint / metadata]
    end

    subgraph Polly["Polly progressive-autonomy engine"]
        MC[Mode Controller]
        PR[Polly-Router]
        PC[Pattern Foundry]
        SIGMA[Polly-Σ Compression Engine]
        MM[Mental Model Library]
        PCE[Persona Consistency Engine]
        PF[Procedure Forge]
        CSDS[Conversational Self-Development Shell]
    end

    subgraph Execution["Execution Layer"]
        LM[Local model pool\nOllama / OllamaPro]
        FM[Frontier model pool\nOpenAI / Anthropic / Google]
        Tools[OpenClaw tools + MCP skills]
    end

    subgraph Memory["Memory & Artifact Stores"]
        Vault[Obsidian Vault\nNAS / iCloud]
        Skills[Skill Workshop\nproposals + live skills]
        MMStore[Mental Model Store]
        Metrics[Metrics TSDB / JSONL]
    end

    U --> MC
    M --> MC
    MC --> PR
    PR -->|local sufficient?| LM
    PR -->|frontier needed| FM
    LM --> Tools
    FM --> Tools
    Tools --> Vault
    Tools --> Skills
    Tools --> MMStore
    Tools --> Metrics
    PC -.->|proposes| Skills
    PF -.->|proposes| Skills
    CSDS -.->|proposes| Skills
    CSDS -.->|updates| MMStore
    MM -.->|guides| PR
    PCE -.->|audits| MC
    SIGMA -.->|packs context| LM
    SIGMA -.->|packs context| FM
```

### 4.2 Component Catalog

| Component | Responsibility | Replaces / subsumes | Key file(s) / registry |
|-----------|---------------|---------------------|------------------------|
| **Polly-Router** | Decide local vs. frontier per request; maintain capability matrix and coverage probes. | R3 | `~/.openclaw/polly/router.json` + vault registry |
| **Mode Controller** | Enforce dual-persona/mode overrides (model, tools, prompt emphasis). | R2 | `~/.openclaw/modes.json` |
| **Polly-Σ** | Compression notation for context, pattern storage, and summarization. | R1 | `~/.openclaw/polly/sigma-schema.json` |
| **Context Packer** | Materialize dense context windows from vault + skills + history. | R1 | runtime module, no persistent state |
| **Pattern Foundry** | Observe session traces, cluster recurring structures, propose skills/procedures. | R4 | `~/.openclaw/polly/foundry/` |
| **Persona Substrate** | SOUL, IDENTITY, DOMAIN, TOOLS, PROCEDURES + per-agent manifests. | R5 | workspace root + per-agent dirs |
| **Persona Consistency Engine** | Audit substrate files against real behavior; flag drift. | R5 | skill + cron |
| **Procedure Forge** | Turn repeated workflows into definable, versioned procedures. | R5 / R6 | `~/.openclaw/polly/procedures/` |
| **Skill Workshop** | Lifecycle for skill proposals: draft → validate → propose → approve → version. | R6 | `skill_workshop` tool + vault |
| **Mental Model Library** | User-editable mental models that shape routing, persona, and tool selection. | R7 | `~/.openclaw/polly/mental-models/` |
| **CSDS** | Chat interface for developing Polly features *inside* Polly (self-development shell). | R6 / R8 | chat command parser + skill generator |
| **Metrics & Audit** | Cloud-dependency ratio, personalization coefficient, drift, recovery time. | cross-cutting | `~/.openclaw/polly/metrics/` + vault |

---

## 5. Component Specifications

### 5.1 Mode Controller

**Purpose:** Give Brett an intentional control surface with two primary modes and extensible named modes.

**Primary modes:**

| Mode | Intent | Default model tier | Tool scope | Latency target | Cost target |
|------|--------|-------------------|------------|----------------|-------------|
| `local` | Known work, cheap, private | local (edge) | skills + local tools | < 5 s | zero cloud |
| `frontier` | Exploration, deep reasoning, unknown domain | frontier (cloud) | full tool set | < 60 s | budgeted |
| `review` | Human-visible audit / high-stakes decision | strongest available | audit tools only | flexible | explicit |
| `draft` | Fast ideation; accept lower quality | local or cheap cloud | limited | < 3 s | minimal |

**Schema (`modes.json`):**

```json
{
  "version": "1.0",
  "default": "local",
  "modes": {
    "local": {
      "description": "Default local-first mode",
      "model_preference": ["ollamapro/kimi-k2.7-code", "qwen3:30b-a3b", "gemma4:31b"],
      "allowed_tool_prefixes": ["memory_", "workboard_", "skill_workshop", "wiki_", "email_", "exec"],
      "denied_tool_prefixes": ["browser", "image_generate", "video_generate", "tts"],
      "prompt_emphasis": "Be concise. Prefer vault + skills. Escalate if uncertain.",
      "cost_target": 0,
      "latency_target_ms": 5000,
      "autonomy_ceiling": "suggest_only"
    },
    "frontier": {
      "description": "Frontier exploration mode",
      "model_preference": ["openai/gpt-5", "anthropic/claude-4", "google/gemini-2.5-pro"],
      "allowed_tool_prefixes": ["*"],
      "denied_tool_prefixes": [],
      "prompt_emphasis": "Think deeply. Extract reusable patterns. Propose skills and vault edits.",
      "cost_target": "budget_per_session",
      "latency_target_ms": 60000,
      "autonomy_ceiling": "propose"
    }
  },
  "orchestration": {
    "mode_switch_requires_ack": true,
    "mode_override_sources": ["user_explicit", "router_recommendation", "continuation_metadata"]
  }
}
```

**API/protocol:**

- Inbound metadata carries `"mode": "local" | "frontier" | ...`.
- Router may *recommend* a mode switch; user (or continuation metadata) approves.
- Mode choice is logged to metrics with session ID.

### 5.2 Polly-Router

**Purpose:** Frontier gate. Escalate only when local coverage is insufficient.

**Decision inputs (per request):**

1. **Vault coverage probe** — Does the vault contain relevant notes/STATE/procedures?
2. **Skill coverage probe** — Does a live skill match the intent/domain?
3. **Local model capability matrix** — Does a local model have proven competence for this task class?
4. **Mental model fit** — Does an active mental model specialize in this domain?
5. **User mode / explicit override**.

**Routing state machine:**

```
┌──────────────┐
│  Request in  │
└──────┬───────┘
       │
       ▼
┌─────────────────────┐
│ Mode override?      │──Yes──▶ use mode
└─────────────────────┘
       │ No
       ▼
┌─────────────────────┐
│ Skill exact match?  │──Yes──▶ route to local + skill
└─────────────────────┘
       │ No
       ▼
┌─────────────────────┐
│ Vault coverage > θ? │──Yes──▶ route to local + dense context
└─────────────────────┘
       │ No
       ▼
┌─────────────────────┐
│ Model capability    │──Yes──▶ route to local + light prompt
│ proven for class?   │
└─────────────────────┘
       │ No
       ▼
┌─────────────────────┐
│ Mental model match? │──Yes──▶ route to local + mental model
└─────────────────────┘
       │ No
       ▼
┌─────────────────────┐
│ Fallback: frontier │──▶ frontier + propose capture
└─────────────────────┘
```

**Capability matrix schema (`model-capability-matrix.json`):**

```json
{
  "models": {
    "ollamapro/kimi-k2.7-code": {
      "context_window": 131072,
      "quantization": "Q4_K_M",
      "hardware": "Brett-Mac-Studio-M4-Max-128GB",
      "task_classes": {
        "code_review": {"score": 0.82, "samples": 24, "last_tested": "2026-06-30"},
        "architecture_drafting": {"score": 0.75, "samples": 8, "last_tested": "2026-06-29"},
        "skill_proposal_review": {"score": 0.68, "samples": 5, "last_tested": "2026-06-28"}
      }
    }
  },
  "escalation_rules": [
    {"if": "task_class == 'image_generation'", "then": "frontier"},
    {"if": "task_class == 'deep_research' && vault_coverage < 0.3", "then": "frontier"}
  ]
}
```

### 5.3 Polly-Σ Compression Engine

**Purpose:** Provide a readable, auditable, reversible compression notation for context, pattern storage, and summarization — *not* opaque plumbing.

**Design principles:**

- **Human-auditable:** A compressed block can be read and roughly understood without decoding.
- **Reversible:** Original meaning can be reconstructed via a simple expansion table.
- **Typed:** Every compressed token declares its type (fact, decision, procedure, pattern, signal).
- **Vault-native:** Compressed artifacts live in the vault and remain plain Markdown.

**Σ token grammar (BNF sketch):**

```
<block>     ::= "Σ{" <type> ":" <body> "}"
<type>      ::= "F" | "D" | "P" | "R" | "S" | "M"
<body>      ::= <entry> (";" <entry>)*
<entry>     ::= <key> "=" <value>
<key>       ::= [a-z0-9_-]+
<value>     ::= <literal> | <ref> | <list>
<ref>       ::= "@" <vault_path> | "#" <skill_id>
<list>      ::= "[" <value> ("," <value>)* "]"
```

**Type codes:**

| Code | Meaning | Example |
|------|---------|---------|
| `F` | Fact | `Σ{F:project=aleph-bees;status=build-failing}` |
| `D` | Decision | `Σ{D:mode=frontier;reason=vault-coverage-low}` |
| `P` | Procedure | `Σ{P:steps=[probe-vault,check-skill,escalate-if-uncertain]}` |
| `R` | Pattern | `Σ{R:trigger=recurring-git-fix;action=propose-skill}` |
| `S` | Signal | `Σ{S:source=R6-delivery-failure;type=anti-sprawl}` |
| `M` | Mental-model preference | `Σ{M:conciseness=high;local-preference=strong}` |

**Expansion table location:** `~/.openclaw/polly/sigma-dictionary.json` + per-vault `Σ-dictionary.md`.

**Context Packer pipeline:**

1. Gather raw context (vault notes, skills, history, state).
2. Score relevance per chunk.
3. Compress high-confidence, low-entropy material into Σ blocks.
4. Leave uncertain or high-stakes material expanded.
5. Emit a packed context window with a manifest of included blocks.

### 5.4 Pattern Foundry

**Purpose:** Observe recurring structures in agent traces and propose durable skills/procedures.

**Signal sources:**

- Recurring file edits (same file, same pattern).
- Recurring tool sequences (e.g., `web_search` → `web_fetch` → `skill_workshop:create`).
- Recurring subagent briefs (same domain/outcome shape).
- Recurring routing decisions (frontier chosen for same task class).
- Recurring user corrections / overrides.

**Pattern lifecycle:**

```
Observe (session traces)
   │
   ▼
Cluster (frequency + structural similarity)
   │
   ▼
Score (reuse value, confidence, failure reduction)
   │
   ▼
Draft candidate (skill or procedure)
   │
   ▼
Validate against real workflow (replay / shadow)
   │
   ▼
Propose in Skill Workshop
   │
   ▼
Human approve / auto-merge (above threshold)
   │
   ▼
Live skill / procedure
```

**Pattern scoring function:**

```
score = w1 * frequency + w2 * structural_similarity + w3 * reuse_value
        + w4 * failure_reduction - w5 * complexity
```

- `reuse_value`: estimated future invocations per week.
- `failure_reduction`: observed error rate before vs. after pattern.
- `complexity`: length of generated skill + dependency count.

### 5.5 Persona Substrate & Consistency Engine

**Substrate files (existing):**

- `SOUL.md` — values, boundaries, voice.
- `IDENTITY.md` — agent identity + version.
- `DOMAIN.md` — domain ownership.
- `TOOLS.md` — environment-specific tool notes.
- `PROCEDURES.md` — operational rituals.

**New addition:** per-agent `PERSONA.md` manifest declaring:

```yaml
---
persona_id: polly-main
domain: [ai-orchestration, local-first, vault-growth]
mode_default: local
autonomy_ceiling: propose
forbidden: [self-modify-soul, unilateral-gateway-change, silent-escalation]
audit_triggers:
  - mode_switch_without_ack
  - skill_approval_without_human
  - failed_delivery_without_recovery_note
---
```

**Consistency Engine checks:**

1. Does the agent’s behavior match its `autonomy_ceiling`?
2. Did it modify files outside its declared domain?
3. Did it switch modes silently?
4. Did it fail to document a failure/recovery?
5. Are skill proposals consistent with SOUL boundaries?

**Output:** periodic `persona-health-report.md` + flagged sessions.

### 5.6 Procedure Forge

**Purpose:** Turn repeated workflows into definable, versioned procedures that can be loaded by agents and validated.

**Procedure schema:**

```yaml
---
procedure_id: daily-job-scan
version: 1.2.0
owner: ops-coordinator
triggers:
  - cron: "0 8 * * *"
  - manual: true
inputs:
  - workboard_list
  - email_list_emails_metadata
steps:
  - id: 1
    tool: workboard_list
    args: {status: todo}
  - id: 2
    tool: workboard_stats
    args: {}
  - id: 3
    decision: any_blocked?
    branches:
      yes: escalate_to_human
      no: continue
outputs:
  - telegram_message
  - memory_note
quality_gate:
  - message_delivered: true
  - handoff_clear: true
---
```

**Forge workflow:**

1. Pattern Foundry detects repeated multi-tool workflow.
2. Procedure Forge drafts YAML procedure.
3. Shadow run against historical data.
4. Skill Workshop proposes as live procedure.
5. Human approves; versioned in vault.

### 5.7 Mental Model Library

**Purpose:** Let Brett (and Polly) define customizable mental models that shape routing, tool selection, and response style.

**Mental model schema:**

```json
{
  "model_id": "minimalist-architect",
  "name": "Minimalist Architect",
  "description": "Favor small, composable components. Reject sprawl. Require explicit tradeoff analysis.",
  "routing_biases": {
    "local_preference": 0.9,
    "skill_reuse_preference": 0.9,
    "frontier_exploration_threshold": 0.7
  },
  "prompt_inject": "You are a minimalist architect. Before adding a component, explain what you removed or what existing component it replaces.",
  "applies_to_domains": ["architecture", "coding", "tool-design"],
  "active_by_default": false
}
```

**Integration points:**

- Router adds `mental_model_fit` to coverage probes.
- Mode Controller can attach a mental model to a named mode.
- CSDS can develop new mental models through conversation.

### 5.8 Conversational Self-Development Shell (CSDS)

**Purpose:** Let Brett chat with Polly to develop new Polly features *inside* Polly.

**Supported intents:**

| Intent | Example utterance | Result |
|--------|-------------------|--------|
| `define_skill` | "Polly, make a skill that audits my vault weekly." | Draft skill in Skill Workshop |
| `define_mental_model` | "I want a ‘paranoid reviewer’ mental model." | Draft mental model |
| `define_procedure` | "Create a morning briefing procedure." | Draft procedure |
| `tune_router` | "Always use frontier for image generation." | Update router rule |
| `report_metric` | "Show my cloud dependency this week." | Query metrics |
| `reflect` | "What patterns have you noticed this week?" | Pattern Foundry summary |

**Shell protocol:**

```
User intent → Parser → Intent classifier → Draft generator → Validation sandbox
                                                          ↓
                                                    Human approval
                                                          ↓
                                                    Skill Workshop / config update
```

**Anti-sprawl rule #1 (from Fable 5):** Any runtime patch generated through CSDS *must* be paired with an upstream fix ticket. The runtime patch is the bandage; the upstream fix removes the bandage.

### 5.9 Metrics & Audit

**Dual-axis autonomy metric:**

```
cloud_dependency_ratio = cloud_tokens / total_tokens
personalization_reuse_coefficient = (skill_invocations + procedure_runs + vault_hits)
                                   / total_requests
combined_autonomy_score = (1 - cloud_dependency_ratio) * personalization_reuse_coefficient
```

**Dashboard metrics:**

| Metric | Definition | Target |
|--------|------------|--------|
| `cdr` | Cloud dependency ratio | < 0.20 |
| `prc` | Personalization/reuse coefficient | > 0.60 |
| `local_first_success_rate` | Local-only requests completed without escalation | > 0.85 |
| `skill_growth_rate` | New live skills per week | 1–3 |
| `pattern_yield` | Patterns proposed / patterns approved | > 0.50 |
| `recovery_time` | Failed delivery → runtime patch + upstream ticket | < 24 h |
| `persona_drift_score` | Consistency engine flags per week | < 2 |
| `mode_switch_rate` | Mode switches per 100 sessions | < 10 |

---

## 6. Skill Workshop Integration

### 6.1 Skill Lifecycle

```
Signal (Pattern Foundry / CSDS / manual)
   │
   ▼
Draft proposal (skill_workshop:create)
   │
   ▼
Validate:
  - schema compliance
  - shadow run
  - persona consistency check
  - SOUL boundary check
   │
   ▼
Pending proposal (skill_workshop:inspect)
   │
   ▼
Approve (skill_workshop:apply) → live skill
   │
   ▼
Version & monitor
   │
   ▼
Deprecate / quarantine if drift or obsolescence
```

### 6.2 Skill Manifest Schema

```json
{
  "$schema": "polly-skill-v1",
  "skill_id": "persona-health-check",
  "name": "Persona Substrate Health-Check",
  "description": "Audit agent behavior against declared persona substrate.",
  "version": "1.0.0",
  "domain_tags": ["ops", "audit", "persona"],
  "owner_agent": "ops-coordinator",
  "autonomy_level": "propose_only",
  "source": {
    "type": "pattern-extraction",
    "pattern_id": "persona-drift-detection",
    "promoted_date": "2026-07-01"
  },
  "files": [
    {"role": "skill", "path": "SKILL.md"},
    {"role": "procedure", "path": "PROCEDURE.yml"},
    {"role": "test", "path": "tests/health-check.test.yml"}
  ],
  "integrations": {
    "router": false,
    "mode_controller": false,
    "pattern_foundry": true,
    "metrics": true
  }
}
```

### 6.3 First End-to-End R6 Test: Runtime-Patch / Upstream-Fix Cycle

**Scenario:** R6 (Skill Workshop Process) failed to deliver its own deliverables. The recovery is the first end-to-end test of the Skill Workshop + CSDS + anti-sprawl rule.

**Test flow:**

1. **Signal:** Workboard shows R6 deliverables missing. Pattern Foundry flags it.
2. **Runtime patch:** A subagent drafts the missing `skill-workshop-process.md` and any recovery skills via `skill_workshop:create`.
3. **Upstream fix:** A ticket/notes entry identifies the root cause in the process (e.g., “claimed card without disk deliverable,” “missing heartbeat/continuation”) and proposes a process amendment.
4. **Validation:** Shadow-run the amended process on a synthetic card.
5. **Approve:** Human approves the amended procedure skill.
6. **Metric:** `recovery_time` is recorded.

---

## 7. Data Schemas & Protocols

### 7.1 Polly Request Envelope

```json
{
  "session_id": "uuid",
  "channel": "webchat",
  "user": "brett",
  "mode": "local",
  "mode_source": "user_explicit",
  "mental_model": "minimalist-architect",
  "message": "...",
  "attachments": [],
  "context_hints": {
    "project": "polly",
    "vault_paths": ["projects/polly/.context/STATE.md"],
    "skill_ids": ["knowledge", "workboard"]
  },
  "router_decision": {
    "target": "local",
    "reason": "skill-exact-match",
    "confidence": 0.94
  }
}
```

### 7.2 Router Decision Log

```json
{
  "timestamp": "2026-07-02T04:00:00Z",
  "session_id": "uuid",
  "request_digest": "sha256:...",
  "mode": "local",
  "decision": {
    "target": "frontier",
    "reason": "model-capability-insufficient",
    "coverage": {
      "vault": 0.12,
      "skill": 0.00,
      "mental_model": 0.00,
      "model_capability": 0.33
    },
    "confidence": 0.81
  },
  "outcome": {
    "tokens_cloud": 12400,
    "tokens_local": 0,
    "success": true,
    "proposed_skill": "image-analysis-vault-import"
  }
}
```

### 7.3 Pattern Proposal Record

```json
{
  "pattern_id": "p-2026-07-02-001",
  "detected_at": "2026-07-02T04:00:00Z",
  "signals": [
    {"type": "tool_sequence", "count": 8, "sequence": ["web_search", "web_fetch", "skill_workshop:create"]},
    {"type": "file_edit", "count": 5, "file": "projects/polly/research/*.md"}
  ],
  "score": 0.87,
  "draft_skill_id": "research-sprint-brief-skill",
  "status": "pending_review"
}
```

### 7.4 Recovery Record

```json
{
  "incident_id": "r6-delivery-failure-2026-07-01",
  "detected_by": "workboard_runs",
  "runtime_patch": {
    "type": "skill_workshop:create",
    "artifact": "projects/polly/research/skill-workshop-process.md",
    "completed_at": "2026-07-02T05:00:00Z"
  },
  "upstream_fix": {
    "type": "procedure_amendment",
    "description": "Require disk deliverable before claiming skill-workshop card; add heartbeat/continuation gates.",
    "status": "pending_approval"
  },
  "recovery_time_hours": 7.0
}
```

---

## 8. Integration Points

### 8.1 OpenClaw Gateway

- Router integrates as a gateway pre-processor.
- Mode overrides travel through existing per-agent model/tool override mechanism.
- No gateway config changes in this artifact; integration spec only.

### 8.2 Vault / Obsidian

- All persistent Polly artifacts live in the vault under `20-Active/polly/`.
- Compression dictionaries are plain Markdown so humans can edit them.
- Metrics are dual-written to workspace and vault for review.

### 8.3 Workboard

- Every feature track maps to a Workboard card.
- CSDS can create cards via `workboard_create`.
- Recovery incidents are cards with `type: incident`.

### 8.4 MCP / Skills

- Polly skills are normal OpenClaw skills under `~/.agents/skills/` or ClawHub.
- Mental models and procedures are additional resource files within skill directories.

### 8.5 Cron / Continuation

- Pattern Foundry runs nightly.
- Metrics rollup runs daily.
- Persona Consistency Engine runs weekly.
- No cron entries are created by this report.

---

## 9. Tradeoff Analysis

### 9.1 Build vs. Adopt

| Component | Build | Adopt existing | Recommendation |
|-----------|-------|----------------|----------------|
| Prompt compression | Polly-Σ notation | LLMLingua-2 + Ollama KV quant | Adopt; wrap with Σ notation for auditability |
| Model routing | Polly-Router | PydanticAI/DSPy routers | Build lightweight router; keep data in vault |
| Agent framework | Custom on OpenClaw | PydanticAI, DSPy | Adopt patterns, not full framework |
| Memory | Vault + mem0-mcp | mem0 cloud / local sqlite | Use vault-first; mem0-mcp as optional bridge |
| Persona audit | Consistency Engine | Manual review | Build small skill first |
| Skill registry | Skill Workshop (existing) | ClawHub | Extend existing; integrate ClawHub search |

### 9.2 Local-First vs. Frontier-First Tensions

| Tension | Resolution |
|---------|------------|
| Cheap local vs. capable frontier | Default local; frontier only when coverage/capability insufficient. |
| Privacy vs. capability | Keep vault/sensitive context local. Use frontier only for non-sensitive, high-value exploration. |
| Speed vs. quality | `draft` mode favors speed; `review` mode favors quality. |
| Human oversight vs. autonomy | Autonomy ceiling per mode. Auto-merge only above confidence + proven reuse thresholds. |

### 9.3 Compression vs. Audibility

| Approach | Compression | Auditability | Use case |
|----------|-------------|--------------|----------|
| Raw vault chunks | Low | High | High-stakes decisions |
| Σ notation | Medium | High | Routine context packing |
| LLMLingua-2 tokens | High | Low | Background context pruning only |
| KV-cache quantization | High | Opaque | Inference-level, not semantic |

Recommendation: use Σ notation for semantic compression and LLMLingua-2/KV quant for mechanical efficiency. Never rely solely on opaque compression for decisions.

---

## 10. Prioritized Implementation Roadmap

### Phase 0 — Recovery & Foundation (Week 2)

- [ ] Complete R6 runtime patch: write `skill-workshop-process.md` and recovery skills.
- [ ] File upstream fix: amend Skill Workshop procedure to require disk deliverables + continuation gates.
- [ ] Define `modes.json` schema and primary modes.
- [ ] Define Polly-Σ grammar and initial dictionary.
- [ ] Update project `STATE.md` with this report as the governing artifact.

### Phase 1 — Router & Modes (Weeks 3–4)

- [ ] Implement Polly-Router as gateway pre-processor (spec-only in this report).
- [ ] Build model capability matrix and local benchmark suite.
- [ ] Wire Mode Controller into existing agent override mechanism.
- [ ] Add router decision logs and basic metrics (`cdr`, `local_first_success_rate`).

### Phase 2 — Compression & Context (Weeks 5–6)

- [ ] Integrate prompt compression (LLMLingua-2 or equivalent) behind Context Packer.
- [ ] Implement Σ notation writer/reader for vault notes and summaries.
- [ ] Benchmark local models across prompt lengths with and without compression.
- [ ] Add KV-cache quantization if Ollama/OllamaPro supports it.

### Phase 3 — Patterns & Skills (Weeks 7–9)

- [ ] Deploy Pattern Foundry nightly analyzer.
- [ ] Connect Pattern Foundry → Skill Workshop proposals.
- [ ] Implement procedure forge for recurring workflows.
- [ ] Validate first auto-proposed skill end-to-end.

### Phase 4 — Personas & Mental Models (Weeks 10–12)

- [ ] Add per-agent `PERSONA.md` manifests.
- [ ] Build Persona Consistency Engine skill.
- [ ] Create Mental Model Library and integration points.
- [ ] Run boundary-scenario audits and feed gaps into R2/R3.

### Phase 5 — Self-Development Shell (Weeks 13–16)

- [ ] Implement CSDS intent parser and draft generators.
- [ ] Enable conversational skill/mental-model/procedure creation.
- [ ] Implement anti-sprawl rule #1: runtime patch + upstream fix pairing.
- [ ] Run the first R6 end-to-end test (recovery of a future incident).

### Phase 6 — Measurement & Refinement (Ongoing)

- [ ] Build metrics dashboard (local JSONL + optional visualization).
- [ ] Tune thresholds using real data.
- [ ] Periodic deep audit: autonomy score, drift, recovery time.
- [ ] Publish selected Polly skills to ClawHub.

---

## 11. Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Router over-escalates to frontier | Capability matrix + weekly benchmark; human review of decisions. |
| Compressed context loses nuance | Σ notation keeps auditability; high-stakes decisions use expanded context. |
| Skill Workshop produces too many skills | Pattern scoring threshold; human approval gate; quarantine stale skills. |
| Persona drift undetected | Weekly consistency engine audit; per-agent manifests. |
| CSDS enables self-modification sprawl | Anti-sprawl rule #1; autonomy ceiling; mode_switch_requires_ack. |
| Metrics gaming | Combine `cdr` and `prc`; require outcome success, not just routing choice. |

---

## 12. Glossary

| Term | Definition |
|------|------------|
| CDR | Cloud-Dependency Ratio — fraction of tokens handled by frontier models. |
| PRC | Personalization/Reuse Coefficient — fraction of work handled by skills, procedures, and vault hits. |
| Σ notation | Polly compression notation for readable, auditable context/pattern storage. |
| CSDS | Conversational Self-Development Shell — chat interface for evolving Polly. |
| Mode | Named operating posture (local, frontier, review, draft) with model/tool/prompt overrides. |
| Mental Model | User-defined lens that biases routing and response style. |
| Substrate | SOUL/IDENTITY/DOMAIN/TOOLS/PROCEDURES/PERSONA files that ground agent behavior. |
| Anti-sprawl rule #1 | Every runtime patch must be paired with an upstream fix. |

---

## 13. Research Notes & Sources

- **PydanticAI** — validated the agent-as-container model (instructions, tools, deps, model settings, capabilities). Reinforces that Polly modes can be thin override layers.
- **DSPy** — confirms value of programmable, self-improving LM pipelines; useful for optimizer/evaluator patterns but likely too heavy to adopt wholesale.
- **Mem0 MCP** — memory server pattern; public archive means we should rely on vault-first memory and treat mem0 as optional bridge.
- **LLMLingua-2 / KV quantization** — proven mechanical compression; Polly-Σ adds semantic auditability on top.
- **Anthropic computer-use docs** — frontier agents can operate desktop/browser; Polly should route such tasks to frontier and capture learned procedures.
- **OpenClaw existing files** — `SOUL.md`, `AGENTS.md`, `PROCEDURES.md`, `DOMAIN.md`, `TOOLS.md` already provide the substrate. This architecture extends rather than replaces them.
- **Fable 5 critique** — corrected several Week 1 deflations and identified recovery-as-first-rule.

---

## 14. Delivery Note

**What this report contains:**

A single, architecturally complete design that merges Brett’s original Polly vision, the Week 1 research tracks (R1–R6), and the Fable 5 critique. It specifies components, data flows, schemas, APIs, protocols, integration points, metrics, tradeoffs, and a 16-week phased roadmap.

**Key architectural decisions embedded:**

1. Compression language is **Polly-Σ**, a human-auditable notation layered on top of mechanical compression (LLMLingua-2 / KV quant).
2. Progressive autonomy is measured by **two axes**: cloud-dependency ratio and personalization/reuse coefficient.
3. **Recovery from failure** is the first anti-sprawl rule: every runtime patch must have an upstream fix.
4. **Customizable mental models** and **conversational self-development** are restored as first-class components.
5. **Skill Workshop** is the central factory for reusable agent behavior; **Pattern Foundry** and **Procedure Forge** feed it.

**Decisions Brett needs to make:**

1. **Approve the dual-axis autonomy metric** (CDR + PRC) or prefer a single metric?
2. **Approve the four initial modes** (`local`, `frontier`, `review`, `draft`) and their default model/tool targets.
3. **Choose the first Phase 0 action:** write `skill-workshop-process.md` and recovery skills, or delegate to a specialist agent?
4. **Decide on mechanical compression:** adopt LLMLingua-2, or another tool? (OllamaPro may already provide KV-cache controls.)
5. **Set auto-merge threshold** for Skill Workshop proposals: high-confidence only, or always require human approval?
6. **Prioritize ClawHub integration:** should selected Polly skills be published/shared?

**Next step recommended:** Create Workboard cards for Phase 0 and assign them; this report becomes the governing reference for all six tracks.
