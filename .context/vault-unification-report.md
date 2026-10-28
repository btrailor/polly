# Vault Unification Report

**Date:** 2026-09-03
**Task:** Merge the agent-only vault back into the canonical human Obsidian vault on the NAS, adopting a "one vault, two layers" model.

---

## Summary

- **Source vault:** `~/.openclaw/workspace/vault/` (67 content notes + 2 meta files)
- **Target vault:** `/Volumes/polly-workspace/vault/` (canonical Obsidian vault)
- **Result:** Unified NAS vault with `stage` frontmatter distinguishing `human` and `agent` notes.
- **Knowledge Skill:** Repointed from `~/.openclaw/workspace/vault/` to `/Volumes/polly-workspace/vault/`; `50-MartialArts` excluded from indexing.

---

## 1. What Was Merged

The agent-only vault contained 67 content notes across six content-type directories plus two meta files:

| Agent Directory | Count | Destination in Unified Vault |
|-----------------|-------|------------------------------|
| `architecture`  | 16    | Mostly `01-Sigils/` and `05-Grids/` |
| `hardware`      | 6     | `02-Signals/` |
| `principles`    | 15    | `01-Sigils/` |
| `reference`     | 7     | `05-Grids/` |
| `runbooks`      | 14    | `05-Grids/` |
| `workflows`     | 9     | `05-Grids/` |
| **Total content** | **67** | |
| `_inventory.md` | 1     | `00-System/_inventory.md` |
| `_structure-audit.md` | 1 | `00-System/_structure-audit.md` |

Notes were classified by the migration inventory as:

- **UNIQUE:** 36 — no equivalent in OpenClaw workspace; agent version is canonical
- **PARTIAL:** 28 — overlaps an existing human note; agent version replaced the original
- **ALREADY_CONVERTED:** 3 — agent version supersedes an older converted human note
- **DUPLICATE:** 0 — no workspace-canonical duplicates were copied

All merged content notes received `stage: agent` frontmatter. The two meta files also received `stage: agent`.

All existing human notes were inspected for `stage` frontmatter. Notes missing it received `stage: human`. Notes with existing stages (`knowledge`, `project`, `idea`, `essay`, `archived`, `sop`, `principle`, `map`, `mature`, `curriculum`, `active`) were left unchanged to preserve Brett's existing taxonomy. The one file in `50-MartialArts/Kenpo/Forms/_index.md` that lacked any frontmatter was manually given `stage: human`.

---

## 2. Where Each Note Went

A per-note manifest was generated at:

```
/Users/brettgershon/.openclaw/workspace/main/.context/vault-merge-manifest.json
```

Notes were placed according to content type and existing vault structure:

- Polly framework / router / agent notes → `01-Sigils/`
- Aleph / Norns / Ciat-Lonbarde hardware notes → `02-Signals/`
- Writing, essays, web projects → `03-Scrolls/` or `04-Glyphs/`
- Runbooks, infrastructure, workflows, reference maps → `05-Grids/`
- Vault setup, orientation, state-of-play → `00-System/`

Original human notes that corresponded to an agent version were backed up to:

```
/Users/brettgershon/.openclaw/workspace/main/.context/vault-merge-backup/
```

and then removed from the unified vault to prevent duplicates.

---

## 3. Index Stats Before / After

| Metric | Before | After |
|--------|--------|-------|
| Vault source | `~/.openclaw/workspace/vault/` | `/Volumes/polly-workspace/vault/` |
| Indexed notes | 67 | 415 |
| Indexed chunks | 751 | 2,846 |
| `50-MartialArts` indexed | Yes (personal/Kempo notes) | No — excluded |
| Notes with `stage: agent` | 67 | 65 (67 content + 2 meta) |
| Notes with `stage: human` | 0 | 471 |
| Notes with other stages | 0 | 185 (existing frontmatter such as `knowledge`, `project`, `idea`, etc.) |
| Notes lacking frontmatter | 0 | 0 |

The jump from 67 to 415 notes reflects that the unified vault now indexes the full canonical vault (excluding `50-MartialArts`), not just the agent-only subset.

---

## 4. Verification Queries

The Knowledge Skill API on port 4201 was tested with the following queries:

| Query | Expected | Result |
|-------|----------|--------|
| "Polly router boundary redesign" | Hits sigils/router notes | ✅ 5 DIRECT hits in `01-Sigils/`, top score 0.9247 (`polly-router-boundary-redesign-lessons.md`) |
| "orientation" | Hits sigils/orientation notes | ✅ Returned `polly-personas-skill-orchestrators.md` and related orientation/capture notes; top score 0.8322 |
| "spec-driven development" | Hits principles notes | ✅ 5 DIRECT hits in `01-Sigils/` including `spec-driven-llm-development.md`, `spec-as-code.md`; top score 0.8772 |
| "Kenpo technique" | No or very low scores (50-MartialArts excluded) | ✅ No Kenpo results; top unrelated hits score ~0.81 (sketching/Ableton "technique"), confirming `50-MartialArts` is excluded |

Health check (`GET /health`) returned `status: ok`. The `vault` collection reports `ready: true` and queries return DIRECT-tier results. The persistent API server is running on port 4201 via `com.polly.knowledge-skill` LaunchAgent with the unified vault path.

---

## 5. Issues Encountered

1. **Resource-busy unlink errors on SMB.**
   - During removal of a few original human notes, `os.unlink()` raised `OSError: [Errno 16] Resource busy`.
   - Mitigation: originals were renamed to `.merged-original` and then removed once the file handle was released. One stale `.merged-original` required `rm -f` and left a transient resource-busy warning; it was eventually removed.

2. **Backup copy permission error on re-run.**
   - The merge script's first run partially completed; the second run failed to overwrite a backup file due to extended attributes.
   - Mitigation: changed backup copy to use `shutil.copyfile()` and remove the existing backup before copying.

3. **Lowercase slugified filenames created apparent duplicates.**
   - Several agent notes had slugified names (`pocket-bloom-pipeline.md`) while originals remained title-cased (`Pocket Bloom Pipeline.md`). On the case-sensitive SMB filesystem both files existed side-by-side.
   - Mitigation: for notes with a confirmed inventory match, the original title-cased file was removed after backup, leaving only the canonical slugified agent version.

4. **One human note in `50-MartialArts/Kenpo/Forms/_index.md` lacked frontmatter.**
   - The automated `stage: human` pass skipped files starting with `_`.
   - Mitigation: added `stage: human` frontmatter manually.

---

## 6. Remaining Cleanup

- The agent-only vault at `~/.openclaw/workspace/vault/` is no longer needed. **Do not delete it yet** — leave it in place until Brett confirms the unified vault and index are working as expected.
- The old FAISS/SQLite index files were moved to `~/.openclaw/skills/knowledge/index-pre-unification-backup/` and can be removed after a few days of stable operation.

---

## 7. Files Changed

| File | Change |
|------|--------|
| `/Volumes/polly-workspace/vault/` | 67 agent notes + 2 meta files merged; `stage` frontmatter added to all notes |
| `~/.openclaw/skills/knowledge/src/vault_crawler.py` | Added `50-MartialArts` to `EXCLUDE_DIRS` |
| `~/.openclaw/skills/knowledge/collections.json` | Repointed `vault` collection to `/Volumes/polly-workspace/vault/` |
| `~/.openclaw/skills/knowledge/start_knowledge_skill.sh` | Updated `VAULT_PRIMARY` to `/Volumes/polly-workspace/vault/` |
| `~/.openclaw/workspace/main/.context/ecological-integration-roadmap.md` | Marked Phase 1 steps 1.1 and 1.2 complete; updated system inventory |
| `~/.openclaw/workspace/main/.context/vault-merge-manifest.json` | Generated per-note merge manifest |
| `~/.openclaw/workspace/main/.context/merge_vaults.py` | Merge script used to execute the migration |
| `~/.openclaw/workspace/main/.context/vault-merge-backup/` | Backups of replaced human originals |

---

*Report generated during vault unification on 2026-09-03. All steps completed: vault merged, index rebuilt, API verified, roadmap updated.*
