# Sprint Scope: Lexicon Refactor — Broad Category, Not Narrow Pack

**Created:** 2026-08-10
**Author:** main
**Status:** approved by Brett — proceed

---

## Problem

"Lexicon" was intended as the broad pattern-extraction category within Syntaxis — covering design engine patterns, norns scripts, and any coded project. Instead it got narrowly scoped as one specific `technique` pack for spatial composition moves. A separate `norns-lua` pattern pack was built alongside it, disconnecting norns from the Lexicon umbrella. The naming collision prevents Lexicon from functioning as the broad category it was meant to be.

## What Changes

### 1. Rename the spatial pack
- `packs/lexicon/` → `packs/spatial-composition/`
- Update `pack.json`: `packId` from `lexicon` to `spatial-composition`, `name` from `Lexicon` to `Spatial Composition`
- Update all references in: `README.md`, `SPEC.md`, `API.md`, `integrations/design-engine/lexicon-syntaxis-adapter.js`, `scripts/stage-and-review.js`, `scripts/promote-reviewed.js`, `.context/STATE.md`, Lexicographer `STATE.md`, `DOMAIN.md`, `SOUL.md`
- The runtime adapter must still work — update the path it loads from

### 2. Reestablish Lexicon as the pattern category
- Lexicon = the discipline of extracting, validating, and packaging reusable code patterns from real model failures, regardless of domain
- Both `spatial-composition` and `norns-lua` are Lexicon packs
- Future packs (SuperCollider, crow, AVR32, etc.) are also Lexicon packs
- Lexicon is NOT a pack; it is the name for the pattern-extraction practice that produces packs

### 3. Update project README
- Stop calling Lexicon "the first Syntaxis pack"
- Describe Lexicon as the pattern arm of Syntaxis, with `spatial-composition` and `norns-lua` as its first two concrete packs
- Add a section listing current Lexicon packs with one-line descriptions

### 4. Update Syntaxis SPEC
- Clarify the hierarchy: Syntaxis → pack types (technique, pattern, skill-bundle, composite) → individual packs
- Lexicon is not a pack type; it is the name for the pattern-extraction practice that produces pattern packs and contributes technique entries
- Update §11 migration text to reflect the rename

### 5. Update Lexicographer SOUL.md and DOMAIN.md
- SOUL.md currently says "the author and maintainer of the Syntaxis framework's reference pack, Lexicon" — change to reflect that Lexicon is the broad practice, not one pack
- DOMAIN.md currently says "Build lexicons and Syntaxis packs" — expand to clarify that Lexicon is the cross-domain pattern category, and the Lexicographer stewards all packs under it
- Keep the existing voice and disposition language — only the scope of "Lexicon" changes

### 6. Update Lexicographer STATE.md and project .context/STATE.md
- Replace all references to "Lexicon pack" with "Spatial Composition pack" or "the flagship technique pack"
- Update the description of what the Lexicographer owns

## What Does NOT Change
- The pack contents themselves (moves, entries, scoring) — purely a rename and docs refactor
- The norns-lua pack — it's already correctly named and packaged
- The Syntaxis runtime — only path references in the adapter need updating
- The governance model, pack format, or framework spec structure
- The Lexicographer's core mission (extract patterns, validate, package) — this just broadens its scope back to what was intended

## Deliverables (exact paths + acceptance criteria)

### 1. Renamed spatial pack
- **Old path**: `~/.openclaw/workspace/projects/syntaxis/packs/lexicon/`
- **New path**: `~/.openclaw/workspace/projects/syntaxis/packs/spatial-composition/`
- **Files**: `pack.json` (updated packId/name), `moves/` (unchanged), `staging/` (unchanged), `review/` (unchanged), `CHANGELOG.md` (add rename entry)
- **Acceptance**: `pack.json` has `packId: "spatial-composition"` and `name: "Spatial Composition"`. All move files unchanged. `CHANGELOG.md` has a v1.0.1 entry noting the rename.

### 2. Updated project README
- **Path**: `~/.openclaw/workspace/projects/syntaxis/README.md`
- **Acceptance**: No longer calls Lexicon "the first Syntaxis pack." Describes Lexicon as the pattern-extraction practice. Lists `spatial-composition` and `norns-lua` as current Lexicon packs. Quick links updated to new pack path.

### 3. Updated SPEC
- **Path**: `~/.openclaw/workspace/projects/syntaxis/SPEC.md`
- **Acceptance**: §1 overview describes Lexicon as the pattern category, not a single pack. §11 migration text updated. All references to `packs/lexicon/` changed to `packs/spatial-composition/`. The `packId` in the example manifest is `spatial-composition`.

### 4. Updated API.md
- **Path**: `~/.openclaw/workspace/projects/syntaxis/API.md`
- **Acceptance**: All references to the lexicon pack path updated to `packs/spatial-composition/`.

### 5. Updated design-engine adapter
- **Path**: `~/.openclaw/workspace/projects/syntaxis/integrations/design-engine/lexicon-syntaxis-adapter.js`
- **Acceptance**: Adapter loads from `packs/spatial-composition/` instead of `packs/lexicon/`. Filename can stay (it's an integration name) or be renamed to `spatial-composition-adapter.js` — your call, but the load path must be correct.

### 6. Updated scripts
- **Paths**: `scripts/stage-and-review.js`, `scripts/promote-reviewed.js`, any other script referencing the old pack path
- **Acceptance**: All script references to `packs/lexicon/` updated to `packs/spatial-composition/`. Scripts still run without error.

### 7. Updated Lexicographer workspace files
- **Paths**: `~/.openclaw/workspace-the-lexicographer/SOUL.md`, `DOMAIN.md`, `STATE.md`
- **Acceptance**: SOUL.md describes Lexicon as the broad pattern-extraction practice, not one pack. DOMAIN.md reflects cross-domain scope. STATE.md references use "spatial-composition pack" instead of "Lexicon pack."

### 8. Updated project state
- **Path**: `~/.openclaw/workspace/projects/syntaxis/.context/STATE.md`
- **Acceptance**: All references updated. Architecture decisions section reflects the rename. Current priorities updated to include the rename as completed.

### 9. Updated norns Coder integration
- **Path**: `~/.openclaw/workspace/projects/syntaxis/integrations/norns-coder/` (if it references the old pack path)
- **Acceptance**: Any references to `packs/lexicon/` updated or confirmed not applicable.

## Verification (how the agent checks its own output before claiming done)

1. `packs/spatial-composition/pack.json` exists with `packId: "spatial-composition"`. Old `packs/lexicon/` directory is gone (moved, not copied).
2. `grep -r "packs/lexicon" ~/.openclaw/workspace/projects/syntaxis/` returns zero results (no stale path references).
3. `grep -r "packId.*\"lexicon\"" ~/.openclaw/workspace/projects/syntaxis/` returns zero results.
4. `grep -ri "first Syntaxis pack" ~/.openclaw/workspace/projects/syntaxis/README.md` returns zero results.
5. The design-engine adapter loads the pack from the new path without error: `node -e "const r = new (require('./runtime/js/syntaxis-runtime'))('./packs/spatial-composition').load(); console.log(r.list().length)"` prints the correct entry count.
6. The norns-lua pack still loads: `node -e "const r = new (require('./runtime/js/syntaxis-runtime'))('./packs/norns-lua').load(); console.log(r.list().length)"` prints 5.
7. Lexicographer SOUL.md describes Lexicon as the broad pattern category, not a single pack.
8. `grep -ri "Lexicon pack" ~/.openclaw/workspace-the-lexicographer/` returns zero stale references (or they are clearly referring to the practice, not a single pack).

## Constraint preamble

- All file paths are **measured** (confirmed to exist this session).
- Entry counts are **measured** (norns-lua has 5 entries, spatial-composition has 13+ moves from the former lexicon pack).
- The rename is mechanical but the docs refactor requires judgment — the Lexicographer should write clear, precise language that reflects the intended architecture.

## Estimated effort

- Pack rename + manifest update: 30 min (mechanical)
- Script + adapter path updates: 30 min (search and replace with verification)
- README + SPEC + API refactor: 1–2 hours (requires rewriting prose to reflect the broader architecture)
- Lexicographer workspace updates: 1 hour (SOUL, DOMAIN, STATE)
- Verification: 30 min (running all checks)
- Total: ~3–4 hours of focused agent work