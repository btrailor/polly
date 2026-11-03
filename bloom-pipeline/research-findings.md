# Research Findings: Pocket AI → Bloom Pipeline Automation

**Date:** 2026-08-17
**Researcher:** subagent (depth 1/1)
**Status:** Complete

---

## 1. Bloom Pipeline Conventions

**Source:** `/Volumes/polly-workspace/vault/VAULT_CONVENTIONS.md`

### 1.1 Domain Folder Structure

```
00-System/
  Daily/          ← daily notes only
  Templates/      ← Templater templates

01-Sigils/        ← code, infrastructure, technical work
02-Signals/       ← audio, norns, synthesis, performance
  Norns Scripts/  ← one note per norns script
03-Scrolls/       ← writing, essays, pedagogy
04-Glyphs/        ← visual work (Glyphs domain)
05-Grids/         ← systems, tools, workflows, meta (Grids domain)
  Mental_Models/  ← mental model reference notes

20-Active/        ← active projects (cross-domain)
  captured/       ← raw-ingest staging area (local vault only)
30-Ideas/         ← seeds, concepts not yet active
10-Archive/       ← completed or dormant work
40-Learning/      ← structured curricula, course notes
50-MartialArts/   ← martial arts practice
```

**Placement rules:**
- Domain folders (01–05) hold *knowledge* — reference notes, technique catalogues, guides
- `20-Active` holds *projects* — things with goals, next actions, maturity arc
- `30-Ideas` holds *seeds* — quick captures not yet projects
- `40-Learning` holds *structured curricula*
- `10-Archive` holds anything completed or set aside

### 1.2 Bloom Pipeline Stages

**Stage 1 — Raw ingest.** Any captured material lands as a `raw-ingest` note with `stage: raw-ingest` frontmatter. Nothing is extracted yet. The note exists as a staging area.

**Stage 2 — Bloom.** The raw-ingest note is decomposed into one or more typed notes. The import note is updated with outbound wikilinks to everything extracted from it. The `stage` field is updated to `archived` and a `bloomed: YYYY-MM-DD` field is added.

### 1.3 Frontmatter Schema

```yaml
---
title: "Note Title"          # explicit title
created: YYYY-MM-DD          # creation date
updated: YYYY-MM-DD          # last meaningful update
domain: signals              # one of: sigils, signals, scrolls, glyphs, grids
stage: knowledge             # see stage vocabulary below
maturity: growing            # see maturity vocabulary (projects only)
tags:
  - norns                    # lowercase, hyphenated
  - synthesis
aliases:
  - "alternate title"        # optional
status: active               # active | paused | complete | archived
---
```

**Required for all notes:** `created`, `domain`, `stage`, `tags`
**Required for project notes only:** `maturity`, `status`
**Special for map notes:** `mutable: true`, `as-of: YYYY-MM-DD`

### 1.4 Stage Vocabulary

| Stage | Use for |
|-------|---------|
| `knowledge` | Reference material, technique catalogues, guides |
| `project` | Something with goals, next actions, maturity arc |
| `idea` | Quick capture, seed, not yet developed |
| `essay` | Long-form writing, published or draft |
| `log` | Daily notes, session notes, development logs |
| `curriculum` | Structured learning material with exercises |
| `raw-ingest` | Staged material not yet bloomed |

### 1.5 Eight Extraction Targets (Bloom Types)

When blooming, raw-ingest notes are decomposed into these typed notes:

1. **`decision`** — A resolved question with reasoning preserved
2. **`principle`** — A durable, assertional claim about how things work
3. **`sop`** — A reusable procedure (steps, not prose)
4. **`evaluation`** — A one-time assessment of a tool/repo/framework
5. **`reference`** — Background knowledge consulted repeatedly
6. **`orientation`** — Durable aesthetic/conceptual attractors
7. **`map`** — A snapshot of a living technical configuration (mutable)
8. **`project`** — Living state with goals, next actions, maturity arc

### 1.6 Naming Conventions

- **File names:** Title Case with spaces — `Two Tangles.md`
- **Tags:** lowercase, hyphenated
- **Claim-shaped titles** for knowledge notes (assertions, not categories)
- **Exceptions:** `project`, `map`, and `raw-ingest` notes use descriptive names

### 1.7 Tag Vocabulary (Bloom Pipeline)

Tags: `raw-ingest`, `bloomed`, `decision`, `principle`, `sop`, `evaluation`, `orientation`, `map`

### 1.8 Bloom Procedure

1. Read the full source
2. Identify which extraction targets are present
3. For each target: check whether a note already exists (dedup) — update or link rather than creating new
4. Draft each extracted note with correct frontmatter, claim-shaped title, ≥2 wikilinks
5. Update the raw-ingest note: add outbound wikilinks, update `stage: archived`, add `bloomed: YYYY-MM-DD`
6. End every extracted domain knowledge note with footer linking to domain hub
7. Commit to git

### 1.9 Division of Labor

- **Scribe** — primary capture agent (Stage 1 ingest)
- **Librarian** — bloom agent (Stage 2 normalization)
- **Domain agents** — write directly to vault when work produces durable knowledge
- **Operator agents** — write to `map` and `log` notes

---

## 2. Pocket AI Notes — Location and Structure

### 2.1 What "Pocket AI" Is

Pocket AI refers to the **Plaud Note / Pocket AI** device — a hardware audio recorder that pairs with the Plaud iPhone app. It records audio, transcribes it, and can export notes as markdown to Obsidian.

**iCloud app data location:** `/Users/brettgershon/Library/Mobile Documents/iCloud~com~heypocket~app/Documents/` — exists but currently empty (no files synced through iCloud yet).

### 2.2 No Existing Pocket Notes in Vault

Searching the NAS vault (`/Volumes/polly-workspace/vault/`) for any directory or file containing "pocket" returned **zero results**. No `pocket-ai/`, `pocket/`, or similar directory exists. The Pocket AI → Obsidian integration has not yet been established.

### 2.3 Existing Raw-Ingest / Captured Notes

The **local** workspace vault (`~/.openclaw/workspace/vault/20-Active/captured/`) contains 15 captured notes. These are **not** from Pocket AI — they are from the **polly-router** capture system (LLM Q&A captures from chat interactions routed through the Polly Router proxy).

**Note:** This `captured/` directory exists only in the local workspace vault, NOT in the NAS vault. The NAS vault (`/Volumes/polly-workspace/vault/`) does not have a `captured/` subfolder in `20-Active/`.

### 2.4 Example Captured Note Format (polly-router captures)

**Example 1 — Simple capture:**
```yaml
---
source: polly-router
captured_at: 2026-07-13T10:29:37.444Z
provider: google
vault_gap: knowledge_gap
complexity: MEDIUM
status: archived
bloomed: 2026-07-13
---
# Captured Q&A

## Query

say hi

## Answer Summary

Hi
```

**Example 2 — With domain classification:**
```yaml
---
source: polly-router
captured_at: 2026-07-29T02:39:37.474Z
provider: groq
vault_gap: capability_gap
complexity: HEAVY
domain: grids
domain_confidence: 0.71
domain_source: keywords
domain_evidence: 3
bloomed: 2026-07-29
status: archived
---
# Captured Q&A

## Query

/mode reset
Distributed security audit and threat model for the Zorbnax federated system...

## Answer Summary

**Distributed Security Audit and Threat Model for Zorbnax Federated System**
[Full AI response summary]
```

**Example 3 — With full raw response:**
```yaml
---
source: polly-router
captured_at: 2026-07-13T13:04:10.270Z
provider: groq
vault_gap: knowledge_gap
complexity: MEDIUM
bloomed: 2026-07-14
status: archived
---
# Captured Q&A

## Query

What model are you? Reply with only the provider and model name.

## Answer Summary

Meta Llama

## Full Response

[Raw SSE stream data]
```

### 2.5 Captured Note Frontmatter Fields

| Field | Description |
|-------|-------------|
| `source` | Always `polly-router` for these captures |
| `captured_at` | ISO timestamp of capture |
| `provider` | LLM provider used (google, groq, etc.) |
| `vault_gap` | `knowledge_gap` or `capability_gap` |
| `complexity` | `LIGHT`, `MEDIUM`, `HEAVY` |
| `domain` | Optional — classified domain (sigils, signals, etc.) |
| `domain_confidence` | Optional — confidence score for domain classification |
| `domain_source` | Optional — how domain was determined (`keywords`, `llm`) |
| `domain_evidence` | Optional — number of keyword matches |
| `bloomed` | Date bloomed (YYYY-MM-DD) — added after bloom processing |
| `status` | `archived` after blooming |

### 2.6 Bloomed Notes in NAS Vault

15 notes in the NAS vault have `bloomed:` frontmatter, mostly in `01-Sigils/` (polly-router development notes) and `03-Scrolls/` (political theory reading notes). These were bloomed from earlier raw-ingest state.

### 2.7 Planned Pocket AI Integration (from setup guide)

From `~/.openclaw/workspace/guides/supernote-pocket-obsidian-selfhosted_2026-08-14.md`:

- Plaud app exports markdown to Obsidian on iPhone
- Obsidian LiveSync (CouchDB) syncs to NAS vault
- Export format: markdown with transcript, timestamps, AI summary
- Recommended: enable YAML frontmatter with `source: plaud` and `bloomed: YYYY-MM-DD`
- Dedicated folder suggested: `03-Scrolls/Plaud/` for pre-filing staging
- Auto-export after transcription is the goal (hands-off pipeline)

**Current status:** Not yet implemented. The iCloud app data folder exists but is empty. No Plaud-origin notes are in the vault yet.

---

## 3. Existing Automation

### 3.1 Nightly Bloom Job (`bloom-captured.sh`)

**Location:** `~/.openclaw/workspace/scripts/crons/bloom-captured.sh` (451 lines)
**Schedule:** Nightly at 02:00 via LaunchAgent `com.brett.bloom-captured.plist`
**Log:** `~/.openclaw/logs/bloom-captured.log`

**What it does:**
1. Scans `vault/20-Active/captured/` for notes with frontmatter `bloom: raw-ingest`
2. Classifies each note into a domain (01-Sigils through 05-Grids) using either:
   - LLM classification (via configurable `BLOOM_LLM_URL` / `BLOOM_LLM_MODEL`)
   - Heuristic keyword-based fallback classifier
3. Creates a new domain note OR merges into an existing duplicate (dedup via Knowledge Skill semantic search, threshold 0.72)
4. Marks original as `bloomed: YYYY-MM-DD` and `status: archived`
5. Triggers Knowledge Skill reindex
6. Records bloom metrics to `system/polly-metrics.jsonl`
7. Outputs Telegram-formatted summary

**Key details:**
- Expects captured notes in format: `## Query` / `## Answer Summary` / optionally `## Full Response`
- Uses `bloom: raw-ingest` frontmatter field (not `stage: raw-ingest`) to identify unprocessed notes
- Creates domain notes with frontmatter: `domain`, `status: seed`, `source: polly-router`, `bloomed_from`, `bloomed`, `tags`
- Dedup searches Knowledge Skill at `http://127.0.0.1:4201/search`
- Domain folders in the script use a **different naming** than VAULT_CONVENTIONS.md:
  - Script: `01-Sigils`, `02-Circles`, `03-Runes`, `04-Tethers`, `05-Grids`
  - Conventions: `01-Sigils`, `02-Signals`, `03-Scrolls`, `04-Glyphs`, `05-Grids`
  - **This is a known discrepancy** — the script's domain names 02-04 don't match the vault's actual folder names

**Vault root configuration:**
- LaunchAgent sets `POLLY_VAULT_ROOT=/Users/brettgershon/.openclaw/workspace/vault` (local, not NAS)
- The script operates on the **local** vault, not the NAS vault
- The local vault only has `20-Active/captured/` — it does not have the full domain folder structure

### 3.2 Polly Router Capture System

**Location:** `~/.openclaw/workspace/polly-router/src/capture.ts`, `vaultWriter.ts`

**What it does:**
- When Polly Router handles a chat request, it captures the Q&A pair
- `capture.ts` extracts the last user message, classifies domain via keyword matching
- `vaultWriter.ts` writes to `vault/20-Active/captured/` with slug-based filename
- Capture note format: YAML frontmatter + `## Query` / `## Answer Summary` / `## Full Response` sections

**Domain classification in capture.ts:**
- Uses keyword matching against domain-specific word lists (sigils, signals, scrolls, glyphs, grids)
- Outputs `domain`, `domain_confidence`, `domain_source: keywords`, `domain_evidence` (match count)

### 3.3 Knowledge Skill

**Location:** `~/.agents/skills/knowledge/`
**Purpose:** Semantic retrieval over Obsidian vault
**Used by:** bloom-captured.sh for dedup search, general vault queries
**Reindex triggered:** After each bloom run (vault collection only)

### 3.4 Other Related Scripts

| Script | Location | Purpose |
|--------|----------|---------|
| `vault-frontmatter.py` | `scripts/` | Validates/fixes vault frontmatter |
| `weekly-synthesis.js` | `scripts/` | Weekly synthesis cron |
| `gardener.js` / `gardener.sh` | `scripts/` | Garden maintenance |
| `reconciler.js` / `reconciler.sh` | `scripts/` | Reconciliation |
| `knowledge-gap-research.py` | `scripts/crons/` | Knowledge gap research |
| `knowledge-gap-review.sh` | `scripts/crons/` | Knowledge gap review |
| `learning-sweep.sh` | `scripts/crons/` | Learning signal scan |

### 3.5 No Existing Pocket AI Automation

No scripts, cron jobs, or skills exist specifically for Pocket AI / Plaud integration. The setup guide (`supernote-pocket-obsidian-selfhosted_2026-08-14.md`) documents the planned integration but it has not been implemented yet.

A `pocket-notes integration` cron task was referenced in the 2026-08-16 daily memory as having failed (`[assistant turn failed before producing content]`), suggesting an attempt was made to set up a cron job but it hasn't worked yet.

### 3.6 Key Gaps for Pocket AI → Bloom Pipeline

1. **No Pocket AI notes in vault yet** — Plaud → Obsidian sync not established
2. **Domain folder mismatch** — bloom-captured.sh uses wrong domain names (02-Circles, 03-Runes, 04-Tethers) vs actual vault folders (02-Signals, 03-Scrolls, 04-Glyphs)
3. **Local vs NAS vault** — bloom job operates on local vault (`~/.openclaw/workspace/vault/`) which only has `captured/`, while the canonical vault is on NAS (`/Volumes/polly-workspace/vault/`)
4. **No Scribe/Librarian agents registered** — VAULT_CONVENTIONS.md describes Scribe and Librarian roles but no agents with those names exist in the workspace
5. **Capture format mismatch** — polly-router captures use `bloom: raw-ingest` field; VAULT_CONVENTIONS.md specifies `stage: raw-ingest`. Pocket AI exports from Plaud will likely have neither unless post-processed
6. **No Plaud-specific post-processing** — nothing exists to add vault frontmatter to Plaud exports before they enter the bloom pipeline