# Vault Scan — Bloom Pipeline Research

**Date:** 2026-08-17
**Purpose:** Catalog actual vault structure, check for pocket folder, and analyze bloom-captured.sh for extension to Pocket AI notes.

---

## 1. Actual Vault Top-Level Directories

From `ls -1 /Volumes/polly-workspace/vault/`:

| Entry | Type | In VAULT_CONVENTIONS.md? |
|---|---|---|
| `00-System/` | dir | ✅ Yes |
| `01-Sigils/` | dir | ✅ Yes |
| `02-Signals/` | dir | ✅ Yes |
| `03-Scrolls/` | dir | ✅ Yes |
| `04-Glyphs/` | dir | ✅ Yes |
| `05-Grids/` | dir | ✅ Yes |
| `10-Archive/` | dir | ✅ Yes |
| `20-Active/` | dir | ✅ Yes |
| `30-Ideas/` | dir | ✅ Yes |
| `40-Learning/` | dir | ✅ Yes |
| **`50-MartialArts/`** | dir | ❌ **NEW — not in conventions** |
| **`Work/`** | dir | ❌ **NEW — not in conventions** |
| **`Projects/`** | dir | ❌ **NEW — not in conventions** |
| `VAULT_CONVENTIONS.md` | file | (the conventions doc itself) |
| `00_Signals Hub.md` | file | (hub/index note) |
| `Boring Substrate.md` | file | (loose note) |
| `Explore vs Exploit.md` | file | (loose note) |
| `2026-05-10.md` | file | (loose daily note — should be in 00-System/Daily?) |
| `Untitled.base` | file | (Obsidian database file) |
| `polly-openclaw-guide.md` | file | (guide note) |

### Key Findings
- **3 new top-level dirs** not in VAULT_CONVENTIONS.md: `50-MartialArts/`, `Work/`, `Projects/`
- `50-MartialArts/` follows the numbered domain pattern (50-series)
- `Work/` and `Projects/` are unnumbered — break the naming convention
- Several loose `.md` files at vault root (should probably be filed into domains)

---

## 2. Pocket Folder Check

**Result:** `no pocket folder yet`

No `/Volumes/polly-workspace/vault/pocket/` directory exists. This is a greenfield — we'll need to create the folder and define the ingestion format from scratch based on Plaud app export conventions.

**Implication for bloom-captured.sh extension:** We'll need to:
1. Create `vault/pocket/` (or `vault/20-Active/pocket/`) as the staging area
2. Define expected frontmatter for Plaud exports
3. Write a classifier/pARSER for Plaud's transcript format

Since there are no existing pocket files to inspect, we'll need Brett to do a test export from Plaud to see the actual format, or we design the format and have the Pocket AI → vault bridge script generate it.

---

## 3. bloom-captured.sh — Full Analysis

**Location:** `/Users/brettgershon/.openclaw/workspace/scripts/crons/bloom-captured.sh`

### Structure Overview

The script is a zsh wrapper around an embedded Python script (~350 lines). It:

1. **Scans** `vault/20-Active/captured/` for `.md` files with frontmatter `bloom: raw-ingest`
2. **Classifies** each note into one of 5 domains (01-Sigils through 05-Grids) — tries LLM first, falls back to heuristic keyword matching
3. **Deduplicates** against existing domain notes using the Knowledge Skill's semantic search (threshold 0.72)
4. **Creates or merges** domain notes in `vault/20-Active/<domain>/`
5. **Marks original** as `bloomed: YYYY-MM-DD` + `status: archived`
6. **Reindexes** the Knowledge Skill vault collection
7. **Records metrics** to `system/polly-metrics.jsonl`
8. **Outputs** Telegram-formatted summary

### Domain Mapping (in code)

The Python script uses these domain folders — **NOTE: these differ from VAULT_CONVENTIONS.md!**

```python
DOMAIN_FOLDERS = {
    "01-Sigils": "symbols, marks, identities, branding, logos, glyphs, signatures, names",
    "02-Circles": "community, people, groups, teams, relationships, social, collaboration",
    "03-Runes": "procedures, scripts, code, automation, workflows, tools, CLI, skills",
    "04-Tethers": "connections, links, references, dependencies, integrations, APIs, data flow",
    "05-Grids": "systems, structures, frameworks, models, architecture, patterns, tables, matrices",
}
```

**vs. VAULT_CONVENTIONS.md actual domains:**
- 01-Sigils: code & making things execute ✅ (but keywords in code are wrong — "symbols, branding, logos")
- 02-Signals: audio, sound, listening — **code says "02-Circles" which doesn't exist on disk!**
- 03-Scrolls: writing, essays, pedagogy — **code says "03-Runes" which doesn't exist on disk!**
- 04-Glyphs: visual work — **code says "04-Tethers" which doesn't exist on disk!**
- 05-Grids: systems, tools, workflows ✅

### Critical Bug
The DOMAIN_FOLDERS dict in the Python code uses **old/fantasy domain names** (Circles, Runes, Tethers) that don't match the actual vault folders (Signals, Scrolls, Glyphs). This means the bloom job would create notes in non-existent folders or fail silently. The keyword descriptions are also wrong for the actual domains.

### Capture Format Expected
The script's `extract_qa()` function expects:
- `## Query` section
- `## Answer Summary` section

This is the Polly capture template format — **not** what Plaud/Pocket AI exports would look like.

### Config Points for Extension
- `CAPTURED_DIR="$VAULT_ROOT/20-Active/captured"` — where raw notes are scanned
- `DOMAIN_DIR="$VAULT_ROOT/20-Active"` — where bloomed notes are written
- `BLOOM_LLM_URL` / `BLOOM_LLM_MODEL` — optional LLM for classification
- `DEDUP_SCORE_THRESHOLD` — semantic search dedup threshold
- Knowledge Skill reindex at the end

### What Would Need to Change for Pocket AI
1. **Domain folders dict** must be fixed to match actual vault (01-Sigils, 02-Signals, 03-Scrolls, 04-Glyphs, 05-Grids) plus possibly 50-MartialArts, Work
2. **Classifier keywords** must match actual domain definitions from VAULT_CONVENTIONS.md
3. **Input parser** needs to handle Plaud transcript format (TBD — no pocket files exist yet to inspect)
4. **Staging directory** — either reuse `20-Active/captured/` or add a new `20-Active/pocket/` staging dir
5. **Frontmatter schema** for pocket notes needs definition (e.g., `source: plaud`, `bloom: raw-ingest`, `type: transcript`)

---

## Summary & Next Steps

| Item | Status |
|---|---|
| Vault structure catalogued | ✅ Done — 3 new dirs found (50-MartialArts, Work, Projects) |
| Pocket folder | ❌ Does not exist yet — greenfield |
| bloom-captured.sh analyzed | ✅ Done — has a critical domain-name bug; needs Plaud parser extension |
| Plaud export format | ❓ Unknown — need a sample export from Brett |

### Recommended Actions
1. **Fix DOMAIN_FOLDERS bug** in bloom-captured.sh — this is broken even without pocket integration
2. **Get a Plaud export sample** — ask Brett to export one note so we can see the format
3. **Decide staging location** — `vault/pocket/` (new top-level) vs `vault/20-Active/pocket/` (under active)
4. **Extend bloom-captured.sh** with a pocket-specific parser once we know the format
5. **Update VAULT_CONVENTIONS.md** to include 50-MartialArts, Work, Projects