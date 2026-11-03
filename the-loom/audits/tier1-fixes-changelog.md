# Tier 1 Anti-Repetition Fixes — Changelog

**Date:** 2026-09-21  
**Audience:** Brett Gershon  
**Related reports:**  
- `audits/scene-repetition-audit.md` — full scene audit  
- `audits/pipeline-repetition-diagnosis.md` — pipeline root cause diagnosis

---

## Summary

Five fixes implemented across three files to eliminate repetitive openings and sentence duplication in Loom-generated scenes. All changes are additive — no existing functionality was removed. The CLI interface (`--project`, `--scene`, `--words`, `--revise`, `--feedback`) is unchanged, so the Loom conductor continues to work without modification.

---

## Changes

### 1. Opening Technique Rotation System
**File:** `scene-dispatcher.py`  
**Function:** `build_generation_prompt()` + module-level `OPENING_TECHNIQUES`  
**Diagnosis finding:** Failure Point 1 — hard-coded `"Begin with a concrete sensory image in the scene's setting"` fired identically every scene

**What changed:**
- Added `OPENING_TECHNIQUES` list at module level with 6 diverse opening techniques (sensory, action, dialogue, detail-that-implies, interiority, mid-scene entry)
- Added `opening_technique` parameter to `build_generation_prompt()`; when `None`, rotates based on `scene_num % len(OPENING_TECHNIQUES)`
- Replaced the hard-coded `"Begin with a concrete sensory image in the scene's setting."` with `f"Begin with: {opening_technique}."`
- In `main()`, the technique is selected and explicitly passed through to both `build_generation_prompt()` and `write_scene_file()`

**Before:**
```python
"- Begin with a concrete sensory image in the scene's setting."
```

**After:**
```python
f"- Begin with: {opening_technique}."
```

### 2. Anti-Repetition Hard Constraints in Generation Prompt
**File:** `scene-dispatcher.py`  
**Function:** `build_generation_prompt()`  
**Diagnosis finding:** Failure Point 1 — no anti-repetition instruction existed

**What changed:** Three new hard constraints added immediately after the opening line:
```python
"- Do not duplicate sentences, clauses, or distinctive phrases from prior scenes provided in the context above.",
"- Do not reuse the same sensory images (metallic tang, throat ache, hum in bones, fine hairs on arms, pressure behind eyes) that appear in prior scenes. Find fresh sensory vocabulary.",
"- Vary sentence structure from prior scene openings. Do not follow the same syntactic template.",
```

### 3. Post-Generation Duplication Check
**File:** `scene-dispatcher.py` (new import + new step in `main()`), `dup_check.py` (new file)  
**Diagnosis finding:** Failure Point 6 — no validation between generation and file write

**What changed:**
- New module `dup_check.py` with `check_for_duplication()` function that:
  - Normalises character names and pronouns (so "Cael's throat" vs "Sestet's throat" are detected as duplicates)
  - Checks for exact sentence duplication across all prior scenes
  - Checks for near-duplicate openings (first 100 chars, normalised)
- In `main()`, step 6 now runs the duplication check after generation:
  - If duplicates are found, auto-revises with anti-repetition feedback
  - Re-checks after revision; warns if duplication persists
  - Logs all warnings to stderr (visible to conductor)
- Import added: `from dup_check import check_for_duplication`

### 4. Opening Inventory in Story Context
**File:** `story-tracker.py`  
**Function:** `build_context()`  
**Diagnosis finding:** Failure Point 2 — no opening inventory in context; model had no meta-awareness of its own opening patterns

**What changed:** After the prior scenes section, a new `## Prior scene openings — DO NOT repeat these techniques or phrasings` block is added, listing each prior scene's opening line (first 200 chars) with POV character. This gives the model explicit visibility of what openings have already been used.

### 5. Opening Technique in Scene Frontmatter
**File:** `scene-dispatcher.py`  
**Function:** `write_scene_file()`  
**Diagnosis finding:** Failure Point 9 — no opening tracking in story state

**What changed:**
- Added `opening_technique: str = ""` parameter to `write_scene_file()`
- When provided, adds `opening_technique: "..."` to the scene file's YAML frontmatter
- This makes the opening technique visible in metadata for future analysis and tracking
- The `frontmatter_valid` gate in the conductor does not require this field, so it won't break

### 6. Anti-Repetition Constraints in Revision Prompt
**File:** `scene-dispatcher.py`  
**Function:** `revise_scene()`  
**Diagnosis finding:** Failure Point 7 — revision prompt had no anti-repetition constraints; "Keep the voice and style" may reinforce repetition

**What changed:** Added `## ANTI-REPETITION CONSTRAINTS` section to the revision prompt:
```
- Do not duplicate sentences, clauses, or distinctive phrases from other scenes in the project.
- If the feedback mentions repetition, actively vary the opening technique and rephrase all duplicated material.
- Do not default to smell or air quality for sensory openings. Vary the sensory mode.
```

### 7. Conductor Manifest Updated
**File:** `syntaxis/conductor/domains/loom/manifest.json`  
**What changed:** Updated `generate_scene` and `revise_scene` action descriptions to note the new anti-repetition guardrails. The CLI interface (params, execute command, gates) is unchanged — the conductor calls the same commands with the same arguments.

---

## Files Modified

| File | Changes |
|------|---------|
| `scripts/scene-dispatcher.py` | Opening rotation, anti-repetition constraints, duplication check wiring, frontmatter field, revision prompt |
| `scripts/story-tracker.py` | Opening inventory in `build_context()` |
| `scripts/dup_check.py` | New file — duplication checker |
| `syntaxis/conductor/domains/loom/manifest.json` | Action descriptions updated |

## Post-Implementation Bug Fix

**Date:** 2026-09-21 (during verification)
**File:** `scripts/dup_check.py`
**Bug:** The exact-sentence duplication check was silently broken — it could never find duplicates because of a normalisation mismatch. New sentences were extracted via regex `[A-Z][^.!?\n]{10,}[.!?]` which **includes** trailing punctuation, while prior scene sentences were extracted via `re.split(r'[.!?]', ...)` which **strips** punctuation. Normalised comparisons always failed (e.g. `"the quarry was silent at dawn."` ≠ `"the quarry was silent at dawn"`).

**Fix:** Strip trailing punctuation from new sentences during normalisation (via `re.sub(r'[.!?]+$', '', ...)`), and apply `.strip()` to both paths so whitespace differences don't hide matches either.

**Verification:** Functional test now correctly detects exact duplicate sentences, near-duplicate openings, and produces no false positives on unique text.

---

## Verification

- All three Python files pass `py_compile` syntax check ✅
- `check_for_duplication()` functional tests: exact duplicate detection ✅, near-duplicate opening detection ✅, no false positives ✅
- CLI interface unchanged — conductor continues to work ✅
- `frontmatter_valid` gate not affected (new `opening_technique` field is optional, not in required list) ✅
- All programmatic assertions pass (opening rotation, param threading, anti-repetition constraints in generation and revision prompts) ✅