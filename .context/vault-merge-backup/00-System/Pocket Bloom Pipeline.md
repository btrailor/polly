---
title: "Pocket Bloom Pipeline"
created: 2026-08-17
updated: 2026-08-17
domain: system
stage: sop
tags:
  - infrastructure
  - automation
  - pocket-ai
  - bloom-pipeline
  - livesync
  - openclaw
aliases:
  - pocket-bloom
---

# Pocket Bloom Pipeline

*Automated filing system that transforms Pocket.ai conversation exports into properly classified, frontmatter-bearing vault notes.*

---

## Overview

The Pocket Bloom Pipeline solves a specific silo problem: **Pocket.ai captures knowledge during commutes and walks, but that knowledge dies inside the Pocket app if it never reaches the vault.** Pocket.ai produces structured conversation folders — `transcript.md`, `summary.md`, `mindmap.md`, `action-items.md` — but these land in `/pocket/Conversations/` as raw, unfilerable material with no frontmatter, no domain classification, and no graph connections.

The pipeline automates the journey from raw conversation export to bloomed vault note. It reads each conversation, classifies its content using an AI agent (not keyword matching), splits multi-topic conversations across domains, writes notes with valid frontmatter to the correct domain folders, archives the raw transcripts, and cleans the pocket inbox after a retention window.

This is a specialized branch of the general [[VAULT_CONVENTIONS]] Bloom Pipeline — optimized for the multi-file, multi-domain structure of Pocket.ai exports rather than single-file captures.

---

## Architecture

```
Pocket.ai (phone)
       ↓
   LiveSync (WebDAV → NAS vault)
       ↓
   /pocket/Conversations/YYYY-MM-DD/<title>/
       ├── transcript.md
       ├── summary.md
       ├── mindmap.md
       └── action-items.md
       ↓
   pocket-bloom trigger
   (daily cron 07:00 OR --run-now)
       ↓
   pocket-bloom agent reads all files per conversation
       ↓
   ┌──────────────────┼──────────────────┐
   ↓                  ↓                  ↓
   summary →         action-items →     mindmap →
   split by topic    per-item route     fold into summary
   classify each     (skip completed)   or standalone note
   fragment
   ↓                  ↓                  ↓
   write domain      write project/     write map note
   notes with        idea notes         (only if novel)
   frontmatter
   ↓                  ↓                  ↓
   └──────────────────┴──────────────────┘
       ↓
   transcript.md → 10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/
       ↓
   mark conversation "bloomed" in state DB
       ↓
   clean /pocket inbox after 14-day retention
       ↓
   reindex Knowledge Skill
```

**Data flow direction:** Phone → LiveSync → NAS vault → pocket-bloom agent → domain folders + archive. The sync is one-directional from the phone side; a Mac-side trigger is needed to pull phone notes through LiveSync into the vault. The daily cron serves as that trigger.

---

## Components

| Component | Path | Purpose |
|-----------|------|---------|
| **Cron wrapper** | `~/.openclaw/workspace/scripts/crons/pocket-bloom.sh` | Trigger, lock file, state DB I/O, Knowledge Skill reindex, Telegram stdout. Flags: `--run-now`, `--backlog`, `--cleanup --retention-days=N`, `--auto-cleanup` |
| **State DB** | `~/.openclaw/workspace/system/pocket-bloom-state.jsonl` | JSONL tracking processed conversations: `conversation_id`, `status` (pending/processing/bloomed/partial/needs-review), `outputs[]`, `archive_path`, `model`, timestamps |
| **Classification prompt** | `~/.openclaw/workspace/system/pocket-bloom-prompt.md` | Stable prompt template encoding domain vocabulary, splitting rules, frontmatter schema, filing conventions, durable-fragment test |
| **OpenClaw cron job** | "Pocket Bloom — Daily Filing" (ID: `361581da-a007-4728-a53f-5ffb3238de22`) | Schedule `0 7 * * *` America/Detroit, Telegram delivery to topic 3 (systems), `--auto-cleanup` flag |
| **Knowledge Skill reindex** | Post-bloom step in cron wrapper | Reindexes the Knowledge Skill so newly bloomed notes are searchable for dedup in future runs |
| **Archive manifest** | `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/pocket-manifest.json` | Per-conversation audit trail: original path, bloomed date, output note paths, model used, errors |

---

## Bloom Pipeline Stages

The Pocket Bloom Pipeline follows the two-stage model defined in [[VAULT_CONVENTIONS]], adapted for Pocket.ai's multi-file conversation structure.

### Stage 1 — Raw Ingest

When LiveSync pulls a Pocket conversation into the vault, it lands as-is:

- No frontmatter on any file
- Files: `transcript.md`, `summary.md`, `mindmap.md`, `action-items.md`
- Location: `/pocket/Conversations/YYYY-MM-DD/<title>/`

The conversation folder is the raw-ingest unit. No separate `raw-ingest` note is created — Pocket already gives us structured files. The state DB tracks which folders have been processed.

### Stage 2 — Bloom

The pocket-bloom agent performs the bloom:

1. Read the full conversation bundle (all 4 files)
2. Identify durable fragments using the six-month test: *"Would I want to find this again in six months?"*
3. For each durable fragment:
   - Choose domain, stage, title, tags
   - Search Knowledge Skill for duplicates
   - If duplicate exists → merge or link, don't create
   - If new → write note with valid frontmatter and 2+ wikilinks
4. Move `transcript.md` to `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/`
5. Write manifest JSON alongside archived transcript
6. Record conversation as `bloomed: YYYY-MM-DD` in state DB

### Stage 3 — Cleanup / Archive

After a 14-day retention window, bloomed conversation folders are deleted from `/pocket/Conversations/`. Transcripts and manifests in `10-Archive/` are kept indefinitely.

---

## Classification Logic

The classifier is an **AI agent that reads content**, not a keyword matcher.

### Why an agent, not heuristics

Keywords fail on conversations like *"Unifying OpenClaw Routing Layers"* (Grids + Sigils) or *"Amanda Ripley Conflict Masterclass"* (Scrolls + Work). Stages (`principle` vs `sop` vs `evaluation`) are semantic, not lexical. A conversation about "lock change AppScript automation" is Sigils (the code) and Grids (the workflow system) in the same breath.

### What the agent decides

For each conversation, the agent determines:

1. What **domain** each fragment belongs to
2. What **stage** it represents (principle, sop, reference, project, etc.)
3. Whether it duplicates an existing vault note
4. Whether the summary should be **split** into multiple notes (cross-domain)

### Splitting rules

- **Summary splits:** If a summary has multiple sections covering unrelated domains, split each into its own note. If a section mixes domains (e.g., code + system architecture), split into one Sigils note and one Grids note, cross-linked. Single coherent topic → one note.
- **Action item splits:** Each unchecked `- [ ]` item is a candidate fragment, routed independently based on target project/domain. **Completed (checked-off) action items are ignored** — no notes created for them. Ephemeral items ("buy milk") are archived, not bloomed.
- **Mindmap handling:** By default, mindmap content is **folded into the relevant bloomed summary note**. A standalone mindmap note is created **only** when it captures a novel way of thinking about a topic that goes beyond the summary's structure. When in doubt, fold it in.

### Models

- **Primary:** `ollamapro/glm-5.2` — good at structured output and classification
- **Fallback:** `ollamapro/kimi-k2.7-code` — used when primary returns low-confidence or invalid JSON
- **Design goal:** The classification logic is documented as a **repeatable skill procedure**, not hardcoded to one model. Model selection is a runtime parameter. The ultimate goal is a `skill_workshop` proposal that any sufficiently capable local model can execute.

---

## Filing Rules

### Frontmatter Schema

All Pocket-bloomed notes use the canonical schema from [[VAULT_CONVENTIONS]] plus Pocket-specific provenance fields:

```yaml
---
title: "Note Title"
created: YYYY-MM-DD
updated: YYYY-MM-DD
domain: grids
stage: principle
status: active           # required for project notes
maturity: seed           # required for project notes
tags:
  - openclaw
  - routing
aliases: []
pocket_source: pocket-ai
pocket_conversation_date: 2026-08-13
pocket_conversation_title: "Unifying OpenClaw Routing Layers"
pocket_fragment_source: summary.md
bloomed: 2026-08-17
---
```

**Required for all Pocket-bloomed notes:** `title`, `created`, `domain`, `stage`, `tags`, `pocket_source`, `pocket_conversation_date`, `pocket_conversation_title`, `pocket_fragment_source`, `bloomed`

**Required for project/action-item notes:** `status`, `maturity`

**Required for map notes:** `mutable: true`, `as-of`

### Domain Vocabulary

Notes are filed to the actual vault domain folders, not stale aliases:

| Folder | `domain` value | Content |
|--------|----------------|---------|
| `01-Sigils` | `sigils` | Code, scripts, APIs, tooling |
| `02-Signals` | `signals` | Audio, synthesis, performance |
| `03-Scrolls` | `scrolls` | Writing, essays, pedagogy |
| `04-Glyphs` | `glyphs` | Visual work, design |
| `05-Grids` | `grids` | Systems, workflows, infrastructure |
| `20-Active` | varies | Active projects |
| `30-Ideas` | varies | Seeds; `stage: idea` |
| `40-Learning` | varies | Curricula; `stage: curriculum` |
| `50-MartialArts` | `martial-arts` | Kenpo, training |
| `Projects/` | `project` | Cross-domain project notes |
| `Work/` | `work` | Employment / Northwood / UMich operational notes |

### Naming Conventions

- **Knowledge/principle/sop/evaluation/reference/orientation notes:** Claim-shaped Title Case, e.g., `OpenClaw Routing Needs a Source-of-Truth Document.md`
- **Project notes:** Named after the project, e.g., `Syntaxis.md`
- **Idea notes:** Short descriptive title
- **Map notes:** System name + "Mindmap", e.g., `Unifying OpenClaw Routing Layers Mindmap.md`
- **No date prefix** in domain folders (dates carried in frontmatter)
- **Duplicate disambiguation:** Append `-2`, `-3`, or date suffix

### Transcript Archive

```
10-Archive/pocket-transcripts/YYYY-MM-DD/<conversation-title>/
  ├── transcript.md
  └── pocket-manifest.json
```

The manifest records original pocket path, bloomed date, every output note path and fragment source, model used, and any errors.

### Completed Action Items

Completed (checked-off) action items are **ignored**. They are not appended to project notes, not given their own notes, and not tracked. Only unchecked items are candidates for blooming.

### Mindmap Handling

Fold mindmap content into the relevant bloomed summary note by default (embed or append as a section). Create a standalone `map` note **only** when the mindmap captures a novel way of thinking about a topic. Not every mindmap warrants a standalone note.

---

## LiveSync

Pocket.ai conversations sync from the phone to the NAS vault via **Obsidian LiveSync** (WebDAV-based). The sync is configured to pull phone-side changes into the vault at `/pocket/Conversations/`.

**One-directional sync issue:** During initial setup, we discovered that LiveSync's pull from phone → NAS is not automatically triggered — a Mac-side process is needed to prompt the sync and then process the pulled files. The daily cron job at 07:00 serves this dual purpose: it triggers the LiveSync pull and then runs the bloom pipeline on whatever new conversations have arrived.

This means there is an inherent latency between a Pocket conversation happening and it being bloomed — up to 24 hours if relying solely on the cron. The `--run-now` flag provides on-demand processing for immediate filing after high-value conversations.

---

## Cleanup

### Pocket Inbox Retention

**14-day retention** after successful blooming. Conversation folders in `/pocket/Conversations/` are deleted only when:

1. `status: bloomed` in the state DB
2. A manifest exists in the archive
3. 14 days have passed since blooming

The 14-day buffer allows manual recovery if the agent misfiles something. Pocket.ai occasionally produces bad summaries; the raw files remain the source of truth during this window.

### Archive Retention

Transcripts and manifests in `10-Archive/pocket-transcripts/` are kept **indefinitely**. They are small (text files) and provide a complete audit trail. Optional annual compression into `.by-year/YYYY.tar.gz` if the folder grows large.

### Failure Handling

| Failure | Behavior |
|---------|----------|
| Agent can't classify | Mark `status: needs-review`, do not delete, send Telegram alert |
| Partial bloom | Mark `status: partial`, leave source files, list successes and failures in manifest |
| Duplicate detection false positive | Agent prefers "create with link" over silent merge when uncertain |
| LLM unreachable | Mark `status: pending`, retry next cron run |
| Transcript move fails | Do not mark bloomed; alert |

**Critical rule:** Never delete from `/pocket` unless `status: bloomed` AND retention window passed AND manifest exists in archive.

### Cleanup Command

```bash
~/.openclaw/workspace/scripts/crons/pocket-bloom.sh --cleanup --retention-days=14
```

Runs as part of the daily cron when `--auto-cleanup` is enabled.

---

## Backlog Run

The initial bulk run was executed on **2026-08-17** to process the 47 existing unfiled Pocket conversations that had accumulated before the pipeline was built.

### Results

| Metric | Value |
|--------|-------|
| Conversations processed | 12 |
| Notes written | 15 |
| Transcripts archived | 12 |
| Manifests created | 12 |
| State DB entries | 12 |
| Failures | 0 |
| Domains written to | 4 (01-Sigils, 03-Scrolls, 05-Grids, Work) |

### Notes by Domain

| Domain | Count | Notes |
|--------|-------|-------|
| 01-Sigils | 2 | Loom Pipeline SOP, Syntaxis Lexicon principle |
| 03-Scrolls | 2 | Healthy Conflict principle, Ancestral Knowledge principle |
| 05-Grids | 3 | Pocket Device reference, Commute Workflow principle, OpenClaw Routing principle |
| Work | 8 | Northwood Documentation, Key Box Audit, OA Scheduling, STAR Interview Prep, Conflict Framework, Academic Advisor Pivot, Proximity principle, Key Packet Audit SOP |

### Rules Applied

- All completed action items ignored — no notes created for them
- All mindmaps folded into summary notes — none met the "novel way of thinking" threshold for standalone notes
- Every note has at least 2 `[[wikilinks]]`
- Every domain note ends with hub footer (`*Domain: [[00_Grids Hub]]*`, etc.)
- Claim-shaped titles used for all knowledge/principle notes
- Valid YAML frontmatter with all required Pocket provenance fields
- No existing notes overwritten — all filenames are new
- Transcripts archived to `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/`
- Manifest JSON written alongside each archived transcript

Full per-conversation breakdown is in the [backlog run report](file:///Users/brettgershon/.openclaw/workspace/projects/bloom-pipeline/backlog-run-report.md).

---

## Cron Schedule

| Property | Value |
|----------|-------|
| **Job name** | Pocket Bloom — Daily Filing |
| **Cron ID** | `361581da-a007-4728-a53f-5ffb3238de22` |
| **Schedule** | `0 7 * * *` (daily 07:00 EDT) |
| **Telegram delivery** | Topic 3 (systems) |
| **Delivery mode** | Announce |
| **Auto-cleanup** | Enabled (`--auto-cleanup` flag) |

### On-Demand

```bash
~/.openclaw/workspace/scripts/crons/pocket-bloom.sh --run-now
```

Processes new unfiled conversations immediately. Useful after a high-value conversation when you don't want to wait for the morning cron.

### Backlog Mode

```bash
~/.openclaw/workspace/scripts/crons/pocket-bloom.sh --backlog
```

Processes all unfiled conversations regardless of date. Used for the initial bulk run; not needed for routine operation.

---

## Decisions Log

All open questions resolved 2026-08-17 by Brett:

| # | Question | Decision |
|---|----------|----------|
| 1 | Cleanup retention period | **14 days** after blooming — two-week recovery buffer |
| 2 | Mindmap handling | Fold into summary note by default; standalone note **only** when it captures a novel way of thinking |
| 3 | Completed action items | **Ignore** — do not append to project notes or create new notes |
| 4 | Edit detection (reprocessing edited conversations) | **Phase 2 feature** — requires content hashing or mtime tracking; not blocking Phase 1 |
| 5 | Classifier model | Primary: `ollamapro/glm-5.2`. Fallback: `kimi-k2.7-code`. Goal: model-agnostic skill procedure, not hardcoded to one model |
| 6 | Telegram routing | **Topic 3 (systems)** confirmed for cron delivery |
| 7 | Existing 47-file backlog | **Process as a backlog run** — initial run handles all existing unfiled conversations, not just new ones going forward |

---

## Related

- [[VAULT_CONVENTIONS]] — canonical source of truth for domains, stages, frontmatter, and the general Bloom Pipeline
- [[00_Grids Hub]] — domain hub for systems/infrastructure notes (where most Pocket pipeline notes land)
- [[00_Sigils Hub]] — domain hub for code/tooling notes
- [[00_Scrolls Hub]] — domain hub for writing/pedagogy notes
- [[00-System/state-of-play]] — current vault system state

---

*Domain: 00-System*