---
title: "Polly Write Path Specification — Where Ideas Live and When They Move"
created: 2026-05-22
domain: grids
stage: active
tags:
  - polly
  - write-path
  - conventions
  - vault
  - memory
  - organization
aliases:
  - "Where to write things"
  - "Polly file organization"
  - "Write path spec"
status: active
---

# Polly Write Path Specification — Where Ideas Live and When They Move

*A decision protocol for Brett and Polly. Replaces ad-hoc "where should this go?" with explicit routing rules.*

## The Problem

Right now, work product lands in arbitrary places:
- Vault notes (domain folders, active projects, daily notes)
- `MEMORY.md` (durable facts, preferences, decisions)
- Daily memory (`memory/YYYY-MM-DD.md`)
- Workspace files (scripts, configs, scratchpads)
- Agent workspaces (`~/.openclaw/agents/*/workspace/`)
- Discord messages
- Uncommitted thoughts in chat

There is no canonical routing layer. The result: duplication, drift, orphan files, and the constant question "where did I put that?"

## The Solution: A Write Path Router

Every piece of information that Polly or Brett produces must pass through a routing decision. This spec defines the decision tree.

---

## Decision Tree

### Question 1: Time Horizon — How long does this matter?

```
Is this relevant beyond the current conversation?
    │
    ├── NO → Session-only (ephemeral, don't persist)
    │         └─ Lives in: chat transcript only
    │
    └── YES → Continue to Question 2
```

**Examples:**
- "Try this command" → Session-only
- "I prefer tabs over spaces" → Continue (preference)
- "Let's debug this error" → Session-only (unless the fix is generalizable)

---

### Question 2: Actionability — Is this a task, a fact, or a project?

```
What is the nature of this information?
    │
    ├── TASK / REMINDER → Continue to Question 3 (Life Orchestrator)
    │
    ├── FACT / PREFERENCE / DECISION → MEMORY.md
    │         └─ Lives in: MEMORY.md (durable registry)
    │
    ├── PROJECT (has goals, deliverables, timeline) → Continue to Question 4
    │
    ├── KNOWLEDGE (reference, technique, framework) → Continue to Question 5
    │
    └── RAW CAPTURE (bookmark, export, dump) → Raw Ingest (Bloom Pipeline)
              └─ Lives in: vault domain folder with stage: raw-ingest
```

**Examples:**
- "I prefer Kimi over Claude for coding" → MEMORY.md
- "Build a Polly Router" → Project
- "Norns softcut voice allocation pattern" → Knowledge
- "Exported chat transcript from session" → Raw Ingest

---

### Question 3: Life Orchestrator (Tasks & Reminders)

```
Is this time-sensitive or calendar-bound?
    │
    ├── YES → Calendar / Reminders system
    │         └─ Lives in: Apple Reminders, Calendar, or cron job
    │
    └── NO → Is this a routine or habit?
              │
              ├── YES → Routine registry
              │         └─ Lives in: vault `05-Grids/Routines.md`
              │
              └── NO → Task list for current project
                        └─ Lives in: project note in `20-Active/`
```

**Examples:**
- "Doctor appointment next Tuesday" → Calendar
- "Daily morning briefing at 7am" → Cron job
- "Weekly vault cleanup" → Routine registry
- "Fix Polly Router QMD fallback" → Task in `20-Active/Polly Router.md`

---

### Question 4: Project Routing

```
Is this an active project with a defined goal?
    │
    ├── YES → Is there already a project note?
    │         │
    │         ├── YES → Append to existing project note
    │         │         └─ Lives in: `20-Active/<Project>.md`
    │         │
    │         └── NO → Create new project note
    │                   └─ Lives in: `20-Active/<New Project>.md`
    │
    └── NO / COMPLETED → Archive
              └─ Lives in: `10-Archive/<Project>.md` or domain folder
```

**Project note frontmatter:**
```yaml
---
title: "Project Name"
created: YYYY-MM-DD
domain: sigils
stage: active
maturity: sprouting
tags: [polly, router, infrastructure]
---
```

**Examples:**
- "Polly Router v1.0.0 release" → `20-Active/Polly Router.md`
- "Completed: Discord integration" → Move to `10-Archive/Polly Router.md`

---

### Question 5: Knowledge Routing

```
Is this generalizable knowledge (reference, technique, framework)?
    │
    ├── YES → Is there already a note on this topic?
    │         │
    │         ├── YES → Update existing note
    │         │         └─ Lives in: Domain folder (`01-Sigils/`, `02-Signals/`, etc.)
    │         │
    │         └── NO → Create new knowledge note
    │                   └─ Lives in: Appropriate domain folder
    │
    └── NO / EPHEMERAL → Raw Ingest (don't bloom)
```

**Knowledge note frontmatter:**
```yaml
---
title: "Claim-Shaped Title Here"
created: YYYY-MM-DD
domain: sigils
stage: mature
tags: [technique, reference]
---
```

**Examples:**
- "How to structure FAISS HNSW indexes" → `01-Sigils/FAISS HNSW Indexing.md`
- "Norns softcut voice allocation pattern" → `02-Signals/Norns Softcut Voice Allocation.md`
- "4-pillar creative process" → `05-Grids/4-Pillar Creative Process.md`

---

### Question 6: Daily Memory

```
Is this a record of today's activities, decisions, or context?
    │
    ├── YES → Daily memory note
    │         └─ Lives in: `memory/YYYY-MM-DD.md`
    │
    └── NO → Not daily memory
```

**Daily memory is NOT:**
- A project status update (goes to project note)
- A knowledge discovery (goes to domain folder)
- A durable preference (goes to MEMORY.md)

**Daily memory IS:**
- "Today I fixed the Polly Router vault probe"
- "Decided to use bge-large-en over Qwen3 embeddings"
- "Session with subagent X produced Y"

**Format:**
```markdown
# Memory — YYYY-MM-DD

## Session: Brief Description

### Completed
- Thing 1
- Thing 2

### Decisions
- Decision A (reasoning)

### Open Items
- Blocked on X
```

---

## Summary Table: Where Things Go

| Content Type | Destination | Frontmatter | Review Cadence |
|---|---|---|---|
| **Preference / Fact / Decision** | `MEMORY.md` | None (flat list) | Weekly (promotion) |
| **Task / Reminder** | Calendar / Reminders / Project note | — | Daily |
| **Routine / Habit** | `05-Grids/Routines.md` | — | Monthly |
| **Active Project** | `20-Active/<Project>.md` | `stage: active`, `maturity:` | Weekly |
| **Completed Project** | `10-Archive/<Project>.md` | `stage: archived` | Quarterly |
| **Knowledge / Reference** | Domain folder (`01–05/`) | `stage: mature` | Ad-hoc |
| **Raw Capture** | Domain folder, `stage: raw-ingest` | `stage: raw-ingest` | Bloom Pipeline |
| **Daily Activities** | `memory/YYYY-MM-DD.md` | None | Auto (daily) |
| **Ephemeral / Debug** | Session only (no persist) | — | — |

---

## The Janitor Protocol

To prevent workspace clutter, implement a **Janitor** process:

### Weekly Cleanup (Automated)

| Check | Action | Destination |
|---|---|---|
| Workspace files older than 7 days | Review — keep or delete? | Keep → project note; Delete → trash |
| Memory files older than 30 days | Promote to MEMORY.md | `MEMORY.md` |
| Raw-ingest notes older than 14 days | Bloom or archive | Bloomed → domain folders; Archive → `10-Archive/` |
| Orphan workspace files | Delete or re-home | Project note or delete |

### Monthly Audit (Manual or Delegated)

1. **Workspace scan**: List all files in `~/.openclaw/workspace/` older than 30 days
2. **Vault drift check**: Notes without frontmatter, duplicate titles, empty files
3. **Memory promotion**: Daily memory → MEMORY.md for durable facts
4. **Project staleness**: Active projects with no updates in 30 days → flag for archival

### The Janitor Agent

Create `the-janitor` agent with:
- **SOUL**: "You maintain file system hygiene. You scan, flag, and clean. You never delete without confirmation."
- **Tools**: `read`, `write`, `exec` (for find/ls), `wiki_search`
- **Heartbeat**: Weekly cron job — `Scan workspace and vault for drift`

---

## Enforcement

### For Brett (Human)

- Before creating any new file, ask: "Which bucket does this belong in?"
- Use the decision tree above
- Prefer updating existing notes over creating new ones
- Frontmatter is mandatory for all vault notes

### For Polly (Agent)

- Every `write` operation must include a `destination` rationale
- When producing work product, route it immediately (don't defer)
- If unsure, ask Brett: "Should this go to MEMORY.md, a project note, or daily memory?"
- The Janitor agent runs weekly — don't wait for clutter to accumulate

### For Subagents

- Subagents write to their workspace by default
- The Janitor reviews subagent workspaces weekly
- Durable work product gets promoted to vault by the Janitor (with Brett confirmation)

---

## Open Questions

1. **Should daily memory auto-promote to MEMORY.md?** Or should MEMORY.md be human-curated?
2. **How aggressively should the Janitor delete?** Flag-only, or auto-delete after confirmation?
3. **Should there be a "staging" folder** for things not yet routed? (Risk: becomes a dumping ground)
4. **What about Discord messages?** Are they ephemeral, or should they be captured to daily memory?
5. **How do we handle the existing clutter?** Big-bang cleanup, or incremental as-we-go?

---

## Related

- [[VAULT_CONVENTIONS.md]] — folder structure, naming, frontmatter schema
- [[Polly Vision Requires Five Parallel Workstreams to Move From Aspirational to Operational]] — Workstream 2 (Infrastructure Guardian)
- [[KNOWLEDGE_WRITE_PATH.md]] — spec'd write pipeline (from Knowledge Skill)
- [[the-janitor]] — agent workspace (create if not exists)

*Domain: [[00_Grids Hub]]*