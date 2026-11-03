# Design Engine — State

## Snapshot
- **Status**: active
- **Momentum**: high
- **Last worked**: 2026-07-10
- **Audit date**: 2026-06-25
- **Verified by subagent**: 2026-06-27

## Architecture Decisions (locked 2026-07-10)
1. **Image-creator is the sole generative layer** — all engines call it via a stable interface; engines are orchestration + export only
2. **Hybrid coupling** — engines pass `renderPlan` (sensibility, seed, zone, family, density, techniquePalette, canvasSize, role, contentHints); image-creator has creative latitude within constraints; returns `renderResult` (svgFragment, bounds, palette, techniques, meta, safeZones)
3. **Schema format: plain JS object shapes with JSDoc** — no JSON Schema, no TypeScript (resolves Q1 from expansion spec)
4. **DOCX design engine added to roadmap** — slotted before website engine; same image-creator integration pattern
5. **Website engine tabled** — deferred until flyer + presentation integrations are proven
6. **Integration protocols** — canonical spec at `design/system/protocols/image-creator-integration.md`

## New Artifacts (2026-07-10)
- `design/system/protocols/image-creator-integration.md` (496 lines) — renderPlan/renderResult contracts, per-engine specs (flyer/presentation/docx), sensibility-aware selection guidance, error handling ladder
- `skills/image-creator-design-engine/SKILL.md` (402 lines) — formal skill file: task-type detection, input/output contracts, sensibility-aware selection logic, execution env, fallback policy, engine integration workflow, standalone workflow, quality standards
- `design/system/DESIGN_ENGINE_MANIFEST.md` updated (457 lines) — all 6 decisions recorded, DOCX engine added to roadmap, Q1 marked resolved, decision log appended

## Current Priorities
1. **DOCX engine v1** — new engine following the same architecture (orchestration + export, image-creator for generative)
2. Continue v7.3 refinement: fix remaining cross-family vocabulary contamination
3. Validate generated SVGs for accessibility and print-readiness
4. Complete shared runtime: flesh out LayoutSolver strategy stubs (grid, monumental, asymmetric, flow, void)
5. Refactor adapter shape generators into separate module (adapter now 667 lines)
6. Optimize texture embedding: write textures to temp files instead of inline base64 to reduce SVG size — **DONE** (99% size reduction, file:// URLs, auto-cleanup)
7. Add effects.js post-processing to texture layers (horizontalSlice, chromaticAberration, etc.)

## Completed Work
### CARD-002 — Audit Existing Flyer Engine & Assets
- Verified existing engine structure and assets.
- Flyer engine operational and deterministic.
- Shared abstraction `design/system/shared/` defined but not yet wired to flyer engine.
- Presentation engine v1 operational and borrows family renderers via adapter.

### 2026-07-10 — Architecture lock + integration specs
- Three subagents produced integration protocols, SKILL file, and manifest update in parallel
- All decisions recorded in manifest decision log

### 2026-07-10 — Image-creator adapter wiring (COMPLETE)
- Built `design-engine-adapter.js` (535 lines) + `sensibility-strategies.js` (190 lines) in image-creator workspace
- Rewired `flyer-engine.js` → v2.0, calls adapter via `generateFromPlan(renderPlan)`
- Rewired `slide-renderer.js` → v4.4, calls adapter with fallback to legacy slide-art-engine
- Fixed path resolution bug (relative require had one extra `..`)
- Fixed case-insensitivity bug (adapter rejected lowercase sensibility names from `canonicalSensibility`)
- Smoke tested all 7 sensibilities on both engines — all pass, no adapter errors
- Sample output: `design/output/smoke-test-albers-flyer.svg`

### 2026-07-10 — Texture layer enhancement (COMPLETE)
- Enhanced adapter with canvas-based texture rendering via `textures.js` bridge
- `generateFromPlan` now async; both flyer and slide engines updated to await
- Added `renderTextureLayer` + `renderTextureLayers` functions to adapter
- Added `textureLayers` config to all 7 sensibilities in `sensibility-strategies.js`
- Textures render to canvas → PNG → temp file → `file://` URL in SVG `<image>`
- Background textures composite under vector primitives; foreground over
- Temp files stored in `os.tmpdir()/design-engine-textures/`, auto-cleaned after 1 hour
- SVG sizes: 1.6KB-7KB (temp-file mode) vs 400KB-1.2MB (inline base64 mode) — 99% reduction
- Jetset correctly has no textures (Swiss minimal aesthetic)
- Sample output: `design/output/texture-opt-ghostbox-flyer.svg` (24KB with textures vs 815KB inline)
- Image-creator formally positioned as sole generative layer for all engines

## Risks / Blockers
- Two parallel generative systems still exist (image-creator templates + engine family renderers) — convergence requires wiring image-creator into engines and deprecating internal renderers
- LayoutSolver strategies are all stubs (return single hero zone) — need real implementations for multi-zone layouts
- PPTX exporter has gaps (text-to-native-shape mapping, speaker notes, transitions)
- No automated regression suite for seed diversity
- DOCX engine not yet started — needs architecture + implementation from scratch