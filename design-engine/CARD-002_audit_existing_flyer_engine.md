# CARD-002: Audit Existing Flyer Engine & Assets

**Status:** ready
**Completed:** 2026-06-27
**Verified by:** subagent `design-engineer:subagent:1a07d1d5-a7bf-4905-8fac-c389d8fdb565`

---

## Summary

Audited the existing flyer engine and related assets under `~/.openclaw/workspace/design/` and `~/.openclaw/workspace/sketches/`. The audit document is now the reference for the shared-abstraction work planned for v4.0.

- **Audit file**: `/Users/brettgershon/.openclaw/workspace/design/system/AUDIT_EXISTING_ENGINE.md`
- **Manifest**: `/Users/brettgershon/.openclaw/workspace/design/system/DESIGN_ENGINE_MANIFEST.md`
- **Expansion spec (open questions)**: `/Users/brettgershon/.openclaw/workspace/design/system/DESIGN_ENGINES_EXPANSION_SPEC.md`

## Key Findings

### Top 5 reusable components
1. **Seeded RNG + noise utilities** in `engine-v7.0.js` - deterministic across all engines.
2. **Decision tree / plan generation** in `engine-v7.0.js` and `engine-v7.1.js` - strategy, arrangement, density, anchoring.
3. **Sensibility resolver + vocabulary table** in `sensibility-v7.2.js`, `SENSIBILITY_REGISTRY.yaml`, `SENSIBILITY.md`.
4. **Color palettes / palette bias** in `sensibility-configs.js` and v6.1 family configs.
5. **Procedural texture pipeline** in `textures-v2/` + `generate_textures.py` - grain, halftone, aging, scratches.

### Top 5 migration risks / gaps
1. **Hard-coded flyer canvas** (`CANVAS = 900×1200`, `SAFE_MARGIN` constants) - must be parameterized for slides and responsive web sections.
2. **No shared module boundary** - everything imports from `engine-v7.1.js` / `lexicon-v7.1.js` directly; `design/system/shared/` does not yet exist.
3. **Missing content schemas** - no validated JS/JSON shapes for flyer metadata, slide narrative, or page sections.
4. **Exporter gap** - `svg-exporter`, `deck-exporter`, `html-exporter` are named in the manifest but do not exist as files.
5. **Split texture catalog** - `textures/` and `textures-v2/` have separate provenance files and no unified `catalog.yaml`; `generate_textures.py` writes to a hard-coded `design-system/textures` path that does not match the manifest layout.

### Legacy files requested
- `engine-v3.js`, `engine-v4.js`, and `svg-exporter-v3.js` were **not found** in the workspace. The closest concrete runtime code is the v5-v7.x series in `sketches/`.

## Recommended Migration Order
1. Canonicalize v7.x renderer family and retire older v5/v6 files.
2. Decouple canvas size / margins from engine core.
3. Create `design/system/shared/` runtime modules.
4. Define content schemas for flyer, deck, and page inputs.
5. Refactor family renderers into engine-scoped directories.
6. Build `deck-exporter` and `html-exporter` while preserving flyer SVG output.
7. Add cross-engine tests.

## Definition of Done
- [x] Exact file inventory documented (requested legacy files, all sensibility scripts, texture files, sketch outputs, `SENSIBILITY.md`).
- [x] Directly reusable components identified for slideshow and website engines.
- [x] Required wrappers/adaptations documented (single-canvas vs multi-page vs responsive; SVG-only vs deck vs web bundle; static vs paginated vs web assets).
- [x] Shared-abstraction gaps called out (hard-coded flyer assumptions, missing schemas, missing module boundaries, exporter gaps, split texture catalog).
- [x] Migration order recommended.

---

## Workboard Comment — 2026-06-27

All audit deliverables verified complete. Linked assets are present and readable:
- DESIGN_ENGINE_MANIFEST.md
- AUDIT_EXISTING_ENGINE.md
- DESIGN_ENGINES_EXPANSION_SPEC.md
- Schemas under `design/system/schemas/`
- Shared runtime modules under `design/system/shared/engine-core/`, `sensibilities/`, and `exporters/`

This card is moved to **ready**; child cards `46f624e9` (Define Shared Engine Abstraction) and `39f969f6` (Output Formats & Schemas) are unblocked.

*Next work: resolve open questions in `DESIGN_ENGINES_EXPANSION_SPEC.md` (schema format, web exporter stack, responsive image strategy) and begin shared-runtime extraction.*
