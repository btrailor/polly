# Pocket → Bloom Pipeline — Automation Design Document

**Status:** Design finalized — all open questions resolved 2026-08-17  
**Author:** OpenClaw agent (subagent: bloom-pipeline design)  
**Date:** 2026-08-17  
**Owner:** Brett Gershon  

---

## 0. Executive Summary

This document defines a production-ready automation that turns raw `Pocket.ai` conversation exports into properly filed, frontmatter-bearing Obsidian notes using the vault's Bloom Pipeline conventions.

**Scope:**
- Input: `/pocket/Conversations/YYYY-MM-DD/<conversation-title>/`
- Output: bloomed notes in canonical domain folders + archived transcripts + cleaned pocket inbox
- Non-goal: rewriting the Pocket.ai app or the LiveSync mechanism (assumed working)

**Key design decisions from Brett, captured here:**
1. Split `summary.md`, `mindmap.md`, and `action-items.md` into separate vault notes.
2. Route a single conversation's fragments to **multiple domains** when content is cross-domain.
3. Link `mindmap.md` and `action-items.md` back to the bloomed summary note **only when directly related**.
4. Archive raw `transcript.md` files; do not file them as domain knowledge.
5. Clean the `/pocket` inbox after successful filing (14-day retention).
6. Include mindmap content within the relevant bloomed summary note by default; create a standalone mindmap note **only** when it captures a novel way of thinking about a topic.
7. Ignore completed (checked-off) action items; do not append to project notes.
8. Process the existing 47-file backlog as an initial bulk run.

**Recommendation:** Build a **dedicated `pocket-bloom` agent/script pair** rather than extending `bloom-captured.sh`. The existing script is optimized for single-file captures in `20-Active/captured/` with old, wrong domain names; Pocket conversations have a multi-file, multi-domain structure that needs a different data model.

---

## 1. Pipeline Overview

### 1.1 Data Flow

```
Pocket.ai → iCloud/WebDAV → LiveSync pull
                                    ↓
                    /pocket/Conversations/YYYY-MM-DD/<title>/
                          ├── transcript.md
                          ├── summary.md
                          ├── mindmap.md
                          └── action-items.md
                                    ↓
                         pocket-bloom trigger
                  (daily cron OR manual / on-demand)
                                    ↓
            pocket-bloom agent reads all 4 files per conversation
                                    ↓
            ┌───────────────────────┼───────────────────────┐
            ↓                       ↓                       ↓
   summary → split by topic   action-items → per-item    mindmap → linked
   classify each fragment      classify by target         or standalone
   write domain notes          write project/idea notes   write map/outline
            ↓                       ↓                       ↓
   update pocket manifest      update pocket manifest     update pocket manifest
            └───────────────────────┴───────────────────────┘
                                    ↓
            transcript.md → 10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/
                                    ↓
            mark conversation "bloomed" in state file
                                    ↓
            optional: clean /pocket inbox after retention window
                                    ↓
            reindex Knowledge Skill
```

### 1.2 Inputs

| Source | Path | Format | Notes |
|--------|------|--------|-------|
| Pocket conversations | `/Volumes/polly-workspace/vault/pocket/Conversations/YYYY-MM-DD/<title>/` | Markdown, no frontmatter | Up to 4 files per conversation; spaces in folder names |
| State database | `~/.openclaw/workspace/system/pocket-bloom-state.jsonl` | JSONL | Tracks processed conversations and individual fragments |
| Vault conventions | `/Volumes/polly-workspace/vault/VAULT_CONVENTIONS.md` | Markdown | Source of truth for domains, stages, frontmatter |

### 1.3 Outputs

| Output | Destination | Stage |
|--------|-------------|-------|
| Summary fragments (bloomed knowledge) | `01-Sigils/` … `05-Grids/`, `20-Active/`, `30-Ideas/`, `40-Learning/` | `knowledge`, `idea`, `reference`, `principle`, `sop`, `evaluation`, `orientation`, `project` |
| Action items | `20-Active/` (project), `30-Ideas/` (seed), `Projects/`, `Work/`, or domain folder | `project`, `idea`, `sop`, `log` |
| Mindmaps | Linked to summary note, or standalone `map` / `reference` note | `map`, `knowledge` |
| Transcripts | `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/transcript.md` | `archived` |
| Pocket manifest (per conversation) | Left in archive next to transcript, or in state DB | `archived` |

### 1.4 "Bloomed" Definition for Pocket Content

A conversation is **bloomed** when:
- Every durable fragment from `summary.md`, `mindmap.md`, and `action-items.md` has been written to the vault with valid frontmatter.
- The source conversation is recorded in the state file with a `bloomed` date.
- Raw `transcript.md` is moved to `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/`.
- A manifest file (or state DB entry) lists every output note path so the operation is reversible.

A fragment is **durable** if it answers *"Would I want to find this again in six months?"* per VAULT_CONVENTIONS.md. Ephemeral operational chatter is archived, not bloomed.

---

## 2. Classification Logic

### 2.1 Classifier = AI Agent, Not Keyword Matcher

Pocket summaries are already synthetic (Pocket.ai wrote them). The classifier must read the actual content and decide:
1. What **domain** the fragment belongs to.
2. What **stage** (extraction target) it represents.
3. Whether it duplicates an existing vault note.
4. Whether it should be **split** further.

**Why an agent, not heuristics:**
- Keywords fail on conversations like *"Unifying OpenClaw Routing Layers"* (Grids + Sigils) or *"Amanda Ripley Conflict Masterclass"* (Scrolls + Work).
- A conversation about "lock change AppScript automation" is Sigils (the code) and Grids (the workflow system) in the same breath.
- Stages (`principle` vs `sop` vs `evaluation`) are semantic, not lexical.

### 2.2 Classification Prompt Structure

The agent should receive the full conversation context:

```yaml
inputs:
  conversation_date: "2026-08-13"
  conversation_title: "Unifying OpenClaw Routing Layers"
  transcript: "..."        # optional; used for disambiguation
  summary: "..."            # primary classification target
  mindmap: "..."
  action_items: "..."
  existing_notes_search: [] # top-k similar vault notes from Knowledge Skill
```

It returns a structured plan:

```json
{
  "conversation_id": "2026-08-13_Unifying-OpenClaw-Routing-Layers",
  "bloomed": false,
  "splits": [
    {
      "fragment_id": "summary-1",
      "source_file": "summary.md",
      "extracted_title": "OpenClaw Routing Needs a Source-of-Truth Document Before Further Integration",
      "domain": "05-Grids",
      "stage": "principle",
      "tags": ["openclaw", "routing", "systems", "verification"],
      "target_path": "05-Grids/OpenClaw Routing Needs a Source-of-Truth Document.md",
      "related_existing_notes": ["[[Polly Infrastructure Map]]"],
      "body": "..."
    },
    {
      "fragment_id": "summary-2",
      "source_file": "summary.md",
      "extracted_title": "Syntaxis Lexicon Should Cache Reusable Code Patterns for Local Models",
      "domain": "01-Sigils",
      "stage": "sop",
      "tags": ["syntaxis", "openclaw", "local-llm", "code-patterns"],
      "target_path": "01-Sigils/Syntaxis Lexicon Should Cache Reusable Code Patterns.md",
      "related_existing_notes": ["[[Syntaxis Project]]"],
      "body": "..."
    }
  ],
  "action_items": [
    {
      "fragment_id": "ai-1",
      "text": "Test Syntaxis project on live coding tasks",
      "domain": "Projects",
      "stage": "project",
      "project_note": "20-Active/Syntaxis.md",
      "completed": false,
      "target_path": "Projects/Syntaxis.md",
      "body": "..."
    }
  ],
  "mindmap": {
    "fragment_id": "mindmap-1",
    "linked_to": "summary-1",
    "domain": "05-Grids",
    "stage": "map",
    "target_path": "05-Grids/Maps/OpenClaw Routing Unification Mindmap.md",
    "mutable": true
  },
  "archive": {
    "transcript_path": "10-Archive/pocket-transcripts/2026-08-13/Unifying OpenClaw Routing Layers/transcript.md"
  }
}
```

### 2.3 Splitting Rules

**Summary splits:**
- If the summary has multiple `###` or `##` sections covering unrelated domains, split each section into its own note.
- If a section mixes domains (e.g., code + system architecture), split into one Sigils note and one Grids note, and cross-link them.
- If a summary is a single coherent topic, produce one note.

**Action item splits:**
- Each `- [ ]` / `- [x]` item is a candidate fragment.
- Route each item independently based on the project/domain it targets.
- **Completed (checked-off) action items are ignored.** Do not append them to project notes or create new notes for them.
- Action items without a clear durable output (e.g., "buy milk") are archived, not bloomed.

**Mindmap handling:**
- By default, include mindmap content within the relevant bloomed summary note (embed or append as a section).
- Create a standalone `map` note **only** when the mindmap captures a novel way of thinking about a topic or problem that goes beyond the summary's structure.
- Not every mindmap warrants a standalone note. When in doubt, fold it into the summary.

---

## 3. Bloom Pipeline Stages

### 3.1 Stage 1 — Raw Ingest

When LiveSync pulls a Pocket conversation into the vault, it lands as-is:
- No frontmatter.
- Files: `transcript.md`, `summary.md`, `mindmap.md`, `action-items.md`.
- Location: `/pocket/Conversations/YYYY-MM-DD/<title>/`.

This folder is **conceptually** a `raw-ingest` bundle. We do not create a separate `raw-ingest` note for it; the conversation folder itself is the staging area. The state file tracks which folders have been bloomed.

**Rationale:** Pocket already gives us a structured summary, mindmap, and action items. Re-creating a single "raw-ingest" note would force us to recombine what Pocket already split. Instead, treat the conversation folder as the raw-ingest unit and bloom its parts.

### 3.2 Stage 2 — Bloom

The `pocket-bloom` agent performs Stage 2:

1. Read the conversation bundle.
2. Decide which fragments are durable.
3. For each durable fragment:
   - Choose domain, stage, title, tags.
   - Search Knowledge Skill for duplicates.
   - If duplicate exists → merge or link, don't create.
   - If new → write note with valid frontmatter and 2+ wikilinks.
4. Move `transcript.md` to archive.
5. Record output paths in the state file and (optionally) a local manifest.
6. Mark conversation as `bloomed: YYYY-MM-DD`.

### 3.3 Stage 3 — Cleanup / Archive

After a configurable retention period, the `/pocket/Conversations/` folder can be emptied. The archive retains transcripts and manifests permanently (or per retention policy).

---

## 4. Filing Rules

### 4.1 Frontmatter Schema for Pocket-Bloomed Notes

All notes created from Pocket content use the canonical schema from `VAULT_CONVENTIONS.md`, **plus** Pocket-specific provenance fields.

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

**Required fields for all Pocket-bloomed notes:** `title`, `created`, `domain`, `stage`, `tags`, `pocket_source`, `pocket_conversation_date`, `pocket_conversation_title`, `pocket_fragment_source`, `bloomed`

**Required for project/action-item notes:** `status`, `maturity`

**Required for map notes:** `mutable: true`, `as-of`

### 4.2 Domain Vocabulary

Use the canonical domain names from the actual vault folders:

| Folder | `domain` value | Notes |
|--------|----------------|-------|
| `01-Sigils` | `sigils` | Code, scripts, APIs, tooling |
| `02-Signals` | `signals` | Audio, synthesis, performance |
| `03-Scrolls` | `scrolls` | Writing, pedagogy, essays |
| `04-Glyphs` | `glyphs` | Visual work, design |
| `05-Grids` | `grids` | Systems, workflows, infrastructure |
| `20-Active` | varies | Active projects; use project note conventions |
| `30-Ideas` | varies | Seeds; `stage: idea` |
| `40-Learning` | varies | Curricula; `stage: curriculum` |
| `50-MartialArts` | `martial-arts` | Kenpo, training |
| `Projects/` | `project` | Cross-domain project notes |
| `Work/` | `work` | Employment / Northwood / UMich operational notes |

**Important:** `bloom-captured.sh` currently uses stale names `02-Circles`, `03-Runes`, `04-Tethers`. These must be replaced with `02-Signals`, `03-Scrolls`, `04-Glyphs` (or simply removed from the Pocket pipeline and kept only for legacy captures).

### 4.3 File Naming

- **Knowledge/principle/sop/evaluation/reference/orientation notes:** Title Case with spaces, e.g., `OpenClaw Routing Needs a Source-of-Truth Document.md`.
- **Project notes:** Named after the project, e.g., `Syntaxis.md`.
- **Idea notes:** Short descriptive title, e.g., `MIMO Sheet Automation Ideas.md`.
- **Map notes:** System name + "Map", e.g., `OpenClaw Routing Map.md`.
- **Mindmap notes:** Conversation title + "Mindmap", e.g., `Unifying OpenClaw Routing Layers Mindmap.md`.
- **Duplicate disambiguation:** If collision, append `-2`, `-3`, or date suffix.

Do **not** prefix with date in domain folders (reserve date prefix for daily notes and archive). The `created` and `bloomed` frontmatter fields carry the date.

### 4.4 Transcript Archive

```
10-Archive/pocket-transcripts/YYYY-MM-DD/<conversation-title>/
  ├── transcript.md
  └── pocket-manifest.json
```

The manifest records:
- Original pocket path
- Bloomed date
- List of every output note path and fragment source
- Model/agent used
- Any errors or skipped fragments

### 4.5 Multi-Domain Action Items

Example: a conversation has three action items:
- "Draft cover letter" → `Work/` or `Projects/Academic Advisor Search.md`
- "Test Syntaxis on live coding" → `Projects/Syntaxis.md`
- "Practice interview stories" → `40-Learning/Interview Story Repertoire.md`

Each item becomes its own note or appends to an existing project/learning note. The action-items file itself is not filed as one note; it is decomposed.

---

## 5. Cron / Trigger Design

### 5.1 Recommended Schedule

**Primary trigger: daily at 07:00 America/Detroit.**

Rationale:
- Pocket.ai conversations happen throughout the day.
- Morning processing gives Brett a clean inbox and a brief Telegram summary of what bloomed overnight.
- Avoids competing with the existing `bloom-captured.sh` job at 02:00.

**Secondary trigger: on-demand via command or OpenClaw card.**
- Brett can run `~/.openclaw/workspace/scripts/crons/pocket-bloom.sh --run-now` at any time.
- Useful when he wants immediate filing after a high-value conversation.

**Backlog run: initial bulk processing.**
- The first execution should use `--backlog` mode to process all 47 existing unfiled conversations in `/pocket/Conversations/`.
- This is a one-time run; subsequent cron triggers process only new conversations.
- Recommend running the backlog job on a weekend or off-hours to avoid overwhelming the model.

### 5.2 New-Unfiled Detection

The trigger uses a **state file** to avoid re-processing:

```
~/.openclaw/workspace/system/pocket-bloom-state.jsonl
```

Each line:
```json
{
  "conversation_id": "2026-08-13_Unifying-OpenClaw-Routing-Layers",
  "conversation_date": "2026-08-13",
  "conversation_title": "Unifying OpenClaw Routing Layers",
  "source_path": "/Volumes/polly-workspace/vault/pocket/Conversations/2026-08-13/Unifying OpenClaw Routing Layers",
  "detected_at": "2026-08-13T08:12:00Z",
  "bloomed_at": "2026-08-17T07:05:00Z",
  "status": "bloomed",
  "model": "ollamapro/glm-5.2",
  "outputs": [
    "05-Grids/OpenClaw Routing Needs a Source-of-Truth Document.md",
    "01-Sigils/Syntaxis Lexicon Should Cache Reusable Code Patterns.md"
  ],
  "archive_path": "10-Archive/pocket-transcripts/2026-08-13/Unifying OpenClaw Routing Layers",
  "manifest_path": "10-Archive/pocket-transcripts/2026-08-13/Unifying OpenClaw Routing Layers/pocket-manifest.json"
}
```

**Detection algorithm:**
1. List all directories under `/pocket/Conversations/YYYY-MM-DD/`.
2. For each directory, compute a stable ID: `<date>_<kebab-case-title>`.
3. If ID not in state file → unfiled.
4. If a directory is modified after its `detected_at` timestamp and status is `bloomed` → flag for re-blooming. **Note:** Full edit detection (content hashing or modification-time tracking to detect changes to Pocket summaries after blooming and update filed notes) is a **Phase 2** feature. For Phase 1, the agent does not re-process bloomed conversations even if edited.

### 5.3 Concurrency / Safety

- Use a lock file (`/tmp/pocket-bloom.lock`) so two triggers don't process the same conversation.
- Write state entries atomically: append to a temp file, then `mv` into place.
- If a run fails mid-conversation, leave the state entry in `processing` status and retry next run.

---

## 6. Cleanup Routine

### 6.1 When to Clear the `/pocket` Folder

**Rule: clean only after a conversation is successfully bloomed and archived, and only after a configurable retention window.**

Default retention: **14 days** after blooming.

Why not immediate delete:
- Brett may want to inspect or re-process a conversation.
- Pocket.ai occasionally produces bad summaries; the raw files are the source of truth.
- A 14-day buffer allows manual recovery if the agent misfiles something.

### 6.2 Archive Retention

Transcripts and manifests in `10-Archive/pocket-transcripts/` are kept **indefinitely** by default. They are small (text) and provide a complete audit trail.

Optional: annual compression into `10-Archive/pocket-transcripts/.by-year/YYYY.tar.gz` if the folder grows large.

### 6.3 Failure Handling

| Failure | Behavior |
|---------|----------|
| Agent can't classify a conversation | Mark `status: needs-review`, do not delete, send Telegram alert |
| Partial bloom (some fragments filed, others not) | Mark `status: partial`, leave source files, list successes and failures in manifest |
| Duplicate detection returns false positive | User can override via state file; agent prefers "create with link" over silent merge when uncertain |
| LLM unreachable | Mark `status: pending`, retry next cron run |
| Transcript move fails | Do not mark bloomed; alert |

**Critical rule:** Never delete from `/pocket` unless `status: bloomed` AND the retention window has passed AND a manifest exists in the archive.

### 6.4 Cleanup Command

```bash
~/.openclaw/workspace/scripts/crons/pocket-bloom.sh --cleanup --retention-days=14
```

This deletes bloomed conversation folders older than 14 days from `/pocket/Conversations/`. It runs as part of the daily cron if `--auto-cleanup` is enabled.

---

## 7. Implementation Approach

### 7.1 Recommended Architecture: OpenClaw Cron + Dedicated Script

**Best fit:** An OpenClaw cron job that spawns an agent session via a thin wrapper script.

Why this over a standalone API script:
- Agent can call `knowledge` skill search, `wiki_search`, and other OpenClaw tools for note-dedup and classification.
- Agent can write notes directly through the vault filesystem using the same conventions as other agents.
- Brett gets a Telegram summary through the existing delivery system.
- Failure modes can be surfaced as workboard cards or Telegram messages.

### 7.2 Components

| Component | Path | Purpose |
|-----------|------|---------|
| Cron wrapper | `~/.openclaw/workspace/scripts/crons/pocket-bloom.sh` | Trigger, lock file, state DB I/O, Knowledge Skill reindex, Telegram stdout |
| Agent runner | `~/.openclaw/workspace/scripts/crons/pocket-bloom-agent.js` | Node script that invokes OpenClaw agent session with structured prompt |
| Classification prompt | `~/.openclaw/workspace/system/pocket-bloom-prompt.md` | Stable prompt template for the classifier agent |
| State DB | `~/.openclaw/workspace/system/pocket-bloom-state.jsonl` | Tracks unfiled / bloomed / failed conversations |
| Archive manifest | `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/pocket-manifest.json` | Per-conversion audit trail |

### 7.3 Agent / Model Selection

**Primary classifier:** `ollamapro/glm-5.2` (default model, good at structured output and classification).

**Fallback for uncertain classifications:** `ollamapro/kimi-k2.7-code` when the primary model returns low-confidence or invalid JSON.

**Model-agnostic design goal:** The classification logic should be documented as a **repeatable skill procedure**, not hardcoded to one model. Brett's ultimate goal is to define this as a skill that a local model can perform. The classifier prompt, domain vocabulary, splitting rules, and filing conventions should all be captured in a `skill_workshop` proposal so any sufficiently capable model can execute the bloom pipeline by following the procedure. The model name is a runtime parameter, not a code dependency.

**Why not keyword heuristic:** already covered in §2.1.

**Why not extend `bloom-captured.sh`:** that script targets `20-Active/captured/` single-file captures with a different data model and stale domain names. Extending it would make both pipelines harder to maintain.

### 7.4 How the Agent Writes Notes

The agent writes notes directly to the vault filesystem:

```bash
# Agent determines target path, then writes via normal file I/O
/Volumes/polly-workspace/vault/05-Grids/OpenClaw Routing Needs a Source-of-Truth Document.md
```

Required checks before write:
1. Confirm target directory exists; create if needed.
2. Confirm no filename collision; if collision, search for existing note and prefer merge/link.
3. Write valid YAML frontmatter (no tabs, proper quoting).
4. Include at least 2 `[[wikilinks]]` to related notes or hubs.
5. Append domain hub footer: `*Domain: [[00_Grids Hub]]*`.

### 7.5 Packaging as a Repeatable OpenClaw Skill

The entire bloom pipeline — classification logic, splitting rules, filing conventions, frontmatter schema, and cleanup procedure — should be captured as a **`skill_workshop` proposal** so a local model can eventually run it end-to-end without relying on a specific cloud model.

**Why a skill, not just a script:**
- The classification prompt and domain vocabulary are reusable knowledge, not code internals.
- A skill makes the procedure portable across models (glm-5.2, kimi-k2.7-code, future local models).
- The skill encodes the "how to bloom a Pocket conversation" procedure in markdown, so any agent reading the skill can execute it correctly.
- Model selection becomes a runtime parameter, not a build-time dependency.

**Skill scope:**
- Input contract (conversation folder structure, file types)
- Classification procedure (read content → determine domain/stage → check for duplicates → split if needed)
- Filing procedure (frontmatter schema, naming conventions, domain folder mapping, wikilink requirements)
- Archive procedure (transcript move, manifest creation, state DB update)
- Cleanup procedure (retention window, safety checks)
- Telegram reporting format

**Implementation plan:** After the initial build stabilizes, submit the procedure as a `skill_workshop` proposal. The proposal should be model-agnostic and tested with at least two models before being applied.

### 7.6 OpenClaw Cron Entry

```json
{
  "name": "Pocket Bloom — Daily Filing",
  "schedule": "0 7 * * *",
  "command": "/Users/brettgershon/.openclaw/workspace/scripts/crons/pocket-bloom.sh --auto-cleanup",
  "delivery": {
    "mode": "announce",
    "channel": "telegram",
    "to": "1774246574",
    "threadId": "3"
  }
}
```

---

## 8. Existing Script Fix

### 8.1 `bloom-captured.sh` Issues

The current script at `~/.openclaw/workspace/scripts/crons/bloom-captured.sh` has these stale elements:

```python
DOMAIN_FOLDERS = {
    "01-Sigils": "symbols, marks, identities, branding, logos, glyphs, signatures, names",
    "02-Circles": "community, people, groups, teams, relationships, social, collaboration",  # WRONG
    "03-Runes": "procedures, scripts, code, automation, workflows, tools, CLI, skills",       # WRONG
    "04-Tethers": "connections, links, references, dependencies, integrations, APIs, data flow", # WRONG
    "05-Grids": "systems, structures, frameworks, models, architecture, patterns, tables, matrices",
}
```

Corrected mapping:

```python
DOMAIN_FOLDERS = {
    "01-Sigils": "code, scripts, automation, APIs, tooling, development, programming, infrastructure-as-code",
    "02-Signals": "audio, synthesis, performance, music, sound-design, norns, supercollider, ableton, live-coding",
    "03-Scrolls": "writing, essays, pedagogy, teaching, podcast-content, theory, public-intellectual",
    "04-Glyphs": "visual, design, typography, affinity, generative-visual, color, icon, ui",
    "05-Grids": "systems, workflows, infrastructure, NAS, docker, organization, productivity, mental-models",
}
```

### 8.2 Should We Extend or Replace?

**Recommendation: keep `bloom-captured.sh` for its original purpose and build `pocket-bloom` separately.**

| Concern | `bloom-captured.sh` | `pocket-bloom` |
|---------|---------------------|----------------|
| Input | Single `.md` in `20-Active/captured/` | Conversation folder with 4 files |
| Domain model | Old 5-domain heuristic | Full agent classifier + actual folders |
| Splitting | None | Per-fragment splitting |
| Archive | Marks source `bloomed:` in place | Moves transcript to `10-Archive/pocket-transcripts/` |
| Trigger | 02:00 nightly | 07:00 daily + on-demand |

However, a **small fix to `bloom-captured.sh` is still worthwhile** because Brett's other capture flows may use it. Change the domain dictionary to the corrected names and add a guard that skips `pocket/` paths.

### 8.3 Minimal `bloom-captured.sh` Patch

```python
# Replace DOMAIN_FOLDERS definition with corrected names and definitions.
# Add early skip:
POCKET_PREFIX = Path(sys.argv[1]).resolve() / "pocket"
if Path(p).resolve().is_relative_to(POCKET_PREFIX):
    continue
```

---

## 9. Decisions Log

All open questions resolved 2026-08-17 by Brett:

| # | Question | Decision |
|---|----------|----------|
| 1 | Cleanup retention period | **14 days** after blooming (not 7). Gives a two-week recovery buffer. |
| 2 | Mindmap handling | Include mindmap content within the relevant bloomed summary note by default. Create a standalone mindmap note **only** when it brings additional insight and captures a novel way of thinking about a topic. Not every mindmap warrants a standalone note. |
| 3 | Completed action items | **Ignore** completed (checked-off) action items. Do not append to project notes. |
| 4 | Edit detection (reprocessing edited conversations) | **Phase 2 feature.** Detect edits to Pocket summaries after blooming and update filed notes. Requires content hashing or modification-time tracking. Noted for future implementation; not blocking Phase 1. |
| 5 | Classifier model | Primary: `ollamapro/glm-5.2`. Fallback: `kimi-k2.7-code` for uncertain classifications. Ultimate goal: define the classifier as a **repeatable skill** that any local model can perform — logic must be model-agnostic and documented as a procedure, not hardcoded to one model. |
| 6 | Telegram routing | **Topic 3 (systems)** confirmed for cron delivery. |
| 7 | Existing 47-file backlog | **Process as a backlog run.** The initial run should handle all 47 existing unfiled conversations, not just new ones from today forward. |

---

## 10. Success Criteria

The automation is considered working when:

- [ ] A new Pocket conversation appears in `/pocket/Conversations/`.
- [ ] The daily cron detects it and spawns the classifier agent.
- [ ] The agent produces one or more bloomed notes with valid frontmatter in the correct domain folders.
- [ ] `transcript.md` is archived under `10-Archive/pocket-transcripts/YYYY-MM-DD/<title>/`.
- [ ] The state file records the conversation as `bloomed` with output paths.
- [ ] Brett receives a concise Telegram summary: note count, domains, any failures.
- [ ] Failed or uncertain conversations are left in `/pocket/` and flagged for review, never deleted.
- [ ] `bloom-captured.sh` no longer references `02-Circles`, `03-Runes`, or `04-Tethers`.

---

## 11. Appendix: Example Pocket → Vault Transformation

**Source conversation:** `2026-08-12/Amanda Ripley Conflict Masterclass/`

**Bloomed outputs:**

| Source File | Output Note | Domain | Stage | Rationale |
|-------------|-------------|--------|-------|-----------|
| `summary.md` | `03-Scrolls/Healthy Conflict is a Driver of Innovation Not a Risk to Eliminate.md` | Scrolls | principle | Writing/pedagogy claim about conflict |
| `summary.md` | `Work/Use Conflict-Masterclass Framework for Academic Advising Interviews.md` | Work | sop | Apply learning to UMich job search |
| `action-items.md` | (none durable) | — | — | No specific, reusable action items recorded in the sample |
| `mindmap.md` | (included in summary note) | Scrolls | — | Mindmap is a structural outline of the summary; folded into the bloomed summary note per default policy |
| `transcript.md` | `10-Archive/pocket-transcripts/2026-08-12/Amanda Ripley Conflict Masterclass/transcript.md` | Archive | archived | Raw source preserved |

---

*Document finalized 2026-08-17. All open questions resolved. Ready for build phase.*
